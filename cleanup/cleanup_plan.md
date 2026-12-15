# Workspace Cleanup Plan (Step 1)

- **Total Audited Baseline (`D:\fno\`, excluding `cleanup\` created in Step 0):** `670` files, `4,752,960,348` bytes (`4.427` GiB)
- **KEEP:** `507` files, `4,735,275,897` bytes (`4.410` GiB)
- **ARCHIVE (Move to `D:\fno\_archive\`):** `144` files, `17,044,971` bytes (`16.26` MiB)
- **DELETE (Regenerable Caches):** `19` files, `639,480` bytes (`624.49` KiB)

## 1. Tier Summary by Top-Level Folder

| Folder | Tier | Files | Size (Bytes) | Human Size | Action |
|:---|---:|---:|---:|---:|:---|
| `Cash Segment (Equities)/` | **ARCHIVE** | 23 | 11,061 | 10.80 KiB | Move to `D:\fno\_archive\` (+ SHA-256 verify) |
| `Equity Derivatives/` | **ARCHIVE** | 4 | 32,110 | 31.36 KiB | Move to `D:\fno\_archive\` (+ SHA-256 verify) |
| `Indices & Benchmarks Analysis/` | **ARCHIVE** | 2 | 9,742 | 9.51 KiB | Move to `D:\fno\_archive\` (+ SHA-256 verify) |
| `Indices & Benchmarks Analysis/` | **KEEP** | 1 | 4,273 | 4.17 KiB | Keep untouched |
| `RAW DATA/` | **KEEP** | 324 | 4,065,687,125 | 3.786 GiB | Keep untouched |
| `analysis/` | **ARCHIVE** | 69 | 1,216,836 | 1.16 MiB | Move to `D:\fno\_archive\` (+ SHA-256 verify) |
| `analysis/` | **KEEP** | 3 | 73,477 | 71.75 KiB | Keep untouched |
| `code/` | **DELETE** | 9 | 333,084 | 325.28 KiB | Delete cache |
| `code/` | **KEEP** | 18 | 1,971,036 | 1.88 MiB | Keep untouched |
| `external/` | **KEEP** | 61 | 908,986 | 887.68 KiB | Keep untouched |
| `incoming/` | **KEEP** | 1 | 2,692 | 2.63 KiB | Keep untouched |
| `phase3b/` | **KEEP** | 1 | 15,040 | 14.69 KiB | Keep untouched |
| `phase4/` | **KEEP** | 1 | 7,745 | 7.56 KiB | Keep untouched |
| `research/` | **ARCHIVE** | 46 | 15,775,222 | 15.04 MiB | Move to `D:\fno\_archive\` (+ SHA-256 verify) |
| `research/` | **DELETE** | 10 | 306,396 | 299.21 KiB | Delete cache |
| `research/` | **KEEP** | 67 | 486,744,070 | 464.20 MiB | Keep untouched |
| `store/` | **KEEP** | 30 | 179,861,453 | 171.53 MiB | Keep untouched |

Empty protected directories retained (`0` files, `0` B): `incoming/archive/`, `incoming/reports/`.

## 2. Reference Audit Evidence (Code, Tests, Scripts & Configs)

Before classifying any candidate as `ARCHIVE`, all `.py`, `.ps1`, `.yaml`, `.toml`, and `run_meta.json` files under `code\`, `research\`, and `incoming\` were searched for references to each candidate path and individual filename:

### Kept by Reference Override (`RULE: Anything referenced stays in KEEP`)

| Candidate Item | Size (Bytes) | Reference Evidence (`file:line`) | Final Verdict |
|:---|---:|:---|---:|
| `research/chronos2_weights/` (11 files incl. `.cache/`) | 477,942,127 | `research/config.yaml:L14` (`chronos_weights_dir`); `research/pipeline.py:L340,354` (`local_files_only=True`); `research/validate_chronos_and_m4_pre2016.py:L87`; runtime dependency of `research/tests/test_research.py:L136` (`HF_HUB_OFFLINE="1"`) | **KEEP** |
| `research/forecasts/*.parquet` (8 files) | 3,823,115 | `research/config.yaml:L10` (`forecasts_dir`); read as inputs in `research/evaluate.py:L3,92,105` and `research/make_report.py:L41,58,84`; written by `research/pipeline.py:L416,437` | **KEEP** |
| `research/phase2/data/part_c_vrp_panel.parquet` | 680,350 | Read directly as input in `research/phase2/make_report.py:L50` (`pd.read_parquet(DATA_DIR / "part_c_vrp_panel.parquet")`) | **KEEP** |
| `research/daily_index_with_monthly_iv.parquet` | 1,191,566 | `research/config.yaml:L7`; read in `test_research.py:L40,49`, `test_phase2.py:L46`, `test_marketlens_vol.py:L54,287`, `pipeline.py:L62`, `run_part_a.py:L45`, `run_part_b.py:L49`, `make_report.py:L162` | **KEEP** |
| `research/*.csv`, `run_meta.json`, `phase2/data/*.csv`, `phase3/data/*.csv` (15 files) | 557,390 | Read in `evaluate.py`, `make_report.py`, `phase2/make_report.py`, `phase3/make_report.py`; CSVs asserted in `test_phase2.py:L39-41` (`part_a_results.csv`, `part_b_summary.csv`, `part_c_vrp_stats.csv`) | **KEEP** |
| `Indices & Benchmarks Analysis/Daily Volatility of Major Indices (%)/NSE_dailyVolaitility_Monthly_2026-12-14.csv` | 4,273 | Read in `code/tests/test_store.py:L175`, `code/build_store.py:L866`, `code/cleaning_rules.yaml:L7`, `research/config.yaml:L8`, `research/step_a_diagnostics.py:L20` | **KEEP** |
| `code/marketlens_vol/backup_2026-12-14/` (2 files) | 104,539 | Read directly in `code/marketlens_vol/tests/test_marketlens_vol.py:L391-424` | **KEEP** |

### Confirmed Safe for `ARCHIVE` (`0` References as Read Inputs or Tests)

| Candidate Group | Files | Size (Bytes) | Reference Audit Finding | Action |
|:---|---:|---:|:---|:---|
| `Cash Segment (Equities)/` | 23 | 11,061 | **0 matches** in any `.py`, `.ps1`, `.yaml`, or `.toml` file | Move to `_archive/Cash Segment (Equities)/` |
| `Equity Derivatives/` | 4 | 32,110 | **0 matches** in any `.py`, `.ps1`, `.yaml`, or `.toml` file | Move to `_archive/Equity Derivatives/` |
| `Indices & Benchmarks Analysis/Key equity Indices-Price data/` | 2 | 9,742 | **0 matches** in any `.py`, `.ps1`, `.yaml`, or `.toml` file (100% blank exports) | Move to `_archive/Indices & Benchmarks Analysis/Key equity Indices-Price data/` |
| `analysis/intermediate/` | 69 | 1,216,836 | **0 matches** across all `code/`, `research/`, `incoming/` sources | Zip to `_archive/analysis_intermediate.zip` (verify), then move folder to `_archive/analysis/intermediate/` |
| `research/phase2/data/part_a_*.parquet` & `part_b_*.parquet` | 30 | 11,297,889 | Write-only outputs of `run_part_a.py:L229` & `run_part_b.py:L216`; **0 scripts/tests/configs read these 30 files** (`make_report.py` reads CSV summaries + `part_c_vrp_panel.parquet`) | Move individual `.parquet` files to `_archive/research/phase2/data/` |
| `research/phase3/data/ablation_*.parquet` | 16 | 4,477,333 | Write-only outputs of `run_ablation.py:L135`; **0 scripts/tests/configs read these 16 files** (`make_report.py` reads CSVs only) | Move individual `.parquet` files to `_archive/research/phase3/data/` |

### `DELETE` Tier Scope (`19` files, `639,480` bytes)

- `9` `__pycache__` folders (`18` `.pyc` files, `499,483` bytes) across `code/` and `research/`.
- `research/.mplconfig/` (`1` file `fontlist-v3.11.0.json`, `139,997` bytes).
- `.pytest_cache`: `0` directories found (`-p no:cacheprovider` kept workspace clean).
- `temp` / `tmp` files/folders: `0` found in `D:\fno\`.
- Excluded from `DELETE`: `research/chronos2_weights/.cache/` (`7` files, `1,296` bytes — HF Hub metadata for `KEEP` offline weights).

## 3. Complete Folder & File Listing With Sizes (`670` Files + Empty Protected Dirs)

### 3A. Protected Bulk Folder Rollups (`RAW DATA/`, `external/`, `store/` — All `KEEP`)

| Folder | Files | Size (Bytes) | Tier | Reason |
|:---|---:|---:|---:|:---|
| `RAW DATA/FNO_2000` | 12 | 52,297 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2001` | 12 | 3,607,901 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2002` | 12 | 11,166,740 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2003` | 12 | 19,514,365 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2004` | 12 | 21,380,099 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2005` | 12 | 27,259,150 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2006` | 12 | 30,415,643 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2007` | 12 | 41,198,845 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2008` | 12 | 43,175,781 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2009` | 12 | 47,830,734 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2010` | 12 | 58,440,688 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2011` | 12 | 66,889,526 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2012` | 12 | 73,679,573 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2013` | 12 | 86,914,515 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2014` | 12 | 104,181,479 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2015` | 12 | 118,644,644 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2016` | 12 | 127,379,567 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2017` | 12 | 156,119,677 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2018` | 12 | 183,215,134 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2019` | 12 | 192,940,198 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2020` | 12 | 203,761,284 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2021` | 12 | 287,793,569 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2022` | 12 | 358,100,719 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2023` | 12 | 387,349,727 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2024` | 12 | 446,229,049 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2025` | 12 | 477,144,707 | KEEP | Protected raw/external/store asset |
| `RAW DATA/FNO_2026` | 12 | 491,301,514 | KEEP | Protected raw/external/store asset |
| `external/Historical Data - India VIX` | 17 | 235,295 | KEEP | Protected raw/external/store asset |
| `external/Historical Index Data` | 44 | 673,691 | KEEP | Protected raw/external/store asset |
| `store/BUILD_REPORT.md` | 1 | 8,721 | KEEP | Protected raw/external/store asset |
| `store/daily_index.parquet` | 1 | 1,081,561 | KEEP | Protected raw/external/store asset |
| `store/index_derivs` | 27 | 178,026,780 | KEEP | Protected raw/external/store asset |
| `store/index_ohlc_vix.parquet` | 1 | 744,391 | KEEP | Protected raw/external/store asset |

### 3B. Every `ARCHIVE` and `DELETE` Item (`163` Files Exact List)

| Relative Path | Size (Bytes) | Tier | Reason / Evidence |
|:---|---:|---:|:---|
| `analysis/intermediate/calendar_by_year.csv` | 2,426 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/calendar_long_gaps.csv` | 448 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/chg_oi_consistency_by_era.csv` | 209 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/chg_oi_mismatch_breakdown.csv` | 188 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/cross_check_index_turnover_share.csv` | 36,346 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/cross_check_nifty_volatility.csv` | 12,109 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/cross_file_date_leaks.csv` | 72 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/daily_summary.csv` | 564,089 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/duplicate_files.csv` | 3,416 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/duplicate_keys_by_era.csv` | 82 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/expiry_settle_by_year_2019_2026.csv` | 660 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_calendar_coverage.csv` | 624 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_chunk_inventory.csv` | 5,410 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_column_stats.csv` | 1,237 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_duplicate_conflicts.csv` | 2 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_extra_days.csv` | 256 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_missing_fno_days.csv` | 148 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_top10_moves_banknifty.csv` | 753 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_top10_moves_nifty.csv` | 725 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_top10_moves_vix.csv` | 713 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_vs_fno_outliers_gt_0_5pct.csv` | 2 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/ext_vs_fno_underlying_by_year.csv` | 1,496 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/feasibility_spot_checks.csv` | 1,775 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/fno_file_profiles.csv` | 270,309 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/fno_format_patterns.csv` | 175 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/fno_instrument_codes.csv` | 830 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/fno_units_by_year_instrument.csv` | 6,633 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/fpi_dii_comparison.csv` | 33,871 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/futidx_underlying_outliers.csv` | 29,976 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/futidx_underlying_sanity.csv` | 642 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/futstk_underlying_sanity.csv` | 266 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/header_signatures.csv` | 1,503 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/hyp_a_examples.csv` | 1,929 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/hyp_a_expiry_settle_full_era.csv` | 554 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/hyp_a_expiry_settle_sample_months.csv` | 340 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/hyp_b_stale_close_full_era.csv` | 1,400 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/hyp_c_chain_holes_by_era.csv` | 1,226 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/hyp_d_expiry_weekday_by_era.csv` | 440 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_4_chain_holes_by_era.csv` | 1,655 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_dte_dist.csv` | 1,665 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_lot_size_history.csv` | 8,691 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_moneyness_dist.csv` | 2,124 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_opt_all_expiries.csv` | 85,643 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_opt_daily_continuity_by_year.csv` | 1,480 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_opt_expiries_by_year.csv` | 3,426 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_strike_spacing_by_year.csv` | 2,431 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_strikes_per_day_by_era.csv` | 876 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_symbols_coverage.csv` | 2,172 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_underlying_day_pattern.csv` | 262 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_underlying_health_by_year.csv` | 2,167 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/index_underlying_nulls_by_year.csv` | 2,955 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/inventory_all_files.csv` | 68,191 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/nifty_fallback_top10_moves.csv` | 561 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/null_market_lot_details.csv` | 931 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/null_market_lot_era4.csv` | 1,180 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/oi_not_mult_lot_summary.csv` | 1,047 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/portal_detailed_audit.csv` | 1,708 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/portal_files_audit.csv` | 14,891 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/quality_by_era.csv` | 1,540 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/sample_close_outside_lh.csv` | 1,847 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/sample_duplicate_keys.csv` | 4,261 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/sample_expiry_settle_other.csv` | 1,086 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/sample_ff_rows.csv` | 1,969 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/sample_oi_not_mult_lot_2026.csv` | 1,466 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/sample_qty_not_mult_lot.csv` | 1,738 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/special_and_anomalous_days.csv` | 13,864 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/storage_segment_counts.csv` | 480 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/underlying_vs_near_futures.csv` | 644 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `analysis/intermediate/unexplained_row_drops.csv` | 605 | **ARCHIVE** | Audit intermediate CSVs (0 code/test/script/config references); zip as analysis_intermediate.zip then archive folder |
| `Cash Segment (Equities)/AdvancesDeclines in Cash Segment/NSE_advanceDeclines_Monthly_2026-12-14.csv` | 4,171 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-13.csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (1).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (2).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (3).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (4).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (5).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (6).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (7).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (8).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14 (9).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE/NSE_dailyFiiDiiNse_annual_2026-12-14.csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (1).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (10).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (2).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (3).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (4).csv` | 314 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (5).csv` | 314 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (6).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (7).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (8).csv` | 314 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14 (9).csv` | 313 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `Cash Segment (Equities)/Daily FPI  DII Trading Activity - NSE + BSE + MSEI/NSE_dailyFiiDiiNseBseMsei_annual_2026-12-14.csv` | 314 | **ARCHIVE** | Unused portal equity/FPI-DII exports (0 code/test/script/config references) |
| `code/marketlens_vol/tests/__pycache__/test_marketlens_vol.cpython-312-pytest-9.1.1.pyc` | 81,203 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/marketlens_vol/__pycache__/__init__.cpython-312.pyc` | 1,846 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/marketlens_vol/__pycache__/calibrator.cpython-312.pyc` | 26,795 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/marketlens_vol/__pycache__/daily_update.cpython-312.pyc` | 28,525 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/marketlens_vol/__pycache__/forecaster.cpython-312.pyc` | 18,078 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/marketlens_vol/__pycache__/prediction_log.cpython-312.pyc` | 30,811 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/marketlens_vol/__pycache__/report.cpython-312.pyc` | 11,478 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/tests/__pycache__/test_store.cpython-312-pytest-9.1.1.pyc` | 64,194 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `code/__pycache__/build_store.cpython-312.pyc` | 70,154 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `Equity Derivatives/Category-wise Share of OI (%)/NSE_categoryWiseOi_Monthly_2026-12-14.csv` | 6,998 | **ARCHIVE** | Unused portal monthly derivatives summary CSVs (0 code/test/script/config references) |
| `Equity Derivatives/Category-wise Share of Turnover (%)/NSE_categoryWiseTurnover_Monthly_2026-12-14.csv` | 8,068 | **ARCHIVE** | Unused portal monthly derivatives summary CSVs (0 code/test/script/config references) |
| `Equity Derivatives/Instrument-wise Turnover in Index Derivatives (%)/NSE_indexDerivativesNse_Monthly_2026-12-14.csv` | 5,884 | **ARCHIVE** | Unused portal monthly derivatives summary CSVs (0 code/test/script/config references) |
| `Equity Derivatives/Settlement Statistics (Product-wise Settlement Data)/NSE_settlement_statistics_Monthly_2026-12-14.csv` | 11,160 | **ARCHIVE** | Unused portal monthly derivatives summary CSVs (0 code/test/script/config references) |
| `Indices & Benchmarks Analysis/Key equity Indices-Price data/NSE_keyequityindicespricedata_daily_2026-12-14 (1).csv` | 4,871 | **ARCHIVE** | Blank portal index price CSV exports (0 data rows; 0 code/test/script/config references) |
| `Indices & Benchmarks Analysis/Key equity Indices-Price data/NSE_keyequityindicespricedata_daily_2026-12-14.csv` | 4,871 | **ARCHIVE** | Blank portal index price CSV exports (0 data rows; 0 code/test/script/config references) |
| `research/.mplconfig/fontlist-v3.11.0.json` | 139,997 | **DELETE** | Regenerable Matplotlib font cache (`MPLCONFIGDIR`) |
| `research/phase2/data/part_a_baseline_vcc_interp_BANKNIFTY_h1.parquet` | 279,884 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_BANKNIFTY_h10.parquet` | 276,330 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_BANKNIFTY_h21.parquet` | 275,209 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_BANKNIFTY_h5.parquet` | 278,812 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_NIFTY_h1.parquet` | 279,171 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_NIFTY_h10.parquet` | 278,030 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_NIFTY_h21.parquet` | 276,640 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_baseline_vcc_interp_NIFTY_h5.parquet` | 278,764 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_BANKNIFTY_h1.parquet` | 279,454 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_BANKNIFTY_h10.parquet` | 275,445 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_BANKNIFTY_h21.parquet` | 274,939 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_BANKNIFTY_h5.parquet` | 277,571 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_NIFTY_h1.parquet` | 279,851 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_NIFTY_h10.parquet` | 277,283 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_NIFTY_h21.parquet` | 275,683 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_i_vocgk_NIFTY_h5.parquet` | 278,542 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_BANKNIFTY_h1.parquet` | 279,941 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_BANKNIFTY_h10.parquet` | 276,370 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_BANKNIFTY_h21.parquet` | 274,544 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_BANKNIFTY_h5.parquet` | 278,291 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_NIFTY_h1.parquet` | 279,128 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_NIFTY_h10.parquet` | 278,003 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_NIFTY_h21.parquet` | 276,597 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_a_robust_ii_iv_monthly_NIFTY_h5.parquet` | 278,912 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_b_calendar_365_BANKNIFTY_iv_30d_monthly.parquet` | 640,893 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_b_calendar_365_NIFTY_india_vix.parquet` | 698,756 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_b_calendar_365_NIFTY_iv_30d_monthly.parquet` | 985,448 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_b_trading_252_BANKNIFTY_iv_30d_monthly.parquet` | 638,419 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_b_trading_252_NIFTY_india_vix.parquet` | 683,858 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/data/part_b_trading_252_NIFTY_iv_30d_monthly.parquet` | 987,121 | **ARCHIVE** | Write-only Phase 2 Part A/B parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase2/tests/__pycache__/test_phase2.cpython-312-pytest-9.1.1.pyc` | 31,636 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/phase2/__pycache__/run_part_a.cpython-312.pyc` | 20,635 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/phase2/__pycache__/run_part_b.cpython-312.pyc` | 13,505 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/phase2/__pycache__/run_part_c.cpython-312.pyc` | 14,723 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/phase3/data/ablation_v_cc_BANKNIFTY_h1.parquet` | 280,247 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_BANKNIFTY_h10.parquet` | 280,310 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_BANKNIFTY_h21.parquet` | 279,009 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_BANKNIFTY_h5.parquet` | 280,980 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_NIFTY_h1.parquet` | 279,313 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_NIFTY_h10.parquet` | 279,694 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_NIFTY_h21.parquet` | 278,582 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_cc_NIFTY_h5.parquet` | 280,270 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_BANKNIFTY_h1.parquet` | 281,147 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_BANKNIFTY_h10.parquet` | 279,970 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_BANKNIFTY_h21.parquet` | 278,499 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_BANKNIFTY_h5.parquet` | 280,758 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_NIFTY_h1.parquet` | 280,409 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_NIFTY_h10.parquet` | 279,565 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_NIFTY_h21.parquet` | 278,399 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/data/ablation_v_oc_gk_NIFTY_h5.parquet` | 280,181 | **ARCHIVE** | Write-only Phase 3 ablation parquet intermediate (never read by scripts, tests, or configs) |
| `research/phase3/__pycache__/run_ablation.cpython-312.pyc` | 11,599 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/tests/__pycache__/test_research.cpython-312-pytest-9.1.1.pyc` | 19,040 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/__pycache__/evaluate.cpython-312.pyc` | 10,628 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/__pycache__/pipeline.cpython-312.pyc` | 29,914 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |
| `research/__pycache__/tune_pre2016.cpython-312.pyc` | 14,719 | **DELETE** | Regenerable Python bytecode cache (`__pycache__` / `*.pyc`) |

### 3C. Every Non-Bulk `KEEP` Item (`analysis/`, `code/`, `incoming/`, `Indices...`, `phase3b/`, `phase4/`, `research/` — `92` Files + `2` Empty Dirs)

| Relative Path | Size (Bytes) | Tier | Reason / Evidence |
|:---|---:|---:|:---|
| `incoming/archive/` (empty dir) | 0 | KEEP | Protected incoming archive root |
| `incoming/reports/` (empty dir) | 0 | KEEP | Protected incoming daily reports root |
| `analysis/external_validation.md` | 13,179 | KEEP | Core audit deliverable (`output.md`, `external_validation.md`, `schema_map.csv`) |
| `analysis/output.md` | 56,629 | KEEP | Core audit deliverable (`output.md`, `external_validation.md`, `schema_map.csv`) |
| `analysis/schema_map.csv` | 3,669 | KEEP | Core audit deliverable (`output.md`, `external_validation.md`, `schema_map.csv`) |
| `code/build_store.py` | 52,969 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/cleaning_rules.yaml` | 1,943 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/__init__.py` | 2,120 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/calibration.json` | 66,204 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/calibrator.py` | 20,015 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/daily_update.py` | 22,195 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/forecaster.py` | 15,080 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/incoming.py` | 44,214 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/models.json` | 355,584 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/prediction_log.py` | 24,976 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/pyproject.toml` | 606 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/report.py` | 8,718 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/backup_2026-12-14/models.json` | 98,242 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/backup_2026-12-14/prediction_log.csv` | 6,297 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/data/daily_index_with_monthly_iv.parquet` | 1,191,566 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/data/prediction_log.csv` | 10,136 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/marketlens_vol/tests/test_marketlens_vol.py` | 35,373 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `code/tests/test_store.py` | 14,798 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `incoming/run_daily.ps1` | 2,692 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `Indices & Benchmarks Analysis/Daily Volatility of Major Indices (%)/NSE_dailyVolaitility_Monthly_2026-12-14.csv` | 4,273 | KEEP | Referenced by code/tests/test_store.py, build_store.py, cleaning_rules.yaml, research/config.yaml, step_a_diagnostics.py |
| `phase3b/results.md` | 15,040 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `phase4/results.md` | 7,745 | KEEP | Protected raw, external, store, production code, incoming, or phase deliverable |
| `research/bench_chronos2.py` | 1,686 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/check_features_schema.py` | 2,133 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/config.yaml` | 3,051 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/daily_index_with_monthly_iv.parquet` | 1,191,566 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/dm_table.csv` | 92,215 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/evaluate.py` | 7,484 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/inspect_chronos2_source.py` | 437 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/make_report.py` | 25,649 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/pipeline.py` | 20,562 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/results.md` | 29,779 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/results_table.csv` | 222,893 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/run_meta.json` | 695 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/step_a_diagnostics.py` | 13,543 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/step_a_iv_comparison.csv` | 1,619 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/target_proxy_monthly_comparison.csv` | 19,769 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/tune_pre2016.py` | 9,335 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/validate_chronos_and_m4_pre2016.py` | 6,172 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/chronos2_weights/.gitattributes` | 1,519 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/README.md` | 7,773 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/config.json` | 1,067 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/model.safetensors` | 477,930,472 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/.gitignore` | 1 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/CACHEDIR.TAG` | 195 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/download/.gitattributes.metadata` | 104 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/download/README.md.metadata` | 104 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/download/config.json.metadata` | 104 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/download/model.safetensors.metadata` | 128 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/chronos2_weights/.cache/huggingface/trees/29ec3766d36d6f73f0696f85560a422f50e8498c.json` | 660 | KEEP | OVERRIDE RULE: Referenced in research/config.yaml:L14, pipeline.py:L340, validate_chronos_and_m4_pre2016.py:L87 & required offline by test_research.py:L136 |
| `research/forecasts/BANKNIFTY_h1.parquet` | 479,435 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/BANKNIFTY_h10.parquet` | 476,807 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/BANKNIFTY_h21.parquet` | 474,857 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/BANKNIFTY_h5.parquet` | 479,591 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/NIFTY_h1.parquet` | 478,559 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/NIFTY_h10.parquet` | 478,313 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/NIFTY_h21.parquet` | 476,155 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/forecasts/NIFTY_h5.parquet` | 479,398 | KEEP | OVERRIDE RULE: Configured in research/config.yaml:L10 and read by evaluate.py:L3,105 & make_report.py:L41,58,84 |
| `research/phase2/make_report.py` | 24,408 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/results.md` | 38,041 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/run_part_a.py` | 15,147 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/run_part_b.py` | 9,241 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/run_part_c.py` | 10,547 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_a_2020_h21.csv` | 2,837 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_a_dm.csv` | 37,857 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_a_results.csv` | 44,801 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_b_summary.csv` | 107,282 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_c_vrp_acf.csv` | 774 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_c_vrp_panel.parquet` | 680,350 | KEEP | Read directly by research/phase2/make_report.py:L50 (`pd.read_parquet`) |
| `research/phase2/data/part_c_vrp_rank_buckets.csv` | 3,593 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_c_vrp_stats.csv` | 8,251 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/data/part_c_vrp_walkforward.csv` | 422 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/plots/calibration_oos_and_basis.png` | 140,185 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/plots/coverage_vs_normal_by_regime.png` | 291,513 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/plots/part_a_robustness_qlike.png` | 135,038 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/plots/vrp_and_rank_buckets.png` | 139,205 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase2/tests/test_phase2.py` | 8,893 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/make_report.py` | 26,084 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/results.md` | 35,736 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/run_ablation.py` | 9,224 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/data/ablation_dm.csv` | 28,779 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/data/ablation_results.csv` | 27,843 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/plots/ablation_qlike.png` | 235,280 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/phase3/plots/calibration_sensitivity.png` | 58,228 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/plots/calibration_mz.png` | 162,825 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/plots/forecast_vs_realized_2020_2023.png` | 467,163 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/plots/qlike_by_year.png` | 485,532 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/plots/step_a_monthly_iv_vs_vix.png` | 88,789 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |
| `research/tests/test_research.py` | 6,372 | KEEP | Protected research config, script, report, plot, CSV summary, or Step A feature store |

### 3D. Every Individual Bulk `KEEP` File (`RAW DATA/`, `external/`, `store/` — `415` Files Exact List)

| Relative Path | Size (Bytes) | Tier |
|:---|---:|---:|
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2009-to-14-12-2010.csv` | 5,537 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2010-to-14-12-2011.csv` | 13,074 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2011-to-14-12-2012.csv` | 13,413 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2012-to-14-12-2013.csv` | 13,190 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2013-to-14-12-2014.csv` | 14,121 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2014-to-14-12-2015.csv` | 14,664 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2015-to-14-12-2016.csv` | 14,716 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2016-to-14-12-2017.csv` | 14,886 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2017-to-14-12-2018.csv` | 14,649 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2018-to-14-12-2019.csv` | 14,503 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2019-to-14-12-2020.csv` | 14,910 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2020-to-14-12-2021.csv` | 14,694 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2021-to-14-12-2022.csv` | 14,885 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2022-to-14-12-2023.csv` | 14,709 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2023-to-14-12-2024.csv` | 14,673 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2024-to-14-12-2025.csv` | 14,488 | KEEP |
| `external/Historical Data - India VIX/hist_india_vix_-14-12-2025-to-14-12-2026.csv` | 14,183 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2004-to-14-12-2005.csv` | 14,859 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2005-to-14-12-2006.csv` | 14,916 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2006-to-14-12-2007.csv` | 14,845 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2007-to-14-12-2008.csv` | 14,482 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2008-to-14-12-2009.csv` | 14,659 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2009-to-14-12-2010.csv` | 15,068 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2010-to-14-12-2011.csv` | 14,767 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2011-to-14-12-2012.csv` | 15,120 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2012-to-14-12-2013.csv` | 14,909 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2013-to-14-12-2014.csv` | 14,548 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2014-to-14-12-2015.csv` | 14,837 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2015-to-14-12-2016.csv` | 14,878 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2016-to-14-12-2017.csv` | 15,376 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2017-to-14-12-2018.csv` | 15,969 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2018-to-14-12-2019.csv` | 15,894 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2019-to-14-12-2020.csv` | 16,037 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2020-to-14-12-2021.csv` | 16,099 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2021-to-14-12-2022.csv` | 16,203 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2022-to-14-12-2023.csv` | 16,118 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2023-to-14-12-2024.csv` | 16,043 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2024-to-14-12-2025.csv` | 16,052 | KEEP |
| `external/Historical Index Data/NIFTY 50-14-12-2025-to-14-12-2026.csv` | 15,893 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2004-to-14-12-2005.csv` | 12,241 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2005-to-14-12-2006.csv` | 14,489 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2006-to-14-12-2007.csv` | 14,473 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2007-to-14-12-2008.csv` | 14,244 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2008-to-14-12-2009.csv` | 14,258 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2009-to-14-12-2010.csv` | 15,140 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2010-to-14-12-2011.csv` | 15,225 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2011-to-14-12-2012.csv` | 15,633 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2012-to-14-12-2013.csv` | 15,614 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2013-to-14-12-2014.csv` | 15,250 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2014-to-14-12-2015.csv` | 15,589 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2015-to-14-12-2016.csv` | 15,635 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2016-to-14-12-2017.csv` | 15,793 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2017-to-14-12-2018.csv` | 15,613 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2018-to-14-12-2019.csv` | 15,624 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2019-to-14-12-2020.csv` | 16,070 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2020-to-14-12-2021.csv` | 15,839 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2021-to-14-12-2022.csv` | 15,956 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2022-to-14-12-2023.csv` | 15,911 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2023-to-14-12-2024.csv` | 15,905 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2024-to-14-12-2025.csv` | 15,797 | KEEP |
| `external/Historical Index Data/NIFTY BANK-14-12-2025-to-14-12-2026.csv` | 15,820 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_APRIL.csv` | 0 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_AUGUST.csv` | 7,784 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_DECEMBER.csv` | 7,864 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_FEBRUARY.csv` | 0 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_JANUARY.csv` | 0 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_JULY.csv` | 7,874 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_JUNE.csv` | 5,483 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_MARCH.csv` | 0 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_MAY.csv` | 0 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_NOVEMBER.csv` | 8,589 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_OCTOBER.csv` | 7,541 | KEEP |
| `RAW DATA/FNO_2000/FNO_2000_SEPTEMBER.csv` | 7,162 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_APRIL.csv` | 7,616 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_AUGUST.csv` | 509,614 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_DECEMBER.csv` | 721,683 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_FEBRUARY.csv` | 8,324 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_JANUARY.csv` | 8,728 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_JULY.csv` | 314,382 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_JUNE.csv` | 63,161 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_MARCH.csv` | 8,298 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_MAY.csv` | 8,410 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_NOVEMBER.csv` | 746,639 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_OCTOBER.csv` | 609,466 | KEEP |
| `RAW DATA/FNO_2001/FNO_2001_SEPTEMBER.csv` | 601,580 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_APRIL.csv` | 814,109 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_AUGUST.csv` | 969,238 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_DECEMBER.csv` | 1,077,720 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_FEBRUARY.csv` | 865,325 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_JANUARY.csv` | 931,246 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_JULY.csv` | 1,042,537 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_JUNE.csv` | 893,795 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_MARCH.csv` | 789,861 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_MAY.csv` | 912,430 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_NOVEMBER.csv` | 949,180 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_OCTOBER.csv` | 979,147 | KEEP |
| `RAW DATA/FNO_2002/FNO_2002_SEPTEMBER.csv` | 942,152 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_APRIL.csv` | 1,236,392 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_AUGUST.csv` | 1,721,003 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_DECEMBER.csv` | 1,917,090 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_FEBRUARY.csv` | 1,154,923 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_JANUARY.csv` | 1,190,457 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_JULY.csv` | 1,906,539 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_JUNE.csv` | 1,584,757 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_MARCH.csv` | 1,249,864 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_MAY.csv` | 1,518,730 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_NOVEMBER.csv` | 1,732,851 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_OCTOBER.csv` | 2,266,655 | KEEP |
| `RAW DATA/FNO_2003/FNO_2003_SEPTEMBER.csv` | 2,035,104 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_APRIL.csv` | 1,640,649 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_AUGUST.csv` | 1,561,707 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_DECEMBER.csv` | 2,160,520 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_FEBRUARY.csv` | 1,772,620 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_JANUARY.csv` | 2,155,424 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_JULY.csv` | 1,609,475 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_JUNE.csv` | 1,570,618 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_MARCH.csv` | 2,187,898 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_MAY.csv` | 1,719,294 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_NOVEMBER.csv` | 1,590,007 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_OCTOBER.csv` | 1,575,837 | KEEP |
| `RAW DATA/FNO_2004/FNO_2004_SEPTEMBER.csv` | 1,836,050 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_APRIL.csv` | 1,705,403 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_AUGUST.csv` | 2,506,468 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_DECEMBER.csv` | 2,742,664 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_FEBRUARY.csv` | 1,836,562 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_JANUARY.csv` | 1,783,312 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_JULY.csv` | 2,395,548 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_JUNE.csv` | 2,488,580 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_MARCH.csv` | 2,243,723 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_MAY.csv` | 1,948,648 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_NOVEMBER.csv` | 2,394,532 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_OCTOBER.csv` | 2,515,690 | KEEP |
| `RAW DATA/FNO_2005/FNO_2005_SEPTEMBER.csv` | 2,698,020 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_APRIL.csv` | 2,387,750 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_AUGUST.csv` | 2,454,303 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_DECEMBER.csv` | 2,555,618 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_FEBRUARY.csv` | 2,467,290 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_JANUARY.csv` | 2,483,771 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_JULY.csv` | 2,025,921 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_JUNE.csv` | 2,324,586 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_MARCH.csv` | 3,198,293 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_MAY.csv` | 2,665,560 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_NOVEMBER.csv` | 2,879,193 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_OCTOBER.csv` | 2,387,763 | KEEP |
| `RAW DATA/FNO_2006/FNO_2006_SEPTEMBER.csv` | 2,585,595 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_APRIL.csv` | 2,767,970 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_AUGUST.csv` | 3,853,615 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_DECEMBER.csv` | 3,464,473 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_FEBRUARY.csv` | 2,731,500 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_JANUARY.csv` | 2,799,830 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_JULY.csv` | 3,671,664 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_JUNE.csv` | 3,275,250 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_MARCH.csv` | 3,214,609 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_MAY.csv` | 3,272,762 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_NOVEMBER.csv` | 4,136,204 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_OCTOBER.csv` | 4,217,530 | KEEP |
| `RAW DATA/FNO_2007/FNO_2007_SEPTEMBER.csv` | 3,793,438 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_APRIL.csv` | 3,012,114 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_AUGUST.csv` | 3,697,118 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_DECEMBER.csv` | 3,680,206 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_FEBRUARY.csv` | 3,209,513 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_JANUARY.csv` | 4,228,219 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_JULY.csv` | 4,159,414 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_JUNE.csv` | 3,569,685 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_MARCH.csv` | 2,868,241 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_MAY.csv` | 3,412,135 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_NOVEMBER.csv` | 3,298,884 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_OCTOBER.csv` | 3,977,213 | KEEP |
| `RAW DATA/FNO_2008/FNO_2008_SEPTEMBER.csv` | 4,063,039 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_APRIL.csv` | 3,199,529 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_AUGUST.csv` | 4,301,900 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_DECEMBER.csv` | 4,496,385 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_FEBRUARY.csv` | 3,274,174 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_JANUARY.csv` | 3,804,587 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_JULY.csv` | 4,805,925 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_JUNE.csv` | 4,163,280 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_MARCH.csv` | 3,682,924 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_MAY.csv` | 3,519,013 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_NOVEMBER.csv` | 4,329,505 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_OCTOBER.csv` | 4,174,565 | KEEP |
| `RAW DATA/FNO_2009/FNO_2009_SEPTEMBER.csv` | 4,078,947 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_APRIL.csv` | 4,125,664 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_AUGUST.csv` | 5,174,284 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_DECEMBER.csv` | 5,843,603 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_FEBRUARY.csv` | 4,298,240 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_JANUARY.csv` | 4,238,118 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_JULY.csv` | 4,894,330 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_JUNE.csv` | 4,585,395 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_MARCH.csv` | 4,444,876 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_MAY.csv` | 4,485,669 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_NOVEMBER.csv` | 5,378,106 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_OCTOBER.csv` | 5,453,753 | KEEP |
| `RAW DATA/FNO_2010/FNO_2010_SEPTEMBER.csv` | 5,518,650 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_APRIL.csv` | 4,699,224 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_AUGUST.csv` | 6,016,560 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_DECEMBER.csv` | 6,031,904 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_FEBRUARY.csv` | 5,497,790 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_JANUARY.csv` | 5,505,677 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_JULY.csv` | 5,497,542 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_JUNE.csv` | 5,703,937 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_MARCH.csv` | 5,740,392 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_MAY.csv` | 5,542,281 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_NOVEMBER.csv` | 5,717,095 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_OCTOBER.csv` | 5,028,021 | KEEP |
| `RAW DATA/FNO_2011/FNO_2011_SEPTEMBER.csv` | 5,909,103 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_APRIL.csv` | 5,298,460 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_AUGUST.csv` | 6,156,241 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_DECEMBER.csv` | 5,964,308 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_FEBRUARY.csv` | 6,465,562 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_JANUARY.csv` | 6,228,355 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_JULY.csv` | 6,198,959 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_JUNE.csv` | 6,123,962 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_MARCH.csv` | 6,570,562 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_MAY.csv` | 6,335,058 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_NOVEMBER.csv` | 5,783,881 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_OCTOBER.csv` | 6,308,594 | KEEP |
| `RAW DATA/FNO_2012/FNO_2012_SEPTEMBER.csv` | 6,245,631 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_APRIL.csv` | 6,863,579 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_AUGUST.csv` | 8,426,286 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_DECEMBER.csv` | 6,738,268 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_FEBRUARY.csv` | 6,118,092 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_JANUARY.csv` | 7,067,384 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_JULY.csv` | 8,522,439 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_JUNE.csv` | 7,302,142 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_MARCH.csv` | 5,829,235 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_MAY.csv` | 8,384,771 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_NOVEMBER.csv` | 6,691,588 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_OCTOBER.csv` | 7,441,006 | KEEP |
| `RAW DATA/FNO_2013/FNO_2013_SEPTEMBER.csv` | 7,529,725 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_APRIL.csv` | 7,644,849 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_AUGUST.csv` | 8,378,858 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_DECEMBER.csv` | 9,986,502 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_FEBRUARY.csv` | 6,818,419 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_JANUARY.csv` | 8,340,879 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_JULY.csv` | 10,244,772 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_JUNE.csv` | 9,953,638 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_MARCH.csv` | 8,278,890 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_MAY.csv` | 10,103,361 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_NOVEMBER.csv` | 8,238,058 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_OCTOBER.csv` | 7,593,019 | KEEP |
| `RAW DATA/FNO_2014/FNO_2014_SEPTEMBER.csv` | 8,600,234 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_APRIL.csv` | 9,481,085 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_AUGUST.csv` | 11,518,099 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_DECEMBER.csv` | 9,070,909 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_FEBRUARY.csv` | 10,043,979 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_JANUARY.csv` | 9,915,879 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_JULY.csv` | 11,290,546 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_JUNE.csv` | 10,071,541 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_MARCH.csv` | 9,670,200 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_MAY.csv` | 9,470,949 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_NOVEMBER.csv` | 8,207,817 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_OCTOBER.csv` | 9,609,717 | KEEP |
| `RAW DATA/FNO_2015/FNO_2015_SEPTEMBER.csv` | 10,293,923 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_APRIL.csv` | 8,422,027 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_AUGUST.csv` | 11,793,007 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_DECEMBER.csv` | 11,211,904 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_FEBRUARY.csv` | 10,881,096 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_JANUARY.csv` | 9,962,329 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_JULY.csv` | 10,486,402 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_JUNE.csv` | 10,476,637 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_MARCH.csv` | 9,819,375 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_MAY.csv` | 10,479,682 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_NOVEMBER.csv` | 12,471,815 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_OCTOBER.csv` | 10,300,695 | KEEP |
| `RAW DATA/FNO_2016/FNO_2016_SEPTEMBER.csv` | 11,074,598 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_APRIL.csv` | 10,842,030 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_AUGUST.csv` | 14,698,681 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_DECEMBER.csv` | 12,973,600 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_FEBRUARY.csv` | 11,137,748 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_JANUARY.csv` | 11,026,146 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_JULY.csv` | 13,226,758 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_JUNE.csv` | 13,011,673 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_MARCH.csv` | 11,789,704 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_MAY.csv` | 13,950,210 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_NOVEMBER.csv` | 16,379,808 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_OCTOBER.csv` | 13,103,748 | KEEP |
| `RAW DATA/FNO_2017/FNO_2017_SEPTEMBER.csv` | 13,979,571 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_APRIL.csv` | 13,978,096 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_AUGUST.csv` | 16,224,789 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_DECEMBER.csv` | 15,922,724 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_FEBRUARY.csv` | 13,944,532 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_JANUARY.csv` | 15,455,805 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_JULY.csv` | 15,881,850 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_JUNE.csv` | 13,859,618 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_MARCH.csv` | 12,769,969 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_MAY.csv` | 15,901,178 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_NOVEMBER.csv` | 16,790,058 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_OCTOBER.csv` | 18,043,720 | KEEP |
| `RAW DATA/FNO_2018/FNO_2018_SEPTEMBER.csv` | 14,442,795 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_APRIL.csv` | 15,343,906 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_AUGUST.csv` | 16,717,956 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_DECEMBER.csv` | 14,797,199 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_FEBRUARY.csv` | 16,290,395 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_JANUARY.csv` | 17,851,934 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_JULY.csv` | 16,747,043 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_JUNE.csv` | 14,905,913 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_MARCH.csv` | 14,776,311 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_MAY.csv` | 18,733,013 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_NOVEMBER.csv` | 16,100,595 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_OCTOBER.csv` | 16,003,572 | KEEP |
| `RAW DATA/FNO_2019/FNO_2019_SEPTEMBER.csv` | 14,672,361 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_APRIL.csv` | 13,054,893 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_AUGUST.csv` | 17,289,290 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_DECEMBER.csv` | 19,765,320 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_FEBRUARY.csv` | 15,681,270 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_JANUARY.csv` | 17,038,626 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_JULY.csv` | 19,905,655 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_JUNE.csv` | 19,250,300 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_MARCH.csv` | 16,198,604 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_MAY.csv` | 14,374,464 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_NOVEMBER.csv` | 16,831,396 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_OCTOBER.csv` | 17,069,378 | KEEP |
| `RAW DATA/FNO_2020/FNO_2020_SEPTEMBER.csv` | 17,302,088 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_APRIL.csv` | 19,696,726 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_AUGUST.csv` | 23,530,412 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_DECEMBER.csv` | 30,735,566 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_FEBRUARY.csv` | 21,662,445 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_JANUARY.csv` | 19,688,814 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_JULY.csv` | 22,874,265 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_JUNE.csv` | 22,746,882 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_MARCH.csv` | 21,934,733 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_MAY.csv` | 21,319,946 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_NOVEMBER.csv` | 26,319,359 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_OCTOBER.csv` | 28,993,896 | KEEP |
| `RAW DATA/FNO_2021/FNO_2021_SEPTEMBER.csv` | 28,290,525 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_APRIL.csv` | 29,210,398 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_AUGUST.csv` | 28,707,512 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_DECEMBER.csv` | 31,021,735 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_FEBRUARY.csv` | 29,246,965 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_JANUARY.csv` | 28,278,941 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_JULY.csv` | 29,335,400 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_JUNE.csv` | 32,155,483 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_MARCH.csv` | 32,475,157 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_MAY.csv` | 31,708,777 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_NOVEMBER.csv` | 28,134,366 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_OCTOBER.csv` | 26,006,563 | KEEP |
| `RAW DATA/FNO_2022/FNO_2022_SEPTEMBER.csv` | 31,819,422 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_APRIL.csv` | 24,814,230 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_AUGUST.csv` | 37,891,609 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_DECEMBER.csv` | 37,114,794 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_FEBRUARY.csv` | 28,706,634 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_JANUARY.csv` | 28,420,169 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_JULY.csv` | 35,873,591 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_JUNE.csv` | 32,613,723 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_MARCH.csv` | 29,378,908 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_MAY.csv` | 32,135,660 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_NOVEMBER.csv` | 35,868,795 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_OCTOBER.csv` | 31,938,374 | KEEP |
| `RAW DATA/FNO_2023/FNO_2023_SEPTEMBER.csv` | 32,593,240 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_APRIL.csv` | 35,133,099 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_AUGUST.csv` | 36,284,930 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_DECEMBER.csv` | 37,149,723 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_FEBRUARY.csv` | 40,475,087 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_JANUARY.csv` | 41,115,769 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_JULY.csv` | 39,622,989 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_JUNE.csv` | 36,817,313 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_MARCH.csv` | 32,779,189 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_MAY.csv` | 41,080,147 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_NOVEMBER.csv` | 31,347,310 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_OCTOBER.csv` | 39,667,398 | KEEP |
| `RAW DATA/FNO_2024/FNO_2024_SEPTEMBER.csv` | 34,756,095 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_APRIL.csv` | 38,384,526 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_AUGUST.csv` | 31,763,845 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_DECEMBER.csv` | 42,143,996 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_FEBRUARY.csv` | 39,648,118 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_JANUARY.csv` | 46,329,220 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_JULY.csv` | 43,511,530 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_JUNE.csv` | 38,883,620 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_MARCH.csv` | 36,994,674 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_MAY.csv` | 42,915,304 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_NOVEMBER.csv` | 38,735,297 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_OCTOBER.csv` | 40,438,544 | KEEP |
| `RAW DATA/FNO_2025/FNO_2025_SEPTEMBER.csv` | 37,396,033 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_APRIL.csv` | 45,703,995 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_AUGUST.csv` | 37,119,371 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_DECEMBER.csv` | 16,939,804 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_FEBRUARY.csv` | 48,029,207 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_JANUARY.csv` | 42,961,528 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_JULY.csv` | 46,098,675 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_JUNE.csv` | 46,026,597 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_MARCH.csv` | 46,946,140 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_MAY.csv` | 41,820,886 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_NOVEMBER.csv` | 43,176,063 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_OCTOBER.csv` | 39,384,510 | KEEP |
| `RAW DATA/FNO_2026/FNO_2026_SEPTEMBER.csv` | 37,094,738 | KEEP |
| `store/BUILD_REPORT.md` | 8,721 | KEEP |
| `store/daily_index.parquet` | 1,081,561 | KEEP |
| `store/index_ohlc_vix.parquet` | 744,391 | KEEP |
| `store/index_derivs/year=2000/part-0.parquet` | 31,503 | KEEP |
| `store/index_derivs/year=2001/part-0.parquet` | 207,369 | KEEP |
| `store/index_derivs/year=2002/part-0.parquet` | 279,439 | KEEP |
| `store/index_derivs/year=2003/part-0.parquet` | 482,769 | KEEP |
| `store/index_derivs/year=2004/part-0.parquet` | 695,274 | KEEP |
| `store/index_derivs/year=2005/part-0.parquet` | 811,986 | KEEP |
| `store/index_derivs/year=2006/part-0.parquet` | 955,835 | KEEP |
| `store/index_derivs/year=2007/part-0.parquet` | 1,196,355 | KEEP |
| `store/index_derivs/year=2008/part-0.parquet` | 1,902,479 | KEEP |
| `store/index_derivs/year=2009/part-0.parquet` | 2,501,863 | KEEP |
| `store/index_derivs/year=2010/part-0.parquet` | 2,725,427 | KEEP |
| `store/index_derivs/year=2011/part-0.parquet` | 3,351,139 | KEEP |
| `store/index_derivs/year=2012/part-0.parquet` | 3,665,056 | KEEP |
| `store/index_derivs/year=2013/part-0.parquet` | 3,756,251 | KEEP |
| `store/index_derivs/year=2014/part-0.parquet` | 4,318,197 | KEEP |
| `store/index_derivs/year=2015/part-0.parquet` | 4,603,662 | KEEP |
| `store/index_derivs/year=2016/part-0.parquet` | 4,764,892 | KEEP |
| `store/index_derivs/year=2017/part-0.parquet` | 5,205,269 | KEEP |
| `store/index_derivs/year=2018/part-0.parquet` | 5,914,246 | KEEP |
| `store/index_derivs/year=2019/part-0.parquet` | 7,141,006 | KEEP |
| `store/index_derivs/year=2020/part-0.parquet` | 10,257,870 | KEEP |
| `store/index_derivs/year=2021/part-0.parquet` | 13,908,844 | KEEP |
| `store/index_derivs/year=2022/part-0.parquet` | 17,868,668 | KEEP |
| `store/index_derivs/year=2023/part-0.parquet` | 18,079,384 | KEEP |
| `store/index_derivs/year=2024/part-0.parquet` | 23,082,730 | KEEP |
| `store/index_derivs/year=2025/part-0.parquet` | 19,509,444 | KEEP |
| `store/index_derivs/year=2026/part-0.parquet` | 20,809,823 | KEEP |
