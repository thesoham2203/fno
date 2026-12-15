"""Pre-2016 ONLY validation & hyperparameter selection script (strictly < 2016-01-01).

Explores M1 HAR representation, M2 GARCH mean spec, M4 feature scaling/imputation,
and M5 LightGBM shallow regularized hyperparameters using ONLY 2005-2015 data.
"""

from __future__ import annotations

import math
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from arch import arch_model

VAR_FLOOR = 1.0e-8


def qlike(y_var: np.ndarray, yhat_var: np.ndarray) -> float:
    ratio = np.clip(y_var, VAR_FLOOR, None) / np.clip(yhat_var, VAR_FLOOR, None)
    return float(np.mean(ratio - np.log(ratio) - 1.0))


def build_pre2016_panel(symbol: str = "NIFTY") -> pd.DataFrame:
    ohlc = pd.read_parquet(r"D:\fno\store\index_ohlc_vix.parquet")
    daily = pd.read_parquet(r"D:\fno\research\daily_index_with_monthly_iv.parquet")
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    # Always pull India VIX from NIFTY series for market-wide VIX
    vix_series = (
        ohlc[ohlc["symbol"] == "NIFTY"][["trade_date", "vix_close"]]
        .rename(columns={"vix_close": "india_vix"})
    )

    o = ohlc[ohlc["symbol"] == symbol].sort_values("trade_date").copy()
    o = o.merge(vix_series, on="trade_date", how="left")
    d = daily[daily["symbol"] == symbol].sort_values("trade_date").copy()
    keep_d = [
        "trade_date", "near_dte", "iv_30d_interp", "iv_30d_monthly",
        "pcr_oi_nearest", "pcr_oi_all", "total_oi_contracts", "total_chg_oi", "market_lot",
        "is_expiry_day_any",
    ]
    df = o.merge(d[keep_d], on="trade_date", how="left")
    df = df[df["trade_date"] >= "2005-01-01"].sort_values("trade_date").reset_index(drop=True)

    df["prev_close"] = df["close"].shift(1)
    df["overnight_gap"] = np.log(df["open"] / df["prev_close"])
    df["abs_gap"] = df["overnight_gap"].abs()

    v_raw = (df["log_return"] ** 2).clip(lower=VAR_FLOOR)
    df["v"] = v_raw
    df["log_v_d"] = 0.5 * np.log(252.0 * df["v"])
    df["log_v_w"] = 0.5 * np.log(252.0 * df["v"].rolling(5, min_periods=5).mean())
    df["log_v_m"] = 0.5 * np.log(252.0 * df["v"].rolling(22, min_periods=22).mean())

    df["log_vix"] = np.log(df["india_vix"] / 100.0)
    df["iv_spread"] = (df["iv_30d_interp"] - df["india_vix"]) / 100.0
    df["log_pcr_near"] = np.log(df["pcr_oi_nearest"].clip(lower=1e-3))
    df["log_pcr_all"] = np.log(df["pcr_oi_all"].clip(lower=1e-3))
    total_oi_qty = df["total_oi_contracts"] * df["market_lot"]
    df["rel_chg_oi"] = np.where(total_oi_qty > 0, df["total_chg_oi"] / total_oi_qty, np.nan)
    df["is_expiry_week"] = (df["near_dte"] <= 6).astype(float)
    df["weekday"] = df["trade_date"].dt.weekday.astype(float)

    for h in [1, 5, 10, 21]:
        fwd_var = 252.0 * df["v"].rolling(h).mean().shift(-h)
        df[f"V_h{h}"] = fwd_var
        df[f"y_h{h}"] = 0.5 * np.log(fwd_var)

    # STRICT PRE-2016 FILTER
    pre = df[df["trade_date"] < "2016-01-01"].copy()
    return pre


