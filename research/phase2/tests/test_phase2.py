"""Phase 2 pytest audit suite: causality/no-lookahead, alignment, permutation degradation, reproducibility."""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")

import numpy as np
import pandas as pd
import pytest

RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
if str(RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(RESEARCH_DIR))
if str(PHASE2_DIR) not in sys.path:
    sys.path.insert(0, str(PHASE2_DIR))

import evaluate as ev
import pipeline as pl
import run_part_a as pa
import run_part_b as pb
import run_part_c as pc


@pytest.fixture(scope="module")
def cfg() -> dict:
    return pl.load_config()


def test_frozen_config_unchanged_and_phase2_artifacts_present(cfg: dict) -> None:
    expected = "b0b76555d70a18bcc6459281c565b85ca650aa6895a9a53db9978b20acd60b67"
    assert pl.compute_config_hash() == expected
    assert (PHASE2_DIR / "results.md").exists()
    assert (PHASE2_DIR / "data" / "part_a_results.csv").exists()
    assert (PHASE2_DIR / "data" / "part_b_summary.csv").exists()
    assert (PHASE2_DIR / "data" / "part_c_vrp_stats.csv").exists()


def test_no_feature_or_calibration_uses_data_after_t(cfg: dict) -> None:
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    cutoff = pd.Timestamp("2020-03-18")
    ohlc_cut = ohlc[ohlc["trade_date"] <= cutoff].copy()
    daily_cut = daily[daily["trade_date"] <= cutoff].copy()

    # Part A(i) & A(ii) feature panels
    feat_cols = list(cfg["features"]["m4_continuous_cols"]) + ["weekday", "v"]
    for proxy_type, iv_col in [("oc_plus_gk", "iv_30d_interp"), ("close_to_close_sq", "iv_30d_monthly")]:
        full_p = pa.build_phase2_panel("NIFTY", cfg, proxy_type=proxy_type, iv_col=iv_col, ohlc_override=ohlc, daily_override=daily)
        trunc_p = pa.build_phase2_panel("NIFTY", cfg, proxy_type=proxy_type, iv_col=iv_col, ohlc_override=ohlc_cut, daily_override=daily_cut)
        f_sub = full_p[full_p["trade_date"] <= cutoff].reset_index(drop=True)
        t_sub = trunc_p[trunc_p["trade_date"] <= cutoff].reset_index(drop=True)
        pd.testing.assert_frame_equal(f_sub[["trade_date"] + feat_cols], t_sub[["trade_date"] + feat_cols], rtol=1e-12, atol=1e-12)

    # Part B expanding multipliers k (at date t=cutoff, k uses strictly realized target_end < t)
    b_full = pb.build_part_b_series("NIFTY", "india_vix", cfg, ohlc_override=ohlc, daily_override=daily)
    b_cut = pb.build_part_b_series("NIFTY", "india_vix", cfg, ohlc_override=ohlc_cut, daily_override=daily_cut)
    for h in [1, 5, 21]:
        row_f = b_full[(b_full["horizon"] == h) & (b_full["trade_date"] == cutoff)].iloc[0]
        row_c = b_cut[(b_cut["horizon"] == h) & (b_cut["trade_date"] == cutoff)].iloc[0]
        for col in ["sigma_h", "k_32pct", "k_10pct", "k_05pct"]:
            assert np.isclose(row_f[col], row_c[col], rtol=1e-12, atol=1e-12), f"Part B leakage on h={h} col={col}"

    # Part C causal trailing 252d VIX percentile rank
    c_full = pc.build_vrp_panel(cfg, ohlc_override=ohlc)
    c_cut = pc.build_vrp_panel(cfg, ohlc_override=ohlc_cut)
    cf = c_full[c_full["trade_date"] <= cutoff][["trade_date", "vix_pct_rank_252"]].reset_index(drop=True)
    cc = c_cut[c_cut["trade_date"] <= cutoff][["trade_date", "vix_pct_rank_252"]].reset_index(drop=True)
    pd.testing.assert_frame_equal(cf, cc, rtol=1e-12, atol=1e-12)


def test_sigma_h_and_z_alignment(cfg: dict) -> None:
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    nifty = ohlc[(ohlc["symbol"] == "NIFTY") & ohlc["vix_close"].notna()].sort_values("trade_date").reset_index(drop=True)

    b_252 = pb.build_part_b_series("NIFTY", "india_vix", cfg, basis="trading_252")
    b_365 = pb.build_part_b_series("NIFTY", "india_vix", cfg, basis="calendar_365")

    for h in [1, 5, 10, 21]:
        sub_252 = b_252[b_252["horizon"] == h].reset_index(drop=True)
        sub_365 = b_365[b_365["horizon"] == h].reset_index(drop=True)
        assert len(sub_252) == len(nifty)

        for idx in [1500, 2200, 3000]:
            c_t = float(nifty.at[idx, "close"])
            c_th = float(nifty.at[idx + h, "close"])
            vix_t = float(nifty.at[idx, "vix_close"])
            dt_t = nifty.at[idx, "trade_date"]
            dt_th = nifty.at[idx + h, "trade_date"]

            exp_sig_252 = (vix_t / 100.0) * math.sqrt(h / 252.0)
            exp_z_252 = abs(math.log(c_th / c_t)) / exp_sig_252
            assert pd.Timestamp(sub_252.at[idx, "trade_date"]) == dt_t
            assert pd.Timestamp(sub_252.at[idx, "target_end"]) == dt_th
            assert np.isclose(sub_252.at[idx, "sigma_h"], exp_sig_252, rtol=1e-12)
            assert np.isclose(sub_252.at[idx, "z"], exp_z_252, rtol=1e-12)

            cal_days = (dt_th - dt_t).days
            exp_sig_365 = (vix_t / 100.0) * math.sqrt(cal_days / 365.0)
            assert np.isclose(sub_365.at[idx, "sigma_h"], exp_sig_365, rtol=1e-12)

            # High/Low path check over [idx+1 .. idx+h]
            mh = float(nifty.loc[idx + 1 : idx + h, "high"].max())
            ml = float(nifty.loc[idx + 1 : idx + h, "low"].min())
            exp_hl = int((math.log(mh / c_t) > exp_sig_252) or (math.log(c_t / ml) > exp_sig_252))
            assert sub_252.at[idx, "hl_breach_1sig"] == exp_hl


