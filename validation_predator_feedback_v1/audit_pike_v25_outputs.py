#!/usr/bin/env python3
"""Audit committed v25 predictions and receipts without refitting any model."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def need(ok, message):
    if not bool(ok):
        raise AssertionError(message)


def close(observed, expected, context, atol=2e-10):
    need(np.allclose(observed, expected, rtol=2e-10, atol=atol), context)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(directory):
    directory = Path(directory)
    here = Path(__file__).parent
    summary = json.loads((directory / 'pike_v25_summary.json').read_text())
    fits = json.loads((directory / 'pike_v25_fold_fits.json').read_text())
    scores = pd.read_csv(directory / 'pike_v25_attack_scores.csv',
                         dtype={'batch': str, 'trial': str, 'attempt': str, 'pike': str})
    candidates = pd.read_csv(directory / 'pike_v25_candidate_probabilities.csv',
                             dtype={'batch': str, 'trial': str, 'attempt': str, 'pike': str})
    saved_pikes = pd.read_csv(directory / 'pike_v25_pike_scores.csv', dtype={'pike': str})
    for item in summary['output_files']:
        p = directory / item['file']
        need(p.stat().st_size == item['bytes'], f"Size mismatch: {p.name}")
        need(digest(p) == item['sha256'], f"Hash mismatch: {p.name}")
    for filename, field in [('pike_v25.py', 'analysis_code_sha256'),
                            ('PIKE_V25_FREEZE.md', 'frozen_protocol_sha256'),
                            ('PIKE_V25_EXECUTION_SETTINGS.md', 'execution_settings_sha256')]:
        need(digest(here / filename) == summary[field], f'Code/contract mismatch: {filename}')
    need(digest(here / 'pike_source_v24c.zip') == summary['source']['archive_sha256'],
         'Pinned source archive changed')

    attack_key = ['batch', 'trial', 'attempt', 'pike']
    score_key = ['endpoint', 'lambda', 'model'] + attack_key
    need(not scores.duplicated(score_key).any(), 'Duplicated attack score')
    need(len(scores) == 117 * 8 * 3, 'Wrong number of attack score rows')
    need(len(candidates) == 4487 * 4, 'Wrong number of candidate probabilities')
    need(len(saved_pikes) == 13 * 8 * 3, 'Wrong number of pike mean scores')
    need(len(summary['models']) == 8 * 3, 'Wrong number of model summaries')
    need(len(summary['contrasts']) == 3 * 3, 'Wrong number of contrast summaries')
    need(set(scores['lambda']) == {0.001, 0.01, 0.1}, 'Penalties changed')
    need(set(candidates['lambda']) == {0.01}, 'Candidate output is not primary lambda only')
    need(np.isfinite(scores['log_loss']).all(), 'Nonfinite saved attack loss')
    base = scores.query("endpoint == 'capture' and model == 'U' and `lambda` == 0.01")
    need(len(base) == 117 and base['success'].sum() == 83, 'Capture denominator mismatch')
    need(base['n_candidates'].sum() == 4487, 'Complete risk-set sizes do not sum to 4487')
    need((base['n_candidates'] == 41).sum() == 6, '41-candidate sets changed')
    expected_support = set(map(tuple, base[attack_key].to_numpy()))
    pike_order = [str(i) for i in range(1, 14)]
    need(summary['pike_order'] == pike_order, 'Bootstrap pike order must be numeric')
    for _, group in scores.groupby(['endpoint', 'lambda', 'model']):
        need(set(map(tuple, group[attack_key].to_numpy())) == expected_support,
             'Models use different held-out attack supports')

    primary_choice = scores.query("endpoint == 'choice' and `lambda` == 0.01").set_index(
        ['model'] + attack_key)
    for key, group in candidates.groupby(['model'] + attack_key, sort=False):
        need(group['candidate_id'].nunique() == len(group), 'Duplicated candidate')
        need(len(group) == int(group['n_candidates'].iloc[0]), 'Incomplete risk set')
        need(group['is_target'].sum() == 1, 'Candidate set has other than one target')
        probability = group['probability'].to_numpy()
        need(np.isfinite(probability).all() and (probability > 0).all(), 'Invalid probabilities')
        close(probability.sum(), 1.0, 'Candidate probabilities do not sum to one')
        chosen = group.loc[group['is_target'].eq(1)].iloc[0]
        close(-np.log(chosen['probability']), primary_choice.loc[key, 'log_loss'],
              'Target probability does not reproduce attack log loss')
        best = probability == probability.max()
        accuracy = float(best[group['is_target'].to_numpy().astype(bool)][0]) / best.sum()
        close(accuracy, primary_choice.loc[key, 'top_one_accuracy'], 'Choice top-one mismatch')
    capture = scores.loc[scores['endpoint'].eq('capture')]
    cp = capture['capture_probability'].to_numpy()
    cy = capture['success'].to_numpy()
    need(((cp > 0) & (cp < 1)).all(), 'Invalid capture probabilities')
    close(-(cy * np.log(cp) + (1 - cy) * np.log1p(-cp)), capture['log_loss'],
          'Capture probabilities do not reproduce log losses')
    close((cp - cy) ** 2, capture['brier_score'], 'Capture Brier mismatch')

    means = scores.groupby(['endpoint', 'lambda', 'model', 'pike'])[
        ['log_loss', 'top_one_accuracy', 'brier_score']].mean()
    for _, row in saved_pikes.iterrows():
        key = (row['endpoint'], row['lambda'], row['model'], row['pike'])
        for metric in ('log_loss', 'top_one_accuracy', 'brier_score'):
            if pd.notna(row[metric]):
                close(means.loc[key, metric], row[metric], f'Per-pike {metric} mismatch')
    for row in summary['models']:
        key = (row['endpoint'], row['lambda'], row['model'])
        close(means.loc[key, 'log_loss'].mean(), row['equal_pike_log_loss'],
              'Equal-pike mean mismatch')
        group = scores.loc[(scores['endpoint'] == key[0]) & (scores['lambda'] == key[1])
                           & (scores['model'] == key[2])]
        close(group['log_loss'].mean(), row['attack_weighted_log_loss'], 'Attack-weighted mean mismatch')
        for metric in ('top_one_accuracy', 'brier_score'):
            if f'equal_pike_{metric}' in row:
                close(means.loc[key, metric].mean(), row[f'equal_pike_{metric}'], 'Secondary mean mismatch')

    indices = np.random.default_rng(20261206).integers(0, 13, size=(20000, 13))
    need(hashlib.sha256(indices.astype('<i8').tobytes()).hexdigest() ==
         summary['bootstrap']['draw_indices_sha256_little_endian_int64'], 'Bootstrap draws changed')
    for contrast in summary['contrasts']:
        start = (contrast['endpoint'], contrast['lambda'])
        gains = (means.loc[start + (contrast['baseline'],), 'log_loss'].loc[pike_order] -
                 means.loc[start + (contrast['augmented'],), 'log_loss'].loc[pike_order]).to_numpy()
        close(gains.mean(), contrast['equal_pike_mean_gain'], 'Paired mean gain mismatch')
        close(np.quantile(gains[indices].mean(axis=1), [0.025, 0.975]),
              contrast['descriptive_bootstrap_95_percentile'], 'Descriptive interval mismatch')
        need(int((gains > 0).sum()) == contrast['positive_pikes'], 'Positive-pike count mismatch')
        need([r['pike'] for r in contrast['per_pike']] == pike_order, 'Per-pike gain order mismatch')
        close(gains, [r['gain'] for r in contrast['per_pike']], 'Per-pike paired gain mismatch')

    need(len(fits) == 312 and sum(f['fitted'] for f in fits) == 234, 'Wrong fold/fit count')
    fit_keys = {(f['endpoint'], f['lambda'], f['model'], f['heldout_pike']) for f in fits}
    need(len(fit_keys) == len(fits), 'Duplicate fold fit')
    for fit in fits:
        need(fit['heldout_pike'] not in fit['training_pikes'], 'Held-out predator entered training')
        need(set(fit['training_pikes']) == set(pike_order) - {fit['heldout_pike']},
             'Training pikes missing or changed')
        close(list(fit['training_pike_weight_totals'].values()), np.full(12, 1 / 12),
              'Training pikes not weighted equally')
        if fit['fitted']:
            d = fit['convergence']
            need(d['success'] and np.isfinite(d['objective']), 'Nonconverged fit')
            close(max(abs(x) for x in d['gradient']), d['max_abs_gradient'], 'Gradient receipt mismatch')
            need(d['max_abs_gradient'] <= 1e-6, 'Gradient tolerance failed')
            scale = fit['training_RMS'] if fit['endpoint'] == 'choice' else fit['training_SD']
            need(np.isfinite(scale).all() and (np.asarray(scale) > 0).all(), 'Invalid training scaler')
    return {
        'status': 'PASS', 'model_refits': 0, 'candidate_probabilities': len(candidates),
        'attack_score_rows': len(scores), 'pike_score_rows': len(saved_pikes),
        'fold_records': len(fits), 'converged_fitted_models': 234, 'audited_contrasts': 9,
        'bootstrap_resamples': 20000, 'bootstrap_seed': 20261206,
        'summary_sha256': digest(directory / 'pike_v25_summary.json'),
        'audit_code_sha256': digest(Path(__file__)),
        'checks': ['saved-file/source/code/contract hashes', 'identical complete held-out supports',
                   'single-target capture denominator', 'candidate normalization and target log loss',
                   'choice top-one fractional ties', 'capture log loss and Brier score',
                   'pike means and equal-pike versus attack-weighted summaries',
                   'all paired gains and fixed-seed descriptive intervals',
                   'fold identities, equal training-pike weights and convergence'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--write-audit', action='store_true')
    args = parser.parse_args()
    result = audit(args.directory)
    if args.write_audit:
        (args.directory / 'pike_v25_output_audit.json').write_text(
            json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
