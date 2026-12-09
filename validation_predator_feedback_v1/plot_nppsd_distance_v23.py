"""Render the frozen v23 main common-anchor bird-detection contrasts.

Usage: python plot_nppsd_distance_v23.py [RESULT_JSON] [--output-prefix PATH]
Accepts a compact/full result or a receipt with the result in its `result` key.
Only the main panel is plotted; short-distance and M0-only panels have different
support and must not be merged into this figure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROWS = [
    ("self", "Same segment\n(anchor itself)"),
    ("near", "1–10 km neighbors"),
    ("far", "10–50 km neighbors"),
    ("far_minus_self", "Far minus self\n(paired contrast difference)"),
]
SERIES = [
    ("primary", "Original 1° grid", "#1763A6", "o", 0.13),
    ("shifted", "Grid shifted by 0.5°", "#C25A13", "s", -0.13),
]


def render(result_path: Path, output_prefix: Path) -> list[Path]:
    data = json.loads(result_path.read_text())
    data = data.get("result", data)
    assert data["status"] == "COMPLETED_EXPLORATORY"
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11,
        "pdf.fonttype": 42, "ps.fonttype": 42,
        "axes.spines.top": False, "axes.spines.right": False,
    })
    fig = plt.figure(figsize=(13, 8.2), facecolor="white")
    ax = fig.add_axes([0.255, 0.265, 0.465, 0.49])
    fig.text(0.05, 0.945, "Bird detection across sampled distances",
             size=22, weight="bold", color="#172B3A")
    fig.text(0.05, 0.902, "NPPSD v23  ·  Marine-mammal co-detection  ·  Main common-anchor analysis",
             size=12, color="#53616C")
    fig.text(0.765, 0.774, "Estimate [95% interval], pp", size=10,
             color="#53616C")
    ax.axvline(0, color="#485563", lw=1.2, zorder=1)
    ax.axhspan(-0.47, 0.47, color="#F3F5F7", zorder=0)
    ax.axhline(0.51, color="#C7CED4", lw=0.7, zorder=0)
    ax.set_yticks([3, 2, 1, 0], [label for _, label in ROWS])
    ax.tick_params(axis="y", length=0, pad=16, labelsize=12)
    ax.set_ylim(-0.52, 3.52)
    intervals = []
    for grid, name, color, marker, offset in SERIES:
        panel = data[grid]["main"]
        assert panel["status"] == "EVALUATED"
        support = panel["support"]
        label = (f"{name}  ·  {support['matched_anchors']:,} anchors / "
                 f"{support['surveys']:,} survey IDs")
        for i, (metric, _) in enumerate(ROWS):
            q = panel["summary"][metric + "__bird"]
            assert q["n"] == support["surveys"]
            mean = float(q["mean"]) * 100
            lo, hi = np.asarray(q["interval"], dtype=float) * 100
            assert np.isfinite([mean, lo, hi]).all() and lo <= mean <= hi
            intervals.extend([lo, hi])
            y = 3 - i + offset
            ax.errorbar(mean, y, xerr=[[mean - lo], [hi - mean]],
                        color=color, fmt=marker, ms=7, capsize=4,
                        elinewidth=2, capthick=1.5, zorder=3,
                        label=label if i == 0 else None)
            yfig = fig.transFigure.inverted().transform(
                ax.transData.transform((0, y)))[1]
            fig.text(0.765, yfig, f"{mean:+.2f}  [{lo:+.2f}, {hi:+.2f}]",
                     size=11, color=color, va="center", family="DejaVu Sans Mono")
    extent = max(4, int(np.ceil(max(abs(x) for x in intervals) + 0.3)))
    ax.set_xlim(-extent, extent)
    ax.set_xticks(np.arange(-extent, extent + 0.1, 1))
    ax.set_xlabel("Bird-detection contrast (percentage points)", labelpad=12, size=12)
    ax.grid(axis="x", color="#E4E8EC", lw=0.6, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#A8B0B7")
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.245, 0.872),
               frameon=False, fontsize=11, handletextpad=1.0, labelspacing=0.55)
    foot = [
        "Contrasts compare bird detection at/around anchors with a qualifying mammal record versus anchors without one.",
        "Self, near and far use identical anchors within each grid; far minus self is the paired difference in these contrasts.",
        "Bars are descriptive 95% survey-ID bootstrap intervals, not independent-population confidence statements.",
        "The grids overlap: shifting boundaries checks sensitivity and does not provide an independent replication.",
    ]
    for i, line in enumerate(foot):
        fig.text(0.05, 0.158 - 0.028 * i, line, size=10, color="#53616C")
    output_prefix.parent.mkdir(parents=True, exist_ok=True)
    paths = [output_prefix.with_suffix(".png"), output_prefix.with_suffix(".pdf")]
    fig.savefig(paths[0], dpi=220, facecolor="white")
    fig.savefig(paths[1], facecolor="white", metadata={
        "Title": "NPPSD v23 main bird-detection contrasts",
        "Subject": "Common-anchor spatial-scale comparison; descriptive bootstrap",
        "Creator": "plot_nppsd_distance_v23.py",
    })
    plt.close(fig)
    return paths


def main() -> None:
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", nargs="?", type=Path,
                        default=here / "nppsd_distance_v23_receipt.json")
    parser.add_argument("--output-prefix", type=Path,
                        default=here / "v23_distance_bird")
    args = parser.parse_args()
    for path in render(args.result, args.output_prefix):
        print(path)


if __name__ == "__main__":
    main()
