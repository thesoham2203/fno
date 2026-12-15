"""Phase 2 Part C: Variance Risk Premium (VRP) analysis & walk-forward VIX-rank sign prediction.

VRP_t = (VIX_t / 100)^2 - annualized realized variance over next h in {21, 5} trading days (close-to-close).
Tests trailing 252-day causal VIX percentile rank predicting sign(VRP_t) strictly walk-forward (no lookahead).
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
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
DATA_DIR = PHASE2_DIR / "data"
if str(RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(RESEARCH_DIR))

import evaluate as ev
import pipeline as pl


def build_vrp_panel(
    cfg: dict,
    ohlc_override: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Build causal NIFTY VRP & trailing 252d VIX percentile rank panel."""
    ohlc = ohlc_override.copy() if ohlc_override is not None else pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])

    nifty = ohlc[(ohlc["symbol"] == "NIFTY") & ohlc["vix_close"].notna()].sort_values("trade_date").reset_index(drop=True).copy()
    nifty["rv_daily"] = nifty["log_return"] ** 2
    nifty["vix_var"] = (nifty["vix_close"] / 100.0) ** 2

    # Strictly causal 252-day trailing percentile rank: fraction of past 252 days (inclusive of t) <= VIX_t
    vix_vals = nifty["vix_close"].values
    pct_rank = np.full(len(nifty), np.nan, dtype=float)
    for i in range(251, len(nifty)):
        win = vix_vals[i - 251 : i + 1]
        pct_rank[i] = float(np.mean(win <= vix_vals[i]))
    nifty["vix_pct_rank_252"] = pct_rank

    for h in [21, 5]:
        rv_ann = 252.0 * nifty["rv_daily"].rolling(h, min_periods=h).mean().shift(-h)
        nifty[f"rv_var_h{h}"] = rv_ann
        nifty[f"rv_vol_pct_h{h}"] = np.sqrt(rv_ann) * 100.0
        nifty[f"vrp_h{h}"] = nifty["vix_var"] - rv_ann
        nifty[f"target_end_h{h}"] = nifty["trade_date"].shift(-h)

    return nifty


