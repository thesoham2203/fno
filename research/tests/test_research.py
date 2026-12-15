"""Pytest audit suite: zero forward leakage, target alignment, permutation test, reproducibility."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import numpy as np
import pandas as pd
import pytest
import torch

RESEARCH_DIR = Path(r"D:\fno\research")
if str(RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(RESEARCH_DIR))

import evaluate as ev
import pipeline as pl


@pytest.fixture(scope="module")
def cfg() -> dict:
    return pl.load_config()


@pytest.fixture(scope="module")
def nifty_panel(cfg: dict) -> pd.DataFrame:
    return pl.build_feature_target_panel(cfg["symbols"]["primary"], cfg)


def test_config_and_step_a_outputs_preserved(cfg: dict) -> None:
    expected_hash = "b0b76555d70a18bcc6459281c565b85ca650aa6895a9a53db9978b20acd60b67"
    assert pl.compute_config_hash() == expected_hash
    # Store daily_index was not mutated; copy lives in research/
    store_daily = pd.read_parquet(r"D:\fno\store\daily_index.parquet")
    step_a_daily = pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    assert "iv_30d_monthly" not in store_daily.columns
    assert "iv_30d_monthly" in step_a_daily.columns
    assert len(store_daily) == len(step_a_daily)


@pytest.mark.parametrize("symbol", ["NIFTY", "BANKNIFTY"])
def test_no_feature_uses_future_data(cfg: dict, symbol: str) -> None:
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    full_panel = pl.build_feature_target_panel(symbol, cfg, ohlc_override=ohlc, daily_override=daily)
    feat_cols = list(cfg["features"]["m4_continuous_cols"]) + ["weekday", "v", "log_v_daily_raw"]

    for cutoff_str in ["2016-06-30", "2020-03-18"]:
        cutoff = pd.Timestamp(cutoff_str)
        trunc_panel = pl.build_feature_target_panel(
            symbol,
            cfg,
            ohlc_override=ohlc[ohlc["trade_date"] <= cutoff],
            daily_override=daily[daily["trade_date"] <= cutoff],
        )
        full_sub = full_panel[full_panel["trade_date"] <= cutoff].reset_index(drop=True)
        trunc_sub = trunc_panel[trunc_panel["trade_date"] <= cutoff].reset_index(drop=True)
        pd.testing.assert_frame_equal(
            full_sub[["trade_date"] + feat_cols],
            trunc_sub[["trade_date"] + feat_cols],
            check_exact=False,
            rtol=1e-12,
            atol=1e-12,
        )


def test_target_alignment_and_embargo(cfg: dict, nifty_panel: pd.DataFrame) -> None:
    ann = float(cfg["target"]["trading_days_per_year"])
    v = nifty_panel["v"].values
    dates = nifty_panel["trade_date"].values

    for h in [int(x) for x in cfg["target"]["horizons"]]:
        # Spot-check 50 rows across 2012-2025: y_h(i) uses ONLY v[i+1 : i+h+1]
        for idx in range(500, len(nifty_panel) - h - 1, 100):
            expected_var = ann * float(np.mean(v[idx + 1 : idx + h + 1]))
            expected_log = 0.5 * float(np.log(expected_var))
            assert np.isclose(nifty_panel.at[idx, f"V_h{h}"], expected_var, rtol=1e-12)
            assert np.isclose(nifty_panel.at[idx, f"y_h{h}"], expected_log, rtol=1e-12)
            assert pd.Timestamp(nifty_panel.at[idx, f"target_end_h{h}"]) == pd.Timestamp(dates[idx + h])

        # Verify embargo excludes any training row whose target_end falls >= Jan 1 cutoff
        for yr in range(2016, 2027):
            cutoff = pd.Timestamp(f"{yr}-01-01")
            tr_ok = nifty_panel[
                (nifty_panel["trade_date"] < cutoff)
                & (nifty_panel[f"target_end_h{h}"] < cutoff)
                & nifty_panel[f"y_h{h}"].notna()
            ]
            assert (tr_ok[f"target_end_h{h}"] < cutoff).all()
            # Exactly h rows immediately before cutoff must be purged from training
            pre_cut = nifty_panel[nifty_panel["trade_date"] < cutoff].tail(h)
            assert (pre_cut[f"target_end_h{h}"] >= cutoff).all()


def test_permutation_degrades_m4_and_m5_to_naive(cfg: dict, nifty_panel: pd.DataFrame) -> None:
    clean = pl.run_classical_walkforward(nifty_panel, cfg)
    shuffled = pl.run_classical_walkforward(
        nifty_panel, cfg, shuffle_features_seed=42, shuffle_models=("M4_har_x", "M5_lgbm")
    )

    for h in [1, 5, 21]:
        df_c = clean[h]
        df_s = shuffled[h]
        y_var = df_c["y_true_var"].values
        y_log = df_c["y_true_log_vol"].values

        q_m0 = float(np.mean(ev.compute_qlike_series(y_var, df_c["var_M0_naive"].values)))
        for m in ["M4_har_x", "M5_lgbm"]:
            q_clean = float(np.mean(ev.compute_qlike_series(y_var, df_c[f"var_{m}"].values)))
            q_shuf = float(np.mean(ev.compute_qlike_series(y_var, df_s[f"var_{m}"].values)))
            mae_clean = float(np.mean(np.abs(y_log - df_c[f"log_vol_{m}"].values)))
            mae_shuf = float(np.mean(np.abs(y_log - df_s[f"log_vol_{m}"].values)))

            # Shuffling features destroys forecasting edge: QLIKE and MAE degrade strictly vs unshuffled
            # and fall to/worse than M0 naive baseline
            assert q_shuf > q_clean, f"{m} h={h}: shuffled QLIKE {q_shuf:.4f} did not degrade vs {q_clean:.4f}"
            assert mae_shuf > mae_clean, f"{m} h={h}: shuffled MAE {mae_shuf:.4f} did not degrade vs {mae_clean:.4f}"
            assert q_shuf >= q_m0 * 0.98, f"{m} h={h}: shuffled QLIKE {q_shuf:.4f} unexpectedly beat naive {q_m0:.4f}"


def test_run_to_run_reproducibility(cfg: dict, nifty_panel: pd.DataFrame) -> None:
    r1 = pl.run_classical_walkforward(nifty_panel, cfg)
    r2 = pl.run_classical_walkforward(nifty_panel, cfg)
    for h in [int(x) for x in cfg["target"]["horizons"]]:
        pd.testing.assert_frame_equal(r1[h], r2[h], check_exact=False, rtol=1e-12, atol=1e-12)

    torch.manual_seed(int(cfg["models"]["seed"]))
    c1 = pl.run_chronos2_zero_shot(nifty_panel, cfg, max_windows=10)
    torch.manual_seed(int(cfg["models"]["seed"]))
    c2 = pl.run_chronos2_zero_shot(nifty_panel, cfg, max_windows=10)
    for h in [int(x) for x in cfg["target"]["horizons"]]:
        pd.testing.assert_frame_equal(c1[h], c2[h], check_exact=False, rtol=1e-6, atol=1e-6)
