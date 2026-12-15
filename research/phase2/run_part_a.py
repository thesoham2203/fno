"""Phase 2 Part A: Robustness re-scoring (M1, M3, M4, M5 only).

(i)  Target = v_oc_gk = (ln(O_t/C_{t-1}))^2 + Garman-Klass(t) instead of v_cc
(ii) Replace iv_30d_interp with iv_30d_monthly in M4 and M5 (keeping Target = v_cc)
Evaluates full period, excl_2020, excl_2024_election (2024-05-20..2024-06-14),
DM tests vs M3_vix_ols with Newey-West (lag=h) and 95% block-bootstrap CIs,
and 2020 h=21 M3 vs M1 with and without 2020 Feb-Apr window.
Reuses frozen D:\\fno\\research\\config.yaml with zero hyperparameter tuning.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")

import lightgbm as lgb
import numpy as np
import pandas as pd

RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
DATA_DIR = PHASE2_DIR / "data"
if str(RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(RESEARCH_DIR))

import evaluate as ev
import pipeline as pl

PART_A_MODELS = ["M1_log_har", "M3_vix_ols", "M4_har_x", "M5_lgbm"]


def build_phase2_panel(
    symbol: str,
    cfg: dict,
    proxy_type: str = "close_to_close_sq",
    iv_col: str = "iv_30d_interp",
    ohlc_override: pd.DataFrame | None = None,
    daily_override: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Build causal feature & multi-horizon target panel parameterized by proxy and IV column."""
    ohlc = ohlc_override.copy() if ohlc_override is not None else pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = daily_override.copy() if daily_override is not None else pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    vix_series = (
        ohlc[ohlc["symbol"] == cfg["symbols"]["primary"]][["trade_date", "vix_close"]]
        .rename(columns={"vix_close": "india_vix"})
    )
    o = ohlc[ohlc["symbol"] == symbol].sort_values("trade_date").reset_index(drop=True)
    o = o.merge(vix_series, on="trade_date", how="left")

    d = daily[daily["symbol"] == symbol].sort_values("trade_date").copy()
    keep_d = [
        "trade_date", "near_dte", "iv_30d_interp", "iv_30d_monthly",
        "pcr_oi_nearest", "pcr_oi_all", "total_oi_contracts", "total_chg_oi", "market_lot",
        "is_expiry_day_any",
    ]
    df = o.merge(d[keep_d], on="trade_date", how="left").sort_values("trade_date").reset_index(drop=True)

    var_floor = float(cfg["target"]["var_floor"])
    ann_days = float(cfg["target"]["trading_days_per_year"])
    pcr_min = float(cfg["features"]["pcr_clip_min"])
    exp_wk_dte = int(cfg["features"]["expiry_week_max_dte"])

    df["prev_close"] = df["close"].shift(1)
    valid_open = df["open"].notna() & df["prev_close"].notna() & (df["open"] > 0) & (df["prev_close"] > 0)
    df["overnight_gap"] = np.where(valid_open, np.log(df["open"] / df["prev_close"]), np.nan)
    df["abs_gap"] = df["overnight_gap"].abs()

    if proxy_type == "close_to_close_sq":
        df["v"] = np.where(df["log_return"].notna(), np.maximum(df["log_return"] ** 2, var_floor), np.nan)
    elif proxy_type == "oc_plus_gk":
        v_gk = (df["overnight_gap"] ** 2) + df["garman_klass_var"]
        df["v"] = np.where(v_gk.notna(), np.maximum(v_gk, var_floor), np.nan)
    else:
        raise ValueError(f"Unknown proxy_type: {proxy_type}")

    d_lag = int(cfg["features"]["har_lags"]["daily"])
    w_lag = int(cfg["features"]["har_lags"]["weekly"])
    m_lag = int(cfg["features"]["har_lags"]["monthly"])
    df["log_v_d"] = 0.5 * np.log(ann_days * df["v"].rolling(d_lag, min_periods=d_lag).mean())
    df["log_v_w"] = 0.5 * np.log(ann_days * df["v"].rolling(w_lag, min_periods=w_lag).mean())
    df["log_v_m"] = 0.5 * np.log(ann_days * df["v"].rolling(m_lag, min_periods=m_lag).mean())

    df["log_vix"] = np.where(df["india_vix"].notna() & (df["india_vix"] > 0), np.log(df["india_vix"] / 100.0), np.nan)
    df["iv_spread"] = (df[iv_col] - df["india_vix"]) / 100.0
    df["log_pcr_near"] = np.where(df["pcr_oi_nearest"].notna(), np.log(df["pcr_oi_nearest"].clip(lower=pcr_min)), np.nan)
    df["log_pcr_all"] = np.where(df["pcr_oi_all"].notna(), np.log(df["pcr_oi_all"].clip(lower=pcr_min)), np.nan)

    total_oi_qty = df["total_oi_contracts"] * df["market_lot"]
    df["rel_chg_oi"] = np.where(total_oi_qty > 0, df["total_chg_oi"] / total_oi_qty, np.nan)
    df["is_expiry_week"] = np.where(df["near_dte"].notna(), (df["near_dte"] <= exp_wk_dte).astype(float), np.nan)
    df["weekday"] = df["trade_date"].dt.weekday.astype(float)

    for h in cfg["target"]["horizons"]:
        h = int(h)
        fwd_var = ann_days * df["v"].rolling(h, min_periods=h).mean().shift(-h)
        df[f"V_h{h}"] = fwd_var
        df[f"y_h{h}"] = 0.5 * np.log(fwd_var)
        df[f"target_end_h{h}"] = df["trade_date"].shift(-h)

    start_dt = pd.Timestamp(cfg["split"]["non_vix_train_start"])
    df = df[df["trade_date"] >= start_dt].sort_values("trade_date").reset_index(drop=True)
    return df


