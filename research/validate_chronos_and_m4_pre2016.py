import os
os.environ["MPLCONFIGDIR"] = r"D:\fno\research\.mplconfig"
os.environ["HF_HUB_OFFLINE"] = "1"

import numpy as np
import pandas as pd
import lightgbm as lgb
from chronos import Chronos2Pipeline
import sys
sys.path.insert(0, r"D:\fno\research")
import tune_pre2016 as tp

pre = tp.build_pre2016_panel("NIFTY")
vix_df = pre[pre["trade_date"] >= "2010-07-19"].reset_index(drop=True)

# 1. Check M4 OLS and M1/M3/M5 on 2013-2015 pre-2016 folds
m4_raw_cols = [
    "log_v_d", "log_v_w", "log_v_m", "log_vix", "iv_spread",
    "log_pcr_near", "log_pcr_all", "rel_chg_oi", "near_dte",
    "is_expiry_week", "overnight_gap", "abs_gap",
]

def build_m4_matrix(tr_df: pd.DataFrame, te_df: pd.DataFrame):
    meds = tr_df[m4_raw_cols].median()
    def _prep(d):
        X = d[m4_raw_cols].fillna(meds).copy()
        X["iv_missing"] = d["iv_spread"].isna().astype(float)
        # weekday dummies (Mon=0,Tue=1,Wed=2,Fri=4,Wknd>=5; Thu=3 ref)
        wd = d["weekday"].astype(int)
        for k, nm in [(0, "wd_mon"), (1, "wd_tue"), (2, "wd_wed"), (4, "wd_fri")]:
            X[nm] = (wd == k).astype(float)
        X["wd_wknd"] = (wd >= 5).astype(float)
        return np.column_stack([np.ones(len(X)), X.values]), ["const"] + list(X.columns)
    Xtr, names = _prep(tr_df)
    Xte, _ = _prep(te_df)
    return Xtr, Xte, names

print("=== Pre-2016 (2013-2015) M1/M3/M4/M5 Check ===")
lgb_cfg = dict(max_depth=2, num_leaves=4, min_child_samples=60, learning_rate=0.03, n_estimators=120,
               reg_alpha=1.5, reg_lambda=8.0, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
               random_state=42, deterministic=True, n_jobs=1, verbose=-1)
lgb_feat_cols = m4_raw_cols + ["weekday"]

for h in [1, 5, 10, 21]:
    y_col, v_col = f"y_h{h}", f"V_h{h}"
    res = {k: [] for k in ["M0", "M1", "M3", "M4", "M5"]}
    for yr in [2013, 2014, 2015]:
        cutoff = pd.Timestamp(f"{yr}-01-01")
        end_yr = pd.Timestamp(f"{yr + 1}-01-01")
        tr = vix_df[(vix_df["trade_date"] < cutoff) & (vix_df["trade_date"].shift(-h) < cutoff) & vix_df[y_col].notna()]
        te = vix_df[(vix_df["trade_date"] >= cutoff) & (vix_df["trade_date"] < end_yr) & (vix_df["trade_date"].shift(-h) < pd.Timestamp("2016-01-01")) & vix_df[y_col].notna()]

        # M0 naive 22-day mean
        res["M0"].append((te[v_col].values, 252.0 * np.exp(2.0 * te["log_v_m"].values) / 252.0))

        # M1 HAR
        X1_tr = np.column_stack([np.ones(len(tr)), tr[["log_v_d", "log_v_w", "log_v_m"]].values])
        X1_te = np.column_stack([np.ones(len(te)), te[["log_v_d", "log_v_w", "log_v_m"]].values])
        b1, *_ = np.linalg.lstsq(X1_tr, tr[y_col].values, rcond=None)
        s1 = np.mean(np.exp(2.0 * (tr[y_col].values - X1_tr @ b1)))
        res["M1"].append((te[v_col].values, s1 * np.exp(2.0 * (X1_te @ b1))))

        # M3 VIX-OLS
        X3_tr = np.column_stack([np.ones(len(tr)), tr["log_vix"].values])
        X3_te = np.column_stack([np.ones(len(te)), te["log_vix"].values])
        b3, *_ = np.linalg.lstsq(X3_tr, tr[y_col].values, rcond=None)
        s3 = np.mean(np.exp(2.0 * (tr[y_col].values - X3_tr @ b3)))
        res["M3"].append((te[v_col].values, s3 * np.exp(2.0 * (X3_te @ b3))))

        # M4 HAR-X
        X4_tr, X4_te, _ = build_m4_matrix(tr, te)
        b4, *_ = np.linalg.lstsq(X4_tr, tr[y_col].values, rcond=None)
        s4 = np.mean(np.exp(2.0 * (tr[y_col].values - X4_tr @ b4)))
        res["M4"].append((te[v_col].values, s4 * np.exp(2.0 * (X4_te @ b4))))

        # M5 LightGBM
        m5 = lgb.LGBMRegressor(**lgb_cfg)
        m5.fit(tr[lgb_feat_cols], tr[y_col].values)
        s5 = np.mean(np.exp(2.0 * (tr[y_col].values - m5.predict(tr[lgb_feat_cols]))))
        res["M5"].append((te[v_col].values, s5 * np.exp(2.0 * m5.predict(te[lgb_feat_cols]))))

    line = f"h={h:2d}: " + ", ".join(f"{k}={tp.qlike(np.concatenate([a for a,_ in v]), np.concatenate([b for _,b in v])):.4f}" for k, v in res.items())
    print(line)

