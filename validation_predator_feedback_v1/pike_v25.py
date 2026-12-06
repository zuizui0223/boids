#!/usr/bin/env python3
"""Frozen v25 pike-held-out target choice and conditional capture analysis.

This script implements PIKE_V25_FREEZE.md. It never selects features or lambda
using held-out results. Imports and tests do not fit the biological source.
Run explicitly with ``python pike_v25.py --out-dir PATH`` after review.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
from typing import Callable, Sequence
import zipfile

import numpy as np
import pandas as pd
import scipy
from scipy.optimize import minimize
from scipy.special import expit, logsumexp


ARCHIVE_SHA256 = "e8bed6e1c922477c3b41c59a623e84efaae307e44a439cefa925484a7297df54"
CSV_SHA256 = "c4a63140e9b8634ede916bb2ec94f524e90b5ef15fa78b151d2b5225b4107e66"
PRIMARY_LAMBDA = 0.01
LAMBDAS = (PRIMARY_LAMBDA, 0.001, 0.1)
BOOTSTRAP_SEED = 20261206
BOOTSTRAP_RESAMPLES = 20000
OPTIMIZER_OPTIONS = {"maxiter": 10000, "maxls": 50, "gtol": 1e-9, "ftol": 1e-13}
MAX_GRADIENT = 1e-6
KEY = ["batch", "trial", "attempt"]
CHOICE_FEATURES = (
    "log1p_relpike_dis", "distance_rank", "angle_div180", "angle_div180_squared",
    "orientation_div180", "log_distance_x_angle", "LDOD_log", "misalign_div90",
    "relcent_dis_rscale",
)
CAPTURE_FEATURES = (
    "log1p_relpike_dis", "angle_div180", "orientation_div180",
    "log1p_target_maxaccel_bef", "LDOD_log", "misalign_div90", "relcent_dis_rscale",
)
CHOICE_MODELS = {"C": (6, 7, 8), "G": (0, 1, 2, 3, 4, 5), "GC": tuple(range(9))}
CAPTURE_MODELS = {"G": (0, 1, 2), "GA": (0, 1, 2, 3), "GAC": tuple(range(7))}
RAW_FEATURES = [
    "relpike_dis", "relpike_angle_abs", "relpike_orient_abs", "LDOD_log",
    "misalign", "relcent_dis_rscale", "target_maxaccel_bef",
]


@dataclass(frozen=True)
class Attack:
    key: tuple[str, str, str]
    pike: str
    candidate_ids: tuple[str, ...]
    target_index: int
    success: int
    choice: np.ndarray
    capture: np.ndarray

    @property
    def n(self) -> int:
        return len(self.candidate_ids)

    @property
    def target_id(self) -> str:
        return self.candidate_ids[self.target_index]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ordered_pikes(labels: Sequence[str]) -> list[str]:
    """Numeric source order fixes the shared bootstrap index-to-pike mapping."""
    def order(label: str) -> tuple:
        try:
            return (0, int(label), label)
        except ValueError:
            return (1, label, label)  # Explicit fallback for synthetic labels only.
    return sorted(set(str(p) for p in labels), key=order)


def require_finite(values: np.ndarray, context: str) -> None:
    require(bool(np.isfinite(values).all()), f"Nonfinite values: {context}; no rows removed")


def load_source(path: Path) -> tuple[pd.DataFrame, dict]:
    """Verify the pinned archive and all six provider-advertised source files."""
    archive = path.read_bytes()
    archive_hash = sha256(archive)
    require(archive_hash == ARCHIVE_SHA256, "Source archive SHA256 mismatch")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        advertised = json.loads(z.read("advertised_files.json"))
        require(len(advertised) == 6, "Expected exactly six advertised source files")
        require(len({x["filename"] for x in advertised}) == 6, "Duplicate advertised file")
        verified = []
        for entry in advertised:
            name = entry["filename"]
            data = z.read(name)
            details = entry["content_details"]
            digest = sha256(data)
            require(len(data) == details["size"], f"Source byte-count mismatch: {name}")
            require(digest == details["sha256_hash"], f"Source SHA256 mismatch: {name}")
            verified.append({"file": name, "bytes": len(data), "sha256": digest})
        raw = z.read("final_movedat.csv")
        require(sha256(raw) == CSV_SHA256, "Main CSV SHA256 mismatch")
        frame = pd.read_csv(io.BytesIO(raw), dtype={x: str for x in KEY + ["id", "pike"]})
    return frame, {
        "dataset_doi": "10.17632/bszk9ztryp.1", "license": "CC BY 4.0",
        "paper_doi": "10.7554/eLife.76344", "archive_sha256": archive_hash,
        "archive_bytes": len(archive), "main_csv_sha256": CSV_SHA256,
        "verified_source_files": verified,
    }


def construct_attacks(frame: pd.DataFrame, *, strict_source_counts: bool = True) -> tuple[list[Attack], dict]:
    """Admit publisher-defined main-school risk sets without fitting outcomes."""
    required = set(KEY + ["id", "pike", "preyfocused", "target", "success"] + RAW_FEATURES)
    require(required.issubset(frame.columns), f"Missing source columns: {sorted(required - set(frame.columns))}")
    require(not frame[KEY + ["id", "pike"]].isna().any().any(), "Missing source identifier")
    require(not frame.duplicated(KEY + ["id"]).any(), "Duplicate (batch, trial, attempt, id) row")
    require(set(frame["preyfocused"].unique()).issubset({0, 1}), "Unexpected preyfocused label")
    prey = frame.loc[~frame["id"].isin(["PIKE", "cnt"])].copy()
    require(set(prey["target"].unique()).issubset({0, 1}), "Missing/nonbinary prey target label")
    require(set(prey["success"].unique()).issubset({0, 1}), "Missing/nonbinary prey capture label")
    full_groups = list(prey.groupby(KEY, sort=True, dropna=False))
    for key, group in full_groups:
        require(group["target"].sum() == 1, f"Full source has other than one target: {key}")
        require(group["pike"].nunique() == 1, f"Mixed predator identities in attack: {key}")
        require(group["success"].nunique() == 1, f"Inconsistent repeated capture outcome: {key}")
    require(not frame.loc[frame["preyfocused"].eq(1), "id"].isin(["PIKE", "cnt"]).any(),
            "Nonprey row marked preyfocused")
    admitted = prey.loc[prey["preyfocused"].eq(1)].copy()
    require(len(admitted) > 0, "No admitted candidates")
    raw = admitted[RAW_FEATURES].to_numpy(dtype=float)
    require_finite(raw, "all frozen raw features in admitted candidates")
    require((admitted["relpike_dis"] >= 0).all(), "Negative predator distance")
    require((admitted["target_maxaccel_bef"] >= 0).all(), "Negative pre-strike acceleration")
    attacks = []
    for key, group in admitted.groupby(KEY, sort=True, dropna=False):
        group = group.sort_values("id", kind="stable")
        n = len(group)
        require(n > 1, f"Risk set needs multiple alternatives: {key}")
        require(group["target"].sum() == 1, f"Admitted risk set has other than one target: {key}")
        require(group["pike"].nunique() == 1, f"Mixed admitted pikes: {key}")
        require(group["success"].nunique() == 1, f"Mixed admitted capture labels: {key}")
        require(group["target_maxaccel_bef"].nunique() == 1,
                f"Target acceleration summary differs across candidates: {key}")
        d = np.log1p(group["relpike_dis"].to_numpy(float))
        a = group["relpike_angle_abs"].to_numpy(float) / 180.0
        o = group["relpike_orient_abs"].to_numpy(float) / 180.0
        r = (group["relpike_dis"].rank(method="average").to_numpy(float) - 1.0) / (n - 1.0)
        c = np.column_stack((group["LDOD_log"], group["misalign"] / 90.0, group["relcent_dis_rscale"]))
        # All nonlinear raw terms are constructed BEFORE within-risk-set centring.
        choice = np.column_stack((d, r, a, a * a, o, d * a, c))
        target = int(np.flatnonzero(group["target"].to_numpy() == 1)[0])
        capture = np.r_[d[target], a[target], o[target],
                        np.log1p(float(group["target_maxaccel_bef"].iloc[target])), c[target]]
        require_finite(choice, f"constructed choice terms {key}")
        require_finite(capture, f"constructed capture terms {key}")
        attacks.append(Attack(tuple(str(x) for x in key), str(group["pike"].iloc[0]),
                              tuple(group["id"].astype(str)), target,
                              int(group["success"].iloc[target]), choice, capture))
    stats = {
        "source_rows": len(frame), "PIKE_rows": int(frame["id"].eq("PIKE").sum()),
        "cnt_rows": int(frame["id"].eq("cnt").sum()), "full_attacks": len(full_groups),
        "full_trials": len(prey[["batch", "trial"]].drop_duplicates()),
        "full_pikes": int(prey["pike"].nunique()),
        "full_target_captures": int(prey.loc[prey["target"].eq(1), "success"].sum()),
        "candidate_rows": len(admitted), "attacks": len(attacks),
        "trials": len(admitted[["batch", "trial"]].drop_duplicates()),
        "pikes": int(admitted["pike"].nunique()),
        "captures": sum(a.success for a in attacks),
        "escapes": sum(1 - a.success for a in attacks),
        "minimum_risk_set": min(a.n for a in attacks), "maximum_risk_set": max(a.n for a in attacks),
        "risk_sets_with_41_candidates": sum(a.n == 41 for a in attacks),
        "excluded_attacks": len(full_groups) - len(attacks),
        "per_pike": [{"pike": p, "attacks": sum(a.pike == p for a in attacks),
                      "captures": sum(a.success for a in attacks if a.pike == p)}
                     for p in ordered_pikes([a.pike for a in attacks])],
    }
    if strict_source_counts:
        expected = {"source_rows": 5201, "PIKE_rows": 125, "cnt_rows": 125,
                    "full_attacks": 125, "full_trials": 68, "full_pikes": 13,
                    "full_target_captures": 88, "candidate_rows": 4487, "attacks": 117,
                    "trials": 67, "pikes": 13, "captures": 83, "escapes": 34,
                    "minimum_risk_set": 16, "maximum_risk_set": 41,
                    "risk_sets_with_41_candidates": 6, "excluded_attacks": 8}
        for key, value in expected.items():
            require(stats[key] == value, f"Frozen denominator mismatch: {key}={stats[key]}, expected {value}")
    return attacks, stats


def pike_weights(pikes: Sequence[str]) -> np.ndarray:
    labels = np.asarray(pikes, dtype=str)
    unique, counts = np.unique(labels, return_counts=True)
    require(len(unique) > 0, "Cannot weight zero pikes")
    lookup = dict(zip(unique, counts))
    weights = np.array([1.0 / (len(unique) * lookup[p]) for p in labels])
    require(np.isclose(weights.sum(), 1.0, rtol=0, atol=1e-14), "Training weights do not sum to one")
    return weights


def center_choice(x: np.ndarray) -> np.ndarray:
    require_finite(x, "choice centring input")
    centered = x - x.mean(axis=0)
    # Constant columns must not acquire tiny artificial variation from rounding.
    centered[:, np.ptp(x, axis=0) == 0] = 0.0
    return centered


def choice_scale(centered: Sequence[np.ndarray], weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Training-only RMS: equal candidate mass within each weighted attack."""
    require(len(centered) == len(weights), "Choice scaler dimensions do not match")
    variance = sum(w * np.mean(x * x, axis=0) for w, x in zip(weights, centered))
    zero = variance == 0
    scale = np.sqrt(variance)
    scale[zero] = 1.0
    require_finite(scale, "choice training RMS")
    require((scale > 0).all(), "Nonpositive choice scale")
    return scale, zero


