# MarketLens Vol — Indian Index EOD Volatility & Expected-Move Platform

## 1. Overview & Disclaimer

MarketLens Vol is an end-of-day (EOD) volatility analytics pipeline and deployable Python toolkit (`marketlens_vol`) for NSE `NIFTY` and `BANKNIFTY` index options, built from 2000–2026 F&O bhavcopy archives, cash-index OHLC, and India VIX history.

> **Disclaimer:** **EOD-based, ATM implied volatility only; not a trading signal.** Outputs describe empirical return dispersion and historical implied-vs-forecast variance spreads for research and risk monitoring — not trade recommendations.

Across out-of-sample tests (`2016-01-01` to `2026-12-11`, annual January refits), close-to-close squared returns (`v_cc`) matched NSE's official monthly volatility series at `r = 0.9967`, while monthly-expiry ATM interpolation (`iv_30d_monthly`) tracked India VIX far better than mixed weekly interpolation in `2021–2024` (`r = 0.9829` vs `0.9137`). Simple linear HAR + log(VIX) (`M4a_har_vix`) matched or beat LightGBM (`M5`, tail-extrapolation failure in Mar 2020) and zero-shot `Chronos-2` (`M6`, extreme quantile overshoots), and option-chain covariates (`PCR`, `OI change`, `DTE`, `iv_spread`) added zero statistically significant (`p < 0.05`) full-period QLIKE improvements across 16 `(target, symbol, horizon)` combinations. Expected-move paths are mildly calmer than Gaussian around `±1σ` (`24%–26%` exceedance vs `31.7%`) yet heavier-tailed at `2σ–3σ` (`BANKNIFTY` 95% multiplier `k = 2.03–2.22`), and high trailing 252-day VIX percentile rank does not raise the probability of positive variance risk premium (`h=5` `P(VRP > 0)` drops from `86.3%` in Q1 to `72.4%` in Q5).

## 2. Folder Map

| Path | Role (`KEEP` Workspace Assets) |
|:---|:---|
| `RAW DATA\` | Monthly NSE F&O CSV archives (`FNO_2000`–`FNO_2026`, `324` files, read-only source) |
| `external\` | NSE daily `NIFTY 50`, `NIFTY BANK` (`2004–2026`) & `India VIX` (`2010–2026`) chunks (`61` CSVs) |
| `store\` | Cleaned Parquet store (`index_derivs/year=YYYY/`, `daily_index.parquet`, `index_ohlc_vix.parquet`, `BUILD_REPORT.md`) |
| `code\` | Store builder (`build_store.py`), `cleaning_rules.yaml`, and `tests\test_store.py` |
| `code\marketlens_vol\` | Deployable package (`calibrator`, `forecaster`, `prediction_log`, `daily_update`, `incoming`, `report`, JSON artifacts, backups, `tests\`) |
| `incoming\` | Daily ingestion runner (`run_daily.ps1`), archived CSV batches (`archive\`), and text reports (`reports\`) |
| `research\` | Walk-forward baseline scripts, frozen `config.yaml`, `chronos2_weights\`, `forecasts\`, `daily_index_with_monthly_iv.parquet`, `results.md` |
| `research\phase2\` & `phase3\` | Calibration/VRP robustness (`phase2`) and chain-feature ablation (`phase3`) scripts, summaries, plots & reports |
| `phase3b\` & `phase4\` | VRP/shrinkage/CLI verification (`phase3b\results.md`) and incoming validation-gate report (`phase4\results.md`) |
| `analysis\` | Raw F&O audit report (`output.md`), external spot gate (`external_validation.md`), and column mapping (`schema_map.csv`) |
| `Indices & Benchmarks Analysis\` | Official `NSE_dailyVolaitility_Monthly_2026-12-14.csv` benchmark used by `test_store.py` |
| `_archive\` & `cleanup\` | Reversible archive of unused portal exports/intermediates (`manifest.csv`, `restore.ps1`, `.zip`) and cleanup audit logs |

## 3. Environment Setup

- **Python:** Verified on **Python `3.12.10`** (`requires-python >= 3.11`).
- **Dependencies:** Generated from actual imports under `code\` in [`requirements.txt`](file:///D:/fno/requirements.txt) (`duckdb==2.0.1`, `numpy==2.5.4`, `pandas==3.0.6`, `pyarrow==26.0.0`, `pytest==9.1.1`, `PyYAML==6.0.3`, `scipy==1.18.1`):
  ```powershell
  pip install -r D:\fno\requirements.txt
  ```
- **Module path (`PYTHONPATH`):** Set `PYTHONPATH` before running Python scripts or pytest:
  ```powershell
  $env:PYTHONPATH = "D:\fno\code"
  $env:PYTHONDONTWRITEBYTECODE = "1"   # optional: prevents __pycache__ creation
  ```

## 4. Daily Routine

1. **Download 4 CSVs from NSE** after EOD market close:
   - Current-month `"Raw Data for Research"` F&O bhavcopy CSV (same 20-column format as `FNO_2026_DECEMBER.csv`; do **not** put `"nifty"` or `"vix"` in its filename).
   - Latest historical index chunks for **`NIFTY 50`** (`NIFTY 50-*.csv`) and **`NIFTY BANK`** (`NIFTY BANK-*.csv`).
   - Latest historical **`India VIX`** chunk (`hist_india_vix_*.csv`).
2. **Stage the 4 CSVs** into a dated folder such as `D:\fno\incoming\2026-12-14\`.
3. **Run Dry-Run First** (validates headers, schemas, overlap diffs, and calendar gaps without modifying `store\` or archiving files):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File D:\fno\incoming\run_daily.ps1 -Folder D:\fno\incoming\2026-12-14 -DryRun
   ```
