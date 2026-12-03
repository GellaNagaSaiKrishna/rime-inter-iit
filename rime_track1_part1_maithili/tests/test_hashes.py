import unittest
import hashlib
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.utils.hashing import compute_file_sha256, compute_string_sha256


class TestHashes(unittest.TestCase):
    def test_compute_string_sha256(self):
        text = "Rime Track 1 Maithili"
        expected = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.assertEqual(compute_string_sha256(text), expected)

    def test_compute_file_sha256(self):
        with tempfile.NamedTemporaryFile(delete=False) as tf:
            tf.write(b"deterministic binary content")
            tpath = tf.name

        try:
            expected = hashlib.sha256(b"deterministic binary content").hexdigest()
            self.assertEqual(compute_file_sha256(tpath), expected)
        finally:
            Path(tpath).unlink()


if __name__ == "__main__":
    unittest.main()
