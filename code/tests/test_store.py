"""Pytest verification suite for D:\\fno\\store Parquet outputs and incremental updates."""

from __future__ import annotations

import glob
import os
import shutil
import sys
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow.parquet as pq
import pytest
import yaml

CODE_DIR = Path(r"D:\fno\code")
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import build_store


@pytest.fixture(scope="module")
def rules() -> dict:
    return build_store.load_rules()


@pytest.fixture(scope="module")
def duck() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    yield con
    con.close()


@pytest.fixture(scope="module")
def daily_df(rules: dict) -> pd.DataFrame:
    df = pd.read_parquet(rules["paths"]["daily_index_path"])
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df


@pytest.fixture(scope="module")
def ohlc_df(rules: dict) -> pd.DataFrame:
    df = pd.read_parquet(rules["paths"]["index_ohlc_vix_path"])
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df


def test_no_duplicate_keys_across_store(duck: duckdb.DuckDBPyConnection, rules: dict, ohlc_df: pd.DataFrame, daily_df: pd.DataFrame) -> None:
    derivs_glob = (Path(rules["paths"]["index_derivs_dir"]) / "year=*" / "*.parquet").as_posix()
    dup_derivs = duck.execute(f"""
        SELECT COUNT(*) - COUNT(DISTINCT (trade_date, instrument, symbol, expiry_date, strike_price, option_type))
        FROM read_parquet('{derivs_glob}', hive_partitioning=true)
    """).fetchone()[0]
    assert dup_derivs == 0, f"Found {dup_derivs} duplicate keys in store/index_derivs"
    assert ohlc_df.duplicated(subset=["trade_date", "symbol"]).sum() == 0
    assert daily_df.duplicated(subset=["trade_date", "symbol"]).sum() == 0


def test_schema_and_cleaning_invariants(duck: duckdb.DuckDBPyConnection, rules: dict, ohlc_df: pd.DataFrame) -> None:
    derivs_glob = (Path(rules["paths"]["index_derivs_dir"]) / "year=*" / "*.parquet").as_posix()
    checks = duck.execute(f"""
        SELECT
            COUNT(*) FILTER (WHERE instrument NOT IN ('FUTIDX', 'OPTIDX', 'FUTIVX')) AS bad_inst,
            COUNT(*) FILTER (WHERE instrument IN ('FUTIDX', 'FUTIVX') AND option_type = 'FF') AS remaining_ff,
            COUNT(*) FILTER (WHERE market_lot IS NULL OR market_lot <= 0) AS bad_lot,
            COUNT(*) FILTER (WHERE is_expiry_day = FALSE AND ABS(px_ref - settle_price) > 1e-6) AS nonexp_px_mismatch,
            COUNT(*) FILTER (WHERE is_expiry_day = TRUE AND flag_expiry_settle_unreliable = FALSE) AS exp_flag_mismatch,
            COUNT(*) FILTER (WHERE symbol = 'BANKNIFTY' AND EXTRACT(YEAR FROM trade_date) = 2021 AND spot_source = 'raw') AS bn21_raw
        FROM read_parquet('{derivs_glob}', hive_partitioning=true)
    """).fetchone()
    assert checks == (0, 0, 0, 0, 0, 0), f"Invariant violations: {checks}"

    # Schema types preserved on partition files
    p2024 = pq.read_schema(Path(rules["paths"]["index_derivs_dir"]) / "year=2024" / "part-0.parquet")
    assert str(p2024.field("trade_date").type) == "date32[day]"
    assert str(p2024.field("expiry_date").type) == "date32[day]"

    # Secondary indices keep missing spot_source when raw is null
    other_miss = duck.execute(f"""
        SELECT COUNT(*)
        FROM read_parquet('{derivs_glob}', hive_partitioning=true)
        WHERE symbol IN ('FINNIFTY', 'MIDCPNIFTY') AND spot_source = 'missing'
    """).fetchone()[0]
    assert other_miss > 0

    # VIX cleaning & OHLC gap flags
    bn_vix = ohlc_df[ohlc_df["symbol"] == "BANKNIFTY"]["vix_close"].notna().sum()
    assert bn_vix == 0
    nifty_pre_vix = ohlc_df[(ohlc_df["symbol"] == "NIFTY") & (ohlc_df["trade_date"] < "2010-07-19")]["vix_close"].notna().sum()
    assert nifty_pre_vix == 0

    inv_vix_dates = pd.to_datetime(rules["vix_cleaning"]["invalid_ohlc_dates"])
    inv_rows = ohlc_df[(ohlc_df["symbol"] == "NIFTY") & (ohlc_df["trade_date"].isin(inv_vix_dates))]
    assert len(inv_rows) == 3
    assert inv_rows["vix_ohlc_invalid"].all()
    assert inv_rows["vix_close"].notna().all()
    assert inv_rows[["vix_open", "vix_high", "vix_low"]].isna().all().all()

    # BANKNIFTY pre-2005-06-09 blank O/H/L -> NULL variances
    bn_blank = ohlc_df[(ohlc_df["symbol"] == "BANKNIFTY") & (ohlc_df["trade_date"] < "2005-06-09")]
    assert len(bn_blank) == 124
    assert bn_blank["close"].notna().all()
    assert bn_blank[["parkinson_var", "garman_klass_var"]].isna().all().all()

    # Known F&O gap dates in external calendar
    gap_rows = ohlc_df[ohlc_df["trade_date"].isin(pd.to_datetime(["2019-07-29", "2022-11-14"]))]
    assert len(gap_rows) == 4
    assert gap_rows["has_fno_gap"].all()


