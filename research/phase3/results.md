# Phase 3 Report: Feature Ablation & Deployable `marketlens_vol` Package

- **Frozen config:** `D:/fno/research/config.yaml` (SHA-256: `b0b76555d70a18bcc6459281c565b85ca650aa6895a9a53db9978b20acd60b67`)
- **Evaluation split:** Expanding walk-forward, annual January refit, `h`-day purge embargo; test window `2016-01-01` to `2026-12-11` (2,710 test trading days for `h=1`, down to 2,690 for `h=21`)
- **Production fit date:** `2026-12-11` (`48` calibration entries; `16` `M4a_har_vix` regression models)

---

## Part A. Feature Ablation (`M1`, `M3`, `M4a`, `M4b`)

We compare four nested linear/HAR specifications using the exact frozen walk-forward splits across both variance targets (`v_cc` close-to-close and `v_oc_gk` overnight gap + Garman-Klass), both indices (`NIFTY` and `BANKNIFTY`), and all horizons (`h = 1, 5, 10, 21` trading days):

- **`M1_log_har`**: log-HAR (`log_v_d`, `log_v_w`, `log_v_m`), trained from 2005.
- **`M3_vix_ols`**: OLS on `log(India VIX / 100)`, trained from `2010-07-19`.
- **`M4a_har_vix`**: `HAR + log VIX` (`log_v_d`, `log_v_w`, `log_v_m`, `log_vix`), no option-chain/gap/calendar features, trained from `2010-07-19`.
- **`M4b_har_x`**: existing full `M4` (`M4a` + `iv_spread`, `pcr_oi_near`, `pcr_oi_all`, `log_oi_change`, `dte`, `is_expiry_week`, weekday dummies, `abs_overnight_gap`).

![Ablation QLIKE Comparison](plots/ablation_qlike.png)

### A1. Out-of-Sample QLIKE Tables

#### Slice: Full Period (2016-01-01 to 2026-12-11)

**`v_cc` — NIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2710 | 1.4836 | 1.4348 | 1.4437 | 1.4617 | `M3_vix_ols` |
| h=5 | 2706 | 0.4020 | 0.3399 | 0.3396 | 0.3354 | `M4b_har_x` |
| h=10 | 2701 | 0.2978 | 0.2483 | 0.2440 | 0.2419 | `M4b_har_x` |
| h=21 | 2690 | 0.2933 | 0.2923 | 0.2781 | 0.2812 | `M4a_har_vix` |

**`v_cc` — BANKNIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2710 | 1.5262 | 1.4795 | 1.4703 | 1.4703 | `M4b_har_x` |
| h=5 | 2706 | 0.4493 | 0.3831 | 0.3761 | 0.3793 | `M4a_har_vix` |
| h=10 | 2701 | 0.3436 | 0.2763 | 0.2709 | 0.2812 | `M4a_har_vix` |
| h=21 | 2690 | 0.3324 | 0.2908 | 0.2842 | 0.3117 | `M4a_har_vix` |

**`v_oc_gk` — NIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2710 | 0.3893 | 0.3950 | 0.3669 | 0.3568 | `M4b_har_x` |
| h=5 | 2706 | 0.2554 | 0.2293 | 0.2165 | 0.2090 | `M4b_har_x` |
| h=10 | 2701 | 0.2489 | 0.2185 | 0.2079 | 0.2064 | `M4b_har_x` |
| h=21 | 2690 | 0.2961 | 0.2785 | 0.2730 | 0.2808 | `M4a_har_vix` |

**`v_oc_gk` — BANKNIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2710 | 0.3899 | 0.3960 | 0.3676 | 0.3677 | `M4a_har_vix` |
| h=5 | 2706 | 0.2441 | 0.2227 | 0.2078 | 0.2051 | `M4b_har_x` |
| h=10 | 2701 | 0.2314 | 0.2029 | 0.1915 | 0.1961 | `M4a_har_vix` |
| h=21 | 2690 | 0.2718 | 0.2471 | 0.2410 | 0.2605 | `M4a_har_vix` |

#### Slice: Excluding 2020

**`v_cc` — NIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2458 | 1.4777 | 1.4258 | 1.4370 | 1.4648 | `M3_vix_ols` |
| h=5 | 2454 | 0.3821 | 0.3129 | 0.3141 | 0.3172 | `M3_vix_ols` |
| h=10 | 2449 | 0.2657 | 0.1991 | 0.1995 | 0.2055 | `M3_vix_ols` |
| h=21 | 2438 | 0.2225 | 0.1590 | 0.1584 | 0.1653 | `M4a_har_vix` |

**`v_cc` — BANKNIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2458 | 1.5230 | 1.4892 | 1.4764 | 1.4751 | `M4b_har_x` |
| h=5 | 2454 | 0.4390 | 0.3875 | 0.3736 | 0.3743 | `M4a_har_vix` |
| h=10 | 2449 | 0.3128 | 0.2640 | 0.2492 | 0.2515 | `M4a_har_vix` |
| h=21 | 2438 | 0.2587 | 0.2185 | 0.2040 | 0.2042 | `M4a_har_vix` |

**`v_oc_gk` — NIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2458 | 0.3848 | 0.3861 | 0.3614 | 0.3567 | `M4b_har_x` |
| h=5 | 2454 | 0.2439 | 0.2046 | 0.1989 | 0.1952 | `M4b_har_x` |
| h=10 | 2449 | 0.2198 | 0.1694 | 0.1678 | 0.1698 | `M4a_har_vix` |
| h=21 | 2438 | 0.2062 | 0.1519 | 0.1521 | 0.1610 | `M3_vix_ols` |

