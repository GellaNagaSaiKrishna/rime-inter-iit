"""
Unit tests for checkpoint validation and atomic operations.
"""

import tempfile
import unittest
from pathlib import Path
import pandas as pd

from rime_track1_part1_maithili.src.utils.checkpoint import (
    atomic_write_parquet,
    validate_checkpoint_chunk,
)


class TestCheckpoint(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dir_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_atomic_write_and_validation_pass(self):
        df = pd.DataFrame({
            "pair_id": ["pair_001", "pair_002", "pair_003"],
            "status": ["ok", "ok", "ok"],
            "score": [0.85, 0.90, 0.75],
        })
        target_path = self.dir_path / "chunk_000.parquet"
        atomic_write_parquet(df, target_path)

        self.assertTrue(target_path.exists())

        expected_ids = ["pair_001", "pair_002", "pair_003"]
        expected_cols = ["pair_id", "status", "score"]

        is_valid, err = validate_checkpoint_chunk(target_path, expected_ids, expected_cols, status_column="status")
        self.assertTrue(is_valid)
        self.assertIsNone(err)

    def test_validation_fails_on_row_count_mismatch(self):
        df = pd.DataFrame({
            "pair_id": ["pair_001", "pair_002"],
            "status": ["ok", "ok"],
        })
        target_path = self.dir_path / "chunk_short.parquet"
        atomic_write_parquet(df, target_path)

        expected_ids = ["pair_001", "pair_002", "pair_003"]
        is_valid, err = validate_checkpoint_chunk(target_path, expected_ids, ["pair_id", "status"])
        self.assertFalse(is_valid)
        self.assertIn("Row count mismatch", err)

    def test_validation_fails_on_duplicate_pair_id(self):
        df = pd.DataFrame({
            "pair_id": ["pair_001", "pair_001"],
            "status": ["ok", "ok"],
        })
        target_path = self.dir_path / "chunk_dup.parquet"
        atomic_write_parquet(df, target_path)

        expected_ids = ["pair_001", "pair_001"]
        is_valid, err = validate_checkpoint_chunk(target_path, expected_ids, ["pair_id", "status"])
        self.assertFalse(is_valid)
        self.assertIn("duplicate", err)

    def test_validation_fails_on_missing_column(self):
        df = pd.DataFrame({
            "pair_id": ["pair_001"],
            "status": ["ok"],
        })
        target_path = self.dir_path / "chunk_cols.parquet"
        atomic_write_parquet(df, target_path)

        is_valid, err = validate_checkpoint_chunk(target_path, ["pair_001"], ["pair_id", "status", "audio_lid_mai_prob"])
        self.assertFalse(is_valid)
        self.assertIn("Missing required columns", err)

    def test_validation_fails_on_null_status(self):
        df = pd.DataFrame({
            "pair_id": ["pair_001"],
            "status": [None],
        })
        target_path = self.dir_path / "chunk_null_status.parquet"
        atomic_write_parquet(df, target_path)

        is_valid, err = validate_checkpoint_chunk(target_path, ["pair_001"], ["pair_id", "status"], status_column="status")
        self.assertFalse(is_valid)
        self.assertIn("null status", err)


if __name__ == "__main__":
    unittest.main()
