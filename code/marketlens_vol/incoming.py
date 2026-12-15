"""Incoming monthly F&O and recent index/VIX ingestion with strict validation, overlap diffing & gap detection."""

from __future__ import annotations

import argparse
import csv
import glob
import math
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Optional

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

CODE_DIR = Path(r"D:\fno\code")
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import build_store as bs

from .calibrator import (
    DEFAULT_CALIBRATION_PATH,
    DEFAULT_DAILY_FEATURES_PATH,
    DEFAULT_MODELS_PATH,
    DEFAULT_RESEARCH_CFG,
    FIXED_NOTE,
    VRP_HISTORY_DAYS,
    load_research_config,
)
from .daily_update import _parse_index_input, _parse_vix_input, run_daily_update
from .forecaster import load_calibration
from .prediction_log import DEFAULT_LOG_PATH
from .report import generate_symbol_report

DEFAULT_INCOMING_DIR = Path(r"D:\fno\incoming")

FNO_REQUIRED_COLS = [
    "INSTRUMENT",
    "SYMBOL",
    "EXPIRY DT",
    "STRIKE PRICE",
    "OPTION TYPE",
    "MARKET TYPE",
    "OPENING PRICE",
    "TRADE HIGH PRICE",
    "TRADE LOW PRICE",
    "CLOSING PRICE",
    "LAST TRADED PRICE",
    "PREV CLS",
    "SETTLE PRICE",
    "TOT TRADED QTY",
    "TOT TRADED VAL",
    "OPEN INT",
    "CHANGE IN OI",
    "MARKET LOT",
    "TIMESTAMP",
    "UNDERLYING VALUE",
]

FNO_NUMERIC_COLS = [
    "STRIKE PRICE",
    "OPENING PRICE",
    "TRADE HIGH PRICE",
    "TRADE LOW PRICE",
    "CLOSING PRICE",
    "LAST TRADED PRICE",
    "PREV CLS",
    "SETTLE PRICE",
    "TOT TRADED QTY",
    "TOT TRADED VAL",
    "OPEN INT",
    "CHANGE IN OI",
    "MARKET LOT",
    "UNDERLYING VALUE",
]

# Known NSE holidays for 2026 observed in store/index_ohlc_vix.parquet + standard late-Dec holiday
KNOWN_NSE_HOLIDAYS = {
    "2026-01-15", "2026-01-26", "2026-03-03", "2026-03-26", "2026-03-31",
    "2026-04-03", "2026-04-14", "2026-05-01", "2026-05-28", "2026-06-26",
    "2026-09-14", "2026-10-02", "2026-10-20", "2026-11-10", "2026-11-24",
    "2026-12-25",
}


def _read_stripped_header(csv_path: Path) -> list[str]:
    with csv_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.reader(f)
        try:
            hdr = next(reader)
        except StopIteration:
            raise ValueError(f"Empty CSV file (no header): {csv_path}")
    return [c.strip() for c in hdr]


def detect_incoming_files(folder: Path | str) -> dict[str, Path]:
    """Identify incoming F&O, NIFTY 50, NIFTY BANK, and India VIX CSVs by filename & header."""
    fdir = Path(folder)
    if not fdir.exists() or not fdir.is_dir():
        raise FileNotFoundError(f"Incoming folder not found: {fdir}")

    csvs = sorted([p for p in fdir.iterdir() if p.is_file() and p.suffix.lower() == ".csv" and not p.name.startswith(".")])
    if not csvs:
        raise FileNotFoundError(f"No CSV files found in incoming folder: {fdir}")

    roles: dict[str, list[Path]] = {"fno": [], "nifty": [], "banknifty": [], "vix": []}
    unrecognized: list[str] = []

    for p in csvs:
        if p.stat().st_size == 0:
            raise ValueError(f"Zero-byte CSV file rejected: {p}")
        hdr = _read_stripped_header(p)
        hdr_set = set(hdr)
        low_name = p.name.lower()

        if set(FNO_REQUIRED_COLS).issubset(hdr_set):
            if any(tok in low_name for tok in ("vix", "nifty bank", "nifty_bank", "nifty 50", "nifty_50")):
                raise ValueError(f"Filename '{p.name}' conflicts with F&O header")
            roles["fno"].append(p)
            continue

        has_ohlc = {"Date", "Open", "High", "Low", "Close"}.issubset(hdr_set)
        has_vix_cols = has_ohlc and ({"Prev. Close", "Change"}.issubset(hdr_set) or any("%" in c for c in hdr))
        has_idx_cols = has_ohlc and ("Shares Traded" in hdr_set) and any(c.startswith("Turnover") for c in hdr)

        if has_vix_cols or ("vix" in low_name and has_ohlc):
            if not has_ohlc or any(k in low_name for k in ("nifty 50", "nifty bank", "fno")):
                raise ValueError(f"Malformed/misnamed VIX file '{p.name}' header={hdr}")
            roles["vix"].append(p)
        elif has_idx_cols:
            if "bank" in low_name:
                roles["banknifty"].append(p)
            elif "nifty" in low_name:
                roles["nifty"].append(p)
            else:
                raise ValueError(f"Index CSV filename must identify NIFTY vs BANKNIFTY: '{p.name}'")
        else:
            unrecognized.append(f"{p.name} (header={hdr})")

    if unrecognized:
        raise ValueError(f"Unrecognized/malformed CSV header(s) in {fdir}: {unrecognized}")

    missing = [r for r, plist in roles.items() if len(plist) == 0]
    dups = {r: [x.name for x in plist] for r, plist in roles.items() if len(plist) > 1}
    if missing or dups:
        raise ValueError(f"Incoming folder {fdir} invalid — missing={missing}, duplicates={dups}")

    return {r: plist[0] for r, plist in roles.items()}


