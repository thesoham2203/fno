"""Daily incremental update pipeline for marketlens_vol.

Given a new raw F&O CSV, index CSV rows, and VIX rows:
1. Updates store/index_ohlc_vix.parquet cleanly without modifying external raw CSVs.
2. Reuses build_store.update_with_new_file to update store/index_derivs & daily_index.parquet.
3. Refreshes iv_30d_monthly in daily_index_with_monthly_iv.parquet.
4. Rebuilds calibration.json & models.json monthly (when calendar month advances or forced).
5. Scores elapsed prediction_log entries and appends idempotent forecasts for the new latest date.
"""

from __future__ import annotations

import glob
import math
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yaml
from scipy.optimize import brentq

CODE_DIR = Path(r"D:\fno\code")
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import build_store as bs

from .calibrator import (
    DEFAULT_CALIBRATION_PATH,
    DEFAULT_DAILY_FEATURES_PATH,
    DEFAULT_MODELS_PATH,
    DEFAULT_RESEARCH_CFG,
    FIXED_NOTE,
    fit_and_save_production_models,
    load_research_config,
    save_calibration_json,
)
from .forecaster import clear_caches, load_calibration
from .prediction_log import DEFAULT_LOG_PATH, log_predictions_for_date, score_log

INV_SQRT2 = 1.0 / math.sqrt(2.0)


def _solve_bs_straddle_iv(S: float, K: float, T: float, straddle_px: float) -> float:
    if T <= 0 or S <= 0 or K <= 0 or straddle_px <= abs(S - K) + 1e-8:
        return np.nan
    sqrt_t = math.sqrt(T)

    def _f(sig: float) -> float:
        d1 = (math.log(S / K) + 0.5 * sig * sig * T) / (sig * sqrt_t)
        d2 = d1 - sig * sqrt_t
        return S * math.erf(d1 * INV_SQRT2) - K * math.erf(d2 * INV_SQRT2) - straddle_px

    try:
        return brentq(_f, 1e-4, 5.0) * 100.0
    except Exception:
        return np.nan


