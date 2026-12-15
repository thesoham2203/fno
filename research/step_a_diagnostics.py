"""Step A diagnostic: monthly-expiry 30d IV interpolation & daily variance proxy selection.

Reads ONLY from D:\\fno\\store\\* (and read-only portal monthly vol CSV for proxy check).
Writes ONLY to D:\\fno\\research\\.
"""

from __future__ import annotations

import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.optimize import brentq

RESEARCH_DIR = Path(r"D:\fno\research")
STORE_DIR = Path(r"D:\fno\store")
PORTAL_VOL_CSV = Path(
    r"D:\fno\Indices & Benchmarks Analysis\Daily Volatility of Major Indices (%)\NSE_dailyVolaitility_Monthly_2026-12-14.csv"
)
INV_SQRT2 = 1.0 / math.sqrt(2.0)


def _bs_straddle_price(S: float, K: float, T: float, sigma: float) -> float:
    if T <= 0 or sigma <= 0:
        return abs(S - K)
    sqrt_t = math.sqrt(T)
    d1 = (math.log(S / K) + 0.5 * sigma * sigma * T) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    return S * math.erf(d1 * INV_SQRT2) - K * math.erf(d2 * INV_SQRT2)


def _solve_bs_straddle_iv(S: float, K: float, T: float, straddle_px: float) -> float:
    if T <= 0 or S <= 0 or K <= 0 or straddle_px <= abs(S - K) + 1e-8:
        return np.nan
    try:
        return brentq(lambda sig: _bs_straddle_price(S, K, T, sig) - straddle_px, 1e-4, 5.0) * 100.0
    except Exception:
        return np.nan