# 2. Check Chronos-2 zero-shot on 2015 pre-2016 ONLY (last 200 days before 2015-12-01)
print("\n=== Pre-2016 Chronos-2 Zero-Shot Mapping Check (2015 NIFTY, n=200) ===")
pipe = Chronos2Pipeline.from_pretrained(r"D:\fno\research\chronos2_weights", device_map="cpu", local_files_only=True)
print("Chronos2 built-in quantiles:", pipe.quantiles)

full_log_v = np.log(pre["v"].values).astype(np.float32)
full_log_vix = pre["log_vix"].values.astype(np.float32)
idx_2015 = pre.index[(pre["trade_date"] >= "2015-01-01") & (pre["trade_date"] <= "2015-11-25")].tolist()

univ_inputs = [full_log_v[i - 511 : i + 1] for i in idx_2015]
cov_inputs = [
    {"target": full_log_v[i - 511 : i + 1],
     "past_covariates": {"log_vix": full_log_vix[i - 511 : i + 1]}}
    for i in idx_2015
]

q_grid = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
q_u, m_u = pipe.predict_quantiles(univ_inputs, prediction_length=21, quantile_levels=q_grid, context_length=512, batch_size=64)
q_c, m_c = pipe.predict_quantiles(cov_inputs, prediction_length=21, quantile_levels=q_grid, context_length=512, batch_size=64)
# Stack -> (N, 21, Q) and (N, 21)
qu_arr = np.stack([t.squeeze(0).numpy() for t in q_u])
qc_arr = np.stack([t.squeeze(0).numpy() for t in q_c])
mu_arr = np.stack([t.squeeze(0).numpy() for t in m_u])
mc_arr = np.stack([t.squeeze(0).numpy() for t in m_c])

for label, q_arr, m_arr in [("M6_univ", qu_arr, mu_arr), ("M6_cov", qc_arr, mc_arr)]:
    # Compare: (a) exp(median) directly, (b) mean_q(exp(q)) across [0.1..0.9], (c) mean_q(exp(q)) across [0.05..0.95]
    mid9 = slice(1, -1)  # 0.1..0.9
    q_slice_9 = q_arr[:, :, mid9]
    for h in [1, 5, 21]:
        y_true_v = pre.loc[idx_2015, f"V_h{h}"].values
        v_med = 252.0 * np.mean(np.exp(m_arr[:, :h]), axis=1)
        v_q9 = 252.0 * np.mean(np.mean(np.exp(q_slice_9[:, :h, :]), axis=-1), axis=1)
        v_q11 = 252.0 * np.mean(np.mean(np.exp(q_arr[:, :h, :]), axis=-1), axis=1)
        print(f"  {label} h={h:2d}: median QLIKE={tp.qlike(y_true_v, v_med):.4f}, exp(q[0.1..0.9]) QLIKE={tp.qlike(y_true_v, v_q9):.4f}, exp(q[0.05..0.95]) QLIKE={tp.qlike(y_true_v, v_q11):.4f} (mean_true={y_true_v.mean():.5f}, mean_q9={v_q9.mean():.5f}, mean_q11={v_q11.mean():.5f})")
