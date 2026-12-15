# Indian F&O & NSE Portal Data Audit Report

**Audit Date:** 2026-12-14  
**Workspace Audited:** `D:\fno` (`354` files, `4,065,744,311` bytes / `3,877.40 MB` / `3.7865 GB`)  
**Primary Artifacts:** [schema_map.csv](file:///D:/fno/analysis/schema_map.csv) | Intermediate CSVs in [analysis/intermediate/](file:///D:/fno/analysis/intermediate/)

---

## 1. INVENTORY

### Folder Tree

```text
D:\fno\
├── Cash Segment (Equities)\
│   ├── AdvancesDeclines in Cash Segment\                  (1 file, 4,171 B)
│   ├── Daily FPI  DII Trading Activity - NSE\             (11 files, 3,443 B total)
│   └── Daily FPI  DII Trading Activity - NSE + BSE + MSEI\ (11 files, 3,447 B total)
├── Equity Derivatives\
│   ├── Category-wise Share of OI (%)\                     (1 file, 6,998 B)
│   ├── Category-wise Share of Turnover (%)\               (1 file, 8,068 B)
│   ├── Instrument-wise Turnover in Index Derivatives (%)\ (1 file, 5,884 B)
│   └── Settlement Statistics (Product-wise Settlement Data)\ (1 file, 11,160 B)
├── India VIX\                                             (0 files — EMPTY DIRECTORY)
├── Indices & Benchmarks Analysis\
│   ├── Daily Volatility of Major Indices (%)\             (1 file, 4,273 B)
│   └── Key equity Indices-Price data\                     (2 files, 9,742 B total)
└── RAW DATA\
    └── FNO_2000\ .. FNO_2026\                             (27 folders x 12 files = 324 files, 3,877.34 MB)
```

Note on expected datasets mentioned in context:
- `India VIX\` exists as a folder but contains **0 files**.
- **Component stocks** export is **ABSENT** (no folder or file exists in `D:\fno`).
- Full file-by-file metadata for all 354 files is saved in [inventory_all_files.csv](file:///D:/fno/analysis/intermediate/inventory_all_files.csv) and [fno_file_profiles.csv](file:///D:/fno/analysis/intermediate/fno_file_profiles.csv).

### Category & Year Summary

| Category / Scope | Files | Non-Empty | Total Size | Data Rows | Delimiter | Encoding / BOM / EOL | Date Range | Frequency |
|---|---:|---:|---:|---:|---|---|---|---|
| `RAW DATA\FNO_2000..2026` | 324 | 319 | 3,877.34 MB | 31,993,854 | `,` | `utf-8` / No BOM / `LF` | `2000-06-12` .. `2026-12-11` | Daily rows in monthly CSVs |
| Portal Exports (non-RAW) | 30 | 28* | 0.0545 MB (57,186 B) | 855* | `,` | `utf-8-sig` / UTF-8 BOM (`EF BB BF`) / `CRLF` | `Apr 2016` .. `2026-2027` | Monthly (6 files) / Annual (22) / Blank (2) |
| **Total Workspace** | **354** | **347** | **3,877.40 MB** | **31,994,709** | `,` | Mixed (`utf-8` vs `utf-8-sig`) | `2000-06-12` .. `2026-12-11` | — |

\*The 2 `Key equity Indices-Price data` files are 4,871 B each (141 lines) with a header + 140 empty quoted rows (`""`), yielding **0 non-empty data rows**.

### RAW DATA Annual File Breakdown (`FNO_2000` – `FNO_2026`)

| Year | Files (Active) | Size (MB) | Data Rows | Trading Days | Flags / Notes |
|---|---:|---:|---:|---:|---|
| 2000 | 12 (7) | 0.05 | 388 | 141 | `JAN..MAY` are **0 bytes** (pre-launch; F&O launched `2000-06-12`) |
| 2001 | 12 (12) | 3.44 | 30,241 | 248 | `2001-07-23` has only `15` rows (partial/truncated day) |
| 2002 | 12 (12) | 10.65 | 91,673 | 251 | `2002-11-20` has `65` null `MARKET LOT` rows |
| 2003 | 12 (12) | 18.61 | 160,600 | 254 | Includes `37` `FUTINT` rows (`Jun-Aug 2003`) |
| 2004 | 12 (12) | 20.39 | 176,011 | 254 | Complete 12 monthly files |
| 2005 | 12 (12) | 26.00 | 222,416 | 251 | `BANKNIFTY` launched `2005-06-13` |
| 2006 | 12 (12) | 29.01 | 246,497 | 250 | Rows unsorted by date inside `2006_DECEMBER` |
| 2007 | 12 (12) | 39.29 | 333,194 | 249 | Complete 12 monthly files |
| 2008 | 12 (12) | 41.18 | 350,999 | 246 | `MINIFTY` launched `2008-01-01` |
| 2009 | 12 (12) | 45.61 | 387,417 | 243 | `2009-05-18` circuit halt (`440` rows) |
| 2010 | 12 (12) | 55.73 | 470,419 | 252 | `CA/PA` -> `CE/PE` transition `Oct-Dec 2010` |
| 2011 | 12 (12) | 63.79 | 540,789 | 247 | `1,523` duplicate key rows on `2011-01-03` |
| 2012 | 12 (12) | 70.27 | 595,143 | 251 | 4 Saturday DR/test sessions |
| 2013 | 12 (12) | 82.89 | 702,443 | 250 | `LT` split causes 4 `qty_not_mult_lot` rows on `2013-07-10` |
| 2014 | 12 (12) | 99.36 | 836,001 | 244 | `INDIAVIX` `FUTIVX` launched `2014-02-26` |
| 2015 | 12 (12) | 113.15 | 951,674 | 248 | `3,179` `OPTIDX` `oi_not_mult_lot` during lot transition |
| 2016 | 12 (12) | 121.48 | 1,021,019 | 247 | `BANKNIFTY` weekly options begin `2016-05-27` (`2016-06-02` exp) |
| 2017 | 12 (12) | 148.89 | 1,247,200 | 248 | Complete 12 monthly files |
| 2018 | 12 (12) | 174.73 | 1,463,894 | 246 | `UNDERLYING VALUE` nulls jump to ~40% on indices |
| 2019 | 12 (12) | 184.00 | 1,538,857 | 244 | `NIFTY` weekly options begin `2019-02-11` (`2019-02-14` exp) |
| 2020 | 12 (12) | 194.32 | 1,607,986 | 252 | `2020-02-06`: expiry-day `SETTLE PRICE` switches to underlying |
| 2021 | 12 (12) | 274.46 | 2,252,205 | 248 | `FINNIFTY` launched; **all 248 `BANKNIFTY` days frozen at `34684.0`** |
| 2022 | 12 (12) | 341.51 | 2,809,720 | 247 | `MIDCPNIFTY` launched; `2022-10-27` has `7,009` null `MARKET LOT` rows |
| 2023 | 12 (12) | 369.41 | 3,030,215 | 246 | Multiple expiry weekday shifts (`BANKNIFTY`, `MIDCPNIFTY`) |
| 2024 | 12 (12) | 425.56 | 3,446,908 | 249 | Weekly `BANKNIFTY`/`FINNIFTY`/`MIDCPNIFTY` stopped Nov 2024 |
| 2025 | 12 (12) | 455.04 | 3,685,736 | 249 | All indices switch to Tue expiry (`Sep 2025`); `UNDERLYING VALUE` 100% clean post-Sep 23 |
| 2026 | 12 (12) | 468.54 | 3,794,209 | 234 | `FNO_2026_DECEMBER.csv` partial (`2026-12-01`..`2026-12-11`, 9 trading days) |

### Portal Exports Per-File Inventory (`30` files — full details in [portal_files_audit.csv](file:///D:/fno/analysis/intermediate/portal_files_audit.csv))

| Relative Path (abbreviated) | Size (B) | Non-Empty Rows | Cols | Date/Period Range | Freq | Flags |
|---|---:|---:|---:|---|---|---|
| `Cash Segment.../NSE_advanceDeclines_Monthly_2026-12-14.csv` | 4,171 | 128 | 4 | `Apr 2016` .. `Nov 2026` | Monthly | UTF-8 BOM, CRLF |
| `Cash Segment.../NSE_dailyFiiDiiNse_*.csv` (11 files) | 313 each | 4 each | 5 | `2025-2026` .. `2026-2027` | **Annual** (FY) | **All 11 byte-identical**; mislabelled `daily` |
| `Cash Segment.../NSE_dailyFiiDiiNseBseMsei_*.csv` (7 files: `(1),(2),(3),(6),(7),(9),(10)`) | 313 each | 4 each | 5 | `2025-2026` .. `2026-2027` | **Annual** (FY) | **7 byte-identical**; `2025-26` DII=`3263400.3` |
| `Cash Segment.../NSE_dailyFiiDiiNseBseMsei_*.csv` (4 files: base, `(4),(5),(8)`) | 314 each | 4 each | 5 | `2025-2026` .. `2026-2027` | **Annual** (FY) | **4 byte-identical**; conflicts with 313 B group (`3247485.78`) |
| `Equity Derivatives/.../NSE_categoryWiseOi_Monthly_2026-12-14.csv` | 6,998 | 128 | 6 | `Apr 2016` .. `Nov 2026` | Monthly | `496` numeric cells have leading/trailing spaces |
| `Equity Derivatives/.../NSE_categoryWiseTurnover_Monthly_2026-12-14.csv` | 8,068 | 128 | 6 | `Apr 2016` .. `Nov 2026` | Monthly | UTF-8 BOM, CRLF |
| `Equity Derivatives/.../NSE_indexDerivativesNse_Monthly_2026-12-14.csv` | 5,884 | 128 | 5 | `Apr 2016` .. `Nov 2026` | Monthly | `Nov 2026` duplicates `Oct 2026`; 3 months don't sum to 100% |
| `Equity Derivatives/.../NSE_settlement_statistics_Monthly_2026-12-14.csv` | 11,160 | 127 | 7 | `Apr-2016` .. `Oct-2026` | Monthly | `Jan-2017` Fut==Opt bug; `Apr-2018` SGF=0; `Jan-2020` sum diff |
| `Indices.../Daily Volatility.../NSE_dailyVolaitility_Monthly_2026-12-14.csv` | 4,273 | 128 | 4 | `Apr 2016` .. `Nov 2026` | Monthly | Filename typo (`Volaitility`); monthly values |
| `Indices.../Key equity Indices-Price data/*.csv` (2 files: base & `(1)`) | 4,871 each | **0** (140 blank) | 11 | **NONE** | Daily (empty) | **2 byte-identical empty exports** (`""` x 140 rows) |

### Duplicate, Empty, and Truncated Files Summary ([duplicate_files.csv](file:///D:/fno/analysis/intermediate/duplicate_files.csv))

- **Duplicate SHA-256 Groups (5 groups, 29 files total):**
  1. `15b4efb5...`: `11` identical `313 B` files in `Daily FPI  DII Trading Activity - NSE\`.
  2. `913116c6...`: `7` identical `313 B` files in `Daily FPI  DII Trading Activity - NSE + BSE + MSEI\`.
  3. `d1a160c0...`: `4` identical `314 B` files in `Daily FPI  DII Trading Activity - NSE + BSE + MSEI\` (differ from the 7-file group on `2025-2026` values!).
  4. `e3b0c442...`: `5` identical `0 B` empty files (`FNO_2000_JANUARY.csv` .. `FNO_2000_MAY.csv`).
  5. `ce5f8d61...`: `2` identical `4,871 B` empty-row files in `Key equity Indices-Price data\`.
- **Truncated / Partial Files:** `FNO_2026_DECEMBER.csv` ends at `2026-12-11` (`9` trading days, snapshot cutoff); `2001-07-23` inside `FNO_2001_JULY.csv` drops to `15` rows vs `153–185` on adjacent days; **0** F&O files had unterminated EOF lines, embedded headers, bad column counts, or non-UTF8 bytes.

---

## 2. F&O SCHEMA EVOLUTION

### Header Signatures ([header_signatures.csv](file:///D:/fno/analysis/intermediate/header_signatures.csv))

All `324` F&O files collapse into just **two** header signatures (all non-empty files were pre-normalized to a single unified 20-column portal/archive export format — no raw NSE UDiFF or legacy bhavcopy header differences appear on disk):

1. **`SIG_1` (5 files, `2000-01` to `2000-05`, 0 bytes, 0 columns):** Completely empty files (`FNO_2000_JANUARY.csv` .. `MAY.csv`).
2. **`SIG_2` (319 files, `2000-06-12` to `2026-12-11`, `31,993,854` rows, 20 columns):**
   - **Columns (20):** `"INSTRUMENT"`, `"SYMBOL"`, `"EXPIRY DT"`, `"STRIKE PRICE"`, `"OPTION TYPE"`, `"MARKET TYPE"`, `"OPENING PRICE"`, `"TRADE HIGH PRICE"`, `"TRADE LOW PRICE"`, `"CLOSING PRICE"`, `"LAST TRADED PRICE"`, `"PREV CLS"`, `"SETTLE PRICE"`, `"TOT TRADED QTY"`, `"TOT TRADED VAL"`, `"OPEN INT"`, `"CHANGE IN OI"`, `"MARKET LOT"`, `"TIMESTAMP"`, `"UNDERLYING VALUE"`.
   - **Date Format:** `100%` of all `31,993,854` rows in both `TIMESTAMP` and `EXPIRY DT` strictly match `DD-MMM-YY` (`^[0-9]{2}-[A-Z]{3}-[0-9]{2}$`, `0` exceptions in [fno_format_patterns.csv](file:///D:/fno/analysis/intermediate/fno_format_patterns.csv)). Note that 2-digit years span `00` (`2000`) through `31` (`2031`, long-dated NIFTY options); parsers must pivot 2-digit years cleanly (e.g. `1970–2069`). Note also that rows inside monthly files are **not guaranteed sorted chronologically** (observed from `2006_DECEMBER` and heavily in `2021–2026`).
   - **Instrument & Option-Type Codes ([fno_instrument_codes.csv](file:///D:/fno/analysis/intermediate/fno_instrument_codes.csv)):**
     - `FUTIDX`: `60,927` (`XX`) + `5` (`FF`, `2002-11-20`..`2004-07-06`), `2000-06-12`..`2026-12-11`.
     - `FUTSTK`: `2,415,622` (`XX`) + `355` (`FF`, `2002-11-20`..`2005-05-26`), `2001-11-09`..`2026-12-11`.
     - `FUTINT`: `37` (`XX`), `2003-06-24`..`2003-08-26` (all `37` have NULL `UNDERLYING VALUE`).
     - `FUTIVX`: `452` (`XX`), `2014-02-26`..`2016-10-17` (India VIX futures).
     - `OPTIDX`: `1,815,411` (`CE`) + `1,844,863` (`PE`), `2001-06-04`..`2026-12-11`.
     - `OPTSTK`: `1,085,545` (`CA`) + `566,822` (`PA`) from `2001-07-02`..`2010-12-30`; `12,740,063` (`CE`) + `11,463,752` (`PE`) from `2010-10-29`..`2026-12-11`.
     - `MARKET TYPE`: strictly `'N'` across all `31,993,854` rows.
   - **Strike Representation:** Numeric (`0` non-numeric rows); `0` for all futures, positive INR/index-points for all options.
   - **Units of Quantity & Value Columns ([fno_units_by_year_instrument.csv](file:///D:/fno/analysis/intermediate/fno_units_by_year_instrument.csv)):**
     - `TOT TRADED QTY` and `OPEN INT` are in **shares / underlying units** (`qty = contracts * market_lot`) across all years `2000–2026`.
     - `TOT TRADED VAL` is strictly in **RUPEES (INR)**, NOT lakhs across every year `2000–2026`: for futures, median `val / (qty * settle_px)` is `0.9990–1.0020`; for options, median `val / (qty * (strike + settle_px))` is **`1.00000`–`1.00020`** (proving `TOT TRADED VAL` is **contract notional turnover** `(Strike + Premium) * Qty`, NOT premium turnover!).
   - **`UNDERLYING VALUE`:** Present as column 20, but has **`1,628,443` NULLs (`5.09%`)**, is hard-frozen at `34,684.0` for `BANKNIFTY` across all 248 days of `2021`, and contains corporate-action/split-adjusted prices for `FUTSTK`/`OPTSTK` in Eras 1–4 (`38%–67%` median gap vs futures close!).

### Behavioral / Convention Change Dates (Within Unified `SIG_2`)

| Effective Date | Scope | Observed Change |
|---|---|---|
| `2000-06-12` | All F&O | First non-empty file (`FNO_2000_JUNE.csv`), `FUTIDX` (`NIFTY`) |
| `2001-06-04` | `OPTIDX` | Index options (`NIFTY` `CE/PE`) begin |
| `2001-07-02` / `2001-11-09` | Equities | `OPTSTK` (`CA/PA`) begins `2001-07-02`; `FUTSTK` begins `2001-11-09` |
| `2002-11-20` .. `2005-05-26` | Futures | `360` futures rows (`355 FUTSTK`, `5 FUTIDX`) carry anomalous `OPTION TYPE = FF` |
| `2003-06-24` .. `2003-08-26` | Rates | `37` `FUTINT` rows appear (`UNDERLYING VALUE` always NULL) |
| `2010-10-29` .. `2010-12-30` | `OPTSTK` | Transition from American (`CA/PA`) to European (`CE/PE`); pure `CE/PE` from `2011-01-03` |
| `2014-02-26` .. `2016-10-17` | `FUTIVX` | `452` `INDIAVIX` futures rows appear |
| `2020-02-06` | `OPTIDX`/`OPTSTK` | Option expiry-day `SETTLE PRICE` switches from `0.00` (all pre-`2020-01-30`) to underlying settlement level |
| `2025-09-15` / `2025-09-23` | `UNDERLYING VALUE` | `FINNIFTY` (`2025-09-15`) & `MIDCPNIFTY` (`2025-09-23` last null) join `NIFTY`/`BANKNIFTY` with 100% populated `UNDERLYING VALUE` |

### Canonical Schema Mapping Summary (Full 21-row table in [schema_map.csv](file:///D:/fno/analysis/schema_map.csv))

| Raw Header (`SIG_2`) | Canonical Column | Canonical Type | Units | Key Behavioral Rule |
|---|---|---|---|---|
| `INSTRUMENT` | `instrument` | `VARCHAR` (dict) | code | `FUTIDX`/`OPTIDX`/`FUTSTK`/`OPTSTK`/`FUTINT`/`FUTIVX` |
| `SYMBOL` | `symbol` | `VARCHAR` (dict) | ticker | `598` unique symbols |
| `EXPIRY DT` | `expiry_date` | `DATE` | ISO date | Raw `DD-MMM-YY`; `2000`–`2031` |
| `STRIKE PRICE` | `strike_price` | `DOUBLE` / `DECIMAL(12,2)` | INR/pts | `0` for futures |
| `OPTION TYPE` | `option_type` | `VARCHAR` (dict) | code | Map `FF`->`XX` on `FUT*`; preserve `CA/PA` vs `CE/PE` |
| `MARKET TYPE` | `market_type` | `VARCHAR` (dict) | code | Always `'N'` |
| `OPENING/HIGH/LOW/CLOSING/LTP/PREV CLS/SETTLE PRICE` | `open_price`..`settle_price` | `DOUBLE` | INR/pts | Check `zero_high/low` & expiry `settle_price` regime (`2020-02-06`) |
| `TOT TRADED QTY` / `OPEN INT` / `CHANGE IN OI` | `volume_qty` / `open_interest_qty` / `chg_oi_qty` | `BIGINT` | shares/units | `volume_qty > 0` always; `chg_oi_qty` signed |
| `TOT TRADED VAL` | `turnover_inr` | `DOUBLE` | INR | Notional `(strike+prem)*qty` for options |
| `MARKET LOT` | `market_lot` | `INTEGER` | units/lot | `7,074` nulls (`2002-11-20` & `2022-10-27`) |
| `TIMESTAMP` | `trade_date` | `DATE` | ISO date | Raw `DD-MMM-YY` |
| `UNDERLYING VALUE` | `underlying_spot` | `DOUBLE` | INR/pts | Nullable (`1.63M`); `2021` `BANKNIFTY` frozen; stock split mismatch |

### Sample Rows (Max 5 per File Type)

**`RAW DATA` (`SIG_2`, `2000-06-12` and `2026-12-01` samples):**
```text
FUTIDX,NIFTY,29-JUN-00,0,XX,N,1461,1472,1451,1452.75,1451,1500,1451.15,12400,18120380,4000,4000,200,12-JUN-00,1440.4
FUTIDX,NIFTY,27-JUL-00,0,XX,N,1478,1478,1470,1478.00,1470,1500,1470.00,2800,4119600,2800,2800,200,12-JUN-00,1440.4
OPTSTK,ABIRLANUVO,31-OCT-13,1100,PE,N,0.40,0.40,0.40,0.40,0.40,9.85,0.40,750,825300.0,250,-750,250,01-OCT-13,1248
FUTSTK,360ONE,29-DEC-26,0,XX,N,1239.2,1248.3,1225.9,1231.4,1233.1,1236.05,1231.40,383500,474062000,4790500,63000,500,01-DEC-26,1223
FUTSTK,360ONE,25-JAN-27,0,XX,N,1231.4,1238.0,1222.0,1229.0,1227.7,1233.45,1229.00,9500,11698050,107500,1000,500,01-DEC-26,1223
```

---

## 3. COVERAGE AND CALENDAR

- **Total Unique Trading Days:** `6,589` (`2000-06-12` to `2026-12-11`), saved daily in [daily_summary.csv](file:///D:/fno/analysis/intermediate/daily_summary.csv) and annually in [calendar_by_year.csv](file:///D:/fno/analysis/intermediate/calendar_by_year.csv).
- **Missing Months:** `Jan 2000` – `May 2000` (`5` empty 0-byte files prior to launch); `0` missing months from `Jun 2000` through `Dec 2026`.
- **Cross-File Date Integrity:** `0` cross-file month/year leaks ([cross_file_date_leaks.csv](file:///D:/fno/analysis/intermediate/cross_file_date_leaks.csv)) and `0` dates appearing in more than one file.
- **Trading Days vs Weekdays:** Across all full years (`2001–2025`), trading days range from `243` (`2009`) to `254` (`2003`, `2004`), with `10–19` non-trading weekdays per year (consistent with NSE's ~12–18 public holidays annually). Partial years: `2000` has `141` days (`145` weekdays from `Jun 12`), `2026` has `234` days (`247` weekdays through `Dec 11`).
- **Calendar Gaps >= 5 Calendar Days (`11` instances in [calendar_long_gaps.csv](file:///D:/fno/analysis/intermediate/calendar_long_gaps.csv)):** All `11` are `5`-day (`10` cases) or `6`-day (`2014-10-01` -> `2014-10-07`: Gandhi Jayanti + Dussehra + Eid) holiday clusters spanning a weekend; **0** unexplained multi-day market outages exist.
- **Special Sessions (`31` Weekend Days in [special_and_anomalous_days.csv](file:///D:/fno/analysis/intermediate/special_and_anomalous_days.csv)):** `24` Saturdays and `7` Sundays across `2003–2026`, including Diwali Muhurat trading (`2006-10-21` Sat, `2009-10-17` Sat, `2013-11-03` Sun, `2016-10-30` Sun, `2019-10-27` Sun, `2020-11-14` Sat, `2023-11-12` Sun, `2026-11-08` Sun), Union Budget sessions (`2015-02-28` Sat, `2020-02-01` Sat, `2025-02-01` Sat, `2026-02-01` Sun), and exchange DR/live sessions (`2012-01-07`, `2012-03-03`, `2012-04-28`, `2012-09-08`, `2014-03-22`, `2024-01-20`, `2024-03-02`, `2024-05-18`).
- **Rows Per Day by Year & Unexplained Drops ([unexplained_row_drops.csv](file:///D:/fno/analysis/intermediate/unexplained_row_drops.csv)):**
  - Median daily rows grew monotonically from `3.0` (`2000`) -> `35.5` (`2001`) -> `1,812.5` (`2010`) -> `3,799.0` (`2016`) -> `8,742.0` (`2021`) -> `15,343.5` (`2026`).
  - Only `8` days across `2001–2026` dropped below 55% of their local 21-day median (`<45%` in 2001+):
    - **Unexplained data drop:** **`2001-07-23` (Mon)** has only `15` rows (`9` index, `6` stock; `154,600` qty) vs `153` on `2001-07-20` and `179` on `2001-07-24`.
    - **Explained event/short sessions (7 days `>= 2002`):** `2009-05-18` Mon (`440` rows, `33.6%` of median — post-election `+17.74%` upper circuit market halt); `2010-11-05` Fri (`1,155`), `2011-10-26` Wed (`1,169`), `2016-10-30` Sun (`2,051`), `2018-11-07` Wed (`3,142`) — all 4 are 1-hour Diwali Muhurat sessions; `2012-01-07` Sat (`1,156`) & `2012-04-28` Sat (`1,051`) — short Saturday special sessions.

---

## 4. DATA QUALITY (Reported per Era)

We segment the dataset into **5 empirical eras** (derived in Section 9):
- **Era 1 (`2000-06-12` .. `2010-12-31`):** Early monthly & American `CA/PA` stock options
- **Era 2 (`2011-01-03` .. `2016-05-26`):** Pure European `CE/PE`, monthly-only indices
- **Era 3 (`2016-05-27` .. `2019-02-08`):** `BANKNIFTY` weekly options launch
- **Era 4 (`2019-02-11` .. `2024-11-27`):** Multi-index weekly boom (`NIFTY`, `FINNIFTY`, `MIDCPNIFTY`)
- **Era 5 (`2024-11-28` .. `2026-12-11`):** Post-SEBI single-weekly rationalization & Tuesday expiry standardization

### Core Quality Metrics per Era ([quality_by_era.csv](file:///D:/fno/analysis/intermediate/quality_by_era.csv), [duplicate_keys_by_era.csv](file:///D:/fno/analysis/intermediate/duplicate_keys_by_era.csv))

| Metric | Era 1 (2000–10) | Era 2 (2011–16) | Era 3 (2016–19) | Era 4 (2019–24) | Era 5 (2024–26) | Total / Notes |
|---|---:|---:|---:|---:|---:|---|
| Total Rows | 2,469,855 | 4,014,688 | 3,517,937 | 14,196,439 | 7,794,935 | **31,993,854** |
| Trading Days | 2,639 | 1,338 | 672 | 1,434 | 506 | **6,589** |
| Null `MARKET LOT` | 65 | 0 | 0 | 7,009 | 0 | `7,074` (`2002-11-20` & `2022-10-27`) |
| Null `UNDERLYING VALUE` | 91,544 (3.71%) | 190,146 (4.74%) | 117,662 (3.34%) | 1,145,454 (8.07%) | 83,637 (1.07%) | **1,628,443 (5.09%)** |
| Null in Other 18 Cols | 0 | 0 | 0 | 0 | 0 | `0` across all 18 cols |
| Zero `OPEN` / `HIGH,LOW` | 511 / 464 | 2,554 / 2,554 | 1,001 / 1,001 | 446 / 446 | 71 / 71 | `4,583` / `4,536` |
| Zero `PREV CLS` / `LTP` | 12,670 / 89 | 0 / 521 | 0 / 155 | 0 / 85 | 0 / 16 | `12,670` / `766` |
| Zero `SETTLE PRICE` | 72,859 | 147,949 | 152,679 | 278,548 | 71,821 | Eras 1–3 expiry=0; Era 5 deep-OTM=0 |
| Zero `TOT TRADED QTY` / `VAL` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | **0 zero-volume rows** |
| Zero `OPEN INT` (with vol>0) | 26,252 | 27,737 | 18,715 | 59,194 | 18,844 | `150,742` intraday closed-out contracts |
| Illegal Negatives (all except `chg_oi`) | 0 | 0 | 0 | 0 | 0 | `chg_oi < 0`: `11,344,057` valid reductions |
| Duplicate Keys (groups / extra rows) | 0 / 0 | **1,523 / 1,523** | 0 / 0 | 0 / 0 | 0 / 0 | All `1,523` on `2011-01-03` |
| `HIGH < LOW` | 0 | 0 | 0 | 0 | 0 | `0` |
| `CLOSE` outside `[LOW, HIGH]` | 1,137 | 5,431 | 2,452 | 1,554 | 317 | `10,891` (zero-OHLC rows + closing auction) |
| `OPEN` outside `[LOW, HIGH]` | 47 | 0 | 0 | 0 | 0 | `47` |
| `QTY % LOT != 0` | 216 (`DRREDDY` '01) | 4 (`LT` '13) | 0 | 0 | 0 | `220` corporate-action lot revisions |
| `OI % LOT != 0` | 234 | 6,315 | 6,470 | 7,612 | 27,921 | `48,552` legacy OI across lot changes |
| `CHG_OI` vs `OI(t)-OI(t-1)` mismatch (NIFTY+BNK) | 169 (0.083%) | 0 (0.000%) | 0 (0.000%) | 3,324 (0.208%) | 361 (0.051%) | `3,854` (`96%` consecutive-day revisions) |

Additional critical quality anomalies discovered:
- **`BANKNIFTY` Frozen `UNDERLYING VALUE` in `2021`:** Across **all 248 trading days of `2021`**, `BANKNIFTY` `UNDERLYING VALUE` is stuck at **`34,684.0`** (`1` distinct value, `183` days where `FUTIDX` close deviates by `>2%`, peaking at `19.25%`!) — see [index_underlying_health_by_year.csv](file:///D:/fno/analysis/intermediate/index_underlying_health_by_year.csv).
- **`FUTSTK` / `OPTSTK` Split-Adjusted Backfill Mismatch:** In Eras 1–4, `UNDERLYING VALUE` on single stocks diverges from `FUTSTK` `CLOSING PRICE` by `>25%` on **`53.7%`–`71.9%`** of rows (`38.1%`–`66.7%` median relative gap) due to split/bonus-adjusted spot values paired with unadjusted F&O strikes/prices (`1` row >25% in Era 5, `0.63%` median gap).

### Lot Size & Strike Spacing History ([index_lot_size_history.csv](file:///D:/fno/analysis/intermediate/index_lot_size_history.csv), [index_strike_spacing_by_year.csv](file:///D:/fno/analysis/intermediate/index_strike_spacing_by_year.csv))

During every lot revision, **old and new lot sizes coexist** in `MARKET LOT` for 1–2 months until existing expiries roll off:
- **`NIFTY` Lot Size:** `200` (`2000-06-12`..`2005-03-31`) -> `100` (`2005-04-01`..`2007-02-22`) -> `50` (`2007-02-23`..`2014-10-30`) -> `25` (`2014-10-31`..`2015-08-27`) -> `75` (`2015-08-28` mix; pure `2015-10-30`..`2021-04-29`) -> `50` (`2021-04-30` mix; pure `2021-06-25`/`07-23`..`2024-04-25`) -> `25` (`2024-04-26`..`2024-11-21`/`28`) -> `75` (`2024-11-22` mix; pure `2025-01-31`..`2025-10-28`) -> **`65`** (`2025-10-29` mix; pure `2025-12-31`..`2026-12-11`).
- **`BANKNIFTY` Lot Size:** `100` (`2005-06-13`..`2007-02-22`) -> `50` (`2007-02-23`..`2007-12-27`) -> `25` (`2007-12-28`..`2009-01-09`) -> `50` (`2009-02-27`..`2010-04-29`) -> `25` (`2010-04-30`..`2015-08-27`) -> `30` (`2015-10-30`..`2016-04-28`) -> `40` (`2016-07-01`..`2018-10-25`) -> `20` (`2018-10-26`..`2020-04-30`) -> `25` (`2020-06-26`..`2023-04-27`) -> `15` (`2023-06-30`..`2024-11-27`) -> `30` (`2025-01-31`..`2025-04-24`) -> `35` (`2025-06-27`..`2025-10-28`) -> **`30`** (`2025-12-31`..`2026-12-11`).
- **Strike Spacing (Near-Expiry ATM Modal Step):**
  - `NIFTY`: `20` (`2001`) -> `10` (`2002–2006`) -> `50` (`2007–2008`) -> `100` (`2009–2013`) -> **`50`** (`2014–2026`).
  - `BANKNIFTY`: `20` (`2005`) -> **`100`** (`2007–2026`, with `50` min step observed in `2008–2009`).
  - `FINNIFTY`: `100` (`2021–2022`) -> **`50`** (`2023–2026`). `MIDCPNIFTY`: `500` (`2022`) -> **`25`** (`2023–2026`).

### Four Hypothesis Tests (Full Eras + Sample Months: `2007-10`, `2013-10`, `2017-10`, `2022-10`, `2025-10`)

| Hypothesis | Era 1 (`2007-10`) | Era 2 (`2013-10`) | Era 3 (`2017-10`) | Era 4 (`2022-10`) | Era 5 (`2025-10`) | Overall Verdict |
|---|---|---|---|---|---|---|
| **(a) Expiry-day `SETTLE` = `UNDERLYING`?** | **FALSE**: `69,233/69,409` (`99.7%`) = `0.0`; `0` = und (Sample: `1,046/1,046` = `0.0`) | **FALSE**: `144,793/144,793` (`100%`) = `0.0`; `0` = und (Sample: `2,180/2,180` = `0.0`) | **FALSE**: `152,101/152,101` (`100%`) = `0.0`; `0` = und (Sample: `5,063/5,063` = `0.0`) | **MIXED** (split `2020-02-06`): `67,790`=`0.0` (pre-Feb '20); `61,271` = und (Sample `2022-10`: `0`=`0.0`, `354` `OPTIDX` = und, rest `OPTSTK` split mismatch) | **TRUE**: `0`=`0.0`; `271,517/287,647` (`94.4%`) within `0.1` of und (Sample: `9,737/10,237`, `95.1%`) | **FALSE pre-`2020-02-06` (`0.0`); TRUE from `2020-02-06`** (use `close` or intrinsic on expiry) |
| **(b) `CLOSE` stale vs `SETTLE` on illiquid strikes?** (`<=2` lots vs `>100` lots) | **FALSE**: `0.10%` vs `0.10%` differ (`med diff = 0.00`) | **FALSE**: `0.06%` vs `0.06%` differ (`med diff = 0.00`) | **FALSE**: `0.01%` vs `0.02%` differ (`med diff = 0.00`) | **TRUE**: **`71.17%`** (`<=2 lots`, `p90=₹28.30`) vs **`0.37%`** (`>100 lots`, `p90=₹0`) | **TRUE**: **`78.39%`** (`<=2 lots`, `p90=₹39.70`) vs **`0.92%`** (`>100 lots`, `p90=₹0`) | **FALSE Eras 1–3 (`close≈settle`); TRUE Eras 4–5** (`SETTLE` is BS MTM, `CLOSE` stale) |
| **(c) Only traded contracts appear -> chain holes?** | **TRUE**: `0` zero-vol rows; NIFTY `23.8%` CE / `26.8%` PE days w/ `±3%` holes | **TRUE**: `0` zero-vol; NIFTY `1.6%` CE / `0.5%` PE days w/ holes | **TRUE**: `0` zero-vol; NIFTY `3.6%` CE / `12.4%` PE days w/ holes | **TRUE**: `0` zero-vol; BNK `6.9%/6.0%`, FIN `17.2%/26.3%` days w/ holes | **TRUE**: `0` zero-vol; FIN `71.6%/74.0%` (`3.1–3.5` holes/day), BNK `11.3%/9.5%` | **TRUE across ALL 5 eras** (`0` untraded contracts in all `31.99M` rows) |
| **(d) Expiry weekday shifts on holidays?** | **TRUE**: NIFTY `3/115` Wed; BNK `2/50` Wed | **TRUE**: NIFTY `3` Wed, `1` Tue (`2011-10-25`) / `66` | **TRUE**: NIFTY `2/33` Wed; BNK `6` Wed, `1` Tue / `141` | **TRUE**: NIFTY `13/304` Wed; BNK `4` Tue, shifts | **TRUE**: NIFTY `3` Wed, `7` Mon (after Tue shift) / `112` | **TRUE across ALL 5 eras** (preceding trading day on holiday) |

Supporting files: [hyp_a_expiry_settle_full_era.csv](file:///D:/fno/analysis/intermediate/hyp_a_expiry_settle_full_era.csv), [hyp_b_stale_close_full_era.csv](file:///D:/fno/analysis/intermediate/hyp_b_stale_close_full_era.csv), [hyp_c_chain_holes_by_era.csv](file:///D:/fno/analysis/intermediate/hyp_c_chain_holes_by_era.csv), [hyp_d_expiry_weekday_by_era.csv](file:///D:/fno/analysis/intermediate/hyp_d_expiry_weekday_by_era.csv). Note: on `2026-12-08`, `225` NIFTY expiring options show `settle_px = 25930.51` (30-min VWAP settlement) vs `underlying = 25935.35` (`4.84` pt gap).

---

## 5. INDEX OPTIONS DEEP DIVE

### Coverage & Continuity ([index_symbols_coverage.csv](file:///D:/fno/analysis/intermediate/index_symbols_coverage.csv), [index_opt_daily_continuity_by_year.csv](file:///D:/fno/analysis/intermediate/index_opt_daily_continuity_by_year.csv))

| Symbol | `FUTIDX` First / Last | `FUTIDX` Active Days | `OPTIDX` First / Last | `OPTIDX` Active Days | `OPTIDX` Missing Market Days After Launch |
|---|---|---:|---|---:|---|
| **`NIFTY`** | `2000-06-12` .. `2026-12-11` | 6,589 | `2001-06-04` .. `2026-12-11` | 6,343 | **0** (100% continuous since launch) |
| **`BANKNIFTY`** | `2005-06-13` .. `2026-12-11` | 5,329 | `2005-06-13` .. `2026-12-11` | 4,615 | **714** missed days (`2005–2008`, last missed `2008-08-28`; 100% continuous since `2008-08-29`) |
| **`FINNIFTY`** | `2021-01-11` .. `2026-12-11` | 1,467 | `2021-01-11` .. `2026-12-11` | 1,465 | **2** missed days (last `2025-09-05`) |
| **`MIDCPNIFTY`** | `2022-01-24` .. `2026-12-11` | 1,073 | `2022-01-24` .. `2026-12-11` | 997 | **213** missed days (`2022–2023`, last missed `2023-05-25`) |

Other index instruments present: `MINIFTY` (`2008-01-01`..`2013-01-31`), `CNXIT` (`2003–2015`), `NIFTYIT` (`2015–2020`), `INDIAVIX` (`FUTIVX`, `2014-02-26`..`2016-10-17`, 452 rows), `DJIA`/`S&P500` (`2011–2017`), `FTSE100` (`2012–2018`), `NIFTYNXT50` (`2024-04-24`..`2026-12-11`), `NIFTYFPI` (`2026-08-12`..`2026-12-11`).

### Expiry Schedule, Weekly Start/Stop & Weekday Transitions ([index_opt_expiries_by_year.csv](file:///D:/fno/analysis/intermediate/index_opt_expiries_by_year.csv))

- **`NIFTY`:** Monthly Thu (`2001-06-28`..`2019-01-31`, 12–13/yr) -> Weekly Thu launched (`2019-02-14` first exp, `2019-02-11` first trade; 47–54/yr) -> Shifted **Thu -> Tue** starting `2025-09-02` (`55` in 2025, `56` in 2026; weekly active through `2026-12-11`).
- **`BANKNIFTY`:** Monthly Thu (`2005-06-30`..`2016-05-26`) -> Weekly Thu launched (`2016-06-02` first exp, `2016-05-27` first trade; 52–53/yr) -> Weekly shifted **Thu -> Wed** starting `2023-09-06` (monthly stayed Thu through `2024-02-29`/`03-28`, shifting to Wed from `2024-03-27`/`04-24`) -> **Weekly STOPPED after `2024-11-13`** -> Monthly shifted to Thu (`2025-01-30`..`2025-08-28`, switched on `2025-01-02`) -> Shifted to **Tue** (`2025-09-30`..`2026-12-11`).
- **`FINNIFTY`:** Weekly Thu (`2021-01-14`..`2021-10-14`) -> Shifted **Thu -> Tue** (`2021-10-19`..`2024-11-26`) -> **Weekly STOPPED after `2024-11-26`** -> Monthly Thu (`2025-01-30`..`2025-08-28`) -> Monthly **Tue** (`2025-09-30`+).
- **`MIDCPNIFTY`:** Weekly Tue (`2022-01-25`..`2023-04-25`) -> Wed (`2023-05-03`..`2023-08-16`) -> Mon (`2023-08-21`..`2024-11-25`) -> **Weekly STOPPED after `2024-11-25`** -> Monthly Thu (`2025-01-30`..`2025-08-28`) -> Monthly **Tue** (`2025-09-30`+).

### Strikes per Day, `±3%` Density & Holes ([index_strikes_per_day_by_era.csv](file:///D:/fno/analysis/intermediate/index_strikes_per_day_by_era.csv), [index_4_chain_holes_by_era.csv](file:///D:/fno/analysis/intermediate/index_4_chain_holes_by_era.csv))

| Symbol | Era | Active Days | Nearest Exp Median (Max) Strikes | Median Strikes in `±3%` | % Days w/ `±3%` Holes (CE / PE) | Avg Holes/Day in `±3%` (CE / PE) |
|---|---|---:|---:|---:|---:|---:|
| `NIFTY` | Era 1 (`2001–10`) | 2,393 | 23.0 (51) | 6.0 | 23.81% / 26.78% | 1.39 / 1.52 |
| `NIFTY` | Era 2 (`2011–16`) | 1,338 | 41.0 (75) | 7.0 | 1.64% / 0.52% | 0.02 / 0.01 |
| `NIFTY` | Era 3 (`2016–19`) | 672 | 55.0 (84) | 12.0 | 3.57% / 12.35% | 0.04 / 0.13 |
| `NIFTY` | Era 4 (`2019–24`) | 1,434 | 87.0 (156) | 20.0 | 1.60% / 3.21% | 0.02 / 0.03 |
| `NIFTY` | Era 5 (`2024–26`) | 506 | 100.5 (160) | 29.0 | 1.38% / 1.38% | 0.02 / 0.02 |
| `BANKNIFTY` | Era 1 (`2005–10`) | 665 | 11.0 (28) | 4.0 | 6.15% / 10.51% | 0.07 / 0.12 |
| `BANKNIFTY` | Era 3 (`2016–19`) | 672 | 40.0 (67) | 15.0 | 4.61% / 8.04% | 0.06 / 0.10 |
| `BANKNIFTY` | Era 4 (`2019–24`) | 1,434 | 97.0 (189) | 21.0 | 6.90% / 6.00% | 0.27 / 0.23 |
| `BANKNIFTY` | Era 5 (`2024–26`) | 506 | 151.0 (224) | 34.0 | 11.26% / 9.49% | 0.17 / 0.15 |
| `FINNIFTY` | Era 4 / Era 5 | 961 / 504 | 69.0 / 83.5 | 22.0 / 29.0 | 17.15%/26.33% -> **71.63%/74.01%** | 0.29/0.43 -> **3.12/3.47** |
| `MIDCPNIFTY` | Era 4 / Era 5 | 491 / 506 | 81.0 / 109.0 | 23.0 / 32.0 | 19.45%/34.34% -> **46.44%/39.92%** | 0.29/0.56 -> **1.44/1.04** |

### Volume & OI Distribution by Moneyness and DTE ([index_moneyness_dist.csv](file:///D:/fno/analysis/intermediate/index_moneyness_dist.csv), [index_dte_dist.csv](file:///D:/fno/analysis/intermediate/index_dte_dist.csv))

- **By Moneyness** (signed OTM distance `(K-S)/S` for CE, `(S-K)/S` for PE, measured in contracts):
  - `NIFTY`: **`78.72%`** of volume sits in ATM (`±0.5%`: `39.94%`) + Near-OTM (`+0.5%..+3%`: `38.78%`), while `OI` shifts further out (`35.12%` in `+3%..+10%` OTM, `28.06%` in `+0.5%..+3%`, `11.28%` ATM). Deep ITM (`<-10%`) is `0.03%` of volume.
  - `BANKNIFTY`: `35.18%` ATM volume, `37.43%` Near-OTM volume; OI `31.10%` Near-OTM, `33.48%` OTM (`+3%..+10%`).
  - `FINNIFTY` / `MIDCPNIFTY`: `85.56%` / `84.26%` of volume concentrates in ATM + Near-OTM (`-0.5%..+3%`).
- **By DTE Bucket:**
  - `0 DTE` dominates volume: `47.15%` (`NIFTY`), `52.36%` (`BANKNIFTY`), **`80.19%`** (`FINNIFTY`), **`82.36%`** (`MIDCPNIFTY`)!
  - `1–3 DTE` adds `30.44%` (`NIFTY`), `31.42%` (`BANKNIFTY`), `11.18%` (`FINNIFTY`), `9.79%` (`MIDCPNIFTY`).
  - `OI` spreads wider: `NIFTY` OI is `9.84%` (`0 DTE`), `22.44%` (`1–3 DTE`), `15.80%` (`4–7 DTE`), `13.06%` (`8–14 DTE`), `22.57%` (`15–35 DTE`), `16.29%` (`>35 DTE`).

### Is `UNDERLYING VALUE` Spot or Futures? ([underlying_vs_near_futures.csv](file:///D:/fno/analysis/intermediate/underlying_vs_near_futures.csv))

- Comparing near-month `FUTIDX` `close_px` against `UNDERLYING VALUE` proves `UNDERLYING VALUE` is **SPOT** (and `max_distinct_und_on_same_day = 1` across all expiries/strikes):
  - **Expiry day (`0 DTE`):** median basis `fut_close - underlying` is `-0.30` pts (`-0.0039%`) for `NIFTY`, `-0.30` pts (`-0.0038%`) for `BANKNIFTY`, `0.00` for `MIDCPNIFTY`.
  - **`1–15 DTE`:** median basis widens to `+0.0989%` (`NIFTY`), `+0.1284%` (`BANKNIFTY`), `+0.1714%` (`FINNIFTY`), `+0.0878%` (`MIDCPNIFTY`).
  - **`>15 DTE`:** median basis widens further to `+0.2154%` (`NIFTY`), `+0.3076%` (`BANKNIFTY`), `+0.4674%` (`FINNIFTY`), `+0.3056%` (`MIDCPNIFTY`), reflecting positive cost-of-carry.
  - **(Note:)** Direct comparison against the dedicated Index Price file could not be run because both Index Price CSVs have **0 data rows**; `2021` `BANKNIFTY` `UNDERLYING VALUE` is frozen at `34,684.0` (`183` days >2% off futures).

---

## 6. INDEX PRICE AND OTHER EXPORTS

### Index Price File (`Indices & Benchmarks Analysis\Key equity Indices-Price data\`)

- **Files:** `NSE_keyequityindicespricedata_daily_2026-12-14.csv` and `... (1).csv` (byte-identical, `4,871 B` each, UTF-8 BOM, CRLF).
- **Columns Present (11):** `"DATE","INDEX NAME","OPEN","HIGH","LOW","CLOSE","SHARES TRADED","TURNOVER (₹ CR)","P/E","P/B","DIV YIELD%"` (OHLC headers exist).
- **Data Rows:** **0 populated rows** (`140` blank quoted lines `"","","","","","","","","","",""`).
- **Date Range / Missing Days / High-Low Consistency / Top 10 Moves (from Index Price file):** **CANNOT DETERMINE / N/A — UNUSABLE** (`0` data rows in both files).
- **Supplementary Fallback from `RAW DATA` (NOT from Index Price file):** Using `NIFTY` `UNDERLYING VALUE` (`FUTIDX` close on null days) across `6,589` trading days ([nifty_fallback_top10_moves.csv](file:///D:/fno/analysis/intermediate/nifty_fallback_top10_moves.csv)), the top 5 extreme single-day moves are `2009-05-18` (`+17.74%`), `2020-03-23` (`-12.98%`), `2004-05-17` (`-12.24%`), `2008-10-24` (`-12.20%`), `2020-04-07` (`+8.76%`), followed by `2008-01-21` (`-8.70%`), `2020-03-12` (`-8.30%`), `2004-05-18` (`+8.30%`), `2004-05-14` (`-7.87%`), `2020-03-16` (`-7.61%`).

### All Other Portal Exports Assessment ([portal_detailed_audit.csv](file:///D:/fno/analysis/intermediate/portal_detailed_audit.csv))

| Dataset | Structure & Columns | Freq | Date Range (Rows) | Verdict | Observed Issues / Reason |
|---|---|---|---|---|---|
| `Key equity Indices-Price data` (2 files) | 11 cols (OHLC, turnover, P/E, P/B, Div%) | Daily | NONE (`0` data / `140` blank) | **UNUSABLE** | 100% blank rows; identical duplicate files |
| `India VIX\` | Empty directory | — | NONE (`0` files) | **UNUSABLE** | Missing completely |
| `Daily FPI DII - NSE` (11 files) | 5 cols (`CATEGORY`, `DATE`, `BUY/SELL/NET CRORES`) | **Annual** | `2025-26`..`2026-27` (`4` rows) | **UNUSABLE** (for daily modeling) | Mislabelled `daily`; only 2 FY totals; 11 identical copies |
| `Daily FPI DII - NSE+BSE+MSEI` (11 files) | Same 5 cols | **Annual** | `2025-26`..`2026-27` (`4` rows) | **UNUSABLE** | Only 2 FY totals; **two conflicting versions** (`313B` vs `314B`) for `2025-26` |
| `AdvancesDeclines` | 4 cols (`Month`, `Advances`, `Declines`, `Ratio`) | Monthly | `Apr 2016`..`Nov 2026` (`128`, 0 gaps) | **USABLE AS-IS** (note monthly) | BOM present; `0` ratio mismatches (`min 0.07`, `max 11.93`) |
| `Daily Volatility of Major Indices (%)` | 4 cols (`Month`, `Nifty 50`, `Next 50`, `500`) | **Monthly** | `Apr 2016`..`Nov 2026` (`128`, 0 gaps) | **NEEDS CLEANING** | Filename typo (`Volaitility`); **monthly**, not daily; BOM |
| `Category-wise Share of OI (%)` | 6 cols (`Month`, `Pro`, `FPIs`, `MF`, `Banks`, `Others`) | Monthly | `Apr 2016`..`Nov 2026` (`128`, 0 gaps) | **NEEDS CLEANING** | **`496` cells have leading/trailing spaces** (`" 56.13 "`); `Banks`=`0` all 128 rows |
| `Category-wise Share of Turnover (%)` | Same 6 cols | Monthly | `Apr 2016`..`Nov 2026` (`128`, 0 gaps) | **USABLE AS-IS** (strip BOM) | Sums to 100% cleanly; `Banks`=`0` all 128 rows |
| `Instrument-wise Turnover Index Deriv (%)` | 5 cols (`Month`, `NIFTY`, `BANKNIFTY`, `FINNIFTY`, `MIDCPNIFTY`) | Monthly | `Apr 2016`..`Nov 2026` (`128`, 0 gaps) | **NEEDS CLEANING** | **`Nov 2026` duplicates `Oct 2026`** (`95.38/4.12/0.09/0.41`); `Jan-Mar 2021` sum `99.78–99.91%` |
| `Settlement Statistics` | 7 cols (`Month`, 4 settlement cols, `Total`, `SGF`) | Monthly | `Apr-2016`..`Oct-2026` (`127`, 0 gaps) | **NEEDS CLEANING** | **`Jan-2017` Fut==Opt bug** (`400.38`/`14.94` duplicated); **`Apr-2018` SGF=`0`**; `Jan-2020` sum diff (`1.00 Cr`) |

---

## 7. CROSS-FILE CONSISTENCY

- **Date Alignment:** `RAW DATA` provides daily EOD data (`2000-06-12`..`2026-12-11`), whereas all 6 usable portal exports are **monthly aggregates** (`Apr 2016`..`Nov 2026`, `Oct 2026` for Settlement Stats) — they can only supply low-frequency monthly regime covariates, **not** daily features.
- **`UNDERLYING VALUE` vs Index Price File:** **NOT RUN** against Index Price file (unusable 0-row files); tested instead against `FUTIDX` near-month close (`Section 5`, confirming spot behavior except `2021` `BANKNIFTY` freeze and `2018–2024` nulls).
- **`RAW DATA` Turnover Share vs `NSE_indexDerivativesNse_Monthly` ([cross_check_index_turnover_share.csv](file:///D:/fno/analysis/intermediate/cross_check_index_turnover_share.csv)):** Across `128` matched months (`Apr 2016`–`Nov 2026`), `RAW DATA` notional `TOT TRADED VAL` shares match the portal file to a median absolute difference of **`0.002` percentage points**. The single largest divergence is **`Nov 2026`** (`1.326 pp`: `RAW DATA` NIFTY share `94.05%` vs portal `95.38%`), proving the portal's `Nov 2026` row is a stale duplicate of `Oct 2026`.
- **`RAW DATA` Realized NIFTY Volatility vs `NSE_dailyVolaitility_Monthly` ([cross_check_nifty_volatility.csv](file:///D:/fno/analysis/intermediate/cross_check_nifty_volatility.csv)):** Across `128` matched months (`Apr 2016`–`Nov 2026`), Pearson correlation between monthly sample std-dev of NIFTY daily log returns (from `RAW DATA`) and the portal's `Nifty 50` column is **`r = 0.9963`** (`median abs diff = 0.030 pp`, `max diff = 0.260 pp` in `Mar 2025`).

### Dataset Overlap Windows

| Combination | Start Date | End Date | Span / Completeness |
|---|---|---|---|
| `RAW DATA` `NIFTY` (`FUTIDX` + `OPTIDX`) | `2001-06-04` | `2026-12-11` | `6,343` trading days (100% daily continuity) |
| `RAW DATA` `NIFTY` + `BANKNIFTY` continuous `OPTIDX` | `2008-08-29` | `2026-12-11` | `4,526` trading days (post-BNK sparse era; note `2018–2024` `UNDERLYING` nulls & `2021` BNK freeze) |
| `NIFTY` + `BANKNIFTY` + all 6 Monthly Portal Exports | `2016-04-01` | `2026-10-31` | `127` consecutive months (`Nov 2026` lacks Settlement Stats & has stale Index Deriv Share) |
| All 4 Indices (`NIFTY`, `BANKNIFTY`, `FINNIFTY`, `MIDCPNIFTY`) | `2022-01-24` (`2023-05-26` continuous) | `2026-12-11` | `MIDCPNIFTY` missing `213` days until `2023-05-25`; `FINNIFTY`/`MIDCPNIFTY` `UNDERLYING` 100% NULL until `2025-09-15` |
| `RAW DATA` + `Key Equity Indices` + `India VIX` | **NONE** | **NONE** | `0` days (both external daily files are empty/absent) |

---

## 8. FEASIBILITY SPOT CHECKS (No Modeling)

Tested on **5 clean non-expiry dates** across all 5 eras plus **1 null-underlying failure date** (`2022-10-14`) for `NIFTY` and `BANKNIFTY` ([feasibility_spot_checks.csv](file:///D:/fno/analysis/intermediate/feasibility_spot_checks.csv)). IV proxy uses Brenner-Subrahmanyam `(Straddle / S) / (sqrt(2/pi) * sqrt(T))` and BS `r=0` numerical inversion (`T = DTE/365`, **strictly labelled as rough proxies**).

| Era / Date | Symbol | Spot (`S`) | Near Exp (`DTE`) | ATM `K` | Straddle (`Settle`) | Straddle (`Close`) | IV Proxy (Brenner / BS) | PCR (OI Near / All) | Total `OPT` `CHG_OI` | Result & Diagnostic |
|---|---|---:|---|---:|---:|---:|---|---:|---:|---|
| Era 1 `2007-10-15` | `NIFTY` | 5,670.40 | `2007-10-25` (`10`) | 5,650 | 274.25 | 274.25 | 36.62% / 36.63% | 1.5031 / 1.4370 | +1,310,200 | **WORKS** |
| Era 1 `2007-10-15` | `BANKNIFTY` | — | — | — | — | — | — | — | — | **BREAKS** (`0` traded options on date) |
| Era 2 `2013-10-15` | `NIFTY` | 6,089.05 | `2013-10-31` (`16`) | 6,100 | 218.65 | 218.65 | 21.50% / 21.46% | 1.3347 / 1.2626 | +2,906,050 | **WORKS** |
| Era 2 `2013-10-15` | `BANKNIFTY` | 10,389.25 | `2013-10-31` (`16`) | 10,400 | 599.20 | 599.20 | 34.53% / 34.51% | 0.9819 / 0.9760 | +22,225 | **WORKS** |
| Era 3 `2017-10-16` | `NIFTY` | 10,230.85 | `2017-10-26` (`10`) | 10,250 | 124.95 | 124.95 | 9.25% / 9.17% | 1.7243 / 1.6166 | +5,355,525 | **WORKS** |
| Era 3 `2017-10-16` | `BANKNIFTY` | 24,703.05 | `2017-10-18` (`2`) | 24,700 | 220.45 | 220.45 | 15.11% / 15.11% | 1.1378 / 1.4467 | +1,639,360 | **WORKS** |
| Era 4 `2022-10-17` | `NIFTY` | 17,311.80 | `2022-10-20` (`3`) | 17,300 | 241.95 | 241.95 | 19.32% / 19.31% | 0.9965 / 1.0979 | +40,019,400 | **WORKS** |
| Era 4 `2022-10-17` | `BANKNIFTY` | 39,920.45 | `2022-10-20` (`3`) | 39,900 | 715.35 | 715.35 | 24.77% / 24.77% | 1.4818 / 1.3886 | +26,916,325 | **WORKS** |
| Era 4 `2022-10-14` | `NIFTY` | **NULL** | `2022-10-20` (`6`) | **FAIL** | **FAIL** | **FAIL** | **FAIL** | 0.6689 / 0.8967 | +34,032,500 | **BREAKS** ATM & IV (`UNDERLYING` NULL; needs `FUTIDX` `17195.50`/parity); PCR works |
| Era 4 `2022-10-14` | `BANKNIFTY` | **NULL** | `2022-10-20` (`6`) | **FAIL** | **FAIL** | **FAIL** | **FAIL** | 0.7643 / 0.8120 | +17,839,900 | **BREAKS** ATM & IV (`UNDERLYING` NULL; needs `FUTIDX` `39395.35`/parity); PCR works |
| Era 5 `2025-10-15` | `NIFTY` | 25,323.55 | `2025-10-20` (`5`) | 25,300 | 223.35 | 223.35 | 9.44% / 9.42% | 1.2415 / 1.2106 | +111,308,475 | **WORKS** |
| Era 5 `2025-10-15` | `BANKNIFTY` | 56,799.90 | `2025-10-28` (`13`) | 56,800 | 922.80 | 922.80 | 10.79% / 10.79% | 1.0705 / 1.1002 | +1,611,015 | **WORKS** |

---

## 9. STRUCTURAL BREAKS

### Catalog of Observed Structural Breaks

| Date | Feature / Variable | Change & Magnitude |
|---|---|---|
| `2001-06-04` | `NIFTY` `OPTIDX` | Launch of index options (`20` pt strike step, `200` lot size) |
| `2005-06-13` | `BANKNIFTY` | Launch of `BANKNIFTY` futures & options (`100` lot; options illiquid until `2008-08-29`) |
| `2007-02-23` / `2009` | Strike step & Lot size | `NIFTY` lot `100->50`, step `10->50` (2007) -> `100` (2009); `BANKNIFTY` `100->50->25->50` |
| `2010-10-29`..`2010-12-30` | `OPTSTK` Exercise Style | Transition from American (`CA/PA`) to European (`CE/PE`) |
| `2014` (`2014-10-31`) | `NIFTY` Step & Lot | `NIFTY` strike step tightens `100->50`; lot `50->25` (then `25->75` on `2015-08-28`) |
| `2016-05-27` (`2016-06-02`) | `BANKNIFTY` Weekly | Launch of weekly Thursday expiries (`expiries/yr`: `12` -> `36` in 2016 -> `52` in 2017) |
| `2018-01` .. `2025-09` | `UNDERLYING VALUE` | Index nulls surge from `<1.5%` (`<=2017`) to `17%–72%` (`2018–2024`); `BANKNIFTY` 2021 frozen (`34684.0`) |
| `2019-02-11` (`2019-02-14`) | `NIFTY` Weekly + MTM | `NIFTY` weekly Thu expiries launch (`13` -> `47`..`56`/yr); `CLOSE` vs `SETTLE` diverges on illiquid strikes |
| `2020-02-06` | Expiry `SETTLE PRICE` | Option expiry `SETTLE PRICE` shifts from `0.00` to underlying settlement level |
| `2021-01-11` / `2022-01-24` | New Indices | `FINNIFTY` (`2021-01-11`) & `MIDCPNIFTY` (`2022-01-24`) weekly options launch |
| `2023-09-06` / `2023-08-21` | Expiry Weekday Shifts | `BANKNIFTY` Thu->Wed (`2023-09-06`); `MIDCPNIFTY` Tue->Wed (`2023-05-03`) -> Mon (`2023-08-21`) |
| `2024-04-26` / `2024-11-22` | Lot-Size Swings | `NIFTY` `50->25` (`Apr 2024`) -> `75` (`Nov 2024`) -> `65` (`Oct 2025`); `BANKNIFTY` `15->30->35->30` |
| `2024-11-13`..`2024-11-27` | SEBI Weekly Pruning | Weekly options **terminated** for `BANKNIFTY` (`11-13`), `MIDCPNIFTY` (`11-25`), `FINNIFTY` (`11-26`); only `NIFTY` keeps weeklies |
| `2025-01-02` & `2025-09-02` | Unified Weekday Shifts | Monthly expiries standardized to Thu (`2025-01-02`); all weekly & monthly shifted to **Tuesday** (`2025-09-02` / `09-30`) |

### Proposed Modeling Era Boundaries

1. **Era 1 (`2000-06-12` .. `2010-12-31`):** Pre-European / sparse `BANKNIFTY` / immature options microstructure (exclude for `BANKNIFTY` and modern chain features).
2. **Era 2 (`2011-01-03` .. `2016-05-26`):** Clean European monthly-only baseline (`NIFTY` + `BANKNIFTY` continuous; `1` duplicate day `2011-01-03`).
3. **Era 3 (`2016-05-27` .. `2019-02-08`):** Asymmetric weekly era (`BANKNIFTY` weekly vs `NIFTY` monthly; portal monthly covariates begin `Apr 2016`).
4. **Era 4 (`2019-02-11` .. `2024-11-27`):** Full multi-index weekly boom (note: requires spot imputation for `2018–2024` nulls + `2021` `BANKNIFTY` repair, and expiry `SETTLE` switch on `2020-02-06`).
5. **Era 5 (`2024-11-28` .. `2026-12-11`):** Post-SEBI single-weekly (`NIFTY` only) & Tuesday-expiry regime (`100%` clean `UNDERLYING VALUE` from `2025-09-24`).

---

## 10. STORAGE PLAN (Design Only — No Conversion Performed)

### Canonical Normalized Schema & Partitioning

- **Canonical Table Columns (21 columns):** Use the 20 mapped columns in [schema_map.csv](file:///D:/fno/analysis/schema_map.csv) (`instrument`, `symbol`, `expiry_date`, `strike_price`, `option_type`, `market_type`, `open_price`, `high_price`, `low_price`, `close_price`, `ltp`, `prev_close`, `settle_price`, `volume_qty`, `turnover_inr`, `open_interest_qty`, `chg_oi_qty`, `market_lot`, `trade_date`, `underlying_spot`) **plus** an added cleaned `spot_repaired` (`DOUBLE`) and `is_expiry_day` (`BOOLEAN`) or keep pure normalized raw + derived `trade_year` (`SMALLINT`) partition key.
- **Types & Encoding:** Dictionary-encode low-cardinality strings (`instrument` card=`6`, `symbol` card=`598`, `option_type` card=`6`, `market_type` card=`1`); `DATE` (int32) for `trade_date` and `expiry_date`; `BIGINT` (`int64`) for `volume_qty`, `open_interest_qty`, `chg_oi_qty`; `INTEGER` for `market_lot`; `DOUBLE` (or `DECIMAL(12,2)`) for prices/strikes/turnover.
- **Recommended Parquet Partitioning & Sort Order:**
  - Two-tier split by asset class (`segment=index` for `FUTIDX`/`OPTIDX`/`FUTIVX` vs `segment=stock` for `FUTSTK`/`OPTSTK`/`FUTINT`) partitioned by `year=YYYY/` (note: `segment=index` is only `3.72M` rows total — `1` file per year or single sorted file per year loads in `<0.2s` in DuckDB/Polars; `segment=stock` `28.27M` rows partitioned by `year=YYYY/month=MM/` avoids tiny-file overhead).
  - **Sort order within each Parquet file:** `(trade_date, symbol, instrument, expiry_date, strike_price, option_type)` with `ZSTD` compression (`row_group_size = 250,000`).

### Estimated Total Size ([storage_segment_counts.csv](file:///D:/fno/analysis/intermediate/storage_segment_counts.csv))

Measured in-memory via PyArrow `ZSTD` dictionary-encoded Parquet on two real monthly slices:
- `FNO_2015_JANUARY.csv` (`79,406` rows, `9.92 MB` CSV) -> **`2.19 MB`** Parquet (`4.53x` ratio, **`27.59 bytes/row`**).
- `FNO_2025_JANUARY.csv` (`356,472` rows, `46.33 MB` CSV) -> **`10.33 MB`** Parquet (`4.49x` ratio, **`28.97 bytes/row`**).
- **Projected Total Size (@ `28.3 bytes/row`):**
  - **Full F&O Dataset (`31,993,854` rows, `3,877.34 MB` CSV):** **`~863.5 MB`** (`~4.5x` reduction).
  - **All Index Derivatives (`3,721,658` rows, `11.63%` of total):** **`~100.4 MB`**.
  - **Core 4 Indices (`NIFTY`, `BANKNIFTY`, `FINNIFTY`, `MIDCPNIFTY`: `3,653,951` rows, `11.42%`):** **`~98.6 MB`**.

---

## 11. SUMMARY

### Top 10 Most Serious Data Issues (Ranked by Severity)

| Rank | Severity | Issue & Quantitative Evidence | Recommended Cleaning Rule |
|---:|---|---|---|
| **1** | **CRITICAL** | **Index Price files are 100% blank & `India VIX` is empty** (`2` files x `140` blank rows; `0` VIX files; `0` component stock files). | Re-download daily cash OHLC for `NIFTY`/`BANKNIFTY`/`FINNIFTY`/`MIDCPNIFTY` and `INDIAVIX` from NSE; meanwhile use repaired F&O `spot_repaired` + ATM straddle IV. |
| **2** | **CRITICAL** | **`2021` `BANKNIFTY` `UNDERLYING VALUE` frozen at `34,684.0`** across all `248` days (up to `19.25%` error vs `FUTIDX`). | Drop/null `UNDERLYING VALUE` whenever `symbol='BANKNIFTY'` in `2021` (or where `|fut - und|/und > 2%` without dividend/roll explanation) and impute spot from `FUTIDX` / Put-Call parity. |
| **3** | **CRITICAL** | **`1,628,443` NULL `UNDERLYING VALUE` rows** (`17%–72%` of `NIFTY`/`BANKNIFTY` days in `2018–2024`; `100%` of `FINNIFTY`/`MIDCPNIFTY` before `2025-09-15`). | Backfill missing index spot via external index close CSV (preferred) or near-month `FUTIDX` adjusted for empirical carry / Put-Call parity from liquid ATM pairs. |
| **4** | **HIGH** | **Expiry-day `SETTLE PRICE` regime break (`2020-02-06`)**: `0.00` on `433,917` expiring option rows pre-`2020-02-06`, then equals **underlying level** (`271,517` rows in Era 5) instead of option premium. | Never use `SETTLE PRICE` for option valuation or IV on `trade_date == expiry_date`; use `CLOSING PRICE` or intrinsic `max(0, ±(S-K))` (and `0 DTE` IV is uninformative regardless). |
| **5** | **HIGH** | **Stale `CLOSING PRICE` on illiquid strikes (Eras 4–5)**: `71.2%–78.4%` of `<=2`-lot rows diverge from `SETTLE PRICE` (`p90 = ₹28–₹40`). | Use `SETTLE PRICE` (never `CLOSING PRICE`) for non-expiry option pricing/IV, and require minimum liquidity (`qty >= 5 * market_lot`) before fitting wings. |
| **6** | **HIGH** | **Only traded contracts appear (`0` zero-volume rows in `31.99M`)**, creating chain holes (`FINNIFTY` `71.6%–74.0%` of days in Era 5; `NIFTY` `23.8%–26.8%` in Era 1). | Do not assume continuous strike grids; re-grid chains with explicit `NaN` holes and filter features to indices/periods with high `±3%` coverage (`NIFTY` from `2011+`, `BANKNIFTY` from `2011–2024`). |
| **7** | **MEDIUM** | **Stock `UNDERLYING VALUE` split/bonus mismatch (Eras 1–4)**: `53.7%–71.9%` of `FUTSTK` rows differ `>25%` from `FUTSTK` close. | Ignore `UNDERLYING VALUE` on `FUTSTK`/`OPTSTK` prior to `2024-11-28`; derive unadjusted cash spot or use `FUTSTK` close if modeling equities. |
| **8** | **MEDIUM** | **Lot-size coexistence & legacy OI non-multiples** (`48,552` `oi_not_mult_lot` rows; `7,074` null `MARKET LOT` rows on `2002-11-20` & `2022-10-27`). | Compute contract-normalized volume/OI per contract row (`qty / market_lot`, `oi / market_lot`) AFTER forward/backward-filling missing `MARKET LOT` by `(symbol, expiry_date)`; aggregate dollar/notional OI (`oi * spot`) across lot transitions. |
| **9** | **MEDIUM** | **`1,523` duplicate primary keys on `2011-01-03`** + unsorted monthly CSV rows + `360` `OPTION TYPE = FF` futures rows (`2002–2005`). | Deduplicate by `(trade_date, instrument, symbol, expiry_date, strike, option_type)` preferring non-null `underlying_spot`; normalize `FF`->`XX` on `FUT*`; sort partitions chronologically. |
| **10** | **MEDIUM** | **Portal Export Bugs**: `Daily FPI/DII` are FY-annual (`11+11` redundant files, conflicting `NSE+BSE+MSEI`); `Settlement` `Jan-2017` Fut==Opt bug; `Index Deriv` `Nov-2026` stale copy; `Cat OI` leading spaces. | Exclude `FPI/DII` and empty `Key Equity Indices`; deduplicate/trim strings, null out `Jan-2017` settlement options & `Nov-2026` index share, and aggregate monthly portal features strictly with `month_end` lag to prevent lookahead. |

### Readiness Table

| Dataset | Verdict | Notes |
|---|---|---|
| `RAW DATA` (`NIFTY` & `BANKNIFTY` `FUTIDX`/`OPTIDX`) | **Needs Cleaning** | Usable after deduplicating `2011-01-03`, repairing `2018–2024` null + `2021` `BANKNIFTY` frozen spot, handling `2020-02-06` expiry settle, and normalizing `MARKET LOT` nulls (`2022-10-27`) |
| `RAW DATA` (`FINNIFTY` & `MIDCPNIFTY`) | **Needs Cleaning** | Short history (`2021`/`2022`+), weekly options stopped Nov 2024, `100%` null `UNDERLYING` pre-`2025-09-15`, frequent `±3%` holes post-2024 |
| `RAW DATA` (`FUTSTK` / `OPTSTK`) | **Needs Cleaning** | `CA/PA` -> `CE/PE` (`2010`), `FF` futures (`2002–05`), split-adjusted `UNDERLYING VALUE` mismatch in Eras 1–4 |
| `Key equity Indices-Price data` (2 files) | **Unusable** | 100% empty rows (`140` blank lines) |
| `India VIX\` & Component Stocks | **Unusable** | `India VIX\` has `0` files; Component stocks absent |
| `Daily FPI/DII` (22 files) | **Unusable** | Annual FY snapshots (`2025-26`..`2026-27`), not daily; 2 conflicting versions |
| `Category-wise Share of Turnover` & `AdvancesDeclines` | **Usable As-Is** (with BOM strip) | Clean monthly series `Apr 2016 – Nov 2026` (monthly granularity only) |
| `Daily Volatility`, `Category OI`, `Index Deriv Share`, `Settlement Stats` | **Needs Cleaning** | Monthly only; whitespace (`Cat OI`), stale `Nov 2026` (`Index Deriv`), `Jan-2017` Fut==Opt & `Apr-2018` SGF=0 (`Settlement`) |

### Recommended Training Window Start Date

- **Primary Recommendation (Dual-Index Weekly & Option-Chain Features): `2019-02-11`** (with spot-repair via `FUTIDX`/cash backfill), or **`2016-05-27`** if `NIFTY` monthly-only pre-2019 is acceptable:
  - **Why `2016-05-27` / `2019-02-11` over `2000`/`2008`:**
    1. All 6 usable monthly NSE portal macro datasets start **`Apr 2016`**.
    2. `BANKNIFTY` weekly options begin **`2016-05-27`** (`2016-06-02` expiry) and `NIFTY` weekly options begin **`2019-02-11`** (`2019-02-14` expiry) — before `2019-02-11`, `NIFTY` had only monthly expiries (`12–13/yr`) and only `~12` strikes in `±3%` (vs `20–29` post-2019), creating an entirely different DTE/gamma/theta volatility surface.
    3. If modeling **regime detection** across multiple bull/bear/COVID cycles without requiring `NIFTY` weeklies, start at **`2011-01-03`** (pure `CE/PE`, `NIFTY` + `BANKNIFTY` 100% continuous daily options, `<2%` chain holes). **Do NOT start before `2008-08-29`** for `BANKNIFTY` (`714` missing days in `2005–2008`) and **always treat `2024-11-28` and `2025-09-02` as explicit structural regime boundaries** (explicitly flag `BANKNIFTY` losing weekly options after `2024-11-13`!).

### Items Marked UNKNOWN or NOT RUN

- **NOT RUN (Impossible due to missing/empty source files):**
  - Index Price OHLC validation, missing-day calendar check, high/low consistency, top-10 index moves directly from `Key equity Indices-Price data` (both files have `0` data rows).
  - Direct cross-file comparison of F&O `UNDERLYING VALUE` against external Index Price file `CLOSE`.
  - Any audit of `India VIX` (`0` files) or Component Stocks (absent).
- **UNKNOWN (Cannot determine purely from EOD bhavcopy without NSE circulars / cash tick data):**
  - Exact root cause of the `2001-07-23` single-day drop (`15` rows vs `153–179` adjacent days).
  - Which of the two conflicting `Daily FPI DII - NSE + BSE + MSEI` versions (`313 B` vs `314 B` for `2025-2026`) reflects NSE's finalized revision.
  - Why `UNDERLYING VALUE` was omitted on specific dates in `2018–2024` and frozen at `34,684.0` for `BANKNIFTY` in `2021` during the vendor/portal export build.

### Questions for the User

1. Can you re-export **Key Equity Indices Price Data** (for `NIFTY 50`, `NIFTY BANK`, `NIFTY FIN SERVICE`, `NIFTY MIDCAP SELECT`), **India VIX**, and **Daily FPI/DII** (daily date range instead of FY annual), since the current index price files are blank, `India VIX\` is empty, and `FPI/DII` only has 2 FY rows?
2. Should `RAW DATA\FNO_2026\FNO_2026_DECEMBER.csv` remain truncated at `2026-12-11`, or is this an ongoing snapshot that will be topped up?
3. For `2018–2024` (`1.63M` null `UNDERLYING VALUE` rows and `2021` `BANKNIFTY` frozen at `34,684.0`), do you want spot repaired from an external cash-index export (preferred) or inferred via `FUTIDX` / Put-Call parity inside the normalization pipeline?
4. When building the Parquet store, do you want all `31.99M` rows (including stock F&O, `~864 MB`) or only Index Derivatives (`3.72M` rows, `~100 MB`)?
