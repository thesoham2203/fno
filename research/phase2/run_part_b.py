"""Phase 2 Part B: Expected-move calibration (trading_252 vs calendar_365).

Series evaluated over 2016-01-01..2026-12-11:
  1) NIFTY using India VIX
  2) NIFTY using iv_30d_monthly
  3) BANKNIFTY using iv_30d_monthly (grouped by India VIX regime)

Computes P(z > 0.5, 1, 1.5, 2, 3), High/Low +-1 sigma_h breach share,
and strictly causal expanding-window multipliers k for P(z > k) = 32%, 10%, 5%.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Optional

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")

import numpy as np
import pandas as pd

RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
DATA_DIR = PHASE2_DIR / "data"
if str(RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(RESEARCH_DIR))

import pipeline as pl

THRESHOLDS = [0.5, 1.0, 1.5, 2.0, 3.0]
NORMAL_TAIL_EXPECT = {0.5: 0.617075, 1.0: 0.317311, 1.5: 0.133614, 2.0: 0.045500, 3.0: 0.002700}
CALIB_TARGETS = [("32pct", 0.32), ("10pct", 0.10), ("05pct", 0.05)]


def build_part_b_series(
    symbol: str,
    iv_source: str,
    cfg: dict,
    basis: str = "trading_252",
    ohlc_override: Optional[pd.DataFrame] = None,
    daily_override: Optional[pd.DataFrame] = None,
    shuffle_iv_seed: Optional[int] = None,
) -> pd.DataFrame:
    """Build causal expected-move records for (symbol, iv_source) across h in {1,5,10,21}."""
    ohlc = ohlc_override.copy() if ohlc_override is not None else pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = daily_override.copy() if daily_override is not None else pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    vix_series = (
        ohlc[ohlc["symbol"] == "NIFTY"][["trade_date", "vix_close"]]
        .rename(columns={"vix_close": "india_vix"})
    )
    o = ohlc[ohlc["symbol"] == symbol].sort_values("trade_date").reset_index(drop=True)
    o = o.merge(vix_series, on="trade_date", how="left")

    d = daily[daily["symbol"] == symbol][["trade_date", "iv_30d_monthly"]].copy()
    df = o.merge(d, on="trade_date", how="left").sort_values("trade_date").reset_index(drop=True)

    if iv_source == "india_vix":
        df["iv_used"] = df["india_vix"]
    elif iv_source == "iv_30d_monthly":
        df["iv_used"] = df["iv_30d_monthly"]
    else:
        raise ValueError(f"Unknown iv_source: {iv_source}")

    if shuffle_iv_seed is not None:
        rng = np.random.default_rng(shuffle_iv_seed)
        valid_mask = df["iv_used"].notna()
        vals = df.loc[valid_mask, "iv_used"].values.copy()
        rng.shuffle(vals)
        df.loc[valid_mask, "iv_used"] = vals

    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])

    rows = []
    for h in [int(x) for x in cfg["target"]["horizons"]]:
        fut_close = df["close"].shift(-h)
        target_end = df["trade_date"].shift(-h)
        max_high = df["high"].rolling(h, min_periods=h).max().shift(-h)
        min_low = df["low"].rolling(h, min_periods=h).min().shift(-h)

        if basis == "trading_252":
            scale = math.sqrt(h / 252.0)
            sigma_h = (df["iv_used"] / 100.0) * scale
        elif basis == "calendar_365":
            # Compute causal future trading date gap where available; NaN on tail rows
            cal_days = (target_end - df["trade_date"]).dt.days.astype(float)
            sigma_h = (df["iv_used"] / 100.0) * np.sqrt(cal_days / 365.0)
        else:
            raise ValueError(f"Unknown basis: {basis}")

        valid = df["iv_used"].notna() & (df["iv_used"] > 0)
        sub = df.loc[valid, ["trade_date", "close", "india_vix", "iv_used"]].copy()
        sub["fut_close"] = fut_close.loc[valid].values
        sub["target_end"] = target_end.loc[valid].values
        sub["sigma_h"] = sigma_h.loc[valid].values
        has_fut = sub["fut_close"].notna() & sub["sigma_h"].notna() & (sub["sigma_h"] > 0)
        sub["abs_log_ret"] = np.where(has_fut, np.abs(np.log(sub["fut_close"] / sub["close"])), np.nan)
        sub["z"] = np.where(has_fut, sub["abs_log_ret"] / sub["sigma_h"], np.nan)

        mh = max_high.loc[valid].values
        ml = min_low.loc[valid].values
        valid_hl = has_fut.values & np.isfinite(mh) & np.isfinite(ml) & (mh > 0) & (ml > 0)
        hl_breach = np.where(
            valid_hl,
            (np.log(mh / sub["close"].values) > sub["sigma_h"].values)
            | (np.log(sub["close"].values / ml) > sub["sigma_h"].values),
            np.nan,
        )
        sub["hl_breach_1sig"] = hl_breach

        # Expanding empirical multipliers using ONLY realized z whose target_end < t
        sub = sub.sort_values("trade_date").reset_index(drop=True)
        td_vals = sub["trade_date"].values
        te_vals = sub["target_end"].values
        z_vals = sub["z"].values

        for lbl, p in CALIB_TARGETS:
            sub[f"k_{lbl}"] = np.nan

        test_mask = (sub["trade_date"] >= test_start) & (sub["trade_date"] <= test_end)
        for i in sub.index[test_mask]:
            t_cur = td_vals[i]
            hist_mask = (te_vals[:i] < t_cur) & np.isfinite(z_vals[:i])
            z_hist = z_vals[:i][hist_mask]
            if len(z_hist) >= 30:
                for lbl, p in CALIB_TARGETS:
                    sub.at[i, f"k_{lbl}"] = float(np.quantile(z_hist, 1.0 - p))

        sub["symbol"] = symbol
        sub["iv_source"] = iv_source
        sub["basis"] = basis
        sub["horizon"] = h
        rows.append(sub)

    out = pd.concat(rows, ignore_index=True)
    return out


def summarize_calibration(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Summarize tail probs P(z > c), H/L breach, and expanding-window coverage on 2016-2026."""
    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])
    sub = df[(df["trade_date"] >= test_start) & (df["trade_date"] <= test_end) & df["z"].notna()].copy()
    sub["year"] = sub["trade_date"].dt.year

    low_lt = float(cfg["evaluation"]["vix_regimes"]["low_lt"])
    high_gt = float(cfg["evaluation"]["vix_regimes"]["high_gt"])

    def _agg(g: pd.DataFrame, stype: str, sval: str, sym: str, ivs: str, bas: str, h: int) -> dict:
        row = {
            "symbol": sym,
            "iv_source": ivs,
            "basis": bas,
            "horizon": h,
            "slice_type": stype,
            "slice_value": sval,
            "n_obs": len(g),
            "mean_z": float(g["z"].mean()),
            "hl_breach_1sig": float(g["hl_breach_1sig"].mean()),
        }
        for c in THRESHOLDS:
            row[f"p_gt_{c}"] = float((g["z"] > c).mean())
        for lbl, p in CALIB_TARGETS:
            valid_k = g[f"k_{lbl}"].notna()
            if valid_k.any():
                gk = g.loc[valid_k]
                row[f"k_{lbl}_mean"] = float(gk[f"k_{lbl}"].mean())
                row[f"oos_cov_{lbl}"] = float((gk["z"] > gk[f"k_{lbl}"]).mean())
            else:
                row[f"k_{lbl}_mean"] = np.nan
                row[f"oos_cov_{lbl}"] = np.nan
        return row

    summary_rows = []
    for (sym, ivs, bas, h), g in sub.groupby(["symbol", "iv_source", "basis", "horizon"]):
        summary_rows.append(_agg(g, "full", "all", sym, ivs, bas, int(h)))

        # VIX regimes
        for rname, rmask in [
            ("vix_lt_13", g["india_vix"] < low_lt),
            ("vix_13_20", (g["india_vix"] >= low_lt) & (g["india_vix"] <= high_gt)),
            ("vix_gt_20", g["india_vix"] > high_gt),
        ]:
            rg = g[rmask]
            if not rg.empty:
                summary_rows.append(_agg(rg, "vix_regime", rname, sym, ivs, bas, int(h)))

        # By year
        for yr, yg in g.groupby("year"):
            summary_rows.append(_agg(yg, "year", str(int(yr)), sym, ivs, bas, int(h)))

    sum_df = pd.DataFrame(summary_rows)
    return sum_df, sub


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = pl.load_config()

    series_specs = [
        ("NIFTY", "india_vix"),
        ("NIFTY", "iv_30d_monthly"),
        ("BANKNIFTY", "iv_30d_monthly"),
    ]

    all_summaries = []
    for bas in ["trading_252", "calendar_365"]:
        for sym, ivs in series_specs:
            raw_df = build_part_b_series(sym, ivs, cfg, basis=bas)
            raw_df.to_parquet(DATA_DIR / f"part_b_{bas}_{sym}_{ivs}.parquet", index=False, compression="zstd")
            s_df, _ = summarize_calibration(raw_df, cfg)
            all_summaries.append(s_df)

    out_sum = pd.concat(all_summaries, ignore_index=True)
    out_sum.to_csv(DATA_DIR / "part_b_summary.csv", index=False)

    print("=== Part B Full Period (2016-2026) Summary: trading_252 vs calendar_365 ===")
    full = out_sum[out_sum["slice_type"] == "full"]
    cols = [
        "symbol", "iv_source", "basis", "horizon", "n_obs",
        "p_gt_0.5", "p_gt_1.0", "p_gt_1.5", "p_gt_2.0", "p_gt_3.0",
        "hl_breach_1sig", "k_32pct_mean", "oos_cov_32pct", "k_10pct_mean", "oos_cov_10pct", "k_05pct_mean", "oos_cov_05pct",
    ]
    print(full[cols].to_string(index=False))


if __name__ == "__main__":
    main()
