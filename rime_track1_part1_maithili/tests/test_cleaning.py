import unittest
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.text.cleaning import apply_baseline_cleaning


class TestBaselineCleaning(unittest.TestCase):
    def test_drop_unintelligible(self):
        self.assertIsNone(apply_baseline_cleaning("ई बात [unintelligible] अछि"))
        self.assertIsNone(apply_baseline_cleaning("[INAUDIBLE] आवाज"))
        self.assertIsNone(apply_baseline_cleaning("<UNKNOWN_SEGMENT>"))

    def test_paired_angle_tags(self):
        cleaned = apply_baseline_cleaning("हमरा <laughter>हँसी</laughter> आबि रहल अछि")
        self.assertEqual(cleaned, "हमरा हँसी आबि रहल अछि")

    def test_single_tags(self):
        cleaned = apply_baseline_cleaning("नमस्कार <pause> आहाँ [breathing] केहन छी")
        self.assertEqual(cleaned, "नमस्कार आहाँ केहन छी")

    def test_curly_spellings(self):
        cleaned = apply_baseline_cleaning("हमार नाम {Name} मैथिली अछि")
        self.assertEqual(cleaned, "हमार नाम मैथिली अछि")

    def test_double_hyphens(self):
        cleaned = apply_baseline_cleaning("ई--बात--नीक अछि")
        self.assertEqual(cleaned, "ई बात नीक अछि")

    def test_empty_or_whitespace(self):
        self.assertIsNone(apply_baseline_cleaning("   "))
        self.assertIsNone(apply_baseline_cleaning("<pause>"))
        self.assertIsNone(apply_baseline_cleaning(None))


if __name__ == "__main__":
    unittest.main()
