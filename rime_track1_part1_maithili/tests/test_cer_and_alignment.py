"""
Unit tests for CER, WER, and CTC posterior statistics services.
"""

import unittest
from rime_track1_part1_maithili.src.alignment.ctc_aligner import (
    normalize_for_cer,
    compute_levenshtein_distance,
    compute_cer,
    compute_wer,
    MMSMaithiliASRWrapper,
)


class TestCERAndAlignment(unittest.TestCase):

    def test_normalize_for_cer(self):
        raw = "  हम   अहाँक घर गेल छलहुँ।  ॥  "
        clean = normalize_for_cer(raw)
        self.assertEqual(clean, "हम अहाँक घर गेल छलहुँ")

        with_punct = "तोहर नाम की अछि? (हमरा कहू!)"
        clean_punct = normalize_for_cer(with_punct)
        self.assertEqual(clean_punct, "तोहर नाम की अछि हमरा कहू")

    def test_cer_identical(self):
        ref = "हम अहाँक घर गेल छलहुँ"
        hyp = "हम अहाँक घर गेल छलहुँ"
        res = compute_cer(ref, hyp)
        self.assertEqual(res["cer"], 0.0)
        self.assertEqual(res["edit_distance"], 0)
        self.assertEqual(res["substitutions"], 0)
        self.assertEqual(res["deletions"], 0)
        self.assertEqual(res["insertions"], 0)

    def test_cer_substitutions_and_insertions(self):
        ref = "कमल"  # 3 chars
        hyp = "कलम"
        res = compute_cer(ref, hyp)
        self.assertGreater(res["cer"], 0.0)
        self.assertEqual(res["ref_length"], 3)
        self.assertEqual(res["hyp_length"], 3)

    def test_cer_empty_reference(self):
        ref = ""
        hyp = "कुछ बोला"
        res = compute_cer(ref, hyp)
        self.assertEqual(res["cer"], 1.0)
        self.assertEqual(res["ref_length"], 0)
        self.assertGreater(res["hyp_length"], 0)

    def test_cer_null_inputs(self):
        res = compute_cer(None, "कुछ बोला")
        self.assertIsNone(res["cer"])
        self.assertEqual(res["status"], "missing_input")

    def test_wer_calculation(self):
        ref = "हम अहाँक घर गेल छलहुँ"
        hyp = "हम अहाँक स्कूल गेल छलहुँ"
        res = compute_wer(ref, hyp)
        self.assertEqual(res["word_edit_distance"], 1)
        self.assertEqual(res["ref_word_count"], 5)
        self.assertAlmostEqual(res["wer"], 0.20, places=2)

    def test_mms_wrapper_unloaded_safety_never_fabricates(self):
        wrapper = MMSMaithiliASRWrapper()
        # Ensure it returns explicit nulls and status, NEVER copying reference transcript or fabricating metrics
        res = wrapper.transcribe_audio(None)
        self.assertEqual(res["asr_status"], "model_not_loaded")
        self.assertIsNone(res["hypothesis"])
        self.assertIsNone(res["ctc_frame_max_posterior_mean"])


if __name__ == "__main__":
    unittest.main()