def eval_pre2016() -> None:
    df = build_pre2016_panel("NIFTY")
    # Pre-2016 walk-forward CV folds: predict 2013, 2014, 2015 expanding from 2010-07-19
    vix_df = df[df["trade_date"] >= "2010-07-19"].copy()
    feat_cols = [
        "log_v_d", "log_v_w", "log_v_m", "log_vix", "iv_spread",
        "log_pcr_near", "log_pcr_all", "rel_chg_oi", "near_dte",
        "is_expiry_week", "weekday", "overnight_gap", "abs_gap",
    ]

    print("=== Pre-2016 (2013-2015 CV) LightGBM grid on NIFTY h in {1, 5, 21} ===")
    configs = [
        {"name": "d2_l4_mc50_reg5", "max_depth": 2, "num_leaves": 4, "min_child_samples": 50, "learning_rate": 0.03, "n_estimators": 120, "reg_alpha": 1.0, "reg_lambda": 5.0, "subsample": 0.8, "colsample_bytree": 0.8},
        {"name": "d3_l6_mc40_reg5", "max_depth": 3, "num_leaves": 6, "min_child_samples": 40, "learning_rate": 0.03, "n_estimators": 150, "reg_alpha": 1.0, "reg_lambda": 5.0, "subsample": 0.8, "colsample_bytree": 0.8},
        {"name": "d3_l7_mc60_reg10", "max_depth": 3, "num_leaves": 7, "min_child_samples": 60, "learning_rate": 0.02, "n_estimators": 200, "reg_alpha": 2.0, "reg_lambda": 10.0, "subsample": 0.8, "colsample_bytree": 0.8},
        {"name": "d2_l3_mc80_reg10", "max_depth": 2, "num_leaves": 3, "min_child_samples": 80, "learning_rate": 0.03, "n_estimators": 150, "reg_alpha": 2.0, "reg_lambda": 10.0, "subsample": 0.8, "colsample_bytree": 0.8},
    ]

    for h in [1, 5, 21]:
        y_col, v_col = f"y_h{h}", f"V_h{h}"
        # Keep only targets whose window ends strictly before 2016-01-01
        valid_years = [2013, 2014, 2015]
        # Simple HAR + VIX baseline on same folds
        har_q, vix_q = [], []
        cfg_q = {c["name"]: [] for c in configs}

        for yr in valid_years:
            cutoff = pd.Timestamp(f"{yr}-01-01")
            end_yr = pd.Timestamp(f"{yr + 1}-01-01")
            # Target at row i ends at index i+h
            tr_mask = (vix_df["trade_date"] < cutoff) & (vix_df["trade_date"].shift(-h) < cutoff) & vix_df[y_col].notna()
            te_mask = (vix_df["trade_date"] >= cutoff) & (vix_df["trade_date"] < end_yr) & (vix_df["trade_date"].shift(-h) < pd.Timestamp("2016-01-01")) & vix_df[y_col].notna()
            tr = vix_df[tr_mask]
            te = vix_df[te_mask]

            # HAR-log OLS
            X_tr = np.column_stack([np.ones(len(tr)), tr[["log_v_d", "log_v_w", "log_v_m"]].values])
            X_te = np.column_stack([np.ones(len(te)), te[["log_v_d", "log_v_w", "log_v_m"]].values])
            beta, *_ = np.linalg.lstsq(X_tr, tr[y_col].values, rcond=None)
            smear_h = np.mean(np.exp(2.0 * (tr[y_col].values - X_tr @ beta)))
            har_q.append((te[v_col].values, smear_h * np.exp(2.0 * (X_te @ beta))))

            # VIX-OLS
            Xv_tr = np.column_stack([np.ones(len(tr)), tr["log_vix"].values])
            Xv_te = np.column_stack([np.ones(len(te)), te["log_vix"].values])
            bv, *_ = np.linalg.lstsq(Xv_tr, tr[y_col].values, rcond=None)
            smear_v = np.mean(np.exp(2.0 * (tr[y_col].values - Xv_tr @ bv)))
            vix_q.append((te[v_col].values, smear_v * np.exp(2.0 * (Xv_te @ bv))))

            for c in configs:
                params = {k: v for k, v in c.items() if k != "name"}
                m = lgb.LGBMRegressor(**params, random_state=42, n_jobs=4, verbose=-1)
                m.fit(tr[feat_cols], tr[y_col].values)
                smear_l = np.mean(np.exp(2.0 * (tr[y_col].values - m.predict(tr[feat_cols]))))
                cfg_q[c["name"]].append((te[v_col].values, smear_l * np.exp(2.0 * m.predict(te[feat_cols]))))

        hq = qlike(np.concatenate([x[0] for x in har_q]), np.concatenate([x[1] for x in har_q]))
        vq = qlike(np.concatenate([x[0] for x in vix_q]), np.concatenate([x[1] for x in vix_q]))
        scores = {k: round(qlike(np.concatenate([x[0] for x in v]), np.concatenate([x[1] for x in v])), 4) for k, v in cfg_q.items()}
        print(f"h={h:2d}: HAR={hq:.4f}, VIX={vq:.4f}, LGBM={scores}")

    # Test GARCH mean='Zero' vs 'Constant' on 2005-2015 (forecasting 2013-2015)
    print("\n=== Pre-2016 GJR-GARCH(1,1) Student-t Check ===")
    for mean_spec in ["Zero", "Constant"]:
        q_res = {1: [], 5: [], 21: []}
        for yr in [2013, 2014, 2015]:
            cutoff = pd.Timestamp(f"{yr}-01-01")
            end_yr = pd.Timestamp(f"{yr + 1}-01-01")
            train_rets = df.loc[(df["trade_date"] < cutoff) & df["log_return"].notna(), "log_return"].values * 100.0
            full_df = df[(df["trade_date"] < end_yr) & df["log_return"].notna()].reset_index(drop=True)
            fit_mod = arch_model(train_rets, vol="GARCH", p=1, o=1, q=1, mean=mean_spec, dist="t")
            res = fit_mod.fit(disp="off")
            fixed_mod = arch_model(full_df["log_return"].values * 100.0, vol="GARCH", p=1, o=1, q=1, mean=mean_spec, dist="t")
            fcast = fixed_mod.fix(res.params).forecast(horizon=21, start=len(train_rets) - 1, reindex=False)
            # fcast.variance rows match full_df indices starting at len(train_rets)-1
            test_mask = (full_df["trade_date"] >= cutoff) & (full_df["trade_date"] < end_yr)
            # Extract forecasts for exact rows in test_mask
            idx_map = {full_df["trade_date"].iloc[len(train_rets) - 1 + j]: j for j in range(len(fcast.variance))}
            for h in [1, 5, 21]:
                sub = full_df[test_mask & (full_df["trade_date"].shift(-h) < pd.Timestamp("2016-01-01")) & full_df[f"V_h{h}"].notna()]
                preds = []
                for dt in sub["trade_date"]:
                    row_j = idx_map[dt]
                    # variance in pct^2 -> divide by 10000 to decimal daily variance, *252 to annualized
                    var_daily_pct2 = fcast.variance.iloc[row_j, :h].values
                    mean_sq = (float(res.params.get("mu", 0.0)) ** 2) if mean_spec == "Constant" else 0.0
                    preds.append(252.0 * float(np.mean(var_daily_pct2 + mean_sq)) / 10000.0)
                q_res[h].append((sub[f"V_h{h}"].values, np.array(preds)))
        print(f"mean={mean_spec:8s}: " + ", ".join(
            f"h={h}: {qlike(np.concatenate([x[0] for x in q_res[h]]), np.concatenate([x[1] for x in q_res[h]])):.4f}"
            for h in [1, 5, 21]
        ))


if __name__ == "__main__":
    eval_pre2016()