def run_part_a_models(panel: pd.DataFrame, cfg: dict) -> dict[int, pd.DataFrame]:
    """Run expanding-window annual walk-forward forecasts for M1, M3, M4, M5 only."""
    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])
    non_vix_start = pd.Timestamp(cfg["split"]["non_vix_train_start"])
    vix_start = pd.Timestamp(cfg["split"]["vix_train_start"])
    horizons = [int(h) for h in cfg["target"]["horizons"]]
    cont_cols = list(cfg["features"]["m4_continuous_cols"])
    lgb_cols = cont_cols + ["weekday"]

    m5_params = {k: v for k, v in cfg["models"]["M5_lgbm"].items() if k != "smearing"}
    m5_params["verbose"] = -1

    test_years = sorted(
        panel.loc[(panel["trade_date"] >= test_start) & (panel["trade_date"] <= test_end), "trade_date"]
        .dt.year.unique().tolist()
    )

    out_by_h: dict[int, pd.DataFrame] = {}
    for h in horizons:
        y_col = f"y_h{h}"
        v_col = f"V_h{h}"
        end_col = f"target_end_h{h}"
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

            # M1 log-HAR
            X1_tr = np.column_stack([np.ones(len(tr_all)), tr_all[["log_v_d", "log_v_w", "log_v_m"]].values])
            X1_te = np.column_stack([np.ones(len(te)), te[["log_v_d", "log_v_w", "log_v_m"]].values])
            v1, y1 = pl._fit_ols_with_smearing(X1_tr, tr_all[y_col].values, X1_te)
            pred["var_M1_log_har"] = v1
            pred["log_vol_M1_log_har"] = y1

            # M3 VIX-OLS
            X3_tr = np.column_stack([np.ones(len(tr_vix)), tr_vix["log_vix"].values])
            X3_te = np.column_stack([np.ones(len(te)), te["log_vix"].values])
            v3, y3 = pl._fit_ols_with_smearing(X3_tr, tr_vix[y_col].values, X3_te)
            pred["var_M3_vix_ols"] = v3
            pred["log_vol_M3_vix_ols"] = y3

            # M4 HAR-X
            X4_tr, X4_te = pl._build_m4_design(tr_vix, te, cont_cols)
            v4, y4 = pl._fit_ols_with_smearing(X4_tr, tr_vix[y_col].values, X4_te)
            pred["var_M4_har_x"] = v4
            pred["log_vol_M4_har_x"] = y4

            # M5 LightGBM
            m5 = lgb.LGBMRegressor(**m5_params)
            m5.fit(tr_vix[lgb_cols], tr_vix[y_col].values)
            smear5 = float(np.mean(np.exp(2.0 * (tr_vix[y_col].values - m5.predict(tr_vix[lgb_cols])))))
            y5 = m5.predict(te[lgb_cols])
            pred["var_M5_lgbm"] = smear5 * np.exp(2.0 * y5)
            pred["log_vol_M5_lgbm"] = y5

            chunks.append(pred)

        out_by_h[h] = pd.concat(chunks, ignore_index=True).sort_values("trade_date").reset_index(drop=True)
    return out_by_h