**`v_oc_gk` — BANKNIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2458 | 0.3926 | 0.3981 | 0.3713 | 0.3711 | `M4b_har_x` |
| h=5 | 2454 | 0.2368 | 0.2128 | 0.2009 | 0.1938 | `M4b_har_x` |
| h=10 | 2449 | 0.2070 | 0.1737 | 0.1666 | 0.1615 | `M4b_har_x` |
| h=21 | 2438 | 0.1923 | 0.1532 | 0.1497 | 0.1480 | `M4b_har_x` |

#### Slice: Excluding 2024 Election Window (2024-05-20 to 2024-06-14)

**`v_cc` — NIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2691 | 1.4642 | 1.4215 | 1.4274 | 1.4440 | `M3_vix_ols` |
| h=5 | 2687 | 0.3736 | 0.3313 | 0.3273 | 0.3235 | `M4b_har_x` |
| h=10 | 2682 | 0.2715 | 0.2422 | 0.2329 | 0.2295 | `M4b_har_x` |
| h=21 | 2671 | 0.2827 | 0.2913 | 0.2744 | 0.2771 | `M4a_har_vix` |

**`v_cc` — BANKNIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2691 | 1.5054 | 1.4706 | 1.4573 | 1.4531 | `M4b_har_x` |
| h=5 | 2687 | 0.4200 | 0.3776 | 0.3654 | 0.3675 | `M4a_har_vix` |
| h=10 | 2682 | 0.3188 | 0.2736 | 0.2625 | 0.2716 | `M4a_har_vix` |
| h=21 | 2671 | 0.3234 | 0.2915 | 0.2824 | 0.3099 | `M4a_har_vix` |

**`v_oc_gk` — NIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2691 | 0.3816 | 0.3879 | 0.3617 | 0.3493 | `M4b_har_x` |
| h=5 | 2687 | 0.2394 | 0.2253 | 0.2103 | 0.2036 | `M4b_har_x` |
| h=10 | 2682 | 0.2350 | 0.2163 | 0.2034 | 0.2024 | `M4b_har_x` |
| h=21 | 2671 | 0.2915 | 0.2792 | 0.2731 | 0.2810 | `M4a_har_vix` |

**`v_oc_gk` — BANKNIFTY**

| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |
|---:|---:|---:|---:|---:|---:|:---|
| h=1 | 2691 | 0.3845 | 0.3927 | 0.3647 | 0.3635 | `M4b_har_x` |
| h=5 | 2687 | 0.2330 | 0.2210 | 0.2037 | 0.2008 | `M4b_har_x` |
| h=10 | 2682 | 0.2217 | 0.2030 | 0.1892 | 0.1939 | `M4a_har_vix` |
| h=21 | 2671 | 0.2691 | 0.2484 | 0.2417 | 0.2614 | `M4a_har_vix` |

### A2. Diebold-Mariano Tests (Newey-West `lag=h`) & 95% Block-Bootstrap CIs

