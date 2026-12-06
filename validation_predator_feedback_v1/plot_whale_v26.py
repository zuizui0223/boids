#!/usr/bin/env python3
"""Plot saved V26 summaries and whale scores; never load source data or fit models."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import numpy as np


PRIMARY_LAMBDA = 0.01
PENALTIES = (0.001, 0.01, 0.1)
MODEL_ORDER = ("U", "D", "P", "DP")
WHALE_ORDER = ("WhB13", "WhB14", "WhC14", "WhE14")
EXPECTED_COUNTS = (127, 187, 252, 12)
MARKERS = ("^", "o", "s")
COLORS = ("#6C7992", "#0072B2", "#D55E00")
OFFSETS = (0.17, 0.0, -0.17)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite(value: object, label: str) -> float:
    result = float(value)
    require(math.isfinite(result), f"Nonfinite saved value: {label}")
    return result


def read_saved_results(directory: Path):
    """Validate the saved reporting schema without re-estimating any model."""
    summary = json.loads((directory / "whale_v26_summary.json").read_text())
    require(float(summary["primary_lambda"]) == PRIMARY_LAMBDA,
            "Unexpected primary lambda")
    require(set(map(float, summary["fixed_lambdas"])) == set(PENALTIES),
            "Missing or unexpected fixed penalties")
    require(tuple(summary["whale_order"]) == WHALE_ORDER,
            "Missing or unexpected source whale IDs")

    models = {}
    for row in summary["models"]:
        key = (float(row["lambda"]), row["model"])
        require(key not in models, f"Duplicate model summary: {key}")
        models[key] = finite(row["equal_whale_log_loss"], str(key))
    require(set(models) == {(penalty, model) for penalty in PENALTIES
                            for model in MODEL_ORDER},
            "The saved summary must contain all twelve model/penalty scores")

    with (directory / "whale_v26_whale_scores.csv").open(newline="") as handle:
        scores = list(csv.DictReader(handle))
    expected_score_keys = {(penalty, model, whale) for penalty in PENALTIES
                           for model in MODEL_ORDER for whale in WHALE_ORDER}
    score_lookup = {}
    counts = {}
    positives = {}
    for row in scores:
        key = (float(row["lambda"]), row["model"], row["whale_id"])
        require(key not in score_lookup, f"Duplicate saved whale score: {key}")
        score_lookup[key] = finite(row["log_loss"], str(key))
        whale = row["whale_id"]
        n, n_positive = int(row["dives"]), int(row["positive_dives"])
        require(n > 0 and 0 <= n_positive <= n, f"Invalid counts for {whale}")
        require(whale not in counts or counts[whale] == n,
                f"Dive count varies across models for {whale}")
        require(whale not in positives or positives[whale] == n_positive,
                f"Positive count varies across models for {whale}")
        counts[whale], positives[whale] = n, n_positive
    require(set(score_lookup) == expected_score_keys,
            "The saved CSV must contain all 48 whale/model/penalty scores")
    require(tuple(counts[whale] for whale in WHALE_ORDER) == EXPECTED_COUNTS,
            "Source counts differ from the frozen 578-dive support")
    require(sum(positives.values()) == 251, "Expected 251 lunge-positive dives")
    for (penalty, model), value in models.items():
        check = np.mean([score_lookup[(penalty, model, whale)]
                         for whale in WHALE_ORDER])
        require(np.isclose(check, value, atol=1e-10, rtol=1e-10),
                f"Summary and whale-score mean disagree: {(penalty, model)}")

    contrasts = {}
    for row in summary["contrasts"]:
        key = (float(row["lambda"]), row["baseline"], row["augmented"])
        require(key not in contrasts, f"Duplicate saved contrast: {key}")
        per_whale = {}
        for entry in row["per_whale"]:
            whale = entry["whale_id"]
            require(whale not in per_whale, f"Duplicate whale gain: {key}, {whale}")
            per_whale[whale] = finite(entry["gain"], f"{key}, {whale}")
        require(set(per_whale) == set(WHALE_ORDER),
                f"Missing whale gains in {key}")
        values = [per_whale[whale] for whale in WHALE_ORDER]
        mean = finite(row["equal_whale_mean_gain"], f"{key}, mean")
        require(np.isclose(np.mean(values), mean, atol=1e-10, rtol=1e-10),
                f"Saved mean and individual gains disagree: {key}")
        penalty, baseline, augmented = key
        for whale, gain in per_whale.items():
            check = (score_lookup[(penalty, baseline, whale)]
                     - score_lookup[(penalty, augmented, whale)])
            require(np.isclose(check, gain, atol=1e-10, rtol=1e-10),
                    f"Whale scores and paired gain disagree: {key}, {whale}")
        contrasts[key] = np.asarray(values + [mean])
    require(set(contrasts) == {(penalty, baseline, "DP")
                               for penalty in PENALTIES for baseline in ("D", "P")},
            "The saved summary must contain both contrasts at all penalties")
    return models, contrasts, counts, positives


def gain_limits(contrasts: dict) -> tuple[float, float]:
    values = np.concatenate([np.zeros(1), *contrasts.values()])
    low, high = float(values.min()), float(values.max())
    width = max(high - low, 0.02)
    return low - 0.12 * width, high + 0.12 * width


def plot_gains(ax, contrasts, baseline, title, counts, limits):
    y = np.asarray([4.0, 3.0, 2.0, 1.0, -0.5])
    ax.axhspan(-0.92, -0.08, color="#F0F3F5", zorder=0)
    ax.axvline(0, color="#4C545B", linewidth=1.0, linestyle="--", zorder=1)
    for penalty, marker, color, offset in zip(PENALTIES, MARKERS, COLORS, OFFSETS):
        values = contrasts[(penalty, baseline, "DP")]
        ax.scatter(values, y + offset, marker=marker,
                   s=51 if penalty == PRIMARY_LAMBDA else 45,
                   facecolor=color if penalty == PRIMARY_LAMBDA else "white",
                   edgecolor=color, linewidth=1.35, zorder=3)
    labels = [f"{whale}  (n = {counts[whale]})" for whale in WHALE_ORDER]
    ax.set_yticks(y, labels + ["Equal-whale mean"])
    ax.set_ylim(-1.05, 4.60)
    ax.set_xlim(*limits)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_xlabel(f"{baseline} − DP log-loss gain (nats per dive)", labelpad=10)
    ax.set_title(title, loc="left", fontweight="bold", fontsize=12, pad=17)
    ax.grid(axis="x", color="#DDE2E5", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, pad=7)
    ax.spines["left"].set_visible(False)


def render(directory: Path, output_directory: Path | None = None) -> list[Path]:
    directory = Path(directory)
    output_directory = directory if output_directory is None else Path(output_directory)
    models, contrasts, counts, positives = read_saved_results(directory)
    output_directory.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })
    fig = plt.figure(figsize=(15.5, 6.7))
    grid = fig.add_gridspec(1, 3, width_ratios=(0.90, 1.15, 1.15),
                           left=0.065, right=0.985, bottom=0.25,
                           top=0.76, wspace=0.64)
    axes = [fig.add_subplot(grid[0, index]) for index in range(3)]

    fig.suptitle("Prey observations and feeding within dives",
                 x=0.52, y=0.97, fontsize=18, fontweight="bold")
    fig.text(0.52, 0.915,
             f"4 whales  •  {sum(counts.values()):,} dives  •  "
             f"{sum(positives.values()):,} lunge-positive dives  |  Leave one whale out",
             ha="center", color="#46525D", fontsize=11)

    ax = axes[0]
    losses = [models[(PRIMARY_LAMBDA, model)] for model in MODEL_ORDER]
    bars = ax.bar(np.arange(4), losses, width=0.64,
                  color=["#B8BFC5", "#526C80", "#76B3B0", "#0072B2"],
                  linewidth=0, zorder=3)
    top = max(losses)
    ax.set_ylim(0, max(top * 1.22, 0.10))
    for bar, value in zip(bars, losses):
        ax.text(bar.get_x() + bar.get_width() / 2, value + max(top * 0.027, 0.003),
                f"{value:.4f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(np.arange(4), ["U\nPrevalence", "D\nDepth", "P\nPrey index", "DP\nBoth"])
    ax.set_ylabel("Equal-whale mean log loss (nats per dive)", labelpad=8)
    ax.set_title("A   Model performance at λ = 0.01", loc="left",
                 fontweight="bold", fontsize=12, pad=17)
    ax.grid(axis="y", color="#DDE2E5", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)
    ax.text(0.5, -0.24, "Lower is better", transform=ax.transAxes,
            ha="center", color="#46525D", fontsize=10)

    limits = gain_limits(contrasts)
    plot_gains(axes[1], contrasts, "D", "B   Added prey-index information", counts, limits)
    plot_gains(axes[2], contrasts, "P", "C   Added realized-depth information", counts, limits)
    fig.text(0.678, 0.175, "Positive gain favors the added predictor",
             ha="center", fontsize=10, color="#46525D")
    legend = [Line2D([0], [0], linestyle="none", marker=marker, markersize=6.5,
                     markerfacecolor=color if penalty == PRIMARY_LAMBDA else "white",
                     markeredgecolor=color, markeredgewidth=1.2,
                     label=f"λ = {penalty:g}" + (" (primary)" if penalty == PRIMARY_LAMBDA else ""))
              for penalty, marker, color in zip(PENALTIES, MARKERS, COLORS)]
    fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.678, 0.091),
               ncol=3, frameon=False, fontsize=10, columnspacing=2.0,
               handletextpad=0.65)
    fig.text(0.52, 0.045,
             "D: realized maximum whale depth   •   P: within-dive maximum prey index\n"
             "Contemporaneous observations of krill and feeding; not future prediction.",
             ha="center", va="bottom", fontsize=10, linespacing=1.6, color="#46525D")

    paths = []
    for extension in ("png", "pdf", "svg"):
        path = output_directory / f"whale_v26_overview.{extension}"
        options = {"dpi": 220} if extension == "png" else {}
        fig.savefig(path, facecolor="white", bbox_inches="tight", **options)
        paths.append(path)
    plt.close(fig)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory containing saved V26 outputs")
    parser.add_argument("--output-directory", type=Path, default=None)
    arguments = parser.parse_args()
    for output in render(arguments.directory, arguments.output_directory):
        print(output)