def run_vrp_analysis(cfg: dict) -> dict:
    df = build_vrp_panel(cfg)
    low_lt = float(cfg["evaluation"]["vix_regimes"]["low_lt"])
    high_gt = float(cfg["evaluation"]["vix_regimes"]["high_gt"])
    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])

    # 1. Descriptive stats by horizon, slice (all_vix, test_2016_2026, years, VIX regimes)
    stat_rows = []
    acf_rows = []
    bucket_rows = []
    wf_rows = []

    for h in [21, 5]:
        vrp_col = f"vrp_h{h}"
        rv_col = f"rv_vol_pct_h{h}"
        end_col = f"target_end_h{h}"
        sub = df[df[vrp_col].notna()].copy()
        sub["year"] = sub["trade_date"].dt.year
        sub["rv_gt_vix"] = (sub[rv_col] > sub["vix_close"]).astype(float)

        def _add_stat(g: pd.DataFrame, stype: str, sval: str) -> None:
            v = g[vrp_col].values
            stat_rows.append({
                "horizon": h,
                "slice_type": stype,
                "slice_value": sval,
                "n_obs": len(g),
                "mean_vix_pct": float(g["vix_close"].mean()),
                "mean_rv_pct": float(g[rv_col].mean()),
                "vrp_mean": float(np.mean(v)),
                "vrp_median": float(np.median(v)),
                "vrp_p05": float(np.percentile(v, 5)),
                "vrp_p95": float(np.percentile(v, 95)),
                "share_rv_gt_vix": float(g["rv_gt_vix"].mean()),
            })

        _add_stat(sub, "period", "all_2010_2026")
        sub_oos = sub[(sub["trade_date"] >= test_start) & (sub["trade_date"] <= test_end)].copy()
        _add_stat(sub_oos, "period", "test_2016_2026")

        for rname, rmask in [
            ("vix_lt_13", sub["vix_close"] < low_lt),
            ("vix_13_20", (sub["vix_close"] >= low_lt) & (sub["vix_close"] <= high_gt)),
            ("vix_gt_20", sub["vix_close"] > high_gt),
        ]:
            _add_stat(sub[rmask], "vix_regime_all", rname)
            _add_stat(sub_oos[rmask.loc[sub_oos.index]], "vix_regime_2016_2026", rname)

        for yr, yg in sub.groupby("year"):
            _add_stat(yg, "year", str(int(yr)))

        # Autocorrelation (daily overlapping at lags 1,5,10,21,42,63 + non-overlapping step=h lag1)
        s_vrp = pd.Series(sub[vrp_col].values)
        for lag in [1, 5, 10, 21, 42, 63]:
            acf_rows.append({
                "horizon": h,
                "series": "daily_overlapping_2010_2026",
                "lag": lag,
                "acf": float(s_vrp.autocorr(lag=lag)),
            })
        s_nonov = pd.Series(sub[vrp_col].values[::h])
        acf_rows.append({
            "horizon": h,
            "series": f"non_overlapping_step_{h}",
            "lag": 1,
            "acf": float(s_nonov.autocorr(lag=1)),
        })

        # 2. Causal trailing 252d VIX percentile rank vs sign(VRP) over 2016-2026 (plus 2011-2026)
        r_sub_all = sub[sub["vix_pct_rank_252"].notna()].copy()
        r_sub_oos = r_sub_all[(r_sub_all["trade_date"] >= test_start) & (r_sub_all["trade_date"] <= test_end)].copy()

        # Fixed percentile-rank quintile buckets [0, 0.2, 0.4, 0.6, 0.8, 1.0]
        bins = [-0.001, 0.2, 0.4, 0.6, 0.8, 1.001]
        labels = ["Q1_[0,0.2]", "Q2_(0.2,0.4]", "Q3_(0.4,0.6]", "Q4_(0.6,0.8]", "Q5_(0.8,1.0]"]
        for p_label, p_df in [("test_2016_2026", r_sub_oos), ("all_2011_2026", r_sub_all)]:
            tmp = p_df.copy()
            tmp["bucket"] = pd.cut(tmp["vix_pct_rank_252"], bins=bins, labels=labels)
            tmp["vrp_pos"] = (tmp[vrp_col] > 0).astype(float)
            for b_lbl, bg in tmp.groupby("bucket", observed=False):
                # Newey-West SE for mean(vrp) and P(vrp > 0)
                _, dm_vrp, p_vrp = ev.newey_west_dm(bg[vrp_col].values, lag=h)
                bucket_rows.append({
                    "horizon": h,
                    "period": p_label,
                    "bucket": str(b_lbl),
                    "n_obs": len(bg),
                    "mean_vix_rank": float(bg["vix_pct_rank_252"].mean()),
                    "mean_vix_pct": float(bg["vix_close"].mean()),
                    "p_vrp_gt_0": float(bg["vrp_pos"].mean()),
                    "mean_vrp": float(bg[vrp_col].mean()),
                    "median_vrp": float(bg[vrp_col].median()),
                    "nw_tstat_vrp_gt_0": dm_vrp,
                    "nw_pval_vrp_gt_0": p_vrp,
                })

        # Expanding walk-forward logistic classifier: P(VRP > 0) ~ vix_pct_rank_252 (annual Jan refit, embargo h)
        test_years = sorted(r_sub_oos["trade_date"].dt.year.unique().tolist())
        wf_preds = []
        for yr in test_years:
            cutoff = pd.Timestamp(f"{yr}-01-01")
            end_yr = pd.Timestamp(f"{yr + 1}-01-01")
            tr = r_sub_all[(r_sub_all["trade_date"] < cutoff) & (r_sub_all[end_col] < cutoff)]
            te = r_sub_oos[(r_sub_oos["trade_date"] >= cutoff) & (r_sub_oos["trade_date"] < end_yr)]
            y_tr = (tr[vrp_col].values > 0).astype(int)
            y_te = (te[vrp_col].values > 0).astype(int)
            clf = LogisticRegression(C=1.0, solver="lbfgs")
            clf.fit(tr[["vix_pct_rank_252"]].values, y_tr)
            p_hat = clf.predict_proba(te[["vix_pct_rank_252"]].values)[:, 1]
            wf_preds.append(pd.DataFrame({
                "trade_date": te["trade_date"].values,
                "vix_pct_rank_252": te["vix_pct_rank_252"].values,
                "vrp": te[vrp_col].values,
                "y_pos": y_te,
                "p_hat": p_hat,
                "slope": float(clf.coef_[0][0]),
            }))

        wdf = pd.concat(wf_preds, ignore_index=True)
        auc = float(roc_auc_score(wdf["y_pos"], wdf["p_hat"]))
        acc = float(((wdf["p_hat"] >= 0.5).astype(int) == wdf["y_pos"]).mean())
        maj = float(max(wdf["y_pos"].mean(), 1.0 - wdf["y_pos"].mean()))
        # Difference in P(VRP > 0) between Q5 and Q1 over test_2016_2026 using NW regression y_pos = a + b*rank
        X = np.column_stack([np.ones(len(wdf)), wdf["vix_pct_rank_252"].values])
        b_ols, *_ = np.linalg.lstsq(X, wdf["y_pos"].values, rcond=None)
        res_ols = wdf["y_pos"].values - (X @ b_ols)
        # NW SE on linear probability slope
        n = len(res_ols)
        XtX_inv = np.linalg.inv(X.T @ X)
        S = np.zeros((2, 2))
        xu = X * res_ols[:, None]
        S += xu.T @ xu
        for j in range(1, h + 1):
            w = 1.0 - j / (h + 1.0)
            g = xu[j:].T @ xu[:-j]
            S += w * (g + g.T)
        V_nw = XtX_inv @ S @ XtX_inv
        se_slope = math.sqrt(float(V_nw[1, 1]))
        t_slope = float(b_ols[1]) / se_slope

        wf_rows.append({
            "horizon": h,
            "n_oos": len(wdf),
            "oos_pos_vrp_rate": float(wdf["y_pos"].mean()),
            "oos_majority_acc": maj,
            "oos_logit_acc": acc,
            "oos_roc_auc": auc,
            "avg_logit_coef_on_rank": float(wdf["slope"].mean()),
            "lpm_slope_on_rank": float(b_ols[1]),
            "lpm_nw_tstat": t_slope,
        })

    stat_df = pd.DataFrame(stat_rows)
    acf_df = pd.DataFrame(acf_rows)
    buck_df = pd.DataFrame(bucket_rows)
    wf_df = pd.DataFrame(wf_rows)

    df.to_parquet(DATA_DIR / "part_c_vrp_panel.parquet", index=False, compression="zstd")
    stat_df.to_csv(DATA_DIR / "part_c_vrp_stats.csv", index=False)
    acf_df.to_csv(DATA_DIR / "part_c_vrp_acf.csv", index=False)
    buck_df.to_csv(DATA_DIR / "part_c_vrp_rank_buckets.csv", index=False)
    wf_df.to_csv(DATA_DIR / "part_c_vrp_walkforward.csv", index=False)

    print("=== Part C VRP Summary Stats ===")
    print(stat_df[stat_df["slice_type"].isin(["period", "vix_regime_all", "vix_regime_2016_2026"])].to_string(index=False))
    print("\n=== Part C VRP Autocorrelation ===")
    print(acf_df.to_string(index=False))
    print("\n=== Part C Trailing 252d VIX Rank Buckets (2016-2026) ===")
    print(buck_df[buck_df["period"] == "test_2016_2026"].to_string(index=False))
    print("\n=== Part C Walk-Forward Rank Predictiveness (2016-2026) ===")
    print(wf_df.to_string(index=False))
    return {"stats": stat_df, "acf": acf_df, "buckets": buck_df, "wf": wf_df}


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = pl.load_config()
    run_vrp_analysis(cfg)


if __name__ == "__main__":
    main()
