"""Evaluation suite: QLIKE, log-vol MAE, Mincer-Zarnowitz, DM (Newey-West lag=h), block-bootstrap CI.

Reads ONLY D:\\fno\\research\\forecasts\\*.parquet and D:\\fno\\research\\config.yaml.
Writes D:\\fno\\research\\results_table.csv and D:\\fno\\research\\dm_table.csv.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

import sys
sys.path.insert(0, r"D:\fno\research")
import pipeline as pl


def compute_qlike_series(y_var: np.ndarray, yhat_var: np.ndarray, floor: float = 1e-12) -> np.ndarray:
    ratio = np.clip(y_var, floor, None) / np.clip(yhat_var, floor, None)
    return ratio - np.log(ratio) - 1.0


def compute_mz(y: np.ndarray, yhat: np.ndarray) -> tuple[float, float, float]:
    """OLS y = intercept + slope * yhat + e."""
    if len(y) < 3 or np.std(yhat) < 1e-12:
        return np.nan, np.nan, np.nan
    X = np.column_stack([np.ones(len(yhat)), yhat])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ beta
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    return float(beta[0]), float(beta[1]), float(r2)


def newey_west_dm(d: np.ndarray, lag: int) -> tuple[float, float, float]:
    """Diebold-Mariano statistic on loss differential d = L_model - L_baseline with NW lag."""
    n = len(d)
    dbar = float(np.mean(d))
    u = d - dbar
    gamma0 = float(np.dot(u, u) / n)
    lrv = gamma0
    for j in range(1, min(lag, n - 1) + 1):
        gj = float(np.dot(u[j:], u[:-j]) / n)
        w = 1.0 - j / (lag + 1.0)
        lrv += 2.0 * w * gj
    # Numerical guard if sample finite-lag HAC becomes tiny or slightly negative on edge cases
    se = math.sqrt(max(lrv, 1e-16) / n)
    dm = dbar / se
    pval = 2.0 * (1.0 - float(norm.cdf(abs(dm))))
    return dbar, dm, pval


def circular_block_bootstrap_ci(
    d: np.ndarray,
    block_len: int,
    n_rep: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    n = len(d)
    b_len = max(1, min(block_len, n))
    k = int(math.ceil(n / b_len))
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(n_rep, k))
    offsets = np.arange(b_len)[None, None, :]
    idx = (starts[:, :, None] + offsets) % n
    idx = idx.reshape(n_rep, k * b_len)[:, :n]
    boot_means = d[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return float(lo), float(hi)


def _iter_slices(df: pd.DataFrame, cfg: dict):
    low_lt = float(cfg["evaluation"]["vix_regimes"]["low_lt"])
    high_gt = float(cfg["evaluation"]["vix_regimes"]["high_gt"])
    yrs = df["trade_date"].dt.year

    yield "full", "all", np.ones(len(df), dtype=bool)
    yield "excl_2020", "excl_2020", (yrs != 2020).values
    yield "vix_regime", "vix_lt_13", (df["india_vix"] < low_lt).values
    yield "vix_regime", "vix_13_20", ((df["india_vix"] >= low_lt) & (df["india_vix"] <= high_gt)).values
    yield "vix_regime", "vix_gt_20", (df["india_vix"] > high_gt).values
    for yr in sorted(yrs.unique().tolist()):
        yield "year", str(yr), (yrs == yr).values


def evaluate_all(config_path: Path | str = pl.DEFAULT_CONFIG_PATH) -> tuple[pd.DataFrame, pd.DataFrame]:
    cfg = pl.load_config(config_path)
    fcast_dir = Path(cfg["paths"]["forecasts_dir"])
    horizons = [int(h) for h in cfg["target"]["horizons"]]
    symbols = [cfg["symbols"]["primary"], cfg["symbols"]["secondary"]]
    baselines = list(cfg["evaluation"]["dm_baselines"])
    n_rep = int(cfg["evaluation"]["bootstrap_reps"])
    b_min = int(cfg["evaluation"]["bootstrap_block_min"])
    b_seed = int(cfg["evaluation"]["bootstrap_seed"])

    res_rows = []
    dm_rows = []

    for sym in symbols:
        for h in horizons:
            df = pd.read_parquet(fcast_dir / f"{sym}_h{h}.parquet")
            df["trade_date"] = pd.to_datetime(df["trade_date"])
            models = [m for m in pl.MODEL_ORDER if f"var_{m}" in df.columns]

            for slice_type, slice_val, mask in _iter_slices(df, cfg):
                sub = df.loc[mask]
                if sub.empty:
                    continue
                y_var = sub["y_true_var"].values
                y_log = sub["y_true_log_vol"].values

                # Precompute per-model QLIKE arrays on this slice for DM tests
                q_arrays = {}
                for m in models:
                    yhat_var = sub[f"var_{m}"].values
                    yhat_log = sub[f"log_vol_{m}"].values
                    q_arr = compute_qlike_series(y_var, yhat_var)
                    q_arrays[m] = q_arr

                    mz_vi, mz_vs, mz_vr2 = compute_mz(y_var, yhat_var)
                    mz_li, mz_ls, mz_lr2 = compute_mz(y_log, yhat_log)

                    res_rows.append({
                        "symbol": sym,
                        "horizon": h,
                        "slice_type": slice_type,
                        "slice_value": slice_val,
                        "n_obs": len(sub),
                        "model": m,
                        "qlike": float(np.mean(q_arr)),
                        "mae_log_vol": float(np.mean(np.abs(y_log - yhat_log))),
                        "rmse_log_vol": float(np.sqrt(np.mean((y_log - yhat_log) ** 2))),
                        "mz_var_intercept": mz_vi,
                        "mz_var_slope": mz_vs,
                        "mz_var_r2": mz_vr2,
                        "mz_log_intercept": mz_li,
                        "mz_log_slope": mz_ls,
                        "mz_log_r2": mz_lr2,
                    })

                if slice_type in ("full", "excl_2020", "vix_regime"):
                    block_len = max(h, b_min)
                    for base in baselines:
                        if base not in q_arrays:
                            continue
                        for m in models:
                            if m == base:
                                continue
                            d = q_arrays[m] - q_arrays[base]
                            dbar, dm_stat, pval = newey_west_dm(d, lag=h)
                            ci_lo, ci_hi = circular_block_bootstrap_ci(d, block_len=block_len, n_rep=n_rep, seed=b_seed)
                            dm_rows.append({
                                "symbol": sym,
                                "horizon": h,
                                "slice_type": slice_type,
                                "slice_value": slice_val,
                                "n_obs": len(sub),
                                "model": m,
                                "baseline": base,
                                "mean_qlike_diff": dbar,
                                "dm_nw_stat": dm_stat,
                                "dm_p_value": pval,
                                "boot_ci95_low": ci_lo,
                                "boot_ci95_high": ci_hi,
                                "beats_at_5pct": bool(dm_stat < 0 and pval < 0.05),
                            })

    res_df = pd.DataFrame(res_rows)
    dm_df = pd.DataFrame(dm_rows)
    res_df.to_csv(cfg["paths"]["results_table_csv"], index=False)
    dm_df.to_csv(Path(cfg["paths"]["research_dir"]) / "dm_table.csv", index=False)
    print(f"Saved {len(res_df)} rows -> {cfg['paths']['results_table_csv']}")
    print(f"Saved {len(dm_df)} rows -> {Path(cfg['paths']['research_dir']) / 'dm_table.csv'}")
    return res_df, dm_df


if __name__ == "__main__":
    evaluate_all()
