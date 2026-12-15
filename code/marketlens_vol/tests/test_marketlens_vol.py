"""Pytest suite for marketlens_vol & Phase 3 ablation: causality, monotonicity, daily_update idempotency, score_log alignment, reproducibility."""

from __future__ import annotations

import glob
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest
import yaml

CODE_DIR = Path(r"D:\fno\code")
RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
PHASE3_DIR = RESEARCH_DIR / "phase3"

for p in (str(CODE_DIR), str(RESEARCH_DIR), str(PHASE2_DIR), str(PHASE3_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_store as bs
import marketlens_vol as mv
from marketlens_vol.daily_update import run_daily_update
from marketlens_vol.incoming import (
    detect_incoming_files,
    ingest_incoming,
    run_validation_gate,
)
from marketlens_vol.prediction_log import (
    log_predictions_for_date,
    migrate_prediction_log_banknifty_vrp,
    migrate_prediction_log_vrp_756_and_long_all,
    score_log,
)
import pipeline as pl
import run_ablation as ra
import run_part_a as p2a


@pytest.fixture(scope="module")
def cfg() -> dict:
    return pl.load_config()


def test_no_lookahead_in_calibration_features_and_models(tmp_path: Path, cfg: dict) -> None:
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])

    cutoff = pd.Timestamp("2023-06-30")
    ohlc_cut_p = tmp_path / "ohlc_cut.parquet"
    daily_cut_p = tmp_path / "daily_cut.parquet"
    ohlc[ohlc["trade_date"] <= cutoff].to_parquet(ohlc_cut_p, index=False)
    daily[daily["trade_date"] <= cutoff].to_parquet(daily_cut_p, index=False)

    # 1. Causal M4a features unchanged up to cutoff
    f_full = mv.build_causal_m4a_features(ohlc, "NIFTY", cfg)
    f_cut = mv.build_causal_m4a_features(pd.read_parquet(ohlc_cut_p), "NIFTY", cfg)
    fcols = ["cc_log_v_d", "cc_log_v_w", "cc_log_v_m", "gk_log_v_d", "gk_log_v_w", "gk_log_v_m", "log_vix"]
    pd.testing.assert_frame_equal(
        f_full[f_full["trade_date"] <= cutoff][["trade_date"] + fcols].reset_index(drop=True),
        f_cut[["trade_date"] + fcols].reset_index(drop=True),
        rtol=1e-12,
        atol=1e-12,
    )

    # 2. calibration.json as_of cutoff matches truncated files bit-for-bit
    cal_full_asof = mv.build_calibration_dict(as_of_date=cutoff)
    cal_trunc = mv.build_calibration_dict(ohlc_path=ohlc_cut_p, daily_path=daily_cut_p)
    assert cal_full_asof == cal_trunc

    # 3. Fitted M4a model coefficients & VRP histories as_of cutoff match truncated files bit-for-bit
    m_full_asof = mv.fit_and_save_production_models(tmp_path / "m_asof.json", as_of_date=cutoff)
    m_trunc = mv.fit_and_save_production_models(
        tmp_path / "m_trunc.json", ohlc_path=ohlc_cut_p, daily_path=daily_cut_p
    )
    assert m_full_asof == m_trunc


def test_bands_monotone_in_confidence_and_api_contracts() -> None:
    for sym, default_iv_src in [("NIFTY", "india_vix"), ("NIFTY", "iv_30d_monthly"), ("BANKNIFTY", "iv_30d_monthly")]:
        for h in (1, 5, 10, 21):
            for vix in (None, 11.5, 15.5, 24.0):
                res = mv.expected_move_bands(sym, spot=25000.0, iv=15.0, h=h, iv_source=default_iv_src, vix=vix)
                b68, b90, b95 = res["bands"]["68"], res["bands"]["90"], res["bands"]["95"]
                assert b95["lower"] <= b90["lower"] <= b68["lower"] < 25000.0 < b68["upper"] <= b90["upper"] <= b95["upper"]
                assert b68["k"] <= b90["k"] <= b95["k"]
                t = res["path_touch_rates"]
                assert t["0.5"] >= t["1.0"] >= t["1.5"]
                assert abs(res["effective_n"] - round(res["n"] / float(h), 2)) < 1e-9
                assert res["sensitivity"]["excl_2020"] is not None
                assert res["sensitivity"]["excl_2026"] is not None

    # forecast_vol supports both log_* and raw variance inputs identically
    raw_f = {"v_d": 0.0001, "v_w": 0.00009, "v_m": 0.00008, "vix": 15.0}
    log_f = {
        "log_v_d": 0.5 * math.log(252.0 * 0.0001),
        "log_v_w": 0.5 * math.log(252.0 * 0.00009),
        "log_v_m": 0.5 * math.log(252.0 * 0.00008),
        "log_vix": math.log(0.15),
    }
    fv1 = mv.forecast_vol("NIFTY", 5, raw_f)
    fv2 = mv.forecast_vol("NIFTY", 5, log_f)
    assert math.isclose(fv1["forecast_var"], fv2["forecast_var"], rel_tol=1e-12)
    assert fv1["fit_date"] == "2026-12-11"

    # vrp_snapshot math & below_trailing_median flag
    hist = [0.002, 0.004, 0.006, 0.008, 0.010]  # median 0.006
    low_vrp = mv.vrp_snapshot(10.0, 0.008, hist)  # 0.01 - 0.008 = 0.002 < 0.006
    assert math.isclose(low_vrp["vrp"], 0.002, abs_tol=1e-12)
    assert low_vrp["below_trailing_median"] is True
    high_vrp = mv.vrp_snapshot(15.0, 0.012, hist)  # 0.0225 - 0.012 = 0.0105 > 0.006
    assert high_vrp["below_trailing_median"] is False


