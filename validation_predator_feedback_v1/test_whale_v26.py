"""Small synthetic tests for the frozen four-whale design; no biological fits."""

from pathlib import Path
import tempfile
import unittest

import numpy as np
import openpyxl
import pandas as pd

from whale_v26 import (
    FEATURES, LAMBDAS, MODELS, ORIGINAL_HEADERS, SOURCE_COLUMNS, cross_validate,
    load_source, raw_features, read_worksheet, summarize, validate_records,
)


def synthetic_records() -> pd.DataFrame:
    rng = np.random.default_rng(62026)
    rows = []
    physical_row = 4
    for w, size in enumerate((4, 5, 6, 7)):
        for d in range(size):
            lunges = (w + d) % 3
            rows.append({"source_row": physical_row, "whale_id": f"W{w}", "lunge_count": lunges,
                         "maximum_depth_m": 3.75 if physical_row == 4 else 5 + 12 * rng.random(),
                         "maximum_IPD": float(rng.random() * 2 + 0.25 * (lunges > 0)),
                         "feeding_duration_sec": 10.0 * lunges,
                         "other_animal_flag": "y" if d % 2 else "n"})
            physical_row += 1
    frame, _ = validate_records(pd.DataFrame(rows), strict_source_counts=False)
    return frame


class SourceAdmissionTests(unittest.TestCase):
    def test_sheet_rows_and_equal_value_records_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.xlsx"
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.title = "Table3"
            for column, name in enumerate(ORIGINAL_HEADERS, start=1):
                sheet.cell(row=3, column=column, value=name)
            row_a = [0, 3.75, 0.0, 0.0, "n", "W0"]
            row_b = [2, 12.0, 0.5, 20.0, "y", "W1"]
            for row_number, values in ((4, row_a), (6, row_a), (7, row_b), (9, row_b)):
                for column, value in enumerate(values, start=1):
                    sheet.cell(row=row_number, column=column, value=value)
            # Only the six source fields define blankness, even if another column has text.
            sheet["I5"] = "outside the six admitted fields"
            workbook.save(path)
            workbook.close()
            frame, layout = read_worksheet(path)
            self.assertEqual(frame["source_row"].tolist(), [4, 6, 7, 9])
            self.assertEqual(layout["wholly_blank_rows_excluded"], [5, 8])
            records, admission = validate_records(frame, strict_source_counts=False)
            self.assertEqual(len(records), 4)
            self.assertEqual(records["feeding"].tolist(), [0, 0, 1, 1])
            self.assertEqual(admission["repeated_value_patterns"], 2)
            self.assertEqual(admission["records_in_repeated_patterns"], 4)
            self.assertEqual(admission["additional_copies_beyond_first"], 2)
            self.assertEqual(admission["depth_m_range"][0], 3.75)
            self.assertFalse(admission["deduplication_performed"])

    def test_outcome_is_any_lunge_not_lunge_count_or_feeding_duration(self):
        frame = synthetic_records()
        frame.loc[:2, "lunge_count"] = [0, 1, 4]
        frame.loc[:2, "feeding_duration_sec"] = [1000, 0, 0]
        records, _ = validate_records(frame, strict_source_counts=False)
        self.assertEqual(records.loc[:2, "feeding"].tolist(), [0, 1, 1])
        self.assertEqual(records.loc[:2, "lunge_count"].tolist(), [0, 1, 4])

    def test_invalid_measurement_stops_without_dropping_record(self):
        for column, value, expected_message in (
            ("maximum_IPD", -0.1, "nonnegative"),
            ("maximum_depth_m", 0.0, "positive"),
            ("maximum_IPD", np.nan, "Nonfinite"),
            ("lunge_count", 0.5, "integers"),
        ):
            with self.subTest(column=column, value=value):
                frame = synthetic_records()
                frame[column] = frame[column].astype(float)
                frame.loc[0, column] = value
                with self.assertRaisesRegex(ValueError, expected_message):
                    validate_records(frame, strict_source_counts=False)

    def test_duplicate_source_identity_stops_but_repeated_values_do_not(self):
        frame = synthetic_records()
        frame.loc[1, list(SOURCE_COLUMNS)] = frame.loc[0, list(SOURCE_COLUMNS)]
        preserved, _ = validate_records(frame, strict_source_counts=False)
        self.assertEqual(len(preserved), len(frame))
        frame.loc[1, "source_row"] = frame.loc[0, "source_row"]
        with self.assertRaisesRegex(ValueError, "Physical source rows must be unique"):
            validate_records(frame, strict_source_counts=False)

    def test_source_checksum_gate_precedes_model_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not_original.xlsx"
            path.write_bytes(b"incorrect source")
            with self.assertRaisesRegex(ValueError, "byte-count mismatch"):
                load_source(path)


class WithholdingAndScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = synthetic_records()
        cls.predictions, cls.fits = cross_validate(cls.records)
        cls.summary, cls.whale_scores = summarize(cls.predictions)

    def test_all_models_penalties_and_source_rows_survive(self):
        self.assertEqual(len(self.predictions), len(self.records) * 4 * 3)
        self.assertEqual(len(self.fits), 48)
        self.assertEqual(sum(f["fitted"] for f in self.fits), 36)
        self.assertEqual(len(self.whale_scores), 48)
        expected_rows = set(self.records["source_row"])
        for (_, _), group in self.predictions.groupby(["lambda", "model"]):
            self.assertEqual(set(group["source_row"]), expected_rows)
            self.assertEqual(len(group), len(self.records))
            self.assertEqual(group["whale_id"].nunique(), 4)
        self.assertEqual(set(self.predictions["lambda"]), set(LAMBDAS))

    def test_entire_whales_withheld_and_training_scalers_have_equal_whale_mass(self):
        for fit in self.fits:
            self.assertNotIn(fit["heldout_whale"], fit["training_whales"])
            self.assertEqual(len(fit["training_whales"]), 3)
            self.assertFalse(set(fit["training_source_rows"]) & set(fit["heldout_source_rows"]))
            np.testing.assert_allclose(list(fit["training_whale_weight_totals"].values()), [1 / 3] * 3, atol=1e-14)
            train = self.records.loc[self.records["whale_id"].ne(fit["heldout_whale"])]
            rates = train.groupby("whale_id")["feeding"].mean()
            if not fit["fitted"]:
                self.assertAlmostEqual(fit["training_whale_weighted_prevalence"], rates.mean(), places=13)
                continue
            indices = MODELS[fit["model"]]
            self.assertEqual(fit["features"], [FEATURES[i] for i in indices])
            transformed = raw_features(train)[:, indices]
            # Derive moments from whole-whale means, independently of the helper.
            group_moments = [transformed[train["whale_id"].to_numpy() == w].mean(axis=0)
                             for w in fit["training_whales"]]
            mean = np.mean(group_moments, axis=0)
            variance = np.mean([np.mean((transformed[train["whale_id"].to_numpy() == w] - mean) ** 2, axis=0)
                                for w in fit["training_whales"]], axis=0)
            np.testing.assert_allclose(fit["training_mean"], mean, atol=1e-13)
            np.testing.assert_allclose(fit["training_SD"], np.sqrt(variance), atol=1e-13)

    def test_changing_heldout_labels_and_covariates_cannot_change_that_fold_fit(self):
        changed = self.records.copy()
        mask = changed["whale_id"].eq("W0")
        changed.loc[mask, "lunge_count"] = np.where(changed.loc[mask, "feeding"] == 0, 2, 0)
        changed.loc[mask, "feeding"] = 1 - changed.loc[mask, "feeding"]
        changed.loc[mask, "maximum_depth_m"] *= 2
        changed.loc[mask, "maximum_IPD"] += 0.25
        _, new_fits = cross_validate(changed, lambdas=(0.01,))
        before = [f for f in self.fits if f["heldout_whale"] == "W0" and f["lambda"] == 0.01]
        after = [f for f in new_fits if f["heldout_whale"] == "W0"]
        self.assertEqual(before, after)

    def test_excluded_duration_flag_and_row_number_do_not_enter_features(self):
        original = raw_features(self.records)
        changed = self.records.copy()
        changed["feeding_duration_sec"] = 100000
        changed["other_animal_flag"] = "different metadata"
        changed["source_row"] += 100000
        np.testing.assert_array_equal(original, raw_features(changed))

    def test_probabilities_recover_log_loss_and_brier_independently(self):
        p = self.predictions["feeding_probability"].to_numpy()
        y = self.predictions["feeding"].to_numpy()
        np.testing.assert_allclose(self.predictions["log_loss"], -y * np.log(p) - (1 - y) * np.log1p(-p), atol=1e-13)
        np.testing.assert_allclose(self.predictions["brier_score"], (p - y) ** 2, atol=1e-14)
        self.assertTrue(((p > 0) & (p < 1)).all())

    def test_equal_whale_and_dive_weighted_summaries_and_all_signed_gains(self):
        self.assertEqual(len(self.summary["models"]), 12)
        self.assertEqual(len(self.summary["contrasts"]), 6)
        for result in self.summary["models"]:
            dives = self.predictions.loc[self.predictions["lambda"].eq(result["lambda"]) & self.predictions["model"].eq(result["model"])]
            equal_whale_loss = np.mean([dives.loc[dives["whale_id"].eq(w), "log_loss"].mean()
                                        for w in self.summary["whale_order"]])
            self.assertAlmostEqual(result["equal_whale_log_loss"], equal_whale_loss, places=13)
            self.assertAlmostEqual(result["dive_weighted_log_loss"], dives["log_loss"].mean(), places=13)
        for contrast in self.summary["contrasts"]:
            saved = self.whale_scores.loc[self.whale_scores["lambda"].eq(contrast["lambda"])].pivot(
                index="whale_id", columns="model", values="log_loss")
            gain = saved[contrast["baseline"]] - saved[contrast["augmented"]]
            np.testing.assert_allclose([g["gain"] for g in contrast["per_whale"]], gain.loc[self.summary["whale_order"]])
            self.assertAlmostEqual(contrast["equal_whale_mean_gain"], gain.mean(), places=13)
            self.assertAlmostEqual(contrast["minimum_whale_gain"], gain.min(), places=13)
            self.assertAlmostEqual(contrast["maximum_whale_gain"], gain.max(), places=13)
            self.assertEqual(contrast["positive_whales"], int((gain > 0).sum()))
            self.assertEqual(contrast["negative_whales"] + contrast["positive_whales"] + contrast["zero_gain_whales"], 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
