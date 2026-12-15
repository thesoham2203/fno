"""Append-only prediction log and realized outcome scorer for marketlens_vol."""

from __future__ import annotations

import datetime as dt_mod
import math
import os
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from .calibrator import (
    DEFAULT_DAILY_FEATURES_PATH,
    DEFAULT_RESEARCH_CFG,
    FIXED_NOTE,
    VRP_HISTORY_DAYS,
    build_causal_m4a_features,
    load_research_config,
)
from .forecaster import (
    DEFAULT_IV_SOURCE,
    expected_move_bands,
    forecast_vol,
    get_vrp_history,
    load_calibration,
    load_model_store,
    vrp_snapshot,
)

PKG_DIR = Path(__file__).resolve().parent
DEFAULT_LOG_PATH = PKG_DIR / "data" / "prediction_log.csv"
CURRENT_LOG_VERSION = 3

LOG_COLUMNS = [
    "logged_at_utc",
    "forecast_date",
    "symbol",
    "horizon",
    "iv_source",
    "spot",
    "iv",
    "vix",
    "regime",
    "model_name",
    "target_proxy",
    "fit_date",
    "forecast_var",
    "forecast_vol_pct",
    "forecast_log_vol",
    "sigma_h",
    "band_68_low",
    "band_68_high",
    "band_90_low",
    "band_90_high",
    "band_95_low",
    "band_95_high",
    "touch_05",
    "touch_10",
    "touch_15",
    "vrp",
    "vrp_percentile",
    "vrp_below_median",
    "realized_target_date",
    "realized_close",
    "realized_var",
    "realized_vol_pct",
    "realized_z",
    "within_68",
    "within_90",
    "within_95",
    "hl_touched_05",
    "hl_touched_10",
    "hl_touched_15",
    "qlike",
    "scored_at_utc",
    "version",
    "superseded",
    "vrp_iv_source",
    "effective_n",
    "note",
]