def test_score_log_aligns_outcomes_accurately(tmp_path: Path, cfg: dict) -> None:
    log_p = tmp_path / "test_log.csv"
    # Log historical 2026-11-09 close (all horizons h=1,5,10,21 exist by 2026-12-11)
    log_predictions_for_date("2026-11-09", log_path=log_p)
    # Also log 2026-12-11 close (horizon has NOT elapsed yet)
    log_predictions_for_date("2026-12-11", log_path=log_p)

    sc = score_log(log_path=log_p)
    assert sc["scored"] == 8  # Only 2026-11-09 (4 horizons x 2 symbols) should be scored

    df = pd.read_csv(log_p)
    scored = df[df["forecast_date"] == "2026-11-09"]
    unscored = df[df["forecast_date"] == "2026-12-11"]
    assert scored["realized_var"].notna().all()
    assert unscored["realized_var"].isna().all()

    # Independently verify 2026-11-09 outcome alignment against index_ohlc_vix.parquet
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    nifty = ohlc[ohlc["symbol"] == "NIFTY"].sort_values("trade_date").reset_index(drop=True)
    idx0 = int(nifty.index[nifty["trade_date"] == pd.Timestamp("2026-11-09")][0])

    for r in scored[scored["symbol"] == "NIFTY"].itertuples(index=False):
        h = int(r.horizon)
        expected_td = nifty.at[idx0 + h, "trade_date"].strftime("%Y-%m-%d")
        expected_close = float(nifty.at[idx0 + h, "close"])
        win = nifty.iloc[idx0 + 1 : idx0 + h + 1]
        expected_var = 252.0 * float(np.mean(np.maximum(win["log_return"].values ** 2, 1e-8)))
        assert r.realized_target_date == expected_td
        assert math.isclose(r.realized_close, expected_close, rel_tol=1e-12)
        assert math.isclose(r.realized_var, expected_var, rel_tol=1e-12)


