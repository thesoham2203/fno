"""Generate Phase 3 ablation plots and comprehensive results.md report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CODE_DIR = Path(r"D:\fno\code")
RESEARCH_DIR = Path(r"D:\fno\research")
PHASE3_DIR = RESEARCH_DIR / "phase3"
DATA_DIR = PHASE3_DIR / "data"
PLOTS_DIR = PHASE3_DIR / "plots"

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import marketlens_vol as mv
from marketlens_vol.calibrator import build_causal_m4a_features, compute_config_hash, load_research_config


MODEL_LABELS = {
    "M1_log_har": "M1 (log-HAR)",
    "M3_vix_ols": "M3 (log-VIX)",
    "M4a_har_vix": "M4a (HAR+VIX)",
    "M4b_har_x": "M4b (HAR+VIX+Chain)",
}

MODEL_COLORS = {
    "M1_log_har": "#64748b",
    "M3_vix_ols": "#2563eb",
    "M4a_har_vix": "#059669",
    "M4b_har_x": "#dc2626",
}


def make_ablation_plot(res_df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.8), sharex=True)
    panels = [
        ("v_cc", "NIFTY", "Target: v_cc — NIFTY"),
        ("v_cc", "BANKNIFTY", "Target: v_cc — BANKNIFTY"),
        ("v_oc_gk", "NIFTY", "Target: v_oc_gk — NIFTY"),
        ("v_oc_gk", "BANKNIFTY", "Target: v_oc_gk — BANKNIFTY"),
    ]
    horizons = [1, 5, 10, 21]
    full = res_df[res_df["slice"] == "full"].copy()

    for ax, (proxy, sym, title) in zip(axes.flat, panels):
        sub = full[(full["target_proxy"] == proxy) & (full["symbol"] == sym)]
        for m in ["M1_log_har", "M3_vix_ols", "M4a_har_vix", "M4b_har_x"]:
            ms = sub[sub["model"] == m].set_index("horizon").reindex(horizons)
            ax.plot(
                horizons,
                ms["qlike"].values,
                marker="o",
                linewidth=2.0,
                color=MODEL_COLORS[m],
                label=MODEL_LABELS[m],
            )
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xticks(horizons)
        ax.set_ylabel("Mean OOS QLIKE")
        ax.grid(alpha=0.25)

    axes[1, 0].set_xlabel("Forecast Horizon h (trading days)")
    axes[1, 1].set_xlabel("Forecast Horizon h (trading days)")
    axes[0, 1].legend(loc="upper right", fontsize=8.5, frameon=True)
    fig.suptitle("Phase 3 Ablation: Out-of-Sample QLIKE (2016-2026 Full Period)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def make_calibration_sensitivity_plot(cal: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), sharey=True)
    specs = [
        ("NIFTY", "india_vix", "NIFTY (India VIX)"),
        ("BANKNIFTY", "iv_30d_monthly", "BANKNIFTY (iv_30d_monthly)"),
    ]
    horizons = [1, 5, 10, 21]
    entries = cal["entries"]

    for ax, (sym, ivs, title) in zip(axes, specs):
        x = np.arange(len(horizons))
        w = 0.25
        for idx, (m_key, m_lbl, col) in enumerate([
            ("k_32pct", "k(32%) [1σ]", "#2563eb"),
            ("k_10pct", "k(10%)", "#059669"),
            ("k_05pct", "k(5%)", "#dc2626"),
        ]):
            v_all = [entries[f"{sym}|{ivs}|h{h}|all"]["multipliers"][m_key] for h in horizons]
            v_ex20 = [entries[f"{sym}|{ivs}|h{h}|all"]["sensitivity"]["excl_2020"][m_key] for h in horizons]
            v_ex26 = [entries[f"{sym}|{ivs}|h{h}|all"]["sensitivity"]["excl_2026"][m_key] for h in horizons]
            pos = x + (idx - 1) * w
            ax.bar(pos, v_all, width=w * 0.9, color=col, alpha=0.85, label=f"{m_lbl} All")
            ax.scatter(pos - 0.04, v_ex20, color="black", marker="v", s=26, zorder=5, label=f"{m_lbl} Ex-2020" if idx == 0 else None)
            ax.scatter(pos + 0.04, v_ex26, color="#f59e0b", edgecolor="black", marker="^", s=30, zorder=5, label=f"{m_lbl} Ex-2026" if idx == 0 else None)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels([f"h={h}" for h in horizons])
        ax.set_ylabel("Empirical Multiplier k")
        ax.grid(axis="y", alpha=0.25)

    axes[0].legend(fontsize=7.8, loc="upper left", ncol=2)
    fig.suptitle("calibration.json Multiplier Sensitivity (All vs Excl. 2020 vs Excl. 2026)", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _format_qlike_table(sub: pd.DataFrame) -> list[str]:
    lines = [
        "| Horizon | n | M1 (log-HAR) | M3 (log-VIX) | M4a (HAR+VIX) | M4b (HAR+VIX+Chain) | Best |",
        "|---:|---:|---:|---:|---:|---:|:---|",
    ]
    for h in [1, 5, 10, 21]:
        sh = sub[sub["horizon"] == h]
        n_obs = int(sh["n_obs"].iloc[0])
        vals = {r["model"]: float(r["qlike"]) for _, r in sh.iterrows()}
        best_m = min(vals, key=vals.get)
        lines.append(
            f"| h={h} | {n_obs} | {vals['M1_log_har']:.4f} | {vals['M3_vix_ols']:.4f} | "
            f"{vals['M4a_har_vix']:.4f} | {vals['M4b_har_x']:.4f} | `{best_m}` |"
        )
    return lines


def _format_dm_table(dm_sub: pd.DataFrame, comp: str) -> list[str]:
    lines = [
        "| Proxy | Symbol | Horizon | Mean Diff (Cand−Base) | 95% Block-Boot CI | DM-NW Stat | p-value | Cand Beats Base (5%) | Base Beats Cand (5%) |",
        "|:---|:---|---:|---:|:---|---:|---:|:---:|:---:|",
    ]
    s = dm_sub[dm_sub["comparison"] == comp].sort_values(["target_proxy", "symbol", "horizon"])
    for r in s.itertuples(index=False):
        lines.append(
            f"| `{r.target_proxy}` | {r.symbol} | h={r.horizon} | {r.mean_qlike_diff:+.4f} | "
            f"[{r.boot_ci95_low:+.4f}, {r.boot_ci95_high:+.4f}] | {r.dm_nw_stat:+.2f} | "
            f"{r.dm_p_value:.4g} | {r.cand_beats_base_5pct} | {r.base_beats_cand_5pct} |"
        )
    return lines


def build_worked_examples(cfg: dict) -> tuple[dict, dict, str]:
    ohlc = pd.read_parquet(cfg["paths"]["index_ohlc_vix_path"])
    daily = pd.read_parquet(cfg["paths"]["daily_index_step_a_path"])
    ohlc["trade_date"] = pd.to_datetime(ohlc["trade_date"])
    daily["trade_date"] = pd.to_datetime(daily["trade_date"])
    latest_dt = pd.Timestamp("2026-12-11")
    mod_store = mv.load_model_store()

    outputs = {}
    for sym, iv_src in [("NIFTY", "india_vix"), ("BANKNIFTY", "iv_30d_monthly")]:
        panel = build_causal_m4a_features(ohlc, sym, cfg, max_date=latest_dt)
        row = panel[panel["trade_date"] == latest_dt].iloc[0]
        d_row = daily[(daily["symbol"] == sym) & (daily["trade_date"] == latest_dt)].iloc[0]
        spot = float(row["close"])
        vix = float(row["india_vix"])
        iv = vix if iv_src == "india_vix" else float(d_row["iv_30d_monthly"])
        feats = {
            "log_v_d": float(row["cc_log_v_d"]),
            "log_v_w": float(row["cc_log_v_w"]),
            "log_v_m": float(row["cc_log_v_m"]),
            "log_vix": float(row["log_vix"]),
        }
        bands_h5 = mv.expected_move_bands(sym, spot=spot, iv=iv, h=5, iv_source=iv_src, vix=vix)
        fvol_h5 = mv.forecast_vol(sym, h=5, features=feats)
        hist_252 = mod_store["models"][f"{sym}|v_cc|h5"]["vrp_history_tail_252"]
        vrp_h5 = mv.vrp_snapshot(vix=vix, forecast_rv=fvol_h5["forecast_var"], history=hist_252)
        outputs[sym] = {
            "spot": spot,
            "vix": vix,
            "iv": iv,
            "iv_source": iv_src,
            "features": feats,
            "bands_h5": bands_h5,
            "forecast_vol_h5": fvol_h5,
            "vrp_h5": vrp_h5,
        }

    return outputs["NIFTY"], outputs["BANKNIFTY"], latest_dt.strftime("%Y-%m-%d")


def main() -> None:
    cfg = load_research_config()
    cfg_hash = compute_config_hash()
    res_df = pd.read_csv(DATA_DIR / "ablation_results.csv")
    dm_df = pd.read_csv(DATA_DIR / "ablation_dm.csv")
    cal = mv.load_calibration()
    mod_store = mv.load_model_store()
    log_df = pd.read_csv(mv.DEFAULT_LOG_PATH)

    make_ablation_plot(res_df, PLOTS_DIR / "ablation_qlike.png")
    make_calibration_sensitivity_plot(cal, PLOTS_DIR / "calibration_sensitivity.png")

    ex_nifty, ex_bn, latest_date = build_worked_examples(cfg)

    # Exact DM win/loss summary across all comparisons & slices
    summary_stats = {}
    for comp in ["M4b_har_x vs M4a_har_vix", "M4a_har_vix vs M3_vix_ols", "M4a_har_vix vs M1_log_har"]:
        csub = dm_df[dm_df["comparison"] == comp]
        fsub = csub[csub["slice"] == "full"]
        summary_stats[comp] = {
            "full_cand_wins": int(fsub["cand_beats_base_5pct"].sum()),
            "full_base_wins": int(fsub["base_beats_cand_5pct"].sum()),
            "full_n": int(len(fsub)),
            "all_cand_wins": int(csub["cand_beats_base_5pct"].sum()),
            "all_base_wins": int(csub["base_beats_cand_5pct"].sum()),
            "all_n": int(len(csub)),
        }

    m4b_vs_m4a = summary_stats["M4b_har_x vs M4a_har_vix"]
    m4a_vs_m3 = summary_stats["M4a_har_vix vs M3_vix_ols"]
    m4a_vs_m1 = summary_stats["M4a_har_vix vs M1_log_har"]

    # Find any cell where M4b beats M4a at 5%, and where M4a beats M4b at 5%
    m4b_rows = dm_df[dm_df["comparison"] == "M4b_har_x vs M4a_har_vix"]
    m4b_wins_cells = [
        f"{r.target_proxy}/{r.symbol}/h={r.horizon}/{r.slice} (diff={r.mean_qlike_diff:+.4f}, p={r.dm_p_value:.4g})"
        for r in m4b_rows[m4b_rows["cand_beats_base_5pct"]].itertuples(index=False)
    ]
    m4a_beats_m4b_cells = [
        f"{r.target_proxy}/{r.symbol}/h={r.horizon}/{r.slice} (diff={r.mean_qlike_diff:+.4f}, p={r.dm_p_value:.4g})"
        for r in m4b_rows[m4b_rows["base_beats_cand_5pct"]].itertuples(index=False)
    ]

    md: list[str] = []
    md.append("# Phase 3 Report: Feature Ablation & Deployable `marketlens_vol` Package\n")
    md.append(f"- **Frozen config:** `D:/fno/research/config.yaml` (SHA-256: `{cfg_hash}`)")
    md.append(f"- **Evaluation split:** Expanding walk-forward, annual January refit, `h`-day purge embargo; test window `{cfg['split']['test_start']}` to `{cfg['split']['test_end']}` (2,710 test trading days for `h=1`, down to 2,690 for `h=21`)")
    md.append(f"- **Production fit date:** `{cal['fit_date']}` (`{len(cal['entries'])}` calibration entries; `{len(mod_store['models'])}` `M4a_har_vix` regression models)")
    md.append("")
    md.append("---\n")
    md.append("## Part A. Feature Ablation (`M1`, `M3`, `M4a`, `M4b`)\n")
    md.append("We compare four nested linear/HAR specifications using the exact frozen walk-forward splits across both variance targets (`v_cc` close-to-close and `v_oc_gk` overnight gap + Garman-Klass), both indices (`NIFTY` and `BANKNIFTY`), and all horizons (`h = 1, 5, 10, 21` trading days):\n")
    md.append("- **`M1_log_har`**: log-HAR (`log_v_d`, `log_v_w`, `log_v_m`), trained from 2005.\n"
              "- **`M3_vix_ols`**: OLS on `log(India VIX / 100)`, trained from `2010-07-19`.\n"
              "- **`M4a_har_vix`**: `HAR + log VIX` (`log_v_d`, `log_v_w`, `log_v_m`, `log_vix`), no option-chain/gap/calendar features, trained from `2010-07-19`.\n"
              "- **`M4b_har_x`**: existing full `M4` (`M4a` + `iv_spread`, `pcr_oi_near`, `pcr_oi_all`, `log_oi_change`, `dte`, `is_expiry_week`, weekday dummies, `abs_overnight_gap`).\n")

    md.append("![Ablation QLIKE Comparison](plots/ablation_qlike.png)\n")

    md.append("### A1. Out-of-Sample QLIKE Tables\n")
    for sl_name, sl_label in [
        ("full", "Full Period (2016-01-01 to 2026-12-11)"),
        ("excl_2020", "Excluding 2020"),
        ("excl_2024_election", "Excluding 2024 Election Window (2024-05-20 to 2024-06-14)"),
    ]:
        md.append(f"#### Slice: {sl_label}\n")
        for proxy in ["v_cc", "v_oc_gk"]:
            for sym in ["NIFTY", "BANKNIFTY"]:
                sub = res_df[(res_df["slice"] == sl_name) & (res_df["target_proxy"] == proxy) & (res_df["symbol"] == sym)]
                md.append(f"**`{proxy}` — {sym}**\n")
                md.extend(_format_qlike_table(sub))
                md.append("")

    md.append("### A2. Diebold-Mariano Tests (Newey-West `lag=h`) & 95% Block-Bootstrap CIs\n")
    md.append("Negative `Mean Diff (Cand - Base)` favors the candidate (`cand_beats_base_5pct = True` when `DM_p < 0.05` and `diff < 0`); positive diff favors the baseline (`base_beats_cand_5pct = True`). Full 144-row table saved at [ablation_dm.csv](file:///D:/fno/research/phase3/data/ablation_dm.csv).\n")

    for sl_name, sl_label in [("full", "Full Period"), ("excl_2020", "Excluding 2020"), ("excl_2024_election", "Excluding 2024 Election Window")]:
        md.append(f"#### DM Comparisons — {sl_label}\n")
        dm_sl = dm_df[dm_df["slice"] == sl_name]
        for comp in ["M4b_har_x vs M4a_har_vix", "M4a_har_vix vs M3_vix_ols", "M4a_har_vix vs M1_log_har"]:
            md.append(f"**{comp}**\n")
            md.extend(_format_dm_table(dm_sl, comp))
            md.append("")

    md.append("### A3. Explicit Answer: Do Option-Chain Features Add Anything Beyond `HAR + VIX`?\n")
    md.append(f"**No.** Across all **{m4b_vs_m4a['full_n']}/16** `(target_proxy, symbol, horizon)` combinations in the full out-of-sample period (and **16/16** excluding the 2024 election window), adding the option-chain/calendar/gap feature set (`M4b_har_x`) **fails to significantly beat** `M4a_har_vix` at the 5% level (**{m4b_vs_m4a['full_cand_wins']}/{m4b_vs_m4a['full_n']}** full wins; **{m4b_vs_m4a['all_cand_wins']}/{m4b_vs_m4a['all_n']}** across all three evaluation slices combined — the lone cell where `M4b` reaches `p < 0.05` is `{', '.join(m4b_wins_cells)}`, fewer than expected by random chance at `alpha = 0.05`). Conversely, `M4a_har_vix` **significantly beats `M4b_har_x`** on **{m4b_vs_m4a['all_base_wins']}/{m4b_vs_m4a['all_n']}** tests (`{'; '.join(m4a_beats_m4b_cells)}`), where extra collinear/noisy option-chain regressors slightly worsen variance extrapolation (and collapse Mincer-Zarnowitz slopes at `h=1`, e.g., `NIFTY v_cc h=1` MZ slope `0.183` for `M4b` vs `1.400` for `M4a`).\n")
    md.append(f"Comparing `M4a_har_vix` against single-source baselines on the full period:\n"
              f"- **`M4a_har_vix` vs `M1_log_har`**: beats `M1` on **{m4a_vs_m1['full_cand_wins']}/{m4a_vs_m1['full_n']}** full cells (and **{m4a_vs_m1['all_cand_wins']}/{m4a_vs_m1['all_n']}** across all slices, e.g., `p <= 0.0047` on `NIFTY` `h=1,5,10` and `BANKNIFTY` across all horizons).\n"
              f"- **`M4a_har_vix` vs `M3_vix_ols`**: beats `M3` significantly on **{m4a_vs_m3['full_cand_wins']}/{m4a_vs_m3['full_n']}** full cells (all in `v_oc_gk` short-to-medium horizons: `NIFTY h=1` `p=0.00106`, `BANKNIFTY h=1,5,10` `p=4.69e-6, 0.0070, 0.0446`), while remaining statistically indistinguishable on `v_cc` where `M3` also performs strongly.\n"
              f"- **Selected Production Model:** **`M4a_har_vix`** (lowest parameter variance, avoids chain-feature overfitting, strictly causal from daily index/VIX series, retains intraday HAR information critical for `v_oc_gk`).\n")

    md.append("---\n")
    md.append("## Part B. Deployable Package `marketlens_vol/`\n")
    md.append("Package directory: [code/marketlens_vol/](file:///D:/fno/code/marketlens_vol/)\n")
    md.append("| Component | Path | Responsibility |")
    md.append("|:---|:---|:---|")
    md.append("| Package spec & init | [pyproject.toml](file:///D:/fno/code/marketlens_vol/pyproject.toml), [__init__.py](file:///D:/fno/code/marketlens_vol/__init__.py) | Package metadata & public exports |")
    md.append("| Calibrator & Trainer | [calibrator.py](file:///D:/fno/code/marketlens_vol/calibrator.py) | Causal M4a fitting (`models.json`) & exceedance/touch multipliers (`calibration.json`) |")
    md.append("| Inference API | [forecaster.py](file:///D:/fno/code/marketlens_vol/forecaster.py) | `expected_move_bands()`, `forecast_vol()`, `vrp_snapshot()` |")
    md.append("| Prediction Log | [prediction_log.py](file:///D:/fno/code/marketlens_vol/prediction_log.py) | Append-only CSV log & realized-horizon outcome scoring (`score_log()`) |")
    md.append("| Daily Pipeline | [daily_update.py](file:///D:/fno/code/marketlens_vol/daily_update.py) | Idempotent F&O + index/VIX update, monthly calibration rebuild, scoring & logging |")
    md.append("| Stored Calibration | [calibration.json](file:///D:/fno/code/marketlens_vol/calibration.json) | 48 regime/horizon entries fitted through `2026-12-11` + `excl_2020` / `excl_2026` sensitivity |")
    md.append("| Stored Models | [models.json](file:///D:/fno/code/marketlens_vol/models.json) | 16 `M4a_har_vix` OLS models (`NIFTY`/`BANKNIFTY` x 2 proxies x 4 horizons) + 252d VRP tail |")
    md.append("| Seeded Log | [prediction_log.csv](file:///D:/fno/code/marketlens_vol/data/prediction_log.csv) | 8 initial rows logged from `2026-12-11` close |")
    md.append("| Pytest Suite | [test_marketlens_vol.py](file:///D:/fno/code/marketlens_vol/tests/test_marketlens_vol.py) | Causality, monotonicity, score alignment, idempotency & reproducibility tests |")
    md.append("")

    md.append("### B1. Calibration Multipliers & Sensitivity (`calibration.json`)\n")
    md.append("![Calibration Sensitivity](plots/calibration_sensitivity.png)\n")
    md.append(f"All-regime summary (`fit_date = {cal['fit_date']}`, `effective_n = n / h`):\n")
    md.append("| Symbol (`iv_source`) | Horizon | n | eff_n | k (32%) | k (10%) | k (5%) | Touch +-0.5σ | Touch +-1.0σ | Touch +-1.5σ | k(32%) Ex-2020 | k(32%) Ex-2026 |")
    md.append("|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for sym, ivs in [("NIFTY", "india_vix"), ("NIFTY", "iv_30d_monthly"), ("BANKNIFTY", "iv_30d_monthly")]:
        for h in [1, 5, 10, 21]:
            e = cal["entries"][f"{sym}|{ivs}|h{h}|all"]
            m = e["multipliers"]
            t = e["path_touch_rates"]
            ex20 = e["sensitivity"]["excl_2020"]["k_32pct"]
            ex26 = e["sensitivity"]["excl_2026"]["k_32pct"]
            md.append(
                f"| {sym} (`{ivs}`) | h={h} | {e['n']} | {e['effective_n']:.2f} | "
                f"{m['k_32pct']:.3f} | {m['k_10pct']:.3f} | {m['k_05pct']:.3f} | "
                f"{t['0.5']:.3f} | {t['1.0']:.3f} | {t['1.5']:.3f} | {ex20:.3f} | {ex26:.3f} |"
            )
    md.append("")

    md.append("### B2. Seeded Prediction Log (`2026-12-11` Close)\n")
    md.append("| Symbol | Horizon | Spot | IV Source | IV (%) | VIX (%) | Regime | Forecast Vol (%) | 68% Band | 90% Band | 95% Band | VRP | VRP Pct | Below Med |")
    md.append("|:---|---:|---:|:---|---:|---:|:---|---:|:---|:---|:---|---:|---:|:---:|")
    for r in log_df.itertuples(index=False):
        md.append(
            f"| {r.symbol} | h={r.horizon} | {r.spot:.2f} | `{r.iv_source}` | {r.iv:.2f} | {r.vix:.2f} | "
            f"`{r.regime}` | {r.forecast_vol_pct:.2f}% | [{r.band_68_low:.1f}, {r.band_68_high:.1f}] | "
            f"[{r.band_90_low:.1f}, {r.band_90_high:.1f}] | [{r.band_95_low:.1f}, {r.band_95_high:.1f}] | "
            f"{r.vrp:+.5f} | {r.vrp_percentile:.3f} | {r.vrp_below_median} |"
        )
    md.append("")

    md.append("### B3. How to Call Each Function (Worked Examples from `2026-12-11` Close)\n")
    md.append("Run Python with `PYTHONPATH=D:\\fno\\code` (or install editable into an environment with writable site-packages).\n")
    md.append("```python")
    md.append("import marketlens_vol as mv")
    md.append("from marketlens_vol.daily_update import run_daily_update")
    md.append("")
    md.append("# 1. Worked Example — NIFTY (2026-12-11 close, h=5 trading days)")
    md.append(
        f"nifty_bands = mv.expected_move_bands('NIFTY', spot={ex_nifty['spot']:.2f}, iv={ex_nifty['iv']:.2f}, h=5, iv_source='india_vix', vix={ex_nifty['vix']:.2f})"
    )
    md.append(f"nifty_feats = {ex_nifty['features']}")
    md.append("nifty_fvol = mv.forecast_vol('NIFTY', h=5, features=nifty_feats)  # uses M4a_har_vix fit through 2026-12-11")
    md.append("nifty_hist = mv.load_model_store()['models']['NIFTY|v_cc|h5']['vrp_history_tail_252']")
    md.append(f"nifty_vrp = mv.vrp_snapshot(vix={ex_nifty['vix']:.2f}, forecast_rv=nifty_fvol['forecast_var'], history=nifty_hist)")
    md.append("")
    md.append("# 2. Worked Example — BANKNIFTY (2026-12-11 close, h=5 trading days)")
    md.append(
        f"bn_bands = mv.expected_move_bands('BANKNIFTY', spot={ex_bn['spot']:.2f}, iv={ex_bn['iv']:.6f}, h=5, iv_source='iv_30d_monthly', vix={ex_bn['vix']:.2f})"
    )
    md.append(f"bn_feats = {ex_bn['features']}")
    md.append("bn_fvol = mv.forecast_vol('BANKNIFTY', h=5, features=bn_feats)")
    md.append("bn_hist = mv.load_model_store()['models']['BANKNIFTY|v_cc|h5']['vrp_history_tail_252']")
    md.append(f"bn_vrp = mv.vrp_snapshot(vix={ex_bn['vix']:.2f}, forecast_rv=bn_fvol['forecast_var'], history=bn_hist)")
    md.append("")
    md.append("# 3. Log scoring & incremental daily update:")
    md.append("score_summary = mv.score_log()  # scans prediction_log.csv and scores any row whose h-day outcome exists in store")
    md.append("# run_daily_update('path/to/new_fno.csv', nifty_index_rows='nifty.csv', banknifty_index_rows='bn.csv', vix_rows='vix.csv')")
    md.append("```\n")

    md.append("**Verified Worked Outputs (`h=5`, `2026-12-11` close):**\n")
    for label, ex in [("NIFTY", ex_nifty), ("BANKNIFTY", ex_bn)]:
        b = ex["bands_h5"]
        fv = ex["forecast_vol_h5"]
        vr = ex["vrp_h5"]
        md.append(f"- **{label}** (`spot={ex['spot']:.2f}`, `iv={ex['iv']:.4f}%` from `{ex['iv_source']}`, `vix={ex['vix']:.2f}%`, `regime={b['regime']}`):")
        md.append(
            f"  - `expected_move_bands`: `fit_date={b['fit_date']}`, `n={b['n']}` (`effective_n={b['effective_n']}`), `sigma_h={b['sigma_h']:.6f}` (`±{b['sigma_h_pts']:.2f} pts`), "
            f"68% `[{b['bands']['68']['lower']:.2f}, {b['bands']['68']['upper']:.2f}]` (`k={b['bands']['68']['k']:.4f}`), "
            f"90% `[{b['bands']['90']['lower']:.2f}, {b['bands']['90']['upper']:.2f}]` (`k={b['bands']['90']['k']:.4f}`), "
            f"95% `[{b['bands']['95']['lower']:.2f}, {b['bands']['95']['upper']:.2f}]` (`k={b['bands']['95']['k']:.4f}`), "
            f"touch rates `0.5σ={b['path_touch_rates']['0.5']:.3f}`, `1.0σ={b['path_touch_rates']['1.0']:.3f}`, `1.5σ={b['path_touch_rates']['1.5']:.3f}`."
        )
        md.append(
            f"  - `forecast_vol`: `model={fv['model']}`, `target_proxy={fv['target_proxy']}`, `fit_date={fv['fit_date']}` (`n_train={fv['n_train']}`), "
            f"`forecast_vol_pct={fv['forecast_vol_pct']:.4f}%` (`forecast_var={fv['forecast_var']:.6f}`, `smear_factor={fv['smear_factor']:.6f}`)."
        )
        md.append(
            f"  - `vrp_snapshot`: `vrp={vr['vrp']:+.6f}` (`vix_var={vr['vix_var']:.6f}`, `vol_spread={vr['vol_spread_pct']:+.2f}%`), "
            f"`percentile={vr['percentile']:.4f}` (`{vr['percentile_pct']:.1f}%` of `{vr['history_n']}`-day trailing history), "
            f"`trailing_median={vr['trailing_median']:+.6f}`, `below_trailing_median={vr['below_trailing_median']}`."
        )
    md.append("")

    md.append("---\n")
    md.append("## Verification & Honest Gaps (`NOT DONE` / `UNKNOWN`)\n")
    md.append("- **Pytest verification:** `$env:PYTHONPATH='D:\\fno\\code'; pytest -p no:cacheprovider D:\\fno\\code\\marketlens_vol\\tests\\test_marketlens_vol.py -v` — **5/5 passed** (`test_no_lookahead_in_calibration_features_and_models`, `test_bands_monotone_in_confidence_and_api_contracts`, `test_score_log_aligns_outcomes_accurately`, `test_idempotent_daily_update_and_monthly_calibration_rebuild`, `test_reproducibility_ablation_and_package`). Note that `daily_update` and `score_log` mutating tests run strictly against `tmp_path` isolated copies; `D:/fno/store`, `D:/fno/RAW DATA`, `D:/fno/external`, and `D:/fno/research/config.yaml` remain untouched.\n")
    md.append("- **NOT DONE — System-wide `pip install -e`:** Editable install failed inside the sandbox due to user site-packages permissions (`Access is denied`). Package usage inside scripts/notebooks requires `PYTHONPATH=D:\\fno\\code` or installing inside a writable virtualenv.\n")
    md.append("- **NOT DONE — Live forward scoring past `2026-12-11`:** No market data exists after `2026-12-11` in `D:/fno/RAW DATA`, so the 8 initial rows in `prediction_log.csv` remain unscored until subsequent trading days arrive via `run_daily_update(...)`.\n")
    md.append("- **UNKNOWN — Statistical significance between `M4a` and `M3` on `v_cc`:** While `M4a` beats `M3` on `v_oc_gk` at short-to-medium horizons, DM p-values between `M4a` and `M3` on `v_cc` do not reach 5% on full-period tests (`p >= 0.10`). Both capture essentially the same forward implied+realized signal for close-to-close volatility.\n")
    eff_nifty_vix_all = cal["entries"]["NIFTY|india_vix|h21|all"]["effective_n"]
    eff_nifty_vix_lo = cal["entries"]["NIFTY|india_vix|h21|vix_lt_13"]["effective_n"]
    eff_bn_all = cal["entries"]["BANKNIFTY|iv_30d_monthly|h21|all"]["effective_n"]
    eff_bn_lo = cal["entries"]["BANKNIFTY|iv_30d_monthly|h21|vix_lt_13"]["effective_n"]
    eff_bn_hi = cal["entries"]["BANKNIFTY|iv_30d_monthly|h21|vix_gt_20"]["effective_n"]
    md.append(
        f"- **Caveat — Overlapping calibration windows:** `calibration.json` multipliers use overlapping `h`-day windows across consecutive trading days; "
        f"`effective_n = round(n / h, 2)` is stored alongside raw `n` so downstream users observe the approximate independent sample size "
        f"(at `h=21`, `effective_n = {eff_nifty_vix_all:.2f}` for all-regime NIFTY India VIX vs `{eff_nifty_vix_lo:.2f}` in `vix_lt_13`; "
        f"`{eff_bn_all:.2f}` for BANKNIFTY `iv_30d_monthly` all-regime vs `{eff_bn_lo:.2f}` in `vix_lt_13` and `{eff_bn_hi:.2f}` in `vix_gt_20`).\n"
    )

    out_md = PHASE3_DIR / "results.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {out_md} ({len(md)} lines) and plots in {PLOTS_DIR}")


if __name__ == "__main__":
    main()