def compute_iv_30d_monthly() -> pd.DataFrame:
    derivs_glob = (STORE_DIR / "index_derivs" / "year=*" / "*.parquet").as_posix()
    con = duckdb.connect()
    monthly_atms = con.execute(f"""
        WITH monthly_exps AS (
            SELECT
                symbol,
                MAX(expiry_date) AS expiry_date
            FROM read_parquet('{derivs_glob}', hive_partitioning=true)
            WHERE symbol IN ('NIFTY', 'BANKNIFTY')
              AND instrument = 'OPTIDX'
            GROUP BY symbol, STRFTIME(expiry_date, '%Y-%m')
        ),
        ce AS (
            SELECT
                d.symbol, d.trade_date, d.expiry_date,
                ANY_VALUE(d.dte) AS dte,
                ANY_VALUE(d.spot_final) AS spot_final,
                d.strike_price,
                MAX(d.px_ref) AS ce_px
            FROM read_parquet('{derivs_glob}', hive_partitioning=true) d
            INNER JOIN monthly_exps m
              ON d.symbol = m.symbol AND d.expiry_date = m.expiry_date
            WHERE d.symbol IN ('NIFTY', 'BANKNIFTY')
              AND d.instrument = 'OPTIDX'
              AND d.dte >= 2
              AND d.option_type = 'CE'
              AND d.px_ref > 0
              AND d.spot_final > 0
            GROUP BY d.symbol, d.trade_date, d.expiry_date, d.strike_price
        ),
        pe AS (
            SELECT
                d.symbol, d.trade_date, d.expiry_date,
                d.strike_price,
                MAX(d.px_ref) AS pe_px
            FROM read_parquet('{derivs_glob}', hive_partitioning=true) d
            INNER JOIN monthly_exps m
              ON d.symbol = m.symbol AND d.expiry_date = m.expiry_date
            WHERE d.symbol IN ('NIFTY', 'BANKNIFTY')
              AND d.instrument = 'OPTIDX'
              AND d.dte >= 2
              AND d.option_type = 'PE'
              AND d.px_ref > 0
            GROUP BY d.symbol, d.trade_date, d.expiry_date, d.strike_price
        )
        SELECT
            ce.symbol,
            ce.trade_date,
            ce.expiry_date,
            ce.dte,
            ce.spot_final,
            ce.strike_price,
            ce.ce_px,
            pe.pe_px,
            (ce.ce_px + pe.pe_px) AS straddle_px
        FROM ce
        INNER JOIN pe
          ON ce.symbol = pe.symbol
         AND ce.trade_date = pe.trade_date
         AND ce.expiry_date = pe.expiry_date
         AND ce.strike_price = pe.strike_price
        QUALIFY ROW_NUMBER() OVER (
            PARTITION BY ce.symbol, ce.trade_date, ce.expiry_date
            ORDER BY ABS(ce.strike_price - ce.spot_final) ASC, ce.strike_price ASC
        ) = 1
        ORDER BY ce.symbol, ce.trade_date, ce.expiry_date
    """).fetchdf()
    con.close()

    by_day: dict[tuple[str, pd.Timestamp], list] = {}
    for r in monthly_atms.itertuples(index=False):
        key = (str(r.symbol), pd.Timestamp(r.trade_date))
        by_day.setdefault(key, []).append((
            int(r.dte),
            float(r.spot_final),
            float(r.strike_price),
            float(r.straddle_px),
        ))

    daily = pd.read_parquet(STORE_DIR / "daily_index.parquet")
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    m_iv = np.full(len(daily), np.nan, dtype=float)
    m_d1 = np.full(len(daily), np.nan, dtype=float)
    m_d2 = np.full(len(daily), np.nan, dtype=float)
    no_bracket_gt30 = 0

    for i, r in enumerate(daily.itertuples(index=False)):
        cands = by_day.get((str(r.symbol), pd.Timestamp(r.trade_date)), [])
        if not cands:
            continue
        lo_cands = sorted([x for x in cands if 2 <= x[0] <= 30], key=lambda x: x[0], reverse=True)
        hi_cands = sorted([x for x in cands if x[0] >= 30], key=lambda x: x[0])
        if not lo_cands or not hi_cands:
            if not lo_cands and hi_cands:
                no_bracket_gt30 += 1
            continue
        d1, sig1 = None, np.nan
        for dte_i, s_i, k_i, strad_i in lo_cands:
            val = _solve_bs_straddle_iv(s_i, k_i, dte_i / 365.0, strad_i)
            if pd.notna(val) and val > 0:
                d1, sig1 = dte_i, val
                break
        d2, sig2 = None, np.nan
        for dte_i, s_i, k_i, strad_i in hi_cands:
            if d1 is not None and dte_i == d1:
                d2, sig2 = d1, sig1
                break
            val = _solve_bs_straddle_iv(s_i, k_i, dte_i / 365.0, strad_i)
            if pd.notna(val) and val > 0:
                d2, sig2 = dte_i, val
                break
        if d1 is not None and d2 is not None:
            m_d1[i] = d1
            m_d2[i] = d2
            if d1 == d2:
                m_iv[i] = sig1
            else:
                t1, t2, t30 = d1 / 365.0, d2 / 365.0, 30.0 / 365.0
                v1, v2 = (sig1 / 100.0) ** 2, (sig2 / 100.0) ** 2
                w1 = (t2 - t30) / (t2 - t1)
                w2 = (t30 - t1) / (t2 - t1)
                var30 = (w1 * t1 * v1 + w2 * t2 * v2) / t30
                if var30 > 0:
                    m_iv[i] = math.sqrt(var30) * 100.0

    daily["iv_30d_monthly"] = m_iv
    daily["iv_30d_monthly_dte1"] = pd.Series(m_d1, dtype="Int32")
    daily["iv_30d_monthly_dte2"] = pd.Series(m_d2, dtype="Int32")

    out_path = RESEARCH_DIR / "daily_index_with_monthly_iv.parquet"
    daily.to_parquet(out_path, index=False, compression="zstd")
    print(f"Saved copy with iv_30d_monthly -> {out_path} (rows={len(daily)}, dte_near_monthly>30 days={no_bracket_gt30})")
    return daily