def test_idempotent_daily_update_and_monthly_calibration_rebuild(tmp_path: Path, cfg: dict) -> None:
    # Stage isolated copy of store & marketlens_vol state inside tmp_path
    store_dir = tmp_path / "store"
    (store_dir / "index_derivs" / "year=2026").mkdir(parents=True)
    shutil.copy2(r"D:\fno\store\index_derivs\year=2026\part-0.parquet", store_dir / "index_derivs" / "year=2026" / "part-0.parquet")
    shutil.copy2(r"D:\fno\store\index_ohlc_vix.parquet", store_dir / "index_ohlc_vix.parquet")
    shutil.copy2(r"D:\fno\store\daily_index.parquet", store_dir / "daily_index.parquet")

    step_a_p = tmp_path / "daily_step_a.parquet"
    shutil.copy2(mv.DEFAULT_DAILY_FEATURES_PATH, step_a_p)
    cal_p = tmp_path / "calibration.json"
    mod_p = tmp_path / "models.json"
    log_p = tmp_path / "prediction_log.csv"
    shutil.copy2(mv.DEFAULT_CALIBRATION_PATH, cal_p)
    shutil.copy2(mv.DEFAULT_MODELS_PATH, mod_p)
    shutil.copy2(mv.DEFAULT_LOG_PATH, log_p)
    start_total_rows = len(pd.read_csv(log_p))

    rules = bs.load_rules()
    rules["paths"]["store_dir"] = str(store_dir)
    rules["paths"]["index_derivs_dir"] = str(store_dir / "index_derivs")
    rules["paths"]["index_ohlc_vix_path"] = str(store_dir / "index_ohlc_vix.parquet")
    rules["paths"]["daily_index_path"] = str(store_dir / "daily_index.parquet")
    rules["paths"]["build_report_path"] = str(store_dir / "BUILD_REPORT.md")
    rules_p = tmp_path / "cleaning_rules.yaml"
    rules_p.write_text(yaml.safe_dump(rules), encoding="utf-8")

    # Prepare synthetic next day 2026-12-14 (same calendar month 2026-12 -> no calibration rebuild)
    last_csv = sorted(glob.glob(rules["paths"]["raw_glob"]))[-1]
    raw = pd.read_csv(last_csv, dtype=str)
    sub = raw[raw["INSTRUMENT"].str.strip().isin(["FUTIDX", "OPTIDX"]) & raw["SYMBOL"].str.strip().isin(["NIFTY", "BANKNIFTY"])].copy()
    last_ts = sub["TIMESTAMP"].iloc[-1]
    day_1214 = sub[sub["TIMESTAMP"] == last_ts].copy()
    day_1214["TIMESTAMP"] = "14-DEC-26"
    day_1214["EXPIRY DT"] = "29-DEC-26"
    day_1214 = day_1214.drop_duplicates(subset=["INSTRUMENT", "SYMBOL", "EXPIRY DT", "STRIKE PRICE", "OPTION TYPE"])
    csv_1214 = tmp_path / "FNO_2026_1214.csv"
    day_1214.to_csv(csv_1214, index=False)

    nifty_df = pd.DataFrame([{"Date": "14-Dec-2026", "Open": 25950.0, "High": 26080.0, "Low": 25890.0, "Close": 26025.0, "Shares Traded": 100000, "Turnover (₹ Cr)": 10000.0}])
    bn_df = pd.DataFrame([{"Date": "14-Dec-2026", "Open": 64600.0, "High": 64900.0, "Low": 64400.0, "Close": 64780.0, "Shares Traded": 80000, "Turnover (₹ Cr)": 8000.0}])
    vix_df = pd.DataFrame([{"Date": "14-Dec-2026", "Open": 14.8, "High": 15.1, "Low": 14.5, "Close": 14.65}])

    # 1. Run same-month update
    r1 = run_daily_update(
        csv_1214,
        nifty_index_rows=nifty_df,
        banknifty_index_rows=bn_df,
        vix_rows=vix_df,
        cleaning_rules_path=rules_p,
        step_a_daily_path=step_a_p,
        calibration_path=cal_p,
        models_path=mod_p,
        log_path=log_p,
    )
    assert r1["rebuilt_calibration"] is False
    assert r1["note"] == mv.FIXED_NOTE
    assert r1["score_result"]["scored"] == 2  # Only active h=1 on 2026-12-11 (NIFTY v1 & BANKNIFTY v2)
    log1 = pd.read_csv(log_p)
    assert len(log1) == start_total_rows + 8  # + 8 (2026-12-14), old v1 rows never deleted
    assert len(log1[log1["superseded"].astype(str).str.lower() != "true"]) == 16
    p26_rows_1 = pq.read_metadata(store_dir / "index_derivs" / "year=2026" / "part-0.parquet").num_rows
    ohlc_rows_1 = pq.read_metadata(store_dir / "index_ohlc_vix.parquet").num_rows

    # 2. Idempotent repeat with exact same files -> zero duplicates anywhere
    r2 = run_daily_update(
        csv_1214,
        nifty_index_rows=nifty_df,
        banknifty_index_rows=bn_df,
        vix_rows=vix_df,
        cleaning_rules_path=rules_p,
        step_a_daily_path=step_a_p,
        calibration_path=cal_p,
        models_path=mod_p,
        log_path=log_p,
    )
    assert r2["rebuilt_calibration"] is False
    assert r2["score_result"]["scored"] == 0
    assert all(x["status"] == "skipped_duplicate" for x in r2["logged"])
    assert len(pd.read_csv(log_p)) == start_total_rows + 8
    assert pq.read_metadata(store_dir / "index_derivs" / "year=2026" / "part-0.parquet").num_rows == p26_rows_1
    assert pq.read_metadata(store_dir / "index_ohlc_vix.parquet").num_rows == ohlc_rows_1

    # 3. Cross calendar month into 2027-01-04 -> triggers calibration.json & models.json rebuild!
    day_0104 = day_1214.copy()
    day_0104["TIMESTAMP"] = "04-JAN-27"
    day_0104["EXPIRY DT"] = "28-JAN-27"
    csv_0104 = tmp_path / "FNO_2027_0104.csv"
    day_0104.to_csv(csv_0104, index=False)
    n_0104 = pd.DataFrame([{"Date": "04-Jan-2027", "Open": 26050.0, "High": 26190.0, "Low": 25980.0, "Close": 26120.0, "Shares Traded": 100000, "Turnover (₹ Cr)": 10000.0}])
    b_0104 = pd.DataFrame([{"Date": "04-Jan-2027", "Open": 64800.0, "High": 65100.0, "Low": 64650.0, "Close": 65010.0, "Shares Traded": 80000, "Turnover (₹ Cr)": 8000.0}])
    v_0104 = pd.DataFrame([{"Date": "04-Jan-2027", "Open": 14.6, "High": 14.9, "Low": 14.2, "Close": 14.40}])

    r3 = run_daily_update(
        csv_0104,
        nifty_index_rows=n_0104,
        banknifty_index_rows=b_0104,
        vix_rows=v_0104,
        cleaning_rules_path=rules_p,
        step_a_daily_path=step_a_p,
        calibration_path=cal_p,
        models_path=mod_p,
        log_path=log_p,
    )
    assert r3["rebuilt_calibration"] is True
    assert r3["latest_date"] == "2027-01-04"
    cal_new = json.loads(cal_p.read_text(encoding="utf-8"))
    assert cal_new["fit_date"] == "2027-01-04"
    assert cal_new["last_rebuild_month"] == "2027-01"
    assert (store_dir / "index_derivs" / "year=2027" / "part-0.parquet").exists()
    assert len(pd.read_csv(log_p)) == start_total_rows + 16


