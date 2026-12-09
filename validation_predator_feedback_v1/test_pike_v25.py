"""Small independent mathematical/synthetic checks; no biological model fitting."""

from dataclasses import replace
import unittest

import numpy as np
import pandas as pd
from scipy.optimize import approx_fprime

from pike_v25 import (
    Attack, CAPTURE_FEATURES, CHOICE_FEATURES, capture_objective, capture_scale,
    center_choice, choice_objective, choice_prediction, choice_scale,
    construct_attacks, cross_validate, fit_checked, ordered_pikes, pack_choice, pike_weights,
    summarize,
)


def synthetic_attacks() -> list[Attack]:
    """Four independent synthetic predators, mixed capture classes per predator."""
    rng = np.random.default_rng(51024)
    result = []
    for p in range(4):
        for t in range(3):
            n = 3 + ((p + t) % 3)
            x = rng.normal(size=(n, len(CHOICE_FEATURES)))
            target = int(np.argmax(x[:, 0] + 0.4 * x[:, 6]))
            capture = np.r_[x[target, [0, 2, 4]], 0.5 + 0.1 * t, x[target, 6:9]]
            result.append(Attack(("s", str(10 * p + t), "1"), str(p),
                                 tuple(f"f{i}" for i in range(n)), target, t % 2, x, capture))
    return result


def source_shaped_frame() -> pd.DataFrame:
    """Hand-computable risk sets; repeat target-only summaries as in source."""
    rows = []
    for attack, n in enumerate((3, 4)):
        for i in range(n):
            rows.append({
                "batch": "b", "trial": str(attack), "attempt": "1", "pike": str(attack),
                "id": f"F{i}", "preyfocused": 1, "target": int(i == 1), "success": attack,
                "relpike_dis": float(i + 1), "relpike_angle_abs": float(30 * i),
                "relpike_orient_abs": float(20 * i), "LDOD_log": float(i / 2),
                "misalign": float(15 * i), "relcent_dis_rscale": i / (n - 1),
                "target_maxaccel_bef": 3.0 + attack,
            })
    return pd.DataFrame(rows)


class ObjectiveTests(unittest.TestCase):
    def test_conditional_softmax_gradient_against_finite_difference(self):
        rng = np.random.default_rng(193)
        matrices = [rng.normal(size=(3, 4)), rng.normal(size=(6, 4)), rng.normal(size=(2, 4))]
        x, starts, targets = pack_choice(matrices, [1, 4, 0])
        weights = np.array([0.25, 0.25, 0.5])
        beta = np.array([0.2, -0.3, 0.4, -0.1])
        fn = lambda b: choice_objective(b, x, starts, targets, weights, 0.01)
        numerical = approx_fprime(beta, lambda b: fn(b)[0], epsilon=1e-7)
        np.testing.assert_allclose(fn(beta)[1], numerical, rtol=2e-6, atol=1e-7)
        # At zero every risk set contributes log(n), not n separate losses.
        value, _ = fn(np.zeros(4))
        self.assertAlmostEqual(value, weights @ np.log([3, 6, 2]), places=13)

    def test_capture_gradient_and_unpenalized_intercept(self):
        x = np.array([[-1.0, 0.0], [2.0, 1.0], [0.5, -0.7], [-0.2, 0.4]])
        y = np.array([0.0, 1.0, 1.0, 0.0])
        weights = np.array([1 / 6, 1 / 6, 1 / 6, 1 / 2])
        theta = np.array([-0.4, 0.3, -0.2])
        fn = lambda b: capture_objective(b, x, y, weights, 0.1)
        numerical = approx_fprime(theta, lambda b: fn(b)[0], epsilon=1e-7)
        np.testing.assert_allclose(fn(theta)[1], numerical, rtol=2e-6, atol=1e-7)
        unpenalized = capture_objective(theta, x, y, weights, 0.0)
        self.assertEqual(fn(theta)[1][0], unpenalized[1][0])
        self.assertAlmostEqual(fn(theta)[0] - unpenalized[0], 0.05 * np.sum(theta[1:] ** 2))

    def test_set_common_offsets_cancel_from_conditional_likelihood(self):
        matrices = [np.array([[1.0, 2.0], [3.0, 0.0], [-1.0, 1.0]]),
                    np.array([[0.0, 5.0], [2.0, -1.0]])]
        shifted = [matrices[0] + [100.0, -30.0], matrices[1] + [-20.0, 5.0]]
        weights = np.array([0.4, 0.6])
        beta = np.array([0.3, -0.2])
        x, starts, targets = pack_choice(matrices, [1, 0])
        x2, starts2, targets2 = pack_choice(shifted, [1, 0])
        a = choice_objective(beta, x, starts, targets, weights, 0.01)
        b = choice_objective(beta, x2, starts2, targets2, weights, 0.01)
        self.assertAlmostEqual(a[0], b[0], places=13)
        np.testing.assert_allclose(a[1], b[1], rtol=0, atol=1e-13)

    def test_exact_tie_credit_and_probability_normalization(self):
        x = np.array([[2.0], [2.0], [-1.0]])
        loss, accuracy, probabilities = choice_prediction(x, np.array([1.0]), 0)
        self.assertEqual(accuracy, 0.5)
        self.assertAlmostEqual(probabilities.sum(), 1.0, places=14)
        self.assertAlmostEqual(loss, -np.log(probabilities[0]), places=14)
        uniform = choice_prediction(x, np.array([0.0]), 2)
        self.assertEqual(uniform[1], 1 / 3)
        self.assertAlmostEqual(uniform[0], np.log(3), places=14)

    def test_optimizer_recovers_known_synthetic_direction(self):
        x = np.array([[-1.0], [0.0], [1.0]])
        beta, diagnostic = fit_checked(
            lambda b: choice_objective(b, x, np.array([0]), np.array([2]), np.ones(1), 0.1), 1)
        self.assertGreater(beta[0], 0)
        self.assertTrue(diagnostic["success"])
        self.assertGreater(choice_prediction(x, beta, 2)[2][2], 1 / 3)
        capture_x = np.array([[-2.0], [-1.0], [1.0], [2.0]])
        theta, _ = fit_checked(lambda b: capture_objective(
            b, capture_x, np.array([0.0, 0.0, 1.0, 1.0]), np.full(4, 0.25), 0.1), 2)
        self.assertGreater(theta[1], 0)
        self.assertAlmostEqual(theta[0], 0.0, places=9)