Negative `Mean Diff (Cand - Base)` favors the candidate (`cand_beats_base_5pct = True` when `DM_p < 0.05` and `diff < 0`); positive diff favors the baseline (`base_beats_cand_5pct = True`). Full 144-row table saved at [ablation_dm.csv](file:///D:/fno/research/phase3/data/ablation_dm.csv).

#### DM Comparisons — Full Period

**M4b_har_x vs M4a_har_vix**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0000 | [-0.0162, +0.0181] | -0.00 | 0.9964 | False | False |
| `v_cc` | BANKNIFTY | h=5 | +0.0032 | [-0.0062, +0.0128] | +0.74 | 0.4563 | False | False |
| `v_cc` | BANKNIFTY | h=10 | +0.0103 | [-0.0067, +0.0311] | +1.14 | 0.2535 | False | False |
| `v_cc` | BANKNIFTY | h=21 | +0.0275 | [-0.0065, +0.0796] | +1.16 | 0.2447 | False | False |
| `v_cc` | NIFTY | h=1 | +0.0180 | [-0.0082, +0.0418] | +1.54 | 0.1234 | False | False |
| `v_cc` | NIFTY | h=5 | -0.0042 | [-0.0165, +0.0070] | -0.75 | 0.4553 | False | False |
| `v_cc` | NIFTY | h=10 | -0.0021 | [-0.0160, +0.0088] | -0.39 | 0.6986 | False | False |
| `v_cc` | NIFTY | h=21 | +0.0031 | [-0.0033, +0.0090] | +1.01 | 0.3148 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | +0.0001 | [-0.0089, +0.0109] | +0.02 | 0.9828 | False | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0026 | [-0.0091, +0.0041] | -0.83 | 0.4092 | False | False |
| `v_oc_gk` | BANKNIFTY | h=10 | +0.0046 | [-0.0061, +0.0200] | +0.69 | 0.4912 | False | False |
| `v_oc_gk` | BANKNIFTY | h=21 | +0.0195 | [-0.0036, +0.0564] | +1.16 | 0.2461 | False | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0101 | [-0.0280, +0.0058] | -1.23 | 0.2173 | False | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0075 | [-0.0187, +0.0016] | -1.61 | 0.1073 | False | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0015 | [-0.0110, +0.0059] | -0.38 | 0.706 | False | False |
| `v_oc_gk` | NIFTY | h=21 | +0.0078 | [+0.0026, +0.0128] | +3.07 | 0.002159 | False | True |

**M4a_har_vix vs M3_vix_ols**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0092 | [-0.0282, +0.0078] | -1.28 | 0.2008 | False | False |
| `v_cc` | BANKNIFTY | h=5 | -0.0070 | [-0.0283, +0.0138] | -0.85 | 0.3949 | False | False |
| `v_cc` | BANKNIFTY | h=10 | -0.0054 | [-0.0270, +0.0167] | -0.55 | 0.5844 | False | False |
| `v_cc` | BANKNIFTY | h=21 | -0.0066 | [-0.0245, +0.0132] | -0.68 | 0.4986 | False | False |
| `v_cc` | NIFTY | h=1 | +0.0089 | [-0.0026, +0.0214] | +1.62 | 0.1045 | False | False |
| `v_cc` | NIFTY | h=5 | -0.0003 | [-0.0091, +0.0103] | -0.07 | 0.9428 | False | False |
| `v_cc` | NIFTY | h=10 | -0.0043 | [-0.0182, +0.0097] | -0.72 | 0.4733 | False | False |
| `v_cc` | NIFTY | h=21 | -0.0143 | [-0.0400, +0.0057] | -1.14 | 0.2552 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0284 | [-0.0438, -0.0147] | -4.58 | 4.69e-06 | True | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0149 | [-0.0272, -0.0029] | -2.70 | 0.007033 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0114 | [-0.0228, -0.0009] | -2.01 | 0.04464 | True | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0061 | [-0.0133, +0.0006] | -1.65 | 0.09893 | False | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0281 | [-0.0477, -0.0116] | -3.27 | 0.001064 | True | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0128 | [-0.0317, +0.0013] | -1.71 | 0.08648 | False | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0106 | [-0.0322, +0.0038] | -1.21 | 0.228 | False | False |
| `v_oc_gk` | NIFTY | h=21 | -0.0055 | [-0.0181, +0.0022] | -0.98 | 0.327 | False | False |

**M4a_har_vix vs M1_log_har**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0559 | [-0.0919, -0.0186] | -3.60 | 0.0003159 | True | False |
| `v_cc` | BANKNIFTY | h=5 | -0.0731 | [-0.1215, -0.0318] | -3.69 | 0.0002251 | True | False |
| `v_cc` | BANKNIFTY | h=10 | -0.0728 | [-0.1157, -0.0349] | -3.75 | 0.0001764 | True | False |
| `v_cc` | BANKNIFTY | h=21 | -0.0482 | [-0.0822, -0.0165] | -2.82 | 0.004745 | True | False |
| `v_cc` | NIFTY | h=1 | -0.0400 | [-0.0631, -0.0140] | -3.17 | 0.001529 | True | False |
| `v_cc` | NIFTY | h=5 | -0.0624 | [-0.1009, -0.0314] | -3.87 | 0.0001083 | True | False |
| `v_cc` | NIFTY | h=10 | -0.0538 | [-0.0923, -0.0169] | -3.18 | 0.001478 | True | False |
| `v_cc` | NIFTY | h=21 | -0.0152 | [-0.0756, +0.0745] | -0.36 | 0.7169 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0223 | [-0.0332, -0.0113] | -4.40 | 1.062e-05 | True | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0363 | [-0.0544, -0.0201] | -4.59 | 4.329e-06 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0399 | [-0.0591, -0.0228] | -4.59 | 4.477e-06 | True | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0308 | [-0.0527, -0.0052] | -2.46 | 0.01381 | True | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0224 | [-0.0369, -0.0079] | -3.00 | 0.002733 | True | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0389 | [-0.0656, -0.0153] | -3.42 | 0.000632 | True | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0410 | [-0.0700, -0.0128] | -3.14 | 0.001691 | True | False |
| `v_oc_gk` | NIFTY | h=21 | -0.0231 | [-0.0629, +0.0352] | -0.89 | 0.376 | False | False |

#### DM Comparisons — Excluding 2020

**M4b_har_x vs M4a_har_vix**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0013 | [-0.0202, +0.0206] | -0.12 | 0.9041 | False | False |
| `v_cc` | BANKNIFTY | h=5 | +0.0007 | [-0.0079, +0.0099] | +0.19 | 0.8526 | False | False |
| `v_cc` | BANKNIFTY | h=10 | +0.0023 | [-0.0093, +0.0164] | +0.38 | 0.7018 | False | False |
| `v_cc` | BANKNIFTY | h=21 | +0.0002 | [-0.0118, +0.0152] | +0.03 | 0.9795 | False | False |
| `v_cc` | NIFTY | h=1 | +0.0278 | [+0.0062, +0.0507] | +2.53 | 0.01139 | False | True |
| `v_cc` | NIFTY | h=5 | +0.0031 | [-0.0052, +0.0124] | +0.69 | 0.4871 | False | False |
| `v_cc` | NIFTY | h=10 | +0.0060 | [+0.0004, +0.0124] | +2.08 | 0.03731 | False | True |
| `v_cc` | NIFTY | h=21 | +0.0069 | [+0.0025, +0.0113] | +3.06 | 0.002202 | False | True |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0003 | [-0.0100, +0.0120] | -0.05 | 0.9594 | False | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0071 | [-0.0124, -0.0019] | -2.89 | 0.003805 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0051 | [-0.0106, +0.0000] | -1.95 | 0.05176 | False | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0018 | [-0.0085, +0.0053] | -0.49 | 0.6236 | False | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0047 | [-0.0207, +0.0116] | -0.60 | 0.5507 | False | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0037 | [-0.0126, +0.0046] | -0.88 | 0.3768 | False | False |
| `v_oc_gk` | NIFTY | h=10 | +0.0020 | [-0.0052, +0.0088] | +0.58 | 0.5596 | False | False |
| `v_oc_gk` | NIFTY | h=21 | +0.0089 | [+0.0040, +0.0133] | +3.59 | 0.0003272 | False | True |

**M4a_har_vix vs M3_vix_ols**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0128 | [-0.0308, +0.0058] | -1.67 | 0.09524 | False | False |
| `v_cc` | BANKNIFTY | h=5 | -0.0139 | [-0.0323, +0.0074] | -1.71 | 0.08666 | False | False |
| `v_cc` | BANKNIFTY | h=10 | -0.0148 | [-0.0325, +0.0059] | -1.74 | 0.08268 | False | False |
| `v_cc` | BANKNIFTY | h=21 | -0.0145 | [-0.0281, +0.0011] | -1.90 | 0.05709 | False | False |
| `v_cc` | NIFTY | h=1 | +0.0112 | [+0.0002, +0.0246] | +2.09 | 0.0367 | False | True |
| `v_cc` | NIFTY | h=5 | +0.0012 | [-0.0078, +0.0127] | +0.27 | 0.7875 | False | False |
| `v_cc` | NIFTY | h=10 | +0.0004 | [-0.0098, +0.0140] | +0.07 | 0.9414 | False | False |
| `v_cc` | NIFTY | h=21 | -0.0006 | [-0.0098, +0.0106] | -0.12 | 0.9036 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0268 | [-0.0415, -0.0114] | -4.18 | 2.95e-05 | True | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0119 | [-0.0228, -0.0005] | -2.40 | 0.01637 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0071 | [-0.0160, +0.0024] | -1.69 | 0.09045 | False | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0035 | [-0.0087, +0.0020] | -1.27 | 0.2053 | False | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0247 | [-0.0419, -0.0100] | -2.95 | 0.00317 | True | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0058 | [-0.0154, +0.0034] | -1.32 | 0.1859 | False | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0016 | [-0.0088, +0.0064] | -0.44 | 0.6569 | False | False |
| `v_oc_gk` | NIFTY | h=21 | +0.0003 | [-0.0031, +0.0040] | +0.14 | 0.8888 | False | False |

**M4a_har_vix vs M1_log_har**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0465 | [-0.0813, -0.0119] | -3.05 | 0.002319 | True | False |
| `v_cc` | BANKNIFTY | h=5 | -0.0654 | [-0.1187, -0.0280] | -3.27 | 0.00107 | True | False |
| `v_cc` | BANKNIFTY | h=10 | -0.0636 | [-0.1083, -0.0303] | -3.63 | 0.0002833 | True | False |
| `v_cc` | BANKNIFTY | h=21 | -0.0547 | [-0.0853, -0.0286] | -3.84 | 0.0001216 | True | False |
| `v_cc` | NIFTY | h=1 | -0.0407 | [-0.0670, -0.0148] | -3.03 | 0.002464 | True | False |
| `v_cc` | NIFTY | h=5 | -0.0680 | [-0.1153, -0.0351] | -3.93 | 8.379e-05 | True | False |
| `v_cc` | NIFTY | h=10 | -0.0662 | [-0.1081, -0.0353] | -4.03 | 5.543e-05 | True | False |
| `v_cc` | NIFTY | h=21 | -0.0641 | [-0.0925, -0.0377] | -4.68 | 2.895e-06 | True | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0212 | [-0.0327, -0.0098] | -3.94 | 8.222e-05 | True | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0359 | [-0.0570, -0.0200] | -4.20 | 2.687e-05 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0404 | [-0.0628, -0.0226] | -4.31 | 1.639e-05 | True | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0426 | [-0.0613, -0.0250] | -4.73 | 2.225e-06 | True | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0234 | [-0.0381, -0.0069] | -2.86 | 0.004285 | True | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0451 | [-0.0754, -0.0215] | -3.77 | 0.0001663 | True | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0520 | [-0.0803, -0.0267] | -4.13 | 3.586e-05 | True | False |
| `v_oc_gk` | NIFTY | h=21 | -0.0540 | [-0.0784, -0.0295] | -4.45 | 8.455e-06 | True | False |

#### DM Comparisons — Excluding 2024 Election Window

**M4b_har_x vs M4a_har_vix**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0041 | [-0.0211, +0.0115] | -0.45 | 0.6539 | False | False |
| `v_cc` | BANKNIFTY | h=5 | +0.0021 | [-0.0072, +0.0123] | +0.51 | 0.6106 | False | False |
| `v_cc` | BANKNIFTY | h=10 | +0.0091 | [-0.0077, +0.0313] | +1.01 | 0.311 | False | False |
| `v_cc` | BANKNIFTY | h=21 | +0.0275 | [-0.0071, +0.0826] | +1.16 | 0.248 | False | False |
| `v_cc` | NIFTY | h=1 | +0.0165 | [-0.0100, +0.0411] | +1.43 | 0.154 | False | False |
| `v_cc` | NIFTY | h=5 | -0.0038 | [-0.0170, +0.0074] | -0.68 | 0.4961 | False | False |
| `v_cc` | NIFTY | h=10 | -0.0034 | [-0.0172, +0.0064] | -0.63 | 0.5265 | False | False |
| `v_cc` | NIFTY | h=21 | +0.0027 | [-0.0040, +0.0085] | +0.86 | 0.3911 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0012 | [-0.0103, +0.0091] | -0.23 | 0.8152 | False | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0029 | [-0.0103, +0.0041] | -0.90 | 0.3678 | False | False |
| `v_oc_gk` | BANKNIFTY | h=10 | +0.0047 | [-0.0069, +0.0227] | +0.70 | 0.4864 | False | False |
| `v_oc_gk` | BANKNIFTY | h=21 | +0.0198 | [-0.0033, +0.0598] | +1.17 | 0.2431 | False | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0124 | [-0.0311, +0.0030] | -1.58 | 0.1148 | False | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0067 | [-0.0174, +0.0029] | -1.45 | 0.1462 | False | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0011 | [-0.0107, +0.0064] | -0.26 | 0.792 | False | False |
| `v_oc_gk` | NIFTY | h=21 | +0.0079 | [+0.0029, +0.0121] | +3.10 | 0.001911 | False | True |

**M4a_har_vix vs M3_vix_ols**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0134 | [-0.0291, +0.0009] | -2.11 | 0.03506 | True | False |
| `v_cc` | BANKNIFTY | h=5 | -0.0121 | [-0.0299, +0.0039] | -1.71 | 0.08741 | False | False |
| `v_cc` | BANKNIFTY | h=10 | -0.0111 | [-0.0299, +0.0080] | -1.23 | 0.2188 | False | False |
| `v_cc` | BANKNIFTY | h=21 | -0.0091 | [-0.0252, +0.0096] | -0.96 | 0.3371 | False | False |
| `v_cc` | NIFTY | h=1 | +0.0060 | [-0.0027, +0.0161] | +1.23 | 0.2173 | False | False |
| `v_cc` | NIFTY | h=5 | -0.0039 | [-0.0110, +0.0033] | -1.23 | 0.2175 | False | False |
| `v_cc` | NIFTY | h=10 | -0.0093 | [-0.0213, +0.0004] | -1.91 | 0.05677 | False | False |
| `v_cc` | NIFTY | h=21 | -0.0169 | [-0.0444, +0.0013] | -1.38 | 0.1681 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0280 | [-0.0429, -0.0146] | -4.59 | 4.427e-06 | True | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0173 | [-0.0297, -0.0056] | -3.35 | 0.0008189 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0138 | [-0.0248, -0.0034] | -2.55 | 0.01075 | True | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0068 | [-0.0145, -0.0000] | -1.86 | 0.0633 | False | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0262 | [-0.0466, -0.0097] | -3.17 | 0.001522 | True | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0150 | [-0.0346, -0.0013] | -2.06 | 0.03947 | True | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0128 | [-0.0345, +0.0006] | -1.47 | 0.1416 | False | False |
| `v_oc_gk` | NIFTY | h=21 | -0.0061 | [-0.0186, +0.0016] | -1.09 | 0.2744 | False | False |

**M4a_har_vix vs M1_log_har**

| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |
|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|
| `v_cc` | BANKNIFTY | h=1 | -0.0481 | [-0.0816, -0.0156] | -3.31 | 0.0009378 | True | False |
| `v_cc` | BANKNIFTY | h=5 | -0.0545 | [-0.0867, -0.0265] | -4.30 | 1.679e-05 | True | False |
| `v_cc` | BANKNIFTY | h=10 | -0.0563 | [-0.0890, -0.0279] | -3.85 | 0.0001175 | True | False |
| `v_cc` | BANKNIFTY | h=21 | -0.0410 | [-0.0677, -0.0115] | -2.69 | 0.007049 | True | False |
| `v_cc` | NIFTY | h=1 | -0.0368 | [-0.0578, -0.0096] | -3.00 | 0.002703 | True | False |
| `v_cc` | NIFTY | h=5 | -0.0462 | [-0.0667, -0.0244] | -4.51 | 6.566e-06 | True | False |
| `v_cc` | NIFTY | h=10 | -0.0386 | [-0.0616, -0.0114] | -3.09 | 0.001997 | True | False |
| `v_cc` | NIFTY | h=21 | -0.0084 | [-0.0662, +0.0850] | -0.20 | 0.8407 | False | False |
| `v_oc_gk` | BANKNIFTY | h=1 | -0.0197 | [-0.0293, -0.0099] | -4.42 | 9.912e-06 | True | False |
| `v_oc_gk` | BANKNIFTY | h=5 | -0.0293 | [-0.0402, -0.0184] | -5.54 | 3.08e-08 | True | False |
| `v_oc_gk` | BANKNIFTY | h=10 | -0.0325 | [-0.0452, -0.0198] | -5.16 | 2.5e-07 | True | False |
| `v_oc_gk` | BANKNIFTY | h=21 | -0.0275 | [-0.0477, -0.0029] | -2.28 | 0.02268 | True | False |
| `v_oc_gk` | NIFTY | h=1 | -0.0199 | [-0.0319, -0.0054] | -2.82 | 0.004731 | True | False |
| `v_oc_gk` | NIFTY | h=5 | -0.0291 | [-0.0453, -0.0105] | -3.45 | 0.0005709 | True | False |
| `v_oc_gk` | NIFTY | h=10 | -0.0315 | [-0.0516, -0.0050] | -2.90 | 0.003714 | True | False |
| `v_oc_gk` | NIFTY | h=21 | -0.0184 | [-0.0580, +0.0375] | -0.71 | 0.4751 | False | False |

### A3. Explicit Answer: Do Option-Chain Features Add Anything Beyond `HAR + VIX`?

**No.** Across all **16/16** `(target_proxy, symbol, horizon)` combinations in the full out-of-sample period (and **16/16** excluding the 2024 election window), adding the option-chain/calendar/gap feature set (`M4b_har_x`) **fails to significantly beat** `M4a_har_vix` at the 5% level (**0/16** full wins; **1/48** across all three evaluation slices combined — the lone cell where `M4b` reaches `p < 0.05` is `v_oc_gk/BANKNIFTY/h=5/excl_2020 (diff=-0.0071, p=0.003805)`, fewer than expected by random chance at `alpha = 0.05`). Conversely, `M4a_har_vix` **significantly beats `M4b_har_x`** on **6/48** tests (`v_cc/NIFTY/h=1/excl_2020 (diff=+0.0278, p=0.01139); v_cc/NIFTY/h=10/excl_2020 (diff=+0.0060, p=0.03731); v_cc/NIFTY/h=21/excl_2020 (diff=+0.0069, p=0.002202); v_oc_gk/NIFTY/h=21/full (diff=+0.0078, p=0.002159); v_oc_gk/NIFTY/h=21/excl_2020 (diff=+0.0089, p=0.0003272); v_oc_gk/NIFTY/h=21/excl_2024_election (diff=+0.0079, p=0.001911)`), where extra collinear/noisy option-chain regressors slightly worsen variance extrapolation (and collapse Mincer-Zarnowitz slopes at `h=1`, e.g., `NIFTY v_cc h=1` MZ slope `0.183` for `M4b` vs `1.400` for `M4a`).

Comparing `M4a_har_vix` against single-source baselines on the full period:
- **`M4a_har_vix` vs `M1_log_har`**: beats `M1` on **14/16** full cells (and **44/48** across all slices, e.g., `p <= 0.0047` on `NIFTY` `h=1,5,10` and `BANKNIFTY` across all horizons).
- **`M4a_har_vix` vs `M3_vix_ols`**: beats `M3` significantly on **4/16** full cells (all in `v_oc_gk` short-to-medium horizons: `NIFTY h=1` `p=0.00106`, `BANKNIFTY h=1,5,10` `p=4.69e-6, 0.0070, 0.0446`), while remaining statistically indistinguishable on `v_cc` where `M3` also performs strongly.
- **Selected Production Model:** **`M4a_har_vix`** (lowest parameter variance, avoids chain-feature overfitting, strictly causal from daily index/VIX series, retains intraday HAR information critical for `v_oc_gk`).

---

## Part B. Deployable Package `marketlens_vol/`

Package directory: [code/marketlens_vol/](file:///D:/fno/code/marketlens_vol/)

| Component | Path | Responsibility |
|:---|:---|:---|
| Package spec & init | [pyproject.toml](file:///D:/fno/code/marketlens_vol/pyproject.toml), [__init__.py](file:///D:/fno/code/marketlens_vol/__init__.py) | Package metadata & public exports |
| Calibrator & Trainer | [calibrator.py](file:///D:/fno/code/marketlens_vol/calibrator.py) | Causal M4a fitting (`models.json`) & exceedance/touch multipliers (`calibration.json`) |
| Inference API | [forecaster.py](file:///D:/fno/code/marketlens_vol/forecaster.py) | `expected_move_bands()`, `forecast_vol()`, `vrp_snapshot()` |
| Prediction Log | [prediction_log.py](file:///D:/fno/code/marketlens_vol/prediction_log.py) | Append-only CSV log & realized-horizon outcome scoring (`score_log()`) |
| Daily Pipeline | [daily_update.py](file:///D:/fno/code/marketlens_vol/daily_update.py) | Idempotent F&O + index/VIX update, monthly calibration rebuild, scoring & logging |
| Stored Calibration | [calibration.json](file:///D:/fno/code/marketlens_vol/calibration.json) | 48 regime/horizon entries fitted through `2026-12-11` + `excl_2020` / `excl_2026` sensitivity |
| Stored Models | [models.json](file:///D:/fno/code/marketlens_vol/models.json) | 16 `M4a_har_vix` OLS models (`NIFTY`/`BANKNIFTY` x 2 proxies x 4 horizons) + 252d VRP tail |
| Seeded Log | [prediction_log.csv](file:///D:/fno/code/marketlens_vol/data/prediction_log.csv) | 8 initial rows logged from `2026-12-11` close |
| Pytest Suite | [test_marketlens_vol.py](file:///D:/fno/code/marketlens_vol/tests/test_marketlens_vol.py) | Causality, monotonicity, score alignment, idempotency & reproducibility tests |

### B1. Calibration Multipliers & Sensitivity (`calibration.json`)

![Calibration Sensitivity](plots/calibration_sensitivity.png)

All-regime summary (`fit_date = 2026-12-11`, `effective_n = n / h`):

| Symbol (`iv_source`) | Horizon | n | eff_n | k (32%) | k (10%) | k (5%) | Touch +-0.5σ | Touch +-1.0σ | Touch +-1.5σ | k(32%) Ex-2020 | k(32%) Ex-2026 |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NIFTY (`india_vix`) | h=1 | 4067 | 4067.00 | 0.786 | 1.375 | 1.697 | 0.853 | 0.370 | 0.133 | 0.787 | 0.784 |
| NIFTY (`india_vix`) | h=5 | 4063 | 812.60 | 0.872 | 1.442 | 1.773 | 0.924 | 0.449 | 0.170 | 0.873 | 0.870 |
| NIFTY (`india_vix`) | h=10 | 4058 | 405.80 | 0.871 | 1.473 | 1.784 | 0.937 | 0.467 | 0.174 | 0.871 | 0.865 |
| NIFTY (`india_vix`) | h=21 | 4047 | 192.71 | 0.880 | 1.481 | 1.765 | 0.946 | 0.475 | 0.187 | 0.873 | 0.874 |
| NIFTY (`iv_30d_monthly`) | h=1 | 4998 | 4998.00 | 0.828 | 1.442 | 1.792 | 0.883 | 0.409 | 0.155 | 0.828 | 0.826 |
| NIFTY (`iv_30d_monthly`) | h=5 | 4998 | 999.60 | 0.931 | 1.524 | 1.869 | 0.939 | 0.493 | 0.200 | 0.931 | 0.929 |
| NIFTY (`iv_30d_monthly`) | h=10 | 4998 | 499.80 | 0.928 | 1.555 | 1.909 | 0.959 | 0.522 | 0.207 | 0.928 | 0.928 |
| NIFTY (`iv_30d_monthly`) | h=21 | 4991 | 237.67 | 0.967 | 1.601 | 1.935 | 0.969 | 0.543 | 0.233 | 0.963 | 0.963 |
| BANKNIFTY (`iv_30d_monthly`) | h=1 | 3301 | 3301.00 | 0.850 | 1.548 | 1.939 | 0.905 | 0.455 | 0.189 | 0.842 | 0.844 |
| BANKNIFTY (`iv_30d_monthly`) | h=5 | 3297 | 659.40 | 0.946 | 1.623 | 2.033 | 0.943 | 0.535 | 0.244 | 0.943 | 0.950 |
| BANKNIFTY (`iv_30d_monthly`) | h=10 | 3292 | 329.20 | 0.944 | 1.669 | 2.089 | 0.962 | 0.565 | 0.244 | 0.943 | 0.951 |
| BANKNIFTY (`iv_30d_monthly`) | h=21 | 3285 | 156.43 | 1.006 | 1.769 | 2.221 | 0.974 | 0.583 | 0.274 | 1.003 | 1.005 |

### B2. Seeded Prediction Log (`2026-12-11` Close)

| Symbol | Horizon | Spot | IV Source | IV (%) | VIX (%) | Regime | Forecast Vol (%) | 68% Band | 90% Band | 95% Band | VRP | VRP Pct | Below Med |
|:---|---:|---:|:---|---:|---:|:---|---:|:---|:---|:---|---:|---:|:---:|
| NIFTY | h=1 | 25921.80 | `india_vix` | 14.85 | 14.85 | `vix_13_20` | 12.96% | [25733.3, 26111.7] | [25587.7, 26260.3] | [25504.9, 26345.6] | +0.00526 | 0.361 | True |
| NIFTY | h=5 | 25921.80 | `india_vix` | 14.85 | 14.85 | `vix_13_20` | 13.05% | [25443.9, 26408.7] | [25150.0, 26717.3] | [24964.9, 26915.4] | +0.00501 | 0.508 | False |
| NIFTY | h=10 | 25921.80 | `india_vix` | 14.85 | 14.85 | `vix_13_20` | 13.26% | [25244.2, 26617.6] | [24772.5, 27124.5] | [24541.1, 27380.1] | +0.00446 | 0.508 | False |
| NIFTY | h=21 | 25921.80 | `india_vix` | 14.85 | 14.85 | `vix_13_20` | 13.96% | [24939.0, 26943.3] | [24265.9, 27690.7] | [23943.5, 28063.6] | +0.00258 | 0.472 | True |
| BANKNIFTY | h=1 | 64552.90 | `iv_30d_monthly` | 16.96 | 14.85 | `vix_13_20` | 16.55% | [63980.8, 65130.1] | [63496.1, 65627.3] | [63207.3, 65927.1] | -0.00533 | 0.282 | True |
| BANKNIFTY | h=5 | 64552.90 | `iv_30d_monthly` | 16.96 | 14.85 | `vix_13_20` | 17.66% | [63124.9, 66013.2] | [62067.7, 67137.6] | [61422.5, 67842.8] | -0.00912 | 0.294 | True |
| BANKNIFTY | h=10 | 64552.90 | `iv_30d_monthly` | 16.96 | 14.85 | `vix_13_20` | 17.81% | [62541.7, 66628.8] | [60779.7, 68560.3] | [59840.7, 69636.2] | -0.00968 | 0.325 | True |
| BANKNIFTY | h=21 | 64552.90 | `iv_30d_monthly` | 16.96 | 14.85 | `vix_13_20` | 18.41% | [61436.0, 67827.9] | [58825.2, 70838.3] | [57628.3, 72309.5] | -0.01183 | 0.262 | True |

### B3. How to Call Each Function (Worked Examples from `2026-12-11` Close)

Run Python with `PYTHONPATH=D:\fno\code` (or install editable into an environment with writable site-packages).

```python
import marketlens_vol as mv
from marketlens_vol.daily_update import run_daily_update

# 1. Worked Example — NIFTY (2026-12-11 close, h=5 trading days)
nifty_bands = mv.expected_move_bands('NIFTY', spot=25921.80, iv=14.85, h=5, iv_source='india_vix', vix=14.85)
nifty_feats = {'log_v_d': -2.084210337139353, 'log_v_w': -2.2371724807626605, 'log_v_m': -1.8720432942394551, 'log_vix': -1.9071703207393829}
nifty_fvol = mv.forecast_vol('NIFTY', h=5, features=nifty_feats)  # uses M4a_har_vix fit through 2026-12-11
nifty_hist = mv.load_model_store()['models']['NIFTY|v_cc|h5']['vrp_history_tail_252']
nifty_vrp = mv.vrp_snapshot(vix=14.85, forecast_rv=nifty_fvol['forecast_var'], history=nifty_hist)

# 2. Worked Example — BANKNIFTY (2026-12-11 close, h=5 trading days)
bn_bands = mv.expected_move_bands('BANKNIFTY', spot=64552.90, iv=16.959864, h=5, iv_source='iv_30d_monthly', vix=14.85)
bn_feats = {'log_v_d': -1.7782021632780007, 'log_v_w': -2.3784767836141882, 'log_v_m': -1.5046686219517598, 'log_vix': -1.9071703207393829}
bn_fvol = mv.forecast_vol('BANKNIFTY', h=5, features=bn_feats)
bn_hist = mv.load_model_store()['models']['BANKNIFTY|v_cc|h5']['vrp_history_tail_252']
bn_vrp = mv.vrp_snapshot(vix=14.85, forecast_rv=bn_fvol['forecast_var'], history=bn_hist)

# 3. Log scoring & incremental daily update:
score_summary = mv.score_log()  # scans prediction_log.csv and scores any row whose h-day outcome exists in store
# run_daily_update('path/to/new_fno.csv', nifty_index_rows='nifty.csv', banknifty_index_rows='bn.csv', vix_rows='vix.csv')
```

**Verified Worked Outputs (`h=5`, `2026-12-11` close):**

- **NIFTY** (`spot=25921.80`, `iv=14.8500%` from `india_vix`, `vix=14.85%`, `regime=vix_13_20`):
  - `expected_move_bands`: `fit_date=2026-12-11`, `n=2382` (`effective_n=476.4`), `sigma_h=0.020918` (`±547.93 pts`), 68% `[25443.90, 26408.68]` (`k=0.8896`), 90% `[25149.96, 26717.32]` (`k=1.4451`), 95% `[24964.92, 26915.35]` (`k=1.7981`), touch rates `0.5σ=0.923`, `1.0σ=0.451`, `1.5σ=0.176`.
  - `forecast_vol`: `model=M4a_har_vix`, `target_proxy=v_cc`, `fit_date=2026-12-11` (`n_train=4063`), `forecast_vol_pct=13.0532%` (`forecast_var=0.017039`, `smear_factor=1.371761`).
  - `vrp_snapshot`: `vrp=+0.005014` (`vix_var=0.022052`, `vol_spread=+1.80%`), `percentile=0.5079` (`50.8%` of `252`-day trailing history), `trailing_median=+0.004718`, `below_trailing_median=False`.
- **BANKNIFTY** (`spot=64552.90`, `iv=16.9599%` from `iv_30d_monthly`, `vix=14.85%`, `regime=vix_13_20`):
  - `expected_move_bands`: `fit_date=2026-12-11`, `n=1964` (`effective_n=392.8`), `sigma_h=0.023890` (`±1560.70 pts`), 68% `[63124.87, 66013.24]` (`k=0.9364`), 90% `[62067.68, 67137.63]` (`k=1.6434`), 95% `[61422.51, 67842.83]` (`k=2.0808`), touch rates `0.5σ=0.938`, `1.0σ=0.525`, `1.5σ=0.237`.
  - `forecast_vol`: `model=M4a_har_vix`, `target_proxy=v_cc`, `fit_date=2026-12-11` (`n_train=4063`), `forecast_vol_pct=17.6551%` (`forecast_var=0.031170`, `smear_factor=1.416682`).
  - `vrp_snapshot`: `vrp=-0.009118` (`vix_var=0.022052`, `vol_spread=-2.81%`), `percentile=0.2937` (`29.4%` of `252`-day trailing history), `trailing_median=+0.000734`, `below_trailing_median=True`.

---

## Verification & Honest Gaps (`NOT DONE` / `UNKNOWN`)

- **Pytest verification:** `$env:PYTHONPATH='D:\fno\code'; pytest -p no:cacheprovider D:\fno\code\marketlens_vol\tests\test_marketlens_vol.py -v` — **5/5 passed** (`test_no_lookahead_in_calibration_features_and_models`, `test_bands_monotone_in_confidence_and_api_contracts`, `test_score_log_aligns_outcomes_accurately`, `test_idempotent_daily_update_and_monthly_calibration_rebuild`, `test_reproducibility_ablation_and_package`). Note that `daily_update` and `score_log` mutating tests run strictly against `tmp_path` isolated copies; `D:/fno/store`, `D:/fno/RAW DATA`, `D:/fno/external`, and `D:/fno/research/config.yaml` remain untouched.

- **NOT DONE — System-wide `pip install -e`:** Editable install failed inside the sandbox due to user site-packages permissions (`Access is denied`). Package usage inside scripts/notebooks requires `PYTHONPATH=D:\fno\code` or installing inside a writable virtualenv.

- **NOT DONE — Live forward scoring past `2026-12-11`:** No market data exists after `2026-12-11` in `D:/fno/RAW DATA`, so the 8 initial rows in `prediction_log.csv` remain unscored until subsequent trading days arrive via `run_daily_update(...)`.

- **UNKNOWN — Statistical significance between `M4a` and `M3` on `v_cc`:** While `M4a` beats `M3` on `v_oc_gk` at short-to-medium horizons, DM p-values between `M4a` and `M3` on `v_cc` do not reach 5% on full-period tests (`p >= 0.10`). Both capture essentially the same forward implied+realized signal for close-to-close volatility.

- **Caveat — Overlapping calibration windows:** `calibration.json` multipliers use overlapping `h`-day windows across consecutive trading days; `effective_n = round(n / h, 2)` is stored alongside raw `n` so downstream users observe the approximate independent sample size (at `h=21`, `effective_n = 192.71` for all-regime NIFTY India VIX vs `34.14` in `vix_lt_13`; `156.43` for BANKNIFTY `iv_30d_monthly` all-regime vs `29.86` in `vix_lt_13` and `31.52` in `vix_gt_20`).

