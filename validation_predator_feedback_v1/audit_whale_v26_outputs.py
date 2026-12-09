#!/usr/bin/env python3
"""Independently audit saved v26 outputs without fitting or importing fit code.

Reconstructs every probability, score, scaler, objective and gradient directly
from the pinned original worksheet and the saved coefficient records. No model
optimization, p-value, confidence interval or resampling is performed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
from scipy.special import expit


HERE = Path(__file__).resolve().parent
SOURCE_HASH = "4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f"
WHALES = ["WhB13", "WhB14", "WhC14", "WhE14"]
COUNTS = {"WhB13": 127, "WhB14": 187, "WhC14": 252, "WhE14": 12}
POSITIVES = {"WhB13": 17, "WhB14": 93, "WhC14": 137, "WhE14": 4}
LAMBDAS = (0.001, 0.01, 0.1)
MODELS = {"U": (), "D": (0,), "P": (1,), "DP": (0, 1)}
FEATURES = ["log1p_maximum_depth_m", "log1p_maximum_IPD"]
HEADERS = ["Number of lunge per dive", "Maximum dive depth (m)", "Maximum IPD",
           "Feeding duration (sec.)", " Presence (y) or Absence (n) of other animals", "Whale ID"]


def require(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close(actual, expected, name: str, *, atol: float = 3e-10) -> None:
    a, b = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    require(a.shape == b.shape, f"{name}: shapes {a.shape} != {b.shape}")
    require(np.isfinite(a).all() and np.isfinite(b).all(), f"{name}: nonfinite value")
    require(np.allclose(a, b, rtol=3e-10, atol=atol), f"{name}: saved values differ from reconstruction")


def no_inferential_results(tree) -> None:
    forbidden = {"p_value", "pvalue", "p-value", "confidence_interval", "ci95",
                 "bootstrap", "descriptive_bootstrap_95_percentile"}
    if isinstance(tree, dict):
        require(not (set(tree) & forbidden), "Unexpected inferential result in v26 summary")
        for v in tree.values():
            no_inferential_results(v)
    elif isinstance(tree, list):
        for v in tree:
            no_inferential_results(v)


def read_original() -> pd.DataFrame:
    source = HERE / "whale_v26_source" / "akiyama2019_s003.xlsx"
    require(source.stat().st_size == 29832, "Original XLSX byte count changed")
    require(digest(source) == SOURCE_HASH, "Original XLSX SHA256 changed")
    book = openpyxl.load_workbook(source, read_only=True, data_only=True)
    sheet = book["Table3"]
    header = [c.value for c in next(sheet.iter_rows(min_row=3, max_row=3, max_col=6))]
    require(header == HEADERS, "Original worksheet headers changed")
    records = []
    for cells in sheet.iter_rows(min_row=4, max_col=6):
        values = [c.value for c in cells]
        if all(v is None for v in values):
            continue
        lunges, depth, ipd, _, _, whale = values
        require(all(v is not None for v in (lunges, depth, ipd, whale)), "Incomplete source record")
        require(float(lunges).is_integer() and lunges >= 0, "Invalid lunge count")
        require(depth > 0 and ipd >= 0, "Invalid source covariate")
        records.append({"source_row": cells[0].row, "whale_id": whale,
                        "lunge_count": int(lunges), "feeding": int(lunges > 0),
                        "maximum_depth_m": float(depth), "maximum_IPD": float(ipd)})
    book.close()
    frame = pd.DataFrame(records).set_index("source_row", drop=False).sort_index()
    require(len(frame) == 578 and frame.index.is_unique, "Original row coverage changed")
    require(frame.groupby("whale_id").size().to_dict() == COUNTS, "Whale source counts changed")
    require(frame.groupby("whale_id")["feeding"].sum().to_dict() == POSITIVES, "Whale outcome counts changed")
    close(frame["maximum_depth_m"].agg(["min", "max"]), [3.75, 35.0], "Source depth limits")
    close(frame["maximum_IPD"].agg(["min", "max"]), [0.0, 2.88364], "Source IPD limits")
    return frame


def audit(results: Path) -> dict:
    summary_path = results / "whale_v26_summary.json"
    summary = json.loads(summary_path.read_text())
    fits = json.loads((results / "whale_v26_fold_fits.json").read_text())
    source_admission = json.loads((results / "whale_v26_source_admission.json").read_text())
    predictions = pd.read_csv(results / "whale_v26_dive_predictions.csv", float_precision="round_trip")
    whale_scores = pd.read_csv(results / "whale_v26_whale_scores.csv", float_precision="round_trip")
    original = read_original()
    no_inferential_results(summary)
    require(summary["primary_lambda"] == 0.01 and set(summary["fixed_lambdas"]) == set(LAMBDAS), "Wrong reported penalty specification")
    require(summary["whale_order"] == WHALES, "Wrong reported whale order")
    require(summary["source"] == source_admission["source"], "Source metadata differs between receipts")
    require(summary["source_admission"] == source_admission["admission"], "Admission metadata differs between receipts")
    require(summary["source"]["sha256"] == SOURCE_HASH and summary["source"]["bytes"] == 29832, "Summary source hash or size mismatch")
    admission = summary["source_admission"]
    require(admission["dives"] == 578 and admission["whales"] == 4, "Wrong source denominator metadata")
    require(admission["feeding_dives"] == 251 and admission["zero_lunge_dives"] == 327, "Wrong source outcome counts")
    require(admission["source_rows_preserved"] == original["source_row"].tolist(), "Source admission row coverage mismatch")
    require(admission["deduplication_performed"] is False and admission["physical_row_is_temporal_predictor"] is False, "Source keys misused")
    for key, filename in (("analysis_code_sha256", "whale_v26.py"),
                          ("protocol_sha256", "WHALE_V26_FREEZE.md"),
                          ("logistic_helper_sha256", "pike_v25.py")):
        require(summary[key] == digest(HERE / filename), f"Hash mismatch: {filename}")
    manifest = {r["file"]: r for r in summary["output_files"]}
    for name in ("whale_v26_dive_predictions.csv", "whale_v26_whale_scores.csv",
                 "whale_v26_fold_fits.json", "whale_v26_source_admission.json"):
        require(name in manifest, f"Output missing from hash manifest: {name}")
        require(manifest[name]["sha256"] == digest(results / name), f"Output hash mismatch: {name}")
        require(manifest[name]["bytes"] == (results / name).stat().st_size, f"Output size mismatch: {name}")
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        require(str(summary["thread_environment"][name]) == "1", f"Unfrozen fitting thread setting: {name}")
    optimizer = summary["optimizer"]
    require(optimizer["method"] == "L-BFGS-B", "Wrong optimization method")
    require(optimizer["initial_coefficients"] == "all zero", "Wrong optimization initialization")
    require(optimizer["analytic_gradient"] is True, "Analytic gradients not recorded")
    require(optimizer["options"] == {"maxiter": 10000, "maxls": 50, "gtol": 1e-9, "ftol": 1e-13}, "Optimization settings changed")
    close(optimizer["maximum_permitted_absolute_gradient"], 1e-6, "Frozen gradient threshold", atol=0)

    require(len(predictions) == 578 * 4 * 3, "Incorrect number of saved dive/model records")
    require(not predictions.duplicated(["lambda", "model", "source_row"]).any(), "Duplicate saved prediction key")
    require(set(predictions["lambda"]) == set(LAMBDAS), "Wrong penalty support")
    require(set(predictions["model"]) == set(MODELS), "Wrong model support")
    require(len(fits) == 48, "Expected 48 fold/model records including U")
    fit_keys = [(float(f["lambda"]), f["model"], f["heldout_whale"]) for f in fits]
    require(len(set(fit_keys)) == 48, "Duplicate or missing fold/model records")
    require(set(fit_keys) == {(lam, m, w) for lam in LAMBDAS for m in MODELS for w in WHALES}, "Wrong fold support")
    require(len(whale_scores) == 48, "Expected 48 per-whale/model score records")
    require(not whale_scores.duplicated(["lambda", "model", "whale_id"]).any(), "Duplicate whale scores")

    reconstructed = []
    fitted_count, maximum_gradient = 0, 0.0
    for fit in fits:
        lam, model, heldout = float(fit["lambda"]), fit["model"], fit["heldout_whale"]
        train = original.loc[original["whale_id"] != heldout]
        test = original.loc[original["whale_id"] == heldout]
        train_ids = sorted(set(train["whale_id"]))
        require(fit["training_whales"] == train_ids and heldout not in train_ids, "Whale holdout leakage")
        require(fit["training_dives"] == len(train) and fit["heldout_dives"] == len(test), "Wrong fold denominator")
        require(fit["training_source_rows"] == train["source_row"].tolist(), "Training row coverage mismatch")
        require(fit["heldout_source_rows"] == test["source_row"].tolist(), "Held-out row coverage mismatch")
        weights = np.array([1.0 / (3 * COUNTS[w]) for w in train["whale_id"]])
        close(weights.sum(), 1.0, "Training mass")
        for w in train_ids:
            close(fit["training_whale_weight_totals"][w], 1 / 3, "Equal training-whale mass")
        y = train["feeding"].to_numpy(float)
        yt = test["feeding"].to_numpy(float)
        if model == "U":
            require(fit["fitted"] is False, "Uniform-context baseline unexpectedly fitted")
            prevalence = float(weights @ y)
            close(fit["training_whale_weighted_prevalence"], prevalence, "Training-only prevalence")
            probabilities = np.full(len(test), prevalence)
            eta = np.full(len(test), np.log(prevalence) - np.log1p(-prevalence))
        else:
            require(fit["fitted"] is True, "Expected fitted feature model")
            indices = list(MODELS[model])
            require(fit["features"] == [FEATURES[i] for i in indices], "Wrong frozen feature labels/order")
            raw = np.log1p(train[["maximum_depth_m", "maximum_IPD"]].to_numpy(float))[:, indices]
            raw_test = np.log1p(test[["maximum_depth_m", "maximum_IPD"]].to_numpy(float))[:, indices]
            mean = (weights[:, None] * raw).sum(axis=0)
            zero = np.ptp(raw, axis=0) == 0
            mean[zero] = raw[0, zero]
            sd = np.sqrt((weights[:, None] * (raw - mean) ** 2).sum(axis=0))
            zero |= sd == 0
            sd[zero] = 1
            close(fit["training_mean"], mean, "Training-only feature means")
            close(fit["training_SD"], sd, "Training-only feature SDs")
            require(fit["zero_variance"] == zero.tolist(), "Wrong zero-variance flags")
            beta = np.asarray(fit["coefficients_scaled"], dtype=float)
            require(beta.shape == (len(indices),), "Coefficient dimensions do not match frozen model")
            intercept = float(fit["intercept_scaled"])
            close(fit["coefficients_raw_terms"], beta / sd, "Raw-term coefficients")
            close(fit["intercept_raw_terms"], intercept - np.sum(beta * mean / sd), "Raw-term intercept")
            x = (raw - mean) / sd
            training_eta = intercept + x @ beta
            residual = weights * (expit(training_eta) - y)
            gradient = np.r_[residual.sum(), x.T @ residual + lam * beta]
            objective = float(weights @ (np.logaddexp(0.0, training_eta) - y * training_eta)
                              + 0.5 * lam * np.sum(beta ** 2))
            convergence = fit["convergence"]
            require(convergence["success"] is True, "Unsuccessful fit retained")
            close(convergence["objective"], objective, "Reconstructed penalized training objective")
            close(convergence["gradient"], gradient, "Reconstructed full objective gradient")
            gradmax = float(np.max(np.abs(gradient)))
            close(convergence["max_abs_gradient"], gradmax, "Gradient gate value")
            require(gradmax <= 1e-6, "Frozen gradient gate failed")
            maximum_gradient = max(maximum_gradient, gradmax)
            fitted_count += 1
            eta = intercept + ((raw_test - mean) / sd) @ beta
            probabilities = expit(eta)
        loss = np.logaddexp(0.0, eta) - yt * eta
        brier = (probabilities - yt) ** 2
        saved = predictions.loc[(predictions["lambda"] == lam) & (predictions["model"] == model)
                                & (predictions["whale_id"] == heldout)].sort_values("source_row")
        require(saved["source_row"].tolist() == test["source_row"].tolist(), "Held-out predictions omit/repeat source rows")
        for name in ("lunge_count", "feeding", "maximum_depth_m", "maximum_IPD"):
            close(saved[name].to_numpy(), test[name].to_numpy(), f"Source correspondence: {name}")
        close(saved["feeding_probability"].to_numpy(), probabilities, "Every held-out feeding probability")
        close(saved["log_loss"].to_numpy(), loss, "Every held-out log loss")
        close(saved["brier_score"].to_numpy(), brier, "Every held-out Brier score")
        reconstructed.append({"lambda": lam, "model": model, "whale_id": heldout,
                              "dives": len(test), "positive_dives": int(yt.sum()),
                              "log_loss": float(loss.mean()), "brier_score": float(brier.mean())})
    require(fitted_count == 36, "Expected exactly 36 fitted models")
    require(optimizer["fitted_model_count"] == fitted_count, "Summary fit count mismatch")
    close(optimizer["largest_observed_absolute_gradient"], maximum_gradient, "Summary convergence maximum")
    expected = pd.DataFrame(reconstructed).set_index(["lambda", "model", "whale_id"]).sort_index()
    saved_whales = whale_scores.set_index(["lambda", "model", "whale_id"]).sort_index()
    require(saved_whales.index.equals(expected.index), "Per-whale score coverage mismatch")
    close(saved_whales[["dives", "positive_dives", "log_loss", "brier_score"]].to_numpy(),
          expected[["dives", "positive_dives", "log_loss", "brier_score"]].to_numpy(), "Every per-whale summary")
    require(len(summary["models"]) == 12, "Expected 12 aggregate model summaries")
    model_keys = [(float(m["lambda"]), m["model"]) for m in summary["models"]]
    require(len(set(model_keys)) == 12, "Duplicate aggregate model summary")
    for row in summary["models"]:
        group = expected.loc[(float(row["lambda"]), row["model"])]
        for metric in ("log_loss", "brier_score"):
            close(row[f"equal_whale_{metric}"], group[metric].mean(), "Equal-whale aggregate score")
            close(row[f"dive_weighted_{metric}"], np.average(group[metric], weights=group["dives"]), "Dive-weighted aggregate score")
    require(len(summary["contrasts"]) == 6, "Expected two contrasts at three penalties")
    contrast_keys = [(float(c["lambda"]), c["baseline"], c["augmented"]) for c in summary["contrasts"]]
    require(set(contrast_keys) == {(lam, base, "DP") for lam in LAMBDAS for base in ("D", "P")}, "Wrong frozen contrasts")
    for contrast in summary["contrasts"]:
        lam, baseline = float(contrast["lambda"]), contrast["baseline"]
        base = expected.loc[(lam, baseline)].loc[WHALES, "log_loss"].to_numpy()
        augmented = expected.loc[(lam, "DP")].loc[WHALES, "log_loss"].to_numpy()
        gains = base - augmented
        require(contrast["primary"] == (baseline == "D" and lam == 0.01), "Primary contrast mislabeled")
        require([v["whale_id"] for v in contrast["per_whale"]] == WHALES, "Wrong contrast whale order")
        close([v["gain"] for v in contrast["per_whale"]], gains, "All signed whale gains")
        close(contrast["equal_whale_mean_gain"], gains.mean(), "Equal-whale contrast")
        close(contrast["minimum_whale_gain"], gains.min(), "Minimum whale gain")
        close(contrast["maximum_whale_gain"], gains.max(), "Maximum whale gain")
        require(contrast["positive_whales"] == int((gains > 0).sum()), "Wrong positive-whale count")
        require(contrast["negative_whales"] == int((gains < 0).sum()), "Wrong negative-whale count")
        require(contrast["zero_gain_whales"] == int((gains == 0).sum()), "Wrong zero-whale count")
    return {"status": "PASS", "method": "independent reconstruction from original XLSX and saved coefficients; no fitting",
            "source_dives": 578, "source_whales": 4, "saved_prediction_records": len(predictions),
            "fitted_models": fitted_count, "baseline_records": 12,
            "largest_reconstructed_absolute_gradient": maximum_gradient,
            "all_predictions_scores_scalers_objectives_gradients_and_contrasts_reconstructed": True,
            "source_code_protocol_helper_and_output_hashes_verified": True,
            "intervals_or_pvalues_computed": False,
            "summary_sha256": digest(summary_path), "audit_code_sha256": digest(Path(__file__))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(args.results)
    text = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.out:
        require(not args.out.exists(), "Refusing to replace an existing audit output")
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
