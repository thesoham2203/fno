"""One-screen CLI dashboard for marketlens_vol: python -m marketlens_vol.report --symbol NIFTY|BANKNIFTY."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Optional

import pandas as pd

from .calibrator import (
    DEFAULT_CALIBRATION_PATH,
    DEFAULT_DAILY_FEATURES_PATH,
    DEFAULT_MODELS_PATH,
    DEFAULT_RESEARCH_CFG,
    FIXED_NOTE,
    VRP_HISTORY_DAYS,
    VRP_LEGACY_HISTORY_DAYS,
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


def generate_symbol_report(
    symbol: str,
    date: Optional[str | pd.Timestamp] = None,
    *,
    vrp_window: int = VRP_HISTORY_DAYS,
    use_regime_specific_long: bool = False,
    ohlc_path: Path | str | None = None,
    daily_path: Path | str | None = None,
    cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    calibration_path: Path | str = DEFAULT_CALIBRATION_PATH,
    models_path: Path | str = DEFAULT_MODELS_PATH,
) -> dict:
    """Build a compact one-screen EOD volatility, expected-move band, and VRP summary for NIFTY or BANKNIFTY."""
    sym = str(symbol).upper()
    if sym not in ("NIFTY", "BANKNIFTY"):
        raise ValueError(f"Unsupported symbol: {symbol}. Choose NIFTY or BANKNIFTY.")

    cfg = load_research_config(cfg_path)
    ohlc = pd.read_parquet(ohlc_path or cfg["paths"]["index_ohlc_vix_path"])
    sa_path = daily_path or (DEFAULT_DAILY_FEATURES_PATH if DEFAULT_DAILY_FEATURES_PATH.exists() else cfg["paths"]["daily_index_step_a_path"])
    daily = pd.read_parquet(sa_path)
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    sym_dates = ohlc.loc[ohlc["symbol"] == sym, "trade_date"]
    dt = pd.Timestamp(date) if date is not None else pd.Timestamp(sym_dates.max())
    dt_str = dt.strftime("%Y-%m-%d")

    panel = build_causal_m4a_features(ohlc, sym, cfg, max_date=dt)
    row_df = panel[panel["trade_date"] == dt]
    if row_df.empty:
        raise ValueError(f"No OHLC record for {sym} on {dt_str}")
    row = row_df.iloc[0]

    spot = float(row["close"])
    vix_val = float(row["india_vix"]) if pd.notna(row["india_vix"]) else None
    iv_src = DEFAULT_IV_SOURCE[sym]
    warnings: list[str] = []

    if iv_src == "india_vix":
        if vix_val is None:
            raise ValueError(f"India VIX missing on {dt_str}")
        iv_val = vix_val
    else:
        d_sub = daily[(daily["symbol"] == sym) & (daily["trade_date"] == dt)]
        iv_m = float(d_sub["iv_30d_monthly"].iloc[0]) if (not d_sub.empty and pd.notna(d_sub["iv_30d_monthly"].iloc[0])) else math.nan
        if not math.isfinite(iv_m) and not d_sub.empty and "iv_30d_interp" in d_sub.columns and pd.notna(d_sub["iv_30d_interp"].iloc[0]):
            iv_m = float(d_sub["iv_30d_interp"].iloc[0])
            iv_src = "iv_30d_interp"
            warnings.append(f"iv_30d_monthly unavailable on {dt_str}; fell back to iv_30d_interp.")
        if not math.isfinite(iv_m):
            raise ValueError(f"{sym} implied volatility missing on {dt_str}")
        iv_val = iv_m

    cal = load_calibration(calibration_path)
    m_store = load_model_store(models_path)
    feats = {
        "log_v_d": float(row["cc_log_v_d"]),
        "log_v_w": float(row["cc_log_v_w"]),
        "log_v_m": float(row["cc_log_v_m"]),
        "log_vix": float(row["log_vix"]),
    }

    rows_out = []
    vix_regime = "unknown"
    eff_n_summary: dict[int, float] = {}
    for h in [int(x) for x in cfg["target"]["horizons"]]:
        fv = forecast_vol(sym, h, feats, target_proxy="v_cc", model_store=m_store)
        b_iv_src = "iv_30d_monthly" if sym == "BANKNIFTY" else "india_vix"
        use_reg = True if (use_regime_specific_long and h >= 10) else None
        bd = expected_move_bands(
            sym, spot=spot, iv=iv_val, h=h, iv_source=b_iv_src,
            vix=vix_val, calibration=cal, use_regime_specific=use_reg,
        )
        vix_regime = bd["vix_regime"]
        eff_n_summary[h] = bd["effective_n"]
        hist = get_vrp_history(m_store["models"][f"{sym}|v_cc|h{h}"], window=vrp_window)
        if sym == "BANKNIFTY":
            vr = vrp_snapshot(vix=vix_val, forecast_rv=fv["forecast_var"], history=hist, symbol="BANKNIFTY", iv=iv_val, iv_source="iv_30d_monthly", horizon=h, model_store=m_store)
        else:
            vr = vrp_snapshot(vix=vix_val, forecast_rv=fv["forecast_var"], history=hist, symbol="NIFTY", iv_source="india_vix", horizon=h, model_store=m_store)

        for w in bd["warnings"] + fv["warnings"] + vr["warnings"]:
            tagged = f"h={h}: {w}"
            if w and tagged not in warnings:
                warnings.append(tagged)

        rows_out.append({"horizon": h, "bands": bd, "forecast": fv, "vrp": vr})

    reg_mode_note = "regime-specific (forced)" if use_regime_specific_long else "all-regime default for h>=10"
    lines = [
        f"=== MARKETLENS VOLATILITY SUMMARY: {sym} ({dt_str}) ===",
        f"Spot: {spot:,.2f} | Own IV: {iv_val:.2f}% ({iv_src}) | India VIX: {vix_val:.2f}% | VIX Regime: {vix_regime} ({reg_mode_note}) | Model: {m_store['selected_model']} (fit: {cal['fit_date']})",
        "",
        "h   | Regime    | EffN    | 68% Band (k)             | 90% Band (k)             | 95% Band (k)             | Touch (0.5/1.0/1.5s)",
        "----+-----------+---------+--------------------------+--------------------------+--------------------------+---------------------",
    ]
    for item in rows_out:
        h = item["horizon"]
        bd = item["bands"]
        b68, b90, b95 = bd["bands"]["68"], bd["bands"]["90"], bd["bands"]["95"]
        t = bd["path_touch_rates"]
        shr = "*" if bd["shrinkage_applied"] else " "
        lines.append(
            f"h={h:<2d}| {bd['regime']:<9s} | {bd['effective_n']:>6.1f}{shr} | "
            f"[{b68['lower']:>7.1f}, {b68['upper']:>7.1f}] ({b68['k']:.2f}) | "
            f"[{b90['lower']:>7.1f}, {b90['upper']:>7.1f}] ({b90['k']:.2f}) | "
            f"[{b95['lower']:>7.1f}, {b95['upper']:>7.1f}] ({b95['k']:.2f}) | "
            f"{t['0.5']:.2f} / {t['1.0']:.2f} / {t['1.5']:.2f}"
        )

    lines.append("")
    lines.append(f"h   | FcastVol | Own IV | Spread    | VRP        | PctRank ({vrp_window}d) | MedFlag       | Hist EffN")
    lines.append("----+----------+--------+-----------+------------+----------------+---------------+----------")
    for item in rows_out:
        h = item["horizon"]
        fv = item["forecast"]
        vr = item["vrp"]
        flag = "BELOW MEDIAN" if vr["below_trailing_median"] else "AT/ABOVE MED"
        lines.append(
            f"h={h:<2d}| {fv['forecast_vol_pct']:>7.2f}% | {vr['implied_vol']:>5.2f}% | "
            f"{vr['vol_spread_pct']:>+7.2f}%  | {vr['vrp']:>+9.5f}  | {vr['percentile_pct']:>13.1f}% | {flag:<13s} | {vr['effective_n']:>7.1f}"
        )

    lines.append("")
    lines.append("Warnings:")
    if warnings:
        for w in warnings:
            lines.append(f"  - {w}")
    else:
        lines.append("  - None (all active effective_n >= 100)")
    lines.append(f"Note: {FIXED_NOTE}")
    text = "\n".join(lines)

    return {
        "symbol": sym,
        "date": dt_str,
        "spot": spot,
        "iv": iv_val,
        "iv_source": iv_src,
        "vix": vix_val,
        "regime": vix_regime,
        "vrp_window": vrp_window,
        "fit_date": cal["fit_date"],
        "model": m_store["selected_model"],
        "effective_n": eff_n_summary[5],
        "warnings": warnings,
        "note": FIXED_NOTE,
        "horizons": rows_out,
        "text": text,
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Print one-screen marketlens_vol EOD summary.")
    parser.add_argument("--symbol", required=True, choices=["NIFTY", "BANKNIFTY", "nifty", "banknifty"], help="Index symbol")
    parser.add_argument("--date", default=None, help="Target date YYYY-MM-DD (default: latest available)")
    parser.add_argument("--vrp-window", type=int, default=VRP_HISTORY_DAYS, choices=[VRP_LEGACY_HISTORY_DAYS, VRP_HISTORY_DAYS], help="VRP trailing window (756 default or 252)")
    parser.add_argument("--regime-long", action="store_true", help="Use regime-specific multipliers for h >= 10 instead of all-regime default")
    args = parser.parse_args(argv)
    res = generate_symbol_report(
        args.symbol.upper(), date=args.date, vrp_window=args.vrp_window, use_regime_specific_long=args.regime_long
    )
    print(res["text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
