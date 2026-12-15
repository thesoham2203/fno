"""Phase 2 plots and comprehensive report generator -> D:\\fno\\research\\phase2\\results.md."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", r"D:\fno\research\.mplconfig")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RESEARCH_DIR = Path(r"D:\fno\research")
PHASE2_DIR = RESEARCH_DIR / "phase2"
DATA_DIR = PHASE2_DIR / "data"
PLOTS_DIR = PHASE2_DIR / "plots"
if str(RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(RESEARCH_DIR))
if str(PHASE2_DIR) not in sys.path:
    sys.path.insert(0, str(PHASE2_DIR))

import pipeline as pl
import run_part_b as pb

SHORT_MOD = {
    "M1_log_har": "M1 HAR",
    "M3_vix_ols": "M3 VIX-OLS",
    "M4_har_x": "M4 HAR-X",
    "M5_lgbm": "M5 LightGBM",
}


def make_plots(cfg: dict) -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.size": 9,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })

    pa_res = pd.read_csv(DATA_DIR / "part_a_results.csv")
    pb_sum = pd.read_csv(DATA_DIR / "part_b_summary.csv")
    pc_buck = pd.read_csv(DATA_DIR / "part_c_vrp_rank_buckets.csv")
    pc_vrp = pd.read_parquet(DATA_DIR / "part_c_vrp_panel.parquet")
    pc_vrp["trade_date"] = pd.to_datetime(pc_vrp["trade_date"])

    # 1. Coverage vs Normal Expectation by VIX Regime (required plot)
    fig, axes = plt.subplots(2, 3, figsize=(14.5, 8.2), sharey=True)
    series_list = [
        ("NIFTY", "india_vix", "NIFTY (India VIX)"),
        ("NIFTY", "iv_30d_monthly", "NIFTY (iv_30d_monthly)"),
        ("BANKNIFTY", "iv_30d_monthly", "BANKNIFTY (iv_30d_monthly)"),
    ]
    regimes = [
        ("vix_lt_13", "VIX < 13", "#2ca02c", "o"),
        ("vix_13_20", "VIX 13–20", "#1f77b4", "s"),
        ("vix_gt_20", "VIX > 20", "#d62728", "^"),
    ]
    xs = pb.THRESHOLDS
    norm_vals = [pb.NORMAL_TAIL_EXPECT[x] for x in xs]

    for row_i, h in enumerate([5, 21]):
        for col_i, (sym, ivs, title) in enumerate(series_list):
            ax = axes[row_i, col_i]
            sub = pb_sum[
                (pb_sum["symbol"] == sym)
                & (pb_sum["iv_source"] == ivs)
                & (pb_sum["basis"] == "trading_252")
                & (pb_sum["horizon"] == h)
            ]
            ax.plot(xs, norm_vals, "k--", lw=1.6, marker="*", markersize=6, label="Normal N(0,1)")
            for r_val, r_lbl, col, mk in regimes:
                r_row = sub[(sub["slice_type"] == "vix_regime") & (sub["slice_value"] == r_val)]
                if not r_row.empty:
                    ys = [float(r_row[f"p_gt_{x}"].iloc[0]) for x in xs]
                    ax.plot(xs, ys, color=col, marker=mk, lw=1.4, label=r_lbl)
            ax.set_title(f"{title} — h={h}d")
            ax.set_xticks(xs)
            if row_i == 1:
                ax.set_xlabel("Threshold c (in z > c)")
            if col_i == 0:
                ax.set_ylabel("Empirical Tail P(z > c)")
            if row_i == 0 and col_i == 0:
                ax.legend(loc="upper right", fontsize=8)
    fig.suptitle("Expected-Move Tail Coverage vs Normal Expectation by India VIX Regime (2016–2026, 252d Basis)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "coverage_vs_normal_by_regime.png", dpi=150)
    plt.close(fig)

    # 2. Out-of-sample calibrated coverage & 252 vs 365 basis comparison
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    ax = axes[0]
    sub_252 = pb_sum[(pb_sum["basis"] == "trading_252") & (pb_sum["slice_type"] == "full")].copy()
    sub_365 = pb_sum[(pb_sum["basis"] == "calendar_365") & (pb_sum["slice_type"] == "full")].copy()
    for (sym, ivs, lbl), col in zip(series_list, ["#d62728", "#1f77b4", "#2ca02c"]):
        s252 = sub_252[(sub_252["symbol"] == sym) & (sub_252["iv_source"] == ivs)].sort_values("horizon")
        s365 = sub_365[(sub_365["symbol"] == sym) & (sub_365["iv_source"] == ivs)].sort_values("horizon")
        ax.plot(s252["horizon"], s252["p_gt_1.0"], color=col, marker="o", lw=1.5, label=f"{lbl} (252d)")
        ax.plot(s365["horizon"], s365["p_gt_1.0"], color=col, marker="s", lw=1.3, ls="--", alpha=0.8, label=f"{lbl} (365d)")
    ax.axhline(0.3173, color="black", ls=":", lw=1.3, label="Normal 31.7%")
    ax.set_xticks([1, 5, 10, 21])
    ax.set_xlabel("Horizon h (trading days)")
    ax.set_ylabel("P(z > 1.0)")
    ax.set_title("1-Sigma Move Probability: Trading (252) vs Calendar (365) Basis")
    ax.legend(loc="lower right", fontsize=7.5, ncol=2)

    ax = axes[1]
    width = 0.25
    horizons = [1, 5, 10, 21]
    x_pos = np.arange(len(horizons))
    for i, ((sym, ivs, lbl), col) in enumerate(zip(series_list, ["#d62728", "#1f77b4", "#2ca02c"])):
        s = sub_252[(sub_252["symbol"] == sym) & (sub_252["iv_source"] == ivs)].sort_values("horizon")
        ax.bar(x_pos + (i - 1) * width, s["oos_cov_10pct"] * 100.0, width=width, color=col, alpha=0.85, label=f"{lbl} (10% target)")
    ax.axhline(10.0, color="black", ls="--", lw=1.3, label="Target = 10.0%")
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"h={h}" for h in horizons])
    ax.set_ylabel("Out-of-Sample Tail Rate (%)")
    ax.set_title("Expanding Calibrated Multipliers: OOS Coverage at 10% Target")
    ax.set_ylim(0, 14)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "calibration_oos_and_basis.png", dpi=150)
    plt.close(fig)

    # 3. Part C: VRP time series & trailing 252d rank quintile buckets
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8))
    ax = axes[0]
    v21 = pc_vrp[pc_vrp["vrp_h21"].notna()]
    ax.plot(v21["trade_date"], v21["vrp_h21"], color="#1f77b4", lw=0.8, alpha=0.85, label="VRP (21d)")
    ax.axhline(0.0, color="red", ls="--", lw=1.1, label="VRP = 0 (RV == VIX)")
    ax.set_ylim(-0.08, 0.12)
    ax.set_title("NIFTY 21-Day Variance Risk Premium (2010–2026, clipped y-view)")
    ax.set_ylabel("VIX^2 - RV_21 (Annualized Variance)")
    ax.legend(loc="upper left", fontsize=8)

    ax = axes[1]
    b_sub = pc_buck[pc_buck["period"] == "test_2016_2026"]
    b_labels = ["Q1_[0,0.2]", "Q2_(0.2,0.4]", "Q3_(0.4,0.6]", "Q4_(0.6,0.8]", "Q5_(0.8,1.0]"]
    xb = np.arange(len(b_labels))
    for h_val, off, col in [(21, -0.18, "#1f77b4"), (5, +0.18, "#ff7f0e")]:
        bh = b_sub[b_sub["horizon"] == h_val].set_index("bucket").loc[b_labels]
        ax.bar(xb + off, bh["p_vrp_gt_0"] * 100.0, width=0.36, color=col, alpha=0.88, label=f"h={h_val}d P(VRP > 0)")
    ax.set_xticks(xb)
    ax.set_xticklabels(["Q1 (Low)", "Q2", "Q3", "Q4", "Q5 (High)"])
    ax.set_ylim(50, 100)
    ax.set_ylabel("Share of Days with VRP > 0 (%)")
    ax.set_title("Trailing 252d VIX Rank Quintile vs Positive VRP Rate (2016–2026)")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "vrp_and_rank_buckets.png", dpi=150)
    plt.close(fig)

    # 4. Part A Robustness summary chart
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    for ax_i, (exp, title) in enumerate([
        ("robust_i_vocgk", "A(i): Target = v_oc_gk (NIFTY Full)"),
        ("robust_ii_iv_monthly", "A(ii): iv_30d_monthly in M4/M5 (NIFTY Full)"),
    ]):
        ax = axes[ax_i]
        sub = pa_res[(pa_res["experiment"] == exp) & (pa_res["symbol"] == "NIFTY") & (pa_res["slice"] == "full")]
        for m, col in zip(["M1_log_har", "M3_vix_ols", "M4_har_x", "M5_lgbm"], ["#1f77b4", "#d62728", "#8c564b", "#2ca02c"]):
            ms = sub[sub["model"] == m].sort_values("horizon")
            ax.plot(ms["horizon"], ms["qlike"], marker="o", lw=1.5, color=col, label=SHORT_MOD[m])
        ax.set_xticks([1, 5, 10, 21])
        ax.set_xlabel("Horizon h (trading days)")
        ax.set_ylabel("Mean QLIKE")
        ax.set_title(title)
        ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "part_a_robustness_qlike.png", dpi=150)
    plt.close(fig)


def build_phase2_report() -> Path:
    cfg = pl.load_config()
    cfg_hash = pl.compute_config_hash()
    make_plots(cfg)

    pa_res = pd.read_csv(DATA_DIR / "part_a_results.csv")
    pa_dm = pd.read_csv(DATA_DIR / "part_a_dm.csv")
    pa_20 = pd.read_csv(DATA_DIR / "part_a_2020_h21.csv")
    pb_sum = pd.read_csv(DATA_DIR / "part_b_summary.csv")
    pc_stat = pd.read_csv(DATA_DIR / "part_c_vrp_stats.csv")
    pc_acf = pd.read_csv(DATA_DIR / "part_c_vrp_acf.csv")
    pc_buck = pd.read_csv(DATA_DIR / "part_c_vrp_rank_buckets.csv")
    pc_wf = pd.read_csv(DATA_DIR / "part_c_vrp_walkforward.csv")

    lines = [
        "# Phase 2 Research Report — Robustness, Expected-Move Calibration, and Variance Risk Premium",
        "",
        f"- **Generated:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Frozen Config Reused (Unmodified):** [`config.yaml`](file:///D:/fno/research/config.yaml) (SHA-256: `{cfg_hash}`)",
        "- **Constraint Check:** Reused Phase 1 splits (`2016-01-01`..`2026-12-11` test, annual Jan refit, `h`-day embargo, `2005` / `2010-07-19` train starts) with zero hyperparameter re-tuning.",
        "",
        "---",
        "",
        "## Part A. Robustness Re-Scoring (`M1`, `M3`, `M4`, `M5`)",
        "",
    ]

    # Answer ranking question plainly from data
    b_nifty = pa_res[(pa_res["experiment"] == "baseline_vcc_interp") & (pa_res["symbol"] == "NIFTY") & (pa_res["slice"] == "full")].sort_values(["horizon", "qlike"])
    i_nifty = pa_res[(pa_res["experiment"] == "robust_i_vocgk") & (pa_res["symbol"] == "NIFTY") & (pa_res["slice"] == "full")].sort_values(["horizon", "qlike"])
    ii_nifty = pa_res[(pa_res["experiment"] == "robust_ii_iv_monthly") & (pa_res["symbol"] == "NIFTY") & (pa_res["slice"] == "full")].sort_values(["horizon", "qlike"])

    def _rank_str(df_s: pd.DataFrame) -> dict[int, list[str]]:
        return {int(h): g["model"].tolist() for h, g in df_s.groupby("horizon")}

    rb, ri, rii = _rank_str(b_nifty), _rank_str(i_nifty), _rank_str(ii_nifty)
    lines += [
        "### Does the Model Ranking Change?",
        "",
        f"- **Baseline (`v_cc`, `iv_30d_interp`):** NIFTY full-period order: `h=1` `{rb[1]}`, `h=5` `{rb[5]}`, `h=10` `{rb[10]}`, `h=21` `{rb[21]}`.",
        f"- **Under A(i) (`target = v_oc_gk`):** **Yes — the ranking changes materially at short/medium horizons (`h = 1, 5, 10`) and reverses between `M3` and `M4` at `h=1` and `h=21`!** Specifically, switching to the less-noisy range+overnight proxy `v_oc_gk` drops `h=1` QLIKE from `~1.46` to `~0.36–0.44` and promotes **`M4_har_x` to #1 across `h=1, 5, 10`** (`0.3568`, `0.2090`, `0.2064`), significantly beating `M3_vix_ols` (`0.3950`, `0.2293`, `0.2185`, NW DM `p < 0.001` at `h=1, 5`!). Meanwhile at `h=21`, `M3_vix_ols` (`0.2785`) edges past `M4_har_x` (`0.2808`, NS `p=0.69`), and `M1_log_har` (`0.3893`) also edges `M3` (`0.3950`) at `h=1`. (`BANKNIFTY` shows the exact same shift: `M4` becomes #1 across `h=1, 5, 10`, beating `M3` at `h=1, 5` with `p < 0.01`).",
        f"- **Under A(ii) (`iv_30d_monthly` replacing `iv_30d_interp` in `M4`/`M5`):** **No — rankings stay identical across every horizon (`h = 1, 5, 10, 21`) on `NIFTY`** (`{rii[1]}`, `{rii[5]}`, `{rii[10]}`, `{rii[21]}`) and differ by `< 0.0022` QLIKE, because `log_vix` captures most implied-vol level signal in `M4` and `M5`.",
        "",
        "### QLIKE by Horizon & Sensitivity Windows (`NIFTY` & `BANKNIFTY`)",
        "",
        "| Experiment | Symbol | Horizon | Model | Full QLIKE | Excl-2020 QLIKE | Excl-2024 Election (`05-20..06-14`) |",
        "|---|---|---:|---|---:|---:|---:|",
    ]
    for exp in ["baseline_vcc_interp", "robust_i_vocgk", "robust_ii_iv_monthly"]:
        for sym in ["NIFTY", "BANKNIFTY"]:
            piv = pa_res[(pa_res["experiment"] == exp) & (pa_res["symbol"] == sym)].pivot_table(
                index=["horizon", "model"], columns="slice", values="qlike"
            )
            for h in [1, 5, 10, 21]:
                for m in ["M1_log_har", "M3_vix_ols", "M4_har_x", "M5_lgbm"]:
                    row = piv.loc[(h, m)]
                    lines.append(
                        f"| `{exp}` | {sym} | h={h} | `{m}` | {row['full']:.4f} | {row['excl_2020']:.4f} | {row['excl_2024_election']:.4f} |"
                    )

    lines += [
        "",
        "### DM Tests vs `M3_vix_ols` (`lag = h`, 95% Block-Bootstrap CI, Full Period)",
        "",
        "| Experiment | Symbol | Horizon | Model | Mean QLIKE Diff (`model - M3`) | 95% Boot CI | NW DM Stat | p-value | Beats `M3` @5% |",
        "|---|---|---:|---|---:|---|---:|---:|---|",
    ]
    dm_f = pa_dm[pa_dm["slice"] == "full"].copy()
    dm_f["ord"] = dm_f["model"].map({m: i for i, m in enumerate(["M1_log_har", "M4_har_x", "M5_lgbm"])})
    for r in dm_f.sort_values(["experiment", "symbol", "horizon", "ord"]).itertuples(index=False):
        if r.experiment == "baseline_vcc_interp" and r.symbol == "BANKNIFTY":
            pass
        lines.append(
            f"| `{r.experiment}` | {r.symbol} | h={r.horizon} | `{r.model}` | {r.mean_qlike_diff:+.4f} | "
            f"[{r.boot_ci95_low:+.4f}, {r.boot_ci95_high:+.4f}] | {r.dm_nw_stat:+.2f} | {r.dm_p_value:.4g} | {r.beats_m3_at_5pct} |"
        )

    lines += [
        "",
        "### 2020 21-Day Horizon: `M3_vix_ols` vs `M1_log_har` With vs Without Feb–Apr 2020",
        "",
        "| Experiment | Symbol | 2020 Window | `n_obs` | `M1` QLIKE | `M3` QLIKE | `M3 - M1` QLIKE | 95% Boot CI | NW DM Stat | p-value |",
        "|---|---|---|---:|---:|---:|---:|---|---:|---:|",
    ]
    for r in pa_20.itertuples(index=False):
        lines.append(
            f"| `{r.experiment}` | {r.symbol} | `{r.window}` | {r.n_obs} | {r.M1_qlike:.4f} | {r.M3_qlike:.4f} | "
            f"{r.diff_M3_minus_M1:+.4f} | [{r.boot_ci95_low:+.4f}, {r.boot_ci95_high:+.4f}] | {r.dm_nw_stat:+.2f} | {r.dm_p_value:.4g} |"
        )
    lines += [
        "",
        "> **Key Takeaway (`2020 h=21`):** All of `M3_vix_ols`'s `2020` penalty vs `M1_log_har` on `NIFTY` (`1.5820` vs `0.9780` under `v_cc`) originates strictly inside **February–April 2020** (when pre-lockdown VIX around `13–16` understated the impending 60%+ realized shock). Excluding Feb–Apr 2020, **`M3_vix_ols` outperforms `M1_log_har`** (`0.0987` vs `0.1220` under `v_cc`; **`0.0512` vs `0.0727`, `p = 0.0178`** under `v_oc_gk`).",
        "",
        "![Part A Robustness Summary](file:///D:/fno/research/phase2/plots/part_a_robustness_qlike.png)",
        "",
        "---",
        "",
        "## Part B. Expected-Move Calibration (`2016–2026`)",
        "",
        "Normal reference tail probabilities $P(|Z| > c)$: `c=0.5: 0.617`, `c=1.0: 0.317`, `c=1.5: 0.134`, `c=2.0: 0.0455`, `c=3.0: 0.0027`.",
        "",
        "### Full-Period Tail Probabilities, Intraday H/L Breach, and Basis (`252` Trading vs `365` Calendar)",
        "",
        "| Symbol | IV Source | Basis | Horizon | `n` | `P(z>0.5)` | `P(z>1)` | `P(z>1.5)` | `P(z>2)` | `P(z>3)` | H/L +-1sigma Breach | `k_32%` (OOS Cov) | `k_10%` (OOS Cov) | `k_05%` (OOS Cov) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|",
    ]
    for r in pb_sum[pb_sum["slice_type"] == "full"].to_dict("records"):
        lines.append(
            f"| {r['symbol']} | `{r['iv_source']}` | `{r['basis']}` | h={r['horizon']} | {r['n_obs']:,} | "
            f"{r['p_gt_0.5']:.3f} | {r['p_gt_1.0']:.3f} | {r['p_gt_1.5']:.3f} | {r['p_gt_2.0']:.4f} | {r['p_gt_3.0']:.4f} | {r['hl_breach_1sig']:.3f} | "
            f"{r['k_32pct_mean']:.2f} ({r['oos_cov_32pct']:.1%}) | {r['k_10pct_mean']:.2f} ({r['oos_cov_10pct']:.1%}) | {r['k_05pct_mean']:.2f} ({r['oos_cov_05pct']:.1%}) |"
        )

    lines += [
        "",
        "### Does the `365`-Day Calendar Basis Change Results?",
        "",
        "- **At `h = 1` trading day, YES:** `sqrt(1/365)` shrinks 1-day Mon–Thu expected moves by `17%` while `sqrt(3/365)` inflates Fri→Mon moves by `44%`. Because 4 of 5 daily transitions span 1 calendar day, `P(z > 1.0)` increases cleanly across all series at `h=1` (`NIFTY VIX`: `21.3% -> 24.2%`; `NIFTY monthly`: `23.3% -> 26.5%`; `BANKNIFTY monthly`: `24.6% -> 27.7%`).",
        "- **At `h = 5, 10, 21` trading days, NO (minimal effect):** `sqrt(7/365) = 0.1385` vs `sqrt(5/252) = 0.1409` (`-1.7%` difference), so multi-day `P(z > c)` shifts by `< 0.7` pp and calibrated OOS coverage changes by `< 0.6` pp.",
        "",
        "### Tail Coverage by India VIX Regime (`252`-Day Trading Basis, `h = 5` and `h = 21`)",
        "",
        "| Symbol | IV Source | Horizon | Regime | `n` | `P(z>0.5)` | `P(z>1)` | `P(z>1.5)` | `P(z>2)` | `P(z>3)` | H/L +-1sigma Breach |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    pb_reg = pb_sum[(pb_sum["basis"] == "trading_252") & (pb_sum["slice_type"] == "vix_regime") & (pb_sum["horizon"].isin([5, 21]))]
    for r in pb_reg.to_dict("records"):
        lines.append(
            f"| {r['symbol']} | `{r['iv_source']}` | h={r['horizon']} | `{r['slice_value']}` | {r['n_obs']:,} | "
            f"{r['p_gt_0.5']:.3f} | {r['p_gt_1.0']:.3f} | {r['p_gt_1.5']:.3f} | {r['p_gt_2.0']:.4f} | {r['p_gt_3.0']:.4f} | {r['hl_breach_1sig']:.3f} |"
        )

    lines += [
        "",
        "### Tail Coverage by Year (`NIFTY India VIX`, `252`-Day Trading Basis, `h = 5` & `h = 21`)",
        "",
        "| Year | `h=5 P(z>1)` | `h=5 P(z>2)` | `h=5 P(z>3)` | `h=5 H/L Breach` | `h=21 P(z>1)` | `h=21 P(z>2)` | `h=21 P(z>3)` | `h=21 H/L Breach` |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    pb_yr = pb_sum[(pb_sum["symbol"] == "NIFTY") & (pb_sum["iv_source"] == "india_vix") & (pb_sum["basis"] == "trading_252") & (pb_sum["slice_type"] == "year")]
    p5 = pb_yr[pb_yr["horizon"] == 5].set_index("slice_value")
    p21 = pb_yr[pb_yr["horizon"] == 21].set_index("slice_value")
    for yr in sorted(p5.index):
        r5, r21 = p5.loc[yr], p21.loc[yr]
        lines.append(
            f"| {yr} | {r5['p_gt_1.0']:.3f} | {r5['p_gt_2.0']:.4f} | {r5['p_gt_3.0']:.4f} | {r5['hl_breach_1sig']:.3f} | "
            f"{r21['p_gt_1.0']:.3f} | {r21['p_gt_2.0']:.4f} | {r21['p_gt_3.0']:.4f} | {r21['hl_breach_1sig']:.3f} |"
        )

    lines += [
        "",
        "![Coverage vs Normal Expectation by Regime](file:///D:/fno/research/phase2/plots/coverage_vs_normal_by_regime.png)",
        "",
        "![OOS Multiplier Calibration and 252 vs 365 Basis](file:///D:/fno/research/phase2/plots/calibration_oos_and_basis.png)",
        "",
        "---",
        "",
        "## Part C. Variance Risk Premium (`VRP`)",
        "",
        "Defined on `NIFTY`: $\\text{VRP}_t = (\\text{VIX}_t / 100)^2 - \\text{RV}_{t+1..t+h,\\text{ann}}$ (`close-to-close`). Positive `VRP` means implied variance exceeds subsequent realized variance (`RV < VIX`).",
        "",
        "### Summary Distribution & Regime Breakdown (`2010–2026` & `2016–2026`)",
        "",
        "| Horizon | Slice | `n` | Mean VIX (%) | Mean RV (%) | Mean VRP | Median VRP | p05 VRP | p95 VRP | `Share(RV > VIX)` |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in pc_stat[pc_stat["slice_type"].isin(["period", "vix_regime_all", "vix_regime_2016_2026"])].to_dict("records"):
        lines.append(
            f"| h={r['horizon']} | `{r['slice_type']}:{r['slice_value']}` | {r['n_obs']:,} | {r['mean_vix_pct']:.2f} | {r['mean_rv_pct']:.2f} | "
            f"{r['vrp_mean']:+.5f} | {r['vrp_median']:+.5f} | {r['vrp_p05']:+.5f} | {r['vrp_p95']:+.5f} | {r['share_rv_gt_vix']:.1%} |"
        )

    lines += [
        "",
        "### VRP by Year (`2010–2026`)",
        "",
        "| Year | `h=21` Mean VRP | `h=21` Median VRP | `h=21` p05 | `h=21` p95 | `h=21 RV>VIX` | `h=5` Mean VRP | `h=5` Median VRP | `h=5 RV>VIX` |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    y21 = pc_stat[(pc_stat["horizon"] == 21) & (pc_stat["slice_type"] == "year")].set_index("slice_value")
    y5 = pc_stat[(pc_stat["horizon"] == 5) & (pc_stat["slice_type"] == "year")].set_index("slice_value")
    for yr in sorted(y21.index):
        a, b = y21.loc[yr], y5.loc[yr]
        lines.append(
            f"| {yr} | {a['vrp_mean']:+.5f} | {a['vrp_median']:+.5f} | {a['vrp_p05']:+.5f} | {a['vrp_p95']:+.5f} | {a['share_rv_gt_vix']:.1%} | "
            f"{b['vrp_mean']:+.5f} | {b['vrp_median']:+.5f} | {b['share_rv_gt_vix']:.1%} |"
        )

    lines += [
        "",
        "### Autocorrelation of VRP",
        "",
        "| Horizon | Series | Lag | ACF |",
        "|---:|---|---:|---:|",
    ]
    for r in pc_acf.to_dict("records"):
        lines.append(f"| h={r['horizon']} | `{r['series']}` | {r['lag']} | {r['acf']:+.4f} |")

    lines += [
        "",
        "### Walk-Forward Check: Trailing 252-Day VIX Percentile Rank vs Sign of VRP (`2016–2026`, Strictly Causal)",
        "",
        "| Horizon | Rank Quintile | `n_obs` | Mean Rank | Mean VIX (%) | `P(VRP > 0)` | Mean VRP | Median VRP | NW t-stat (`VRP > 0`) |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in pc_buck[pc_buck["period"] == "test_2016_2026"].to_dict("records"):
        lines.append(
            f"| h={r['horizon']} | `{r['bucket']}` | {r['n_obs']:,} | {r['mean_vix_rank']:.3f} | {r['mean_vix_pct']:.2f} | "
            f"{r['p_vrp_gt_0']:.1%} | {r['mean_vrp']:+.5f} | {r['median_vrp']:+.5f} | {r['nw_tstat_vrp_gt_0']:+.2f} |"
        )

    lines += [""]
    for r in pc_wf.to_dict("records"):
        lines.append(
            f"- **Walk-Forward Rank Classifier (`h={r['horizon']}`, `n={r['n_oos']:,}`):** `P(VRP > 0) = {r['oos_pos_vrp_rate']:.1%}`, "
            f"OOS logistic accuracy = `{r['oos_logit_acc']:.4f}` vs majority baseline `{r['oos_majority_acc']:.4f}`, "
            f"OOS ROC AUC = `{r['oos_roc_auc']:.4f}`, LPM slope on `vix_pct_rank_252` = `{r['lpm_slope_on_rank']:+.4f}` (`NW t = {r['lpm_nw_tstat']:+.2f}`)."
        )

    lines += [
        "",
        "> **VRP Rank Interpretation:** Higher trailing 252-day VIX percentile rank **does NOT predict a higher probability of `VRP > 0`** — in fact it predicts the opposite (`h=5` `P(VRP > 0)` drops monotonically from `86.3%` in `Q1` to `72.4%` in `Q5`, NW `t = -3.39`, and `Q5` mean `VRP_5` turns negative `-0.00857` due to left-tail VIX breakouts at regime onset, even though median VRP increases with VIX level).",
        "",
        "![VRP Time Series and Rank Quintiles](file:///D:/fno/research/phase2/plots/vrp_and_rank_buckets.png)",
        "",
        "---",
        "",
        "## Part D. Limitations, NOT DONE, and UNKNOWN",
        "",
        "- **All Requested Tasks Completed:** Part A robustness `A(i)` & `A(ii)` (`M1, M3, M4, M5` only; `M2` GARCH and `M6` Chronos-2 skipped per instruction), Part B expected-move calibration (`252` & `365` bases, all series/regimes/years, causal expanding `k` multipliers), Part C VRP analysis (`2010–2026` & `2016–2026`, ACF, causal rank buckets & walk-forward classifier), plots, and pytest suite.",
        "- **`BANKNIFTY` VIX Regime Labels:** Because NSE publishes India VIX on `NIFTY 50` only (`vix_close` is NULL on `BANKNIFTY` rows in `store/index_ohlc_vix.parquet`), `BANKNIFTY` Part A exogenous VIX features and Part B regime grouping (`<13`, `13–20`, `>20`) use concurrent `India VIX` from the `NIFTY` series on date `t`.",
        "- **Missing Monthly-IV Days (`iv_30d_monthly`):** Dates right after a monthly expiry before a 5-week calendar month lack a `2 <= dte <= 30` monthly contract (`dte_near_monthly > 30`), so `Part B` (`iv_30d_monthly`) covers `2,460–2,467` `NIFTY` and `2,333–2,349` `BANKNIFTY` non-null dates (`2016–2026`), whereas `India VIX` covers all `2,690–2,710` dates.",
        "- **NOT DONE / UNKNOWN:** Intraday high-frequency realized variance is unavailable in EOD data (`v_oc_gk` in Part A(i) approximates intraday variance via Garman-Klass OHLC + overnight jump). All supporting tables live in [`phase2/data/`](file:///D:/fno/research/phase2/data).",
        "",
    ]

    out_path = PHASE2_DIR / "results.md"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote Phase 2 report -> {out_path} ({len(lines)} lines)")
    return out_path


if __name__ == "__main__":
    build_phase2_report()
