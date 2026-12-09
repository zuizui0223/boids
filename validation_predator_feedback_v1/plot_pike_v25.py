#!/usr/bin/env python3
"""Render frozen v25 results only; no models are fitted by this script."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


COLORS = ['#0072B2', '#00855A', '#C45520']
CONTRASTS = [('choice', 'G', 'GC'), ('capture', 'G', 'GA'), ('capture', 'GA', 'GAC')]
LABELS = ['Target choice:\nadd configuration', 'Capture:\nadd acceleration',
          'Capture:\nadd configuration']


def render(directory):
    directory = Path(directory)
    result = json.loads((directory / 'pike_v25_summary.json').read_text())
    models = {(r['endpoint'], r['lambda'], r['model']): r for r in result['models']}
    contrasts = {(r['endpoint'], r['baseline'], r['augmented'], r['lambda']): r
                 for r in result['contrasts']}
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.titlesize': 12, 'axes.labelsize': 10,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none'})
    fig, axes = plt.subplots(2, 2, figsize=(13.3, 9.8))
    fig.subplots_adjust(left=0.13, right=0.98, bottom=0.19, top=0.87, hspace=0.54, wspace=0.42)
    fig.suptitle('Pike–shiner targeting and capture: transfer across predators',
                 fontsize=17, x=0.53, y=0.975, fontweight='bold')
    fig.text(0.53, 0.935, '13 pikes  •  117 observed attacks  •  4,487 candidate rows  |  Leave one pike out',
             ha='center', color='#454545', fontsize=11)

    ax = axes[0, 0]
    order = ['U', 'C', 'G', 'GC']
    vals = [models[('choice', .01, m)]['equal_pike_log_loss'] for m in order]
    acc = [100 * models[('choice', .01, m)]['equal_pike_top_one_accuracy'] for m in order]
    ax.bar(range(4), vals, color=['#B8B8B8', '#7AB6BD', '#16485F', '#0072B2'], width=.65)
    for i, v in enumerate(vals):
        ax.text(i, v + .075, f'{v:.4f}', ha='center', va='bottom', fontsize=10)
    ax.set_xticks(range(4), [f'{m}\n{a:.2f}% top-one' for m, a in zip(order, acc)])
    ax.set_ylim(0, 4.15)
    ax.set_ylabel('Equal-pike mean log loss (lower is better)')
    ax.set_title('A   Which fish was targeted?', loc='left', pad=16, fontweight='bold')
    ax.grid(axis='y', alpha=.15)
    ax.set_axisbelow(True)

    ax = axes[0, 1]
    order = ['U', 'G', 'GA', 'GAC']
    vals = [models[('capture', .01, m)]['equal_pike_log_loss'] for m in order]
    ax.bar(range(4), vals, color=['#B8B8B8', '#16485F', '#00855A', '#C45520'], width=.65)
    for i, v in enumerate(vals):
        ax.text(i, v + .012, f'{v:.4f}', ha='center', va='bottom', fontsize=10)
    ax.set_xticks(range(4), ['U\nPrevalence', 'G\nGeometry', 'GA\n+ acceleration', 'GAC\n+ configuration'])
    ax.set_ylim(0, .7)
    ax.set_ylabel('Equal-pike mean log loss (lower is better)')
    ax.set_title('B   Was the target captured?', loc='left', pad=16, fontweight='bold')
    ax.grid(axis='y', alpha=.15)
    ax.set_axisbelow(True)

    ax = axes[1, 0]
    yvals = [2, 1, 0]
    for y, key, color in zip(yvals, CONTRASTS, COLORS):
        c = contrasts[key + (.01,)]
        gains = np.array([r['gain'] for r in c['per_pike']])
        ax.scatter(gains, y + np.linspace(-.17, .17, len(gains)),
                   color=color, s=23, alpha=.4, edgecolors='none', zorder=2)
        low, high = c['descriptive_bootstrap_95_percentile']
        mean = c['equal_pike_mean_gain']
        ax.errorbar(mean, y, xerr=[[mean - low], [high - mean]], fmt='D',
                    color=color, markersize=7, capsize=4, lw=2.2, zorder=4)
        ax.text(.225, y, f"{c['positive_pikes']}/13\npositive", ha='right', va='center',
                color=color, fontsize=9)
    ax.set_yticks(yvals, LABELS)
    ax.set_ylim(-.5, 2.5)
    ax.set_xlim(-.29, .235)
    ax.axvline(0, color='#444444', lw=.8, ls='--', zorder=1)
    ax.set_xlabel('Log-loss gain from adding the feature block\nPositive values favor the added block')
    ax.set_title('C   All 13 predator gains at λ = 0.01', loc='left', pad=16, fontweight='bold')
    ax.grid(axis='x', alpha=.15)
    ax.legend(handles=[Line2D([0], [0], marker='o', color='none', markerfacecolor='#777777',
                              alpha=.5, label='One held-out pike', markersize=5),
                       Line2D([0], [0], marker='D', color='#444444',
                              label='Mean and descriptive interval', markersize=5)],
              loc='upper center', bbox_to_anchor=(.51, -.30), ncol=1, frameon=False, fontsize=9)

    ax = axes[1, 1]
    penalties = [.001, .01, .1]
    markers = ['^', 'o', 's']
    offsets = [.20, 0, -.20]
    for y, key, color in zip(yvals, CONTRASTS, COLORS):
        for penalty, marker, offset in zip(penalties, markers, offsets):
            c = contrasts[key + (penalty,)]
            mean = c['equal_pike_mean_gain']
            low, high = c['descriptive_bootstrap_95_percentile']
            ax.errorbar(mean, y + offset, xerr=[[mean - low], [high - mean]], fmt=marker,
                        color=color, capsize=3, lw=1.5, markersize=6,
                        markerfacecolor=color if penalty == .01 else 'white')
    ax.set_yticks(yvals, LABELS)
    ax.set_ylim(-.5, 2.5)
    ax.set_xlim(-.087, .094)
    ax.axvline(0, color='#444444', lw=.8, ls='--')
    ax.set_xlabel('Equal-pike mean log-loss gain\nDescriptive 95% bootstrap intervals')
    ax.set_title('D   All prespecified penalties', loc='left', pad=16, fontweight='bold')
    ax.grid(axis='x', alpha=.15)
    ax.legend(handles=[Line2D([0], [0], marker=marker, color='#555555', lw=1,
                              markerfacecolor='#555555' if penalty == .01 else 'white',
                              label=f'λ = {penalty:g}' + (' (primary)' if penalty == .01 else ''))
                       for penalty, marker in zip(penalties, markers)],
              loc='upper center', bbox_to_anchor=(.5, -.30), ncol=3, frameon=False,
              fontsize=9, handlelength=1.2, columnspacing=1.2)
    fig.text(.53, .025, 'G: predator-relative geometry (choice also includes distance rank); '
             'C: three school-configuration descriptors; A: pre-strike acceleration.\n'
             'Retrospective attack-aligned reanalysis. Intervals describe saved CV predictions, not population confidence intervals.',
             ha='center', va='bottom', fontsize=9, color='#454545')
    for extension in ['png', 'pdf', 'svg']:
        options = {'dpi': 180} if extension == 'png' else {}
        fig.savefig(directory / f'pike_v25_overview.{extension}',
                    facecolor='white', bbox_inches='tight', **options)
    plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    render(p.parse_args().directory)