def test_banknifty_vrp_uses_own_iv_and_history_tail(cfg: dict) -> None:
    m_store = mv.load_model_store()
    assert m_store["vrp_default_history_days"] == 756
    assert m_store["vrp_available_history_days"] == [252, 756]
    bn_h5 = m_store["models"]["BANKNIFTY|v_cc|h5"]
    nifty_h5 = m_store["models"]["NIFTY|v_cc|h5"]
    assert bn_h5["vrp_iv_source"] == "iv_30d_monthly"
    assert bn_h5["vrp_definition"] == "own_iv_var_minus_forecast_rv"
    assert nifty_h5["vrp_iv_source"] == "india_vix"
    assert len(bn_h5["vrp_history_tail_756"]) == 756
    assert len(bn_h5["vrp_history_tail_252"]) == 252
    assert bn_h5["vrp_history_tail_756"][-252:] == bn_h5["vrp_history_tail_252"]
    assert len(mv.get_vrp_history(nifty_h5, 756)) == 756
    assert len(mv.get_vrp_history(nifty_h5, 252)) == 252

    # Independently verify BANKNIFTY 756-day & 252-day VRP history tails equal (iv_30d_monthly/100)^2 - forecast_rv
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"]).astype("datetime64[ns]")
    daily["trade_date"] = pd.to_datetime(daily["trade_date"]).astype("datetime64[ns]")
    max_dt = ohlc["trade_date"].max()
    vix_start = pd.Timestamp(cfg["split"]["vix_train_start"])

    panel = mv.build_causal_m4a_features(ohlc, "BANKNIFTY", cfg, max_date=max_dt)
    d_bn = daily[daily["symbol"] == "BANKNIFTY"][["trade_date", "iv_30d_monthly"]]
    panel = panel.merge(d_bn, on="trade_date", how="left").sort_values("trade_date")
    fcols = ["cc_log_v_d", "cc_log_v_w", "cc_log_v_m", "log_vix"]
    h_df = panel[
        (panel["trade_date"] >= vix_start)
        & (panel["trade_date"] < max_dt)
        & panel[fcols].notna().all(axis=1)
        & panel["iv_30d_monthly"].notna()
        & (panel["iv_30d_monthly"] > 0)
    ].tail(756)
    X_h = np.column_stack([np.ones(len(h_df)), h_df[fcols].values])
    beta = np.asarray(bn_h5["beta"], dtype=float)
    fvar = float(bn_h5["smear_factor"]) * np.exp(2.0 * (X_h @ beta))
    expected_tail = ((h_df["iv_30d_monthly"].values / 100.0) ** 2) - fvar
    np.testing.assert_allclose(bn_h5["vrp_history_tail_756"], expected_tail, rtol=1e-7, atol=1e-7)
    np.testing.assert_allclose(bn_h5["vrp_history_tail_252"], expected_tail[-252:], rtol=1e-7, atol=1e-7)

    # Guardrail: BANKNIFTY VRP must reject India-VIX-only invocation and use own iv_30d_monthly when supplied
    with pytest.raises(ValueError, match="own iv_30d_monthly"):
        mv.vrp_snapshot(vix=14.85, forecast_rv=0.025, history=expected_tail, symbol="BANKNIFTY")

    snap = mv.vrp_snapshot(
        vix=14.85,
        forecast_rv=0.025,
        history=expected_tail,
        symbol="BANKNIFTY",
        iv=16.96,
        iv_source="iv_30d_monthly",
        horizon=5,
    )
    assert snap["iv_source"] == "iv_30d_monthly"
    assert snap["history_n"] == 756
    assert math.isclose(snap["implied_var"], 0.1696 ** 2, rel_tol=1e-12)
    assert math.isclose(snap["vrp"], 0.1696 ** 2 - 0.025, rel_tol=1e-12)
    assert snap["note"] == mv.FIXED_NOTE


def test_sparse_regime_shrinkage_tail_sensitivity_and_api_warnings() -> None:
    # 1. Exact shrinkage limits as eff_n -> 0 and eff_n -> infinity
    assert math.isclose(mv.shrink_multiplier(1.8, 1.4, 0.0), 1.4, rel_tol=1e-12)
    assert math.isclose(mv.shrink_multiplier(1.8, 1.4, 1e-12), 1.4, rel_tol=1e-10)
    assert math.isclose(mv.shrink_multiplier(1.8, 1.4, 1e12), 1.8, rel_tol=1e-9)
    assert math.isclose(mv.shrink_multiplier(1.8, 1.4, 50.0), (50.0 * 1.8 + 100.0 * 1.4) / 150.0, rel_tol=1e-12)

    # 2. Default regime rule: h < 10 uses VIX regime; h >= 10 defaults to 'all' unless use_regime_specific=True
    cal = mv.load_calibration()
    bd_h5 = mv.expected_move_bands("BANKNIFTY", spot=64552.9, iv=16.96, h=5, iv_source="iv_30d_monthly", vix=14.85)
    assert bd_h5["regime"] == "vix_13_20" and bd_h5["regime_policy"] == "regime_default_h_lt_10"
    bd_h5_all = mv.expected_move_bands("BANKNIFTY", spot=64552.9, iv=16.96, h=5, iv_source="iv_30d_monthly", vix=14.85, use_regime_specific=False)
    assert bd_h5_all["regime"] == "all" and bd_h5_all["regime_policy"] == "all_regime_forced"

    bd_h21_def = mv.expected_move_bands("BANKNIFTY", spot=64552.9, iv=16.96, h=21, iv_source="iv_30d_monthly", vix=14.85)
    assert bd_h21_def["regime"] == "all"
    assert bd_h21_def["vix_regime"] == "vix_13_20"
    assert bd_h21_def["regime_policy"] == "all_regime_default_h_ge_10"
    assert bd_h21_def["shrinkage_applied"] is False
    entry_all = cal["entries"]["BANKNIFTY|iv_30d_monthly|h21|all"]
    assert math.isclose(bd_h21_def["bands"]["68"]["k"], entry_all["multipliers_raw"]["k_32pct"], rel_tol=1e-12)

    # 3. Passing use_regime_specific=True for h >= 10 selects sparse VIX regime & shrinks 32%, 10%, 5%
    entry_sparse = cal["entries"]["BANKNIFTY|iv_30d_monthly|h21|vix_13_20"]
    eff_n = entry_sparse["effective_n"]
    assert eff_n < 100.0

    bd = mv.expected_move_bands("BANKNIFTY", spot=64552.9, iv=16.96, h=21, iv_source="iv_30d_monthly", vix=14.85, use_regime_specific=True)
    assert bd["regime"] == "vix_13_20" and bd["regime_policy"] == "regime_specific_forced"
    assert bd["shrinkage_applied"] is True
    assert bd["eff_n"] == eff_n
    assert bd["effective_n"] == eff_n
    assert bd["warning"] is not None and "Sparse regime" in bd["warning"]
    for pct_str, mkey in [("68", "k_32pct"), ("90", "k_10pct"), ("95", "k_05pct")]:
        k_raw = entry_sparse["multipliers_raw"][mkey]
        k_all = entry_all["multipliers_raw"][mkey]
        expected_k = (eff_n * k_raw + 100.0 * k_all) / (eff_n + 100.0)
        assert math.isclose(bd["bands"][pct_str]["k_raw"], k_raw, rel_tol=1e-12)
        assert math.isclose(bd["bands"][pct_str]["k_shrunk"], expected_k, rel_tol=1e-12)
        assert math.isclose(bd["bands"][pct_str]["k"], expected_k, rel_tol=1e-12)

    # 4. Tail sensitivity k(10%) & k(5%) present excl_2020 and excl_2026
    for k, e in cal["entries"].items():
        s20, s26 = e["sensitivity"]["excl_2020"], e["sensitivity"]["excl_2026"]
        assert s20 is not None and s26 is not None, f"Missing sensitivity for {k}"
        for d in (s20, s26):
            for field in ("k_10pct", "k_05pct", "k_10pct_shrunk", "k_05pct_shrunk"):
                assert d[field] is not None and d[field] > 0

    # 5. Every API return carries effective_n, fit_date, model, and fixed note
    fv = mv.forecast_vol("NIFTY", 5, {"v_d": 0.0001, "v_w": 0.0001, "v_m": 0.0001, "vix": 14.85})
    vr = mv.vrp_snapshot(14.85, fv["forecast_var"], [0.002, 0.004, 0.006], symbol="NIFTY", horizon=5)
    for out in (bd_h21_def, bd, fv, vr):
        for req_k in ("effective_n", "fit_date", "model", "note"):
            assert req_k in out and out[req_k] is not None
        assert out["note"] == "EOD-based, ATM implied volatility only; not a trading signal"


