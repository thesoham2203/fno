import inspect
import numpy as np
import pandas as pd
from chronos import Chronos2Pipeline

print("=== Chronos2Pipeline methods & signatures ===")
for name in ["predict", "predict_quantiles", "predict_df"]:
    if hasattr(Chronos2Pipeline, name):
        print(name, inspect.signature(getattr(Chronos2Pipeline, name)))

ohlc = pd.read_parquet(r"D:\fno\store\index_ohlc_vix.parquet")
daily = pd.read_parquet(r"D:\fno\research\daily_index_with_monthly_iv.parquet")
ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
daily["trade_date"] = pd.to_datetime(daily["trade_date"])

for sym in ["NIFTY", "BANKNIFTY"]:
    o = ohlc[(ohlc["symbol"] == sym) & (ohlc["trade_date"] >= "2005-01-01")].sort_values("trade_date").copy()
    d = daily[daily["symbol"] == sym].sort_values("trade_date").copy()
    m = o.merge(d.drop(columns=["spot_final", "spot_source", "is_special_session", "vix_close"], errors="ignore"),
                on=["symbol", "trade_date"], how="left")
    print(f"\n=== {sym} merged OHLC (>=2005-01-01) calendar: rows={len(m)} ===")
    pre = m[m["trade_date"] < "2016-01-01"]
    pre_vix = m[(m["trade_date"] >= "2010-07-19") & (m["trade_date"] < "2016-01-01")]
    tst = m[m["trade_date"] >= "2016-01-01"]
    print(f"  Counts: pre05_15={len(pre)}, pre_vix10_15={len(pre_vix)}, test16_26={len(tst)}")
    feat_cols = ["open", "log_return", "garman_klass_var", "vix_close", "iv_30d_interp", "iv_30d_monthly", "pcr_oi_nearest", "pcr_oi_all", "total_chg_oi", "near_dte"]
    for label, sub in [("pre_vix(2010-15)", pre_vix), ("test(2016-26)", tst)]:
        nulls = {c: int(sub[c].isna().sum()) for c in feat_cols}
        print(f"  Null counts {label}: {nulls}")
    # Check pre-2016 h=1 floor impact on R^2 of simple AR1/HAR on log(v_cc)
    v_cc = pre["log_return"] ** 2
    for fl in [1e-12, 1e-10, 1e-9, 1e-8]:
        y = 0.5 * np.log(252.0 * v_cc.clip(lower=fl))
        valid = y.notna() & y.shift(1).notna()
        corr = float(y[valid].corr(y.shift(1)[valid]))
        print(f"  pre05_15 v_cc floor={fl:.0e}: min_y={y.min():.3f}, p01_y={y.quantile(0.01):.3f}, median_y={y.median():.3f}, AR1_corr={corr:.4f}")