def report_step_a_stats(daily: pd.DataFrame) -> None:
    print("\n=== STEP A.1: NIFTY IV (non-expiry days) vs India VIX by Year ===")
    ne = daily[(daily["symbol"] == "NIFTY") & (~daily["is_expiry_day_any"]) & daily["vix_close"].notna()].copy()
    ne["year"] = ne["trade_date"].dt.year

    # Report both unpaired (each series' own valid days) and paired (common valid days)
    rows = []
    for yr, g in ne.groupby("year"):
        s_i = g.dropna(subset=["iv_30d_interp"])
        s_m = g.dropna(subset=["iv_30d_monthly"])
        both = g.dropna(subset=["iv_30d_interp", "iv_30d_monthly"])
        rows.append({
            "year": int(yr),
            "n_interp": len(s_i),
            "r_interp": round(float(s_i["iv_30d_interp"].corr(s_i["vix_close"])), 4) if len(s_i) > 2 else np.nan,
            "diff_interp": round(float((s_i["iv_30d_interp"] - s_i["vix_close"]).mean()), 3) if len(s_i) else np.nan,
            "mad_interp": round(float((s_i["iv_30d_interp"] - s_i["vix_close"]).abs().mean()), 3) if len(s_i) else np.nan,
            "n_monthly": len(s_m),
            "r_monthly": round(float(s_m["iv_30d_monthly"].corr(s_m["vix_close"])), 4) if len(s_m) > 2 else np.nan,
            "diff_monthly": round(float((s_m["iv_30d_monthly"] - s_m["vix_close"]).mean()), 3) if len(s_m) else np.nan,
            "mad_monthly": round(float((s_m["iv_30d_monthly"] - s_m["vix_close"]).abs().mean()), 3) if len(s_m) else np.nan,
            "n_paired": len(both),
            "r_interp_paired": round(float(both["iv_30d_interp"].corr(both["vix_close"])), 4) if len(both) > 2 else np.nan,
            "r_monthly_paired": round(float(both["iv_30d_monthly"].corr(both["vix_close"])), 4) if len(both) > 2 else np.nan,
            "diff_interp_paired": round(float((both["iv_30d_interp"] - both["vix_close"]).mean()), 3) if len(both) else np.nan,
            "diff_monthly_paired": round(float((both["iv_30d_monthly"] - both["vix_close"]).mean()), 3) if len(both) else np.nan,
        })
    yr_df = pd.DataFrame(rows)
    yr_df.to_csv(RESEARCH_DIR / "step_a_iv_comparison.csv", index=False)
    print(yr_df[["year", "n_interp", "r_interp", "diff_interp", "n_monthly", "r_monthly", "diff_monthly", "n_paired", "r_interp_paired", "r_monthly_paired"]].to_string(index=False))

    for label, sub in [("ALL 2010-2026", ne), ("2021-2024", ne[ne["year"].between(2021, 2024)])]:
        si = sub.dropna(subset=["iv_30d_interp"])
        sm = sub.dropna(subset=["iv_30d_monthly"])
        bp = sub.dropna(subset=["iv_30d_interp", "iv_30d_monthly"])
        print(f"\n[{label}] Unpaired -> interp: n={len(si)}, r={si['iv_30d_interp'].corr(si['vix_close']):.4f}, mean_diff={(si['iv_30d_interp']-si['vix_close']).mean():+.3f}, mae={(si['iv_30d_interp']-si['vix_close']).abs().mean():.3f}")
        print(f"[{label}] Unpaired -> monthly: n={len(sm)}, r={sm['iv_30d_monthly'].corr(sm['vix_close']):.4f}, mean_diff={(sm['iv_30d_monthly']-sm['vix_close']).mean():+.3f}, mae={(sm['iv_30d_monthly']-sm['vix_close']).abs().mean():.3f}")
        print(f"[{label}] Paired   -> n={len(bp)}, interp r={bp['iv_30d_interp'].corr(bp['vix_close']):.4f} (diff={(bp['iv_30d_interp']-bp['vix_close']).mean():+.3f}, mae={(bp['iv_30d_interp']-bp['vix_close']).abs().mean():.3f}) | monthly r={bp['iv_30d_monthly'].corr(bp['vix_close']):.4f} (diff={(bp['iv_30d_monthly']-bp['vix_close']).mean():+.3f}, mae={(bp['iv_30d_monthly']-bp['vix_close']).abs().mean():.3f})")

    print("\n=== STEP A.2: 5%-90% IV Bounds Test Exempted Row Counts ===")
    all_ne = daily[~daily["is_expiry_day_any"]]
    for sym in ["NIFTY", "BANKNIFTY"]:
        sub = all_ne[all_ne["symbol"] == sym]
        for col in ["iv_30d_interp", "iv_30d_monthly", "iv_proxy_bs", "iv_proxy_brenner"]:
            s = sub[col].dropna()
            out = s[(s < 5.0) | (s > 90.0)]
            print(f"{sym} {col} (~is_expiry_day_any): valid={len(s)}, out_of_[5,90]={len(out)}")