def _utc_now_iso() -> str:
    return dt_mod.datetime.now(dt_mod.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write_csv(df: pd.DataFrame, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".csv.tmp")
    df.to_csv(tmp, index=False)
    os.replace(tmp, dest)


def _ensure_log_schema(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in LOG_COLUMNS:
        if col not in out.columns:
            if col == "version":
                out[col] = 1
            elif col == "superseded":
                out[col] = False
            elif col == "vrp_iv_source":
                out[col] = np.where(out["symbol"].astype(str) == "BANKNIFTY", "india_vix_legacy", "india_vix")
            elif col == "note":
                out[col] = FIXED_NOTE
            else:
                out[col] = np.nan
    return out[LOG_COLUMNS]


def append_prediction(
    row: dict,
    log_path: Path | str = DEFAULT_LOG_PATH,
    allow_duplicate: bool = False,
) -> dict:
    """Append a forecast & band row to prediction_log.csv (idempotently skipping active duplicates)."""
    lp = Path(log_path)
    lp.parent.mkdir(parents=True, exist_ok=True)

    full_row = {col: np.nan for col in LOG_COLUMNS}
    full_row["version"] = 1
    full_row["superseded"] = False
    full_row["note"] = FIXED_NOTE
    full_row.update(row)
    if pd.isna(full_row["logged_at_utc"]):
        full_row["logged_at_utc"] = _utc_now_iso()

    if lp.exists() and lp.stat().st_size > 0:
        existing_raw = pd.read_csv(lp, dtype={"forecast_date": str, "symbol": str, "iv_source": str, "superseded": str})
        schema_upgraded = any(c not in existing_raw.columns for c in LOG_COLUMNS)
        existing = _ensure_log_schema(existing_raw)
        if schema_upgraded:
            _atomic_write_csv(existing, lp)

        if not allow_duplicate:
            active = existing[existing["superseded"].astype(str).str.strip().str.lower() != "true"]
            dup = (
                (active["forecast_date"].astype(str) == str(full_row["forecast_date"]))
                & (active["symbol"].astype(str) == str(full_row["symbol"]))
                & (active["horizon"].astype(int) == int(full_row["horizon"]))
                & (active["iv_source"].astype(str) == str(full_row["iv_source"]))
            )
            if dup.any():
                return {
                    "status": "skipped_duplicate",
                    "log_path": str(lp),
                    "fit_date": str(full_row.get("fit_date", "unknown")),
                    "model": str(full_row.get("model_name", "M4a_har_vix")),
                    "effective_n": float(full_row.get("effective_n", np.nan)) if pd.notna(full_row.get("effective_n")) else None,
                    "note": FIXED_NOTE,
                }
        new_df = pd.DataFrame([full_row])[LOG_COLUMNS]
        new_df.to_csv(lp, mode="a", header=False, index=False)
    else:
        pd.DataFrame([full_row])[LOG_COLUMNS].to_csv(lp, index=False)

    return {
        "status": "appended",
        "log_path": str(lp),
        "version": int(full_row["version"]),
        "fit_date": str(full_row.get("fit_date", "unknown")),
        "model": str(full_row.get("model_name", "M4a_har_vix")),
        "effective_n": float(full_row.get("effective_n", np.nan)) if pd.notna(full_row.get("effective_n")) else None,
        "note": FIXED_NOTE,
    }


def score_log(
    log_path: Path | str = DEFAULT_LOG_PATH,
    ohlc_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
) -> dict:
    """Fill in realized outcomes on unscored prediction_log rows whose h trading days have elapsed."""
    lp = Path(log_path)
    if not lp.exists() or lp.stat().st_size == 0:
        return {"status": "empty_or_missing", "scored": 0}

    cfg = load_research_config(cfg_path)
    var_floor = float(cfg["target"]["var_floor"])
    ann_days = float(cfg["target"]["trading_days_per_year"])
    ohlc = pd.read_parquet(ohlc_path or cfg["paths"]["index_ohlc_vix_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])

    sym_tables: dict[str, dict] = {}
    for sym, grp in ohlc.groupby("symbol"):
        g = grp.sort_values("trade_date").reset_index(drop=True).copy()
        g["prev_close"] = g["close"].shift(1)
        valid_open = g["open"].notna() & g["prev_close"].notna() & (g["open"] > 0) & (g["prev_close"] > 0)
        gap = np.where(valid_open, np.log(g["open"] / g["prev_close"]), np.nan)
        g["v_cc"] = np.where(g["log_return"].notna(), np.maximum(g["log_return"] ** 2, var_floor), np.nan)
        v_gk = (gap ** 2) + g["garman_klass_var"]
        g["v_oc_gk"] = np.where(pd.notna(v_gk), np.maximum(v_gk, var_floor), np.nan)
        date_to_idx = {dt.strftime("%Y-%m-%d"): idx for idx, dt in enumerate(g["trade_date"])}
        sym_tables[str(sym)] = {"df": g, "idx_map": date_to_idx}

    str_cols = [
        "logged_at_utc", "forecast_date", "symbol", "iv_source", "regime",
        "model_name", "target_proxy", "fit_date", "realized_target_date", "scored_at_utc",
        "vrp_iv_source", "note",
    ]
    bool_obj_cols = [
        "vrp_below_median", "within_68", "within_90", "within_95",
        "hl_touched_05", "hl_touched_10", "hl_touched_15", "superseded",
    ]
    log_df = pd.read_csv(lp, dtype={c: "object" for c in str_cols + bool_obj_cols})
    log_df = _ensure_log_schema(log_df)
    for c in str_cols + bool_obj_cols:
        if c in log_df.columns:
            log_df[c] = log_df[c].astype(object)
    for c in ("realized_close", "realized_var", "realized_vol_pct", "realized_z", "qlike", "effective_n"):
        if c in log_df.columns:
            log_df[c] = pd.to_numeric(log_df[c], errors="coerce").astype("float64")
    if log_df.empty:
        return {
            "status": "empty",
            "scored": 0,
            "effective_n": 0.0,
            "fit_date": "unknown",
            "model": "M4a_har_vix",
            "note": FIXED_NOTE,
        }

    scored_cnt = 0
    now_iso = _utc_now_iso()

    for i in log_df.index:
        if str(log_df.at[i, "superseded"]).strip().lower() == "true":
            continue
        if pd.notna(log_df.at[i, "realized_var"]):
            continue
        sym = str(log_df.at[i, "symbol"])
        f_date = str(log_df.at[i, "forecast_date"])[:10]
        h = int(log_df.at[i, "horizon"])
        proxy = str(log_df.at[i, "target_proxy"]) if pd.notna(log_df.at[i, "target_proxy"]) else "v_cc"

        if sym not in sym_tables or f_date not in sym_tables[sym]["idx_map"]:
            continue
        tbl = sym_tables[sym]["df"]
        idx0 = sym_tables[sym]["idx_map"][f_date]
        idx_end = idx0 + h
        if idx_end >= len(tbl):
            continue  # Horizon has not yet passed

        window = tbl.iloc[idx0 + 1 : idx_end + 1]
        v_col = "v_oc_gk" if proxy == "v_oc_gk" else "v_cc"
        if window[v_col].isna().any():
            continue

        r_close = float(tbl.at[idx_end, "close"])
        r_date = tbl.at[idx_end, "trade_date"].strftime("%Y-%m-%d")
        r_var = float(ann_days * window[v_col].mean())
        r_vol_pct = math.sqrt(r_var) * 100.0
        spot = float(log_df.at[i, "spot"])
        sig_h = float(log_df.at[i, "sigma_h"])
        r_z = abs(math.log(r_close / spot)) / sig_h

        f_var = float(log_df.at[i, "forecast_var"])
        ratio = max(r_var, var_floor) / max(f_var, var_floor)
        ql = ratio - math.log(ratio) - 1.0

        mh = float(window["high"].max())
        ml = float(window["low"].min())
        hl_max_z = max(math.log(mh / spot), math.log(spot / ml)) / sig_h

        log_df.at[i, "realized_target_date"] = r_date
        log_df.at[i, "realized_close"] = r_close
        log_df.at[i, "realized_var"] = r_var
        log_df.at[i, "realized_vol_pct"] = r_vol_pct
        log_df.at[i, "realized_z"] = r_z
        log_df.at[i, "within_68"] = bool(float(log_df.at[i, "band_68_low"]) <= r_close <= float(log_df.at[i, "band_68_high"]))
        log_df.at[i, "within_90"] = bool(float(log_df.at[i, "band_90_low"]) <= r_close <= float(log_df.at[i, "band_90_high"]))
        log_df.at[i, "within_95"] = bool(float(log_df.at[i, "band_95_low"]) <= r_close <= float(log_df.at[i, "band_95_high"]))
        log_df.at[i, "hl_touched_05"] = bool(hl_max_z > 0.5)
        log_df.at[i, "hl_touched_10"] = bool(hl_max_z > 1.0)
        log_df.at[i, "hl_touched_15"] = bool(hl_max_z > 1.5)
        log_df.at[i, "qlike"] = ql
        log_df.at[i, "scored_at_utc"] = now_iso
        scored_cnt += 1

    if scored_cnt > 0:
        _atomic_write_csv(log_df, lp)
    active_df = log_df[log_df["superseded"].astype(str).str.strip().str.lower() != "true"]
    return {
        "status": "scored" if scored_cnt > 0 else "no_new_rows_ready",
        "scored": scored_cnt,
        "effective_n": float(len(active_df)),
        "fit_date": str(active_df["fit_date"].iloc[-1]) if not active_df.empty else "unknown",
        "model": str(active_df["model_name"].iloc[-1]) if not active_df.empty else "M4a_har_vix",
        "note": FIXED_NOTE,
    }


def log_predictions_for_date(
    target_date: str | pd.Timestamp,
    *,
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    calibration_path: Path | str | None = None,
    models_path: Path | str | None = None,
    log_path: Path | str = DEFAULT_LOG_PATH,
    symbols: Optional[list[str]] = None,
    horizons: Optional[list[int]] = None,
    vrp_window: int = VRP_HISTORY_DAYS,
    use_regime_specific: Optional[bool] = None,
    version: int = CURRENT_LOG_VERSION,
    allow_duplicate: bool = False,
) -> list[dict]:
    """Compute M4a_har_vix forecast, calibrated bands, and own-IV VRP snapshot for target_date and append idempotently."""
    cfg = load_research_config(cfg_path)
    ohlc = pd.read_parquet(ohlc_path or cfg["paths"]["index_ohlc_vix_path"])
    sa_path = daily_path or (DEFAULT_DAILY_FEATURES_PATH if DEFAULT_DAILY_FEATURES_PATH.exists() else cfg["paths"]["daily_index_step_a_path"])
    daily = pd.read_parquet(sa_path)
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    cal = load_calibration(calibration_path)
    m_store = load_model_store(models_path)
    dt = pd.Timestamp(target_date)
    dt_str = dt.strftime("%Y-%m-%d")

    target_syms = symbols or [cfg["symbols"]["primary"], cfg["symbols"]["secondary"]]
    target_horizons = [int(x) for x in (horizons or cfg["target"]["horizons"])]
    results = []
    for sym in target_syms:
        panel = build_causal_m4a_features(ohlc, sym, cfg, max_date=dt)
        d_sub = daily[(daily["symbol"] == sym) & (daily["trade_date"] == dt)]
        row_df = panel[panel["trade_date"] == dt]
        if row_df.empty:
            continue
        row = row_df.iloc[0]
        spot = float(row["close"])
        vix_val = float(row["india_vix"]) if pd.notna(row["india_vix"]) else None

        iv_src = DEFAULT_IV_SOURCE[sym]
        if iv_src == "india_vix":
            iv_val = vix_val
        else:
            iv_m = float(d_sub["iv_30d_monthly"].iloc[0]) if (not d_sub.empty and pd.notna(d_sub["iv_30d_monthly"].iloc[0])) else np.nan
            if not math.isfinite(iv_m) and not d_sub.empty and "iv_30d_interp" in d_sub.columns and pd.notna(d_sub["iv_30d_interp"].iloc[0]):
                iv_m = float(d_sub["iv_30d_interp"].iloc[0])
            iv_val = iv_m if math.isfinite(iv_m) else None

        feats = {
            "log_v_d": float(row["cc_log_v_d"]),
            "log_v_w": float(row["cc_log_v_w"]),
            "log_v_m": float(row["cc_log_v_m"]),
            "log_vix": float(row["log_vix"]),
        }

        for h in target_horizons:
            f_res = forecast_vol(sym, h, feats, target_proxy="v_cc", model_store=m_store)
            b_res = (
                expected_move_bands(
                    sym, spot, iv_val, h, iv_src,
                    vix=vix_val, calibration=cal, use_regime_specific=use_regime_specific,
                )
                if iv_val is not None
                else None
            )

            hist_vrp = get_vrp_history(m_store["models"][f"{sym}|v_cc|h{h}"], window=vrp_window)
            if sym == "BANKNIFTY":
                v_snap = (
                    vrp_snapshot(
                        vix=vix_val,
                        forecast_rv=f_res["forecast_var"],
                        history=hist_vrp,
                        symbol="BANKNIFTY",
                        iv=iv_val,
                        iv_source="iv_30d_monthly",
                        horizon=h,
                        model_store=m_store,
                    )
                    if iv_val is not None
                    else None
                )
            else:
                v_snap = (
                    vrp_snapshot(
                        vix=vix_val,
                        forecast_rv=f_res["forecast_var"],
                        history=hist_vrp,
                        symbol="NIFTY",
                        iv_source="india_vix",
                        horizon=h,
                        model_store=m_store,
                    )
                    if vix_val is not None
                    else None
                )

            rec = {
                "forecast_date": dt_str,
                "symbol": sym,
                "horizon": h,
                "iv_source": iv_src,
                "spot": spot,
                "iv": iv_val,
                "vix": vix_val,
                "regime": b_res["regime"] if b_res else "unknown",
                "model_name": f_res["model"],
                "target_proxy": f_res["target_proxy"],
                "fit_date": f_res["fit_date"],
                "forecast_var": f_res["forecast_var"],
                "forecast_vol_pct": f_res["forecast_vol_pct"],
                "forecast_log_vol": f_res["forecast_log_vol"],
                "sigma_h": b_res["sigma_h"] if b_res else np.nan,
                "band_68_low": b_res["bands"]["68"]["lower"] if b_res else np.nan,
                "band_68_high": b_res["bands"]["68"]["upper"] if b_res else np.nan,
                "band_90_low": b_res["bands"]["90"]["lower"] if b_res else np.nan,
                "band_90_high": b_res["bands"]["90"]["upper"] if b_res else np.nan,
                "band_95_low": b_res["bands"]["95"]["lower"] if b_res else np.nan,
                "band_95_high": b_res["bands"]["95"]["upper"] if b_res else np.nan,
                "touch_05": b_res["path_touch_rates"]["0.5"] if b_res else np.nan,
                "touch_10": b_res["path_touch_rates"]["1.0"] if b_res else np.nan,
                "touch_15": b_res["path_touch_rates"]["1.5"] if b_res else np.nan,
                "vrp": v_snap["vrp"] if v_snap else np.nan,
                "vrp_percentile": v_snap["percentile"] if v_snap else np.nan,
                "vrp_below_median": v_snap["below_trailing_median"] if v_snap else np.nan,
                "version": int(version),
                "superseded": False,
                "vrp_iv_source": v_snap["iv_source"] if v_snap else np.nan,
                "effective_n": b_res["effective_n"] if b_res else f_res["effective_n"],
                "note": FIXED_NOTE,
            }
            st = append_prediction(rec, log_path=log_path, allow_duplicate=allow_duplicate)
            results.append({"symbol": sym, "horizon": h, "date": dt_str, **st})
    return results


def migrate_prediction_log_banknifty_vrp(
    log_path: Path | str = DEFAULT_LOG_PATH,
    *,
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    calibration_path: Path | str | None = None,
    models_path: Path | str | None = None,
) -> dict:
    """Append-only migration: mark legacy BANKNIFTY VRP rows superseded and append corrected version rows."""
    lp = Path(log_path)
    if not lp.exists() or lp.stat().st_size == 0:
        return {"status": "empty", "superseded_count": 0, "appended": []}

    raw_df = pd.read_csv(lp, dtype={"forecast_date": str, "symbol": str, "iv_source": str, "superseded": str, "vrp_iv_source": str})
    df = _ensure_log_schema(raw_df)
    df["version"] = pd.to_numeric(df["version"], errors="coerce").fillna(1).astype(int)
    sup_bool = df["superseded"].astype(str).str.strip().str.lower() == "true"

    needs_fix = (df["symbol"] == "BANKNIFTY") & (~sup_bool) & (df["vrp_iv_source"].astype(str) != "iv_30d_monthly")
    if not needs_fix.any():
        return {"status": "already_migrated", "superseded_count": 0, "appended": []}

    dates_to_fix = sorted(df.loc[needs_fix, "forecast_date"].astype(str).unique().tolist())
    next_ver = int(df["version"].max()) + 1

    # Preserve all original values verbatim; only set superseded=True on legacy BANKNIFTY rows
    df["superseded"] = np.where(needs_fix, True, sup_bool)
    _atomic_write_csv(df, lp)

    appended = []
    for dt_str in dates_to_fix:
        appended.extend(
            log_predictions_for_date(
                dt_str,
                ohlc_path=ohlc_path,
                daily_path=daily_path,
                cfg_path=cfg_path,
                calibration_path=calibration_path,
                models_path=models_path,
                log_path=lp,
                symbols=["BANKNIFTY"],
                version=next_ver,
                allow_duplicate=False,
            )
        )

    return {
        "status": "migrated",
        "superseded_count": int(needs_fix.sum()),
        "new_version": next_ver,
        "appended": appended,
    }


def migrate_prediction_log_vrp_756_and_long_all(
    log_path: Path | str = DEFAULT_LOG_PATH,
    *,
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    calibration_path: Path | str | None = None,
    models_path: Path | str | None = None,
    target_version: int = 3,
) -> dict:
    """Append-only migration for 756d VRP history and h>=10 all-regime defaults.

    Preserves every existing row's logged strings/numbers byte-for-byte, marks only active rows whose
    vrp_percentile or default h>=10 regime/bands changed as superseded=True, and appends version=3 rows.
    """
    lp = Path(log_path)
    if not lp.exists() or lp.stat().st_size == 0:
        return {"status": "empty", "superseded_count": 0, "appended": []}

    raw_df = pd.read_csv(lp, dtype=str, keep_default_na=False)
    df = _ensure_log_schema(raw_df)
    sup_mask = df["superseded"].astype(str).str.strip().str.lower() == "true"
    active_idx = [i for i in df.index if not sup_mask.iloc[i]]
    if not active_idx:
        return {"status": "no_active_rows", "superseded_count": 0, "appended": []}

    cfg = load_research_config(cfg_path)
    ohlc = pd.read_parquet(ohlc_path or cfg["paths"]["index_ohlc_vix_path"])
    sa_path = daily_path or (DEFAULT_DAILY_FEATURES_PATH if DEFAULT_DAILY_FEATURES_PATH.exists() else cfg["paths"]["daily_index_step_a_path"])
    daily = pd.read_parquet(sa_path)
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])
    cal = load_calibration(calibration_path)
    m_store = load_model_store(models_path)

    rows_to_supersede: list[int] = []
    targets_to_append: list[tuple[str, str, int]] = []

    for i in active_idx:
        f_date = str(df.at[i, "forecast_date"])[:10]
        sym = str(df.at[i, "symbol"])
        h = int(float(df.at[i, "horizon"]))
        dt = pd.Timestamp(f_date)

        panel = build_causal_m4a_features(ohlc, sym, cfg, max_date=dt)
        row_df = panel[panel["trade_date"] == dt]
        if row_df.empty:
            continue
        row = row_df.iloc[0]
        spot = float(row["close"])
        vix_val = float(row["india_vix"]) if pd.notna(row["india_vix"]) else None
        iv_src = DEFAULT_IV_SOURCE[sym]
        if iv_src == "india_vix":
            iv_val = vix_val
        else:
            d_sub = daily[(daily["symbol"] == sym) & (daily["trade_date"] == dt)]
            iv_m = float(d_sub["iv_30d_monthly"].iloc[0]) if (not d_sub.empty and pd.notna(d_sub["iv_30d_monthly"].iloc[0])) else np.nan
            iv_val = iv_m if math.isfinite(iv_m) else None
        if iv_val is None:
            continue

        feats = {
            "log_v_d": float(row["cc_log_v_d"]),
            "log_v_w": float(row["cc_log_v_w"]),
            "log_v_m": float(row["cc_log_v_m"]),
            "log_vix": float(row["log_vix"]),
        }
        f_res = forecast_vol(sym, h, feats, target_proxy="v_cc", model_store=m_store)
        b_res = expected_move_bands(sym, spot, iv_val, h, iv_src, vix=vix_val, calibration=cal)
        hist_756 = get_vrp_history(m_store["models"][f"{sym}|v_cc|h{h}"], window=VRP_HISTORY_DAYS)
        v_snap = (
            vrp_snapshot(
                vix=vix_val, forecast_rv=f_res["forecast_var"], history=hist_756,
                symbol="BANKNIFTY", iv=iv_val, iv_source="iv_30d_monthly", horizon=h, model_store=m_store,
            )
            if sym == "BANKNIFTY"
            else vrp_snapshot(
                vix=vix_val, forecast_rv=f_res["forecast_var"], history=hist_756,
                symbol="NIFTY", iv_source="india_vix", horizon=h, model_store=m_store,
            )
        )

        old_pct_str = str(df.at[i, "vrp_percentile"]).strip()
        old_pct = float(old_pct_str) if old_pct_str != "" else np.nan
        old_reg = str(df.at[i, "regime"]).strip()
        pct_changed = (not math.isfinite(old_pct)) or (abs(v_snap["percentile"] - old_pct) > 1e-9)
        regime_changed = old_reg != b_res["regime"]
        if pct_changed or regime_changed:
            rows_to_supersede.append(i)
            targets_to_append.append((f_date, sym, h))

    if not rows_to_supersede:
        return {"status": "already_migrated", "superseded_count": 0, "appended": []}

    # Keep all other columns on existing rows byte-for-byte untouched; only mark superseded=True
    df.loc[rows_to_supersede, "superseded"] = "True"
    _atomic_write_csv(df, lp)

    max_ver = int(pd.to_numeric(df["version"], errors="coerce").fillna(1).max())
    ver = max(int(target_version), max_ver + 1)
    appended = []
    for f_date, sym, h in targets_to_append:
        appended.extend(
            log_predictions_for_date(
                f_date,
                ohlc_path=ohlc_path,
                daily_path=daily_path,
                cfg_path=cfg_path,
                calibration_path=calibration_path,
                models_path=models_path,
                log_path=lp,
                symbols=[sym],
                horizons=[h],
                vrp_window=VRP_HISTORY_DAYS,
                version=ver,
                allow_duplicate=False,
            )
        )

    return {
        "status": "migrated",
        "superseded_count": len(rows_to_supersede),
        "new_version": ver,
        "appended": appended,
    }


def initialize_log_from_close(close_date: str = "2026-12-11", log_path: Path | str = DEFAULT_LOG_PATH) -> list[dict]:
    """Initialize prediction_log.csv cleanly from the 2026-12-11 close."""
    return log_predictions_for_date(close_date, log_path=log_path)


if __name__ == "__main__":
    mig = migrate_prediction_log_vrp_756_and_long_all()
    print("Step 6 migration status:", mig)