def test_append_only_versioned_log_and_cli_report(tmp_path: Path) -> None:
    # 1. Verify pre-Step-6 backup exists & production prediction_log.csv remained strictly append-only
    bak_dir = CODE_DIR / "marketlens_vol" / "backup_2026-12-14"
    assert (bak_dir / "models.json").exists()
    assert (bak_dir / "prediction_log.csv").exists()

    bak_df = pd.read_csv(bak_dir / "prediction_log.csv", dtype=str, keep_default_na=False)
    prod_raw = pd.read_csv(mv.DEFAULT_LOG_PATH, dtype=str, keep_default_na=False)
    assert len(bak_df) == 12
    assert len(prod_raw) == 20
    # Verify ALL non-'superseded' columns on the original 12 rows match the backup byte-for-byte
    check_cols = [c for c in bak_df.columns if c != "superseded"]
    pd.testing.assert_frame_equal(
        prod_raw.iloc[:12][check_cols].reset_index(drop=True),
        bak_df[check_cols].reset_index(drop=True),
    )

    prod_log = pd.read_csv(mv.DEFAULT_LOG_PATH)
    old_v12 = prod_log[prod_log["version"].isin([1, 2])]
    v3_rows = prod_log[prod_log["version"] == 3]
    assert len(old_v12) == 12 and old_v12["superseded"].astype(str).str.lower().eq("true").all()
    assert len(v3_rows) == 8 and v3_rows["superseded"].astype(str).str.lower().eq("false").all()
    assert (v3_rows[v3_rows["horizon"] >= 10]["regime"] == "all").all()
    assert (v3_rows[v3_rows["horizon"] < 10]["regime"] == "vix_13_20").all()
    assert (v3_rows[v3_rows["symbol"] == "BANKNIFTY"]["vrp_iv_source"] == "iv_30d_monthly").all()

    # 2. Verify Step-6 append-only migration on tmp copy of backup
    tmp_v3_log = tmp_path / "v3_mig_log.csv"
    shutil.copy2(bak_dir / "prediction_log.csv", tmp_v3_log)
    s1 = migrate_prediction_log_vrp_756_and_long_all(tmp_v3_log)
    assert s1["status"] == "migrated" and s1["superseded_count"] == 8 and s1["new_version"] == 3
    s2 = migrate_prediction_log_vrp_756_and_long_all(tmp_v3_log)
    assert s2["status"] == "already_migrated"

    # 3. Verify legacy v1 -> v2 BANKNIFTY migration still works append-only
    legacy_df = pd.read_csv(bak_dir / "prediction_log.csv")
    legacy_df = legacy_df[legacy_df["version"] == 1].drop(
        columns=["version", "superseded", "vrp_iv_source", "effective_n", "note"]
    ).copy()
    tmp_log = tmp_path / "legacy_log.csv"
    legacy_df.to_csv(tmp_log, index=False)
    m1 = migrate_prediction_log_banknifty_vrp(tmp_log)
    assert m1["status"] == "migrated" and m1["superseded_count"] == 4
    after = pd.read_csv(tmp_log)
    assert len(after) == 12
    pd.testing.assert_series_equal(
        after.iloc[:8]["vrp"].reset_index(drop=True),
        legacy_df["vrp"].reset_index(drop=True),
    )

    # 4. CLI python -m marketlens_vol.report (756d default, 252d option, --regime-long option)
    env = {"PYTHONPATH": str(CODE_DIR)}
    for sym in ("NIFTY", "BANKNIFTY"):
        proc = subprocess.run(
            [sys.executable, "-m", "marketlens_vol.report", "--symbol", sym],
            capture_output=True, text=True, env=env, check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stderr.strip() == "", f"Unexpected stderr: {proc.stderr}"
        out = proc.stdout
        assert f"MARKETLENS VOLATILITY SUMMARY: {sym}" in out
        assert "PctRank (756d)" in out
        assert "all-regime default for h>=10" in out
        assert mv.FIXED_NOTE in out

        proc_opt = subprocess.run(
            [sys.executable, "-m", "marketlens_vol.report", "--symbol", sym, "--vrp-window", "252", "--regime-long"],
            capture_output=True, text=True, env=env, check=False,
        )
        assert proc_opt.returncode == 0 and proc_opt.stderr.strip() == ""
        assert "PctRank (252d)" in proc_opt.stdout
        assert "regime-specific (forced)" in proc_opt.stdout


def test_reproducibility_ablation_and_package(tmp_path: Path, cfg: dict) -> None:
    p = p2a.build_phase2_panel("NIFTY", cfg, proxy_type="oc_plus_gk", iv_col="iv_30d_interp")
    r1 = ra.run_ablation_for_panel(p, cfg)
    r2 = ra.run_ablation_for_panel(p, cfg)
    for h in [1, 5, 10, 21]:
        pd.testing.assert_frame_equal(r1[h], r2[h], rtol=1e-12, atol=1e-12)

    cal1 = mv.build_calibration_dict()
    cal2 = mv.build_calibration_dict()
    assert cal1 == cal2
    m1 = mv.fit_and_save_production_models(tmp_path / "m1.json")
    m2 = mv.fit_and_save_production_models(tmp_path / "m2.json")
    assert m1 == m2


def _stage_temp_store_and_incoming(tmp_path: Path) -> dict:
    """Create isolated store copy + marketlens_vol state + compact overlapping Dec 1-11 incoming CSVs."""
    store_dir = tmp_path / "store"
    (store_dir / "index_derivs" / "year=2026").mkdir(parents=True)
    shutil.copy2(r"D:\fno\store\index_derivs\year=2026\part-0.parquet", store_dir / "index_derivs" / "year=2026" / "part-0.parquet")
    shutil.copy2(r"D:\fno\store\index_ohlc_vix.parquet", store_dir / "index_ohlc_vix.parquet")
    shutil.copy2(r"D:\fno\store\daily_index.parquet", store_dir / "daily_index.parquet")

    sa_p = tmp_path / "daily_step_a.parquet"
    shutil.copy2(mv.DEFAULT_DAILY_FEATURES_PATH, sa_p)
    cal_p = tmp_path / "calibration.json"
    mod_p = tmp_path / "models.json"
    log_p = tmp_path / "prediction_log.csv"
    shutil.copy2(mv.DEFAULT_CALIBRATION_PATH, cal_p)
    shutil.copy2(mv.DEFAULT_MODELS_PATH, mod_p)
    shutil.copy2(mv.DEFAULT_LOG_PATH, log_p)

    rules = bs.load_rules()
    rules["paths"]["store_dir"] = str(store_dir)
    rules["paths"]["index_derivs_dir"] = str(store_dir / "index_derivs")
    rules["paths"]["index_ohlc_vix_path"] = str(store_dir / "index_ohlc_vix.parquet")
    rules["paths"]["daily_index_path"] = str(store_dir / "daily_index.parquet")
    rules["paths"]["build_report_path"] = str(store_dir / "BUILD_REPORT.md")
    rules_p = tmp_path / "cleaning_rules.yaml"
    rules_p.write_text(yaml.safe_dump(rules), encoding="utf-8")

    inc_dir = tmp_path / "inc"
    inc_dir.mkdir()
    dec_fno = Path(r"D:\fno\RAW DATA\FNO_2026\FNO_2026_DECEMBER.csv")
    nifty_src = Path(r"D:\fno\external\Historical Index Data\NIFTY 50-14-12-2025-to-14-12-2026.csv")
    bn_src = Path(r"D:\fno\external\Historical Index Data\NIFTY BANK-14-12-2025-to-14-12-2026.csv")
    vix_src = Path(r"D:\fno\external\Historical Data - India VIX\hist_india_vix_-14-12-2025-to-14-12-2026.csv")
    for s in (dec_fno, nifty_src, bn_src, vix_src):
        shutil.copy2(s, inc_dir / s.name)

    return {
        "store_dir": store_dir,
        "rules_p": rules_p,
        "sa_p": sa_p,
        "cal_p": cal_p,
        "mod_p": mod_p,
        "log_p": log_p,
        "inc_dir": inc_dir,
        "arch_dir": tmp_path / "archive",
        "rep_dir": tmp_path / "reports",
        "fno_file": inc_dir / dec_fno.name,
        "nifty_file": inc_dir / nifty_src.name,
        "bn_file": inc_dir / bn_src.name,
        "vix_file": inc_dir / vix_src.name,
    }


def _append_synthetic_1214(env: dict) -> None:
    """Append synthetic 2026-12-14 rows preserving all Dec/Jan/Feb expiries cleanly."""
    raw_f = pd.read_csv(env["fno_file"], dtype=str)
    last_ts = "11-DEC-26"
    sub = raw_f[(raw_f["TIMESTAMP"].str.strip() == last_ts) & raw_f["INSTRUMENT"].str.strip().isin(["FUTIDX", "OPTIDX"])].copy()
    sub["TIMESTAMP"] = "14-DEC-26"
    sub = sub.drop_duplicates(subset=["INSTRUMENT", "SYMBOL", "EXPIRY DT", "STRIKE PRICE", "OPTION TYPE"])
    pd.concat([raw_f, sub], ignore_index=True).to_csv(env["fno_file"], index=False)

    n_df = pd.read_csv(env["nifty_file"], dtype=str, keep_default_na=False, encoding="utf-8-sig")
    new_n = pd.DataFrame([{"Date ": "14-Dec-2026", "Open ": "25950.0", "High ": "26080.0", "Low ": "25890.0", "Close ": "26025.0", "Shares Traded ": "100000000", "Turnover (₹ Cr)": "25000.0"}])
    pd.concat([new_n, n_df], ignore_index=True).to_csv(env["nifty_file"], index=False, encoding="utf-8-sig")

    b_df = pd.read_csv(env["bn_file"], dtype=str, keep_default_na=False, encoding="utf-8-sig")
    new_b = pd.DataFrame([{"Date ": "14-Dec-2026", "Open ": "64600.0", "High ": "64900.0", "Low ": "64400.0", "Close ": "64780.0", "Shares Traded ": "80000000", "Turnover (₹ Cr)": "8000.0"}])
    pd.concat([new_b, b_df], ignore_index=True).to_csv(env["bn_file"], index=False, encoding="utf-8-sig")

    v_df = pd.read_csv(env["vix_file"], dtype=str, keep_default_na=False, encoding="utf-8-sig")
    new_v = pd.DataFrame([{"Date ": "14-Dec-2026", "Open ": "14.8", "High ": "15.1", "Low ": "14.5", "Close ": "14.65", "Prev. Close ": "14.85", "Change ": "-0.2", "% Change ": "-1.35"}])
    pd.concat([v_df, new_v], ignore_index=True).to_csv(env["vix_file"], index=False, encoding="utf-8-sig")


def _run_ps1(env: dict, *extra_args: str) -> subprocess.CompletedProcess:
    cmd = [
        "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", r"D:\fno\incoming\run_daily.ps1",
        "-Folder", str(env["inc_dir"]),
        "-ArchiveDir", str(env["arch_dir"]),
        "-ReportsDir", str(env["rep_dir"]),
        "-RulesPath", str(env["rules_p"]),
        "-StepADailyPath", str(env["sa_p"]),
        "-CalibrationPath", str(env["cal_p"]),
        "-ModelsPath", str(env["mod_p"]),
        "-LogPath", str(env["log_p"]),
        *extra_args,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def test_validation_gate_reproduces_2026_12_11() -> None:
    res = run_validation_gate()
    assert res["gate_passed"] is True
    cmp = res["step_c_2026_12_11_comparison"]
    assert cmp["index_derivs"]["exact_match"] is True
    assert cmp["index_derivs"]["store_rows"] == 2289
    assert cmp["daily_index"]["exact_match"] is True
    assert cmp["daily_index"]["store_rows"] == 2
    assert cmp["index_ohlc_vix"]["exact_match"] is True
    assert cmp["index_ohlc_vix"]["store_rows"] == 2
    assert res["step_d_second_ingest"]["status"] == "nothing_new"
    assert res["step_d_second_ingest"]["fno_rows_unchanged"] is True


def test_incoming_idempotent_double_ingest_and_ps1(tmp_path: Path) -> None:
    env = _stage_temp_store_and_incoming(tmp_path)

    # 1. Existing 2026-12-11-only bundle reports "nothing new" cleanly via run_daily.ps1 (dry-run preserves files)
    p_nothing = _run_ps1(env, "-DryRun")
    assert p_nothing.returncode == 0, p_nothing.stderr
    assert "nothing new" in p_nothing.stdout.lower()

    # 2. Append synthetic 2026-12-14 rows and run full run_daily.ps1 -> ingests, updates log/report & archives!
    _append_synthetic_1214(env)
    start_log_rows = len(pd.read_csv(env["log_p"]))
    p_ing = _run_ps1(env)
    assert p_ing.returncode == 0, p_ing.stdout + p_ing.stderr
    assert (env["rep_dir"] / "2026-12-14.txt").exists()
    rep_txt = (env["rep_dir"] / "2026-12-14.txt").read_text(encoding="utf-8")
    assert "NIFTY (2026-12-14)" in rep_txt and "BANKNIFTY (2026-12-14)" in rep_txt

    # Incoming CSVs moved to archive; prediction_log has +8 active rows & h=1 from 2026-12-11 scored
    assert list(env["inc_dir"].glob("*.csv")) == []
    arch_batches = list(env["arch_dir"].iterdir())
    assert len(arch_batches) == 1 and len(list(arch_batches[0].glob("*.csv"))) == 4
    log_after = pd.read_csv(env["log_p"])
    assert len(log_after) == start_log_rows + 8
    h1_1211 = log_after[(log_after["forecast_date"] == "2026-12-11") & (log_after["horizon"] == 1) & (log_after["superseded"].astype(str).str.lower() != "true")]
    assert h1_1211["realized_var"].notna().all()

    # 3. Re-drop identical 2026-12-14 archive files and run again -> "nothing new", zero duplicates!
    p26_before = len(pd.read_parquet(env["store_dir"] / "index_derivs" / "year=2026" / "part-0.parquet"))
    for f in arch_batches[0].glob("*.csv"):
        shutil.copy2(f, env["inc_dir"] / f.name)
    p_repeat = _run_ps1(env)
    assert p_repeat.returncode == 0, p_repeat.stderr
    assert "nothing new" in p_repeat.stdout.lower()
    assert len(pd.read_parquet(env["store_dir"] / "index_derivs" / "year=2026" / "part-0.parquet")) == p26_before
    assert len(pd.read_csv(env["log_p"])) == start_log_rows + 8


def test_incoming_revision_detection_and_overwrite_guard(tmp_path: Path) -> None:
    env = _stage_temp_store_and_incoming(tmp_path)
    # Modify 2026-12-10 NIFTY close in incoming CSV to simulate unapproved historical revision
    n_df = pd.read_csv(env["nifty_file"], dtype=str, keep_default_na=False, encoding="utf-8-sig")
    dcol = [c for c in n_df.columns if c.strip() == "Date"][0]
    ccol = [c for c in n_df.columns if c.strip() == "Close"][0]
    mask = n_df[dcol].str.strip().str.upper() == "10-DEC-2026"
    orig_close = float(n_df.loc[mask, ccol].iloc[0])
    n_df.loc[mask, ccol] = f"{orig_close + 15.25:.2f}"
    n_df.to_csv(env["nifty_file"], index=False, encoding="utf-8-sig")

    # Default (no --allow-revisions): stops, reports diff, exits non-zero, does NOT overwrite or archive
    p_rev = _run_ps1(env)
    assert p_rev.returncode != 0
    assert len(list(env["inc_dir"].glob("*.csv"))) == 4
    ohlc_store = pd.read_parquet(env["store_dir"] / "index_ohlc_vix.parquet")
    ohlc_store["trade_date"] = pd.to_datetime(ohlc_store["trade_date"])
    stored_1210 = float(ohlc_store[(ohlc_store["symbol"] == "NIFTY") & (ohlc_store["trade_date"] == "2026-12-10")]["close"].iloc[0])
    assert math.isclose(stored_1210, orig_close, abs_tol=1e-6)

    # With allow_revisions=True: applies revision cleanly
    res_allow = ingest_incoming(
        env["inc_dir"], allow_revisions=True, write_report=False, cleaning_rules_path=env["rules_p"],
        step_a_daily_path=env["sa_p"], calibration_path=env["cal_p"], models_path=env["mod_p"], log_path=env["log_p"],
    )
    assert res_allow["overlap_comparison"]["ohlc"]["NIFTY"]["column_diffs"]["close"]["count"] == 1
    ohlc_after = pd.read_parquet(env["store_dir"] / "index_ohlc_vix.parquet")
    ohlc_after["trade_date"] = pd.to_datetime(ohlc_after["trade_date"])
    new_1210 = float(ohlc_after[(ohlc_after["symbol"] == "NIFTY") & (ohlc_after["trade_date"] == "2026-12-10")]["close"].iloc[0])
    assert math.isclose(new_1210, orig_close + 15.25, abs_tol=1e-6)


def test_incoming_calendar_gap_warning(tmp_path: Path) -> None:
    env = _stage_temp_store_and_incoming(tmp_path)
    _append_synthetic_1214(env)
    # Remove 2026-12-10 (Thursday) from F&O file while keeping 2026-12-11 & 2026-12-14 -> gap warning!
    raw_f = pd.read_csv(env["fno_file"], dtype=str)
    raw_f = raw_f[raw_f["TIMESTAMP"].str.strip().str.upper() != "10-DEC-26"].copy()
    raw_f.to_csv(env["fno_file"], index=False)

    res = ingest_incoming(
        env["inc_dir"], dry_run=True, cleaning_rules_path=env["rules_p"],
        step_a_daily_path=env["sa_p"], calibration_path=env["cal_p"], models_path=env["mod_p"], log_path=env["log_p"],
    )
    assert any("2026-12-10" in g for g in res["calendar_gaps"])

    p_gap = _run_ps1(env)
    assert p_gap.returncode != 0
    assert "2026-12-10" in (p_gap.stdout + p_gap.stderr)
    assert len(list(env["inc_dir"].glob("*.csv"))) == 4


def test_incoming_malformed_files_fail_loudly(tmp_path: Path) -> None:
    env = _stage_temp_store_and_incoming(tmp_path)
    # 1. Corrupt date string in VIX CSV
    v_txt = env["vix_file"].read_text(encoding="utf-8-sig")
    env["vix_file"].write_text(v_txt.replace("11-DEC-2026", "99-BAD-2026", 1), encoding="utf-8-sig")
    with pytest.raises(ValueError, match="Malformed Date"):
        ingest_incoming(env["inc_dir"], dry_run=True, cleaning_rules_path=env["rules_p"])

    p_bad = _run_ps1(env)
    assert p_bad.returncode != 0
    assert len(list(env["inc_dir"].glob("*.csv"))) == 4

    # 2. Bad header / missing required F&O column fails detection loudly
    env["vix_file"].write_text(v_txt, encoding="utf-8-sig")
    env["fno_file"].write_text("COL_A,COL_B\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unrecognized/malformed"):
        detect_incoming_files(env["inc_dir"])