def check_variance_proxies() -> None:
    print("\n=== TARGET PROXY COMPARISON ===")
    ohlc = pd.read_parquet(STORE_DIR / "index_ohlc_vix.parquet")
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    pvol = pd.read_csv(PORTAL_VOL_CSV, encoding="utf-8-sig")

    for sym in ["NIFTY", "BANKNIFTY"]:
        d = ohlc[ohlc["symbol"] == sym].sort_values("trade_date").reset_index(drop=True).copy()
        d["prev_close"] = d["close"].shift(1)
        valid_ov = d["open"].notna() & d["prev_close"].notna() & (d["open"] > 0) & (d["prev_close"] > 0)
        d["ov_ret"] = np.where(valid_ov, np.log(d["open"] / d["prev_close"]), np.nan)
        d["v_oc_gk"] = (d["ov_ret"] ** 2) + d["garman_klass_var"]
        d["v_cc"] = d["log_return"] ** 2

        both = d.dropna(subset=["v_oc_gk", "v_cc"])
        corr_v = float(both["v_oc_gk"].corr(both["v_cc"]))
        corr_vol = float(np.sqrt(both["v_oc_gk"]).corr(np.sqrt(both["v_cc"])))
        print(f"\n[{sym}] Daily proxy rows valid={len(both)} / {len(d)}: corr(v_oc_gk, v_cc)={corr_v:.6f}, corr(sqrt)={corr_vol:.6f}")
        print(f"[{sym}] Mean annualized vol (%): sqrt(252*mean(v_oc_gk))={math.sqrt(252*both['v_oc_gk'].mean())*100:.2f}%, sqrt(252*mean(v_cc))={math.sqrt(252*both['v_cc'].mean())*100:.2f}%")

        if sym == "NIFTY":
            both = both.copy()
            both["Month"] = both["trade_date"].dt.strftime("%b %Y")
            m = both.groupby("Month", as_index=False).agg(
                mean_v_oc_gk=("v_oc_gk", "mean"),
                mean_v_cc=("v_cc", "mean"),
                std_ret=("log_return", "std"),
            )
            m["vol_oc_gk_pct"] = np.sqrt(m["mean_v_oc_gk"]) * 100.0
            m["vol_cc_pct"] = np.sqrt(m["mean_v_cc"]) * 100.0
            m["vol_std_pct"] = m["std_ret"] * 100.0
            cmp = m.merge(pvol[["Month", "Nifty 50"]], on="Month").rename(columns={"Nifty 50": "nse_vol_pct"})
            cmp["nse_var_sq"] = (cmp["nse_vol_pct"] / 100.0) ** 2

            print(f"[NIFTY vs NSE Monthly CSV, n={len(cmp)} months]")
            print(f"  corr(sqrt(mean v_oc_gk)*100, nse_vol) = {cmp['vol_oc_gk_pct'].corr(cmp['nse_vol_pct']):.6f}")
            print(f"  corr(sqrt(mean v_cc)*100,    nse_vol) = {cmp['vol_cc_pct'].corr(cmp['nse_vol_pct']):.6f}")
            print(f"  corr(std(log_ret)*100,       nse_vol) = {cmp['vol_std_pct'].corr(cmp['nse_vol_pct']):.6f}")
            print(f"  corr(mean(v_oc_gk),          nse_var) = {cmp['mean_v_oc_gk'].corr(cmp['nse_var_sq']):.6f}")
            print(f"  corr(mean(v_cc),             nse_var) = {cmp['mean_v_cc'].corr(cmp['nse_var_sq']):.6f}")
            cmp.to_csv(RESEARCH_DIR / "target_proxy_monthly_comparison.csv", index=False)


if __name__ == "__main__":
    RESEARCH_DIR.mkdir(parents=True, exist_ok=True)
    daily_out = compute_iv_30d_monthly()
    report_step_a_stats(daily_out)
    check_variance_proxies()
