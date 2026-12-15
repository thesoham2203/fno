"""Walk-forward volatility forecasting pipeline (M0-M6) using frozen research/config.yaml.

Zero lookahead leakage by construction:
- Reads ONLY D:\\fno\\store\\index_ohlc_vix.parquet and D:\\fno\\research\\daily_index_with_monthly_iv.parquet
- All features at date t use information at or prior to close of t.
- Walk-forward refits annually each January with strict embargo (target_end_date < cutoff).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Optional

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import lightgbm as lgb
import numpy as np
import pandas as pd
import yaml
from arch import arch_model

DEFAULT_CONFIG_PATH = Path(r"D:\fno\research\config.yaml")

MODEL_ORDER = [
    "M0_naive",
    "M1_log_har",
    "M2_gjr_garch",
    "M3_vix_ols",
    "M4_har_x",
    "M5_lgbm",
    "M6_chronos2_univ",
    "M6_chronos2_cov",
]


def load_config(config_path: Path | str = DEFAULT_CONFIG_PATH) -> dict:
    with Path(config_path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def compute_config_hash(config_path: Path | str = DEFAULT_CONFIG_PATH) -> str:
    return hashlib.sha256(Path(config_path).read_bytes()).hexdigest()


def build_feature_target_panel(
    symbol: str,
    cfg: dict,
    ohlc_override: Optional[pd.DataFrame] = None,
    daily_override: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Build causal feature & multi-horizon target panel for one symbol.

    Passing sliced ohlc_override / daily_override (<= t0) produces identical features
    up to t0 as full history, enforcing strict causality.
    """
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

    # Variance proxy selected in pre-test verification (close-to-close squared returns, floored at var_floor)
    df["v"] = np.where(df["log_return"].notna(), np.maximum(df["log_return"] ** 2, var_floor), np.nan)
    df["log_v_daily_raw"] = np.log(df["v"])

    d_lag = int(cfg["features"]["har_lags"]["daily"])
    w_lag = int(cfg["features"]["har_lags"]["weekly"])
    m_lag = int(cfg["features"]["har_lags"]["monthly"])
    df["log_v_d"] = 0.5 * np.log(ann_days * df["v"].rolling(d_lag, min_periods=d_lag).mean())
    df["log_v_w"] = 0.5 * np.log(ann_days * df["v"].rolling(w_lag, min_periods=w_lag).mean())
    df["log_v_m"] = 0.5 * np.log(ann_days * df["v"].rolling(m_lag, min_periods=m_lag).mean())

    df["log_vix"] = np.where(df["india_vix"].notna() & (df["india_vix"] > 0), np.log(df["india_vix"] / 100.0), np.nan)
    df["iv_spread"] = (df["iv_30d_interp"] - df["india_vix"]) / 100.0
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

    # Trim to >= non_vix_train_start AFTER computing lags using late-2004 closes
    start_dt = pd.Timestamp(cfg["split"]["non_vix_train_start"])
    df = df[df["trade_date"] >= start_dt].sort_values("trade_date").reset_index(drop=True)
    return df