def _parse_date_series(series: pd.Series) -> pd.Series:
    """Safely parse mixed ISO / NSE DD-MMM-YYYY / DD-MMM-YY dates without swapping YYYY-MM-DD."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series)
    st = series.astype(str).str.strip()
    if st.empty:
        return pd.to_datetime(st)
    if st.str.match(r"^\d{4}-\d{2}-\d{2}(\s|T|$)").all():
        return pd.to_datetime(st, format="ISO8601")
    for fmt in ("%d-%b-%Y", "%d-%b-%y"):
        try:
            return pd.to_datetime(st, format=fmt)
        except Exception:
            pass
    return pd.to_datetime(st, format="mixed", dayfirst=True)


def _parse_index_input(obj: Path | str | pd.DataFrame, symbol: str) -> pd.DataFrame:
    if isinstance(obj, (str, Path)):
        df = pd.read_csv(obj, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    else:
        df = obj.copy()
    df.columns = [str(c).strip() for c in df.columns]
    date_col = "trade_date" if "trade_date" in df.columns else "Date"
    dt = _parse_date_series(df[date_col])

    def _num(c_pref: list[str]) -> pd.Series:
        for c in c_pref:
            if c in df.columns:
                if pd.api.types.is_numeric_dtype(df[c]):
                    return pd.to_numeric(df[c], errors="coerce")
                cleaned = df[c].astype(str).str.replace(",", "", regex=False).str.strip()
                return pd.to_numeric(cleaned, errors="coerce")
        return pd.Series(np.nan, index=df.index, dtype=float)

    return pd.DataFrame({
        "symbol": symbol,
        "trade_date": dt,
        "open": _num(["open", "Open"]),
        "high": _num(["high", "High"]),
        "low": _num(["low", "Low"]),
        "close": _num(["close", "Close"]),
        "shares_traded": _num(["shares_traded", "Shares Traded"]).round().astype("Int64"),
        "turnover_cr": _num(["turnover_cr", "Turnover (₹ Cr)", "Turnover"]),
    })


def _parse_vix_input(obj: Path | str | pd.DataFrame) -> pd.DataFrame:
    if isinstance(obj, (str, Path)):
        df = pd.read_csv(obj, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    else:
        df = obj.copy()
    df.columns = [str(c).strip() for c in df.columns]
    date_col = "trade_date" if "trade_date" in df.columns else "Date"
    dt = _parse_date_series(df[date_col])

    def _num(c_pref: list[str]) -> pd.Series:
        for c in c_pref:
            if c in df.columns:
                if pd.api.types.is_numeric_dtype(df[c]):
                    return pd.to_numeric(df[c], errors="coerce")
                return pd.to_numeric(df[c].astype(str).str.strip(), errors="coerce")
        return pd.Series(np.nan, index=df.index, dtype=float)

    return pd.DataFrame({
        "trade_date": dt,
        "vix_open": _num(["vix_open", "Open"]),
        "vix_high": _num(["vix_high", "High"]),
        "vix_low": _num(["vix_low", "Low"]),
        "vix_close": _num(["vix_close", "Close"]),
    })


def _to_external_index_csv_df(df: pd.DataFrame) -> pd.DataFrame:
    """Format DataFrame as NSE Historical Index CSV so build_store.load_external_index reads it cleanly."""
    out = pd.DataFrame({
        "Date ": pd.to_datetime(df["trade_date"]).dt.strftime("%d-%b-%Y"),
        "Open ": df["open"],
        "High ": df["high"],
        "Low ": df["low"],
        "Close ": df["close"],
        "Shares Traded ": df["shares_traded"].fillna(0).astype("Int64"),
        "Turnover (₹ Cr)": df["turnover_cr"],
    })
    return out


def _to_external_vix_csv_df(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({
        "Date ": pd.to_datetime(df["trade_date"]).dt.strftime("%d-%b-%Y"),
        "Open ": df["vix_open"],
        "High ": df["vix_high"],
        "Low ": df["vix_low"],
        "Close ": df["vix_close"],
        "Prev. Close ": df["vix_close"],
        "Change ": 0.0,
        "% Change ": 0.0,
    })
    return out


def _atomic_write_ohlc_parquet(df: pd.DataFrame, out_path: Path, compression: str = "zstd") -> None:
    cols = [
        "trade_date", "symbol", "open", "high", "low", "close",
        "shares_traded", "turnover_cr",
        "log_return", "parkinson_var", "garman_klass_var",
        "vix_open", "vix_high", "vix_low", "vix_close", "vix_ohlc_invalid",
        "is_special_session", "has_fno_gap",
    ]
    d = df[cols].sort_values(["trade_date", "symbol"]).reset_index(drop=True)
    tbl = pa.Table.from_pandas(d, preserve_index=False)
    idx = tbl.schema.get_field_index("trade_date")
    tbl = tbl.set_column(idx, "trade_date", tbl.column(idx).cast(pa.date32()))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".parquet.tmp")
    pq.write_table(tbl, tmp, compression=compression, use_dictionary=True)
    os.replace(tmp, out_path)


def _update_index_ohlc_vix(
    ohlc_path: Path,
    rules: dict,
    new_nifty: Optional[pd.DataFrame],
    new_banknifty: Optional[pd.DataFrame],
    new_vix: Optional[pd.DataFrame],
    fno_dates: set[tuple[str, pd.Timestamp]],
) -> pd.DataFrame:
    old = pd.read_parquet(ohlc_path)
    old["trade_date"] = pd.to_datetime(old["trade_date"])

    # Extract existing VIX series cleanly so re-merging preserves VIX values
    old_vix = old.loc[(old["symbol"] == "NIFTY") & old["vix_close"].notna(), ["trade_date", "vix_open", "vix_high", "vix_low", "vix_close", "vix_ohlc_invalid"]].copy()
    if new_vix is not None and not new_vix.empty:
        nv = new_vix.copy()
        nv["vix_ohlc_invalid"] = (
            (nv["vix_high"] < nv[["vix_open", "vix_close", "vix_low"]].max(axis=1))
            | (nv["vix_low"] > nv[["vix_open", "vix_close", "vix_high"]].min(axis=1))
        ).fillna(False)
        nv.loc[nv["vix_ohlc_invalid"], ["vix_open", "vix_high", "vix_low"]] = np.nan
        vix_all = pd.concat([old_vix, nv], ignore_index=True).drop_duplicates(subset=["trade_date"], keep="last").sort_values("trade_date")
    else:
        vix_all = old_vix

    special_isodows = set(rules["spot_repair"]["special_session_isodows"])
    ln2 = math.log(2.0)
    frames = []

    for sym, new_df in [("NIFTY", new_nifty), ("BANKNIFTY", new_banknifty)]:
        base_cols = ["symbol", "trade_date", "open", "high", "low", "close", "shares_traded", "turnover_cr", "has_fno_gap"]
        s_old = old[old["symbol"] == sym][base_cols].copy()
        if new_df is not None and not new_df.empty:
            nd = new_df.copy()
            nd["has_fno_gap"] = [(sym, pd.Timestamp(dt)) not in fno_dates for dt in nd["trade_date"]]
            s_comb = pd.concat([s_old, nd], ignore_index=True).drop_duplicates(subset=["symbol", "trade_date"], keep="last")
        else:
            s_comb = s_old

        s_comb = s_comb.sort_values("trade_date").reset_index(drop=True)
        # Clear has_fno_gap if this symbol/date appeared in new F&O CSV
        s_comb["has_fno_gap"] = np.where(
            [(sym, pd.Timestamp(dt)) in fno_dates for dt in s_comb["trade_date"]],
            False,
            s_comb["has_fno_gap"],
        )
        s_comb["log_return"] = np.log(s_comb["close"] / s_comb["close"].shift(1))
        valid_hl = s_comb["open"].notna() & s_comb["high"].notna() & s_comb["low"].notna() & (s_comb["low"] > 0) & (s_comb["open"] > 0)
        ln_hl = np.where(valid_hl, np.log(s_comb["high"] / s_comb["low"]), np.nan)
        ln_co = np.where(valid_hl, np.log(s_comb["close"] / s_comb["open"]), np.nan)
        s_comb["parkinson_var"] = np.where(valid_hl, (ln_hl ** 2) / (4.0 * ln2), np.nan)
        s_comb["garman_klass_var"] = np.where(valid_hl, 0.5 * (ln_hl ** 2) - (2.0 * ln2 - 1.0) * (ln_co ** 2), np.nan)
        s_comb["is_special_session"] = s_comb["trade_date"].dt.isocalendar().day.astype(int).isin(special_isodows)
        frames.append(s_comb)

    ohlc_all = pd.concat(frames, ignore_index=True)
    vix_merge = vix_all.copy()
    vix_merge["symbol"] = "NIFTY"
    ohlc_all = ohlc_all.merge(vix_merge, on=["symbol", "trade_date"], how="left")
    ohlc_all["vix_ohlc_invalid"] = ohlc_all["vix_ohlc_invalid"].fillna(False).astype(bool)

    _atomic_write_ohlc_parquet(ohlc_all, ohlc_path, compression=rules["storage"]["compression"])
    return ohlc_all


def _refresh_step_a_daily(
    daily_index_path: Path,
    index_derivs_dir: Path,
    step_a_out_path: Path,
    affected_dates: set[pd.Timestamp],
) -> pd.DataFrame:
    """Sync daily_index_with_monthly_iv.parquet with updated daily_index.parquet & compute iv_30d_monthly for new dates."""
    daily_new = pd.read_parquet(daily_index_path)
    daily_new["trade_date"] = pd.to_datetime(daily_new["trade_date"])

    if step_a_out_path.exists():
        old_sa = pd.read_parquet(step_a_out_path)
        old_sa["trade_date"] = pd.to_datetime(old_sa["trade_date"])
        prev_map = old_sa.set_index(["symbol", "trade_date"])[["iv_30d_monthly", "iv_30d_monthly_dte1", "iv_30d_monthly_dte2"]]
        daily_new = daily_new.set_index(["symbol", "trade_date"])
        for col in ("iv_30d_monthly", "iv_30d_monthly_dte1", "iv_30d_monthly_dte2"):
            daily_new[col] = prev_map[col].reindex(daily_new.index)
        daily_new = daily_new.reset_index()
    else:
        daily_new["iv_30d_monthly"] = np.nan
        daily_new["iv_30d_monthly_dte1"] = pd.Series(np.nan, index=daily_new.index, dtype="Int32")
        daily_new["iv_30d_monthly_dte2"] = pd.Series(np.nan, index=daily_new.index, dtype="Int32")

    if affected_dates:
        derivs_glob = (index_derivs_dir / "year=*" / "*.parquet").as_posix()
        date_sql = ", ".join(f"DATE '{pd.Timestamp(d).strftime('%Y-%m-%d')}'" for d in sorted(affected_dates))
        con = duckdb.connect()
        m_atms = con.execute(f"""
            WITH monthly_exps AS (
                SELECT symbol, MAX(expiry_date) AS expiry_date
                FROM read_parquet('{derivs_glob}', hive_partitioning=true)
                WHERE symbol IN ('NIFTY', 'BANKNIFTY') AND instrument = 'OPTIDX'
                GROUP BY symbol, STRFTIME(expiry_date, '%Y-%m')
            ),
            ce AS (
                SELECT d.symbol, d.trade_date, d.expiry_date, ANY_VALUE(d.dte) AS dte,
                       ANY_VALUE(d.spot_final) AS spot_final, d.strike_price, MAX(d.px_ref) AS ce_px
                FROM read_parquet('{derivs_glob}', hive_partitioning=true) d
                INNER JOIN monthly_exps m ON d.symbol = m.symbol AND d.expiry_date = m.expiry_date
                WHERE d.symbol IN ('NIFTY', 'BANKNIFTY') AND d.instrument = 'OPTIDX'
                  AND d.trade_date IN ({date_sql}) AND d.dte >= 2 AND d.option_type = 'CE'
                  AND d.px_ref > 0 AND d.spot_final > 0
                GROUP BY d.symbol, d.trade_date, d.expiry_date, d.strike_price
            ),
            pe AS (
                SELECT d.symbol, d.trade_date, d.expiry_date, d.strike_price, MAX(d.px_ref) AS pe_px
                FROM read_parquet('{derivs_glob}', hive_partitioning=true) d
                INNER JOIN monthly_exps m ON d.symbol = m.symbol AND d.expiry_date = m.expiry_date
                WHERE d.symbol IN ('NIFTY', 'BANKNIFTY') AND d.instrument = 'OPTIDX'
                  AND d.trade_date IN ({date_sql}) AND d.dte >= 2 AND d.option_type = 'PE' AND d.px_ref > 0
                GROUP BY d.symbol, d.trade_date, d.expiry_date, d.strike_price
            )
            SELECT ce.symbol, ce.trade_date, ce.expiry_date, ce.dte, ce.spot_final, ce.strike_price, (ce.ce_px + pe.pe_px) AS straddle_px
            FROM ce INNER JOIN pe
              ON ce.symbol = pe.symbol AND ce.trade_date = pe.trade_date
             AND ce.expiry_date = pe.expiry_date AND ce.strike_price = pe.strike_price
            QUALIFY ROW_NUMBER() OVER (PARTITION BY ce.symbol, ce.trade_date, ce.expiry_date ORDER BY ABS(ce.strike_price - ce.spot_final) ASC, ce.strike_price ASC) = 1
        """).fetchdf()
        con.close()

        by_day: dict[tuple[str, pd.Timestamp], list] = {}
        for r in m_atms.itertuples(index=False):
            by_day.setdefault((str(r.symbol), pd.Timestamp(r.trade_date)), []).append(
                (int(r.dte), float(r.spot_final), float(r.strike_price), float(r.straddle_px))
            )

        for idx in daily_new.index[daily_new["trade_date"].isin(affected_dates)]:
            sym = str(daily_new.at[idx, "symbol"])
            dt = pd.Timestamp(daily_new.at[idx, "trade_date"])
            cands = by_day.get((sym, dt), [])
            lo = sorted([x for x in cands if 2 <= x[0] <= 30], key=lambda x: x[0], reverse=True)
            hi = sorted([x for x in cands if x[0] >= 30], key=lambda x: x[0])
            if not lo or not hi:
                continue
            d1, sig1 = None, np.nan
            for dte_i, s_i, k_i, strad_i in lo:
                v = _solve_bs_straddle_iv(s_i, k_i, dte_i / 365.0, strad_i)
                if pd.notna(v) and v > 0:
                    d1, sig1 = dte_i, v
                    break
            d2, sig2 = None, np.nan
            for dte_i, s_i, k_i, strad_i in hi:
                if d1 is not None and dte_i == d1:
                    d2, sig2 = d1, sig1
                    break
                v = _solve_bs_straddle_iv(s_i, k_i, dte_i / 365.0, strad_i)
                if pd.notna(v) and v > 0:
                    d2, sig2 = dte_i, v
                    break
            if d1 is not None and d2 is not None:
                daily_new.at[idx, "iv_30d_monthly_dte1"] = int(d1)
                daily_new.at[idx, "iv_30d_monthly_dte2"] = int(d2)
                if d1 == d2:
                    daily_new.at[idx, "iv_30d_monthly"] = sig1
                else:
                    t1, t2, t30 = d1 / 365.0, d2 / 365.0, 30.0 / 365.0
                    v1, v2 = (sig1 / 100.0) ** 2, (sig2 / 100.0) ** 2
                    w1, w2 = (t2 - t30) / (t2 - t1), (t30 - t1) / (t2 - t1)
                    var30 = (w1 * t1 * v1 + w2 * t2 * v2) / t30
                    if var30 > 0:
                        daily_new.at[idx, "iv_30d_monthly"] = math.sqrt(var30) * 100.0

    daily_new = daily_new.sort_values(["trade_date", "symbol"]).reset_index(drop=True)
    step_a_out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = step_a_out_path.with_suffix(".parquet.tmp")
    daily_new.to_parquet(tmp, index=False, compression="zstd")
    os.replace(tmp, step_a_out_path)
    return daily_new


def run_daily_update(
    fno_csv_path: Path | str,
    *,
    nifty_index_rows: Path | str | pd.DataFrame | None = None,
    banknifty_index_rows: Path | str | pd.DataFrame | None = None,
    vix_rows: Path | str | pd.DataFrame | None = None,
    cleaning_rules_path: Path | str = bs.DEFAULT_RULES_PATH,
    research_cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    step_a_daily_path: Path | str | None = None,
    calibration_path: Path | str = DEFAULT_CALIBRATION_PATH,
    models_path: Path | str = DEFAULT_MODELS_PATH,
    log_path: Path | str = DEFAULT_LOG_PATH,
    force_rebuild_calibration: bool = False,
) -> dict:
    """Execute end-to-end daily EOD update cleanly and idempotently."""
    rules = bs.load_rules(cleaning_rules_path)
    rcfg = load_research_config(research_cfg_path)
    ohlc_path = Path(rules["paths"]["index_ohlc_vix_path"])
    daily_path = Path(rules["paths"]["daily_index_path"])
    derivs_dir = Path(rules["paths"]["index_derivs_dir"])
    step_a_path = Path(step_a_daily_path or DEFAULT_DAILY_FEATURES_PATH)

    new_nifty = _parse_index_input(nifty_index_rows, "NIFTY") if nifty_index_rows is not None else None
    new_banknifty = _parse_index_input(banknifty_index_rows, "BANKNIFTY") if banknifty_index_rows is not None else None
    new_vix = _parse_vix_input(vix_rows) if vix_rows is not None else None

    # Inspect F&O CSV index dates before ingest
    raw_preview = pd.read_csv(fno_csv_path, usecols=lambda c: c.strip() in ("INSTRUMENT", "SYMBOL", "TIMESTAMP"), dtype=str)
    raw_preview.columns = [c.strip() for c in raw_preview.columns]
    raw_idx = raw_preview[raw_preview["INSTRUMENT"].str.strip().isin(rules["scope"]["instruments"])]
    fno_dates_parsed = _parse_date_series(raw_idx["TIMESTAMP"])
    fno_sym_dates = {
        (str(s).strip(), pd.Timestamp(d))
        for s, d in zip(raw_idx["SYMBOL"], fno_dates_parsed)
    }
    affected_dates = {dt for s, dt in fno_sym_dates if s in ("NIFTY", "BANKNIFTY")}

    # 1. Update index_ohlc_vix.parquet first (without touching external raw CSVs)
    ohlc_updated = _update_index_ohlc_vix(ohlc_path, rules, new_nifty, new_banknifty, new_vix, fno_sym_dates)

    # 2. Stage temporary merged external CSVs ONLY inside TemporaryDirectory so build_store.update_with_new_file works natively
    with tempfile.TemporaryDirectory() as tmpdir:
        tdir = Path(tmpdir)
        staged_rules = yaml.safe_load(yaml.safe_dump(rules))

        if new_nifty is not None and not new_nifty.empty:
            n_df = ohlc_updated[ohlc_updated["symbol"] == "NIFTY"]
            n_csv = tdir / "NIFTY 50-staged.csv"
            _to_external_index_csv_df(n_df).to_csv(n_csv, index=False, encoding="utf-8-sig")
            staged_rules["paths"]["external_nifty_glob"] = str(n_csv)
        if new_banknifty is not None and not new_banknifty.empty:
            b_df = ohlc_updated[ohlc_updated["symbol"] == "BANKNIFTY"]
            b_csv = tdir / "NIFTY BANK-staged.csv"
            _to_external_index_csv_df(b_df).to_csv(b_csv, index=False, encoding="utf-8-sig")
            staged_rules["paths"]["external_banknifty_glob"] = str(b_csv)
        if new_vix is not None and not new_vix.empty:
            v_df = ohlc_updated[(ohlc_updated["symbol"] == "NIFTY") & ohlc_updated["vix_close"].notna()]
            v_csv = tdir / "hist_india_vix_staged.csv"
            _to_external_vix_csv_df(v_df).to_csv(v_csv, index=False, encoding="utf-8-sig")
            staged_rules["paths"]["external_vix_glob"] = str(v_csv)

        staged_rules_path = tdir / "cleaning_rules.yaml"
        staged_rules_path.write_text(yaml.safe_dump(staged_rules), encoding="utf-8")

        # 3. Reuse build_store.update_with_new_file cleanly
        store_res = bs.update_with_new_file(fno_csv_path, rules_path=staged_rules_path)

    # 4. Refresh iv_30d_monthly in Step A daily copy
    _refresh_step_a_daily(daily_path, derivs_dir, step_a_path, affected_dates)

    # 5. Monthly rebuild of calibration.json & models.json when calendar month advances
    latest_dt = pd.to_datetime(ohlc_updated["trade_date"]).max()
    latest_str = latest_dt.strftime("%Y-%m-%d")
    latest_ym = latest_str[:7]
    rebuilt_cal = False
    cal_path = Path(calibration_path)
    mod_path = Path(models_path)

    if force_rebuild_calibration or (not cal_path.exists()) or (not mod_path.exists()):
        need_rebuild = True
    else:
        clear_caches()
        cur_cal = load_calibration(cal_path)
        need_rebuild = cur_cal.get("last_rebuild_month") != latest_ym

    if need_rebuild:
        save_calibration_json(cal_path, ohlc_path=ohlc_path, daily_path=step_a_path, cfg_path=research_cfg_path, as_of_date=latest_str)
        fit_and_save_production_models(mod_path, ohlc_path=ohlc_path, daily_path=step_a_path, cfg_path=research_cfg_path, as_of_date=latest_str)
        clear_caches()
        rebuilt_cal = True

    cal_active = load_calibration(cal_path)
    # 6. Score past log entries & append forecasts for new latest date
    score_res = score_log(log_path=log_path, ohlc_path=ohlc_path, cfg_path=research_cfg_path)
    # Forecast for each new date present in affected_dates (sorted ascending), defaulting to latest_dt
    dates_to_log = sorted(affected_dates) if affected_dates else [latest_dt]
    logged = []
    for dt in dates_to_log:
        logged.extend(
            log_predictions_for_date(
                dt,
                ohlc_path=ohlc_path,
                daily_path=step_a_path,
                cfg_path=research_cfg_path,
                calibration_path=cal_path,
                models_path=mod_path,
                log_path=log_path,
            )
        )

    return {
        "store_update": store_res,
        "latest_date": latest_str,
        "fit_date": cal_active.get("fit_date", latest_str),
        "model": "M4a_har_vix",
        "effective_n": float(len(ohlc_updated)),
        "note": FIXED_NOTE,
        "rebuilt_calibration": rebuilt_cal,
        "score_result": score_res,
        "logged": logged,
    }
