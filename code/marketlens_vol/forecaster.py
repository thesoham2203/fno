"""Public forecasting, expected-move bands, and VRP analytics API for marketlens_vol."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Mapping, Optional

import numpy as np

from .calibrator import (
    DEFAULT_CALIBRATION_PATH,
    DEFAULT_MODELS_PATH,
    FIXED_NOTE,
    LONG_HORIZON_ALL_REGIME_MIN_H,
    SPARSE_PRIOR_N,
    VRP_HISTORY_DAYS,
    VRP_LEGACY_HISTORY_DAYS,
    calibration_key,
    shrink_multiplier,
)

VALID_HORIZONS = (1, 5, 10, 21)
DEFAULT_IV_SOURCE = {"NIFTY": "india_vix", "BANKNIFTY": "iv_30d_monthly"}


@lru_cache(maxsize=4)
def _load_json_cached(path_str: str) -> dict:
    with Path(path_str).open("r", encoding="utf-8") as f:
        return json.load(f)


def clear_caches() -> None:
    _load_json_cached.cache_clear()


def load_calibration(path: Path | str | None = None) -> dict:
    p = str(Path(path or DEFAULT_CALIBRATION_PATH).resolve())
    return _load_json_cached(p)


def load_model_store(path: Path | str | None = None) -> dict:
    p = str(Path(path or DEFAULT_MODELS_PATH).resolve())
    return _load_json_cached(p)


def _select_regime(vix: Optional[float], cal: dict) -> str:
    if vix is None or (isinstance(vix, float) and math.isnan(vix)):
        return "all"
    thr = cal.get("regime_thresholds", {"low_lt": 13.0, "high_gt": 20.0})
    v = float(vix)
    if v < float(thr["low_lt"]):
        return "vix_lt_13"
    if v <= float(thr["high_gt"]):
        return "vix_13_20"
    return "vix_gt_20"


def get_vrp_history(model_entry: Mapping[str, object], window: int = VRP_HISTORY_DAYS) -> list[float]:
    """Select stored VRP history tail (default 756 trading days; 252-day series remains available)."""
    win = int(window)
    if win == VRP_HISTORY_DAYS:
        if "vrp_history_tail_756" in model_entry:
            return list(model_entry["vrp_history_tail_756"])  # type: ignore[arg-type]
        return list(model_entry["vrp_history_tail_252"])  # type: ignore[arg-type]
    if win == VRP_LEGACY_HISTORY_DAYS:
        if "vrp_history_tail_252" in model_entry:
            return list(model_entry["vrp_history_tail_252"])  # type: ignore[arg-type]
        if "vrp_history_tail_756" in model_entry:
            return list(model_entry["vrp_history_tail_756"])[-VRP_LEGACY_HISTORY_DAYS:]  # type: ignore[arg-type]
    raise ValueError(f"Unsupported vrp_window={window}; choose {VRP_HISTORY_DAYS} or {VRP_LEGACY_HISTORY_DAYS}.")


def expected_move_bands(
    symbol: str,
    spot: float,
    iv: float,
    h: int,
    iv_source: Optional[str] = None,
    *,
    vix: Optional[float] = None,
    calibration: Optional[dict | Path | str] = None,
    use_regime_specific: Optional[bool] = None,
) -> dict:
    """Compute empirically calibrated 68%, 90%, and 95% expected-move bands + path touch rates.

    Args:
        symbol: 'NIFTY' or 'BANKNIFTY'.
        spot: Current underlying spot/close level (> 0).
        iv: Annualized implied volatility in % points (e.g., 14.5 means 14.5%).
        h: Horizon in trading days (1, 5, 10, or 21).
        iv_source: 'india_vix' (NIFTY default) or 'iv_30d_monthly' (BANKNIFTY default).
        vix: Optional current India VIX (%) for regime classification.
        calibration: Optional loaded calibration dict or path to calibration.json.
        use_regime_specific: If None (default), uses VIX-regime multipliers for h < 10 and all-regime for h >= 10.
            Pass True to force regime-specific lookup at h >= 10 (with sparse shrinkage if eff_n < 100),
            or False to force all-regime lookup for all horizons.
    """
    sym = str(symbol).upper()
    if sym not in ("NIFTY", "BANKNIFTY"):
        raise ValueError(f"Unsupported symbol: {symbol}")
    h_int = int(h)
    if h_int not in VALID_HORIZONS:
        raise ValueError(f"Horizon h={h} must be one of {VALID_HORIZONS}")
    spot_f, iv_f = float(spot), float(iv)
    if not (math.isfinite(spot_f) and spot_f > 0):
        raise ValueError(f"spot must be finite and > 0, got {spot}")
    if not (math.isfinite(iv_f) and iv_f > 0):
        raise ValueError(f"iv must be finite and > 0, got {iv}")

    iv_src = iv_source or DEFAULT_IV_SOURCE[sym]
    cal = calibration if isinstance(calibration, dict) else load_calibration(calibration)
    vix_regime = _select_regime(vix if vix is not None else (iv_f if iv_src == "india_vix" else None), cal)
    if use_regime_specific is True:
        regime = vix_regime
        regime_policy = "regime_specific_forced"
    elif use_regime_specific is False:
        regime = "all"
        regime_policy = "all_regime_forced"
    elif h_int >= LONG_HORIZON_ALL_REGIME_MIN_H:
        regime = "all"
        regime_policy = "all_regime_default_h_ge_10"
    else:
        regime = vix_regime
        regime_policy = "regime_default_h_lt_10"

    key = calibration_key(sym, iv_src, h_int, regime)
    if key not in cal["entries"]:
        raise KeyError(f"Calibration entry missing for key={key}")

    entry = cal["entries"][key]
    all_entry = cal["entries"][calibration_key(sym, iv_src, h_int, "all")]
    raw_mult = entry.get("multipliers_raw", entry["multipliers"])
    all_mult = all_entry.get("multipliers_raw", all_entry["multipliers"])
    eff_n = float(entry["effective_n"])
    prior_n = float(cal.get("sparse_prior_n", SPARSE_PRIOR_N))
    shrinkage_applied = (regime != "all") and (eff_n < prior_n)
    warning_msg = (
        f"Sparse regime '{regime}' (effective_n={eff_n} < {int(prior_n)}); "
        f"multipliers shrunk toward 'all' prior (weight={int(prior_n)})."
        if shrinkage_applied
        else None
    )

    ann_days = float(cal.get("trading_days_per_year", 252))
    sigma_h = (iv_f / 100.0) * math.sqrt(h_int / ann_days)

    bands = {}
    for conf_pct, mkey in [("68", "k_32pct"), ("90", "k_10pct"), ("95", "k_05pct")]:
        k_raw = float(raw_mult[mkey]) if raw_mult.get(mkey) is not None else None
        k_all = float(all_mult[mkey])
        k_shrunk = shrink_multiplier(k_raw, k_all, eff_n, prior_n)
        k_used = k_shrunk if shrinkage_applied else k_raw
        bands[conf_pct] = {
            "k": k_used,
            "k_raw": k_raw,
            "k_shrunk": k_shrunk,
            "k_all": k_all,
            "lower": spot_f * math.exp(-k_used * sigma_h),
            "upper": spot_f * math.exp(+k_used * sigma_h),
        }

    return {
        "symbol": sym,
        "iv_source": iv_src,
        "horizon": h_int,
        "spot": spot_f,
        "iv": iv_f,
        "vix": float(vix) if vix is not None else (iv_f if iv_src == "india_vix" else None),
        "regime": regime,
        "vix_regime": vix_regime,
        "regime_policy": regime_policy,
        "model": "empirical_exceedance",
        "fit_date": entry["fit_date"],
        "n": entry["n"],
        "effective_n": eff_n,
        "eff_n": eff_n,
        "shrinkage_applied": shrinkage_applied,
        "prior_n": prior_n if shrinkage_applied else None,
        "warning": warning_msg,
        "warnings": [warning_msg] if warning_msg else [],
        "note": FIXED_NOTE,
        "sigma_h": sigma_h,
        "sigma_h_pts": spot_f * (math.exp(sigma_h) - 1.0),
        "bands": bands,
        "path_touch_rates": dict(entry["path_touch_rates"]),
        "sensitivity": dict(entry["sensitivity"]),
    }


def _extract_m4a_features(features: Mapping[str, float]) -> tuple[float, float, float, float]:
    """Extract (log_v_d, log_v_w, log_v_m, log_vix) from either log-vol keys or raw variance/VIX."""
    var_floor = 1e-8
    ann_days = 252.0

    def _get_log_v(log_key: str, var_key: str) -> float:
        if log_key in features and features[log_key] is not None and math.isfinite(float(features[log_key])):
            return float(features[log_key])
        if var_key in features and features[var_key] is not None and math.isfinite(float(features[var_key])):
            return 0.5 * math.log(ann_days * max(float(features[var_key]), var_floor))
        raise ValueError(f"Missing required feature '{log_key}' (or raw '{var_key}')")

    lvd = _get_log_v("log_v_d", "v_d")
    lvw = _get_log_v("log_v_w", "v_w")
    lvm = _get_log_v("log_v_m", "v_m")

    if "log_vix" in features and features["log_vix"] is not None and math.isfinite(float(features["log_vix"])):
        lvix = float(features["log_vix"])
    elif "vix" in features and features["vix"] is not None and float(features["vix"]) > 0:
        lvix = math.log(float(features["vix"]) / 100.0)
    elif "india_vix" in features and features["india_vix"] is not None and float(features["india_vix"]) > 0:
        lvix = math.log(float(features["india_vix"]) / 100.0)
    else:
        raise ValueError("Missing required VIX feature ('log_vix', 'vix', or 'india_vix')")

    return lvd, lvw, lvm, lvix


def forecast_vol(
    symbol: str,
    h: int,
    features: Mapping[str, float],
    *,
    target_proxy: Optional[str] = None,
    model_store: Optional[dict | Path | str] = None,
) -> dict:
    """Forecast annualized volatility & variance using the ablation winner M4a_har_vix."""
    sym = str(symbol).upper()
    if sym not in ("NIFTY", "BANKNIFTY"):
        raise ValueError(f"Unsupported symbol: {symbol}")
    h_int = int(h)
    if h_int not in VALID_HORIZONS:
        raise ValueError(f"Horizon h={h} must be one of {VALID_HORIZONS}")

    store = model_store if isinstance(model_store, dict) else load_model_store(model_store)
    proxy = target_proxy or store.get("default_target_proxy", "v_cc")
    key = f"{sym}|{proxy}|h{h_int}"
    if key not in store["models"]:
        raise KeyError(f"Model entry missing for key={key}")

    m = store["models"][key]
    lvd, lvw, lvm, lvix = _extract_m4a_features(features)
    b0, bd, bw, bm, bv = [float(x) for x in m["beta"]]
    smear = float(m["smear_factor"])

    yhat_log = b0 + bd * lvd + bw * lvw + bm * lvm + bv * lvix
    forecast_var = smear * math.exp(2.0 * yhat_log)
    forecast_vol_pct = math.sqrt(forecast_var) * 100.0
    eff_n = float(m.get("effective_n", round(float(m["n_train"]) / float(h_int), 2)))
    warn_msg = f"Sparse training sample (effective_n={eff_n} < {int(SPARSE_PRIOR_N)})." if eff_n < SPARSE_PRIOR_N else None

    return {
        "symbol": sym,
        "horizon": h_int,
        "model": m["model"],
        "target_proxy": proxy,
        "fit_date": m["fit_date"],
        "n_train": m["n_train"],
        "effective_n": eff_n,
        "eff_n": eff_n,
        "warning": warn_msg,
        "warnings": [warn_msg] if warn_msg else [],
        "note": FIXED_NOTE,
        "forecast_log_vol": yhat_log,
        "forecast_var": forecast_var,
        "forecast_vol_pct": forecast_vol_pct,
        "smear_factor": smear,
    }


def vrp_snapshot(
    vix: Optional[float] = None,
    forecast_rv: float = 0.0,
    history: Iterable[float] = (),
    *,
    symbol: Optional[str] = None,
    iv: Optional[float] = None,
    iv_source: Optional[str] = None,
    horizon: Optional[int] = None,
    fit_date: Optional[str] = None,
    model_name: Optional[str] = None,
    effective_n: Optional[float] = None,
    model_store: Optional[dict | Path | str] = None,
) -> dict:
    """Compute Variance Risk Premium (implied_var - forecast_rv), percentile, and below-median flag.

    For NIFTY, implied variance uses India VIX ('india_vix').
    For BANKNIFTY, implied variance MUST use BANKNIFTY's own iv_30d_monthly (passed via iv=... or iv_source='iv_30d_monthly').
    """
    sym = str(symbol).upper() if symbol is not None else None
    if sym is not None and sym not in ("NIFTY", "BANKNIFTY"):
        raise ValueError(f"Unsupported symbol: {symbol}")

    if sym == "BANKNIFTY":
        if iv_source is not None and iv_source != "iv_30d_monthly":
            raise ValueError(f"BANKNIFTY VRP must use its own iv_30d_monthly, not iv_source='{iv_source}'")
        if iv is not None:
            imp_iv = float(iv)
        elif vix is not None and iv_source == "iv_30d_monthly":
            imp_iv = float(vix)
        else:
            raise ValueError("BANKNIFTY VRP must use its own iv_30d_monthly (pass iv=...); India VIX cannot substitute.")
        resolved_iv_src = "iv_30d_monthly"
        vix_val = float(vix) if (vix is not None and iv is not None) else None
    elif sym == "NIFTY":
        resolved_iv_src = iv_source or "india_vix"
        raw_iv = vix if vix is not None else iv
        if raw_iv is None:
            raise ValueError("NIFTY VRP requires vix (or iv) in percentage points")
        imp_iv = float(raw_iv)
        vix_val = imp_iv
    else:
        raw_iv = iv if iv is not None else vix
        if raw_iv is None:
            raise ValueError("vix or iv must be provided")
        imp_iv = float(raw_iv)
        resolved_iv_src = iv_source or ("iv_30d_monthly" if iv is not None else "india_vix")
        vix_val = float(vix) if vix is not None else None

    frv_f = float(forecast_rv)
    if not (math.isfinite(imp_iv) and imp_iv > 0):
        raise ValueError(f"implied volatility must be finite and > 0, got {imp_iv}")
    if not (math.isfinite(frv_f) and frv_f >= 0):
        raise ValueError(f"forecast_rv must be finite and >= 0, got {forecast_rv}")

    hist_arr = np.asarray(list(history), dtype=float)
    hist_arr = hist_arr[np.isfinite(hist_arr)]
    if len(hist_arr) == 0:
        raise ValueError("history must contain at least one finite VRP observation")

    store: dict = {}
    if isinstance(model_store, dict):
        store = model_store
    elif model_store is not None:
        store = load_model_store(model_store)
    elif DEFAULT_MODELS_PATH.exists():
        store = load_model_store()

    resolved_fit_date = fit_date or store.get("fit_date", "unknown")
    resolved_model = model_name or store.get("selected_model", "M4a_har_vix")
    if effective_n is not None:
        eff_n = float(effective_n)
    elif horizon is not None and int(horizon) > 0:
        eff_n = round(float(len(hist_arr)) / float(int(horizon)), 2)
    else:
        eff_n = float(len(hist_arr))

    imp_var = (imp_iv / 100.0) ** 2
    vrp = imp_var - frv_f
    pct = float(np.mean(hist_arr <= vrp))
    med = float(np.median(hist_arr))
    fvol_pct = math.sqrt(frv_f) * 100.0
    warn_msg = (
        f"Limited VRP history effective sample size (effective_n={eff_n} < {int(SPARSE_PRIOR_N)})."
        if eff_n < SPARSE_PRIOR_N
        else None
    )

    return {
        "symbol": sym,
        "iv_source": resolved_iv_src,
        "implied_vol": imp_iv,
        "vix": vix_val,
        "implied_var": imp_var,
        "forecast_rv": frv_f,
        "forecast_vol_pct": fvol_pct,
        "vrp": vrp,
        "vol_spread_pct": imp_iv - fvol_pct,
        "percentile": pct,
        "percentile_pct": pct * 100.0,
        "trailing_median": med,
        "below_trailing_median": bool(vrp < med),
        "history_n": int(len(hist_arr)),
        "effective_n": eff_n,
        "eff_n": eff_n,
        "fit_date": resolved_fit_date,
        "model": resolved_model,
        "warning": warn_msg,
        "warnings": [warn_msg] if warn_msg else [],
        "note": FIXED_NOTE,
    }
