#!/usr/bin/env python3
"""Render saved Cury V27 aggregate results; never read or analyze source records."""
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


FISH_ECOSYSTEMS = (
    "Benguela current",
    "California current",
    "Gulf of Alaska",
    "North Sea",
    "Norwegian Sea",
)
CONTEXT_ECOSYSTEMS = ("Scotia Sea", "New Zealand")
ECOSYSTEM_ORDER = FISH_ECOSYSTEMS + CONTEXT_ECOSYSTEMS
WEIGHTINGS = ("equal_series", "shared_exposure")
SOURCE_SERIES = {
    "Benguela current": (2, 3, 4),
    "California current": (15, 16, 17),
    "Gulf of Alaska": (13, 14),
    "North Sea": (5, 6, 7, 8, 9, 10, 11),
    "Norwegian Sea": (18, 19),
    "Scotia Sea": (1,),
    "New Zealand": (12,),
}
COLORS = {"equal_series": "#176B8C", "shared_exposure": "#C56C34"}
CONTEXT_COLOR = "#80638C"
TEXT_COLOR = "#424C56"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite(value: object, name: str) -> float:
    number = float(value)
    require(math.isfinite(number), f"Nonfinite saved value: {name}")
    return number


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_saved_results(directory: Path) -> tuple[dict, dict, dict]:
    """Check the saved reporting schema and admission counts, without refitting."""
    summary = json.loads((directory / "cury_v27_summary.json").read_text())
    require(summary["schema_version"] == 1, "Unexpected V27 summary schema")
    require(summary["analysis_id"] == "cury_v27", "Unexpected analysis ID")
    require(summary["status"] == "complete", "Saved V27 analysis is incomplete")

    scopes = {}
    for row in summary["scopes"]:
        key = (row["scope"], row["weighting"])
        require(key not in scopes, f"Duplicate saved scope: {key}")
        scopes[key] = dict(row, mean_contrast=finite(row["mean_contrast"], str(key)))
    require(set(scopes) == {(scope, weighting)
                            for scope in ("fish_primary", "all_context")
                            for weighting in WEIGHTINGS},
            "Expected all four frozen scope/weighting summaries")
    for (scope, weighting), row in scopes.items():
        expected = (5, 17, 448, 401) if scope == "fish_primary" else (7, 19, 488, 438)
        actual = tuple(int(row[key]) for key in
                       ("n_ecosystems", "n_series", "n_records", "n_complete"))
        require(actual == expected, f"Unexpected frozen counts for {scope}")
        if weighting == "shared_exposure":
            require(int(row["n_groups"]) == (189 if scope == "fish_primary" else 226),
                    f"Unexpected saved exposure-group count for {scope}")

    ecosystems = {}
    for row in read_csv(directory / "cury_v27_ecosystems.csv"):
        key = (row["weighting"], row["ecosystem"])
        require(key not in ecosystems, f"Duplicate saved ecosystem: {key}")
        item = dict(row, contrast=finite(row["contrast"], str(key)))
        for field in ("n_series", "n_records", "n_complete"):
            item[field] = int(row[field])
        ecosystems[key] = item
    require(set(ecosystems) == {(weighting, ecosystem)
                                for weighting in WEIGHTINGS
                                for ecosystem in ECOSYSTEM_ORDER},
            "Expected all fourteen saved ecosystem/weighting rows")

    series = {}
    for row in read_csv(directory / "cury_v27_series.csv"):
        source_id = int(row["source_series_id"])
        require(source_id not in series, f"Duplicate source series: {source_id}")
        item = dict(row, source_series_id=source_id,
                    contrast=finite(row["contrast"], f"series {source_id}"))
        for field in ("n_records", "n_complete", "n_incomplete", "n_low", "n_high"):
            item[field] = int(row[field])
        require(item["n_low"] >= 5 and item["n_high"] >= 5,
                f"Unexpected frozen support for series {source_id}")
        require(item["n_low"] + item["n_high"] == item["n_complete"],
                f"Pair counts do not agree for series {source_id}")
        require(item["n_complete"] + item["n_incomplete"] == item["n_records"],
                f"Admission counts do not agree for series {source_id}")
        series[source_id] = item
    require(set(series) == set(range(1, 20)), "Expected all nineteen source series")

    for ecosystem, source_ids in SOURCE_SERIES.items():
        require({source_id for source_id, row in series.items()
                 if row["ecosystem"] == ecosystem} == set(source_ids),
                f"Unexpected series membership in {ecosystem}")
        for weighting in WEIGHTINGS:
            row = ecosystems[(weighting, ecosystem)]
            require(row["n_series"] == len(source_ids),
                    f"Unexpected series count in {ecosystem}")
            for field in ("n_records", "n_complete"):
                require(row[field] == sum(series[source_id][field] for source_id in source_ids),
                        f"Saved {field} disagree in {ecosystem}")
            flag = str(row["fish_primary"]).lower()
            require(flag in ("true", "false", "1", "0"),
                    f"Unrecognized fish scope flag: {ecosystem}")
            require((flag in ("true", "1")) == (ecosystem in FISH_ECOSYSTEMS),
                    f"Fish scope disagrees for {ecosystem}")
    require(len({row["bird_species"] for row in series.values()}) == 14,
            "Expected fourteen source bird-species labels")
    require(len({row["bird_species"] for row in series.values()
                 if row["ecosystem"] in FISH_ECOSYSTEMS}) == 12,
            "Expected twelve fish-panel bird-species labels")
    return scopes, ecosystems, series


