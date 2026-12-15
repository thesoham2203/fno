# External Index & India VIX Validation Report (Step 0 Gate)

**Validation Date:** 2026-12-14  
**External Sources Audited:** `D:\fno\external\` (`61` CSV files: `22` NIFTY 50, `22` NIFTY BANK, `17` India VIX)  
**Reference F&O Calendar:** `6,589` trading days (`2000-06-12` to `2026-12-11`: `6,558` weekdays + `31` weekend special sessions) from [daily_summary.csv](file:///D:/fno/analysis/intermediate/daily_summary.csv)

---

## 0. GATE VERDICT

| Gate Check | Threshold | Observed Result | Verdict |
|---|---|---|---|
| **1. Close vs F&O `UNDERLYING VALUE` discrepancy** (skipping frozen `BANKNIFTY 2021`) | Stop if median abs `%` diff `> 0.2%` in any year | **`0.000000%`** mean, median, & max across **every year** (`2004–2026`, `4,724` NIFTY + `4,531` BANKNIFTY matched days; `0` days `> 0.5%`) | **PASS** |
| **2a. Weekday F&O coverage within each series' own span** | Stop if `< 99%` | **`100.0000%`** (`NIFTY 50`: `5,429/5,429` in `2004-12-14..2026-12-11`; `NIFTY BANK`: `5,304/5,304` in `2005-06-13..2026-12-11`; `INDIA VIX`: `4,048/4,048` in `2010-07-19..2026-12-11`) | **PASS** |
| **2b. Weekday coverage vs entire `2000-06-12..2026-12-11` F&O calendar** (context note) | `< 99%` if pre-launch/pre-export years included | `NIFTY 50`: `82.78%` (`1,129` pre-`2004-12-14` weekdays outside export window; all `1,129` already populated in `RAW DATA`); `INDIA VIX`: `61.73%` (`2,510` pre-`2010-07-19` weekdays) | **INFO** (pre-export years covered by raw `UNDERLYING VALUE`) |

**Overall Gate Status:** **PASS** (within external export spans, covering 100% of `BANKNIFTY`'s F&O history and 100% of `2018–2025` missing-spot weekdays, with exact `0.000000%` spot discrepancy). **No store files built yet** (awaiting confirmation of the base build prompt specifications referenced by the addendum).

---

## 1. FILE & SCHEMA OVERVIEW (`61` Chunks Across `3` Series)

Supporting intermediate artifacts: [ext_chunk_inventory.csv](file:///D:/fno/analysis/intermediate/ext_chunk_inventory.csv), [ext_column_stats.csv](file:///D:/fno/analysis/intermediate/ext_column_stats.csv), [ext_duplicate_conflicts.csv](file:///D:/fno/analysis/intermediate/ext_duplicate_conflicts.csv).

| Metric | `NIFTY 50` | `NIFTY BANK` | `India VIX` |
|---|---|---|---|
| **Chunk Count & Path** | `22` files (`NIFTY 50-*.csv`) | `22` files (`NIFTY BANK-*.csv`) | `17` files (`hist_india_vix_*.csv`) |
| **Encoding / BOM** | `utf-8-sig` (UTF-8 BOM) | `utf-8-sig` (UTF-8 BOM) | `utf-8-sig` (UTF-8 BOM) |
| **Raw Columns (Trailing Spaces!)** | `Date `, `Open `, `High `, `Low `, `Close `, `Shares Traded `, `Turnover (₹ Cr)` | `Date `, `Open `, `High `, `Low `, `Close `, `Shares Traded `, `Turnover (₹ Cr)` | `Date `, `Open `, `High `, `Low `, `Close `, `Prev. Close `, `Change `, `% Change ` |
| **Cleaned Types** | `DATE`, `DOUBLE` x 4, `BIGINT`, `DOUBLE` | `DATE`, `DOUBLE` x 4, `BIGINT`, `DOUBLE` | `DATE`, `DOUBLE` x 7 |
| **Date Format & Order** | `DD-MMM-YYYY` (`0` parse errors); chunks **descending** | `DD-MMM-YYYY` (`0` parse errors); chunks **descending** | `DD-MMM-YYYY` (`0` parse errors); chunks **ascending** |
| **First / Last Date** | `2004-12-14` .. `2026-12-11` | `2004-12-14` .. `2026-12-11` | `2010-07-19` .. `2026-12-11` (2009 chunk starts Jul 2010) |
| **Raw Rows Across Chunks** | `5,471` | `5,471` | `4,079` |
| **Boundary Duplicate Dates** | `15` dates (`15` extra rows) | `15` dates (`15` extra rows) | `11` dates (`11` extra rows) |
| **Conflicting Duplicates** | **`0`** (100% identical across boundaries) | **`0`** (100% identical across boundaries) | **`0`** (100% identical across boundaries) |
| **Deduplicated Row Count** | **`5,456`** | **`5,456`** | **`4,068`** |

---

## 2. CALENDAR COVERAGE VS F&O TRADING CALENDAR

Supporting files: [ext_calendar_coverage.csv](file:///D:/fno/analysis/intermediate/ext_calendar_coverage.csv), [ext_missing_fno_days.csv](file:///D:/fno/analysis/intermediate/ext_missing_fno_days.csv), [ext_extra_days.csv](file:///D:/fno/analysis/intermediate/ext_extra_days.csv).

| Series | Span Checked | Ext Rows | F&O Weekdays (Covered / Total) | F&O Weekends (Covered / Total) | Missing Weekdays | Missing Weekends | Extra Days Not in F&O |
|---|---|---:|---:|---:|---:|---:|---:|
| **`NIFTY 50`** | `2004-12-14`..`2026-12-11` | 5,456 | `5,429 / 5,429` (**100.00%**) | `25 / 26` (`96.15%`) | **0** | **1** (`2024-03-02` Sat) | **2** (`2019-07-29`, `2022-11-14`) |
| **`NIFTY BANK`** | `2004-12-14`..`2026-12-11` | 5,456 | `5,429 / 5,429` (**100.00%**) | `25 / 26` (`96.15%`) | **0** | **1** (`2024-03-02` Sat) | **2** (`2019-07-29`, `2022-11-14`) |
| **`NIFTY BANK` (F&O life)** | `2005-06-13`..`2026-12-11` | 5,330 | `5,304 / 5,304` (**100.00%**) | `24 / 25` (`96.00%`) | **0** | **1** (`2024-03-02` Sat) | **2** (`2019-07-29`, `2022-11-14`) |
| **`India VIX`** | `2010-07-19`..`2026-12-11` | 4,068 | `4,048 / 4,048` (**100.00%**) | `18 / 19` (`94.74%`) | **0** | **1** (`2024-03-02` Sat) | **2** (`2019-07-29`, `2022-11-14`) |

### Key Calendar Findings
1. **Only 1 Missing F&O Session in Span:** **`2024-03-02` (Saturday)** — an NSE Disaster Recovery (DR) live testing session present in `RAW DATA` (`7,336` F&O rows, `NIFTY` raw `UNDERLYING VALUE = 22,378.40`, `BANKNIFTY = 47,297.50`), absent from all 3 external portal series. Must use the addendum's weekend fallback (`is_special_session=True`, fallback to raw spot).
2. **2 Extra Weekdays Expose Silent Missing Days in `RAW DATA`:** **`2019-07-29` (Mon)** and **`2022-11-14` (Mon)** appear in **all 3** external series with full normal volume (`NIFTY 50` turnover ₹`18,705.92 Cr` and ₹`21,697.66 Cr`), and F&O `PREV CLS` / `CHANGE IN OI` on `2019-07-30` and `2022-11-15` prove F&O actually traded on both dates (`RAW DATA` dropped those 2 days!). Because `store/index_ohlc_vix.parquet` follows the index calendar without forward-filling, those 2 days are legitimately present in the index OHLC/VIX table (`has_fno_gap` / missing F&O flag recommended!).
3. **Pre-External F&O Coverage:** `NIFTY` has `1,129` F&O weekdays (`2000-06-12`..`2004-12-13`) before the `NIFTY 50` external export begins (`100%` of those `1,129` days already have non-null `UNDERLYING VALUE` in `RAW DATA`).

---

## 3. QUALITY, OHLC CONSISTENCY, ZEROS/NEGATIVES & VIX RANGE

### Column-Level Missing, Zeros, Negatives & Value Ranges

| Series | Column | Rows | Empty / Non-Num | Zeros | Negatives | Min | Median | Max |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`NIFTY 50`** | `Open` / `High` / `Low` / `Close` | 5,456 | `0` | `0` | `0` | 1,894.40 (Low) | 8,238.33 (Cls) | 26,373.20 (High) |
| **`NIFTY 50`** | `Shares Traded` / `Turnover (₹ Cr)` | 5,456 | `0` | `0` | `0` | 2,768,292 / 113.99 | 204.80M / 9,081.81 | 1,811.56M / 101,439.00 |
| **`NIFTY BANK`** | `Open` / `High` / `Low` | 5,456 | **`124`** (`2004-12-14`..`2005-06-08`) | `0` | `0` | 3,314.55 (Low) | 18,417.70 (Opn) | 65,193.40 (High) |
| **`NIFTY BANK`** | `Close` | 5,456 | `0` | `0` | `0` | 3,084.60 | 18,056.75 | 64,787.15 |
| **`NIFTY BANK`** | `Shares Traded` / `Turnover (₹ Cr)` | 5,456 | **`8`** (`2017-10` & `2018-03/04`) | `0` | `0` | 376,305 / 25.78 | 62.58M / 2,401.95 | 1,568.14M / 48,724.25 |
| **`India VIX`** | `Open` / `High` / `Low` / `Prev. Close` | 4,068 | `0` | **`2`** (`2021-02-12`, `2021-03-30`) | `0` | 0.00 (86.635 max High) | 16.17 (Opn) | 86.635 (High) |
| **`India VIX`** | `Close` | 4,068 | `0` | `0` | `0` | **`9.15`** | **`16.17`** | **`83.6075`** |
| **`India VIX`** | `Change` / `% Change` | 4,068 | `0` / **`2`** (`NaN` on zero PrevClose) | `24` / `10` | `2,117` / `2,124` | `-12.47` / `-33.92%` | `-0.04` / `-0.235%` | `+23.05` / `+65.69%` |

### OHLC Consistency (`High >= max(O, C, L)` and `Low <= min(O, C, H)`)

- **`NIFTY 50`:** **`0` violations** across all `5,456` rows.
- **`NIFTY BANK`:** **`0` violations** across all `5,332` rows with complete OHLC (`124` pre-F&O rows from `2004-12-14` to `2005-06-08` have blank `Open`, `High`, `Low`, leaving `Parkinson` and `Garman-Klass` variances `NULL` on those 124 rows — all before `BANKNIFTY` F&O launch on `2005-06-13`).
- **`India VIX`:** **`3` OHLC violations** out of `4,068` rows:
  1. `2013-08-22`: `Open=28.09, High=29.86, Low=27.99, Close=27.68` (`Close < Low` by `0.31` pts).
  2. `2021-02-12`: `Open=0.00, High=0.00, Low=0.00, Close=23.045, Prev. Close=0.00` (missing O/H/L coded as `0.00`, causing `High < Close` and `% Change = NaN`).
  3. `2021-03-30`: `Open=0.00, High=0.00, Low=0.00, Close=20.650, Prev. Close=0.00` (same `0.00` coding bug).

### India VIX Units & Range

- **Units:** Annualized 30-day implied volatility expressed in **percentage points** (e.g., `16.17` = `16.17%` annualized volatility, NOT `0.1617`).
- **Close Range (`4,068` days, `2010-07-19`..`2026-12-11`):** Min `9.15` (all-time low), Median `16.17`, Max `83.6075` (COVID crash, Mar 2020; intraday `High` reached `86.6350`, `Low` down to `75.9725` excluding the 2 `0.00` rows).

---

## 4. TOP 10 DAILY MOVES PER SERIES ([ext_top10_moves_nifty.csv](file:///D:/fno/analysis/intermediate/ext_top10_moves_nifty.csv), [banknifty](file:///D:/fno/analysis/intermediate/ext_top10_moves_banknifty.csv), [vix](file:///D:/fno/analysis/intermediate/ext_top10_moves_vix.csv))

| Rank | `NIFTY 50` Date (`% Ret`, Prev -> Close) | `NIFTY BANK` Date (`% Ret`, Prev -> Close) | `India VIX` Date (`% Chg`, Prev -> Close) |
|---:|---|---|---|
| **1** | `2009-05-18` (**+17.74%**, 3671.65 -> 4323.15) | `2009-05-18` (**+18.81%**, 5695.05 -> 6766.55) | `2025-04-07` (**+65.63%**, 13.760 -> 22.790) |
| **2** | `2020-03-23` (**-12.98%**, 8745.45 -> 7610.25) | `2020-03-23` (**-16.73%**, 20317.60 -> 16917.65) | `2015-08-24` (**+64.36%**, 17.115 -> 28.130) |
| **3** | `2008-10-24` (**-12.20%**, 2943.15 -> 2584.00) | `2008-10-24` (**-12.62%**, 4932.40 -> 4310.05) | `2024-08-05` (**+42.23%**, 14.320 -> 20.368) |
| **4** | `2020-04-07` (**+8.76%**, 8083.80 -> 8792.20) | `2008-10-13` (**+11.32%**, 4938.00 -> 5496.75) | `2014-05-16` (**-33.92%**, 36.765 -> 24.293) |
| **5** | `2008-01-21` (**-8.70%**, 5705.30 -> 5208.80) | `2020-04-07` (**+10.51%**, 17249.30 -> 19062.50) | `2016-09-29` (**+33.24%**, 13.848 -> 18.450) |
| **6** | `2020-03-12` (**-8.30%**, 10458.40 -> 9590.15) | `2020-03-12` (**-9.50%**, 26487.80 -> 23971.15) | `2020-02-28` (**+30.79%**, 17.765 -> 23.235) |
| **7** | `2020-03-16` (**-7.61%**, 9955.20 -> 9197.40) | `2008-07-23` (**+9.48%**, 5793.70 -> 6343.15) | `2020-03-12` (**+30.45%**, 31.555 -> 41.163) |
| **8** | `2008-10-31` (**+6.99%**, 2697.05 -> 2885.60) | `2013-09-05` (**+9.46%**, 8845.75 -> 9682.40) | `2022-02-24` (**+30.31%**, 24.543 -> 31.983) |
| **9** | `2008-01-25` (**+6.95%**, 5033.45 -> 5383.35) | `2009-03-30` (**-8.42%**, 4406.80 -> 4035.70) | `2019-05-23` (**-29.77%**, 27.633 -> 19.405) |
| **10** | `2006-05-18` (**-6.77%**, 3635.10 -> 3388.90) | `2008-07-29` (**-8.40%**, 5919.15 -> 5422.15) | `2024-06-05` (**-29.40%**, 26.748 -> 18.885) |

---

## 5. CROSS-CHECK: EXTERNAL CLOSE VS F&O `UNDERLYING VALUE`

Comparison run across all non-null, non-frozen F&O `UNDERLYING VALUE` days (`BANKNIFTY 2021` skipped due to frozen `34,684.0` value). Full yearly table in [ext_vs_fno_underlying_by_year.csv](file:///D:/fno/analysis/intermediate/ext_vs_fno_underlying_by_year.csv).

| Year | `NIFTY` Matched Days | `NIFTY` Mean / Med / Max Abs `%` Diff | `BANKNIFTY` Matched Days | `BANKNIFTY` Mean / Med / Max Abs `%` Diff | Days `> 0.5%` |
|---|---:|---|---:|---|---:|
| `2004` | 14 | `0.0000` / `0.0000` / `0.0000` | — | — (pre-F&O launch) | 0 |
| `2005` | 251 | `0.0000` / `0.0000` / `0.0000` | 139 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2006`..`2012` (per yr) | 243–252 | `0.0000` / `0.0000` / `0.0000` | 243–252 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2013`..`2017` (per yr) | 243–248 | `0.0000` / `0.0000` / `0.0000` | 243–248 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2018` | 150 | `0.0000` / `0.0000` / `0.0000` | 150 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2019` | 198 | `0.0000` / `0.0000` / `0.0000` | 198 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2020` | 136 | `0.0000` / `0.0000` / `0.0000` | 136 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2021` | 69 | `0.0000` / `0.0000` / `0.0000` | *(skipped)* | *(frozen at `34,684.0` in raw F&O)* | 0 |
| `2022` | 106 | `0.0000` / `0.0000` / `0.0000` | 106 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2023` | 176 | `0.0000` / `0.0000` / `0.0000` | 176 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2024` | 178 | `0.0000` / `0.0000` / `0.0000` | 178 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2025` | 245 | `0.0000` / `0.0000` / `0.0000` | 246 | `0.0000` / `0.0000` / `0.0000` | 0 |
| `2026` | 234 | `0.0000` / `0.0000` / `0.0000` | 234 | `0.0000` / `0.0000` / `0.0000` | 0 |
| **Total** | **4,724** | **`0.0000` / `0.0000` / `0.0000`** | **4,531** | **`0.0000` / `0.0000` / `0.0000`** | **0** |

- **Exact Point-Level Identity:** Across all `4,724` `NIFTY` matched days and `4,531` `BANKNIFTY` matched days (`2004–2026`), `max |ext_close - fno_und| = 0.0` points (`0` differences).
- **Days Differing by `> 0.5%`:** **`0`** (none; [ext_vs_fno_outliers_gt_0_5pct.csv](file:///D:/fno/analysis/intermediate/ext_vs_fno_outliers_gt_0_5pct.csv) is empty).
