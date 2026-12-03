"""
Unit tests for the Part 1 contributed test set (100 held-out sentences).
"""

import csv
import re
import unittest
from pathlib import Path


class TestPart1ContributedSentences(unittest.TestCase):

    def setUp(self):
        self.csv_path = Path(__file__).resolve().parents[1] / "test_set/part1/inputs/sentences.csv"
        self.assertTrue(self.csv_path.exists(), f"Sentences file missing at {self.csv_path}")

    def test_schema_and_row_count(self):
        with open(self.csv_path, encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        header = rows[0]
        self.assertEqual(header, ["sentence_id", "text"], "Header must be ['sentence_id', 'text']")

        data_rows = rows[1:]
        self.assertEqual(len(data_rows), 100, "Must contain exactly 100 sentences")

    def test_sentence_word_limits_and_characters(self):
        with open(self.csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            seen_ids = set()
            for idx, r in enumerate(reader, start=1):
                sent_id = r["sentence_id"]
                text = r["text"].strip()

                # Unique ID check
                self.assertNotIn(sent_id, seen_ids, f"Duplicate sentence_id: {sent_id}")
                seen_ids.add(sent_id)

                # Word count check: 5-20 words
                words = re.findall(r"[\u0900-\u0963\u0970-\u097F]+|[a-zA-Z0-9]+", text)
                word_count = len(words)
                self.assertTrue(
                    5 <= word_count <= 20,
                    f"Sentence {sent_id} word count {word_count} violates 5-20 word limit: {text}",
                )

                # Devanagari presence check
                devanagari_chars = re.findall(r"[\u0900-\u097F]", text)
                self.assertGreater(
                    len(devanagari_chars), 5,
                    f"Sentence {sent_id} must be in Devanagari script: {text}",
                )


if __name__ == "__main__":
    unittest.main()
