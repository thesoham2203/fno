# Cleanup Baseline (Step 0)

- **Captured:** 2026-12-15 (before touching or deleting any file in `D:\fno\`)
- **Command Environment:** Python `3.12.10` (`C:\Users\soham\AppData\Local\Programs\Python\Python312\python.exe`), `PYTHONPATH=D:\fno\code`, `PYTHONDONTWRITEBYTECODE=1`, `pytest -p no:cacheprovider -v`
- **Workspace Total Before Cleanup:** `670` files across `12` top-level directories, `4,752,960,348` bytes (`4,532.78 MiB` / `4.427 GiB`)

## 1. Pytest Suite Baseline Results

| Suite | Collected | Passed | Failed | Skipped | Exit Code | Pytest Elapsed | Wall Time (`Stopwatch`) |
|:---|---:|---:|---:|---:|---:|---:|---:|
| [test_store.py](file:///D:/fno/code/tests/test_store.py) | 8 | 8 | 0 | 0 | 0 | `21.32s` | `22.97s` |
| [test_marketlens_vol.py](file:///D:/fno/code/marketlens_vol/tests/test_marketlens_vol.py) | 13 | 13 | 0 | 0 | 0 | `193.72s` | `195.17s` |
| [test_research.py](file:///D:/fno/research/tests/test_research.py) | 6 | 6 | 0 | 0 | 0 | `67.34s` | `70.22s` |
| [test_phase2.py](file:///D:/fno/research/phase2/tests/test_phase2.py) | 5 | 5 | 0 | 0 | 0 | `53.74s` | `55.42s` |
| **Total** | **32** | **32** | **0** | **0** | **0** | **`336.12s`** | **`343.78s`** |

Note: Combined command execution including staged `-DryRun` completed in `5m51s`.

### Per-Test Breakdown
- **`D:\fno\code\tests\test_store.py`** (`8 passed in 21.32s`):
  1. `test_no_duplicate_keys_across_store` PASSED
  2. `test_schema_and_cleaning_invariants` PASSED
  3. `test_spot_final_coverage_per_year` PASSED
  4. `test_iv_proxy_within_bounds_on_non_expiry_days` PASSED
  5. `test_monthly_realized_vol_matches_portal` PASSED
  6. `test_iv_30d_vs_india_vix_by_year` PASSED
  7. `test_row_counts_reconcile_with_audit` PASSED
  8. `test_update_with_new_file_idempotent_and_appends` PASSED
- **`D:\fno\code\marketlens_vol\tests\test_marketlens_vol.py`** (`13 passed in 193.72s`):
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
- **`D:\fno\research\tests\test_research.py`** (`6 passed in 67.34s`):
  1. `test_config_and_step_a_outputs_preserved` PASSED
  2. `test_no_feature_uses_future_data[NIFTY]` PASSED
  3. `test_no_feature_uses_future_data[BANKNIFTY]` PASSED
  4. `test_target_alignment_and_embargo` PASSED
  5. `test_permutation_degrades_m4_and_m5_to_naive` PASSED
  6. `test_run_to_run_reproducibility` PASSED
- **`D:\fno\research\phase2\tests\test_phase2.py`** (`5 passed in 53.74s`):
  1. `test_frozen_config_unchanged_and_phase2_artifacts_present` PASSED
  2. `test_no_feature_or_calibration_uses_data_after_t` PASSED
  3. `test_sigma_h_and_z_alignment` PASSED
  4. `test_permutation_degrades_calibrated_multipliers` PASSED
  5. `test_reproducibility_same_seed` PASSED

## 2. `run_daily.ps1 -DryRun` Baseline Output

Executed against a temporary staging folder (`%TEMP%\fno_baseline_dryrun`) containing copies of the existing `<= 2026-12-11` files (`FNO_2026_DECEMBER.csv`, `NIFTY 50-14-12-2025-to-14-12-2026.csv`, `NIFTY BANK-14-12-2025-to-14-12-2026.csv`, `hist_india_vix_-14-12-2025-to-14-12-2026.csv`):

- **Exit code:** `0`
- **Stdout:**
```text
STATUS: nothing new (all dates already in store with zero overlap differences)
{
  "status": "nothing_new",
  "files": {
    "fno": "C:\\Users\\soham\\AppData\\Local\\Temp\\fno_baseline_dryrun\\FNO_2026_DECEMBER.csv",
    "nifty": "C:\\Users\\soham\\AppData\\Local\\Temp\\fno_baseline_dryrun\\NIFTY 50-14-12-2025-to-14-12-2026.csv",
    "banknifty": "C:\\Users\\soham\\AppData\\Local\\Temp\\fno_baseline_dryrun\\NIFTY BANK-14-12-2025-to-14-12-2026.csv",
    "vix": "C:\\Users\\soham\\AppData\\Local\\Temp\\fno_baseline_dryrun\\hist_india_vix_-14-12-2025-to-14-12-2026.csv"
  },
  "overlap_comparison": {
    "has_revisions": false,
    "ohlc": {
      "NIFTY": {
        "exact_match": true,
        "store_rows": 246,
        "incoming_rows": 246,
        "missing_keys_count": 0,
        "extra_keys_count": 0,
        "column_diffs": {},
        "overlap_dates": 246
      },
      "BANKNIFTY": {
        "exact_match": true,
        "store_rows": 246,
        "incoming_rows": 246,
        "missing_keys_count": 0,
        "extra_keys_count": 0,
        "column_diffs": {},
        "overlap_dates": 246
      }
    },
    "vix": {
      "exact_match": true,
      "store_rows": 246,
      "incoming_rows": 246,
      "missing_keys_count": 0,
      "extra_keys_count": 0,
      "column_diffs": {},
      "overlap_dates": 246
    },
    "fno": {
      "exact_match": true,
      "store_rows": 19658,
      "incoming_rows": 19658,
      "missing_keys_count": 0,
      "extra_keys_count": 0,
      "column_diffs": {},
      "overlap_dates": 9,
      "overlap_range": [
        "2026-12-01",
        "2026-12-11"
      ]
    },
    "daily_index": {
      "exact_match": true,
      "store_rows": 18,
      "incoming_rows": 18,
      "missing_keys_count": 0,
      "extra_keys_count": 0,
      "column_diffs": {},
      "overlap_dates": 9
    }
  },
  "calendar_gaps": [],
  "new_dates": [],
  "effective_n": 10912.0,
  "fit_date": "2026-12-11",
  "model": "M4a_har_vix",
  "note": "EOD-based, ATM implied volatility only; not a trading signal"
}
=== DRY_RUN_EXIT=0 ===
```
