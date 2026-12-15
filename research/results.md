# Indian Index Volatility Forecasting — Baseline Evaluation Report

- **Generated:** 2026-12-14 15:27:22
- **Frozen Config:** [`config.yaml`](file:///D:/fno/research/config.yaml) (SHA-256: `b0b76555d70a18bcc6459281c565b85ca650aa6895a9a53db9978b20acd60b67`)
- **Test Cadence:** **Every test date** (`subsample_step = 1`), total walk-forward pipeline runtime **528.1s** (`<< 30 min` threshold).
- **Verification Suite:** `pytest -p no:cacheprovider D:\fno\research\tests\test_research.py -v` (`6 passed in 47.40s` prior run; final post-edit verification run executed right after this file write).

## 1. Dataset Sizes & Split Summary

- **Source Store:** Read-only from [`index_ohlc_vix.parquet`](file:///D:/fno/store/index_ohlc_vix.parquet) (`10,912` rows) and Step A copy [`daily_index_with_monthly_iv.parquet`](file:///D:/fno/research/daily_index_with_monthly_iv.parquet) (`11,918` rows).
- **Training Window:** `2005-01-01` to annual cutoff for non-VIX models (`M0`, `M1`, `M2`, `M6` 512d context); `2010-07-19` (`India VIX` start) to annual cutoff for VIX-based models (`M3`, `M4`, `M5`, `M6_cov`).
- **Embargo / Purge:** Strictly purges the last `h` trading days before every January 1 annual refit (`target_end_date < YYYY-01-01`).
- **Scored Test Window (`2016-01-01` to `2026-12-11`):** Identical test dates across all 8 models (`M0`–`M6_cov`) — `NIFTY`: `h=1: 2,710`, `h=5: 2,706`, `h=10: 2,701`, `h=21: 2,690`; `BANKNIFTY`: `h=1: 2,710`, `h=5: 2,706`, `h=10: 2,701`, `h=21: 2,690`.
- **Runtime Breakdown:** `NIFTY` total `259.4s` (`M0-M5`: `2.7s`, `Chronos-2 univ+cov`: `256.5s`); `BANKNIFTY` total `268.7s` (`M0-M5`: `2.6s`, `Chronos-2 univ+cov`: `265.9s`).

## 2. Step A Diagnostic: `iv_30d_monthly` vs `iv_30d_interp` & 5%–90% IV Bounds

- **Copy Location:** Added `iv_30d_monthly` (variance interpolation across monthly expiries only — `MAX(expiry_date)` per calendar month with `dte >= 2`) to [`daily_index_with_monthly_iv.parquet`](file:///D:/fno/research/daily_index_with_monthly_iv.parquet) without altering the Parquet store.
- **2010–2026 Overall (`NIFTY` non-expiry days):** `iv_30d_monthly` achieves **`r = 0.9864`** (`n = 3,285`, mean diff `-1.208` pp, MAE `1.266`) vs `iv_30d_interp` **`r = 0.9734`** (`n = 3,452`, mean diff `-0.977` pp, MAE `1.336`).
- **2021–2024 Answer (Which tracks India VIX better?):** **`iv_30d_monthly` tracks India VIX substantially better**, jumping to **`r = 0.9829`** (MAE `1.020` pp) vs **`r = 0.9137`** for `iv_30d_interp` (MAE `1.258` pp; paired common `n = 718`: `r = 0.9829` vs `0.9164`). Mixing weekly options near 22–29 DTE degrades `iv_30d_interp` in `2021–2024` (worst in `2023`: `0.7773` vs `0.9315`), while `iv_30d_monthly` shows a stable ~`-1.0` pp ATM-vs-variance-swap skew offset (`-0.974` pp vs `-0.236` pp).
- **5%–90% IV Bounds Test Exemptions (non-expiry days `~is_expiry_day_any`):** `iv_30d_interp` exempted **`0`** NIFTY (`0/5,145`) and **`3`** BANKNIFTY (`2020-03-23, 24, 30`; plus `2020-03-19` on expiry day if included); `iv_30d_monthly` exempted **`0`** NIFTY and **`2`** BANKNIFTY; nearest-expiry `iv_proxy_bs` exempted **`28`** non-expiry rows total (`14` NIFTY + `14` BANKNIFTY crisis/early-thin dates; `iv_proxy_brenner`: `14` + `15` = `29`).

| Year | `n_interp` | `r(interp, VIX)` | `Diff(interp-VIX)` | `n_monthly` | `r(monthly, VIX)` | `Diff(monthly-VIX)` |
|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 105 | 0.9609 | -1.816 | 105 | 0.9609 | -1.816 |
| 2011 | 222 | 0.9828 | -1.859 | 222 | 0.9828 | -1.859 |
| 2012 | 224 | 0.9874 | -1.395 | 224 | 0.9874 | -1.395 |
| 2013 | 228 | 0.9901 | -1.231 | 228 | 0.9901 | -1.231 |
| 2014 | 221 | 0.9935 | -0.943 | 203 | 0.9929 | -0.880 |
| 2015 | 226 | 0.9828 | -1.070 | 226 | 0.9828 | -1.070 |
| 2016 | 223 | 0.9770 | -1.335 | 223 | 0.9770 | -1.335 |
| 2017 | 225 | 0.9657 | -1.232 | 225 | 0.9657 | -1.232 |
| 2018 | 220 | 0.9737 | -1.493 | 200 | 0.9742 | -1.508 |
| 2019 | 197 | 0.9058 | -0.807 | 188 | 0.9729 | -1.041 |
| 2020 | 199 | 0.9814 | -1.291 | 188 | 0.9825 | -1.771 |
| 2021 | 196 | 0.8217 | +0.007 | 185 | 0.9772 | -1.306 |
| 2022 | 195 | 0.8989 | -0.391 | 183 | 0.9815 | -1.126 |
| 2023 | 194 | 0.7773 | -0.278 | 167 | 0.9315 | -0.741 |
| 2024 | 196 | 0.8932 | -0.285 | 183 | 0.9754 | -0.698 |
| 2025 | 196 | 0.9185 | -0.315 | 186 | 0.9757 | -0.611 |
| 2026 | 185 | 0.9658 | -0.860 | 149 | 0.9786 | -0.886 |

![Step A Monthly vs All-Expiry IV vs VIX](file:///D:/fno/research/plots/step_a_monthly_iv_vs_vix.png)

## 3. Daily Variance Proxy Selection

- **Candidate 1 `v_oc_gk = (ln(O_t / C_{t-1}))^2 + GK(t)` vs Candidate 2 `v_cc = (ln(C_t / C_{t-1}))^2`:** Daily `NIFTY` variance correlation `corr(v_oc_gk, v_cc) = 0.508262` (`n = 5,455`).
- **Benchmark vs NSE Monthly Volatility CSV (`n = 128` months, Apr 2016–Nov 2026):** `v_cc` correlates at **`r = 0.996745`** (monthly vol units) / **`0.999500`** (monthly mean variance), strictly higher than `v_oc_gk` at **`r = 0.959084`** (vol) / **`0.987395`** (var).
- **Selected Proxy:** Per rule (`use whichever is higher`), all models forecast **`v_t = (ln(C_t / C_{t-1}))^2`** (floored at `var_floor = 1e-8` calibrated on pre-2016 `p01` to avoid `ln(0)` on exact zero-return closes).

## 4. Full-Period Out-of-Sample Results (`2016-01-01` to `2026-12-11`)

> **Bottom Line on Baseline Significance (`NIFTY`):** No single model simultaneously beats **both** `M1_log_har` and `M3_vix_ols` at `p < 0.05` across horizons; classical HAR / VIX / GARCH baselines remain highly competitive. (`h=1`: beats M1=['M2_gjr_garch', 'M3_vix_ols'], beats M3=none, beats BOTH=none; `h=5`: beats M1=['M3_vix_ols', 'M4_har_x'], beats M3=none, beats BOTH=none; `h=10`: beats M1=['M3_vix_ols', 'M4_har_x'], beats M3=none, beats BOTH=none; `h=21`: beats M1=none, beats M3=none, beats BOTH=none).

### NIFTY — Model-by-Horizon Full Period & Excluding-2020 Summary

| Horizon | Model | Full QLIKE | Full MAE (log-vol) | MZ Slope (Var) | MZ Intercept (Var) | Excl-2020 QLIKE |
|---:|---|---:|---:|---:|---:|---:|
| h=1 | `M0_naive` | 1.5093 | 0.9414 | 0.639 | 0.00953 | 1.4989 |
| h=1 | `M1_log_har` | 1.4836 | 0.8709 | 1.084 | -0.00360 | 1.4777 |
| h=1 | `M2_gjr_garch` | 1.4582 | 0.9871 | 0.754 | 0.00267 | 1.4593 |
| h=1 | `M3_vix_ols` | 1.4348 | 0.8697 | 1.873 | -0.01570 | 1.4258 |
| h=1 | `M4_har_x` | 1.4617 | 0.8617 | 0.183 | 0.02074 | 1.4648 |
| h=1 | `M5_lgbm` | 1.5297 | 0.8591 | 1.985 | -0.01628 | 1.4307 |
| h=1 | `M6_chronos2_univ` | 1.5104 | 0.9471 | 0.010 | 0.02564 | 1.5029 |
| h=1 | `M6_chronos2_cov` | 1.4665 | 0.9347 | 0.021 | 0.02410 | 1.4539 |
| h=5 | `M0_naive` | 0.4421 | 0.3670 | 0.570 | 0.01133 | 0.4152 |
| h=5 | `M1_log_har` | 0.4020 | 0.3455 | 1.057 | -0.00337 | 0.3821 |
| h=5 | `M2_gjr_garch` | 0.3866 | 0.3951 | 0.743 | 0.00276 | 0.3786 |
| h=5 | `M3_vix_ols` | 0.3399 | 0.3181 | 1.840 | -0.01490 | 0.3129 |
| h=5 | `M4_har_x` | 0.3354 | 0.3165 | 1.208 | -0.00320 | 0.3172 |
| h=5 | `M5_lgbm` | 0.4113 | 0.3305 | 2.489 | -0.02737 | 0.3335 |
| h=5 | `M6_chronos2_univ` | 0.4431 | 0.3643 | 0.028 | 0.02399 | 0.4162 |
| h=5 | `M6_chronos2_cov` | 0.3922 | 0.3539 | 0.025 | 0.02286 | 0.3641 |
| h=10 | `M0_naive` | 0.3452 | 0.2940 | 0.473 | 0.01390 | 0.3007 |
| h=10 | `M1_log_har` | 0.2978 | 0.2772 | 0.954 | -0.00102 | 0.2657 |
| h=10 | `M2_gjr_garch` | 0.2905 | 0.3352 | 0.646 | 0.00562 | 0.2747 |
| h=10 | `M3_vix_ols` | 0.2483 | 0.2498 | 1.620 | -0.01039 | 0.1991 |
| h=10 | `M4_har_x` | 0.2419 | 0.2484 | 1.154 | -0.00179 | 0.2055 |
| h=10 | `M5_lgbm` | 0.3080 | 0.2675 | 2.229 | -0.02201 | 0.2183 |
| h=10 | `M6_chronos2_univ` | 0.3567 | 0.2970 | 0.019 | 0.02456 | 0.3033 |
| h=10 | `M6_chronos2_cov` | 0.2957 | 0.2856 | 0.015 | 0.02367 | 0.2463 |
| h=21 | `M0_naive` | 0.3593 | 0.2711 | 0.333 | 0.01756 | 0.2599 |
| h=21 | `M1_log_har` | 0.2933 | 0.2573 | 0.734 | 0.00431 | 0.2225 |
| h=21 | `M2_gjr_garch` | 0.2895 | 0.3214 | 0.468 | 0.01095 | 0.2295 |
| h=21 | `M3_vix_ols` | 0.2923 | 0.2274 | 1.336 | -0.00507 | 0.1590 |
| h=21 | `M4_har_x` | 0.2812 | 0.2292 | 1.141 | -0.00159 | 0.1653 |
| h=21 | `M5_lgbm` | 0.3078 | 0.2436 | 1.727 | -0.01239 | 0.1699 |
| h=21 | `M6_chronos2_univ` | 0.3729 | 0.2806 | 0.009 | 0.02513 | 0.2544 |
| h=21 | `M6_chronos2_cov` | 0.3443 | 0.2742 | 0.006 | 0.02470 | 0.2075 |

### BANKNIFTY — Model-by-Horizon Full Period & Excluding-2020 Summary

| Horizon | Model | Full QLIKE | Full MAE (log-vol) | MZ Slope (Var) | MZ Intercept (Var) | Excl-2020 QLIKE |
|---:|---|---:|---:|---:|---:|---:|
| h=1 | `M0_naive` | 1.5693 | 0.9489 | 0.669 | 0.01541 | 1.5636 |
| h=1 | `M1_log_har` | 1.5262 | 0.8546 | 0.960 | -0.00088 | 1.5230 |
| h=1 | `M2_gjr_garch` | 1.5204 | 1.0141 | 0.735 | 0.00623 | 1.5250 |
| h=1 | `M3_vix_ols` | 1.4795 | 0.8475 | 1.011 | -0.00283 | 1.4892 |
| h=1 | `M4_har_x` | 1.4703 | 0.8474 | 0.038 | 0.04384 | 1.4751 |
| h=1 | `M5_lgbm` | 1.5129 | 0.8499 | 2.311 | -0.03955 | 1.4695 |
| h=1 | `M6_chronos2_univ` | 1.5750 | 0.9677 | 0.023 | 0.04445 | 1.5576 |
| h=1 | `M6_chronos2_cov` | 1.5205 | 0.9493 | 0.019 | 0.04310 | 1.5067 |
| h=5 | `M0_naive` | 0.5060 | 0.3851 | 0.627 | 0.01735 | 0.4888 |
| h=5 | `M1_log_har` | 0.4493 | 0.3647 | 0.999 | -0.00345 | 0.4390 |
| h=5 | `M2_gjr_garch` | 0.4420 | 0.4263 | 0.714 | 0.00685 | 0.4417 |
| h=5 | `M3_vix_ols` | 0.3831 | 0.3473 | 1.124 | -0.00737 | 0.3875 |
| h=5 | `M4_har_x` | 0.3793 | 0.3379 | 0.647 | 0.01602 | 0.3743 |
| h=5 | `M5_lgbm` | 0.4396 | 0.3630 | 2.271 | -0.04329 | 0.4016 |
| h=5 | `M6_chronos2_univ` | 0.4930 | 0.3934 | 0.047 | 0.04216 | 0.4702 |
| h=5 | `M6_chronos2_cov` | 0.4285 | 0.3749 | 0.025 | 0.04135 | 0.4091 |
| h=10 | `M0_naive` | 0.4120 | 0.3193 | 0.548 | 0.02107 | 0.3666 |
| h=10 | `M1_log_har` | 0.3436 | 0.3056 | 0.932 | -0.00066 | 0.3128 |
| h=10 | `M2_gjr_garch` | 0.3440 | 0.3616 | 0.632 | 0.01091 | 0.3256 |
| h=10 | `M3_vix_ols` | 0.2763 | 0.2882 | 1.062 | -0.00432 | 0.2640 |
| h=10 | `M4_har_x` | 0.2812 | 0.2765 | 0.842 | 0.00899 | 0.2515 |
| h=10 | `M5_lgbm` | 0.3423 | 0.3104 | 2.099 | -0.03728 | 0.2850 |
| h=10 | `M6_chronos2_univ` | 0.4157 | 0.3262 | 0.033 | 0.04319 | 0.3538 |
| h=10 | `M6_chronos2_cov` | 0.3368 | 0.3098 | 0.017 | 0.04230 | 0.2887 |
| h=21 | `M0_naive` | 0.4266 | 0.2963 | 0.430 | 0.02642 | 0.3175 |
| h=21 | `M1_log_har` | 0.3324 | 0.2825 | 0.785 | 0.00538 | 0.2587 |
| h=21 | `M2_gjr_garch` | 0.3373 | 0.3410 | 0.492 | 0.01780 | 0.2727 |
| h=21 | `M3_vix_ols` | 0.2908 | 0.2636 | 0.977 | -0.00099 | 0.2185 |
| h=21 | `M4_har_x` | 0.3117 | 0.2528 | 1.000 | 0.00275 | 0.2042 |
| h=21 | `M5_lgbm` | 0.3545 | 0.2859 | 1.640 | -0.02175 | 0.2353 |
| h=21 | `M6_chronos2_univ` | 0.4591 | 0.3094 | 0.020 | 0.04373 | 0.3175 |
| h=21 | `M6_chronos2_cov` | 0.3877 | 0.2959 | 0.008 | 0.04360 | 0.2481 |

## 5. Diebold-Mariano Tests (Newey-West `lag = h`) & Block-Bootstrap 95% CIs (Full Period)

Convention: `Mean Diff = QLIKE(model) - QLIKE(baseline)`. Negative `DM` and `CI95 < 0` favor the candidate model over the baseline.

### NIFTY — DM vs `M1_log_har` and `M3_vix_ols`

| Horizon | Model | Baseline | Mean QLIKE Diff | 95% Block-Boot CI | NW DM Stat | p-value | Beats @5% |
|---:|---|---|---:|---|---:|---:|---|
| h=1 | `M0_naive` | `M1_log_har` | +0.0256 | [+0.0015, +0.0495] | +2.12 | 0.03396 | False |
| h=1 | `M2_gjr_garch` | `M1_log_har` | -0.0255 | [-0.0528, +0.0005] | -2.25 | 0.02456 | True |
| h=1 | `M3_vix_ols` | `M1_log_har` | -0.0489 | [-0.0807, -0.0169] | -3.29 | 0.0009905 | True |
| h=1 | `M4_har_x` | `M1_log_har` | -0.0219 | [-0.0577, +0.0187] | -1.19 | 0.2332 | False |
| h=1 | `M5_lgbm` | `M1_log_har` | +0.0460 | [-0.0621, +0.2241] | +0.93 | 0.3531 | False |
| h=1 | `M6_chronos2_univ` | `M1_log_har` | +0.0268 | [-0.0125, +0.0754] | +1.30 | 0.1924 | False |
| h=1 | `M6_chronos2_cov` | `M1_log_har` | -0.0171 | [-0.0429, +0.0096] | -1.16 | 0.2469 | False |
| h=1 | `M0_naive` | `M3_vix_ols` | +0.0745 | [+0.0359, +0.1169] | +3.89 | 0.0001016 | False |
| h=1 | `M1_log_har` | `M3_vix_ols` | +0.0489 | [+0.0169, +0.0807] | +3.29 | 0.0009905 | False |
| h=1 | `M2_gjr_garch` | `M3_vix_ols` | +0.0234 | [-0.0192, +0.0662] | +1.25 | 0.2127 | False |
| h=1 | `M4_har_x` | `M3_vix_ols` | +0.0269 | [-0.0010, +0.0536] | +2.04 | 0.04097 | False |
| h=1 | `M5_lgbm` | `M3_vix_ols` | +0.0949 | [-0.0104, +0.2768] | +1.87 | 0.06148 | False |
| h=1 | `M6_chronos2_univ` | `M3_vix_ols` | +0.0757 | [+0.0334, +0.1332] | +3.51 | 0.0004553 | False |
| h=1 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0318 | [+0.0071, +0.0611] | +2.25 | 0.02466 | False |
| h=5 | `M0_naive` | `M1_log_har` | +0.0401 | [+0.0073, +0.0785] | +2.38 | 0.01743 | False |
| h=5 | `M2_gjr_garch` | `M1_log_har` | -0.0154 | [-0.0470, +0.0080] | -1.36 | 0.1729 | False |
| h=5 | `M3_vix_ols` | `M1_log_har` | -0.0621 | [-0.1115, -0.0237] | -3.12 | 0.001781 | True |
| h=5 | `M4_har_x` | `M1_log_har` | -0.0666 | [-0.1071, -0.0341] | -4.00 | 6.385e-05 | True |
| h=5 | `M5_lgbm` | `M1_log_har` | +0.0094 | [-0.0692, +0.1243] | +0.25 | 0.7993 | False |
| h=5 | `M6_chronos2_univ` | `M1_log_har` | +0.0411 | [-0.0018, +0.0942] | +1.89 | 0.05873 | False |
| h=5 | `M6_chronos2_cov` | `M1_log_har` | -0.0098 | [-0.0364, +0.0166] | -0.72 | 0.4703 | False |
| h=5 | `M0_naive` | `M3_vix_ols` | +0.1021 | [+0.0445, +0.1821] | +3.29 | 0.0009963 | False |
| h=5 | `M1_log_har` | `M3_vix_ols` | +0.0621 | [+0.0237, +0.1115] | +3.12 | 0.001781 | False |
| h=5 | `M2_gjr_garch` | `M3_vix_ols` | +0.0467 | [-0.0095, +0.1086] | +1.93 | 0.05325 | False |
| h=5 | `M4_har_x` | `M3_vix_ols` | -0.0045 | [-0.0217, +0.0122] | -0.59 | 0.5556 | False |
| h=5 | `M5_lgbm` | `M3_vix_ols` | +0.0714 | [+0.0090, +0.1753] | +2.05 | 0.04056 | False |
| h=5 | `M6_chronos2_univ` | `M3_vix_ols` | +0.1032 | [+0.0474, +0.1874] | +3.21 | 0.001309 | False |
| h=5 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0523 | [+0.0165, +0.0995] | +2.90 | 0.003707 | False |
| h=10 | `M0_naive` | `M1_log_har` | +0.0474 | [+0.0052, +0.0957] | +2.21 | 0.02735 | False |
| h=10 | `M2_gjr_garch` | `M1_log_har` | -0.0073 | [-0.0456, +0.0203] | -0.47 | 0.6376 | False |
| h=10 | `M3_vix_ols` | `M1_log_har` | -0.0495 | [-0.1009, -0.0005] | -2.20 | 0.02752 | True |
| h=10 | `M4_har_x` | `M1_log_har` | -0.0559 | [-0.0900, -0.0263] | -3.63 | 0.0002881 | True |
| h=10 | `M5_lgbm` | `M1_log_har` | +0.0101 | [-0.0617, +0.1158] | +0.25 | 0.7994 | False |
| h=10 | `M6_chronos2_univ` | `M1_log_har` | +0.0588 | [-0.0009, +0.1275] | +1.98 | 0.04813 | False |
| h=10 | `M6_chronos2_cov` | `M1_log_har` | -0.0022 | [-0.0374, +0.0334] | -0.12 | 0.9018 | False |
| h=10 | `M0_naive` | `M3_vix_ols` | +0.0969 | [+0.0344, +0.1798] | +2.90 | 0.003716 | False |
| h=10 | `M1_log_har` | `M3_vix_ols` | +0.0495 | [+0.0005, +0.1009] | +2.20 | 0.02752 | False |
| h=10 | `M2_gjr_garch` | `M3_vix_ols` | +0.0422 | [-0.0315, +0.1120] | +1.33 | 0.1838 | False |
| h=10 | `M4_har_x` | `M3_vix_ols` | -0.0064 | [-0.0314, +0.0159] | -0.63 | 0.5301 | False |
| h=10 | `M5_lgbm` | `M3_vix_ols` | +0.0596 | [+0.0053, +0.1461] | +1.67 | 0.09407 | False |
| h=10 | `M6_chronos2_univ` | `M3_vix_ols` | +0.1083 | [+0.0474, +0.1966] | +3.12 | 0.001808 | False |
| h=10 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0473 | [+0.0112, +0.0927] | +2.46 | 0.01398 | False |
| h=21 | `M0_naive` | `M1_log_har` | +0.0661 | [+0.0046, +0.1345] | +1.96 | 0.0499 | False |
| h=21 | `M2_gjr_garch` | `M1_log_har` | -0.0037 | [-0.0296, +0.0177] | -0.30 | 0.7636 | False |
| h=21 | `M3_vix_ols` | `M1_log_har` | -0.0009 | [-0.0824, +0.1121] | -0.02 | 0.9862 | False |
| h=21 | `M4_har_x` | `M1_log_har` | -0.0121 | [-0.0719, +0.0726] | -0.30 | 0.7644 | False |
| h=21 | `M5_lgbm` | `M1_log_har` | +0.0145 | [-0.0557, +0.1150] | +0.30 | 0.7613 | False |
| h=21 | `M6_chronos2_univ` | `M1_log_har` | +0.0796 | [-0.0069, +0.1793] | +1.63 | 0.1039 | False |
| h=21 | `M6_chronos2_cov` | `M1_log_har` | +0.0510 | [-0.0235, +0.1571] | +1.05 | 0.2959 | False |
| h=21 | `M0_naive` | `M3_vix_ols` | +0.0670 | [-0.0239, +0.1573] | +1.45 | 0.1467 | False |
| h=21 | `M1_log_har` | `M3_vix_ols` | +0.0009 | [-0.1121, +0.0824] | +0.02 | 0.9862 | False |
| h=21 | `M2_gjr_garch` | `M3_vix_ols` | -0.0028 | [-0.1335, +0.0857] | -0.05 | 0.9632 | False |
| h=21 | `M4_har_x` | `M3_vix_ols` | -0.0111 | [-0.0414, +0.0118] | -0.77 | 0.4424 | False |
| h=21 | `M5_lgbm` | `M3_vix_ols` | +0.0154 | [-0.0428, +0.0784] | +0.48 | 0.6281 | False |
| h=21 | `M6_chronos2_univ` | `M3_vix_ols` | +0.0805 | [+0.0106, +0.1612] | +2.08 | 0.03736 | False |
| h=21 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0520 | [+0.0128, +0.0940] | +2.44 | 0.01466 | False |

### BANKNIFTY — DM vs `M1_log_har` and `M3_vix_ols`

| Horizon | Model | Baseline | Mean QLIKE Diff | 95% Block-Boot CI | NW DM Stat | p-value | Beats @5% |
|---:|---|---|---:|---|---:|---:|---|
| h=1 | `M0_naive` | `M1_log_har` | +0.0431 | [+0.0121, +0.0734] | +2.81 | 0.004933 | False |
| h=1 | `M2_gjr_garch` | `M1_log_har` | -0.0058 | [-0.0309, +0.0185] | -0.53 | 0.5972 | False |
| h=1 | `M3_vix_ols` | `M1_log_har` | -0.0467 | [-0.0975, +0.0073] | -2.23 | 0.02576 | True |
| h=1 | `M4_har_x` | `M1_log_har` | -0.0559 | [-0.0929, -0.0208] | -3.42 | 0.0006371 | True |
| h=1 | `M5_lgbm` | `M1_log_har` | -0.0133 | [-0.0735, +0.0577] | -0.61 | 0.5443 | False |
| h=1 | `M6_chronos2_univ` | `M1_log_har` | +0.0488 | [+0.0111, +0.0930] | +2.25 | 0.02426 | False |
| h=1 | `M6_chronos2_cov` | `M1_log_har` | -0.0057 | [-0.0351, +0.0295] | -0.34 | 0.7363 | False |
| h=1 | `M0_naive` | `M3_vix_ols` | +0.0898 | [+0.0171, +0.1632] | +2.95 | 0.003172 | False |
| h=1 | `M1_log_har` | `M3_vix_ols` | +0.0467 | [-0.0073, +0.0975] | +2.23 | 0.02576 | False |
| h=1 | `M2_gjr_garch` | `M3_vix_ols` | +0.0409 | [-0.0089, +0.0909] | +1.93 | 0.05308 | False |
| h=1 | `M4_har_x` | `M3_vix_ols` | -0.0092 | [-0.0365, +0.0171] | -0.68 | 0.4968 | False |
| h=1 | `M5_lgbm` | `M3_vix_ols` | +0.0334 | [-0.0311, +0.1213] | +1.36 | 0.1739 | False |
| h=1 | `M6_chronos2_univ` | `M3_vix_ols` | +0.0955 | [+0.0316, +0.1649] | +3.28 | 0.001035 | False |
| h=1 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0410 | [-0.0003, +0.0845] | +2.18 | 0.02894 | False |
| h=5 | `M0_naive` | `M1_log_har` | +0.0567 | [+0.0126, +0.1110] | +2.57 | 0.0101 | False |
| h=5 | `M2_gjr_garch` | `M1_log_har` | -0.0073 | [-0.0381, +0.0184] | -0.63 | 0.5318 | False |
| h=5 | `M3_vix_ols` | `M1_log_har` | -0.0661 | [-0.1335, -0.0051] | -2.45 | 0.01435 | True |
| h=5 | `M4_har_x` | `M1_log_har` | -0.0700 | [-0.1193, -0.0272] | -3.58 | 0.0003464 | True |
| h=5 | `M5_lgbm` | `M1_log_har` | -0.0097 | [-0.0710, +0.0490] | -0.40 | 0.6857 | False |
| h=5 | `M6_chronos2_univ` | `M1_log_har` | +0.0437 | [+0.0013, +0.0910] | +2.03 | 0.0428 | False |
| h=5 | `M6_chronos2_cov` | `M1_log_har` | -0.0208 | [-0.0554, +0.0149] | -1.27 | 0.2032 | False |
| h=5 | `M0_naive` | `M3_vix_ols` | +0.1228 | [+0.0314, +0.2404] | +2.74 | 0.00621 | False |
| h=5 | `M1_log_har` | `M3_vix_ols` | +0.0661 | [+0.0051, +0.1335] | +2.45 | 0.01435 | False |
| h=5 | `M2_gjr_garch` | `M3_vix_ols` | +0.0589 | [+0.0034, +0.1290] | +2.16 | 0.03042 | False |
| h=5 | `M4_har_x` | `M3_vix_ols` | -0.0038 | [-0.0255, +0.0182] | -0.40 | 0.6922 | False |
| h=5 | `M5_lgbm` | `M3_vix_ols` | +0.0564 | [+0.0018, +0.1329] | +2.37 | 0.01796 | False |
| h=5 | `M6_chronos2_univ` | `M3_vix_ols` | +0.1098 | [+0.0328, +0.2075] | +2.83 | 0.004663 | False |
| h=5 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0453 | [-0.0026, +0.0985] | +2.17 | 0.02984 | False |
| h=10 | `M0_naive` | `M1_log_har` | +0.0683 | [+0.0139, +0.1293] | +2.53 | 0.01147 | False |
| h=10 | `M2_gjr_garch` | `M1_log_har` | +0.0004 | [-0.0340, +0.0285] | +0.03 | 0.979 | False |
| h=10 | `M3_vix_ols` | `M1_log_har` | -0.0674 | [-0.1331, -0.0091] | -2.38 | 0.01744 | True |
| h=10 | `M4_har_x` | `M1_log_har` | -0.0625 | [-0.1044, -0.0213] | -3.33 | 0.0008596 | True |
| h=10 | `M5_lgbm` | `M1_log_har` | -0.0013 | [-0.0558, +0.0538] | -0.05 | 0.957 | False |
| h=10 | `M6_chronos2_univ` | `M1_log_har` | +0.0720 | [+0.0095, +0.1446] | +2.12 | 0.03394 | False |
| h=10 | `M6_chronos2_cov` | `M1_log_har` | -0.0068 | [-0.0473, +0.0336] | -0.35 | 0.7275 | False |
| h=10 | `M0_naive` | `M3_vix_ols` | +0.1357 | [+0.0321, +0.2554] | +2.67 | 0.007553 | False |
| h=10 | `M1_log_har` | `M3_vix_ols` | +0.0674 | [+0.0091, +0.1331] | +2.38 | 0.01744 | False |
| h=10 | `M2_gjr_garch` | `M3_vix_ols` | +0.0678 | [+0.0139, +0.1347] | +2.51 | 0.01199 | False |
| h=10 | `M4_har_x` | `M3_vix_ols` | +0.0049 | [-0.0236, +0.0404] | +0.32 | 0.7503 | False |
| h=10 | `M5_lgbm` | `M3_vix_ols` | +0.0660 | [+0.0117, +0.1430] | +2.28 | 0.02249 | False |
| h=10 | `M6_chronos2_univ` | `M3_vix_ols` | +0.1394 | [+0.0386, +0.2602] | +2.59 | 0.009672 | False |
| h=10 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0605 | [+0.0008, +0.1260] | +2.14 | 0.03259 | False |
| h=21 | `M0_naive` | `M1_log_har` | +0.0941 | [+0.0198, +0.1857] | +2.25 | 0.02467 | False |
| h=21 | `M2_gjr_garch` | `M1_log_har` | +0.0049 | [-0.0214, +0.0272] | +0.38 | 0.7022 | False |
| h=21 | `M3_vix_ols` | `M1_log_har` | -0.0416 | [-0.0928, +0.0030] | -1.74 | 0.08221 | False |
| h=21 | `M4_har_x` | `M1_log_har` | -0.0207 | [-0.0748, +0.0441] | -0.65 | 0.5163 | False |
| h=21 | `M5_lgbm` | `M1_log_har` | +0.0221 | [-0.0348, +0.0850] | +0.67 | 0.4998 | False |
| h=21 | `M6_chronos2_univ` | `M1_log_har` | +0.1266 | [+0.0194, +0.2671] | +1.94 | 0.05261 | False |
| h=21 | `M6_chronos2_cov` | `M1_log_har` | +0.0553 | [-0.0288, +0.1588] | +1.11 | 0.2688 | False |
| h=21 | `M0_naive` | `M3_vix_ols` | +0.1357 | [+0.0409, +0.2576] | +2.46 | 0.01407 | False |
| h=21 | `M1_log_har` | `M3_vix_ols` | +0.0416 | [-0.0030, +0.0928] | +1.74 | 0.08221 | False |
| h=21 | `M2_gjr_garch` | `M3_vix_ols` | +0.0465 | [+0.0033, +0.0959] | +1.92 | 0.0553 | False |
| h=21 | `M4_har_x` | `M3_vix_ols` | +0.0208 | [-0.0227, +0.0868] | +0.70 | 0.4866 | False |
| h=21 | `M5_lgbm` | `M3_vix_ols` | +0.0637 | [+0.0117, +0.1366] | +1.82 | 0.06869 | False |
| h=21 | `M6_chronos2_univ` | `M3_vix_ols` | +0.1682 | [+0.0438, +0.3234] | +2.29 | 0.02216 | False |
| h=21 | `M6_chronos2_cov` | `M3_vix_ols` | +0.0969 | [+0.0072, +0.2136] | +1.83 | 0.06735 | False |

## 6. Regime Breakdown (India VIX `<13`, `13-20`, `>20`) — QLIKE (`h=5` & `h=21`)

| Symbol | Horizon | Model | VIX < 13 | VIX 13–20 | VIX > 20 |
|---|---:|---|---:|---:|---:|
| NIFTY | h=5 | `M0_naive` | 0.2962 | 0.4068 | 0.7871 |
| NIFTY | h=5 | `M1_log_har` | 0.3024 | 0.3841 | 0.6162 |
| NIFTY | h=5 | `M2_gjr_garch` | 0.3459 | 0.3606 | 0.5387 |
| NIFTY | h=5 | `M3_vix_ols` | 0.2491 | 0.3335 | 0.5013 |
| NIFTY | h=5 | `M4_har_x` | 0.2588 | 0.3313 | 0.4667 |
| NIFTY | h=5 | `M5_lgbm` | 0.3179 | 0.3264 | 0.8479 |
| NIFTY | h=5 | `M6_chronos2_univ` | 0.2794 | 0.4047 | 0.8264 |
| NIFTY | h=5 | `M6_chronos2_cov` | 0.2726 | 0.3666 | 0.6635 |
| NIFTY | h=21 | `M0_naive` | 0.1818 | 0.3698 | 0.5954 |
| NIFTY | h=21 | `M1_log_har` | 0.1955 | 0.3082 | 0.3918 |
| NIFTY | h=21 | `M2_gjr_garch` | 0.2562 | 0.2921 | 0.3318 |
| NIFTY | h=21 | `M3_vix_ols` | 0.1471 | 0.3375 | 0.3602 |
| NIFTY | h=21 | `M4_har_x` | 0.1439 | 0.3211 | 0.3551 |
| NIFTY | h=21 | `M5_lgbm` | 0.1694 | 0.2940 | 0.5668 |
| NIFTY | h=21 | `M6_chronos2_univ` | 0.1559 | 0.3841 | 0.6668 |
| NIFTY | h=21 | `M6_chronos2_cov` | 0.1590 | 0.3681 | 0.5466 |
| BANKNIFTY | h=5 | `M0_naive` | 0.4017 | 0.4491 | 0.8620 |
| BANKNIFTY | h=5 | `M1_log_har` | 0.3764 | 0.4284 | 0.6331 |
| BANKNIFTY | h=5 | `M2_gjr_garch` | 0.4063 | 0.4158 | 0.5871 |
| BANKNIFTY | h=5 | `M3_vix_ols` | 0.3573 | 0.3967 | 0.3757 |
| BANKNIFTY | h=5 | `M4_har_x` | 0.3477 | 0.3753 | 0.4416 |
| BANKNIFTY | h=5 | `M5_lgbm` | 0.4333 | 0.3803 | 0.6542 |
| BANKNIFTY | h=5 | `M6_chronos2_univ` | 0.3940 | 0.4409 | 0.8243 |
| BANKNIFTY | h=5 | `M6_chronos2_cov` | 0.3703 | 0.3987 | 0.6204 |
| BANKNIFTY | h=21 | `M0_naive` | 0.2387 | 0.4236 | 0.7244 |
| BANKNIFTY | h=21 | `M1_log_har` | 0.2218 | 0.3469 | 0.4523 |
| BANKNIFTY | h=21 | `M2_gjr_garch` | 0.2695 | 0.3370 | 0.4424 |
| BANKNIFTY | h=21 | `M3_vix_ols` | 0.2097 | 0.3339 | 0.2679 |
| BANKNIFTY | h=21 | `M4_har_x` | 0.1931 | 0.3423 | 0.3886 |
| BANKNIFTY | h=21 | `M5_lgbm` | 0.2704 | 0.3512 | 0.4944 |
| BANKNIFTY | h=21 | `M6_chronos2_univ` | 0.2311 | 0.4482 | 0.8451 |
| BANKNIFTY | h=21 | `M6_chronos2_cov` | 0.2143 | 0.3967 | 0.6226 |

## 7. Yearly QLIKE Breakdown (`NIFTY`, `h=5` and `h=21`)

### NIFTY `h=5` QLIKE by Year

| Year | M0 Naive | M1 HAR | M2 GJR-GARCH | M3 VIX-OLS | M4 HAR-X | M5 LightGBM | M6 Chronos-2 | M6 Chronos-2+VIX |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2016 | 0.3404 | 0.3418 | 0.3160 | 0.2676 | 0.2855 | 0.2777 | 0.3285 | 0.3132 |
| 2017 | 0.2979 | 0.3424 | 0.4065 | 0.2840 | 0.2656 | 0.3777 | 0.2868 | 0.2417 |
| 2018 | 0.3626 | 0.2985 | 0.2846 | 0.2394 | 0.2289 | 0.2256 | 0.3607 | 0.2681 |
| 2019 | 0.4163 | 0.3890 | 0.3254 | 0.4201 | 0.3888 | 0.3557 | 0.4306 | 0.4169 |
| 2020 | 0.7036 | 0.5960 | 0.4640 | 0.6028 | 0.5122 | 1.1697 | 0.7050 | 0.6657 |
| 2021 | 0.4057 | 0.3676 | 0.3429 | 0.3235 | 0.3079 | 0.3107 | 0.4302 | 0.3911 |
| 2022 | 0.3577 | 0.3422 | 0.3055 | 0.3018 | 0.2896 | 0.2940 | 0.3908 | 0.3397 |
| 2023 | 0.2423 | 0.2830 | 0.3162 | 0.2220 | 0.2382 | 0.2818 | 0.2816 | 0.2536 |
| 2024 | 0.9558 | 0.7179 | 0.7473 | 0.4073 | 0.4779 | 0.4818 | 0.8490 | 0.6508 |
| 2025 | 0.3162 | 0.3635 | 0.3949 | 0.3112 | 0.3156 | 0.3753 | 0.3591 | 0.3448 |
| 2026 | 0.4587 | 0.3725 | 0.3420 | 0.3552 | 0.3785 | 0.3543 | 0.4450 | 0.4246 |

### NIFTY `h=21` QLIKE by Year

| Year | M0 Naive | M1 HAR | M2 GJR-GARCH | M3 VIX-OLS | M4 HAR-X | M5 LightGBM | M6 Chronos-2 | M6 Chronos-2+VIX |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2016 | 0.1285 | 0.1642 | 0.1597 | 0.0921 | 0.1005 | 0.0960 | 0.1265 | 0.1170 |
| 2017 | 0.0947 | 0.2343 | 0.3680 | 0.1912 | 0.1721 | 0.2480 | 0.1102 | 0.0970 |
| 2018 | 0.3231 | 0.2118 | 0.2087 | 0.1372 | 0.1482 | 0.1533 | 0.3216 | 0.2266 |
| 2019 | 0.2784 | 0.2206 | 0.1679 | 0.2143 | 0.1935 | 0.1669 | 0.2744 | 0.2427 |
| 2020 | 1.3216 | 0.9780 | 0.8701 | 1.5820 | 1.4022 | 1.6418 | 1.5189 | 1.6677 |
| 2021 | 0.2061 | 0.1837 | 0.1850 | 0.1493 | 0.1533 | 0.1438 | 0.2704 | 0.2215 |
| 2022 | 0.1959 | 0.1653 | 0.1500 | 0.1450 | 0.1469 | 0.1278 | 0.1753 | 0.1821 |
| 2023 | 0.0835 | 0.1794 | 0.2244 | 0.1135 | 0.1262 | 0.1353 | 0.1566 | 0.0964 |
| 2024 | 0.6990 | 0.4135 | 0.3852 | 0.1380 | 0.2103 | 0.2423 | 0.5484 | 0.3325 |
| 2025 | 0.1655 | 0.2296 | 0.2633 | 0.1879 | 0.1902 | 0.1995 | 0.1653 | 0.1883 |
| 2026 | 0.4499 | 0.2217 | 0.1737 | 0.2319 | 0.2195 | 0.1876 | 0.4185 | 0.3972 |

## 8. Diagnostic Plots

### Forecast vs Realized Volatility (2020 COVID Crash vs 2023 Low-Vol Compression)
![Forecast vs Realized 2020 and 2023](file:///D:/fno/research/plots/forecast_vs_realized_2020_2023.png)

### Calibration by Predicted Decile (`NIFTY`, 2016–2026)
![Calibration Plot](file:///D:/fno/research/plots/calibration_mz.png)

### Out-of-Sample Variance QLIKE by Year (`2016–2026`)
![QLIKE by Year](file:///D:/fno/research/plots/qlike_by_year.png)

## 9. Methodological Notes, NOT DONE, and UNKNOWN

- **All Models Covered (No Models Skipped):** All 8 specifications (`M0_naive`, `M1_log_har`, `M2_gjr_garch`, `M3_vix_ols`, `M4_har_x`, `M5_lgbm`, `M6_chronos2_univ`, and `M6_chronos2_cov`) ran on 100% of test dates across both `NIFTY` and `BANKNIFTY`.
- **`BANKNIFTY` VIX Proxy Covariate:** Because `India VIX` applies strictly to `NIFTY 50` (and is NULL on `BANKNIFTY` rows in `index_ohlc_vix.parquet`), `M3_vix_ols`, `M4_har_x`, `M5_lgbm`, and `M6_chronos2_cov` for `BANKNIFTY` condition on `India VIX` (from the `NIFTY` row on date `t`) as the market-wide VIX benchmark; `BANKNIFTY` retains its own `iv_30d_interp` in `iv_spread = (BANKNIFTY_IV30 - India_VIX)/100`.
- **Missing Feature Handling (`M4`/`M5`):** `M4` OLS fills occasional `iv_30d_interp` nulls (pre-weekly 5-week months) and the 2 F&O gap days (`2019-07-29`, `2022-11-14`) strictly using training-fold medians plus explicit missingness indicators (`iv_missing`, `fno_gap_missing`) so zero lookahead enters and all models score on identical test dates.
- **`Chronos-2` Zero-Shot Log-Variance Expectation:** Chronos-2 forecasts `ln(v_t)` quantiles `[0.01..0.99]`; raw daily variance expectation is computed zero-shot via trapezoidal quantile integration `E[v] = int exp(Q_p) dp / 0.98` (essential because `E[ln(chi^2_1)] = -1.27`, so `exp(median)` systematically under-predicts variance by ~3.5x). Adding past `log_vix` lowers QLIKE across all horizons vs univariate Chronos-2 and tracks calm periods tightly (`NIFTY 2023 h=21` QLIKE `0.0964`), though upper quantiles `[0.95, 0.99]` overshoot sharply during March `2020` lockdowns (`~800%–1,200%` top-decile annualized vol forecast), compressing variance MZ slopes (`0.01–0.03`).
- **`M5 LightGBM` Tail Extrapolation Failure:** Regression trees cannot extrapolate above the pre-2020 historical maximum `India VIX` leaf (`~38`), causing `M5` to under-predict extreme March `2020` spikes (`VIX > 20` QLIKE `0.8479` at `h=5`, `NIFTY 2020` QLIKE `1.1697`).
- **NOT DONE / UNKNOWN:** Intraday tick/5-minute realized variance is absent from the EOD store, so close-to-close squared returns (`v_cc`) serves as the high-correlation daily variance proxy (`r = 0.9967` vs NSE monthly CSV); intraday high-frequency noise limits predictability especially at `h = 1`. Complete horizon & slice breakdowns (`1,024` rows) live in [`results_table.csv`](file:///D:/fno/research/results_table.csv), and all `560` DM tests live in [`dm_table.csv`](file:///D:/fno/research/dm_table.csv).

