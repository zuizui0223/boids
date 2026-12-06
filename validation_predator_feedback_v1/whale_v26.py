#!/usr/bin/env python3
"""Frozen four-whale contemporaneous feeding classification (v26).

Reuse the acquired XLSX and reviewed pike_v25 logistic helpers. Importing this
module never fits biological data. The CLI requires the three frozen numerical
thread environment variables to equal 1 for a biological fit.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
from typing import Sequence

import numpy as np
import openpyxl
import pandas as pd
import scipy
from scipy.special import expit

import pike_v25
from pike_v25 import (
    capture_objective, capture_scale, fit_checked, pike_weights, require,
    require_finite, sha256,
)


SOURCE_SHA256 = "4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f"
SOURCE_BYTES = 29832
HELPER_SHA256 = "461fdcea4eab44d59516b990f73079fe2ed2a72e91438fcade996c127224d260"
PRIMARY_LAMBDA = 0.01
LAMBDAS = (PRIMARY_LAMBDA, 0.001, 0.1)
WHALE_ORDER = ("WhB13", "WhB14", "WhC14", "WhE14")
THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
ORIGINAL_HEADERS = (
    "Number of lunge per dive", "Maximum dive depth (m)", "Maximum IPD",
    "Feeding duration (sec.)", " Presence (y) or Absence (n) of other animals", "Whale ID",
)
SOURCE_COLUMNS = (
    "lunge_count", "maximum_depth_m", "maximum_IPD", "feeding_duration_sec",
    "other_animal_flag", "whale_id",
)
FEATURES = ("log1p_maximum_depth_m", "log1p_maximum_IPD")
MODELS = {"D": (0,), "P": (1,), "DP": (0, 1)}


def ordered_whales(labels: Sequence[str]) -> list[str]:
    positions = {label: i for i, label in enumerate(WHALE_ORDER)}
    return sorted(set(str(x) for x in labels), key=lambda x: (positions.get(x, len(positions)), x))


def blank(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def read_worksheet(path: Path) -> tuple[pd.DataFrame, dict]:
    """Read the six fixed fields, retaining their physical spreadsheet row IDs."""
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        require("Table3" in workbook.sheetnames, "Missing Table3 worksheet")
        sheet = workbook["Table3"]
        headers = tuple(next(sheet.iter_rows(min_row=3, max_row=3, max_col=6, values_only=True)))
        require(headers == ORIGINAL_HEADERS, "Unexpected source column headers at physical row 3")
        records, blank_rows = [], []
        for source_row, values in enumerate(sheet.iter_rows(min_row=4, max_col=6, values_only=True), start=4):
            if all(blank(value) for value in values):
                blank_rows.append(source_row)
                continue
            record = dict(zip(SOURCE_COLUMNS, values))
            record["source_row"] = source_row
            records.append(record)
        require(bool(records), "No nonempty source dive records")
        return pd.DataFrame(records), {
            "worksheet": "Table3", "header_physical_row": 3,
            "original_headers": list(ORIGINAL_HEADERS), "wholly_blank_rows_excluded": blank_rows,
            "source_row_definition": "physical worksheet row; not a timestamp, event ID or sequence",
        }
    finally:
        workbook.close()


def validate_records(frame: pd.DataFrame, *, strict_source_counts: bool = True) -> tuple[pd.DataFrame, dict]:
    """Validate all observations without deduplication or outcome-based filtering."""
    require(set(SOURCE_COLUMNS + ("source_row",)).issubset(frame.columns), "Missing fixed source fields")
    records = frame.copy()
    require(not records["source_row"].isna().any(), "Missing physical source row")
    require(not records["source_row"].duplicated().any(), "Physical source rows must be unique")
    row_ids = records["source_row"].to_numpy(float)
    require_finite(row_ids, "physical source row numbers")
    require(bool(((row_ids >= 4) & (row_ids == np.floor(row_ids))).all()), "Invalid physical source row")
    records["source_row"] = row_ids.astype(int)
    require(not records["whale_id"].map(blank).any(), "Missing whale identity")
    records["whale_id"] = records["whale_id"].astype(str)
    for column in ("lunge_count", "maximum_depth_m", "maximum_IPD"):
        records[column] = pd.to_numeric(records[column], errors="raise")
        require_finite(records[column].to_numpy(float), column)
    lunges = records["lunge_count"].to_numpy(float)
    require(bool(((lunges >= 0) & (lunges == np.floor(lunges))).all()), "Lunge counts must be nonnegative integers")
    require(bool((records["maximum_depth_m"] > 0).all()), "Dive depths must be positive")
    require(bool((records["maximum_IPD"] >= 0).all()), "Maximum IPD must be nonnegative")
    records["lunge_count"] = lunges.astype(int)
    records["feeding"] = (lunges > 0).astype(int)
    pattern_counts = records.groupby(list(SOURCE_COLUMNS), dropna=False, sort=False).size()
    repeated = pattern_counts.loc[pattern_counts > 1]
    whales = ordered_whales(records["whale_id"])
    per_whale = []
    for whale in whales:
        subset = records.loc[records["whale_id"].eq(whale)]
        positive = int(subset["feeding"].sum())
        per_whale.append({"whale_id": whale, "dives": len(subset), "feeding_dives": positive,
                          "zero_lunge_dives": len(subset) - positive})
    admission = {
        "dives": len(records), "whales": len(whales), "feeding_dives": int(records["feeding"].sum()),
        "zero_lunge_dives": int((records["feeding"] == 0).sum()), "per_whale": per_whale,
        "source_rows_preserved": records["source_row"].tolist(),
        "source_row_min": int(records["source_row"].min()), "source_row_max": int(records["source_row"].max()),
        "repeated_value_patterns": len(repeated), "records_in_repeated_patterns": int(repeated.sum()),
        "additional_copies_beyond_first": int((repeated - 1).sum()),
        "deduplication_performed": False,
        "depth_m_range": [float(records["maximum_depth_m"].min()), float(records["maximum_depth_m"].max())],
        "maximum_IPD_range": [float(records["maximum_IPD"].min()), float(records["maximum_IPD"].max())],
        "physical_row_is_temporal_predictor": False,
    }
    if strict_source_counts:
        expected_counts = {"dives": 578, "whales": 4, "feeding_dives": 251, "zero_lunge_dives": 327,
                           "repeated_value_patterns": 16, "records_in_repeated_patterns": 64,
                           "additional_copies_beyond_first": 48}
        for name, expected in expected_counts.items():
            require(admission[name] == expected, f"Frozen denominator mismatch: {name}={admission[name]}, expected {expected}")
        require(whales == list(WHALE_ORDER), "Unexpected source whale identities")
        for row, expected_dives, expected_positive in zip(per_whale, (127, 187, 252, 12), (17, 93, 137, 4)):
            require(row["dives"] == expected_dives and row["feeding_dives"] == expected_positive,
                    f"Frozen whale denominator mismatch: {row['whale_id']}")
        require(np.allclose(admission["depth_m_range"], [3.75, 35.0], atol=1e-12, rtol=0), "Frozen depth range mismatch")
        require(np.allclose(admission["maximum_IPD_range"], [0.0, 2.88364], atol=1e-12, rtol=0), "Frozen IPD range mismatch")
    return records, admission


def load_source(path: Path) -> tuple[pd.DataFrame, dict, dict]:
    data = path.read_bytes()
    require(len(data) == SOURCE_BYTES, "Source XLSX byte-count mismatch")
    digest = sha256(data)
    require(digest == SOURCE_SHA256, "Source XLSX SHA256 mismatch")
    frame, layout = read_worksheet(path)
    records, admission = validate_records(frame)
    provenance = {
        "paper_doi": "10.1371/journal.pone.0211138", "source": "Original S1 XLSX (s003)",
        "source_file": "whale_v26_source/akiyama2019_s003.xlsx", "bytes": len(data), "sha256": digest,
        "original_url": "https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s003&type=supplementary",
        "license": "CC BY", **layout,
    }
    return records, provenance, admission


def raw_features(frame: pd.DataFrame) -> np.ndarray:
    return np.column_stack((np.log1p(frame["maximum_depth_m"].to_numpy(float)),
                            np.log1p(frame["maximum_IPD"].to_numpy(float))))


def cross_validate(records: pd.DataFrame, *, lambdas: Sequence[float] = LAMBDAS) -> tuple[pd.DataFrame, list[dict]]:
    """Withhold each entire whale; no probabilities or scores enter model choices."""
    whales = ordered_whales(records["whale_id"])
    require(len(whales) == 4, "Frozen whole-whale design requires exactly four whales")
    require(not records["source_row"].duplicated().any(), "Duplicate physical source row")
    require(np.array_equal(records["feeding"].to_numpy(), (records["lunge_count"].to_numpy() > 0).astype(int)),
            "Outcome differs from frozen lunge-count definition")
    predictions, fits = [], []
    for lam in lambdas:
        require(lam > 0, "Ridge lambda must be positive")
        for heldout in whales:
            train = records.loc[records["whale_id"].ne(heldout)]
            test = records.loc[records["whale_id"].eq(heldout)]
            train_whales = ordered_whales(train["whale_id"])
            require(len(train_whales) == 3 and heldout not in train_whales, "Whale identity leakage")
            # This reviewed helper is inverse-group-count weighting; labels are whales here.
            weights = pike_weights(train["whale_id"].tolist())
            y = train["feeding"].to_numpy(float)
            prevalence = float(weights @ y)
            require(0 < prevalence < 1, "Training-whale-weighted prevalence must be strictly between zero and one")
            train_raw = raw_features(train)
            test_raw = raw_features(test)
            require_finite(train_raw, "all training whale features")
            require_finite(test_raw, "all held-out whale features")
            common = {
                "lambda": float(lam), "heldout_whale": heldout, "training_whales": train_whales,
                "training_dives": len(train), "heldout_dives": len(test),
                "training_source_rows": train["source_row"].astype(int).tolist(),
                "heldout_source_rows": test["source_row"].astype(int).tolist(),
                "training_whale_weight_totals": {
                    w: float(weights[train["whale_id"].to_numpy() == w].sum()) for w in train_whales},
            }
            for model in ("U", "D", "P", "DP"):
                if model == "U":
                    probability = np.full(len(test), prevalence)
                    test_y = test["feeding"].to_numpy(float)
                    losses = -test_y * np.log(prevalence) - (1.0 - test_y) * np.log1p(-prevalence)
                    fit = {**common, "model": model, "fitted": False,
                           "training_whale_weighted_prevalence": prevalence}
                else:
                    indices = MODELS[model]
                    mean, scale, zero = capture_scale(train_raw[:, indices], weights)
                    x = (train_raw[:, indices] - mean) / scale
                    theta, diagnostic = fit_checked(
                        lambda b: capture_objective(b, x, y, weights, lam), 1 + len(indices))
                    test_x = (test_raw[:, indices] - mean) / scale
                    eta = theta[0] + test_x @ theta[1:]
                    probability = expit(eta)
                    test_y = test["feeding"].to_numpy(float)
                    losses = np.logaddexp(0.0, eta) - test_y * eta
                    fit = {
                        **common, "model": model, "fitted": True,
                        "features": [FEATURES[i] for i in indices],
                        "training_mean": mean.tolist(), "training_SD": scale.tolist(),
                        "zero_variance": zero.tolist(), "intercept_scaled": float(theta[0]),
                        "coefficients_scaled": theta[1:].tolist(),
                        "intercept_raw_terms": float(theta[0] - np.sum(theta[1:] * mean / scale)),
                        "coefficients_raw_terms": (theta[1:] / scale).tolist(), "convergence": diagnostic,
                    }
                require_finite(probability, "held-out feeding probabilities")
                require_finite(losses, "held-out dive log loss")
                require(bool(((probability > 0) & (probability < 1)).all()), "Degenerate held-out probability")
                fits.append(fit)
                for position, (_, record) in enumerate(test.iterrows()):
                    predictions.append({
                        "source_row": int(record["source_row"]), "whale_id": str(record["whale_id"]),
                        "lunge_count": int(record["lunge_count"]), "feeding": int(record["feeding"]),
                        "maximum_depth_m": float(record["maximum_depth_m"]), "maximum_IPD": float(record["maximum_IPD"]),
                        "lambda": float(lam), "model": model,
                        "feeding_probability": float(probability[position]), "log_loss": float(losses[position]),
                        "brier_score": float((probability[position] - record["feeding"]) ** 2),
                    })
    return pd.DataFrame(predictions), fits


def summarize(predictions: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    whales = ordered_whales(predictions["whale_id"])
    require(len(whales) == 4, "Summary requires four source whales")
    require(not predictions.duplicated(["lambda", "model", "source_row"]).any(), "Duplicate prediction row")
    whale_scores = predictions.groupby(["lambda", "model", "whale_id"], sort=True).agg(
        dives=("source_row", "size"), positive_dives=("feeding", "sum"),
        log_loss=("log_loss", "mean"), brier_score=("brier_score", "mean")).reset_index()
    whale_scores["_whale_order"] = whale_scores["whale_id"].map({w: i for i, w in enumerate(whales)})
    whale_scores = whale_scores.sort_values(["lambda", "model", "_whale_order"]).drop(columns="_whale_order").reset_index(drop=True)
    report = {
        "status": "COMPLETED_FROZEN_FOUR_WHALE_CLASSIFICATION",
        "primary_lambda": PRIMARY_LAMBDA, "fixed_lambdas": list(LAMBDAS), "whale_order": whales,
        "estimand": "equal whales, equal observed dives within whale", "loss_unit": "natural-log units per observed dive",
        "uncertainty": "Four source whales: all signed whale gains, means, ranges and sign counts; no population confidence interval, bootstrap or p-value gate",
        "models": [], "contrasts": [],
    }
    for (lam, model), group in predictions.groupby(["lambda", "model"], sort=True):
        scores = whale_scores.loc[whale_scores["lambda"].eq(lam) & whale_scores["model"].eq(model)]
        require(len(scores) == 4, "Model omits a held-out whale")
        report["models"].append({
            "lambda": float(lam), "model": model, "dives": len(group), "whales": len(scores),
            "equal_whale_log_loss": float(scores["log_loss"].mean()),
            "dive_weighted_log_loss": float(group["log_loss"].mean()),
            "equal_whale_brier_score": float(scores["brier_score"].mean()),
            "dive_weighted_brier_score": float(group["brier_score"].mean()),
        })
    for baseline, label in (("D", "observed prey index beyond realized maximum dive depth"),
                            ("P", "realized maximum dive depth beyond observed prey index")):
        for lam in LAMBDAS:
            subset = whale_scores.loc[whale_scores["lambda"].eq(lam)]
            if subset.empty:
                continue
            pivot = subset.pivot(index="whale_id", columns="model", values="log_loss").loc[whales]
            gain = (pivot[baseline] - pivot["DP"]).to_numpy(float)
            require_finite(gain, "signed per-whale gains")
            report["contrasts"].append({
                "lambda": float(lam), "baseline": baseline, "augmented": "DP", "label": label,
                "primary": baseline == "D" and lam == PRIMARY_LAMBDA,
                "gain_definition": f"{baseline} log loss minus DP log loss; positive favours DP",
                "equal_whale_mean_gain": float(gain.mean()), "minimum_whale_gain": float(gain.min()),
                "maximum_whale_gain": float(gain.max()), "positive_whales": int((gain > 0).sum()),
                "negative_whales": int((gain < 0).sum()), "zero_gain_whales": int((gain == 0).sum()),
                "whales": len(whales), "per_whale": [{"whale_id": w, "gain": float(g)} for w, g in zip(whales, gain)],
            })
    return report, whale_scores


def write_json(path: Path, value: dict | list) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def run(source: Path, out_dir: Path) -> dict:
    require(not (out_dir / "whale_v26_summary.json").exists(), "Completed result already exists; do not silently rerun")
    thread_environment = {name: os.environ.get(name) for name in THREAD_VARIABLES}
    require(all(value == "1" for value in thread_environment.values()),
            "Set OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 before launching fitting")
    helper_hash = sha256(Path(pike_v25.__file__).read_bytes())
    require(helper_hash == HELPER_SHA256, "Reviewed logistic helper SHA256 mismatch")
    protocol_path = Path(__file__).with_name("WHALE_V26_FREEZE.md")
    protocol_hash = sha256(protocol_path.read_bytes())
    records, source_metadata, admission = load_source(source)
    predictions, fits = cross_validate(records)
    summary, whale_scores = summarize(predictions)
    require(sum(f["fitted"] for f in fits) == 36 and len(fits) == 48, "Frozen fitted-model count mismatch")
    require(len(predictions) == 578 * 4 * 3 and len(whale_scores) == 48, "Frozen output count mismatch")
    summary.update({
        "source": source_metadata, "source_admission": admission,
        "analysis_code_sha256": sha256(Path(__file__).read_bytes()),
        "protocol_sha256": protocol_hash, "logistic_helper_sha256": helper_hash,
        "thread_environment": thread_environment,
        "software": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                     "pandas": pd.__version__, "openpyxl": openpyxl.__version__},
        "optimizer": {"method": "L-BFGS-B", "initial_coefficients": "all zero", "analytic_gradient": True,
                      "options": pike_v25.OPTIMIZER_OPTIONS,
                      "maximum_permitted_absolute_gradient": pike_v25.MAX_GRADIENT,
                      "fitted_model_count": sum(f["fitted"] for f in fits),
                      "largest_observed_absolute_gradient": max(f["convergence"]["max_abs_gradient"] for f in fits if f["fitted"])},
        "interpretation_limits": [
            "The prey is krill, not schooling fish; IPD is an image-based prey-object index, not biomass.",
            "Maximum depth is the whale's realized dive depth, not an independently measured prey layer.",
            "IPD and feeding are recorded within the same dive; camera exposure and behavior can be endogenous.",
            "Contemporaneous observed-dive classification, not future feeding prediction or a causal density intervention.",
            "Four source whales from one Icelandic bay and selected shallow dives with usable imagery.",
            "Temporal ordering, original dive IDs and complete observation duration are unavailable.",
            "Repeated-value records are retained; physical worksheet rows are traceability keys, not time.",
            "Published hypotheses informed fixed features; this is not independent confirmation of the source study.",
            "No fish-school, facilitation, tide/light, optimal-foraging or macroecological law is identified.",
        ],
    })
    out_dir.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(out_dir / "whale_v26_dive_predictions.csv", index=False, float_format="%.17g")
    whale_scores.to_csv(out_dir / "whale_v26_whale_scores.csv", index=False, float_format="%.17g")
    write_json(out_dir / "whale_v26_fold_fits.json", fits)
    write_json(out_dir / "whale_v26_source_admission.json", {"source": source_metadata, "admission": admission})
    summary["output_files"] = [
        {"file": p.name, "bytes": p.stat().st_size, "sha256": sha256(p.read_bytes())}
        for p in sorted(out_dir.glob("whale_v26_*")) if p.is_file()
    ]
    write_json(out_dir / "whale_v26_summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=Path(__file__).with_name("whale_v26_source") / "akiyama2019_s003.xlsx")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--admission-only", action="store_true", help="Verify source and denominators without model fitting or output writing")
    args = parser.parse_args()
    if args.admission_only:
        _, source, admission = load_source(args.source)
        print(json.dumps({"status": "ADMISSION_ONLY_NO_MODEL_FIT", "source": source, "admission": admission}, indent=2))
        return
    summary = run(args.source, args.out_dir)
    print(json.dumps({"status": summary["status"], "models": summary["models"],
                      "contrasts": summary["contrasts"], "optimizer": summary["optimizer"]}, indent=2))


if __name__ == "__main__":
    main()