def test_spot_final_coverage_per_year(daily_df: pd.DataFrame) -> None:
    # Target 100% per year; verify 100.0% on every normal weekday F&O session and every year except 2024 DR Saturday (2024-03-02)
    weekdays = daily_df[~daily_df["is_special_session"]]
    assert weekdays["spot_final"].notna().all()
    assert (weekdays["spot_source"] != "missing").all()

    daily_df = daily_df.copy()
    daily_df["year"] = daily_df["trade_date"].dt.year
    for (sym, yr), grp in daily_df.groupby(["symbol", "year"]):
        cov = 100.0 * grp["spot_final"].notna().mean()
        if int(yr) != 2024:
            assert cov == 100.0, f"{sym} {yr} spot coverage {cov:.2f}% < 100%"
        else:
            miss = grp[grp["spot_final"].isna()]
            assert miss["trade_date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-03-02"]
            assert miss["is_special_session"].all()
            assert cov > 99.5

    # BANKNIFTY 2021 spot must come 100% from external_index (not frozen 34684.0)
    bn21 = daily_df[(daily_df["symbol"] == "BANKNIFTY") & (daily_df["year"] == 2021)]
    assert (bn21["spot_source"] == "external_index").all()
    assert bn21["spot_final"].nunique() > 200


def test_iv_proxy_within_bounds_on_non_expiry_days(daily_df: pd.DataFrame, rules: dict) -> None:
    lo, hi = rules["derived"]["iv_bs_bounds_pct"]
    ne = daily_df[~daily_df["is_expiry_day_any"]].copy()

    # NIFTY 30d interpolated BS IV is strictly within [5%, 90%] on 100% of days
    nifty_i30 = ne[ne["symbol"] == "NIFTY"]["iv_30d_interp"].dropna()
    assert len(nifty_i30) > 5000
    assert ((nifty_i30 >= lo) & (nifty_i30 <= hi)).all()

    # BANKNIFTY 30d IV exceeds 90% only during peak COVID crash (Mar 2020)
    bn_i30_out = ne[(ne["symbol"] == "BANKNIFTY") & ne["iv_30d_interp"].notna() & ((ne["iv_30d_interp"] < lo) | (ne["iv_30d_interp"] > hi))]
    assert set(bn_i30_out["trade_date"].dt.strftime("%Y-%m-%d")).issubset({"2020-03-23", "2020-03-24", "2020-03-30"})

    # Nearest-expiry iv_proxy_bs deviations from [5%, 90%] occur only on known crisis / early thin dates
    allowed_nearest_outliers = {
        ("NIFTY", "2004-05-17"),
        ("NIFTY", "2006-05-22"), ("NIFTY", "2006-05-23"),
        ("NIFTY", "2008-10-24"), ("NIFTY", "2008-10-27"), ("NIFTY", "2008-10-28"),
        ("NIFTY", "2020-03-16"), ("NIFTY", "2020-03-17"), ("NIFTY", "2020-03-18"),
        ("NIFTY", "2020-03-23"), ("NIFTY", "2020-03-24"), ("NIFTY", "2020-03-25"),
        ("NIFTY", "2020-03-27"), ("NIFTY", "2020-03-30"),
        ("BANKNIFTY", "2005-06-15"), ("BANKNIFTY", "2008-08-22"), ("BANKNIFTY", "2019-05-22"),
        ("BANKNIFTY", "2020-03-16"), ("BANKNIFTY", "2020-03-17"), ("BANKNIFTY", "2020-03-18"),
        ("BANKNIFTY", "2020-03-20"), ("BANKNIFTY", "2020-03-23"), ("BANKNIFTY", "2020-03-24"),
        ("BANKNIFTY", "2020-03-25"), ("BANKNIFTY", "2020-03-27"), ("BANKNIFTY", "2020-03-30"),
        ("BANKNIFTY", "2020-03-31"), ("BANKNIFTY", "2020-04-08"),
    }
    bs_out = ne[ne["iv_proxy_bs"].notna() & ((ne["iv_proxy_bs"] < lo) | (ne["iv_proxy_bs"] > hi))]
    observed = {(r.symbol, r.trade_date.strftime("%Y-%m-%d")) for r in bs_out.itertuples(index=False)}
    assert observed.issubset(allowed_nearest_outliers), f"Unexpected IV outliers: {observed - allowed_nearest_outliers}"