def _eval_part_a_slices(df: pd.DataFrame, cfg: dict):
    dt = pd.to_datetime(df["trade_date"])
    yield "full", np.ones(len(df), dtype=bool)
    yield "excl_2020", (dt.dt.year != 2020).values
    yield "excl_2024_election", (~((dt >= "2024-05-20") & (dt <= "2024-06-14"))).values


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = pl.load_config()
    n_rep = int(cfg["evaluation"]["bootstrap_reps"])
    b_min = int(cfg["evaluation"]["bootstrap_block_min"])
    b_seed = int(cfg["evaluation"]["bootstrap_seed"])

    experiments = [
        ("baseline_vcc_interp", "close_to_close_sq", "iv_30d_interp"),
        ("robust_i_vocgk", "oc_plus_gk", "iv_30d_interp"),
        ("robust_ii_iv_monthly", "close_to_close_sq", "iv_30d_monthly"),
    ]

    metric_rows = []
    dm_rows = []
    special_2020_rows = []

    for exp_name, proxy_type, iv_col in experiments:
        for sym in [cfg["symbols"]["primary"], cfg["symbols"]["secondary"]]:
            panel = build_phase2_panel(sym, cfg, proxy_type=proxy_type, iv_col=iv_col)
            by_h = run_part_a_models(panel, cfg)

            for h, df in by_h.items():
                df.to_parquet(DATA_DIR / f"part_a_{exp_name}_{sym}_h{h}.parquet", index=False, compression="zstd")

                for slice_name, mask in _eval_part_a_slices(df, cfg):
                    sub = df.loc[mask]
                    y_var = sub["y_true_var"].values
                    y_log = sub["y_true_log_vol"].values
                    q_arrs = {}
                    for m in PART_A_MODELS:
                        yv = sub[f"var_{m}"].values
                        yl = sub[f"log_vol_{m}"].values
                        qa = ev.compute_qlike_series(y_var, yv)
                        q_arrs[m] = qa
                        mz_i, mz_s, mz_r2 = ev.compute_mz(y_var, yv)
                        metric_rows.append({
                            "experiment": exp_name,
                            "symbol": sym,
                            "horizon": h,
                            "slice": slice_name,
                            "n_obs": len(sub),
                            "model": m,
                            "qlike": float(np.mean(qa)),
                            "mae_log_vol": float(np.mean(np.abs(y_log - yl))),
                            "mz_var_slope": mz_s,
                            "mz_var_intercept": mz_i,
                            "mz_var_r2": mz_r2,
                        })

                    # DM vs M3_vix_ols on full, excl_2020, excl_2024_election
                    b_len = max(h, b_min)
                    for m in PART_A_MODELS:
                        if m == "M3_vix_ols":
                            continue
                        d = q_arrs[m] - q_arrs["M3_vix_ols"]
                        dbar, dm_stat, pval = ev.newey_west_dm(d, lag=h)
                        ci_lo, ci_hi = ev.circular_block_bootstrap_ci(d, block_len=b_len, n_rep=n_rep, seed=b_seed)
                        dm_rows.append({
                            "experiment": exp_name,
                            "symbol": sym,
                            "horizon": h,
                            "slice": slice_name,
                            "n_obs": len(sub),
                            "model": m,
                            "baseline": "M3_vix_ols",
                            "mean_qlike_diff": dbar,
                            "boot_ci95_low": ci_lo,
                            "boot_ci95_high": ci_hi,
                            "dm_nw_stat": dm_stat,
                            "dm_p_value": pval,
                            "beats_m3_at_5pct": bool(dm_stat < 0 and pval < 0.05),
                        })

                # Special 2020 h=21 M3 vs M1 with and without 2020 Feb-Apr window
                if h == 21:
                    dt = pd.to_datetime(df["trade_date"])
                    y20 = df[dt.dt.year == 2020].copy()
                    dt20 = pd.to_datetime(y20["trade_date"])
                    for w_label, m20 in [
                        ("2020_full", np.ones(len(y20), dtype=bool)),
                        ("2020_excl_Feb_Apr", (~((dt20 >= "2020-02-01") & (dt20 <= "2020-04-30"))).values),
                    ]:
                        sub20 = y20.loc[m20]
                        q1 = ev.compute_qlike_series(sub20["y_true_var"].values, sub20["var_M1_log_har"].values)
                        q3 = ev.compute_qlike_series(sub20["y_true_var"].values, sub20["var_M3_vix_ols"].values)
                        mae1 = float(np.mean(np.abs(sub20["y_true_log_vol"] - sub20["log_vol_M1_log_har"])))
                        mae3 = float(np.mean(np.abs(sub20["y_true_log_vol"] - sub20["log_vol_M3_vix_ols"])))
                        d = q3 - q1
                        dbar, dm_stat, pval = ev.newey_west_dm(d, lag=21)
                        ci_lo, ci_hi = ev.circular_block_bootstrap_ci(d, block_len=21, n_rep=n_rep, seed=b_seed)
                        special_2020_rows.append({
                            "experiment": exp_name,
                            "symbol": sym,
                            "window": w_label,
                            "n_obs": len(sub20),
                            "M1_qlike": float(np.mean(q1)),
                            "M3_qlike": float(np.mean(q3)),
                            "M1_mae_log_vol": mae1,
                            "M3_mae_log_vol": mae3,
                            "diff_M3_minus_M1": dbar,
                            "boot_ci95_low": ci_lo,
                            "boot_ci95_high": ci_hi,
                            "dm_nw_stat": dm_stat,
                            "dm_p_value": pval,
                        })

    m_df = pd.DataFrame(metric_rows)
    dm_df = pd.DataFrame(dm_rows)
    s20_df = pd.DataFrame(special_2020_rows)

    m_df.to_csv(DATA_DIR / "part_a_results.csv", index=False)
    dm_df.to_csv(DATA_DIR / "part_a_dm.csv", index=False)
    s20_df.to_csv(DATA_DIR / "part_a_2020_h21.csv", index=False)

    print("=== Part A Full Period NIFTY QLIKE by Experiment ===")
    print(
        m_df[(m_df["symbol"] == "NIFTY") & (m_df["slice"] == "full")]
        .pivot(index=["horizon", "model"], columns="experiment", values="qlike")
        .to_string()
    )
    print("\n=== Part A 2020 h=21 M3 vs M1 (with vs without Feb-Apr) ===")
    print(s20_df.to_string(index=False))


if __name__ == "__main__":
    main()