def contrast_limits(scopes: dict, ecosystems: dict, series: dict) -> tuple[float, float]:
    """Choose one display scale covering every saved point and zero."""
    values = [0.0]
    values.extend(row["mean_contrast"] for key, row in scopes.items()
                  if key[0] == "fish_primary")
    values.extend(row["contrast"] for key, row in ecosystems.items()
                  if key[1] in FISH_ECOSYSTEMS)
    values.extend(row["contrast"] for row in series.values())
    low, high = min(values), max(values)
    span = max(high - low, 0.25)
    return low - 0.10 * span, high + 0.28 * span


def style_axis(ax, limits: tuple[float, float]) -> None:
    ax.axvline(0, color="#5B626A", linewidth=1.0, linestyle="--", zorder=1)
    ax.set_xlim(*limits)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.grid(axis="x", color="#E0E5E8", linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.set_xlabel("Breeding contrast (source-series SD units)", labelpad=10)


def plot_ecosystems(ax, scopes: dict, ecosystems: dict,
                    limits: tuple[float, float]) -> None:
    y = np.asarray([5, 4, 3, 2, 1, -0.45], dtype=float)
    ax.axhspan(-0.90, 0.04, color="#EEF3F6", zorder=0)
    style_axis(ax, limits)
    labels = []
    for ecosystem in FISH_ECOSYSTEMS:
        row = ecosystems[("equal_series", ecosystem)]
        labels.append(f"{ecosystem}\n{row['n_series']} series · {row['n_complete']} pairs")
    labels.append("Equal-ecosystem mean\n5 fish ecosystems")
    for weighting, marker, offset in zip(WEIGHTINGS, ("o", "D"), (0.13, -0.13)):
        values = [ecosystems[(weighting, ecosystem)]["contrast"]
                  for ecosystem in FISH_ECOSYSTEMS]
        values.append(scopes[("fish_primary", weighting)]["mean_contrast"])
        ax.scatter(values, y + offset, s=[54] * 5 + [78], marker=marker,
                   color=COLORS[weighting], edgecolor="white", linewidth=0.6, zorder=3)
        for index, (value, position) in enumerate(zip(values, y + offset)):
            ax.annotate(f"{value:+.3f}", (value, position), xytext=(8, 0),
                        textcoords="offset points", va="center", ha="left",
                        color=COLORS[weighting], fontsize=9.4,
                        fontweight="bold" if index == 5 else "normal")
    ax.set_yticks(y, labels)
    ax.set_ylim(-1.0, 5.6)
    ax.tick_params(axis="y", labelsize=10.2)
    ax.get_yticklabels()[-1].set_fontweight("bold")


def plot_series(ax, series: dict, limits: tuple[float, float]) -> None:
    """Show every saved series contrast; krill systems remain contextual."""
    style_axis(ax, limits)
    tick_positions, tick_labels = [], []
    cursor = 0.0
    for ecosystem in ECOSYSTEM_ORDER:
        is_fish = ecosystem in FISH_ECOSYSTEMS
        source_ids = SOURCE_SERIES[ecosystem]
        header = cursor
        cursor -= 1.05
        if not is_fish:
            ax.axhspan(cursor - len(source_ids) + 0.4, header + 0.35,
                       color="#F4EFF5", zorder=0)
        label = ecosystem
        if ecosystem == "Scotia Sea":
            label += "  (krill context)"
        elif ecosystem == "New Zealand":
            label += "  (krill proxy context)"
        ax.text(-0.75, header, label, transform=ax.get_yaxis_transform(),
                fontsize=10.0, fontweight="bold", va="center", ha="left",
                color=TEXT_COLOR if is_fish else CONTEXT_COLOR, clip_on=False)
        for source_id in source_ids:
            row = series[source_id]
            tick_positions.append(cursor)
            tick_labels.append(f"{row['bird_species']}  [{source_id}; n={row['n_complete']}]")
            ax.scatter(row["contrast"], cursor, s=34,
                       marker="o" if is_fish else "s",
                       color=COLORS["equal_series"] if is_fish else CONTEXT_COLOR,
                       edgecolor="white", linewidth=0.5, zorder=3)
            cursor -= 1.0
        cursor -= 0.6
    ax.set_yticks(tick_positions, tick_labels)
    ax.set_ylim(cursor + 0.25, 0.55)
    ax.tick_params(axis="y", labelsize=9.1, pad=9)
    for tick, ecosystem in zip(ax.get_yticklabels(),
                               [ecosystem for ecosystem in ECOSYSTEM_ORDER
                                for _ in SOURCE_SERIES[ecosystem]]):
        if ecosystem in CONTEXT_ECOSYSTEMS:
            tick.set_color(CONTEXT_COLOR)


def render(directory: Path, output_directory: Path | None = None) -> list[Path]:
    directory = Path(directory)
    output_directory = directory if output_directory is None else Path(output_directory)
    scopes, ecosystems, series = read_saved_results(directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    limits = contrast_limits(scopes, ecosystems, series)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.labelsize": 10,
        "xtick.labelsize": 9.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })
    fig = plt.figure(figsize=(16.2, 11.5))
    left = fig.add_axes((0.17, 0.245, 0.285, 0.48))
    right = fig.add_axes((0.725, 0.135, 0.245, 0.665))

    fig.suptitle("Relative prey availability and seabird breeding",
                 x=0.51, y=0.97, fontsize=21, fontweight="bold")
    fig.text(0.51, 0.925,
             "Primary panel: 5 fish ecosystems · 12 bird species · 401 paired records",
             ha="center", fontsize=12, color=TEXT_COLOR)
    fig.text(0.51, 0.89,
             "Contrast: at/above source-mean prey minus below-mean prey",
             ha="center", fontsize=11, color=TEXT_COLOR)
    fig.text(0.035, 0.835, "A   Five fish ecosystems", fontsize=13,
             fontweight="bold", color="#263746")
    fig.text(0.535, 0.835, "B   All source-series contrasts", fontsize=13,
             fontweight="bold", color="#263746")

    plot_ecosystems(left, scopes, ecosystems, limits)
    plot_series(right, series, limits)
    legend = [
        Line2D([0], [0], linestyle="none", marker="o", markersize=7.5,
               markerfacecolor=COLORS["equal_series"], markeredgecolor="white",
               label="Equal source-series weights (primary)"),
        Line2D([0], [0], linestyle="none", marker="D", markersize=7.0,
               markerfacecolor=COLORS["shared_exposure"], markeredgecolor="white",
               label="Exact shared-exposure weights"),
    ]
    fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(0.17, 0.802),
               frameon=False, fontsize=10.2, handletextpad=0.6,
               borderaxespad=0, labelspacing=0.8)
    fig.text(0.17, 0.185,
             "Each ecosystem has equal weight in the mean.\n"
             "Labels report source series and complete paired records.",
             fontsize=10, color=TEXT_COLOR, va="top", linespacing=1.6)
    fig.text(0.51, 0.064,
             "Positive values: higher breeding performance among records with higher relative prey availability.",
             ha="center", fontsize=10.5, color=TEXT_COLOR)
    fig.text(0.51, 0.032,
             "Cury et al. (2011) source reanalysis · [source-series ID; n = complete paired records] · "
             "Descriptive contrasts; no uncertainty intervals",
             ha="center", fontsize=9.5, color=TEXT_COLOR)

    paths = []
    for extension in ("png", "pdf", "svg"):
        path = output_directory / f"cury_v27_overview.{extension}"
        options = {"dpi": 220} if extension == "png" else {}
        fig.savefig(path, facecolor="white", bbox_inches="tight", **options)
        paths.append(path)
    plt.close(fig)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory containing completed saved V27 outputs")
    parser.add_argument("--output-directory", type=Path, default=None)
    args = parser.parse_args()
    for output in render(args.directory, args.output_directory):
        print(output)