def capture_scale(x: np.ndarray, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    require_finite(x, "capture scaler training input")
    mean = np.sum(weights[:, None] * x, axis=0)
    zero = np.ptp(x, axis=0) == 0
    mean[zero] = x[0, zero]
    scale = np.sqrt(np.sum(weights[:, None] * (x - mean) ** 2, axis=0))
    zero |= scale == 0
    scale[zero] = 1.0
    require_finite(scale, "capture training SD")
    require((scale > 0).all(), "Nonpositive capture scale")
    return mean, scale, zero


def pack_choice(matrices: Sequence[np.ndarray], targets: Sequence[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    sizes = np.array([len(x) for x in matrices], dtype=int)
    starts = np.r_[0, np.cumsum(sizes)[:-1]]
    target_rows = starts + np.asarray(targets, dtype=int)
    return np.concatenate(matrices, axis=0), starts, target_rows


def choice_objective(beta: np.ndarray, x: np.ndarray, starts: np.ndarray, targets: np.ndarray,
                     attack_weights: np.ndarray, lam: float) -> tuple[float, np.ndarray]:
    eta = x @ beta
    sizes = np.diff(np.r_[starts, len(x)])
    groups = np.repeat(np.arange(len(starts)), sizes)
    maxima = np.maximum.reduceat(eta, starts)
    exponentials = np.exp(eta - maxima[groups])
    denominators = np.add.reduceat(exponentials, starts)
    probabilities = exponentials / denominators[groups]
    losses = maxima + np.log(denominators) - eta[targets]
    value = attack_weights @ losses + 0.5 * lam * (beta @ beta)
    gradient = (x.T @ (probabilities * attack_weights[groups])
                - x[targets].T @ attack_weights + lam * beta)
    return float(value), gradient


def capture_objective(theta: np.ndarray, x: np.ndarray, y: np.ndarray,
                      weights: np.ndarray, lam: float) -> tuple[float, np.ndarray]:
    eta = theta[0] + x @ theta[1:]
    value = weights @ (np.logaddexp(0.0, eta) - y * eta) + 0.5 * lam * (theta[1:] @ theta[1:])
    residual = weights * (expit(eta) - y)
    gradient = np.r_[residual.sum(), x.T @ residual + lam * theta[1:]]
    return float(value), gradient


def fit_checked(objective: Callable, dimensions: int) -> tuple[np.ndarray, dict]:
    result = minimize(objective, np.zeros(dimensions), jac=True, method="L-BFGS-B", options=OPTIMIZER_OPTIONS)
    value, gradient = objective(result.x)
    require_finite(result.x, "fitted coefficients")
    require_finite(gradient, "final analytic gradient")
    require(np.isfinite(value), "Nonfinite final objective")
    diagnostic = {"success": bool(result.success), "status": int(result.status),
                  "message": str(result.message), "iterations": int(result.nit),
                  "function_evaluations": int(result.nfev), "objective": value,
                  "gradient": gradient.tolist(), "max_abs_gradient": float(np.max(np.abs(gradient)))}
    if not result.success or diagnostic["max_abs_gradient"] > MAX_GRADIENT:
        raise RuntimeError("Frozen convergence gate failed; do not report partial scores: " + json.dumps(diagnostic))
    return result.x, diagnostic


def choice_prediction(x: np.ndarray, beta: np.ndarray, target: int) -> tuple[float, float, np.ndarray]:
    eta = x @ beta
    logp = eta - logsumexp(eta)
    ties = eta == eta.max()
    accuracy = float(ties[target]) / int(ties.sum())
    return float(-logp[target]), accuracy, np.exp(logp)


def attack_metadata(attack: Attack) -> dict:
    return {"batch": attack.key[0], "trial": attack.key[1], "attempt": attack.key[2],
            "pike": attack.pike, "n_candidates": attack.n, "target_id": attack.target_id,
            "success": attack.success}


def cross_validate(attacks: Sequence[Attack], *, lambdas: Sequence[float] = LAMBDAS) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    """Fit every prespecified model, withholding every trial of one pike."""
    pikes = ordered_pikes([a.pike for a in attacks])
    require(len(pikes) >= 3, "Need at least three pikes to form nonempty training folds")
    rows, candidates, fits = [], [], []
    for lam in lambdas:
        require(lam > 0, "Ridge lambda must be positive")
        for heldout in pikes:
            train = [a for a in attacks if a.pike != heldout]
            test = [a for a in attacks if a.pike == heldout]
            weights = pike_weights([a.pike for a in train])
            train_pikes = ordered_pikes([a.pike for a in train])
            require(heldout not in train_pikes, "Predator leakage")
            common = {"lambda": float(lam), "heldout_pike": heldout,
                      "training_pikes": train_pikes, "training_attacks": len(train),
                      "heldout_attacks": len(test),
                      "training_pike_weight_totals": {
                          p: float(sum(w for w, a in zip(weights, train) if a.pike == p)) for p in train_pikes}}
            for model in ("U", "C", "G", "GC"):
                if model == "U":
                    fit = {**common, "endpoint": "choice", "model": model,
                           "fitted": False, "rule": "1/n complete risk-set alternatives"}
                    indices, scale, beta = (), np.ones(0), np.zeros(0)
                else:
                    indices = CHOICE_MODELS[model]
                    centered = [center_choice(a.choice[:, indices]) for a in train]
                    scale, zero = choice_scale(centered, weights)
                    x, starts, targets = pack_choice([c / scale for c in centered], [a.target_index for a in train])
                    beta, diagnostic = fit_checked(
                        lambda b: choice_objective(b, x, starts, targets, weights, lam), len(indices))
                    fit = {**common, "endpoint": "choice", "model": model, "fitted": True,
                           "features": [CHOICE_FEATURES[i] for i in indices],
                           "centering": "within each complete risk set, independent of target labels",
                           "training_RMS": scale.tolist(), "zero_variance": zero.tolist(),
                           "coefficients_scaled": beta.tolist(), "coefficients_raw_terms": (beta / scale).tolist(),
                           "convergence": diagnostic}
                fits.append(fit)
                for attack in test:
                    if model == "U":
                        loss, accuracy = float(np.log(attack.n)), 1.0 / attack.n
                        probabilities = np.full(attack.n, 1.0 / attack.n)
                    else:
                        test_x = center_choice(attack.choice[:, indices]) / scale
                        loss, accuracy, probabilities = choice_prediction(test_x, beta, attack.target_index)
                    require_finite(probabilities, "held-out candidate probabilities")
                    require(np.isclose(probabilities.sum(), 1.0, atol=1e-12), "Candidate probabilities do not sum to one")
                    rows.append({**attack_metadata(attack), "endpoint": "choice", "lambda": float(lam),
                                 "model": model, "log_loss": loss, "top_one_accuracy": accuracy,
                                 "brier_score": np.nan, "capture_probability": np.nan})
                    if lam == PRIMARY_LAMBDA:
                        for j, probability in enumerate(probabilities):
                            candidates.append({**attack_metadata(attack), "lambda": float(lam), "model": model,
                                               "candidate_id": attack.candidate_ids[j],
                                               "is_target": int(j == attack.target_index),
                                               "probability": float(probability)})
            y = np.array([a.success for a in train], dtype=float)
            prevalence = float(weights @ y)
            require(0 < prevalence < 1, "Training capture prevalence must be strictly between zero and one")
            for model in ("U", "G", "GA", "GAC"):
                if model == "U":
                    fit = {**common, "endpoint": "capture", "model": model, "fitted": False,
                           "training_pike_weighted_prevalence": prevalence}
                    indices, mean, scale, theta = (), np.zeros(0), np.ones(0), np.zeros(1)
                else:
                    indices = CAPTURE_MODELS[model]
                    raw = np.vstack([a.capture[list(indices)] for a in train])
                    mean, scale, zero = capture_scale(raw, weights)
                    x = (raw - mean) / scale
                    theta, diagnostic = fit_checked(
                        lambda b: capture_objective(b, x, y, weights, lam), 1 + len(indices))
                    fit = {**common, "endpoint": "capture", "model": model, "fitted": True,
                           "features": [CAPTURE_FEATURES[i] for i in indices],
                           "training_mean": mean.tolist(), "training_SD": scale.tolist(),
                           "zero_variance": zero.tolist(), "intercept_scaled": float(theta[0]),
                           "coefficients_scaled": theta[1:].tolist(),
                           "intercept_raw_terms": float(theta[0] - np.sum(theta[1:] * mean / scale)),
                           "coefficients_raw_terms": (theta[1:] / scale).tolist(),
                           "convergence": diagnostic}
                fits.append(fit)
                for attack in test:
                    if model == "U":
                        probability = prevalence
                        loss = float(-np.log(prevalence if attack.success else 1.0 - prevalence))
                    else:
                        test_x = (attack.capture[list(indices)] - mean) / scale
                        eta = float(theta[0] + test_x @ theta[1:])
                        probability = float(expit(eta))
                        loss = float(np.logaddexp(0.0, eta) - attack.success * eta)
                    rows.append({**attack_metadata(attack), "endpoint": "capture", "lambda": float(lam),
                                 "model": model, "log_loss": loss, "top_one_accuracy": np.nan,
                                 "brier_score": (probability - attack.success) ** 2,
                                 "capture_probability": probability})
    scores = pd.DataFrame(rows)
    require_finite(scores["log_loss"].to_numpy(), "every held-out attack loss")
    return scores, pd.DataFrame(candidates), fits


def summarize(scores: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    metrics = ["log_loss", "top_one_accuracy", "brier_score"]
    pike_scores = scores.groupby(["endpoint", "lambda", "model", "pike"], sort=True)[metrics].mean().reset_index()
    pikes = ordered_pikes(scores["pike"].unique())
    pike_scores["_numeric_order"] = pike_scores["pike"].map({p: i for i, p in enumerate(pikes)})
    pike_scores = pike_scores.sort_values(["endpoint", "lambda", "model", "_numeric_order"]).drop(columns="_numeric_order").reset_index(drop=True)
    bootstrap_draws = np.random.default_rng(BOOTSTRAP_SEED).integers(
        0, len(pikes), size=(BOOTSTRAP_RESAMPLES, len(pikes)))
    report = {
        "status": "COMPLETED_FROZEN_PREDICTIVE_REANALYSIS",
        "primary_lambda": PRIMARY_LAMBDA, "fixed_lambdas": list(LAMBDAS),
        "estimator": "equal pikes, equal held-out attacks within pike",
        "loss_unit": "natural-log units per attack",
        "pike_order": pikes,
        "bootstrap": {"seed": BOOTSTRAP_SEED, "resamples": BOOTSTRAP_RESAMPLES,
                      "unit": "held-out pike mean loss", "same_draws_across_contrasts_and_lambdas": True,
                      "draw_indices_sha256_little_endian_int64": sha256(bootstrap_draws.astype("<i8").tobytes()),
                      "interval": "2.5 and 97.5 percentiles of resampled equal-pike mean gain",
                      "interpretation": "descriptive stability conditional on fitted CV predictions; not a formal population confidence interval"},
        "models": [], "contrasts": [],
    }
    for (endpoint, lam, model), group in scores.groupby(["endpoint", "lambda", "model"], sort=True):
        pg = pike_scores.loc[(pike_scores["endpoint"] == endpoint) & (pike_scores["lambda"] == lam)
                             & (pike_scores["model"] == model)]
        row = {"endpoint": endpoint, "lambda": float(lam), "model": model,
               "equal_pike_log_loss": float(pg["log_loss"].mean()),
               "attack_weighted_log_loss": float(group["log_loss"].mean()),
               "attacks": len(group), "pikes": len(pg)}
        for metric in ("top_one_accuracy", "brier_score"):
            if group[metric].notna().all():
                row[f"equal_pike_{metric}"] = float(pg[metric].mean())
                row[f"attack_weighted_{metric}"] = float(group[metric].mean())
        report["models"].append(row)
    for endpoint, baseline, augmented, label in (
        ("choice", "G", "GC", "additional configuration in target choice"),
        ("capture", "G", "GA", "pre-strike acceleration in conditional capture"),
        ("capture", "GA", "GAC", "additional configuration in conditional capture"),
    ):
        for lam in LAMBDAS:
            pg = pike_scores.loc[(pike_scores["endpoint"] == endpoint) & (pike_scores["lambda"] == lam)]
            if pg.empty:
                continue
            pivot = pg.pivot(index="pike", columns="model", values="log_loss").loc[pikes]
            gain = (pivot[baseline] - pivot[augmented]).to_numpy(float)
            require_finite(gain, "paired pike gains")
            boot = gain[bootstrap_draws].mean(axis=1)
            low, high = np.quantile(boot, [0.025, 0.975])
            report["contrasts"].append({
                "endpoint": endpoint, "lambda": float(lam), "baseline": baseline,
                "augmented": augmented, "label": label,
                "primary": endpoint == "choice" and lam == PRIMARY_LAMBDA,
                "gain_definition": f"{baseline} log loss minus {augmented} log loss; positive favours augmented model",
                "equal_pike_mean_gain": float(gain.mean()),
                "descriptive_bootstrap_95_percentile": [float(low), float(high)],
                "positive_pikes": int((gain > 0).sum()), "zero_gain_pikes": int((gain == 0).sum()),
                "pikes": len(pikes),
                "per_pike": [{"pike": p, "gain": float(g)} for p, g in zip(pikes, gain)],
            })
    return report, pike_scores


def write_json(path: Path, value: dict | list) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def run(source: Path, out_dir: Path) -> dict:
    # Refuse to replace an existing successful receipt, avoiding silent reruns.
    require(not (out_dir / "pike_v25_summary.json").exists(), "Output already contains a completed summary; choose a new directory only for an explicitly justified replay")
    frame, provenance = load_source(source)
    attacks, source_stats = construct_attacks(frame)
    scores, candidates, fits = cross_validate(attacks)
    summary, pike_scores = summarize(scores)
    summary["source"] = provenance
    summary["source_denominators"] = source_stats
    summary["optimizer"] = {"method": "L-BFGS-B", "initial_coefficients": "all zero",
                            "analytic_gradient": True, "options": OPTIMIZER_OPTIONS,
                            "maximum_permitted_absolute_gradient": MAX_GRADIENT,
                            "fitted_model_count": sum(f["fitted"] for f in fits),
                            "largest_observed_absolute_gradient": max(f["convergence"]["max_abs_gradient"] for f in fits if f["fitted"])}
    summary["software"] = {"python": platform.python_version(), "numpy": np.__version__,
                           "scipy": scipy.__version__, "pandas": pd.__version__}
    summary["interpretation_limits"] = [
        "Published hypothesis-informed feature block; not independent confirmation of feature selection.",
        "Conditioned on observed main-school attacks, then on selected targets for capture.",
        "Retrospective attack-aligned discrimination; coordinate filter causality incompletely documented.",
        "Thirteen predators in one shallow-arena system; pike holdout does not establish independent reused prey.",
        "Distance rank in G already includes competing prey; added C does not test all collective effects.",
        "No causal alignment/spacing intervention, attack hazard, overall mortality, group-size dilution or macroecological abundance effect.",
        "Six complete supplied risk sets have 41 candidates despite nominal initial group size 40.",
        "README field/unit typo for target_maxaccel_bef is unresolved; exact frozen field and transform retained.",
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    # Write the final summary last so its presence denotes complete output writing.
    scores.to_csv(out_dir / "pike_v25_attack_scores.csv", index=False, float_format="%.17g")
    candidates.to_csv(out_dir / "pike_v25_candidate_probabilities.csv", index=False, float_format="%.17g")
    pike_scores.to_csv(out_dir / "pike_v25_pike_scores.csv", index=False, float_format="%.17g")
    write_json(out_dir / "pike_v25_fold_fits.json", fits)
    write_json(out_dir / "pike_v25_source_audit.json", {**provenance, "denominators": source_stats})
    summary["output_files"] = [
        {"file": p.name, "bytes": p.stat().st_size, "sha256": sha256(p.read_bytes())}
        for p in sorted(out_dir.glob("pike_v25_*")) if p.is_file()
    ]
    summary["analysis_code_sha256"] = sha256(Path(__file__).read_bytes())
    contract = Path(__file__).with_name("PIKE_V25_FREEZE.md")
    summary["frozen_protocol_sha256"] = sha256(contract.read_bytes())
    settings = Path(__file__).with_name("PIKE_V25_EXECUTION_SETTINGS.md")
    summary["execution_settings_sha256"] = sha256(settings.read_bytes())
    write_json(out_dir / "pike_v25_summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).with_name("pike_source_v24c.zip"))
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--admission-only", action="store_true", help="Verify hashes and denominators without any model fit or write")
    args = parser.parse_args()
    if args.admission_only:
        frame, provenance = load_source(args.source)
        _, audit = construct_attacks(frame)
        print(json.dumps({"status": "ADMISSION_ONLY_NO_MODEL_FIT", "source": provenance, "denominators": audit}, indent=2))
        return
    summary = run(args.source, args.out_dir)
    print(json.dumps({"status": summary["status"], "contrasts": summary["contrasts"],
                      "optimizer": summary["optimizer"]}, indent=2))


if __name__ == "__main__":
    main()