4. **Run Live Ingestion** once dry-run is clean (`D:\fno\incoming\reports\YYYY-MM-DD.txt` written & CSVs archived to `incoming\archive\`):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File D:\fno\incoming\run_daily.ps1 -Folder D:\fno\incoming\2026-12-14
   ```
5. **Handle Exit Codes:**
   - **`0` (`Ingested` or `Nothing New`):** Success; if new date(s) arrived, `store\` updated, elapsed log rows scored, new rows logged, report saved, and CSVs moved to `incoming\archive\<date>_<stamp>\`.
   - **`1` (`Failure`):** Missing/zero-byte/malformed CSV, ambiguous duplicate role, OHLC inconsistency, or parse error. Nothing ingested; inspect stderr, re-download bad file, retry.
   - **`2` (`Revision Detected`):** Overlapping date(s) differ from existing store rows (`column_diffs` / count diff shown in JSON). Inspect diffs carefully; only if NSE intentionally revised history, re-run with `-AllowRevisions`.
   - **`3` (`Calendar Gap`):** Unlisted weekday missing or series date mismatch (`calendar_gaps`). Verify on NSE calendar; if it was a market holiday, add `"YYYY-MM-DD"` to `KNOWN_NSE_HOLIDAYS` in `code\marketlens_vol\incoming.py` and retry.

## 5. Reading the Daily Report

- **Bands & Multipliers:** Empirical `[lower, upper]` levels at `68% / 90% / 95%` using `spot * exp(±k * sigma_h)` where `sigma_h = (IV/100) * sqrt(h/252)`. Horizons `h >= 10` (`h=10, 21`) default to `all`-regime multipliers for stability; `h < 10` (`h=1, 5`) use current VIX regime (`<13`, `13-20`, `>20`) with sparse shrinkage toward `all` whenever `effective_n < 100`.
- **Touch Rates (`0.5/1.0/1.5s`):** Historical fraction of `h`-day windows where intraday High or Low breached `±0.5σ_h`, `±1.0σ_h`, or `±1.5σ_h`.
- **Forecast Vol vs Own IV & VRP:** `FcastVol` (`M4a_har_vix` annualized vol) compared against `Own IV` (`india_vix` for `NIFTY`; `iv_30d_monthly` for `BANKNIFTY`). `VRP = (OwnIV/100)^2 - FcastVar`, ranked within trailing `756` trading days (`PctRank`, flagged `BELOW MEDIAN` when `< 50%` trailing median).
- **`EffN` & Warnings:** Effective independent sample count (`n / h`), flagging when calibration or VRP history `effective_n < 100`.
- **Worked `2026-12-11` Example (`python -m marketlens_vol.report --symbol NIFTY` / `BANKNIFTY`):**
  - `NIFTY`: Spot `25,921.80`, Own IV `14.85% (india_vix)`, Regime `vix_13_20`. At `h=5` (`EffN=476.4`): `68%=[25443.9, 26408.7]` (`k=0.89`), `Touch=0.92/0.45/0.18`, `FcastVol=13.05%`, `VRP=+0.00501` (`PctRank 55.2%`, `AT/ABOVE MED`). At `h=21` (`all`, `EffN=192.7`): `FcastVol=13.96%`, `VRP=+0.00258` (`56.3%`, `Hist EffN=36.0 < 100` warning).
  - `BANKNIFTY`: Spot `64,552.90`, Own IV `16.96% (iv_30d_monthly)`, `India VIX 14.85%`. At `h=5` (`EffN=392.8`): `68%=[63124.9, 66013.2]` (`k=0.94`), `95%=[61422.5, 67842.8]`, `Touch=0.94/0.52/0.24`, `FcastVol=17.66%`, `VRP=-0.00241` (`PctRank 23.3%`, `BELOW MEDIAN`).

## 6. Prediction Log & Forward Evaluation

- **Append-Only Log:** [`code\marketlens_vol\data\prediction_log.csv`](file:///D:/fno/code/marketlens_vol/data/prediction_log.csv) (`20` rows: `8` `version=1` superseded, `4` `BANKNIFTY` `version=2` superseded, `8` active `version=3` seeded `2026-12-11`). Never delete or rewrite historical rows; upgrades increment `version` and set older rows `superseded=True`.
- **Review Cadence:** Wait until **20–30 trading days** have accumulated before evaluating calibration or hit rates; the seeded `h=21` forecasts first mature and score in **mid-January 2027**.
- **Strict Protocol:** **Do not retune the model during the forward test** (keep `HAR + log VIX` OLS specification and `sparse_prior_n=100` fixed).

## 7. Python API Quick Start

```python
import marketlens_vol as mv

# 1. Expected-move bands (defaults to VIX-regime for h<10, all-regime for h>=10)
bands = mv.expected_move_bands("BANKNIFTY", spot=64552.90, iv=16.959864, h=5, iv_source="iv_30d_monthly", vix=14.85)
# -> 68% [63124.9, 66013.2], touch rates 0.94 / 0.52 / 0.24

# 2. Forecast annualized volatility (M4a_har_vix: HAR + log India VIX)
feats = {"log_v_d": -1.778202, "log_v_w": -2.378477, "log_v_m": -1.504669, "log_vix": -1.907170}
fvol = mv.forecast_vol("BANKNIFTY", h=5, features=feats)  # -> forecast_vol_pct ~ 17.66%

# 3. Variance Risk Premium vs trailing 756d history (BANKNIFTY requires own iv_30d_monthly)
hist_756 = mv.get_vrp_history(mv.load_model_store()["models"]["BANKNIFTY|v_cc|h5"], window=756)
vrp = mv.vrp_snapshot(vix=14.85, forecast_rv=fvol["forecast_var"], history=hist_756,
                       symbol="BANKNIFTY", iv=16.959864, iv_source="iv_30d_monthly", horizon=5)

# 4. Score elapsed forecast horizons once future closes exist in store/index_ohlc_vix.parquet
score_res = mv.score_log()
```

## 8. Maintenance

- **2027 NSE Holidays:** Append observed 2027 holiday strings (`"2027-MM-DD"`) to `KNOWN_NSE_HOLIDAYS` in [`code\marketlens_vol\incoming.py`](file:///D:/fno/code/marketlens_vol/incoming.py) before January 2027 so holiday skips do not trigger exit code `3`.
- **Monthly Calibration Rebuild:** Automatically runs inside `run_daily_update()` when `last_rebuild_month` changes; to run manually: `python -c "import marketlens_vol as mv; mv.save_calibration_json(); mv.fit_and_save_production_models()"`.
- **Full Store Rebuild from `RAW DATA\`:** `$env:PYTHONPATH="D:\fno\code"; python -c "import build_store; build_store.build_all()"` (`~23s`).
- **Verification Suites (Post-Cleanup Step 3 Pass Counts — `32 / 32 passed`):**
  ```powershell
  $env:PYTHONPATH = "D:\fno\code"; $env:PYTHONDONTWRITEBYTECODE = "1"
  pytest -p no:cacheprovider D:\fno\code\tests\test_store.py -v                         # 8 passed
  pytest -p no:cacheprovider D:\fno\code\marketlens_vol\tests\test_marketlens_vol.py -v  # 13 passed
  pytest -p no:cacheprovider D:\fno\research\tests\test_research.py -v                  # 6 passed
  pytest -p no:cacheprovider D:\fno\research\phase2\tests\test_phase2.py -v              # 5 passed
  ```

## 9. Backups & Version Control

- **Disaster Backup:** [`backup.ps1`](file:///D:/fno/backup.ps1) copies `code`, `store`, `RAW DATA`, `external`, and an explicit snapshot of `prediction_log.csv` using additive `robocopy /E` (never `/MIR` or `/PURGE`):
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File D:\fno\backup.ps1 -TargetDir E:\fno_backup
  ```
- **Git Repository:** [`.gitignore`](file:///D:/fno/.gitignore) excludes `RAW DATA/`, `external/`, `store/`, `incoming/`, `_archive/`, `research/chronos2_weights/`, and cache/temp folders; code and documentation are tracked in local Git.

## 10. Known Data Issues, Cleaning Rules & Limitations

- **Expiry-Day `SETTLE PRICE` Switch (`2020-02-06`):** Options settle at `0.00` pre-`2020-02-06` and at underlying index settle afterward. Cleaning sets `px_ref = settle_price` on non-expiry days and `close_price` (or intrinsic if 0) on expiry days; raw prices remain untouched.
- **Stale `CLOSING PRICE` on Illiquid Strikes (`71%–78%` divergence in Eras 4–5):** Use `settle_price` on non-expiry days; rows with `volume_qty < 5 * market_lot` carry `flag_illiquid = True`.
- **Option-Chain Holes:** NSE CSVs omit zero-volume contracts (`0` untraded rows); chains never form gapless strike grids and chains post-Nov-2024 have sparse `±3%` strikes on `FINNIFTY`.
- **Spot Anomalies Repaired:** `BANKNIFTY` 2021 raw `UNDERLYING VALUE` froze at `34,684.0`, and `2018–2024` had `17%–72%` null underlying rows. `spot_final` uses external cash-index close (`98.89%` of `NIFTY`/`BANKNIFTY` rows).
- **Missing F&O Days & Weekend Sessions:** `2019-07-29` and `2022-11-14` exist in index/VIX CSVs but have zero F&O rows (`has_fno_gap = True`, never forward-filled). Weekend sessions (`is_special_session = True`) fall back to raw spot when external index CSVs omit them, or remain `spot_source = 'missing'` when raw `UNDERLYING VALUE` is also null (the single post-2004 gap: `2024-03-02` Saturday DR session).
- **Limitations:** EOD close/OHLC data only (no intraday 5-min realized variance); ATM 30-day IV only (no skew surface); `FINNIFTY`/`MIDCPNIFTY` retained in `store\index_derivs` without spot repair or `daily_index` rows; overlapping `h`-day calibration windows reduce effective sample size (`effective_n = n / h`).

## 11. Troubleshooting

| Symptom | Likely Cause | Fix |
|:---|:---|:---|
| `ModuleNotFoundError: marketlens_vol` or `build_store` | `PYTHONPATH` not set to `D:\fno\code` | Run `$env:PYTHONPATH = "D:\fno\code"` in PowerShell |
| `run_daily.ps1` exits `1`: `Filename conflicts with F&O header` | F&O CSV filename contains `"nifty"` or `"vix"` | Rename current-month F&O CSV (e.g. `FNO_2026_DECEMBER.csv`) |
| `run_daily.ps1` exits `2`: `revision_detected` | Re-downloaded NSE rows changed on an already-stored date | Inspect printed JSON diffs; pass `-AllowRevisions` only if verified |
| `run_daily.ps1` exits `3`: `calendar_gaps` | Unlisted 2027+ holiday or missing trading day in chunk | Re-export complete chunks, or add NSE holiday to `KNOWN_NSE_HOLIDAYS` |
| `ValueError: BANKNIFTY VRP must use its own iv_30d_monthly` | Called `vrp_snapshot` for `BANKNIFTY` with only `vix=` | Pass `iv=<bn_monthly_iv>, iv_source="iv_30d_monthly"` |
| `pip install -e` fails (`Access is denied`) | System Python site-packages locked | Use `pip install -r requirements.txt` in a venv or keep `PYTHONPATH=D:\fno\code` |
