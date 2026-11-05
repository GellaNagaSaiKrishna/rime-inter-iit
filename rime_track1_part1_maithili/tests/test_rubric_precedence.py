"""
Unit Tests for Human Annotation Rubric Precedence Logic
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)
"""

import unittest
from src.annotation.rubric import (
    TranscriptCorrectness,
    AudioQuality,
    LanguageID,
    OverallCorrectness,
    derive_overall_correctness
)
from src.annotation.metrics import compute_annotation_statistics


class TestRubricPrecedence(unittest.TestCase):
    def test_prompt_table_combinations(self):
        """Verify the exact combinations specified in the master prompt table."""
        # 1. Correct | Clean | Maithili -> CORRECT
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.CORRECT,
                AudioQuality.CLEAN,
                LanguageID.MAITHILI
            ),
            OverallCorrectness.CORRECT
        )

        # 2. Correct | Clean | Mixed -> MIXED_LANGUAGE
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.CORRECT,
                AudioQuality.CLEAN,
                LanguageID.MIXED
            ),
            OverallCorrectness.MIXED_LANGUAGE
        )

        # 3. Incorrect | Clean | Mixed -> INCORRECT
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.INCORRECT,
                AudioQuality.CLEAN,
                LanguageID.MIXED
            ),
            OverallCorrectness.INCORRECT
        )

        # 4. Correct | Poor | Mixed -> INCORRECT
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.CORRECT,
                AudioQuality.NOT_CLEAN,
                LanguageID.MIXED
            ),
            OverallCorrectness.INCORRECT
        )

        # 5. Uncertain | Clean | Hindi -> INCORRECT
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.UNCERTAIN,
                AudioQuality.CLEAN,
                LanguageID.HINDI
            ),
            OverallCorrectness.INCORRECT
        )

        # 6. Correct | Uncertain | Maithili -> UNCERTAIN
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.CORRECT,
                AudioQuality.UNCERTAIN,
                LanguageID.MAITHILI
            ),
            OverallCorrectness.UNCERTAIN
        )

        # 7. Uncertain | Clean | Maithili -> UNCERTAIN
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.UNCERTAIN,
                AudioQuality.CLEAN,
                LanguageID.MAITHILI
            ),
            OverallCorrectness.UNCERTAIN
        )

        # 8. Correct | Clean | Hindi -> INCORRECT
        self.assertEqual(
            derive_overall_correctness(
                TranscriptCorrectness.CORRECT,
                AudioQuality.CLEAN,
                LanguageID.HINDI
            ),
            OverallCorrectness.INCORRECT
        )

    def test_string_inputs_accepted(self):
        """Verify that string inputs matching enum values work interchangeably."""
        self.assertEqual(
            derive_overall_correctness("correct", "clean_and_intelligible", "maithili"),
            OverallCorrectness.CORRECT
        )
        self.assertEqual(
            derive_overall_correctness("correct", "clean_and_intelligible", "mixed_maithili_hindi"),
            OverallCorrectness.MIXED_LANGUAGE
        )
        self.assertEqual(
            derive_overall_correctness("incorrect", "clean_and_intelligible", "maithili"),
            OverallCorrectness.INCORRECT
        )
        self.assertEqual(
            derive_overall_correctness("uncertain", "uncertain", "maithili"),
            OverallCorrectness.UNCERTAIN
        )

    def test_all_45_combinations_exhaustive(self):
        """Exhaustively verify all 3 * 3 * 5 = 45 possible label combinations."""
        transcripts = list(TranscriptCorrectness)
        audios = list(AudioQuality)
        languages = list(LanguageID)

        self.assertEqual(len(transcripts), 3)
        self.assertEqual(len(audios), 3)
        self.assertEqual(len(languages), 5)

        total_combinations = 0
        correct_count = 0
        mixed_count = 0
        incorrect_count = 0
        uncertain_count = 0

        for t in transcripts:
            for a in audios:
                for l in languages:
                    total_combinations += 1
                    res = derive_overall_correctness(t, a, l)
                    self.assertIsInstance(res, OverallCorrectness)

                    # 1. Exactly ONE combination can be CORRECT: (Correct, Clean, Maithili)
                    if res == OverallCorrectness.CORRECT:
                        self.assertEqual(t, TranscriptCorrectness.CORRECT)
                        self.assertEqual(a, AudioQuality.CLEAN)
                        self.assertEqual(l, LanguageID.MAITHILI)
                        correct_count += 1

                    # 2. Exactly ONE combination can be MIXED_LANGUAGE: (Correct, Clean, Mixed)
                    elif res == OverallCorrectness.MIXED_LANGUAGE:
                        self.assertEqual(t, TranscriptCorrectness.CORRECT)
                        self.assertEqual(a, AudioQuality.CLEAN)
                        self.assertEqual(l, LanguageID.MIXED)
                        mixed_count += 1

                    # 3. If any explicit failure occurs: MUST be INCORRECT
                    elif res == OverallCorrectness.INCORRECT:
                        is_expected_fail = (
                            t == TranscriptCorrectness.INCORRECT or
                            a == AudioQuality.NOT_CLEAN or
                            l in (LanguageID.HINDI, LanguageID.OTHER) or
                            (l == LanguageID.MIXED and not (t == TranscriptCorrectness.CORRECT and a == AudioQuality.CLEAN))
                        )
                        self.assertTrue(is_expected_fail)
                        incorrect_count += 1

                    # 4. Otherwise, must be UNCERTAIN
                    elif res == OverallCorrectness.UNCERTAIN:
                        self.assertTrue(l == LanguageID.MAITHILI or (l == LanguageID.UNCERTAIN and t != TranscriptCorrectness.INCORRECT and a != AudioQuality.NOT_CLEAN))
                        self.assertTrue(t == TranscriptCorrectness.UNCERTAIN or a == AudioQuality.UNCERTAIN or l == LanguageID.UNCERTAIN)
                        uncertain_count += 1

        self.assertEqual(total_combinations, 45)
        self.assertEqual(correct_count, 1)
        self.assertEqual(mixed_count, 1)
        self.assertEqual(incorrect_count, 36)
        self.assertEqual(uncertain_count, 7)

    def test_metrics_calculation(self):
        """Verify precision bounds and uncertainty rate calculation."""
        outcomes = [
            OverallCorrectness.CORRECT,
            OverallCorrectness.CORRECT,
            OverallCorrectness.INCORRECT,
            OverallCorrectness.MIXED_LANGUAGE,
            OverallCorrectness.UNCERTAIN,
        ]
        stats = compute_annotation_statistics(outcomes)
        self.assertEqual(stats["total_count"], 5)
        self.assertEqual(stats["correct_count"], 2)
        self.assertEqual(stats["incorrect_count"], 1)
        self.assertEqual(stats["mixed_language_count"], 1)
        self.assertEqual(stats["uncertain_count"], 1)
        self.assertEqual(stats["resolved_count"], 4)

        # Pessimistic: 2 / 5 = 0.4
        self.assertEqual(stats["pessimistic_precision"], 0.4)
        # Optimistic: (2 + 1) / 5 = 0.6
        self.assertEqual(stats["optimistic_precision"], 0.6)
        # Resolved: 2 / 4 = 0.5
        self.assertEqual(stats["resolved_precision"], 0.5)
        # Uncertainty rate: 1 / 5 = 20%
        self.assertEqual(stats["uncertainty_rate_pct"], 20.0)
        self.assertIsNotNone(stats["sampling_warning"])


if __name__ == "__main__":
    unittest.main()