def _pinball(y: np.ndarray, qhat: np.ndarray, tau: float) -> float:
    err = y - qhat
    return float(np.mean(np.maximum(tau * err, (tau - 1.0) * err)))


def test_permutation_degrades_calibrated_multipliers(cfg: dict) -> None:
    d_ok = pb.build_part_b_series("NIFTY", "india_vix", cfg, basis="trading_252")
    d_shuf = pb.build_part_b_series("NIFTY", "india_vix", cfg, basis="trading_252", shuffle_iv_seed=42)
    s_ok, oos_ok = pb.summarize_calibration(d_ok, cfg)
    s_shuf, oos_sh = pb.summarize_calibration(d_shuf, cfg)

    for h in [5, 21]:
        ok_f = s_ok[(s_ok["horizon"] == h) & (s_ok["slice_type"] == "full")].iloc[0]
        sh_f = s_shuf[(s_shuf["horizon"] == h) & (s_shuf["slice_type"] == "full")].iloc[0]
        # Permuting IV mismatches scale across time, inflating empirical tail multipliers (k_10%, k_5%)
        assert sh_f["k_10pct_mean"] > ok_f["k_10pct_mean"] * 1.10
        assert sh_f["k_05pct_mean"] > ok_f["k_05pct_mean"] * 1.15
        # Out-of-sample unconditional coverage error worsens vs 5% & 10% targets
        assert abs(sh_f["oos_cov_05pct"] - 0.05) > abs(ok_f["oos_cov_05pct"] - 0.05)
        assert abs(sh_f["oos_cov_10pct"] - 0.10) > abs(ok_f["oos_cov_10pct"] - 0.10)

        # Conditional regime error across 32% & 10% targets and quantile pinball loss on |r| degrade sharply
        ok_reg = s_ok[(s_ok["horizon"] == h) & (s_ok["slice_type"] == "vix_regime")]
        sh_reg = s_shuf[(s_shuf["horizon"] == h) & (s_shuf["slice_type"] == "vix_regime")]
        assert float((sh_reg["oos_cov_32pct"] - 0.32).abs().max()) > float((ok_reg["oos_cov_32pct"] - 0.32).abs().max()) * 1.5
        assert float((sh_reg["oos_cov_10pct"] - 0.10).abs().max()) > float((ok_reg["oos_cov_10pct"] - 0.10).abs().max()) * 1.5

        h_ok = oos_ok[oos_ok["horizon"] == h]
        h_sh = oos_sh[oos_sh["horizon"] == h]
        for lbl, p in pb.CALIB_TARGETS:
            pb_ok = _pinball(h_ok["abs_log_ret"].values, (h_ok[f"k_{lbl}"] * h_ok["sigma_h"]).values, 1.0 - p)
            pb_sh = _pinball(h_sh["abs_log_ret"].values, (h_sh[f"k_{lbl}"] * h_sh["sigma_h"]).values, 1.0 - p)
            assert pb_sh > pb_ok * 1.15, f"Pinball loss did not degrade for h={h} {lbl}: ok={pb_ok:.6f}, sh={pb_sh:.6f}"


def test_reproducibility_same_seed(cfg: dict) -> None:
    # Deterministic LightGBM / OLS on Part A(i) & A(ii)
    p1 = pa.build_phase2_panel("NIFTY", cfg, proxy_type="oc_plus_gk", iv_col="iv_30d_interp")
    r1 = pa.run_part_a_models(p1, cfg)
    r2 = pa.run_part_a_models(p1, cfg)
    for h in [1, 5, 10, 21]:
        pd.testing.assert_frame_equal(r1[h], r2[h], rtol=1e-12, atol=1e-12)

    # Identical permutation + block-bootstrap CI with same seed
    b1 = pb.build_part_b_series("NIFTY", "india_vix", cfg, shuffle_iv_seed=42)
    b2 = pb.build_part_b_series("NIFTY", "india_vix", cfg, shuffle_iv_seed=42)
    pd.testing.assert_frame_equal(b1, b2, rtol=1e-12, atol=1e-12)

    d = ev.compute_qlike_series(r1[5]["y_true_var"].values, r1[5]["var_M4_har_x"].values) - ev.compute_qlike_series(
        r1[5]["y_true_var"].values, r1[5]["var_M3_vix_ols"].values
    )
    ci1 = ev.circular_block_bootstrap_ci(d, block_len=21, n_rep=1000, seed=42)
    ci2 = ev.circular_block_bootstrap_ci(d, block_len=21, n_rep=1000, seed=42)
    assert ci1 == ci2