def _build_m4_design(tr_df: pd.DataFrame, te_df: pd.DataFrame, cont_cols: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Build strictly fold-median-imputed OLS design matrix with missing & weekday indicators."""
    medians = tr_df[cont_cols].median().fillna(0.0)

    def _encode(d: pd.DataFrame) -> np.ndarray:
        x_cont = d[cont_cols].fillna(medians).copy()
        x_cont["iv_missing"] = d["iv_spread"].isna().astype(float)
        x_cont["fno_gap_missing"] = d["near_dte"].isna().astype(float)
        wd = d["weekday"].fillna(3).astype(int)
        for code, nm in [(0, "wd_mon"), (1, "wd_tue"), (2, "wd_wed"), (4, "wd_fri")]:
            x_cont[nm] = (wd == code).astype(float)
        x_cont["wd_wknd"] = (wd >= 5).astype(float)
        return np.column_stack([np.ones(len(x_cont)), x_cont.values])

    return _encode(tr_df), _encode(te_df)


def _fit_ols_with_smearing(X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    beta, *_ = np.linalg.lstsq(X_tr, y_tr, rcond=None)
    yhat_tr = X_tr @ beta
    smear = float(np.mean(np.exp(2.0 * (y_tr - yhat_tr))))
    yhat_te = X_te @ beta
    Vhat_te = smear * np.exp(2.0 * yhat_te)
    return Vhat_te, yhat_te


def run_classical_walkforward(
    panel: pd.DataFrame,
    cfg: dict,
    shuffle_features_seed: Optional[int] = None,
    shuffle_models: tuple[str, ...] = ("M4_har_x", "M5_lgbm"),
) -> dict[int, pd.DataFrame]:
    """Run expanding-window annual walk-forward forecasts for M0, M1, M2, M3, M4, M5.

    If shuffle_features_seed is provided, randomly permutes feature rows (keeping targets aligned
    to dates) within shuffled models' feature matrices ONLY for permutation testing.
    """
    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])
    non_vix_start = pd.Timestamp(cfg["split"]["non_vix_train_start"])
    vix_start = pd.Timestamp(cfg["split"]["vix_train_start"])
    horizons = [int(h) for h in cfg["target"]["horizons"]]
    cont_cols = list(cfg["features"]["m4_continuous_cols"])
    lgb_cols = cont_cols + ["weekday"]
    ann_days = float(cfg["target"]["trading_days_per_year"])
    var_floor = float(cfg["target"]["var_floor"])

    m5_params = {
        k: v for k, v in cfg["models"]["M5_lgbm"].items()
        if k != "smearing"
    }
    m5_params["verbose"] = -1

    work = panel.copy()
    if shuffle_features_seed is not None:
        rng = np.random.default_rng(shuffle_features_seed)
        perm_idx = rng.permutation(len(work))
        shuf_cols = list(dict.fromkeys(cont_cols + ["weekday"]))
        shuffled_block = work[shuf_cols].iloc[perm_idx].reset_index(drop=True)
        for c in shuf_cols:
            work[f"_shuf_{c}"] = shuffled_block[c].values
    else:
        shuf_cols = []

    test_years = sorted(
        work.loc[(work["trade_date"] >= test_start) & (work["trade_date"] <= test_end), "trade_date"]
        .dt.year.unique().tolist()
    )

    # Pre-fit M2 GJR-GARCH(1,1) Student-t once per January (covers all horizons h=1..21 simultaneously)
    ret_scale = float(cfg["models"]["M2_gjr_garch"]["return_scale"])
    garch_mean = str(cfg["models"]["M2_gjr_garch"]["mean"])
    garch_dist = str(cfg["models"]["M2_gjr_garch"]["dist"])
    max_h = max(horizons)

    m2_daily_var_paths: dict[pd.Timestamp, np.ndarray] = {}
    m2_conv_flags: dict[int, int] = {}
    df_rets = work[work["log_return"].notna()].sort_values("trade_date").reset_index(drop=True)

    for yr in test_years:
        cutoff = pd.Timestamp(f"{yr}-01-01")
        end_yr = pd.Timestamp(f"{yr + 1}-01-01")
        tr_rets = df_rets.loc[(df_rets["trade_date"] >= non_vix_start) & (df_rets["trade_date"] < cutoff), "log_return"].values * ret_scale
        up_to_yr = df_rets[(df_rets["trade_date"] >= non_vix_start) & (df_rets["trade_date"] < end_yr)].reset_index(drop=True)
        fit_mod = arch_model(tr_rets, vol="GARCH", p=int(cfg["models"]["M2_gjr_garch"]["p"]),
                             o=int(cfg["models"]["M2_gjr_garch"]["o"]), q=int(cfg["models"]["M2_gjr_garch"]["q"]),
                             mean=garch_mean, dist=garch_dist)
        res = fit_mod.fit(disp="off", options={"maxiter": 1000})
        m2_conv_flags[yr] = int(res.convergence_flag)

        fixed_mod = arch_model(up_to_yr["log_return"].values * ret_scale, vol="GARCH",
                               p=int(cfg["models"]["M2_gjr_garch"]["p"]), o=int(cfg["models"]["M2_gjr_garch"]["o"]),
                               q=int(cfg["models"]["M2_gjr_garch"]["q"]), mean=garch_mean, dist=garch_dist)
        start_pos = len(tr_rets) - 1
        fcast = fixed_mod.fix(res.params).forecast(horizon=max_h, start=start_pos, reindex=False)
        mu_sq = (float(res.params.get("mu", 0.0)) ** 2) if garch_mean == "Constant" else 0.0
        var_mat = (fcast.variance.values + mu_sq) / (ret_scale ** 2)  # daily decimal variance (N, max_h)

        test_slice = up_to_yr[up_to_yr["trade_date"] >= cutoff]
        for idx_row in test_slice.index:
            dt = up_to_yr.at[idx_row, "trade_date"]
            pos_in_fcast = idx_row - start_pos
            m2_daily_var_paths[dt] = np.maximum(var_mat[pos_in_fcast], var_floor)

    out_by_h: dict[int, pd.DataFrame] = {}
    for h in horizons:
        y_col = f"y_h{h}"
        v_col = f"V_h{h}"
        end_col = f"target_end_h{h}"
        chunks = []

        for yr in test_years:
            cutoff = pd.Timestamp(f"{yr}-01-01")
            end_yr = pd.Timestamp(f"{yr + 1}-01-01")

            te = work[
                (work["trade_date"] >= max(test_start, cutoff))
                & (work["trade_date"] < min(end_yr, test_end + pd.Timedelta(days=1)))
                & work[y_col].notna()
            ].copy()
            if te.empty:
                continue

            # Embargo purge: target window end_date < cutoff
            tr_all = work[
                (work["trade_date"] >= non_vix_start)
                & (work["trade_date"] < cutoff)
                & (work[end_col] < cutoff)
                & work[y_col].notna()
                & work["log_v_m"].notna()
            ].copy()
            tr_vix = tr_all[tr_all["trade_date"] >= vix_start].copy()

            # Build per-test-row container
            pred = pd.DataFrame({
                "trade_date": te["trade_date"].values,
                "symbol": te["symbol"].values,
                "horizon": h,
                "india_vix": te["india_vix"].values,
                "y_true_var": te[v_col].values,
                "y_true_log_vol": te[y_col].values,
            })

            # M0 naive (22d rolling mean)
            m0_v = np.exp(2.0 * te["log_v_m"].values)
            pred["var_M0_naive"] = m0_v
            pred["log_vol_M0_naive"] = te["log_v_m"].values

            # M1 log-HAR
            X1_tr = np.column_stack([np.ones(len(tr_all)), tr_all[["log_v_d", "log_v_w", "log_v_m"]].values])
            X1_te = np.column_stack([np.ones(len(te)), te[["log_v_d", "log_v_w", "log_v_m"]].values])
            v1, y1 = _fit_ols_with_smearing(X1_tr, tr_all[y_col].values, X1_te)
            pred["var_M1_log_har"] = v1
            pred["log_vol_M1_log_har"] = y1

            # M2 GJR-GARCH(1,1)-t
            v2 = np.array([ann_days * float(np.mean(m2_daily_var_paths[pd.Timestamp(dt)][:h])) for dt in te["trade_date"]])
            pred["var_M2_gjr_garch"] = v2
            pred["log_vol_M2_gjr_garch"] = 0.5 * np.log(v2)

            # M3 VIX-OLS
            X3_tr = np.column_stack([np.ones(len(tr_vix)), tr_vix["log_vix"].values])
            X3_te = np.column_stack([np.ones(len(te)), te["log_vix"].values])
            v3, y3 = _fit_ols_with_smearing(X3_tr, tr_vix[y_col].values, X3_te)
            pred["var_M3_vix_ols"] = v3
            pred["log_vol_M3_vix_ols"] = y3

            # Swap feature view cleanly if permutation test is requested for M4 / M5
            if shuffle_features_seed is not None and "M4_har_x" in shuffle_models:
                tr_m4 = tr_vix.copy()
                te_m4 = te.copy()
                for c in shuf_cols:
                    tr_m4[c] = tr_vix[f"_shuf_{c}"].values
                    te_m4[c] = te[f"_shuf_{c}"].values
            else:
                tr_m4, te_m4 = tr_vix, te

            # M4 HAR-X
            X4_tr, X4_te = _build_m4_design(tr_m4, te_m4, cont_cols)
            v4, y4 = _fit_ols_with_smearing(X4_tr, tr_vix[y_col].values, X4_te)
            pred["var_M4_har_x"] = v4
            pred["log_vol_M4_har_x"] = y4

            # M5 LightGBM
            if shuffle_features_seed is not None and "M5_lgbm" in shuffle_models:
                tr_m5, te_m5 = tr_vix.copy(), te.copy()
                for c in shuf_cols:
                    tr_m5[c] = tr_vix[f"_shuf_{c}"].values
                    te_m5[c] = te[f"_shuf_{c}"].values
            else:
                tr_m5, te_m5 = tr_vix, te

            m5 = lgb.LGBMRegressor(**m5_params)
            m5.fit(tr_m5[lgb_cols], tr_vix[y_col].values)
            smear5 = float(np.mean(np.exp(2.0 * (tr_vix[y_col].values - m5.predict(tr_m5[lgb_cols])))))
            y5 = m5.predict(te_m5[lgb_cols])
            v5 = smear5 * np.exp(2.0 * y5)
            pred["var_M5_lgbm"] = v5
            pred["log_vol_M5_lgbm"] = y5

            chunks.append(pred)

        out_by_h[h] = pd.concat(chunks, ignore_index=True).sort_values("trade_date").reset_index(drop=True)

    return out_by_h


def run_chronos2_zero_shot(
    panel: pd.DataFrame,
    cfg: dict,
    max_windows: Optional[int] = None,
) -> dict[int, pd.DataFrame]:
    """Run zero-shot Chronos-2 (univariate & log_vix covariate) on every test date in panel."""
    from chronos import Chronos2Pipeline

    weights_dir = str(cfg["paths"]["chronos_weights_dir"])
    ctx_len = int(cfg["models"]["M6_chronos2"]["context_length"])
    pred_len = int(cfg["models"]["M6_chronos2"]["prediction_length"])
    batch_size = int(cfg["models"]["M6_chronos2"]["batch_size"])
    q_levels = [float(x) for x in cfg["models"]["M6_chronos2"]["quantile_levels"]]
    q_arr_grid = np.asarray(q_levels, dtype=float)
    device = str(cfg["models"]["M6_chronos2"]["device"])
    ann_days = float(cfg["target"]["trading_days_per_year"])
    var_floor = float(cfg["target"]["var_floor"])
    horizons = [int(h) for h in cfg["target"]["horizons"]]

    test_start = pd.Timestamp(cfg["split"]["test_start"])
    test_end = pd.Timestamp(cfg["split"]["test_end"])

    pipe = Chronos2Pipeline.from_pretrained(weights_dir, device_map=device, local_files_only=True)

    log_v_all = panel["log_v_daily_raw"].values.astype(np.float32)
    log_vix_all = panel["log_vix"].values.astype(np.float32)
    # Test indices where at least h=1 future target exists
    test_idx = panel.index[
        (panel["trade_date"] >= test_start)
        & (panel["trade_date"] <= test_end)
        & panel["V_h1"].notna()
    ].tolist()
    if max_windows is not None:
        test_idx = test_idx[:max_windows]

    univ_inputs = [log_v_all[i - ctx_len + 1 : i + 1] for i in test_idx]
    cov_inputs = [
        {
            "target": log_v_all[i - ctx_len + 1 : i + 1],
            "past_covariates": {"log_vix": log_vix_all[i - ctx_len + 1 : i + 1]},
        }
        for i in test_idx
    ]
    for arr in univ_inputs:
        assert len(arr) == ctx_len and not np.isnan(arr).any()
    for item in cov_inputs:
        assert len(item["target"]) == ctx_len and not np.isnan(item["past_covariates"]["log_vix"]).any()

    qu_list, _ = pipe.predict_quantiles(
        univ_inputs, prediction_length=pred_len, quantile_levels=q_levels, context_length=ctx_len, batch_size=batch_size
    )
    qc_list, _ = pipe.predict_quantiles(
        cov_inputs, prediction_length=pred_len, quantile_levels=q_levels, context_length=ctx_len, batch_size=batch_size
    )

    qu_np = np.clip(np.stack([t.squeeze(0).numpy() for t in qu_list]), -25.0, 2.0)  # (N, 21, Q)
    qc_np = np.clip(np.stack([t.squeeze(0).numpy() for t in qc_list]), -25.0, 2.0)

    # Zero-shot E[v_{t+k}] by trapezoidal integration over quantiles p in [0.01..0.99]
    span = float(q_arr_grid[-1] - q_arr_grid[0])
    daily_ev_u = np.maximum(np.trapezoid(np.exp(qu_np), q_arr_grid, axis=-1) / span, var_floor)  # (N, 21)
    daily_ev_c = np.maximum(np.trapezoid(np.exp(qc_np), q_arr_grid, axis=-1) / span, var_floor)

    test_dates = panel.loc[test_idx, "trade_date"].values
    out_by_h: dict[int, pd.DataFrame] = {}
    for h in horizons:
        mask_h = panel.loc[test_idx, f"V_h{h}"].notna().values
        v_u = ann_days * np.mean(daily_ev_u[mask_h, :h], axis=1)
        v_c = ann_days * np.mean(daily_ev_c[mask_h, :h], axis=1)
        out_by_h[h] = pd.DataFrame({
            "trade_date": test_dates[mask_h],
            "var_M6_chronos2_univ": v_u,
            "log_vol_M6_chronos2_univ": 0.5 * np.log(v_u),
            "var_M6_chronos2_cov": v_c,
            "log_vol_M6_chronos2_cov": 0.5 * np.log(v_c),
        }).sort_values("trade_date").reset_index(drop=True)

    return out_by_h


def run_all_symbols(config_path: Path | str = DEFAULT_CONFIG_PATH) -> dict:
    t0 = time.time()
    cfg = load_config(config_path)
    cfg_hash = compute_config_hash(config_path)
    fcast_dir = Path(cfg["paths"]["forecasts_dir"])
    fcast_dir.mkdir(parents=True, exist_ok=True)

    meta = {"config_hash": cfg_hash, "subsample_step": int(cfg["split"]["subsample_step"]), "symbols": {}}
    for sym in [cfg["symbols"]["primary"], cfg["symbols"]["secondary"]]:
        ts = time.time()
        print(f"[{sym}] Building feature/target panel...", flush=True)
        panel = build_feature_target_panel(sym, cfg)
        print(f"[{sym}] Running M0-M5 expanding walk-forward (refit each Jan)...", flush=True)
        t_c = time.time()
        classical_by_h = run_classical_walkforward(panel, cfg)
        dt_c = time.time() - t_c
        print(f"[{sym}] Running Chronos-2 zero-shot (univ + log_vix cov) on {len(classical_by_h[1])} dates...", flush=True)
        t_m6 = time.time()
        chronos_by_h = run_chronos2_zero_shot(panel, cfg)
        dt_m6 = time.time() - t_m6

        sym_counts = {}
        for h in [int(x) for x in cfg["target"]["horizons"]]:
            merged = classical_by_h[h].merge(chronos_by_h[h], on="trade_date", how="inner")
            assert len(merged) == len(classical_by_h[h]), f"Date alignment mismatch on {sym} h={h}"
            out_pq = fcast_dir / f"{sym}_h{h}.parquet"
            merged.to_parquet(out_pq, index=False, compression="zstd")
            sym_counts[str(h)] = len(merged)

        dt_sym = time.time() - ts
        meta["symbols"][sym] = {
            "total_panel_rows": len(panel),
            "counts_by_h": sym_counts,
            "classical_sec": round(dt_c, 2),
            "chronos2_sec": round(dt_m6, 2),
            "runtime_sec": round(dt_sym, 2),
        }
        print(f"[{sym}] Done in {dt_sym:.1f}s (M0-M5={dt_c:.1f}s, Chronos2={dt_m6:.1f}s) -> counts={sym_counts}", flush=True)

    meta["total_runtime_sec"] = round(time.time() - t0, 2)
    meta_path = Path(cfg["paths"]["research_dir"]) / "run_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


if __name__ == "__main__":
    summary = run_all_symbols()
    print("Pipeline complete:", summary)