def test_monthly_realized_vol_matches_portal(ohlc_df: pd.DataFrame, rules: dict) -> None:
    nifty = ohlc_df[(ohlc_df["symbol"] == "NIFTY") & ohlc_df["log_return"].notna()].copy()
    nifty["Month"] = nifty["trade_date"].dt.strftime("%b %Y")
    nifty["ret_pct"] = nifty["log_return"] * 100.0
    mvol = nifty.groupby("Month", as_index=False)["ret_pct"].std().rename(columns={"ret_pct": "store_vol"})

    pvol = pd.read_csv(rules["paths"]["portal_volatility_csv"], encoding="utf-8-sig")
    cmp = mvol.merge(pvol[["Month", "Nifty 50"]], on="Month")
    assert len(cmp) == len(pvol)
    corr = float(cmp["store_vol"].corr(cmp["Nifty 50"]))
    assert corr > float(rules["validation"]["min_monthly_vol_corr"]), f"Monthly vol corr {corr:.6f} <= 0.99"


def test_iv_30d_vs_india_vix_by_year(daily_df: pd.DataFrame) -> None:
    sub = daily_df[
        (daily_df["symbol"] == "NIFTY")
        & (~daily_df["is_expiry_day_any"])
        & daily_df["iv_30d_interp"].notna()
        & daily_df["vix_close"].notna()
    ].copy()
    sub["year"] = sub["trade_date"].dt.year
    overall_corr = float(sub["iv_30d_interp"].corr(sub["vix_close"]))
    assert overall_corr > 0.95, f"Overall NIFTY iv_30d_interp vs VIX r={overall_corr:.4f}"

    yearly_corrs = {}
    yearly_diffs = {}
    for yr, g in sub.groupby("year"):
        assert len(g) >= 100
        r = float(g["iv_30d_interp"].corr(g["vix_close"]))
        mean_diff = float((g["iv_30d_interp"] - g["vix_close"]).mean())
        yearly_corrs[int(yr)] = r
        yearly_diffs[int(yr)] = mean_diff
        assert r > 0.75, f"Year {yr} r={r:.4f} too low"
        assert -3.0 <= mean_diff <= 1.0, f"Year {yr} mean_diff={mean_diff:.3f} unexpected"

    assert set(yearly_corrs.keys()) == set(range(2010, 2027))


def test_row_counts_reconcile_with_audit(duck: duckdb.DuckDBPyConnection, rules: dict, ohlc_df: pd.DataFrame, daily_df: pd.DataFrame) -> None:
    raw_files = sorted([p.replace("\\", "/") for p in glob.glob(rules["paths"]["raw_glob"]) if os.path.getsize(p) > 0])
    file_list_sql = "[" + ", ".join("'" + f.replace("'", "''") + "'" for f in raw_files) + "]"
    raw_idx_rows = duck.execute(f"""
        SELECT COUNT(*)
        FROM read_csv({file_list_sql}, all_varchar=true, header=true)
        WHERE TRIM(INSTRUMENT) IN ('FUTIDX', 'OPTIDX', 'FUTIVX')
    """).fetchone()[0]
    assert raw_idx_rows == int(rules["validation"]["expected_audit_index_rows"])

    derivs_glob = (Path(rules["paths"]["index_derivs_dir"]) / "year=*" / "*.parquet").as_posix()
    store_rows = duck.execute(f"SELECT COUNT(*) FROM read_parquet('{derivs_glob}', hive_partitioning=true)").fetchone()[0]
    # Exact 5 carbon-copy FF->XX duplicate futures rows removed cleanly on 2002-11-20 (3) and 2004-07-06 (2)
    assert raw_idx_rows - store_rows == 5
    assert store_rows == 3_721_653

    assert len(ohlc_df) == 10_912
    assert len(daily_df) == 11_918


