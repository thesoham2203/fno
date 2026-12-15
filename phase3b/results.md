# Phase 3b Report: VRP Own-IV Fix, Sparse-Regime Shrinkage, Tail Sensitivity & CLI Dashboard

- **Package location:** [code/marketlens_vol/](file:///D:/fno/code/marketlens_vol/)
- **Calibration & model fit date:** `2026-12-11` (`48` entries in [calibration.json](file:///D:/fno/code/marketlens_vol/calibration.json); 16 models in [models.json](file:///D:/fno/code/marketlens_vol/models.json))
- **Fixed API note:** `"EOD-based, ATM implied volatility only; not a trading signal"`

## 1. VRP Fix (`BANKNIFTY` Own `iv_30d_monthly`) & Append-Only Log

- **`BANKNIFTY` `vrp_snapshot`:** now requires `BANKNIFTY`'s own `iv_30d_monthly` as implied variance (`(iv_30d_monthly / 100)^2 - forecast_rv`) and rejects India-VIX-only calls with `ValueError`. `NIFTY` retains `india_vix`.
- **`252`-day VRP history tail:** rebuilt uniformly for both symbols as `(own_iv / 100)^2 - forecast_rv` over causal dates strictly prior to `fit_date` (`models.json` `vrp_definition = own_iv_var_minus_forecast_rv`). Forecast model (`M4a_har_vix`) OLS covariates (`HAR + log India VIX`) are unchanged.
- **Append-only [prediction_log.csv](file:///D:/fno/code/marketlens_vol/data/prediction_log.csv):** preserved all `8` `version=1` rows untouched, marked the `4` legacy `BANKNIFTY` rows `superseded=True`, and appended `4` corrected `BANKNIFTY` `version=2` rows (`12` total rows).

| Horizon | Old V1 `vrp` (India VIX) | Old V1 Pct | Old V1 Superseded | New V2 `vrp` (`iv_30d_monthly`) | New V2 Pct | New V2 Below Med |
|---:|---:|---:|:---:|---:|---:|:---:|
| h=1 | -0.00533 | 0.282 | True | +0.00138 | 0.659 | False |
| h=5 | -0.00912 | 0.294 | True | -0.00241 | 0.389 | True |
| h=10 | -0.00968 | 0.325 | True | -0.00296 | 0.393 | True |
| h=21 | -0.01183 | 0.262 | True | -0.00512 | 0.452 | True |

## 2. Sparse-Regime Shrinkage (`effective_n < 100`)

For any regime-specific entry with `effective_n < 100`, all three exceedance multipliers shrink toward the all-regime multiplier: `k_shrunk = (eff_n * k_regime + 100 * k_all) / (eff_n + 100)`.

| Entry (`symbol|iv_src|horizon|regime`) | n | eff_n | k(32%) Raw -> Shrunk (All) | k(10%) Raw -> Shrunk (All) | k(5%) Raw -> Shrunk (All) |
|:---|---:|---:|:---|:---|:---|
| `NIFTY|india_vix|h10|vix_lt_13` | 717 | 71.70 | 0.915 -> 0.890 (0.871) | 1.481 -> 1.476 (1.473) | 1.660 -> 1.732 (1.784) |
| `NIFTY|india_vix|h10|vix_gt_20` | 964 | 96.40 | 0.802 -> 0.837 (0.871) | 1.329 -> 1.402 (1.473) | 1.604 -> 1.696 (1.784) |
| `NIFTY|india_vix|h21|vix_lt_13` | 717 | 34.14 | 0.961 -> 0.901 (0.880) | 1.610 -> 1.514 (1.481) | 1.957 -> 1.814 (1.765) |
| `NIFTY|india_vix|h21|vix_gt_20` | 964 | 45.90 | 0.805 -> 0.857 (0.880) | 1.211 -> 1.396 (1.481) | 1.469 -> 1.672 (1.765) |
| `NIFTY|iv_30d_monthly|h10|vix_lt_13` | 644 | 64.40 | 0.986 -> 0.950 (0.928) | 1.569 -> 1.561 (1.555) | 1.812 -> 1.871 (1.909) |
| `NIFTY|iv_30d_monthly|h10|vix_gt_20` | 888 | 88.80 | 0.838 -> 0.885 (0.928) | 1.415 -> 1.489 (1.555) | 1.737 -> 1.828 (1.909) |
| `NIFTY|iv_30d_monthly|h21|vix_lt_13` | 644 | 30.67 | 1.056 -> 0.988 (0.967) | 1.745 -> 1.635 (1.601) | 2.181 -> 1.993 (1.935) |
| `NIFTY|iv_30d_monthly|h21|vix_gt_20` | 888 | 42.29 | 0.852 -> 0.933 (0.967) | 1.292 -> 1.509 (1.601) | 1.549 -> 1.821 (1.935) |
| `BANKNIFTY|iv_30d_monthly|h10|vix_lt_13` | 627 | 62.70 | 0.961 -> 0.950 (0.944) | 1.553 -> 1.624 (1.669) | 1.787 -> 1.972 (2.089) |
| `BANKNIFTY|iv_30d_monthly|h10|vix_gt_20` | 662 | 66.20 | 0.924 -> 0.936 (0.944) | 1.539 -> 1.617 (1.669) | 1.964 -> 2.039 (2.089) |
| `BANKNIFTY|iv_30d_monthly|h21|vix_lt_13` | 627 | 29.86 | 1.029 -> 1.011 (1.006) | 1.667 -> 1.746 (1.769) | 2.233 -> 2.224 (2.221) |
| `BANKNIFTY|iv_30d_monthly|h21|vix_13_20` | 1952 | 92.95 | 1.011 -> 1.008 (1.006) | 1.898 -> 1.831 (1.769) | 2.318 -> 2.268 (2.221) |
| `BANKNIFTY|iv_30d_monthly|h21|vix_gt_20` | 662 | 31.52 | 0.954 -> 0.993 (1.006) | 1.534 -> 1.713 (1.769) | 1.864 -> 2.136 (2.221) |

## 3. Tail Sensitivity (`k(10%)` & `k(5%)` Excl. 2020 and Excl. 2026)

All 48 entries in `calibration.json` include `k_32pct`, `k_10pct`, `k_05pct` (and `*_shrunk`) inside `sensitivity.excl_2020` and `sensitivity.excl_2026`:

| Entry (`symbol|iv_src|horizon|regime`) | eff_n (All/Ex20/Ex26) | k(10%) All | k(10%) Ex-2020 | k(10%) Ex-2026 | k(5%) All | k(5%) Ex-2020 | k(5%) Ex-2026 |
|:---|---:|---:|---:|---:|---:|---:|---:|
| `NIFTY|india_vix|h1|all` | 4067.0 / 3815.0 / 3834.0 | 1.375 | 1.376 | 1.356 | 1.697 | 1.685 | 1.680 |
| `NIFTY|india_vix|h1|vix_lt_13` | 717.0 / 714.0 / 641.0 | 1.331 | 1.327 | 1.306 | 1.583 | 1.571 | 1.517 |
| `NIFTY|india_vix|h1|vix_13_20` | 2386.0 / 2312.0 / 2248.0 | 1.387 | 1.387 | 1.364 | 1.733 | 1.726 | 1.719 |
| `NIFTY|india_vix|h1|vix_gt_20` | 964.0 / 789.0 / 945.0 | 1.388 | 1.397 | 1.386 | 1.720 | 1.717 | 1.714 |
| `NIFTY|india_vix|h5|all` | 812.6 / 762.2 / 766.8 | 1.442 | 1.437 | 1.435 | 1.773 | 1.753 | 1.757 |
| `NIFTY|india_vix|h5|vix_lt_13` | 143.4 / 142.8 / 128.2 | 1.494 | 1.494 | 1.492 | 1.794 | 1.796 | 1.812 |
| `NIFTY|india_vix|h5|vix_13_20` | 476.4 / 461.6 / 449.6 | 1.445 | 1.442 | 1.437 | 1.798 | 1.790 | 1.774 |
| `NIFTY|india_vix|h5|vix_gt_20` | 192.8 / 157.8 / 189.0 | 1.377 | 1.346 | 1.377 | 1.695 | 1.632 | 1.693 |
| `NIFTY|india_vix|h10|all` | 405.8 / 380.6 / 383.4 | 1.473 | 1.445 | 1.441 | 1.784 | 1.742 | 1.753 |
| `NIFTY|india_vix|h10|vix_lt_13` | 71.7 / 71.4 / 64.1 | 1.481 | 1.481 | 1.449 | 1.660 | 1.660 | 1.623 |
| `NIFTY|india_vix|h10|vix_13_20` | 237.7 / 230.3 / 224.8 | 1.533 | 1.522 | 1.523 | 1.850 | 1.824 | 1.805 |
| `NIFTY|india_vix|h10|vix_gt_20` | 96.4 / 78.9 / 94.5 | 1.329 | 1.272 | 1.315 | 1.604 | 1.520 | 1.612 |
| `NIFTY|india_vix|h21|all` | 192.7 / 180.7 / 182.6 | 1.481 | 1.472 | 1.451 | 1.765 | 1.748 | 1.689 |
| `NIFTY|india_vix|h21|vix_lt_13` | 34.1 / 34.0 / 30.5 | 1.610 | 1.610 | 1.547 | 1.957 | 1.957 | 1.865 |
| `NIFTY|india_vix|h21|vix_13_20` | 112.7 / 109.1 / 107.0 | 1.540 | 1.510 | 1.493 | 1.852 | 1.802 | 1.774 |
| `NIFTY|india_vix|h21|vix_gt_20` | 45.9 / 37.6 / 45.0 | 1.211 | 1.140 | 1.216 | 1.469 | 1.366 | 1.476 |
| `NIFTY|iv_30d_monthly|h1|all` | 4998.0 / 4761.0 / 4810.0 | 1.442 | 1.442 | 1.435 | 1.792 | 1.781 | 1.773 |
| `NIFTY|iv_30d_monthly|h1|vix_lt_13` | 644.0 / 641.0 / 573.0 | 1.388 | 1.385 | 1.372 | 1.654 | 1.638 | 1.583 |
| `NIFTY|iv_30d_monthly|h1|vix_13_20` | 2185.0 / 2113.0 / 2075.0 | 1.472 | 1.473 | 1.467 | 1.835 | 1.821 | 1.818 |
| `NIFTY|iv_30d_monthly|h1|vix_gt_20` | 888.0 / 726.0 / 881.0 | 1.449 | 1.449 | 1.449 | 1.812 | 1.798 | 1.810 |
| `NIFTY|iv_30d_monthly|h5|all` | 999.6 / 952.2 / 962.0 | 1.524 | 1.514 | 1.515 | 1.869 | 1.850 | 1.860 |
| `NIFTY|iv_30d_monthly|h5|vix_lt_13` | 128.8 / 128.2 / 114.6 | 1.560 | 1.562 | 1.540 | 1.892 | 1.898 | 1.900 |
| `NIFTY|iv_30d_monthly|h5|vix_13_20` | 437.0 / 422.6 / 415.0 | 1.545 | 1.538 | 1.539 | 1.919 | 1.919 | 1.916 |
| `NIFTY|iv_30d_monthly|h5|vix_gt_20` | 177.6 / 145.2 / 176.2 | 1.472 | 1.430 | 1.467 | 1.822 | 1.727 | 1.819 |
| `NIFTY|iv_30d_monthly|h10|all` | 499.8 / 476.1 / 481.0 | 1.555 | 1.543 | 1.548 | 1.909 | 1.875 | 1.899 |
| `NIFTY|iv_30d_monthly|h10|vix_lt_13` | 64.4 / 64.1 / 57.3 | 1.569 | 1.569 | 1.557 | 1.812 | 1.813 | 1.791 |
| `NIFTY|iv_30d_monthly|h10|vix_13_20` | 218.5 / 211.3 / 207.5 | 1.621 | 1.611 | 1.615 | 1.988 | 1.960 | 1.966 |
| `NIFTY|iv_30d_monthly|h10|vix_gt_20` | 88.8 / 72.6 / 88.1 | 1.415 | 1.362 | 1.411 | 1.737 | 1.628 | 1.750 |
| `NIFTY|iv_30d_monthly|h21|all` | 237.7 / 226.4 / 229.1 | 1.601 | 1.591 | 1.586 | 1.935 | 1.909 | 1.881 |
| `NIFTY|iv_30d_monthly|h21|vix_lt_13` | 30.7 / 30.5 / 27.3 | 1.745 | 1.748 | 1.697 | 2.181 | 2.193 | 2.056 |
| `NIFTY|iv_30d_monthly|h21|vix_13_20` | 103.7 / 100.3 / 98.8 | 1.635 | 1.614 | 1.601 | 2.002 | 1.935 | 1.903 |
| `NIFTY|iv_30d_monthly|h21|vix_gt_20` | 42.3 / 34.6 / 42.0 | 1.292 | 1.227 | 1.295 | 1.549 | 1.449 | 1.550 |
| `BANKNIFTY|iv_30d_monthly|h1|all` | 3301.0 / 3079.0 / 3105.0 | 1.548 | 1.548 | 1.546 | 1.939 | 1.935 | 1.935 |
| `BANKNIFTY|iv_30d_monthly|h1|vix_lt_13` | 627.0 / 624.0 / 556.0 | 1.463 | 1.462 | 1.455 | 1.792 | 1.784 | 1.778 |
| `BANKNIFTY|iv_30d_monthly|h1|vix_13_20` | 1968.0 / 1896.0 / 1850.0 | 1.545 | 1.543 | 1.542 | 1.972 | 1.962 | 1.961 |
| `BANKNIFTY|iv_30d_monthly|h1|vix_gt_20` | 662.0 / 515.0 / 655.0 | 1.621 | 1.653 | 1.620 | 1.984 | 1.969 | 1.969 |
| `BANKNIFTY|iv_30d_monthly|h5|all` | 659.4 / 615.0 / 621.0 | 1.623 | 1.603 | 1.621 | 2.033 | 1.995 | 2.030 |
| `BANKNIFTY|iv_30d_monthly|h5|vix_lt_13` | 125.4 / 124.8 / 111.2 | 1.600 | 1.606 | 1.626 | 1.928 | 1.929 | 1.933 |
| `BANKNIFTY|iv_30d_monthly|h5|vix_13_20` | 392.8 / 378.4 / 370.0 | 1.643 | 1.626 | 1.626 | 2.081 | 2.079 | 2.075 |
| `BANKNIFTY|iv_30d_monthly|h5|vix_gt_20` | 132.4 / 103.0 / 131.0 | 1.586 | 1.535 | 1.580 | 2.032 | 1.866 | 2.022 |
| `BANKNIFTY|iv_30d_monthly|h10|all` | 329.2 / 307.0 / 310.5 | 1.669 | 1.649 | 1.658 | 2.089 | 2.060 | 2.068 |
| `BANKNIFTY|iv_30d_monthly|h10|vix_lt_13` | 62.7 / 62.4 / 55.6 | 1.553 | 1.553 | 1.571 | 1.787 | 1.789 | 1.816 |
| `BANKNIFTY|iv_30d_monthly|h10|vix_13_20` | 195.9 / 188.7 / 185.0 | 1.783 | 1.769 | 1.755 | 2.244 | 2.237 | 2.189 |
| `BANKNIFTY|iv_30d_monthly|h10|vix_gt_20` | 66.2 / 51.5 / 65.5 | 1.539 | 1.503 | 1.532 | 1.964 | 1.785 | 1.974 |
| `BANKNIFTY|iv_30d_monthly|h21|all` | 156.4 / 145.9 / 147.9 | 1.769 | 1.728 | 1.724 | 2.221 | 2.165 | 2.147 |
| `BANKNIFTY|iv_30d_monthly|h21|vix_lt_13` | 29.9 / 29.7 / 26.5 | 1.667 | 1.668 | 1.655 | 2.233 | 2.236 | 2.167 |
| `BANKNIFTY|iv_30d_monthly|h21|vix_13_20` | 93.0 / 89.5 / 88.1 | 1.898 | 1.870 | 1.854 | 2.318 | 2.259 | 2.231 |
| `BANKNIFTY|iv_30d_monthly|h21|vix_gt_20` | 31.5 / 24.5 / 31.2 | 1.534 | 1.436 | 1.536 | 1.864 | 1.662 | 1.868 |

## 4. API Provenance, Warnings & CLI Report Output

- Every API return dictionary (`expected_move_bands`, `forecast_vol`, `vrp_snapshot`, `append_prediction`, `score_log`, `run_daily_update`) includes `effective_n`, `fit_date`, `model`, `warnings`/`warning`, and `note = "EOD-based, ATM implied volatility only; not a trading signal"`.

**`python -m marketlens_vol.report --symbol NIFTY`**
```text
=== MARKETLENS VOLATILITY SUMMARY: NIFTY (2026-12-11) ===
Spot: 25,921.80 | Own IV: 14.85% (india_vix) | India VIX: 14.85% | Regime: vix_13_20 | Model: M4a_har_vix (fit: 2026-12-11)

h   | EffN    | 68% Band (k)             | 90% Band (k)             | 95% Band (k)             | Touch (0.5/1.0/1.5s)
----+---------+--------------------------+--------------------------+--------------------------+---------------------
h=1 | 2386.0  | [25733.3, 26111.7] (0.78) | [25587.7, 26260.3] (1.39) | [25504.9, 26345.6] (1.73) | 0.85 / 0.36 / 0.13
h=5 |  476.4  | [25443.9, 26408.7] (0.89) | [25150.0, 26717.3] (1.45) | [24964.9, 26915.4] (1.80) | 0.92 / 0.45 / 0.18
h=10|  237.7  | [25244.2, 26617.6] (0.90) | [24772.5, 27124.5] (1.53) | [24541.1, 27380.1] (1.85) | 0.93 / 0.48 / 0.19
h=21|  112.7  | [24939.0, 26943.3] (0.90) | [24265.9, 27690.7] (1.54) | [23943.5, 28063.6] (1.85) | 0.94 / 0.49 / 0.21

h   | FcastVol | Own IV | Spread    | VRP        | PctRank | MedFlag       | Hist EffN
----+----------+--------+-----------+------------+---------+---------------+----------
h=1 |   12.96% | 14.85% |   +1.89%  |  +0.00526  |   57.1% | AT/ABOVE MED  |   252.0
h=5 |   13.05% | 14.85% |   +1.80%  |  +0.00501  |   57.9% | AT/ABOVE MED  |    50.4
h=10|   13.26% | 14.85% |   +1.59%  |  +0.00446  |   61.1% | AT/ABOVE MED  |    25.2
h=21|   13.96% | 14.85% |   +0.89%  |  +0.00258  |   59.9% | AT/ABOVE MED  |    12.0

Warnings:
  - h=5: Limited VRP history effective sample size (effective_n=50.4 < 100).
  - h=10: Limited VRP history effective sample size (effective_n=25.2 < 100).
  - h=21: Limited VRP history effective sample size (effective_n=12.0 < 100).
Note: EOD-based, ATM implied volatility only; not a trading signal
```

**`python -m marketlens_vol.report --symbol BANKNIFTY`**
```text
=== MARKETLENS VOLATILITY SUMMARY: BANKNIFTY (2026-12-11) ===
Spot: 64,552.90 | Own IV: 16.96% (iv_30d_monthly) | India VIX: 14.85% | Regime: vix_13_20 | Model: M4a_har_vix (fit: 2026-12-11)

h   | EffN    | 68% Band (k)             | 90% Band (k)             | 95% Band (k)             | Touch (0.5/1.0/1.5s)
----+---------+--------------------------+--------------------------+--------------------------+---------------------
h=1 | 1968.0  | [63980.8, 65130.1] (0.83) | [63496.1, 65627.3] (1.55) | [63207.3, 65927.1] (1.97) | 0.90 / 0.45 / 0.19
h=5 |  392.8  | [63124.9, 66013.2] (0.94) | [62067.7, 67137.6] (1.64) | [61422.5, 67842.8] (2.08) | 0.94 / 0.52 / 0.24
h=10|  195.9  | [62541.7, 66628.8] (0.94) | [60779.7, 68560.3] (1.78) | [59840.7, 69636.2] (2.24) | 0.97 / 0.55 / 0.25
h=21|   93.0* | [61443.9, 67819.2] (1.01) | [59017.3, 70607.7] (1.83) | [57769.7, 72132.6] (2.27) | 0.97 / 0.57 / 0.30

h   | FcastVol | Own IV | Spread    | VRP        | PctRank | MedFlag       | Hist EffN
----+----------+--------+-----------+------------+---------+---------------+----------
h=1 |   16.55% | 16.96% |   +0.41%  |  +0.00138  |   65.9% | AT/ABOVE MED  |   252.0
h=5 |   17.66% | 16.96% |   -0.70%  |  -0.00241  |   38.9% | BELOW MEDIAN  |    50.4
h=10|   17.81% | 16.96% |   -0.85%  |  -0.00296  |   39.3% | BELOW MEDIAN  |    25.2
h=21|   18.41% | 16.96% |   -1.45%  |  -0.00512  |   45.2% | BELOW MEDIAN  |    12.0

Warnings:
  - h=5: Limited VRP history effective sample size (effective_n=50.4 < 100).
  - h=10: Limited VRP history effective sample size (effective_n=25.2 < 100).
  - h=21: Sparse regime 'vix_13_20' (effective_n=92.95 < 100); multipliers shrunk toward 'all' prior (weight=100).
  - h=21: Limited VRP history effective sample size (effective_n=12.0 < 100).
Note: EOD-based, ATM implied volatility only; not a trading signal
```

## 5. Verification & `NOT DONE` / `UNKNOWN`

- **Pytest suite:** `$env:PYTHONPATH='D:\fno\code'; pytest -p no:cacheprovider D:\fno\code\marketlens_vol\tests\test_marketlens_vol.py -v` covers VRP own-IV enforcement & 252-day history verification, shrinkage limits (`eff_n -> 0` and `eff_n -> inf`), tail sensitivity keys, warning/provenance metadata, append-only versioned log migration, `daily_update` idempotency, reproducibility, and the `report` CLI.
- **NOT DONE — System-wide `pip install -e`:** User site-packages directory is not writable inside the sandbox; scripts invoke the package via `PYTHONPATH=D:\fno\code`.
- **NOT DONE — Live post-`2026-12-11` forward scoring:** No market files exist after `2026-12-11` in `D:/fno/RAW DATA`, so all 8 active rows in `prediction_log.csv` remain unscored until new EOD data arrives.
- **UNKNOWN — Unshrunk vs shrunk out-of-sample tail coverage:** Sparse-regime shrinkage weights (`prior_weight = 100`) follow an analytical empirical-Bayes rule rather than a post-shrinkage OOS backtest re-sweep; tail sensitivity shows removing 2020 markedly reduces `vix_gt_20` `k(5%)` raw sample size (e.g., `NIFTY india_vix h=21`: `eff_n` drops `45.90 -> 37.57`), motivating the shrinkage prior.
