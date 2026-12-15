# Post-Cleanup Verification Report (Step 3)

- **Verified:** 2026-12-15 (after completing Step 2 `ARCHIVE` moves + SHA-256 checks + `DELETE`-tier cache removal)
- **Baseline Reference:** [baseline.md](file:///D:/fno/cleanup/baseline.md)
- **Command Environment:** Python `3.12.10` (`C:\Users\soham\AppData\Local\Programs\Python\Python312\python.exe`), `PYTHONPATH=D:\fno\code`, `PYTHONDONTWRITEBYTECODE=1`, `pytest -p no:cacheprovider -v`

## 1. Test Suite Comparison (Baseline vs Post-Cleanup)

| Suite | Baseline Pass / Total | Post-Cleanup Pass / Total | Baseline Exit | After Exit | Baseline Pytest (Wall) | After Pytest (Wall) | Diff |
|:---|---:|---:|---:|---:|---:|---:|:---|
| [test_store.py](file:///D:/fno/code/tests/test_store.py) | `8 / 8` | `8 / 8` | 0 | 0 | `21.32s` (`22.97s`) | `20.78s` (`22.34s`) | None (`0` diff) |
| [test_marketlens_vol.py](file:///D:/fno/code/marketlens_vol/tests/test_marketlens_vol.py) | `13 / 13` | `13 / 13` | 0 | 0 | `193.72s` (`195.17s`) | `196.72s` (`198.75s`) | None (`0` diff) |
| [test_research.py](file:///D:/fno/research/tests/test_research.py) | `6 / 6` | `6 / 6` | 0 | 0 | `67.34s` (`70.22s`) | `54.24s` (`57.11s`) | None (`0` diff) |
| [test_phase2.py](file:///D:/fno/research/phase2/tests/test_phase2.py) | `5 / 5` | `5 / 5` | 0 | 0 | `53.74s` (`55.42s`) | `49.01s` (`50.88s`) | None (`0` diff) |
| **Total** | **`32 / 32`** | **`32 / 32`** | **0** | **0** | **`336.12s` (`343.78s`)** | **`320.75s` (`329.08s`)** | **Exact match (`0` regressions)** |

Total background command runtime including staged `-DryRun`: `5m35s` (vs baseline `5m51s`).

## 2. `run_daily.ps1 -DryRun` Comparison

Executed identically against a temporary staging folder (`%TEMP%\fno_after_dryrun`) with copies of existing `<= 2026-12-11` files (`FNO_2026_DECEMBER.csv`, `NIFTY 50-14-12-2025-to-14-12-2026.csv`, `NIFTY BANK-14-12-2025-to-14-12-2026.csv`, `hist_india_vix_-14-12-2025-to-14-12-2026.csv`):

- **Exit Code:** `0` (matches baseline `0`).
- **Stdout Parity:** Identical to baseline except the temporary directory name (`fno_after_dryrun` vs `fno_baseline_dryrun`):
  - `STATUS: nothing new (all dates already in store with zero overlap differences)`
  - `has_revisions: false`, `calendar_gaps: []`, `new_dates: []`
  - `ohlc.NIFTY`: `exact_match: true`, `246` rows (`246` overlap dates)
  - `ohlc.BANKNIFTY`: `exact_match: true`, `246` rows (`246` overlap dates)
  - `vix`: `exact_match: true`, `246` rows (`246` overlap dates)
  - `fno`: `exact_match: true`, `19,658` rows (`9` dates `2026-12-01`..`2026-12-11`)
  - `daily_index`: `exact_match: true`, `18` rows (`9` dates)
  - `effective_n: 10912.0`, `fit_date: 2026-12-11`, `model: M4a_har_vix`, `note: "EOD-based, ATM implied volatility only; not a trading signal"`

## 3. Archive Verification & Disk Space Freed

- **Archive Integrity (`D:\fno\_archive\`):**
  - `144` `ARCHIVE`-tier files moved and verified via exact byte size & SHA-256 (`17,044,971` bytes) recorded in [manifest.csv](file:///D:/fno/_archive/manifest.csv) with reversible [restore.ps1](file:///D:/fno/_archive/restore.ps1).
  - `analysis_intermediate.zip` (`319,899` bytes compressed, SHA-256 `ecfdfff30bc99e6e3c40969269ba7c1896ab245c961acf7f5c96c13b1b265075`) built and verified against all `69` member SHA-256 hashes before moving `analysis\intermediate\`.
- **Cache Removal (`DELETE` tier):**
  - Deleted `19` cache files (`639,480` bytes / `624.49 KiB`) across `9` `__pycache__` folders (`18` `.pyc` files, `499,483` B) and `research\.mplconfig` (`fontlist-v3.11.0.json`, `139,997` B).
  - During Step 3 test execution, subprocess calls naturally regenerated `6` cache files (`229,005` B: `5` `.pyc` files `89,008` B in `code\marketlens_vol\__pycache__\` + `research\.mplconfig\fontlist-v3.11.0.json` `139,997` B), leaving net regenerated cache savings of `410,475` B vs baseline if left warm.
- **Disk Space Summary:**
  - **Active workspace space cleared (removed from `KEEP` folders in Step 2):** **`17,684,451` bytes (`16.87 MiB`)** (`17,044,971` B archived + `639,480` B cache-deleted; baseline `4,752,960,348` B -> `KEEP` total `4,735,275,897` B).
  - **On-disk size of `D:\fno\_archive\` (while reversible copy remains on disk):** `17,399,761` bytes (`17,044,971` B archived files + `319,899` B `analysis_intermediate.zip` + `32,931` B `manifest.csv` + `1,960` B `restore.ps1`).
  - **Net permanent disk space freed immediately on volume (deleted caches `639,480` B minus `analysis_intermediate.zip` + manifest/restore overhead `354,790` B):** `284,690` bytes (`278.02 KiB`) immediately on volume (`639,480` B pure cache deletion; `17,684,451` B / `16.87 MiB` total once `_archive\` is offloaded or retained solely as `analysis_intermediate.zip`).

NO REGRESSION