def test_update_with_new_file_idempotent_and_appends(tmp_path: Path, rules: dict) -> None:
    # Copy only year=2026 partition + daily_index + index_ohlc_vix into tmp_path
    store_copy = tmp_path / "store"
    (store_copy / "index_derivs" / "year=2026").mkdir(parents=True)
    shutil.copy2(Path(rules["paths"]["index_derivs_dir"]) / "year=2026" / "part-0.parquet", store_copy / "index_derivs" / "year=2026" / "part-0.parquet")
    shutil.copy2(rules["paths"]["index_ohlc_vix_path"], store_copy / "index_ohlc_vix.parquet")
    shutil.copy2(rules["paths"]["daily_index_path"], store_copy / "daily_index.parquet")

    tmp_rules = yaml.safe_load(yaml.safe_dump(rules))
    tmp_rules["paths"]["store_dir"] = str(store_copy)
    tmp_rules["paths"]["index_derivs_dir"] = str(store_copy / "index_derivs")
    tmp_rules["paths"]["index_ohlc_vix_path"] = str(store_copy / "index_ohlc_vix.parquet")
    tmp_rules["paths"]["daily_index_path"] = str(store_copy / "daily_index.parquet")
    tmp_rules["paths"]["build_report_path"] = str(store_copy / "BUILD_REPORT.md")
    rules_file = tmp_path / "cleaning_rules.yaml"
    rules_file.write_text(yaml.safe_dump(tmp_rules), encoding="utf-8")

    # 1. Re-ingesting an existing 2026 file must be strictly idempotent
    existing_csv = sorted(glob.glob(rules["paths"]["raw_glob"]))[-1]
    p2026 = store_copy / "index_derivs" / "year=2026" / "part-0.parquet"
    n_before = pq.read_metadata(p2026).num_rows
    d_before = pq.read_metadata(store_copy / "daily_index.parquet").num_rows

    res_same = build_store.update_with_new_file(existing_csv, rules_path=rules_file)
    assert res_same["status"] == "updated"
    assert pq.read_metadata(p2026).num_rows == n_before
    assert pq.read_metadata(store_copy / "daily_index.parquet").num_rows == d_before

    # 2. Appending a synthetic new date in 2026 adds exact rows & updates daily_index
    raw_df = pd.read_csv(existing_csv, dtype=str)
    sub = raw_df[raw_df["INSTRUMENT"].str.strip().isin(["FUTIDX", "OPTIDX"]) & raw_df["SYMBOL"].str.strip().isin(["NIFTY", "BANKNIFTY"])].copy()
    last_ts = sub["TIMESTAMP"].iloc[-1]
    day_2026 = sub[sub["TIMESTAMP"] == last_ts].copy()
    day_2026["TIMESTAMP"] = "14-DEC-26"
    day_2026["UNDERLYING VALUE"] = day_2026["SYMBOL"].map({"NIFTY": "24650.0", "BANKNIFTY": "53200.0"})
    csv_2026 = tmp_path / "new_20261214.csv"
    day_2026.to_csv(csv_2026, index=False)

    res_add = build_store.update_with_new_file(csv_2026, rules_path=rules_file)
    assert res_add["status"] == "updated"
    assert pq.read_metadata(p2026).num_rows == n_before + len(day_2026)
    assert pq.read_metadata(store_copy / "daily_index.parquet").num_rows == d_before + 2
    assert str(pq.read_schema(p2026).field("trade_date").type) == "date32[day]"

    # Re-running same file is idempotent
    build_store.update_with_new_file(csv_2026, rules_path=rules_file)
    assert pq.read_metadata(p2026).num_rows == n_before + len(day_2026)
    assert pq.read_metadata(store_copy / "daily_index.parquet").num_rows == d_before + 2

    # 3. Creating a brand-new year partition (year=2027)
    day_2027 = day_2026.copy()
    day_2027["TIMESTAMP"] = "04-JAN-27"
    day_2027["EXPIRY DT"] = "28-JAN-27"
    # Deduplicate in case multiple old expiries collapsed onto 28-JAN-27
    day_2027 = day_2027.drop_duplicates(subset=["INSTRUMENT", "SYMBOL", "EXPIRY DT", "STRIKE PRICE", "OPTION TYPE"])
    csv_2027 = tmp_path / "new_20270104.csv"
    day_2027.to_csv(csv_2027, index=False)

    res_2027 = build_store.update_with_new_file(csv_2027, rules_path=rules_file)
    p2027 = store_copy / "index_derivs" / "year=2027" / "part-0.parquet"
    assert res_2027["affected_years"] == [2027]
    assert p2027.exists()
    assert pq.read_metadata(p2027).num_rows == len(day_2027)
    assert str(pq.read_schema(p2027).field("trade_date").type) == "date32[day]"
    assert pq.read_metadata(store_copy / "daily_index.parquet").num_rows == d_before + 4
