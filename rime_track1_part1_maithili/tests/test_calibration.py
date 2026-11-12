"""
Unit tests for calibration and empirical evaluation framework.
"""

import unittest
import pandas as pd
import numpy as np

from rime_track1_part1_maithili.src.evaluation.calibration import (
    compute_wilson_score_interval,
    derive_annotation_correctness,
    compute_baseline_precision_report,
    compute_auc_roc,
    evaluate_signal_discriminative_power,
    simulate_operating_point,
)


class TestCalibration(unittest.TestCase):

    def test_wilson_score_interval_bounds(self):
        p, low, high = compute_wilson_score_interval(100, 100)
        self.assertEqual(p, 1.0)
        self.assertGreater(low, 0.95)
        self.assertEqual(high, 1.0)

        p0, low0, high0 = compute_wilson_score_interval(0, 100)
        self.assertEqual(p0, 0.0)
        self.assertEqual(low0, 0.0)
        self.assertLess(high0, 0.05)

        p50, low50, high50 = compute_wilson_score_interval(50, 100)
        self.assertEqual(p50, 0.5)
        self.assertTrue(0.40 < low50 < 0.50)
        self.assertTrue(0.50 < high50 < 0.60)

        # n <= 0 returns None
        self.assertIsNone(compute_wilson_score_interval(0, 0))

    def test_derive_annotation_correctness(self):
        # All pass -> CORRECT
        status, err = derive_annotation_correctness("Correct", "Clean and intelligible", "Maithili")
        self.assertEqual(status, "CORRECT")
        self.assertIsNone(err)

        # Audio fail -> INCORRECT, AUDIO_DEFECT
        status, err = derive_annotation_correctness("Correct", "Not clean or unintelligible", "Maithili")
        self.assertEqual(status, "INCORRECT")
        self.assertEqual(err, "AUDIO_DEFECT")

        # Transcript fail -> INCORRECT, TRANSCRIPT_MISMATCH
        status, err = derive_annotation_correctness("Incorrect", "Clean and intelligible", "Maithili")
        self.assertEqual(status, "INCORRECT")
        self.assertEqual(err, "TRANSCRIPT_MISMATCH")

        # Language Hindi -> INCORRECT, NON_MAITHILI
        status, err = derive_annotation_correctness("Correct", "Clean and intelligible", "Hindi")
        self.assertEqual(status, "INCORRECT")
        self.assertEqual(err, "NON_MAITHILI")

        # Mixed language -> MIXED_LANGUAGE (isolated category, not INCORRECT)
        status, err = derive_annotation_correctness("Correct", "Clean and intelligible", "Mixed Maithili-Hindi")
        self.assertEqual(status, "MIXED_LANGUAGE")
        self.assertEqual(err, "MIXED_LANGUAGE")

        # Any uncertain -> UNCERTAIN
        status, err = derive_annotation_correctness("Correct", "Uncertain", "Maithili")
        self.assertEqual(status, "UNCERTAIN")
        self.assertIsNone(err)

        # Missing inputs -> MISSING_LABEL (NEVER defaulted or converted to UNCERTAIN/INCORRECT!)
        status_none, _ = derive_annotation_correctness(None, "Clean", "Maithili")
        self.assertEqual(status_none, "MISSING_LABEL")

        status_nan, _ = derive_annotation_correctness(np.nan, "Clean", "Maithili")
        self.assertEqual(status_nan, "MISSING_LABEL")

    def test_baseline_precision_report_with_missing_and_complete_data(self):
        # Case 1: Empty or incomplete dataframe
        empty_report = compute_baseline_precision_report(pd.DataFrame())
        self.assertEqual(empty_report["status"], "pending_annotations")
        self.assertIsNone(empty_report["precision_resolved"])

        # Case 2: DataFrame with only missing annotations
        missing_df = pd.DataFrame([
            {"transcript_choice": None, "audio_choice": None, "language_choice": None},
        ])
        missing_report = compute_baseline_precision_report(missing_df)
        self.assertEqual(missing_report["status"], "pending_annotations")
        self.assertEqual(missing_report["missing_label_count"], 1)
        self.assertIsNone(missing_report["precision_resolved"])

        # Case 3: Valid annotations
        df = pd.DataFrame([
            {"transcript_choice": "Correct", "audio_choice": "Clean and intelligible", "language_choice": "Maithili"},
            {"transcript_choice": "Correct", "audio_choice": "Clean and intelligible", "language_choice": "Maithili"},
            {"transcript_choice": "Incorrect", "audio_choice": "Clean and intelligible", "language_choice": "Maithili"},
            {"transcript_choice": "Correct", "audio_choice": "Uncertain", "language_choice": "Maithili"},
        ])
        report = compute_baseline_precision_report(df)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["total_sample_count"], 4)
        self.assertEqual(report["completed_count"], 4)
        self.assertEqual(report["positive_count"], 2)
        self.assertEqual(report["negative_count"], 1)
        self.assertEqual(report["uncertain_count"], 1)

        # Lower bound: 2 / 4 = 0.50
        self.assertEqual(report["precision_lower_bound"][0], 0.50)
        # Upper bound: (2 + 1) / 4 = 0.75
        self.assertEqual(report["precision_upper_bound"][0], 0.75)
        # Resolved bound: 2 / (4 - 1) = 2/3 ≈ 0.6667
        self.assertAlmostEqual(report["precision_resolved"][0], 0.6667, places=2)

    def test_compute_auc_roc_single_class_never_returns_0_5(self):
        # Single class: all positive
        y_all_pos = np.array([1, 1, 1, 1])
        y_scores = np.array([0.1, 0.5, 0.7, 0.9])
        auc, status = compute_auc_roc(y_all_pos, y_scores)
        self.assertIsNone(auc)
        self.assertEqual(status, "insufficient_classes")

        # Single class: all negative
        y_all_neg = np.array([0, 0, 0, 0])
        auc_neg, status_neg = compute_auc_roc(y_all_neg, y_scores)
        self.assertIsNone(auc_neg)
        self.assertEqual(status_neg, "insufficient_classes")

        # Both classes present: perfect ranking
        y_both = np.array([0, 0, 1, 1])
        auc_valid, status_valid = compute_auc_roc(y_both, y_scores)
        self.assertEqual(status_valid, "ok")
        self.assertEqual(auc_valid, 1.0)

    def test_evaluate_signal_discriminative_power_direction_adjustment(self):
        # Lower-is-better signal (like CER)
        df = pd.DataFrame({
            "is_correct": [1, 1, 1, 0, 0, 0],
            "cer_signal": [0.05, 0.10, 0.15, 0.80, 0.75, 0.90],
        })
        res = evaluate_signal_discriminative_power(df, "cer_signal", ground_truth_column="is_correct", higher_is_better=False)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["auc_roc"], 1.0)
        # Raw correlation with correctness is negative (lower CER for correct)
        self.assertLess(res["raw_spearman_corr"], 0.0)
        # Direction-adjusted correlation is positive
        self.assertGreater(res["direction_adjusted_spearman_corr"], 0.0)

    def test_simulate_operating_point_partition_guard(self):
        df = pd.DataFrame({"is_correct": [1, 0, 1], "audio_lid_mai_prob": [0.9, 0.2, 0.8]})
        # Must fail when partition is not approved
        res_unapproved = simulate_operating_point(df, {"min_audio_lid_mai_prob": 0.8}, baseline_precision=0.60, partition_approved=False)
        self.assertEqual(res_unapproved["status"], "pending_partition")

        # Must fail when baseline precision is None (no annotations)
        res_no_prec = simulate_operating_point(df, {"min_audio_lid_mai_prob": 0.8}, baseline_precision=None, partition_approved=True)
        self.assertEqual(res_no_prec["status"], "pending_annotations")


if __name__ == "__main__":
    unittest.main()