class WeightAndScaleTests(unittest.TestCase):
    def test_predators_are_ordered_numerically_for_bootstrap_draws(self):
        self.assertEqual(ordered_pikes(["13", "1", "10", "2", "1"]), ["1", "2", "10", "13"])

    def test_each_pike_has_equal_mass_despite_unequal_attack_counts(self):
        pikes = ["a", "a", "a", "b", "c", "c"]
        weights = pike_weights(pikes)
        np.testing.assert_allclose(weights, [1 / 9, 1 / 9, 1 / 9, 1 / 3, 1 / 6, 1 / 6])
        for p in set(pikes):
            self.assertAlmostEqual(sum(w for w, label in zip(weights, pikes) if label == p), 1 / 3)

    def test_choice_rms_equal_candidate_mass_and_zero_variance(self):
        first = center_choice(np.array([[0.0, 7.0], [2.0, 7.0]]))
        second = center_choice(np.array([[0.0, 7.0], [4.0, 7.0], [0.0, 7.0], [4.0, 7.0]]))
        scale, zero = choice_scale([first, second], np.array([0.5, 0.5]))
        np.testing.assert_allclose(scale, [np.sqrt(2.5), 1.0])
        np.testing.assert_array_equal(zero, [False, True])
        # Duplicating candidates changes n but cannot increase this attack's scaling mass.
        replicated, _ = choice_scale([first, np.tile(second, (4, 1))], np.array([0.5, 0.5]))
        np.testing.assert_allclose(scale, replicated, rtol=0, atol=0)

    def test_capture_weighted_scaling_has_hand_computable_values(self):
        x = np.array([[0.0, 3.0], [2.0, 3.0], [6.0, 3.0]])
        w = np.array([0.25, 0.25, 0.5])
        mean, scale, zero = capture_scale(x, w)
        np.testing.assert_allclose(mean, [3.5, 3.0])
        np.testing.assert_allclose(scale, [np.sqrt(6.75), 1.0])
        np.testing.assert_array_equal(zero, [False, True])


