"""Publication-facing vector figures generated from reproduced numerical data."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .io import read_csv


BLUE = "#2F75B5"
ORANGE = "#D55E00"
RED = "#B83A3A"
TEAL = "#009E73"
BLACK = "#1A1A1A"
GRAY = "#A9B4C0"
GRID = "#D9E1E8"


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.5,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "legend.fontsize": 7.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "savefig.facecolor": "white",
        }
    )


def _save(fig: plt.Figure, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, format="pdf", bbox_inches="tight", metadata={"Creator": "LEO source-sink public reproduction"})
    plt.close(fig)


def _float_rows(rows: list[dict[str, str]], field: str) -> list[float]:
    return [float(row[field]) for row in rows]


def generate_figures(
    *,
    root: Path,
    figure_dir: Path,
    pooled_profile: list[dict[str, object]],
    pooled_summary: dict[str, object],
    comparisons: list[dict[str, object]],
    shell_summary: list[dict[str, object]],
    temporal_summary: list[dict[str, object]],
    mechanism_rows: list[dict[str, str]],
    shell_profile: list[dict[str, object]],
    holdout_predictions: list[dict[str, object]],
    stress_predictions: list[dict[str, object]],
    sensitivity: list[dict[str, object]],
) -> dict[str, object]:
    _style()
    data = root / "data" / "analysis_ready"
    payload: dict[str, object] = {}

    histogram = read_csv(data / "snapshot_altitude_histogram.csv")
    fig, ax = plt.subplots(figsize=(7.1, 4.1), constrained_layout=True)
    colors = {"PAY": BLUE, "R/B": "#D08A00", "DEB": RED, "UNK": "#6B7280"}
    totals: dict[str, int] = {}
    for object_type in ("PAY", "R/B", "DEB", "UNK"):
        rows = [row for row in histogram if row["object_type"] == object_type]
        edges = [float(rows[0]["bin_lower_km"])] + [float(row["bin_upper_km"]) for row in rows]
        counts = [int(row["count"]) for row in rows]
        totals[object_type] = sum(counts)
        ax.stairs(counts, edges, label=f"{object_type} (n={sum(counts):,})", color=colors[object_type], linewidth=1.5)
    ax.axvline(200, color=BLACK, linestyle="--", linewidth=1.0, label="200-km model-domain boundary")
    ax.set(xlabel="Snapshot mean altitude (km)", ylabel="Catalog records per 50-km bin", xlim=(0, 2000))
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.legend(frameon=False, ncol=2)
    _save(fig, figure_dir / "main_figure_01.pdf")
    payload["main_figure_01"] = {"record_totals": totals, "bins": 40}

    fig, ax = plt.subplots(figsize=(7.1, 1.9))
    ax.axis("off")
    labels = (
        (0.02, "Stored fields\nlaunch and exit dates\nobject type; snapshot altitude", "#DCEBFA"),
        (0.27, "Direct reconstruction\nPAY/R/B presence\ninsertions; recorded exits", "#DDF2E5"),
        (0.52, "Aggregate proxy evidence\ndebris timing cases\nstatic shell assignment", "#FFF0C8"),
        (0.77, "Not observed\nfragment birth\ntrue shell history\ncollision source", "#F9DDDD"),
    )
    for x, label, color in labels:
        ax.text(x + 0.1, 0.5, label, ha="center", va="center", fontsize=8, bbox={"boxstyle": "round,pad=0.5", "facecolor": color, "edgecolor": "#475569"})
    for x in (0.23, 0.48):
        ax.annotate("", xy=(x + 0.035, 0.5), xytext=(x, 0.5), arrowprops={"arrowstyle": "->", "color": "#475569"})
    ax.annotate("", xy=(0.76, 0.5), xytext=(0.735, 0.5), arrowprops={"arrowstyle": "-[", "color": RED})
    _save(fig, figure_dir / "main_figure_02.pdf")
    payload["main_figure_02"] = {"evidence_categories": 4}

    global_history = read_csv(data / "annual_global_history.csv")
    fig, ax = plt.subplots(figsize=(7.1, 4.0), constrained_layout=True)
    series_payload: dict[str, list[int]] = {}
    for field, label, color, linestyle in (
        ("pay_presence", "PAY catalog-record presence", BLUE, "-"),
        ("rocket_body_presence", "R/B catalog-record presence", "#D08A00", "--"),
        ("intact_presence", "Intact = PAY + R/B", BLACK, "-"),
    ):
        rows = sorted(global_history, key=lambda row: int(row["year"]))
        years = [int(row["year"]) for row in rows]
        counts = [int(row[field]) for row in rows]
        series_payload[field] = counts
        ax.plot(years, counts, label=label, color=color, linestyle=linestyle, linewidth=2.0 if field == "intact_presence" else 1.5)
    ax.set(xlabel="End-of-year observation", ylabel="Catalog records (count)", xlim=(1957, 2025))
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.legend(frameon=False)
    _save(fig, figure_dir / "main_figure_03.pdf")
    payload["main_figure_03"] = {"years": 69, "series": list(series_payload)}

    fig, ax = plt.subplots(figsize=(7.1, 4.0), constrained_layout=True)
    for label, prefix, color in (("PAY", "pay", BLUE), ("R/B", "rocket_body", "#D08A00")):
        rows = sorted(global_history, key=lambda row: int(row["year"]))
        ax.plot([int(row["year"]) for row in rows], [int(row[f"{prefix}_insertions"]) for row in rows], color=color, label=f"{label} stored launch insertions")
        ax.plot([int(row["year"]) for row in rows], [-int(row[f"{prefix}_recorded_exits"]) for row in rows], color=color, linestyle="--", label=f"{label} recorded exits (negative)")
    ax.axhline(0.0, color=BLACK, linewidth=0.8)
    ax.set(xlabel="Calendar year", ylabel="Annual catalog records (count)", xlim=(1957, 2025))
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.legend(frameon=False, ncol=2)
    _save(fig, figure_dir / "main_figure_04.pdf")
    payload["main_figure_04"] = {"years": 69, "flow_series": 4}

    fig, ax = plt.subplots(figsize=(7.1, 4.1), constrained_layout=True)
    q = [float(row["q_pool"]) for row in pooled_profile]
    objective = [max(float(row["objective"]) / float(pooled_summary["best_objective"]) - 1.0, 1.0e-12) for row in pooled_profile]
    ax.plot(q, objective, color=BLUE)
    ax.axhline(0.05, color=RED, linestyle="--", label="5% objective-increase contour")
    ax.scatter([float(pooled_summary["best_q"])], [1.0e-12], color=BLACK, s=25, label="Best pooled fit")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set(xlabel="Pooled effective annual catalog-record exit fraction", ylabel="Relative objective increase")
    ax.grid(color=GRID, linewidth=0.6)
    ax.legend(frameon=False)
    _save(fig, figure_dir / "main_figure_05.pdf")
    payload["main_figure_05"] = {"profile_rows": len(pooled_profile), "best_q": pooled_summary["best_q"]}

    fig, axes = plt.subplots(1, 2, figsize=(7.3, 3.5), constrained_layout=True)
    for ax, period in zip(axes, ("holdout", "structural_stress"), strict=True):
        rows = [row for row in comparisons if row["period"] == period and row["prediction_mode"] == "one_step"]
        pooled = float(rows[0]["model_shell_balanced_normalized_mae"])
        source = float(next(row for row in rows if row["baseline_id"] == "source_only")["baseline_shell_balanced_normalized_mae"])
        persistence = float(next(row for row in rows if row["baseline_id"] == "persistence")["baseline_shell_balanced_normalized_mae"])
        ax.bar((0, 1, 2), (pooled, source, persistence), color=(BLUE, ORANGE, GRAY))
        ax.set_xticks((0, 1, 2), ("Pooled-exit", "Source-only", "Persistence"))
        ax.set_title("2015-2019 holdout" if period == "holdout" else "2020-2025 structural stress")
        ax.set_ylabel("Shell-balanced NMAE")
        ax.grid(axis="y", color=GRID, linewidth=0.6)
    _save(fig, figure_dir / "main_figure_06.pdf")
    payload["main_figure_06"] = {"periods": 2, "models_per_period": 3}

    ordered_shells = sorted(shell_summary, key=lambda row: int(row["shell_lower_km"]))
    labels_shell = [f"{row['shell_lower_km']}-{row['shell_upper_km']}" for row in ordered_shells]
    y = np.arange(len(ordered_shells))
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 4.0), sharey=True, constrained_layout=True)
    axes[0].barh(y - 0.18, [float(row["holdout_bias_count"]) for row in ordered_shells], height=0.34, color=BLUE, label="Holdout")
    axes[0].barh(y + 0.18, [float(row["stress_bias_count"]) for row in ordered_shells], height=0.34, color=ORANGE, label="Structural stress")
    axes[0].axvline(0.0, color=BLACK, linewidth=0.8)
    axes[0].set_yticks(y, labels_shell)
    axes[0].set_xlabel("Mean residual (count)")
    axes[0].legend(frameon=False)
    axes[1].barh(y - 0.18, [float(row["holdout_nmae"]) for row in ordered_shells], height=0.34, color=BLUE)
    axes[1].barh(y + 0.18, [float(row["stress_nmae"]) for row in ordered_shells], height=0.34, color=ORANGE)
    axes[1].set_xlabel("Normalized MAE")
    _save(fig, figure_dir / "main_figure_07.pdf")
    payload["main_figure_07"] = {"shells": 9}

    fig, axes = plt.subplots(2, 1, figsize=(7.3, 4.7), sharex=True, constrained_layout=True)
    years = [int(row["event_year"]) for row in temporal_summary]
    axes[0].plot(years, [float(row["model_shell_nmae"]) for row in temporal_summary], marker="o", color=BLUE, label="Pooled-exit model")
    axes[0].plot(years, [float(row["source_only_shell_nmae"]) for row in temporal_summary], marker="s", color=ORANGE, label="Source-only")
    axes[0].set_ylabel("Shell-balanced NMAE")
    axes[0].legend(frameon=False)
    axes[1].plot(years, [float(row["model_aggregate_residual_count"]) for row in temporal_summary], marker="o", color=BLUE, label="One-step")
    axes[1].plot(years, [float(row["recursive_model_aggregate_residual_count"]) for row in temporal_summary], marker="^", color=TEAL, label="Recursive")
    axes[1].axhline(0.0, color=BLACK, linewidth=0.8)
    axes[1].set(xlabel="Evaluation year", ylabel="Aggregate residual (count)")
    axes[1].legend(frameon=False)
    for axis in axes:
        axis.grid(axis="y", color=GRID, linewidth=0.6)
    _save(fig, figure_dir / "main_figure_08.pdf")
    payload["main_figure_08"] = {"years": len(years)}

    classification_order = ("Supported", "Weakly supported", "Not supported", "Contradicted")
    class_colors = {"Supported": TEAL, "Weakly supported": "#E9C46A", "Not supported": GRAY, "Contradicted": RED}
    fig, ax = plt.subplots(figsize=(7.3, 4.6), constrained_layout=True)
    y = np.arange(len(mechanism_rows))
    ax.barh(y, [1.0] * len(y), color=[class_colors[row["classification"]] for row in mechanism_rows])
    ax.set_yticks(y, [row["mechanism"] for row in mechanism_rows], fontsize=7.2)
    ax.set_xticks([])
    ax.invert_yaxis()
    for index, row in enumerate(mechanism_rows):
        ax.text(0.98, index, row["classification"], ha="right", va="center", fontsize=7.2)
    _save(fig, figure_dir / "main_figure_09.pdf")
    payload["main_figure_09"] = {"classification_counts": dict(Counter(row["classification"] for row in mechanism_rows)), "classification_order": classification_order}

    debris = read_csv(data / "debris_timing_proxies.csv")
    debris = [row for row in debris if row["domain"] == "primary_200_2000" and row["shell_id"] == "ALL"]
    fig, ax = plt.subplots(figsize=(7.1, 3.8), constrained_layout=True)
    cases = sorted({row["proxy_case"] for row in debris})
    for case in cases:
        rows = sorted((row for row in debris if row["proxy_case"] == case), key=lambda row: int(row["year"]))
        ax.plot([int(row["year"]) for row in rows], [float(row["count"]) for row in rows], label=case.replace("_", " "))
    ax.set(xlabel="Year", ylabel="Debris proxy records (count)")
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.legend(frameon=False, fontsize=6.5)
    _save(fig, figure_dir / "supplementary_figure_s01.pdf")
    payload["supplementary_figure_s01"] = {"proxy_cases": len(cases)}

    grid_rows = read_csv(data / "shell_grid_diagnostics.csv")
    selected_grids = [row for row in grid_rows if row["grid_name"] in {"coarse_200_km", "moderate_100_km"}]
    fig, axes = plt.subplots(2, 1, figsize=(7.1, 4.7), constrained_layout=True)
    for axis, grid_name in zip(axes, ("coarse_200_km", "moderate_100_km"), strict=True):
        rows = sorted((row for row in selected_grids if row["grid_name"] == grid_name), key=lambda row: float(row["shell_lower_km"]))
        labels = [f"{int(float(row['shell_lower_km']))}-{int(float(row['shell_upper_km']))}" for row in rows]
        axis.bar(range(len(rows)), [float(row["endpoint_intact_count"]) for row in rows], color=BLUE)
        axis.set_xticks(range(len(rows)), labels, rotation=45, ha="right")
        axis.set_ylabel("2025 intact count")
        axis.set_title(grid_name.replace("_", " "))
        axis.grid(axis="y", color=GRID, linewidth=0.6)
    _save(fig, figure_dir / "supplementary_figure_s02.pdf")
    payload["supplementary_figure_s02"] = {"coarse_shells": 9, "moderate_shells": 18}

    fig, ax = plt.subplots(figsize=(7.1, 4.2), constrained_layout=True)
    for shell_id in sorted({str(row["shell_id"]) for row in shell_profile}):
        rows = [row for row in shell_profile if row["shell_id"] == shell_id]
        ax.plot([float(row["fixed_q"]) for row in rows], [max(float(row["objective_increase"]), 1.0e-12) for row in rows], linewidth=1.0, label=shell_id.replace("coarse_", ""))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set(xlabel="Shell-specific effective exit fraction", ylabel="Objective increase")
    ax.grid(color=GRID, linewidth=0.5)
    ax.legend(frameon=False, ncol=3, fontsize=6.4)
    _save(fig, figure_dir / "supplementary_figure_s03.pdf")
    payload["supplementary_figure_s03"] = {"profiles": 9, "points": len(shell_profile)}

    def residual_heatmap(rows: list[dict[str, object]], output: Path, key: str) -> None:
        years_local = sorted({int(row["event_year"]) for row in rows})
        shells_local = sorted({str(row["shell_id"]) for row in rows}, key=lambda value: int(value.split("_")[-2]))
        matrix = np.asarray([[float(next(row for row in rows if int(row["event_year"]) == year and row["shell_id"] == shell)["residual_count"]) for year in years_local] for shell in shells_local])
        bound = max(abs(float(matrix.min())), abs(float(matrix.max())))
        fig_local, ax_local = plt.subplots(figsize=(7.1, 3.7), constrained_layout=True)
        image = ax_local.imshow(matrix, aspect="auto", cmap="RdBu_r", vmin=-bound, vmax=bound)
        ax_local.set_xticks(range(len(years_local)), years_local)
        ax_local.set_yticks(range(len(shells_local)), [value.replace("coarse_", "") for value in shells_local])
        ax_local.set(xlabel="Year", ylabel="Altitude shell (km)")
        fig_local.colorbar(image, ax=ax_local, label="One-step residual (count)")
        _save(fig_local, output)
        payload[key] = {"shell_year_rows": len(rows), "minimum": float(matrix.min()), "maximum": float(matrix.max())}

    residual_heatmap(holdout_predictions, figure_dir / "supplementary_figure_s04.pdf", "supplementary_figure_s04")
    residual_heatmap(stress_predictions, figure_dir / "supplementary_figure_s05.pdf", "supplementary_figure_s05")

    recursive = [row for row in sensitivity if row["prediction_mode"] == "recursive"]
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 3.5), constrained_layout=True)
    for axis, period in zip(axes, ("holdout", "structural_stress"), strict=True):
        rows = [row for row in recursive if row["period"] == period]
        years_local = sorted({int(row["event_year"]) for row in rows})
        observed = [sum(float(row["observed_closing_count"]) for row in rows if int(row["event_year"]) == year) for year in years_local]
        lower_values = [sum(float(row["lower_contour_prediction"]) for row in rows if int(row["event_year"]) == year) for year in years_local]
        best_values = [sum(float(row["calibrated_best_prediction"]) for row in rows if int(row["event_year"]) == year) for year in years_local]
        upper_values = [sum(float(row["upper_contour_prediction"]) for row in rows if int(row["event_year"]) == year) for year in years_local]
        axis.fill_between(years_local, np.minimum(lower_values, upper_values), np.maximum(lower_values, upper_values), color=BLUE, alpha=0.2, label="5% contour envelope")
        axis.plot(years_local, best_values, color=BLUE, label="Calibrated q")
        axis.plot(years_local, observed, color=BLACK, linestyle="--", label="Observed")
        axis.set_title("Holdout" if period == "holdout" else "Structural stress")
        axis.set(xlabel="Year", ylabel="Aggregate intact records")
        axis.grid(axis="y", color=GRID, linewidth=0.6)
    axes[0].legend(frameon=False)
    _save(fig, figure_dir / "supplementary_figure_s06.pdf")
    payload["supplementary_figure_s06"] = {"periods": 2, "q_cases": 3}

    return payload