def _validate_and_load_index(path: Path, symbol: str, date_fmt: str) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    raw.columns = [c.strip() for c in raw.columns]
    if raw.empty:
        raise ValueError(f"{symbol} CSV has zero data rows: {path}")

    for c in raw.columns:
        raw[c] = raw[c].astype(str).str.strip()

    try:
        dt = pd.to_datetime(raw["Date"], format=date_fmt)
    except Exception as exc:
        raise ValueError(f"Malformed Date values in {symbol} file {path} (expected {date_fmt}): {exc}") from exc
    if dt.isna().any():
        raise ValueError(f"Null Date values in {symbol} file {path}")

    parsed = bs.load_external_index(str(path), symbol, date_fmt)
    # Fail on conflicting duplicate dates inside same file
    check = pd.DataFrame({
        "trade_date": dt,
        "close": pd.to_numeric(raw["Close"], errors="coerce"),
        "open": pd.to_numeric(raw["Open"], errors="coerce"),
        "high": pd.to_numeric(raw["High"], errors="coerce"),
        "low": pd.to_numeric(raw["Low"], errors="coerce"),
    })
    if check[["open", "high", "low", "close"]].isna().any().any():
        raise ValueError(f"Non-numeric or missing OHLC in {symbol} file {path}")
    if (check["low"] <= 0).any() or (check["high"] < check[["open", "close", "low"]].max(axis=1)).any() or (check["low"] > check[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError(f"OHLC consistency violation in {symbol} file {path}")

    if check.duplicated(subset=["trade_date"]).any():
        grp = check.groupby("trade_date")[["open", "high", "low", "close"]].nunique()
        if (grp > 1).any().any():
            raise ValueError(f"Conflicting duplicate dates inside {symbol} file {path}")

    parsed["trade_date"] = pd.to_datetime(parsed["trade_date"])
    return parsed


def _validate_and_load_vix(path: Path, date_fmt: str, invalid_ohlc_dates: list[str]) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    raw.columns = [c.strip() for c in raw.columns]
    if raw.empty:
        raise ValueError(f"VIX CSV has zero data rows: {path}")

    for c in raw.columns:
        raw[c] = raw[c].astype(str).str.strip()

    try:
        dt = pd.to_datetime(raw["Date"], format=date_fmt)
    except Exception as exc:
        raise ValueError(f"Malformed Date values in VIX file {path}: {exc}") from exc

    parsed = bs.load_external_vix(str(path), date_fmt, invalid_ohlc_dates)
    if parsed["vix_close"].isna().any() or (parsed["vix_close"] <= 0).any():
        raise ValueError(f"Invalid/non-positive VIX Close values in {path}")

    bad_check = parsed[~parsed["vix_ohlc_invalid"]]
    if bad_check[["vix_open", "vix_high", "vix_low"]].isna().any().any():
        raise ValueError(f"Non-numeric VIX OHLC values in {path}")
    if (
        (bad_check["vix_high"] < bad_check[["vix_open", "vix_close", "vix_low"]].max(axis=1)).any()
        or (bad_check["vix_low"] > bad_check[["vix_open", "vix_close", "vix_high"]].min(axis=1)).any()
    ):
        raise ValueError(f"VIX OHLC consistency violation in {path}")

    if dt.duplicated().any():
        check = pd.DataFrame({"trade_date": dt, "vix_close": pd.to_numeric(raw["Close"], errors="coerce")})
        if (check.groupby("trade_date")["vix_close"].nunique() > 1).any():
            raise ValueError(f"Conflicting duplicate VIX dates inside {path}")

    parsed["trade_date"] = pd.to_datetime(parsed["trade_date"])
    return parsed


def _validate_and_clean_fno(
    fno_path: Path,
    ext_nifty: pd.DataFrame,
    ext_banknifty: pd.DataFrame,
    rules: dict,
) -> pd.DataFrame:
    p_sql = str(fno_path).replace("\\", "/").replace("'", "''")
    inst_list = ", ".join(f"'{i}'" for i in rules["scope"]["instruments"])

    con = duckdb.connect()
    try:
        # Strict validation on raw F&O index rows BEFORE silent TRY_CAST nulls
        hdr = _read_stripped_header(fno_path)
        missing_cols = [c for c in FNO_REQUIRED_COLS if c not in hdr]
        if missing_cols:
            raise ValueError(f"Missing F&O columns in {fno_path}: {missing_cols}")

        bad_num_preds = " OR ".join(
            f"(NULLIF(TRIM(\"{c}\"), '') IS NOT NULL AND TRY_CAST(TRIM(\"{c}\") AS DOUBLE) IS NULL)"
            for c in FNO_NUMERIC_COLS
        )
        counts = con.execute(f"""
            SELECT
                COUNT(*) AS idx_cnt,
                COALESCE(SUM(CASE WHEN (
                    TRY_STRPTIME(regexp_replace(TRIM("TIMESTAMP"), '-([0-9]{{2}})$', '-20\\1'), '%d-%b-%Y') IS NULL
                    OR TRY_STRPTIME(regexp_replace(TRIM("EXPIRY DT"), '-([0-9]{{2}})$', '-20\\1'), '%d-%b-%Y') IS NULL
                ) THEN 1 ELSE 0 END), 0) AS bad_date_cnt,
                COALESCE(SUM(CASE WHEN ({bad_num_preds}) THEN 1 ELSE 0 END), 0) AS bad_num_cnt
            FROM read_csv(['{p_sql}'], all_varchar=true, header=true)
            WHERE TRIM(INSTRUMENT) IN ({inst_list})
        """).fetchall()[0]
        idx_cnt, bad_date_cnt, bad_num_cnt = int(counts[0]), int(counts[1]), int(counts[2])
        if idx_cnt == 0:
            raise ValueError(f"F&O file {fno_path} contains 0 index derivative rows ({inst_list})")
        if bad_date_cnt > 0:
            raise ValueError(f"F&O file {fno_path} has {bad_date_cnt} unparseable TIMESTAMP / EXPIRY DT rows")
        if bad_num_cnt > 0:
            raise ValueError(f"F&O file {fno_path} has {bad_num_cnt} non-numeric entries in numeric columns")
    finally:
        con.close()

    con2 = duckdb.connect()
    try:
        # Parse cleanly via existing build_store._clean_raw_sql
        bs._register_ext_spot(con2, ext_nifty, ext_banknifty)
        sql = bs._clean_raw_sql(f"['{p_sql}']", rules, "ext_spot")
        df = con2.execute(sql).fetchdf()
    finally:
        con2.close()

    if df.empty:
        raise ValueError(f"Cleaned F&O dataframe is empty for {fno_path}")
    if (df["strike_price"] < 0).any() or (df["settle_price"] < 0).any() or (df["volume_qty"] <= 0).any() or (df["open_interest_qty"] < 0).any():
        raise ValueError(f"Invalid negative/zero bounds in F&O values from {fno_path}")

    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df["expiry_date"] = pd.to_datetime(df["expiry_date"])
    return df


def _diff_frames_by_key(
    store_df: pd.DataFrame,
    inc_df: pd.DataFrame,
    key_cols: list[str],
    compare_cols: list[str],
    tol: float = 1e-7,
) -> dict:
    s = store_df.copy()
    n = inc_df.copy()
    for c in key_cols:
        if pd.api.types.is_datetime64_any_dtype(s[c]) or "date" in c:
            s[c] = pd.to_datetime(s[c]).dt.strftime("%Y-%m-%d")
            n[c] = pd.to_datetime(n[c]).dt.strftime("%Y-%m-%d")
        elif c == "strike_price":
            s[c] = s[c].astype(float).round(4)
            n[c] = n[c].astype(float).round(4)
        else:
            s[c] = s[c].astype(str)
            n[c] = n[c].astype(str)

    s_idx = s.set_index(key_cols)
    n_idx = n.set_index(key_cols)
    missing_keys = s_idx.index.difference(n_idx.index)
    extra_keys = n_idx.index.difference(s_idx.index)
    common_keys = s_idx.index.intersection(n_idx.index)

    col_diffs: dict[str, dict] = {}
    if len(common_keys) > 0:
        sc = s_idx.loc[common_keys]
        nc = n_idx.loc[common_keys]
        for col in compare_cols:
            if col not in sc.columns or col not in nc.columns:
                continue
            sv, nv = sc[col], nc[col]
            if pd.api.types.is_datetime64_any_dtype(sv) or pd.api.types.is_datetime64_any_dtype(nv) or "date" in col:
                s_str = pd.to_datetime(sv).dt.strftime("%Y-%m-%d").fillna("<NA>")
                n_str = pd.to_datetime(nv).dt.strftime("%Y-%m-%d").fillna("<NA>")
                diff_mask = s_str.values != n_str.values
                n_diff = int(diff_mask.sum())
                if n_diff > 0:
                    col_diffs[col] = {"count": n_diff}
            elif pd.api.types.is_bool_dtype(sv) or pd.api.types.is_bool_dtype(nv):
                s_b = sv.fillna(False).astype(bool).values
                n_b = nv.fillna(False).astype(bool).values
                n_diff = int((s_b != n_b).sum())
                if n_diff > 0:
                    col_diffs[col] = {"count": n_diff}
            elif pd.api.types.is_numeric_dtype(sv) and pd.api.types.is_numeric_dtype(nv):
                sa = pd.to_numeric(sv, errors="coerce").to_numpy(dtype=float)
                na = pd.to_numeric(nv, errors="coerce").to_numpy(dtype=float)
                both_nan = np.isnan(sa) & np.isnan(na)
                one_nan = np.isnan(sa) ^ np.isnan(na)
                with np.errstate(invalid="ignore"):
                    abs_d = np.where(both_nan, 0.0, np.abs(sa - na))
                val_diff = (~both_nan) & (one_nan | (abs_d > tol))
                n_diff = int(val_diff.sum())
                if n_diff > 0:
                    finite_d = abs_d[~one_nan]
                    col_diffs[col] = {
                        "count": n_diff,
                        "max_abs_diff": float(np.nanmax(finite_d)) if len(finite_d) else None,
                    }
            else:
                s_str = sv.astype(str).replace({"None": "<NA>", "nan": "<NA>", "<NA>": "<NA>"})
                n_str = nv.astype(str).replace({"None": "<NA>", "nan": "<NA>", "<NA>": "<NA>"})
                n_diff = int((s_str.values != n_str.values).sum())
                if n_diff > 0:
                    col_diffs[col] = {"count": n_diff}

    has_diff = (len(s) != len(n)) or (len(missing_keys) > 0) or (len(extra_keys) > 0) or (len(col_diffs) > 0)
    return {
        "exact_match": not has_diff,
        "store_rows": int(len(s)),
        "incoming_rows": int(len(n)),
        "missing_keys_count": int(len(missing_keys)),
        "extra_keys_count": int(len(extra_keys)),
        "column_diffs": col_diffs,
    }


def compare_overlapping_against_store(
    fno_df: pd.DataFrame,
    ext_nifty: pd.DataFrame,
    ext_banknifty: pd.DataFrame,
    ext_vix: pd.DataFrame,
    rules: dict,
) -> dict:
    """Compare every overlapping date across index_ohlc_vix, index_derivs, and daily_index against store."""
    ohlc_path = Path(rules["paths"]["index_ohlc_vix_path"])
    derivs_dir = Path(rules["paths"]["index_derivs_dir"])
    daily_path = Path(rules["paths"]["daily_index_path"])

    store_ohlc = pd.read_parquet(ohlc_path)
    store_ohlc["trade_date"] = pd.to_datetime(store_ohlc["trade_date"])

    # 1. Compare overlapping NIFTY / BANKNIFTY / VIX against store/index_ohlc_vix.parquet
    ohlc_comp = {}
    for sym, inc_df in [("NIFTY", ext_nifty), ("BANKNIFTY", ext_banknifty)]:
        s_sym = store_ohlc[store_ohlc["symbol"] == sym]
        ov_dates = sorted(set(s_sym["trade_date"]).intersection(set(inc_df["trade_date"])))
        if ov_dates:
            ohlc_comp[sym] = _diff_frames_by_key(
                s_sym[s_sym["trade_date"].isin(ov_dates)],
                inc_df[inc_df["trade_date"].isin(ov_dates)],
                key_cols=["symbol", "trade_date"],
                compare_cols=["open", "high", "low", "close", "shares_traded", "turnover_cr"],
            )
            ohlc_comp[sym]["overlap_dates"] = len(ov_dates)
        else:
            ohlc_comp[sym] = {"exact_match": True, "overlap_dates": 0}

    s_vix = store_ohlc[(store_ohlc["symbol"] == "NIFTY") & store_ohlc["vix_close"].notna()]
    vix_ov_dates = sorted(set(s_vix["trade_date"]).intersection(set(ext_vix["trade_date"])))
    if vix_ov_dates:
        vix_cmp = _diff_frames_by_key(
            s_vix[s_vix["trade_date"].isin(vix_ov_dates)],
            ext_vix[ext_vix["trade_date"].isin(vix_ov_dates)],
            key_cols=["trade_date"],
            compare_cols=["vix_open", "vix_high", "vix_low", "vix_close", "vix_ohlc_invalid"],
        )
        vix_cmp["overlap_dates"] = len(vix_ov_dates)
    else:
        vix_cmp = {"exact_match": True, "overlap_dates": 0}

    # 2. Compare overlapping F&O dates against store/index_derivs/year=*/*.parquet
    derivs_glob = str(derivs_dir / "year=*" / "*.parquet").replace("\\", "/")
    con = duckdb.connect()
    store_fno_dates = {
        pd.Timestamp(r[0])
        for r in con.execute(f"SELECT DISTINCT trade_date FROM read_parquet('{derivs_glob}', hive_partitioning=true)").fetchall()
    }
    fno_ov_dates = sorted(store_fno_dates.intersection(set(fno_df["trade_date"])))

    if fno_ov_dates:
        date_sql = ", ".join(f"DATE '{d.strftime('%Y-%m-%d')}'" for d in fno_ov_dates)
        store_fno_ov = con.execute(f"""
            SELECT * EXCLUDE (year)
            FROM read_parquet('{derivs_glob}', hive_partitioning=true)
            WHERE trade_date IN ({date_sql})
        """).fetchdf()
        con.close()
        store_fno_ov["trade_date"] = pd.to_datetime(store_fno_ov["trade_date"])
        store_fno_ov["expiry_date"] = pd.to_datetime(store_fno_ov["expiry_date"])

        inc_fno_ov = fno_df[fno_df["trade_date"].isin(fno_ov_dates)].drop(columns=["year"], errors="ignore")
        cmp_cols = [c for c in store_fno_ov.columns if c not in ("trade_date", "symbol", "instrument", "expiry_date", "strike_price", "option_type")]
        fno_cmp = _diff_frames_by_key(
            store_fno_ov,
            inc_fno_ov,
            key_cols=["trade_date", "symbol", "instrument", "expiry_date", "strike_price", "option_type"],
            compare_cols=cmp_cols,
        )
        fno_cmp["overlap_dates"] = len(fno_ov_dates)
        fno_cmp["overlap_range"] = [fno_ov_dates[0].strftime("%Y-%m-%d"), fno_ov_dates[-1].strftime("%Y-%m-%d")]
    else:
        con.close()
        fno_cmp = {"exact_match": True, "overlap_dates": 0}

    # 3. Compare overlapping daily_index.parquet rows if both F&O & daily_index overlap
    if fno_ov_dates and daily_path.exists():
        store_daily = pd.read_parquet(daily_path)
        store_daily["trade_date"] = pd.to_datetime(store_daily["trade_date"])
        d_ov = store_daily[store_daily["trade_date"].isin(fno_ov_dates)]
        if not d_ov.empty:
            vix_map = {pd.Timestamp(r.trade_date): float(r.vix_close) for r in ext_vix.itertuples(index=False)}
            syms_daily = set(rules["scope"]["daily_index_symbols"])
            inc_daily_in = inc_fno_ov[inc_fno_ov["symbol"].isin(syms_daily)].copy()
            inc_daily = bs._compute_daily_rows_for_derivs(inc_daily_in, vix_map, rules)
            d_cols = [c for c in d_ov.columns if c not in ("trade_date", "symbol")]
            daily_cmp = _diff_frames_by_key(d_ov, inc_daily, key_cols=["trade_date", "symbol"], compare_cols=d_cols)
            daily_cmp["overlap_dates"] = int(d_ov["trade_date"].nunique())
        else:
            daily_cmp = {"exact_match": True, "overlap_dates": 0}
    else:
        daily_cmp = {"exact_match": True, "overlap_dates": 0}

    has_revisions = not (
        ohlc_comp["NIFTY"]["exact_match"]
        and ohlc_comp["BANKNIFTY"]["exact_match"]
        and vix_cmp["exact_match"]
        and fno_cmp["exact_match"]
        and daily_cmp["exact_match"]
    )
    return {
        "has_revisions": has_revisions,
        "ohlc": ohlc_comp,
        "vix": vix_cmp,
        "fno": fno_cmp,
        "daily_index": daily_cmp,
    }


def check_calendar_gaps(
    fno_df: pd.DataFrame,
    ext_nifty: pd.DataFrame,
    ext_banknifty: pd.DataFrame,
    ext_vix: pd.DataFrame,
    rules: dict,
    extra_holidays: Optional[set[str]] = None,
) -> list[str]:
    """Detect missing weekdays (not known holidays/special sessions) or cross-series mismatches."""
    ohlc = pd.read_parquet(rules["paths"]["index_ohlc_vix_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    store_n_dates = {pd.Timestamp(d).strftime("%Y-%m-%d") for d in ohlc[ohlc["symbol"] == "NIFTY"]["trade_date"]}
    store_last = pd.Timestamp(ohlc["trade_date"].max())
    holidays = set(KNOWN_NSE_HOLIDAYS) | set(extra_holidays or set())

    gaps: list[str] = []
    series_map = {
        "NIFTY": {pd.Timestamp(d).strftime("%Y-%m-%d") for d in ext_nifty["trade_date"]},
        "BANKNIFTY": {pd.Timestamp(d).strftime("%Y-%m-%d") for d in ext_banknifty["trade_date"]},
        "VIX": {pd.Timestamp(d).strftime("%Y-%m-%d") for d in ext_vix["trade_date"]},
        "FNO": {pd.Timestamp(d).strftime("%Y-%m-%d") for d in fno_df["trade_date"]},
    }

    for name, obs in series_map.items():
        if not obs:
            continue
        s_min = pd.Timestamp(min(obs))
        s_max = pd.Timestamp(max(obs))
        # Check every date in [s_min, min(s_max, store_last)] that IS a known store trading day
        for d_str in sorted(store_n_dates):
            dt = pd.Timestamp(d_str)
            if s_min <= dt <= min(s_max, store_last):
                # Do not flag known historical F&O gaps already audited in BUILD_REPORT
                if name == "FNO" and d_str in ("2019-07-29", "2022-11-14"):
                    continue
                if d_str not in obs:
                    gaps.append(f"{name}: missing store trading day {d_str} inside incoming range [{s_min.strftime('%Y-%m-%d')}, {s_max.strftime('%Y-%m-%d')}]")

        # Check weekdays strictly after store_last up to s_max
        if s_max > store_last:
            start_new = store_last + pd.Timedelta(days=1)
            for wd in pd.bdate_range(start_new, s_max):
                w_str = wd.strftime("%Y-%m-%d")
                if w_str not in holidays and w_str not in obs:
                    gaps.append(f"{name}: missing weekday {w_str} (not a known NSE holiday)")

    # Cross-series consistency for dates strictly after store_last (or in F&O window)
    new_n = {d for d in series_map["NIFTY"] if pd.Timestamp(d) > store_last}
    for d in sorted(new_n):
        for other in ("BANKNIFTY", "VIX", "FNO"):
            if d not in series_map[other]:
                gaps.append(f"Cross-series gap on {d}: present in NIFTY but missing from {other}")
    return sorted(set(gaps))


def _filter_raw_fno_csv(src: Path, dst: Path, keep_dates: set[pd.Timestamp], date_fmt: str) -> int:
    kept = 0
    keep_strs = {pd.Timestamp(d).strftime("%Y-%m-%d") for d in keep_dates}
    with src.open("r", encoding="utf-8-sig", errors="replace", newline="") as fin, dst.open(
        "w", encoding="utf-8", newline=""
    ) as fout:
        reader = csv.reader(fin)
        writer = csv.writer(fout)
        hdr = next(reader)
        writer.writerow(hdr)
        ts_idx = [c.strip() for c in hdr].index("TIMESTAMP")
        for row in reader:
            if not row or len(row) <= ts_idx:
                continue
            d_raw = row[ts_idx].strip()
            d_dt = pd.to_datetime(d_raw, format=date_fmt)
            if d_dt.strftime("%Y-%m-%d") in keep_strs:
                writer.writerow(row)
                kept += 1
    return kept


def ingest_incoming(
    folder: Path | str = DEFAULT_INCOMING_DIR,
    *,
    allow_revisions: bool = False,
    dry_run: bool = False,
    write_report: bool = True,
    reports_dir: Path | str | None = None,
    cleaning_rules_path: Path | str = bs.DEFAULT_RULES_PATH,
    research_cfg_path: Path | str = DEFAULT_RESEARCH_CFG,
    step_a_daily_path: Path | str | None = None,
    calibration_path: Path | str = DEFAULT_CALIBRATION_PATH,
    models_path: Path | str = DEFAULT_MODELS_PATH,
    log_path: Path | str = DEFAULT_LOG_PATH,
) -> dict:
    """Detect, validate, overlap-compare, gap-check, and idempotently ingest new incoming dates."""
    rules = bs.load_rules(cleaning_rules_path)
    ohlc_path = Path(rules["paths"]["index_ohlc_vix_path"])
    derivs_dir = Path(rules["paths"]["index_derivs_dir"])

    files = detect_incoming_files(folder)
    ext_fmt = rules["loader"]["external_date_format"]
    invalid_vix_dates = rules["vix_cleaning"]["invalid_ohlc_dates"]

    ext_nifty = _validate_and_load_index(files["nifty"], "NIFTY", ext_fmt)
    ext_banknifty = _validate_and_load_index(files["banknifty"], "BANKNIFTY", ext_fmt)
    ext_vix = _validate_and_load_vix(files["vix"], ext_fmt, invalid_vix_dates)
    fno_df = _validate_and_clean_fno(files["fno"], ext_nifty, ext_banknifty, rules)

    comp = compare_overlapping_against_store(fno_df, ext_nifty, ext_banknifty, ext_vix, rules)
    gaps = check_calendar_gaps(fno_df, ext_nifty, ext_banknifty, ext_vix, rules)

    # Determine store's last dates per table
    store_ohlc = pd.read_parquet(ohlc_path)
    store_ohlc["trade_date"] = pd.to_datetime(store_ohlc["trade_date"])
    last_ohlc_dt = pd.Timestamp(store_ohlc["trade_date"].max())

    con = duckdb.connect()
    derivs_glob = str(derivs_dir / "year=*" / "*.parquet").replace("\\", "/")
    last_fno_dt = pd.Timestamp(con.execute(f"SELECT MAX(trade_date) FROM read_parquet('{derivs_glob}', hive_partitioning=true)").fetchone()[0])
    con.close()

    if comp["has_revisions"] and not allow_revisions:
        return {
            "status": "revision_detected",
            "files": {k: str(v) for k, v in files.items()},
            "overlap_comparison": comp,
            "calendar_gaps": gaps,
            "new_dates": [],
            "effective_n": float(len(store_ohlc)),
            "fit_date": last_ohlc_dt.strftime("%Y-%m-%d"),
            "model": "M4a_har_vix",
            "note": FIXED_NOTE,
        }

    new_fno_dates = {pd.Timestamp(d) for d in fno_df["trade_date"] if pd.Timestamp(d) > last_fno_dt}
    rev_fno_dates: set[pd.Timestamp] = set()
    if allow_revisions:
        if not comp["fno"]["exact_match"]:
            rev_fno_dates |= {pd.Timestamp(d) for d in fno_df["trade_date"] if pd.Timestamp(d) <= last_fno_dt}
        if (not comp["ohlc"]["NIFTY"]["exact_match"]) or (not comp["ohlc"]["BANKNIFTY"]["exact_match"]):
            rev_fno_dates |= (
                set(ext_nifty.loc[ext_nifty["trade_date"] <= last_fno_dt, "trade_date"])
                & set(fno_df["trade_date"])
            )

    keep_fno_dates = new_fno_dates | rev_fno_dates
    new_nifty = ext_nifty[ext_nifty["trade_date"] > last_ohlc_dt]
    new_bn = ext_banknifty[ext_banknifty["trade_date"] > last_ohlc_dt]
    new_vix = ext_vix[ext_vix["trade_date"] > last_ohlc_dt]

    if allow_revisions:
        if not comp["ohlc"]["NIFTY"]["exact_match"]:
            new_nifty = ext_nifty
        if not comp["ohlc"]["BANKNIFTY"]["exact_match"]:
            new_bn = ext_banknifty
        if not comp["vix"]["exact_match"]:
            new_vix = ext_vix

    if not keep_fno_dates and new_nifty.empty and new_bn.empty and new_vix.empty:
        return {
            "status": "nothing_new",
            "files": {k: str(v) for k, v in files.items()},
            "overlap_comparison": comp,
            "calendar_gaps": gaps,
            "new_dates": [],
            "effective_n": float(len(store_ohlc)),
            "fit_date": last_ohlc_dt.strftime("%Y-%m-%d"),
            "model": "M4a_har_vix",
            "note": FIXED_NOTE,
        }

    new_date_strs = sorted(
        {
            pd.Timestamp(d).strftime("%Y-%m-%d")
            for d in (new_fno_dates | set(new_nifty["trade_date"]) | set(new_bn["trade_date"]))
        }
    )
    if dry_run:
        return {
            "status": "dry_run_ok",
            "files": {k: str(v) for k, v in files.items()},
            "overlap_comparison": comp,
            "calendar_gaps": gaps,
            "new_dates": new_date_strs,
            "effective_n": float(len(store_ohlc)),
            "fit_date": last_ohlc_dt.strftime("%Y-%m-%d"),
            "model": "M4a_har_vix",
            "note": FIXED_NOTE,
        }

    with tempfile.TemporaryDirectory() as tmpdir:
        filtered_fno = Path(tmpdir) / files["fno"].name
        _filter_raw_fno_csv(files["fno"], filtered_fno, keep_fno_dates, rules["loader"]["raw_date_format"])
        update_res = run_daily_update(
            filtered_fno,
            nifty_index_rows=new_nifty if not new_nifty.empty else None,
            banknifty_index_rows=new_bn if not new_bn.empty else None,
            vix_rows=new_vix if not new_vix.empty else None,
            cleaning_rules_path=cleaning_rules_path,
            research_cfg_path=research_cfg_path,
            step_a_daily_path=step_a_daily_path,
            calibration_path=calibration_path,
            models_path=models_path,
            log_path=log_path,
        )

    written_reports = []
    if write_report and new_date_strs:
        rep_dir = Path(reports_dir or (DEFAULT_INCOMING_DIR / "reports"))
        rep_dir.mkdir(parents=True, exist_ok=True)
        sa_path = step_a_daily_path or DEFAULT_DAILY_FEATURES_PATH
        for d_str in new_date_strs:
            r_n = generate_symbol_report(
                "NIFTY",
                date=d_str,
                ohlc_path=ohlc_path,
                daily_path=sa_path,
                cfg_path=research_cfg_path,
                calibration_path=calibration_path,
                models_path=models_path,
            )
            r_b = generate_symbol_report(
                "BANKNIFTY",
                date=d_str,
                ohlc_path=ohlc_path,
                daily_path=sa_path,
                cfg_path=research_cfg_path,
                calibration_path=calibration_path,
                models_path=models_path,
            )
            header = [
                f"INGEST REPORT FOR {d_str}",
                f"Revisions allowed: {allow_revisions} | Overlap match: {not comp['has_revisions']} | Gaps: {len(gaps)}",
                f"Score log result: {update_res['score_result']}",
                "",
            ]
            out_file = rep_dir / f"{d_str}.txt"
            out_file.write_text("\n".join(header) + r_n["text"] + "\n\n" + r_b["text"] + "\n", encoding="utf-8")
            written_reports.append(str(out_file))

    return {
        "status": "ingested",
        "files": {k: str(v) for k, v in files.items()},
        "overlap_comparison": comp,
        "calendar_gaps": gaps,
        "new_dates": new_date_strs,
        "daily_update": update_res,
        "report_paths": written_reports,
        "effective_n": update_res["effective_n"],
        "fit_date": update_res["fit_date"],
        "model": update_res["model"],
        "note": FIXED_NOTE,
    }


def run_validation_gate(
    *,
    orig_store_dir: Path | str = Path(r"D:\fno\store"),
    dec_fno_csv: Path | str = Path(r"D:\fno\RAW DATA\FNO_2026\FNO_2026_DECEMBER.csv"),
    nifty_csv: Path | str = Path(r"D:\fno\external\Historical Index Data\NIFTY 50-14-12-2025-to-14-12-2026.csv"),
    banknifty_csv: Path | str = Path(r"D:\fno\external\Historical Index Data\NIFTY BANK-14-12-2025-to-14-12-2026.csv"),
    vix_csv: Path | str = Path(r"D:\fno\external\Historical Data - India VIX\hist_india_vix_-14-12-2025-to-14-12-2026.csv"),
) -> dict:
    """Self-contained validation gate on temp copy of store reproducing 2026-12-11 identically."""
    orig_store = Path(orig_store_dir)
    rules = bs.load_rules()
    raw_fmt = rules["loader"]["raw_date_format"]
    ext_fmt = rules["loader"]["external_date_format"]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        tmp_store = tmp / "store"
        (tmp_store / "index_derivs" / "year=2026").mkdir(parents=True)
        shutil.copy2(orig_store / "index_ohlc_vix.parquet", tmp_store / "index_ohlc_vix.parquet")
        shutil.copy2(orig_store / "daily_index.parquet", tmp_store / "daily_index.parquet")

        # Roll back temp store to <= 2026-12-09 so (a) ingests 2026-12-10 and (b) ingests 2026-12-11 cleanly
        con = duckdb.connect()
        p_orig = str(orig_store / "index_derivs" / "year=2026" / "part-0.parquet").replace("\\", "/")
        p_tmp26 = tmp_store / "index_derivs" / "year=2026" / "part-0.parquet"
        tbl_cut = con.sql(f"SELECT * FROM read_parquet('{p_orig}', hive_partitioning=false) WHERE trade_date <= DATE '2026-12-09'").to_arrow_table()
        con.close()
        bs._atomic_write_parquet(tbl_cut, p_tmp26, compression="zstd")

        ohlc_all = pd.read_parquet(tmp_store / "index_ohlc_vix.parquet")
        ohlc_all["trade_date"] = pd.to_datetime(ohlc_all["trade_date"])
        ohlc_cut = ohlc_all[ohlc_all["trade_date"] <= pd.Timestamp("2026-12-09")].reset_index(drop=True)
        tbl_oh = pa.Table.from_pandas(ohlc_cut, preserve_index=False)
        idx = tbl_oh.schema.get_field_index("trade_date")
        tbl_oh = tbl_oh.set_column(idx, "trade_date", tbl_oh.column(idx).cast(pa.date32()))
        bs._atomic_write_parquet(tbl_oh, tmp_store / "index_ohlc_vix.parquet", compression="zstd")

        daily_all = pd.read_parquet(tmp_store / "daily_index.parquet")
        daily_all["trade_date"] = pd.to_datetime(daily_all["trade_date"])
        daily_all["near_expiry_date"] = pd.to_datetime(daily_all["near_expiry_date"])
        daily_cut = daily_all[daily_all["trade_date"] <= pd.Timestamp("2026-12-09")].reset_index(drop=True)
        bs._atomic_write_parquet(bs._df_to_daily_arrow(daily_cut), tmp_store / "daily_index.parquet", compression="zstd")

        sa_p = tmp / "daily_step_a.parquet"
        sa_all = pd.read_parquet(DEFAULT_DAILY_FEATURES_PATH)
        sa_all["trade_date"] = pd.to_datetime(sa_all["trade_date"])
        sa_all[sa_all["trade_date"] <= pd.Timestamp("2026-12-09")].to_parquet(sa_p, index=False)

        cal_p = tmp / "calibration.json"
        mod_p = tmp / "models.json"
        log_p = tmp / "prediction_log.csv"
        shutil.copy2(DEFAULT_CALIBRATION_PATH, cal_p)
        shutil.copy2(DEFAULT_MODELS_PATH, mod_p)
        shutil.copy2(DEFAULT_LOG_PATH, log_p)

        # Stage temp rules pointing solely inside tmp_store (never writing to real store/research)
        t_rules = yaml.safe_load(yaml.safe_dump(rules))
        t_rules["paths"]["store_dir"] = str(tmp_store)
        t_rules["paths"]["index_derivs_dir"] = str(tmp_store / "index_derivs")
        t_rules["paths"]["index_ohlc_vix_path"] = str(tmp_store / "index_ohlc_vix.parquet")
        t_rules["paths"]["daily_index_path"] = str(tmp_store / "daily_index.parquet")
        t_rules["paths"]["build_report_path"] = str(tmp_store / "BUILD_REPORT.md")
        rules_p = tmp / "cleaning_rules.yaml"
        rules_p.write_text(yaml.safe_dump(t_rules), encoding="utf-8")

        # (a) Build truncated <= 2026-12-10 incoming folder and ingest
        inc_a = tmp / "inc_trunc"
        inc_a.mkdir()
        keep_10 = set(pd.bdate_range("2026-12-01", "2026-12-10"))
        _filter_raw_fno_csv(Path(dec_fno_csv), inc_a / Path(dec_fno_csv).name, keep_10, raw_fmt)

        for src_p in (Path(nifty_csv), Path(banknifty_csv), Path(vix_csv)):
            df_s = pd.read_csv(src_p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
            d_col = [c for c in df_s.columns if c.strip() == "Date"][0]
            mask = pd.to_datetime(df_s[d_col].str.strip(), format=ext_fmt) <= pd.Timestamp("2026-12-10")
            df_s.loc[mask].to_csv(inc_a / src_p.name, index=False, encoding="utf-8-sig")

        res_a = ingest_incoming(
            inc_a, write_report=False, cleaning_rules_path=rules_p,
            step_a_daily_path=sa_p, calibration_path=cal_p, models_path=mod_p, log_path=log_p,
        )

        # (b) Stage full December files and ingest 2026-12-11
        inc_b = tmp / "inc_full"
        inc_b.mkdir()
        for src_p in (Path(dec_fno_csv), Path(nifty_csv), Path(banknifty_csv), Path(vix_csv)):
            shutil.copy2(src_p, inc_b / src_p.name)

        res_b = ingest_incoming(
            inc_b, write_report=True, reports_dir=tmp / "reports", cleaning_rules_path=rules_p,
            step_a_daily_path=sa_p, calibration_path=cal_p, models_path=mod_p, log_path=log_p,
        )

        # (c) Compare resulting 2026-12-11 rows across all 3 tables against original store!
        con = duckdb.connect()
        s_fno_11 = con.execute(f"SELECT * FROM read_parquet('{p_orig}', hive_partitioning=false) WHERE trade_date = DATE '2026-12-11'").fetchdf()
        t_fno_11 = con.execute(f"SELECT * FROM read_parquet('{str(p_tmp26).replace(chr(92), '/')}', hive_partitioning=false) WHERE trade_date = DATE '2026-12-11'").fetchdf()
        con.close()
        fno_cmp = _diff_frames_by_key(
            s_fno_11, t_fno_11,
            key_cols=["trade_date", "symbol", "instrument", "expiry_date", "strike_price", "option_type"],
            compare_cols=[c for c in s_fno_11.columns if c not in ("trade_date", "symbol", "instrument", "expiry_date", "strike_price", "option_type")],
        )

        s_daily_11 = pd.read_parquet(orig_store / "daily_index.parquet")
        t_daily_11 = pd.read_parquet(tmp_store / "daily_index.parquet")
        s_daily_11["trade_date"] = pd.to_datetime(s_daily_11["trade_date"])
        t_daily_11["trade_date"] = pd.to_datetime(t_daily_11["trade_date"])
        d_cols = [c for c in s_daily_11.columns if c not in ("trade_date", "symbol")]
        daily_cmp = _diff_frames_by_key(
            s_daily_11[s_daily_11["trade_date"] == pd.Timestamp("2026-12-11")],
            t_daily_11[t_daily_11["trade_date"] == pd.Timestamp("2026-12-11")],
            key_cols=["trade_date", "symbol"],
            compare_cols=d_cols,
        )

        s_ohlc_11 = pd.read_parquet(orig_store / "index_ohlc_vix.parquet")
        t_ohlc_11 = pd.read_parquet(tmp_store / "index_ohlc_vix.parquet")
        s_ohlc_11["trade_date"] = pd.to_datetime(s_ohlc_11["trade_date"])
        t_ohlc_11["trade_date"] = pd.to_datetime(t_ohlc_11["trade_date"])
        o_cols = [c for c in s_ohlc_11.columns if c not in ("trade_date", "symbol")]
        ohlc_cmp = _diff_frames_by_key(
            s_ohlc_11[s_ohlc_11["trade_date"] == pd.Timestamp("2026-12-11")],
            t_ohlc_11[t_ohlc_11["trade_date"] == pd.Timestamp("2026-12-11")],
            key_cols=["trade_date", "symbol"],
            compare_cols=o_cols,
        )

        # (d) Second ingest of full files -> must report nothing_new & zero row/count changes
        pre_fno_cnt = len(pd.read_parquet(p_tmp26))
        pre_daily_cnt = len(pd.read_parquet(tmp_store / "daily_index.parquet"))
        pre_ohlc_cnt = len(pd.read_parquet(tmp_store / "index_ohlc_vix.parquet"))
        pre_log_cnt = len(pd.read_csv(log_p))

        res_d = ingest_incoming(
            inc_b, write_report=False, cleaning_rules_path=rules_p,
            step_a_daily_path=sa_p, calibration_path=cal_p, models_path=mod_p, log_path=log_p,
        )

        post_fno_cnt = len(pd.read_parquet(p_tmp26))
        post_daily_cnt = len(pd.read_parquet(tmp_store / "daily_index.parquet"))
        post_ohlc_cnt = len(pd.read_parquet(tmp_store / "index_ohlc_vix.parquet"))
        post_log_cnt = len(pd.read_csv(log_p))

    passed = (
        res_a["status"] == "ingested"
        and res_b["status"] == "ingested"
        and fno_cmp["exact_match"]
        and daily_cmp["exact_match"]
        and ohlc_cmp["exact_match"]
        and res_d["status"] == "nothing_new"
        and (pre_fno_cnt == post_fno_cnt)
        and (pre_daily_cnt == post_daily_cnt)
        and (pre_ohlc_cnt == post_ohlc_cnt)
        and (pre_log_cnt == post_log_cnt)
    )
    return {
        "gate_passed": passed,
        "step_a": {"status": res_a["status"], "new_dates": res_a["new_dates"], "gaps": res_a["calendar_gaps"]},
        "step_b": {"status": res_b["status"], "new_dates": res_b["new_dates"], "gaps": res_b["calendar_gaps"]},
        "step_c_2026_12_11_comparison": {
            "index_derivs": fno_cmp,
            "daily_index": daily_cmp,
            "index_ohlc_vix": ohlc_cmp,
        },
        "step_d_second_ingest": {
            "status": res_d["status"],
            "has_revisions": res_d["overlap_comparison"]["has_revisions"],
            "fno_rows_unchanged": pre_fno_cnt == post_fno_cnt,
            "daily_rows_unchanged": pre_daily_cnt == post_daily_cnt,
            "ohlc_rows_unchanged": pre_ohlc_cnt == post_ohlc_cnt,
            "log_rows_unchanged": pre_log_cnt == post_log_cnt,
        },
        "effective_n": float(len(s_fno_11)),
        "fit_date": load_calibration(cal_p)["fit_date"],
        "model": "M4a_har_vix",
        "note": FIXED_NOTE,
    }


def main(argv: Optional[list[str]] = None) -> int:
    import json

    parser = argparse.ArgumentParser(description="Validate & ingest incoming NSE monthly F&O and index/VIX chunks.")
    parser.add_argument("--folder", default=str(DEFAULT_INCOMING_DIR), help="Incoming folder path")
    parser.add_argument("--allow-revisions", action="store_true", help="Allow overwriting revised overlapping dates")
    parser.add_argument("--dry-run", action="store_true", help="Validate & compare without modifying store")
    parser.add_argument("--gate", action="store_true", help="Run self-contained 2026-12-11 validation gate in temp store")
    parser.add_argument("--reports-dir", default=None, help="Override report output folder")
    parser.add_argument("--rules-path", default=None, help="Override cleaning_rules.yaml")
    parser.add_argument("--step-a-daily-path", default=None, help="Override daily_index_with_monthly_iv.parquet")
    parser.add_argument("--calibration-path", default=None, help="Override calibration.json")
    parser.add_argument("--models-path", default=None, help="Override models.json")
    parser.add_argument("--log-path", default=None, help="Override prediction_log.csv")
    parser.add_argument("--result-json", default=None, help="Optional JSON output path")
    args = parser.parse_args(argv)

    try:
        if args.gate:
            out = run_validation_gate()
            print(json.dumps(out, indent=2, default=str))
            return 0 if out["gate_passed"] else 1

        kwargs = {
            "allow_revisions": args.allow_revisions,
            "dry_run": args.dry_run,
        }
        if args.reports_dir:
            kwargs["reports_dir"] = args.reports_dir
        if args.rules_path:
            kwargs["cleaning_rules_path"] = args.rules_path
        if args.step_a_daily_path:
            kwargs["step_a_daily_path"] = args.step_a_daily_path
        if args.calibration_path:
            kwargs["calibration_path"] = args.calibration_path
        if args.models_path:
            kwargs["models_path"] = args.models_path
        if args.log_path:
            kwargs["log_path"] = args.log_path

        res = ingest_incoming(args.folder, **kwargs)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.result_json:
        Path(args.result_json).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")

    if res["status"] == "nothing_new":
        print("STATUS: nothing new (all dates already in store with zero overlap differences)")
    elif res["status"] == "revision_detected":
        print("STATUS: revision_detected (overlapping dates differ; re-run with --allow-revisions to overwrite)", file=sys.stderr)
    else:
        print(f"STATUS: {res['status']} | new_dates={res['new_dates']}")

    if res["calendar_gaps"]:
        print(f"CALENDAR GAPS DETECTED ({len(res['calendar_gaps'])}): {res['calendar_gaps']}", file=sys.stderr)

    print(json.dumps(res, indent=2, default=str))
    if res["status"] == "revision_detected":
        return 2
    if res["calendar_gaps"]:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
