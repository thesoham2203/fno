"""Calibration & production M4a_har_vix fitting module for marketlens_vol.

Builds:
  - calibration.json: multipliers (32%, 10%, 5%) & path-touch rates (+-0.5/1/1.5 sigma_h)
    per (symbol, iv_source, horizon, regime) fitted on all realized data <= latest date,
    with fit_date, n, effective_n (= n / h), and sensitivity excl_2020 & excl_2026.
  - models.json: M4a_har_vix OLS coefficients & Duan smearing factors fitted on all realized
    data >= vix_train_start with target_end <= latest date (zero lookahead).
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import yaml

PKG_DIR = Path(__file__).resolve().parent
DEFAULT_RESEARCH_CFG = Path(r"D:\fno\research\config.yaml")
DEFAULT_CALIBRATION_PATH = PKG_DIR / "calibration.json"
DEFAULT_MODELS_PATH = PKG_DIR / "models.json"
DEFAULT_DAILY_FEATURES_PATH = PKG_DIR / "data" / "daily_index_with_monthly_iv.parquet"

TOUCH_LEVELS = [0.5, 1.0, 1.5]
CALIB_SPECS = [
    ("NIFTY", "india_vix"),
    ("NIFTY", "iv_30d_monthly"),
    ("BANKNIFTY", "iv_30d_monthly"),
]
SPARSE_PRIOR_N = 100.0
VRP_HISTORY_DAYS = 756
VRP_LEGACY_HISTORY_DAYS = 252
LONG_HORIZON_ALL_REGIME_MIN_H = 10
FIXED_NOTE = "EOD-based, ATM implied volatility only; not a trading signal"


def shrink_multiplier(
    k_regime: Optional[float],
    k_all: Optional[float],
    eff_n: float,
    prior_n: float = SPARSE_PRIOR_N,
) -> Optional[float]:
    """Empirical-Bayes shrinkage of regime multiplier toward all-regime prior when eff_n < prior_n."""
    if k_all is None:
        return None
    if eff_n <= 0 or k_regime is None:
        return float(k_all)
    if eff_n >= prior_n:
        return float(k_regime)
    return float((eff_n * float(k_regime) + prior_n * float(k_all)) / (eff_n + prior_n))


def load_research_config(cfg_path: Path | str = DEFAULT_RESEARCH_CFG) -> dict:
    with Path(cfg_path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def compute_config_hash(cfg_path: Path | str = DEFAULT_RESEARCH_CFG) -> str:
    return hashlib.sha256(Path(cfg_path).read_bytes()).hexdigest()


def classify_vix_regime(vix: Optional[float], cfg: dict) -> str:
    if vix is None or (isinstance(vix, float) and math.isnan(vix)):
        return "all"
    low_lt = float(cfg["evaluation"]["vix_regimes"]["low_lt"])
    high_gt = float(cfg["evaluation"]["vix_regimes"]["high_gt"])
    if float(vix) < low_lt:
        return "vix_lt_13"
    if float(vix) <= high_gt:
        return "vix_13_20"
    return "vix_gt_20"


def _compute_realized_z_and_hl(
    ohlc: pd.DataFrame,
    daily: pd.DataFrame,
    symbol: str,
    iv_source: str,
    h: int,
    max_date: Optional[pd.Timestamp] = None,
) -> pd.DataFrame:
    """Compute strictly realized z and High/Low max excursion through max_date."""
    o = ohlc[ohlc["symbol"] == symbol].copy()
    o["trade_date"] = pd.to_datetime(o["trade_date"]).astype("datetime64[ns]")
    o = o.sort_values("trade_date")
    if max_date is not None:
        max_dt_ns = pd.Timestamp(max_date)
        o = o.loc[o["trade_date"] <= max_dt_ns].copy()
    vix_series = (
        ohlc[ohlc["symbol"] == "NIFTY"][["trade_date", "vix_close"]]
        .rename(columns={"vix_close": "india_vix"})
        .copy()
    )
    vix_series["trade_date"] = pd.to_datetime(vix_series["trade_date"]).astype("datetime64[ns]")
    if max_date is not None:
        vix_series = vix_series[vix_series["trade_date"] <= max_dt_ns]
    o = o.merge(vix_series, on="trade_date", how="left")

    d = daily[daily["symbol"] == symbol][["trade_date", "iv_30d_monthly"]].copy()
    d["trade_date"] = pd.to_datetime(d["trade_date"]).astype("datetime64[ns]")
    if max_date is not None:
        d = d[d["trade_date"] <= max_dt_ns]
    df = o.merge(d, on="trade_date", how="left").sort_values("trade_date").reset_index(drop=True)

    df["iv_used"] = df["india_vix"] if iv_source == "india_vix" else df["iv_30d_monthly"]
    fut_close = df["close"].shift(-h)
    target_end = df["trade_date"].shift(-h)
    max_high = df["high"].rolling(h, min_periods=h).max().shift(-h)
    min_low = df["low"].rolling(h, min_periods=h).min().shift(-h)

    sigma_h = (df["iv_used"] / 100.0) * math.sqrt(h / 252.0)
    valid = (
        df["iv_used"].notna()
        & (df["iv_used"] > 0)
        & fut_close.notna()
        & sigma_h.notna()
        & (sigma_h > 0)
    )
    if max_date is not None:
        valid = valid & (target_end <= max_date)

    sub = df.loc[valid, ["trade_date", "close", "india_vix", "iv_used"]].copy()
    sub["target_end"] = target_end.loc[valid].values
    sub["sigma_h"] = sigma_h.loc[valid].values
    sub["z"] = np.abs(np.log(fut_close.loc[valid].values / sub["close"].values)) / sub["sigma_h"].values

    mh = max_high.loc[valid].values
    ml = min_low.loc[valid].values
    valid_hl = np.isfinite(mh) & np.isfinite(ml) & (mh > 0) & (ml > 0)
    sub["hl_max_z"] = np.where(
        valid_hl,
        np.maximum(np.log(mh / sub["close"].values), np.log(sub["close"].values / ml)) / sub["sigma_h"].values,
        np.nan,
    )
    sub["year"] = sub["trade_date"].dt.year
    return sub.reset_index(drop=True)


def _summarize_entry(
    g: pd.DataFrame,
    h: int,
    fit_date_str: str,
    regime: str = "all",
    all_raw_mult: Optional[dict] = None,
    all_sens_mult: Optional[dict] = None,
    prior_n: float = SPARSE_PRIOR_N,
) -> dict:
    z = g["z"].values
    n = int(len(g))
    eff_n = round(n / float(h), 2) if n > 0 else 0.0
    is_sparse = (regime != "all") and (eff_n < prior_n)

    def _apply_shrink(raw_m: Optional[dict], prior_m: Optional[dict]) -> dict:
        if raw_m is None:
            raw_m = {"k_32pct": None, "k_10pct": None, "k_05pct": None}
        if not is_sparse or prior_m is None:
            return dict(raw_m)
        return {
            k: round(val, 6) if (val := shrink_multiplier(raw_m.get(k), prior_m.get(k), eff_n, prior_n)) is not None else None
            for k in ("k_32pct", "k_10pct", "k_05pct")
        }

    if n == 0:
        shrunk_empty = _apply_shrink(None, all_raw_mult)
        return {
            "fit_date": fit_date_str,
            "n": 0,
            "effective_n": 0.0,
            "shrinkage_applied": is_sparse,
            "prior_n": float(prior_n) if is_sparse else None,
            "warning": (
                f"Sparse regime '{regime}' (effective_n=0.0 < {int(prior_n)}); multipliers shrunk toward 'all' prior (weight={int(prior_n)})."
                if is_sparse
                else None
            ),
            "multipliers": shrunk_empty,
            "multipliers_raw": {"k_32pct": None, "k_10pct": None, "k_05pct": None},
            "multipliers_shrunk": shrunk_empty,
            "path_touch_rates": {"0.5": None, "1.0": None, "1.5": None},
            "sensitivity": {"excl_2020": None, "excl_2026": None},
        }
    hl = g["hl_max_z"].dropna().values
    raw_mult = {
        "k_32pct": round(float(np.quantile(z, 0.68)), 6),
        "k_10pct": round(float(np.quantile(z, 0.90)), 6),
        "k_05pct": round(float(np.quantile(z, 0.95)), 6),
    }
    shrunk_mult = _apply_shrink(raw_mult, all_raw_mult)
    touch = {
        str(m): round(float(np.mean(hl > m)), 6) if len(hl) > 0 else None
        for m in TOUCH_LEVELS
    }

    sens = {}
    for label, yr_excl in [("excl_2020", 2020), ("excl_2026", 2026)]:
        sg = g[g["year"] != yr_excl]
        sn = int(len(sg))
        if sn > 0:
            sz = sg["z"].values
            s_eff = round(sn / float(h), 2)
            s_raw = {
                "k_32pct": round(float(np.quantile(sz, 0.68)), 6),
                "k_10pct": round(float(np.quantile(sz, 0.90)), 6),
                "k_05pct": round(float(np.quantile(sz, 0.95)), 6),
            }
            prior_s = (all_sens_mult or {}).get(label)
            s_sparse = (regime != "all") and (s_eff < prior_n) and (prior_s is not None)
            sens_entry = {
                "n": sn,
                "effective_n": s_eff,
                "k_32pct": s_raw["k_32pct"],
                "k_10pct": s_raw["k_10pct"],
                "k_05pct": s_raw["k_05pct"],
                "k_32pct_shrunk": round(shrink_multiplier(s_raw["k_32pct"], prior_s["k_32pct"], s_eff, prior_n), 6) if s_sparse else s_raw["k_32pct"],
                "k_10pct_shrunk": round(shrink_multiplier(s_raw["k_10pct"], prior_s["k_10pct"], s_eff, prior_n), 6) if s_sparse else s_raw["k_10pct"],
                "k_05pct_shrunk": round(shrink_multiplier(s_raw["k_05pct"], prior_s["k_05pct"], s_eff, prior_n), 6) if s_sparse else s_raw["k_05pct"],
            }
            sens[label] = sens_entry
        else:
            sens[label] = None

    warning_msg = (
        f"Sparse regime '{regime}' (effective_n={eff_n} < {int(prior_n)}); multipliers shrunk toward 'all' prior (weight={int(prior_n)})."
        if is_sparse
        else None
    )

    return {
        "fit_date": fit_date_str,
        "n": n,
        "effective_n": eff_n,
        "shrinkage_applied": is_sparse,
        "prior_n": float(prior_n) if is_sparse else None,
        "warning": warning_msg,
        "multipliers": shrunk_mult,
        "multipliers_raw": raw_mult,
        "multipliers_shrunk": shrunk_mult,
        "path_touch_rates": touch,
        "sensitivity": sens,
    }


def calibration_key(symbol: str, iv_source: str, horizon: int, regime: str) -> str:
    return f"{symbol}|{iv_source}|h{int(horizon)}|{regime}"


def build_calibration_dict(
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    as_of_date: Optional[str | pd.Timestamp] = None,
) -> dict:
    """Build complete calibration dictionary on all realized data through as_of_date (default latest)."""
    cfg = load_research_config(cfg_path)
    ohlc = pd.read_parquet(ohlc_path or cfg["paths"]["index_ohlc_vix_path"])
    sa_path = daily_path or (DEFAULT_DAILY_FEATURES_PATH if DEFAULT_DAILY_FEATURES_PATH.exists() else cfg["paths"]["daily_index_step_a_path"])
    daily = pd.read_parquet(sa_path)
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    max_dt = pd.Timestamp(as_of_date) if as_of_date is not None else ohlc["trade_date"].max()
    fit_date_str = max_dt.strftime("%Y-%m-%d")
    low_lt = float(cfg["evaluation"]["vix_regimes"]["low_lt"])
    high_gt = float(cfg["evaluation"]["vix_regimes"]["high_gt"])

    entries = {}
    for sym, ivs in CALIB_SPECS:
        for h in [int(x) for x in cfg["target"]["horizons"]]:
            df_z = _compute_realized_z_and_hl(ohlc, daily, sym, ivs, h, max_date=max_dt)
            all_entry = _summarize_entry(df_z, h, fit_date_str, regime="all")
            entries[calibration_key(sym, ivs, h, "all")] = all_entry
            for rname, rmask in [
                ("vix_lt_13", df_z["india_vix"] < low_lt),
                ("vix_13_20", (df_z["india_vix"] >= low_lt) & (df_z["india_vix"] <= high_gt)),
                ("vix_gt_20", df_z["india_vix"] > high_gt),
            ]:
                entries[calibration_key(sym, ivs, h, rname)] = _summarize_entry(
                    df_z.loc[rmask],
                    h,
                    fit_date_str,
                    regime=rname,
                    all_raw_mult=all_entry["multipliers_raw"],
                    all_sens_mult=all_entry["sensitivity"],
                )

    return {
        "fit_date": fit_date_str,
        "last_rebuild_month": fit_date_str[:7],
        "config_hash": compute_config_hash(cfg_path),
        "trading_days_per_year": int(cfg["target"]["trading_days_per_year"]),
        "regime_thresholds": {"low_lt": low_lt, "high_gt": high_gt},
        "sparse_prior_n": SPARSE_PRIOR_N,
        "note": FIXED_NOTE,
        "entries": entries,
    }


def save_calibration_json(
    out_path: Path | str = DEFAULT_CALIBRATION_PATH,
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    as_of_date: Optional[str | pd.Timestamp] = None,
) -> dict:
    cal = build_calibration_dict(ohlc_path=ohlc_path, daily_path=daily_path, cfg_path=cfg_path, as_of_date=as_of_date)
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(cal, indent=2) + "\n", encoding="utf-8")
    return cal


def build_causal_m4a_features(
    ohlc: pd.DataFrame,
    symbol: str,
    cfg: dict,
    max_date: Optional[pd.Timestamp] = None,
) -> pd.DataFrame:
    """Compute strictly causal daily variance & M4a_har_vix features (HAR + log VIX)."""
    o = ohlc[ohlc["symbol"] == symbol].copy()
    o["trade_date"] = pd.to_datetime(o["trade_date"]).astype("datetime64[ns]")
    o = o.sort_values("trade_date")
    if max_date is not None:
        max_dt_ns = pd.Timestamp(max_date)
        o = o[o["trade_date"] <= max_dt_ns].copy()
    vix_df = ohlc[ohlc["symbol"] == "NIFTY"][["trade_date", "vix_close"]].rename(columns={"vix_close": "india_vix"}).copy()
    vix_df["trade_date"] = pd.to_datetime(vix_df["trade_date"]).astype("datetime64[ns]")
    if max_date is not None:
        vix_df = vix_df[vix_df["trade_date"] <= max_dt_ns]

    df = o.merge(vix_df, on="trade_date", how="left").sort_values("trade_date").reset_index(drop=True)
    var_floor = float(cfg["target"]["var_floor"])
    ann_days = float(cfg["target"]["trading_days_per_year"])
    d_lag = int(cfg["features"]["har_lags"]["daily"])
    w_lag = int(cfg["features"]["har_lags"]["weekly"])
    m_lag = int(cfg["features"]["har_lags"]["monthly"])

    df["prev_close"] = df["close"].shift(1)
    valid_open = df["open"].notna() & df["prev_close"].notna() & (df["open"] > 0) & (df["prev_close"] > 0)
    df["overnight_gap"] = np.where(valid_open, np.log(df["open"] / df["prev_close"]), np.nan)

    df["v_cc"] = np.where(df["log_return"].notna(), np.maximum(df["log_return"] ** 2, var_floor), np.nan)
    v_gk_raw = (df["overnight_gap"] ** 2) + df["garman_klass_var"]
    df["v_oc_gk"] = np.where(v_gk_raw.notna(), np.maximum(v_gk_raw, var_floor), np.nan)

    for p_name in ("v_cc", "v_oc_gk"):
        pfx = "cc" if p_name == "v_cc" else "gk"
        df[f"{pfx}_log_v_d"] = 0.5 * np.log(ann_days * df[p_name].rolling(d_lag, min_periods=d_lag).mean())
        df[f"{pfx}_log_v_w"] = 0.5 * np.log(ann_days * df[p_name].rolling(w_lag, min_periods=w_lag).mean())
        df[f"{pfx}_log_v_m"] = 0.5 * np.log(ann_days * df[p_name].rolling(m_lag, min_periods=m_lag).mean())
        for h in [int(x) for x in cfg["target"]["horizons"]]:
            fwd_var = ann_days * df[p_name].rolling(h, min_periods=h).mean().shift(-h)
            df[f"{pfx}_V_h{h}"] = fwd_var
            df[f"{pfx}_y_h{h}"] = 0.5 * np.log(fwd_var)

    df["log_vix"] = np.where(df["india_vix"].notna() & (df["india_vix"] > 0), np.log(df["india_vix"] / 100.0), np.nan)
    for h in [int(x) for x in cfg["target"]["horizons"]]:
        df[f"target_end_h{h}"] = df["trade_date"].shift(-h)
    return df


def fit_and_save_production_models(
    out_path: Path | str = DEFAULT_MODELS_PATH,
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    as_of_date: Optional[str | pd.Timestamp] = None,
) -> dict:
    """Fit winning ablation model (M4a_har_vix) through as_of_date; build causal own-IV minus forecast-RV VRP history."""
    cfg = load_research_config(cfg_path)
    ohlc = pd.read_parquet(ohlc_path or cfg["paths"]["index_ohlc_vix_path"])
    sa_path = daily_path or (DEFAULT_DAILY_FEATURES_PATH if DEFAULT_DAILY_FEATURES_PATH.exists() else cfg["paths"]["daily_index_step_a_path"])
    daily = pd.read_parquet(sa_path)
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"]).astype("datetime64[ns]")
    daily["trade_date"] = pd.to_datetime(daily["trade_date"]).astype("datetime64[ns]")

    max_dt = pd.Timestamp(as_of_date) if as_of_date is not None else ohlc["trade_date"].max()
    fit_date_str = max_dt.strftime("%Y-%m-%d")
    vix_start = pd.Timestamp(cfg["split"]["vix_train_start"])

    models = {}
    for sym in [cfg["symbols"]["primary"], cfg["symbols"]["secondary"]]:
        panel = build_causal_m4a_features(ohlc, sym, cfg, max_date=max_dt)
        d_sub = daily[(daily["symbol"] == sym) & (daily["trade_date"] <= max_dt)][["trade_date", "iv_30d_monthly"]].copy()
        panel = panel.merge(d_sub, on="trade_date", how="left").sort_values("trade_date").reset_index(drop=True)
        vrp_iv_src = "india_vix" if sym == "NIFTY" else "iv_30d_monthly"
        panel["own_iv"] = panel["india_vix"] if sym == "NIFTY" else panel["iv_30d_monthly"]

        for p_name, pfx in [("v_cc", "cc"), ("v_oc_gk", "gk")]:
            fcols = [f"{pfx}_log_v_d", f"{pfx}_log_v_w", f"{pfx}_log_v_m", "log_vix"]
            for h in [int(x) for x in cfg["target"]["horizons"]]:
                y_col = f"{pfx}_y_h{h}"
                end_col = f"target_end_h{h}"
                tr = panel[
                    (panel["trade_date"] >= vix_start)
                    & (panel[end_col] <= max_dt)
                    & panel[y_col].notna()
                    & panel[fcols].notna().all(axis=1)
                ]
                X = np.column_stack([np.ones(len(tr)), tr[fcols].values])
                y = tr[y_col].values
                beta, *_ = np.linalg.lstsq(X, y, rcond=None)
                yhat = X @ beta
                smear = float(np.mean(np.exp(2.0 * (y - yhat))))

                # Trailing ex-ante VRP history strictly prior to fit_date: (own_iv / 100)^2 - forecast_rv
                hist_df = panel[
                    (panel["trade_date"] >= vix_start)
                    & (panel["trade_date"] < max_dt)
                    & panel[fcols].notna().all(axis=1)
                    & panel["own_iv"].notna()
                    & (panel["own_iv"] > 0)
                ]
                X_h = np.column_stack([np.ones(len(hist_df)), hist_df[fcols].values])
                fvar_h = smear * np.exp(2.0 * (X_h @ beta))
                vrp_hist = ((hist_df["own_iv"].values / 100.0) ** 2) - fvar_h

                key = f"{sym}|{p_name}|h{h}"
                models[key] = {
                    "model": "M4a_har_vix",
                    "symbol": sym,
                    "target_proxy": p_name,
                    "horizon": h,
                    "fit_date": fit_date_str,
                    "train_start": vix_start.strftime("%Y-%m-%d"),
                    "n_train": int(len(tr)),
                    "effective_n": round(float(len(tr)) / float(h), 2),
                    "feature_names": ["intercept", "log_v_d", "log_v_w", "log_v_m", "log_vix"],
                    "beta": [float(b) for b in beta],
                    "smear_factor": smear,
                    "vrp_iv_source": vrp_iv_src,
                    "vrp_definition": "own_iv_var_minus_forecast_rv",
                    "vrp_history_tail_756": [round(float(x), 8) for x in vrp_hist[-VRP_HISTORY_DAYS:]],
                    "vrp_history_tail_252": [round(float(x), 8) for x in vrp_hist[-VRP_LEGACY_HISTORY_DAYS:]],
                }

    payload = {
        "fit_date": fit_date_str,
        "selected_model": "M4a_har_vix",
        "default_target_proxy": "v_cc",
        "vrp_default_history_days": VRP_HISTORY_DAYS,
        "vrp_available_history_days": [VRP_LEGACY_HISTORY_DAYS, VRP_HISTORY_DAYS],
        "config_hash": compute_config_hash(cfg_path),
        "note": FIXED_NOTE,
        "models": models,
    }
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    cal = save_calibration_json()
    mods = fit_and_save_production_models()
    print(f"Saved calibration.json (fit_date={cal['fit_date']}, entries={len(cal['entries'])})")
    print(f"Saved models.json (fit_date={mods['fit_date']}, models={len(mods['models'])})")
