"""
Unit tests for lexical and morpho-syntactic marker extraction and Text LID.
"""

import unittest
from rime_track1_part1_maithili.src.language_id.lexical_markers import (
    extract_lexical_markers,
    normalize_devanagari_text,
    MAITHILI_DISTINCTIVE_MARKERS,
    SHARED_EASTERN_INDO_ARYAN_MARKERS,
    MAITHILI_MARKERS,
    HINDI_AUX_MARKERS,
)
from rime_track1_part1_maithili.src.language_id.lid_service import (
    score_text_lid,
    compute_prediction_entropy,
)


class TestLexicalMarkers(unittest.TestCase):

    def test_authentic_maithili_markers_tiering(self):
        # "हम अहाँक घर गेल छलहुँ" -> contains distinctive 'अहाँक', 'गेल', 'छलहुँ' and shared 'हम'
        text = "हम अहाँक घर गेल छलहुँ"
        result = extract_lexical_markers(text)

        self.assertEqual(result["total_word_count"], 5)
        self.assertGreaterEqual(result["maithili_distinctive_hits"], 3)
        self.assertEqual(result["shared_eia_hits"], 1)  # 'हम' is shared
        self.assertGreaterEqual(result["maithili_marker_hits"], 4)
        self.assertEqual(result["hindi_aux_marker_hits"], 0)
        self.assertFalse(result["has_hindi_ne_marker"])
        self.assertEqual(result["lexical_marker_ratio"], 1.0)
        self.assertIn("हम", result["maithili_markers_found"])
        self.assertIn("अहाँक", result["maithili_markers_found"])
        self.assertIn("गेल", result["maithili_markers_found"])
        self.assertIn("छलहुँ", result["maithili_markers_found"])

    def test_shared_marker_caution(self):
        # A sentence with ONLY shared markers ('हम अपने बात कहल')
        text = "हम अपने कहल"
        result = extract_lexical_markers(text)
        # 'हम' and 'अपने' are shared EIA markers
        self.assertGreaterEqual(result["shared_eia_hits"], 2)
        # Distinctive hits should be 0
        self.assertEqual(result["maithili_distinctive_hits"], 0)

    def test_hindi_contrastive_markers(self):
        # "उसने कहा कि वह जा रहा था" -> contains 'उसने', 'रहा', 'था'
        text = "उसने कहा कि वह जा रहा था"
        result = extract_lexical_markers(text)

        self.assertEqual(result["maithili_marker_hits"], 0)
        self.assertGreaterEqual(result["hindi_aux_marker_hits"], 3)
        self.assertEqual(result["lexical_marker_ratio"], 0.0)
        self.assertIn("उसने", result["hindi_markers_found"])
        self.assertIn("रहा", result["hindi_markers_found"])
        self.assertIn("था", result["hindi_markers_found"])

    def test_hindi_ergative_ne_detection(self):
        text_with_ne = "राम ने खाना खाया"
        result_with_ne = extract_lexical_markers(text_with_ne)
        self.assertTrue(result_with_ne["has_hindi_ne_marker"])
        self.assertIn("ने", result_with_ne["hindi_markers_found"])

        # Word containing 'ने' as substring but not standalone (e.g. अपने)
        text_apne = "अपने घर जाइत अछि"
        result_apne = extract_lexical_markers(text_apne)
        self.assertFalse(result_apne["has_hindi_ne_marker"])
        self.assertIn("अपने", result_apne["maithili_markers_found"])
        self.assertIn("अछि", result_apne["maithili_markers_found"])

    def test_mixed_language_code_switching(self):
        text = "हम उसका घर गया था"
        result = extract_lexical_markers(text)

        self.assertGreater(result["maithili_marker_hits"], 0)
        self.assertGreater(result["hindi_aux_marker_hits"], 0)
        self.assertGreater(result["lexical_marker_ratio"], 0.0)
        self.assertLess(result["lexical_marker_ratio"], 1.0)

    def test_empty_and_special_cases(self):
        empty_res = extract_lexical_markers("")
        self.assertEqual(empty_res["total_word_count"], 0)
        self.assertEqual(empty_res["maithili_marker_hits"], 0)
        self.assertEqual(empty_res["hindi_aux_marker_hits"], 0)
        self.assertEqual(empty_res["lexical_marker_ratio"], 0.5)

        none_res = extract_lexical_markers(None)
        self.assertEqual(none_res["total_word_count"], 0)

        punct_res = extract_lexical_markers("। , ! ? ... --")
        self.assertEqual(punct_res["total_word_count"], 0)


class TestTextLIDService(unittest.TestCase):

    def test_text_lid_scoring_maithili(self):
        text = "अहाँ कतय जा रहल छी हमहू अहाँक संग चलब"
        res = score_text_lid(text)
        self.assertEqual(res["text_lid_pred"], "mai")
        self.assertGreater(res["text_lid_confidence"], 0.5)
        self.assertFalse(res["is_code_switched"])

    def test_text_lid_scoring_hindi_does_not_artificially_spike(self):
        # A single 'ने' should not cause an arbitrary 0.95 spike without sufficient evidence
        text = "उसने बात कही"
        res = score_text_lid(text)
        self.assertEqual(res["text_lid_pred"], "hin")
        self.assertLessEqual(res["text_lid_confidence"], 0.90)

    def test_text_lid_code_switched(self):
        text = "हम तोहर बात सुनलहुँ लेकिन उसने मना कर दिया था"
        res = score_text_lid(text)
        self.assertTrue(res["is_code_switched"])
        self.assertIn(res["text_lid_pred"], ["mixed", "mai", "hin"])

    def test_text_lid_undetermined(self):
        text = "भारतवर्ष प्राचीन संस्कृति ज्ञान विज्ञान"
        res = score_text_lid(text)
        self.assertEqual(res["text_lid_pred"], "und")
        self.assertEqual(res["text_lid_confidence"], 0.5)


if __name__ == "__main__":
    unittest.main()
