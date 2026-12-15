"""Phase 3 Part A: Ablation across M1 (HAR), M3 (log-VIX), M4a (HAR+log-VIX), M4b (full HAR-X).

Evaluates both targets (v_cc and v_oc_gk), both symbols (NIFTY and BANKNIFTY),
horizons h in {1, 5, 10, 21}, over full, excl_2020, and excl_2024_election slices.
Computes DM tests (Newey-West lag=h) + 95% block-bootstrap CIs for:
  - M4b vs M4a (marginal value of option-chain + gap + calendar features)
  - M4a vs M3  (marginal value of HAR lags beyond VIX)
  - M4a vs M1  (marginal value of VIX beyond HAR)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")

import numpy as np
import pandas as pd

RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
PHASE3_DIR = RESEARCH_DIR / "phase3"
P3_DATA_DIR = PHASE3_DIR / "data"

for p in (str(RESEARCH_DIR), str(PHASE2_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import evaluate as ev
import pipeline as pl
import run_part_a as p2a

ABLATION_MODELS = ["M1_log_har", "M3_vix_ols", "M4a_har_vix", "M4b_har_x"]


def run_ablation_for_panel(panel: pd.DataFrame, cfg: dict) -> dict[int, pd.DataFrame]:
    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])
    non_vix_start = pd.Timestamp(cfg["split"]["non_vix_train_start"])
    vix_start = pd.Timestamp(cfg["split"]["vix_train_start"])
    horizons = [int(h) for h in cfg["target"]["horizons"]]
    cont_cols = list(cfg["features"]["m4_continuous_cols"])

    test_years = sorted(
        panel.loc[(panel["trade_date"] >= test_start) & (panel["trade_date"] <= test_end), "trade_date"]
        .dt.year.unique().tolist()
    )

    out_by_h: dict[int, pd.DataFrame] = {}
    for h in horizons:
        y_col, v_col, end_col = f"y_h{h}", f"V_h{h}", f"target_end_h{h}"
        chunks = []
        for yr in test_years:
            cutoff = pd.Timestamp(f"{yr}-01-01")
            end_yr = pd.Timestamp(f"{yr + 1}-01-01")
            te = panel[
                (panel["trade_date"] >= max(test_start, cutoff))
                & (panel["trade_date"] < min(end_yr, test_end + pd.Timedelta(days=1)))
                & panel[y_col].notna()
            ].copy()
            if te.empty:
                continue

            tr_all = panel[
                (panel["trade_date"] >= non_vix_start)
                & (panel["trade_date"] < cutoff)
                & (panel[end_col] < cutoff)
                & panel[y_col].notna()
                & panel["log_v_m"].notna()
            ].copy()
            tr_vix = tr_all[tr_all["trade_date"] >= vix_start].copy()

            pred = pd.DataFrame({
                "trade_date": te["trade_date"].values,
                "symbol": te["symbol"].values,
                "horizon": h,
                "india_vix": te["india_vix"].values,
                "y_true_var": te[v_col].values,
                "y_true_log_vol": te[y_col].values,
            })

            # M1: HAR
            X1_tr = np.column_stack([np.ones(len(tr_all)), tr_all[["log_v_d", "log_v_w", "log_v_m"]].values])
            X1_te = np.column_stack([np.ones(len(te)), te[["log_v_d", "log_v_w", "log_v_m"]].values])
            v1, y1 = pl._fit_ols_with_smearing(X1_tr, tr_all[y_col].values, X1_te)
            pred["var_M1_log_har"], pred["log_vol_M1_log_har"] = v1, y1

            # M3: log-VIX only
            X3_tr = np.column_stack([np.ones(len(tr_vix)), tr_vix["log_vix"].values])
            X3_te = np.column_stack([np.ones(len(te)), te["log_vix"].values])
            v3, y3 = pl._fit_ols_with_smearing(X3_tr, tr_vix[y_col].values, X3_te)
            pred["var_M3_vix_ols"], pred["log_vol_M3_vix_ols"] = v3, y3

            # M4a: HAR + log VIX (no chain, no gap, no weekday)
            m4a_cols = ["log_v_d", "log_v_w", "log_v_m", "log_vix"]
            X4a_tr = np.column_stack([np.ones(len(tr_vix)), tr_vix[m4a_cols].values])
            X4a_te = np.column_stack([np.ones(len(te)), te[m4a_cols].values])
            v4a, y4a = pl._fit_ols_with_smearing(X4a_tr, tr_vix[y_col].values, X4a_te)
            pred["var_M4a_har_vix"], pred["log_vol_M4a_har_vix"] = v4a, y4a

            # M4b: Full M4 HAR-X (HAR + log VIX + iv_spread + PCR + OI chg + DTE/expiry/weekday + gap)
            X4b_tr, X4b_te = pl._build_m4_design(tr_vix, te, cont_cols)
            v4b, y4b = pl._fit_ols_with_smearing(X4b_tr, tr_vix[y_col].values, X4b_te)
            pred["var_M4b_har_x"], pred["log_vol_M4b_har_x"] = v4b, y4b

            chunks.append(pred)
        out_by_h[h] = pd.concat(chunks, ignore_index=True).sort_values("trade_date").reset_index(drop=True)
    return out_by_h


def main() -> None:
    P3_DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = pl.load_config()
    n_rep = int(cfg["evaluation"]["bootstrap_reps"])
    b_min = int(cfg["evaluation"]["bootstrap_block_min"])
    b_seed = int(cfg["evaluation"]["bootstrap_seed"])

    dm_pairs = [
        ("M4b_har_x", "M4a_har_vix"),
        ("M4a_har_vix", "M3_vix_ols"),
        ("M4a_har_vix", "M1_log_har"),
    ]

    metric_rows = []
    dm_rows = []

    for proxy_label, proxy_type in [("v_cc", "close_to_close_sq"), ("v_oc_gk", "oc_plus_gk")]:
        for sym in [cfg["symbols"]["primary"], cfg["symbols"]["secondary"]]:
            panel = p2a.build_phase2_panel(sym, cfg, proxy_type=proxy_type, iv_col="iv_30d_interp")
            by_h = run_ablation_for_panel(panel, cfg)

            for h, df in by_h.items():
                df.to_parquet(P3_DATA_DIR / f"ablation_{proxy_label}_{sym}_h{h}.parquet", index=False, compression="zstd")
                dt = pd.to_datetime(df["trade_date"])
                slices = [
                    ("full", np.ones(len(df), dtype=bool)),
                    ("excl_2020", (dt.dt.year != 2020).values),
                    ("excl_2024_election", (~((dt >= "2024-05-20") & (dt <= "2024-06-14"))).values),
                ]
                for sname, mask in slices:
                    sub = df.loc[mask]
                    y_var = sub["y_true_var"].values
                    y_log = sub["y_true_log_vol"].values
                    q_arrs = {}
                    for m in ABLATION_MODELS:
                        yv = sub[f"var_{m}"].values
                        yl = sub[f"log_vol_{m}"].values
                        qa = ev.compute_qlike_series(y_var, yv)
                        q_arrs[m] = qa
                        mz_i, mz_s, mz_r2 = ev.compute_mz(y_var, yv)
                        metric_rows.append({
                            "target_proxy": proxy_label,
                            "symbol": sym,
                            "horizon": h,
                            "slice": sname,
                            "n_obs": len(sub),
                            "model": m,
                            "qlike": float(np.mean(qa)),
                            "mae_log_vol": float(np.mean(np.abs(y_log - yl))),
                            "mz_var_slope": mz_s,
                            "mz_var_intercept": mz_i,
                            "mz_var_r2": mz_r2,
                        })

                    b_len = max(h, b_min)
                    for m_cand, m_base in dm_pairs:
                        d = q_arrs[m_cand] - q_arrs[m_base]
                        dbar, dm_stat, pval = ev.newey_west_dm(d, lag=h)
                        ci_lo, ci_hi = ev.circular_block_bootstrap_ci(d, block_len=b_len, n_rep=n_rep, seed=b_seed)
                        dm_rows.append({
                            "target_proxy": proxy_label,
                            "symbol": sym,
                            "horizon": h,
                            "slice": sname,
                            "n_obs": len(sub),
                            "comparison": f"{m_cand} vs {m_base}",
                            "candidate": m_cand,
                            "baseline": m_base,
                            "mean_qlike_diff": dbar,
                            "boot_ci95_low": ci_lo,
                            "boot_ci95_high": ci_hi,
                            "dm_nw_stat": dm_stat,
                            "dm_p_value": pval,
                            "cand_beats_base_5pct": bool(dm_stat < 0 and pval < 0.05),
                            "base_beats_cand_5pct": bool(dm_stat > 0 and pval < 0.05),
                        })

    m_df = pd.DataFrame(metric_rows)
    dm_df = pd.DataFrame(dm_rows)
    m_df.to_csv(P3_DATA_DIR / "ablation_results.csv", index=False)
    dm_df.to_csv(P3_DATA_DIR / "ablation_dm.csv", index=False)

    print("=== Ablation Full-Period QLIKE ===")
    print(
        m_df[m_df["slice"] == "full"]
        .pivot(index=["target_proxy", "symbol", "horizon"], columns="model", values="qlike")[ABLATION_MODELS]
        .round(4)
        .to_string()
    )
    print("\n=== Ablation Full-Period DM Tests ===")
    print(
        dm_df[dm_df["slice"] == "full"][[
            "target_proxy", "symbol", "horizon", "comparison",
            "mean_qlike_diff", "boot_ci95_low", "boot_ci95_high", "dm_nw_stat", "dm_p_value",
            "cand_beats_base_5pct", "base_beats_cand_5pct"
        ]].to_string(index=False)
    )


if __name__ == "__main__":
    main()