class AdmissionAndTransformationTests(unittest.TestCase):
    def test_capture_has_one_target_row_per_attack_not_all_candidates(self):
        attacks, stats = construct_attacks(source_shaped_frame(), strict_source_counts=False)
        self.assertEqual(len(attacks), 2)
        self.assertEqual(sum(a.n for a in attacks), 7)
        self.assertEqual(stats["captures"], 1)
        self.assertEqual(stats["escapes"], 1)
        self.assertEqual([a.target_id for a in attacks], ["F1", "F1"])
        self.assertEqual(np.vstack([a.capture for a in attacks]).shape, (2, len(CAPTURE_FEATURES)))

    def test_complete_rank_ties_and_interaction_before_centering(self):
        frame = source_shaped_frame()
        frame.loc[2, "relpike_dis"] = frame.loc[1, "relpike_dis"]
        attacks, _ = construct_attacks(frame, strict_source_counts=False)
        first = attacks[0]
        np.testing.assert_allclose(first.choice[:, 1], [0.0, 0.75, 0.75])
        d = np.log1p(frame.loc[:2, "relpike_dis"].to_numpy(float))
        a = frame.loc[:2, "relpike_angle_abs"].to_numpy(float) / 180.0
        np.testing.assert_allclose(first.choice[:, 5], d * a)
        actual = center_choice(first.choice)[:, 5]
        wrong = (d - d.mean()) * (a - a.mean())
        self.assertGreater(np.max(np.abs(actual - wrong)), 0.01)

    def test_nonfinite_feature_stops_instead_of_dropping_alternative(self):
        frame = source_shaped_frame()
        frame.loc[0, "LDOD_log"] = np.nan
        with self.assertRaisesRegex(ValueError, "Nonfinite"):
            construct_attacks(frame, strict_source_counts=False)

    def test_duplicate_or_missing_target_stops(self):
        frame = source_shaped_frame()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            construct_attacks(pd.concat([frame, frame.iloc[[0]]]), strict_source_counts=False)
        frame.loc[1, "target"] = 0
        with self.assertRaisesRegex(ValueError, "other than one target"):
            construct_attacks(frame, strict_source_counts=False)


class CrossValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.attacks = synthetic_attacks()
        cls.scores, cls.candidates, cls.fits = cross_validate(cls.attacks, lambdas=(0.01,))

    def test_no_predator_leakage_and_complete_scoring_denominators(self):
        self.assertEqual(len(self.scores), len(self.attacks) * 8)
        self.assertEqual(len(self.candidates), sum(a.n for a in self.attacks) * 4)
        for fit in self.fits:
            self.assertNotIn(fit["heldout_pike"], fit["training_pikes"])
            self.assertEqual(fit["training_attacks"], 9)
            self.assertEqual(fit["heldout_attacks"], 3)
            np.testing.assert_allclose(list(fit["training_pike_weight_totals"].values()), np.full(3, 1 / 3))
        sums = self.candidates.groupby(["model", "pike", "batch", "trial", "attempt"])["probability"].sum()
        np.testing.assert_allclose(sums, 1.0, atol=1e-13)

    def test_changed_heldout_labels_and_features_do_not_change_fits_or_scalers(self):
        changed = [replace(a, target_index=(a.target_index + 1) % a.n,
                           success=1 - a.success, choice=a.choice * 3 + 12,
                           capture=a.capture * 2 + 8) if a.pike == "0" else a
                   for a in self.attacks]
        _, _, new_fits = cross_validate(changed, lambdas=(0.01,))
        before = [f for f in self.fits if f["heldout_pike"] == "0"]
        after = [f for f in new_fits if f["heldout_pike"] == "0"]
        self.assertEqual(before, after)

    def test_saved_candidate_probabilities_independently_recover_choice_losses(self):
        chosen = self.candidates.loc[self.candidates["is_target"].eq(1)].copy()
        keys = ["lambda", "model", "pike", "batch", "trial", "attempt"]
        merged = self.scores.loc[self.scores["endpoint"].eq("choice")].merge(chosen[keys + ["probability"]], on=keys)
        self.assertEqual(len(merged), 4 * len(self.attacks))
        np.testing.assert_allclose(merged["log_loss"], -np.log(merged["probability"]), atol=1e-13)
        target_capture = self.scores.loc[self.scores["endpoint"].eq("capture")]
        p, y = target_capture["capture_probability"], target_capture["success"]
        np.testing.assert_allclose(target_capture["log_loss"], -(y * np.log(p) + (1 - y) * np.log1p(-p)), atol=1e-13)

    def test_primary_and_secondary_summaries_use_equal_pike_means(self):
        summary, pike_scores = summarize(self.scores)
        self.assertEqual(len(summary["contrasts"]), 3)
        primary = next(c for c in summary["contrasts"] if c["primary"])
        pivot = pike_scores.loc[pike_scores["endpoint"].eq("choice")].pivot(index="pike", columns="model", values="log_loss")
        expected = (pivot["G"] - pivot["GC"]).mean()
        self.assertAlmostEqual(primary["equal_pike_mean_gain"], expected, places=13)
        self.assertEqual(len(primary["per_pike"]), 4)
        second, _ = summarize(self.scores)
        self.assertEqual(summary, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
