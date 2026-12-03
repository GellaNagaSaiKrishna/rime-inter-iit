import unittest
import csv
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data.manifest import ManifestValidator


class TestManifestValidator(unittest.TestCase):
    def test_inspect_manifest(self):
        with tempfile.NamedTemporaryFile("w+", newline="", encoding="utf-8", delete=False) as tf:
            writer = csv.writer(tf)
            writer.writerow(["pair_id", "transcript", "audio_path", "audio_sha256"])
            writer.writerow(["pair_001", "मैथिली", "audio_store/001.wav", "hash1"])
            writer.writerow(["pair_002", "भाषा", "audio_store/002.wav", "hash2"])
            tpath = Path(tf.name)

        try:
            metrics, rows = ManifestValidator.inspect_manifest(tpath)
            self.assertEqual(metrics["row_count"], 2)
            self.assertTrue(metrics["is_sorted_by_pair_id"])
            self.assertTrue(metrics["all_pair_ids_unique"])
            self.assertTrue(metrics["all_audio_hashes_unique"])
            self.assertEqual(len(rows), 2)
        finally:
            tpath.unlink()


if __name__ == "__main__":
    unittest.main()
