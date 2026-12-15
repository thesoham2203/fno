# Phase 4 Report: Incoming Pipeline, Validation Gate & Routine Runner

## 1. Architecture & Components Implemented
- **Incoming Detector, Overlap Comparator & Pipeline:** [incoming.py](file:///D:/fno/code/marketlens_vol/incoming.py)
  - `detect_incoming_files(folder)` validates file sizes (> 0), stripped CSV headers, and filenames for the 4 expected files (`F&O`, `NIFTY 50`, `NIFTY BANK`, `India VIX`), failing loudly (`ValueError` / `FileNotFoundError`) on missing roles, ambiguous duplicates, unrecognized headers, corrupt dates, non-numeric values, OHLC consistency violations, or conflicting duplicate dates.
  - Parses incoming series with [build_store.py](file:///D:/fno/code/build_store.py) loaders (`load_external_index`, `load_external_vix`, `_clean_raw_sql`).
  - `compare_overlapping_against_store(...)` compares every overlapping date across `index_ohlc_vix.parquet`, `index_derivs`, and `daily_index.parquet` (row counts, key sets, and every numeric/date/boolean/string column). Unless `--allow-revisions` is passed, any overlap diff halts ingestion (`revision_detected`) and never overwrites existing store rows; otherwise only `trade_date > store_last_date` rows are passed to `run_daily_update()`.
  - `check_calendar_gaps(...)` warns on missing trading weekdays within overlapping chunks, missing Mon–Fri weekdays after `store_last_date` excluding observed 2026 NSE holidays (`KNOWN_NSE_HOLIDAYS`), or cross-series mismatches across `NIFTY`, `BANKNIFTY`, `VIX`, and `F&O`.
  - Feature store isolation: copied `daily_index_with_monthly_iv.parquet` read-only into [code/marketlens_vol/data/daily_index_with_monthly_iv.parquet](file:///D:/fno/code/marketlens_vol/data/daily_index_with_monthly_iv.parquet) so `daily_update.py`, `calibrator.py`, `prediction_log.py`, and `report.py` never modify `D:\fno\research\`.
- **PowerShell Daily Routine:** [run_daily.ps1](file:///D:/fno/incoming/run_daily.ps1)
  - Accepts `-Folder <path>` (default `D:\fno\incoming`), optional `-AllowRevisions`, `-DryRun`, and path overrides; runs `python -m marketlens_vol.incoming`, exits non-zero on any failure (`1`), unapproved overlap revision (`2`), or calendar gap (`3`), and moves processed CSVs into timestamped batches inside `D:\fno\incoming\archive\` only upon clean exit `0`.
  - After clean ingestion of new date(s), updates store, refreshes `iv_30d_monthly` in [daily_index_with_monthly_iv.parquet](file:///D:/fno/code/marketlens_vol/data/daily_index_with_monthly_iv.parquet), appends active `version=3` rows (`756`-day VRP history, `h >= 10` `all`-regime default) to [prediction_log.csv](file:///D:/fno/code/marketlens_vol/data/prediction_log.csv), scores elapsed horizons (`score_log()`), and writes combined `NIFTY` + `BANKNIFTY` reports to `D:\fno\incoming\reports\YYYY-MM-DD.txt`.

## 2. Self-Contained Validation Gate (`2026-12-11` Reproduction)
Executed via `python -m marketlens_vol.incoming --gate` on an isolated temporary clone of `D:\fno\store\` rolled back to `<= 2026-12-09`:

- **Step (a) — Truncated December (`<= 2026-12-10`):** ingested `2026-12-10` cleanly (`status: ingested`, `calendar_gaps: []`). Note: the first gate run uncovered a real bug in [daily_update.py](file:///D:/fno/code/marketlens_vol/daily_update.py) (`pd.to_datetime(..., format="mixed", dayfirst=True)` misparsed ISO `"2026-12-10"` as `"2026-10-12"`), which was resolved by `_parse_date_series()`.
- **Step (b) — Full December (`2026-12-11`):** ingested `2026-12-11` cleanly (`status: ingested`, `calendar_gaps: []`).
- **Step (c) — Store Parity Check (`2026-12-11` across all columns):**

| Store Table | Store Rows (`2026-12-11`) | Gate Rows (`2026-12-11`) | Missing / Extra Keys | Column Diffs | Exact Match |
|:---|---:|---:|:---:|:---:|:---:|
| `index_derivs/year=2026` | 2,289 | 2,289 | 0 / 0 | 0 (`{}`) | `True` |
| `daily_index.parquet` | 2 | 2 | 0 / 0 | 0 (`{}`) | `True` |
| `index_ohlc_vix.parquet` | 2 | 2 | 0 / 0 | 0 (`{}`) | `True` |

- **Step (d) — Double Ingest Idempotency:** re-ingesting full December files returned `status: nothing_new`, `has_revisions: false`, and unchanged row counts across `index_derivs`, `daily_index.parquet`, `index_ohlc_vix.parquet`, and `prediction_log.csv`.

## 3. Execution on `D:\fno\incoming\` (Step 5) & Step 6 Recap
- **Actual `D:\fno\incoming\` state:** Only `run_daily.ps1` exists inside `D:\fno\incoming\` (no new CSV drops have been placed there yet). Running `powershell -File D:\fno\incoming\run_daily.ps1 -Folder D:\fno\incoming` exited loudly with `exit 1` (`ERROR: No CSV files found in incoming folder: D:\fno\incoming`).
- **Real-store `-DryRun` check against existing `<= 2026-12-11` files:** Copying existing `FNO_2026_DECEMBER.csv`, `NIFTY 50-14-12-2025-to-14-12-2026.csv`, `NIFTY BANK-14-12-2025-to-14-12-2026.csv`, and `hist_india_vix_-14-12-2025-to-14-12-2026.csv` into a temporary staging folder and running `run_daily.ps1 -DryRun` verified `exact_match: true` across all `19,658` overlapping December F&O rows (`9` trading dates `2026-12-01..2026-12-11`), `18` `daily_index` rows, and `246` `NIFTY`/`BANKNIFTY`/`VIX` OHLC rows (`has_revisions: false`, `calendar_gaps: []`), printing `"STATUS: nothing new (all dates already in store with zero overlap differences)"` with exit code `0`.
- **Step 6 state preserved:** Pre-Step-6 backups remain at [backup_2026-12-14/](file:///D:/fno/code/marketlens_vol/backup_2026-12-14/), `models.json` provides `756`-day and `252`-day own-IV VRP histories, `expected_move_bands()` defaults to `all`-regime for `h >= 10` (`use_regime_specific=True` option available), and `prediction_log.csv` has 20 append-only rows (`8` active `version=3`).

## 4. Verification (`pytest`) & Immutability Check
- **Pytest command:** `$env:PYTHONPATH='D:\fno\code'; $env:PYTHONDONTWRITEBYTECODE='1'; pytest -p no:cacheprovider D:\fno\code\marketlens_vol\tests\test_marketlens_vol.py -v`
- **Result:** **13 passed in 228.98s (`13/13` passed, 0 failed, 0 skipped)**:
  1. `test_no_lookahead_in_calibration_features_and_models` PASSED
  2. `test_bands_monotone_in_confidence_and_api_contracts` PASSED
  3. `test_score_log_aligns_outcomes_accurately` PASSED
  4. `test_idempotent_daily_update_and_monthly_calibration_rebuild` PASSED
  5. `test_banknifty_vrp_uses_own_iv_and_history_tail` PASSED
  6. `test_sparse_regime_shrinkage_tail_sensitivity_and_api_warnings` PASSED
  7. `test_append_only_versioned_log_and_cli_report` PASSED
  8. `test_reproducibility_ablation_and_package` PASSED
  9. `test_validation_gate_reproduces_2026_12_11` PASSED
  10. `test_incoming_idempotent_double_ingest_and_ps1` PASSED
  11. `test_incoming_revision_detection_and_overwrite_guard` PASSED
  12. `test_incoming_calendar_gap_warning` PASSED
  13. `test_incoming_malformed_files_fail_loudly` PASSED
- **Protected Directories Verified Unmodified:** `store/` timestamps (`14:33..14:44`), `research/` timestamps (`14:58..15:27`), `external/` (`14:06:22`), and `RAW DATA/` (`11:51:39`) are completely unchanged.

## 5. `NOT DONE` / `UNKNOWN`
- **NOT DONE — Live post-`2026-12-11` real-store ingestion:** No newly downloaded EOD CSVs past `2026-12-11` exist inside `D:\fno\incoming\`, so no real rows were ingested into `D:\fno\store\`, `prediction_log.csv` active `2026-12-11` rows remain unscored, and `D:\fno\incoming\reports\YYYY-MM-DD.txt` / `archive\` remain empty in production (all verified end-to-end on synthetic `2026-12-14` drops inside isolated temp tests).
- **UNKNOWN — Future post-2026 NSE holidays:** `KNOWN_NSE_HOLIDAYS` in [incoming.py](file:///D:/fno/code/marketlens_vol/incoming.py) includes observed 2026 NSE holidays plus `2026-12-25`; 2027 NSE holidays will need to be appended when moving into 2027 so holiday sessions do not trigger gap warnings.
