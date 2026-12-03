"""
Unit tests for AudioCacheManager, GoogleDriveAudioProvider, and CompositeAudioService caching.
"""

import unittest
import tempfile
import wave
import hashlib
import sys
import time
from pathlib import Path

# Add project root to sys.path
repo_root = Path(__file__).resolve().parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from app.services.audio_service import (
    AudioCacheManager,
    GoogleDriveAudioProvider,
    CompositeAudioService
)
from app.database.repository import AnnotationRepository
from app.database.connection import DatabaseConnection


def generate_sample_wav_bytes(duration_sec: float = 0.1, sample_rate: int = 16000) -> tuple:
    """Generates a valid 16kHz mono WAV payload and its SHA-256."""
    with tempfile.NamedTemporaryFile("wb", suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            n_frames = int(sample_rate * duration_sec)
            wf.writeframes(b"\x00\x00" * n_frames)
        data = Path(tmp.name).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        return data, sha


class TestAudioCacheAndDrive(unittest.TestCase):
    def test_cache_put_and_get_valid_wav(self):
        """Verify AudioCacheManager correctly caches and retrieves valid WAV files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AudioCacheManager(cache_dir=Path(tmpdir), max_size_mb=10)
            data, sha = generate_sample_wav_bytes()

            # Cache miss before put
            self.assertIsNone(cache.get_audio_bytes(sha))

            # Put and cache hit
            success = cache.put_audio_bytes(sha, data)
            self.assertTrue(success)
            cached_data = cache.get_audio_bytes(sha)
            self.assertEqual(cached_data, data)

    def test_cache_rejects_corrupted_payload(self):
        """Verify AudioCacheManager rejects invalid WAV data and hash mismatches."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AudioCacheManager(cache_dir=Path(tmpdir), max_size_mb=10)
            data, sha = generate_sample_wav_bytes()

            # Mismatched SHA
            fake_sha = "ffff" * 16
            success = cache.put_audio_bytes(fake_sha, data)
            self.assertFalse(success)
            self.assertIsNone(cache.get_audio_bytes(fake_sha))

            # Non-WAV data
            junk_data = b"NOT_A_WAV_FILE"
            junk_sha = hashlib.sha256(junk_data).hexdigest()
            success = cache.put_audio_bytes(junk_sha, junk_data)
            self.assertFalse(success)

    def test_cache_lru_eviction(self):
        """Verify AudioCacheManager evicts oldest files when capacity is exceeded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            data1, sha1 = generate_sample_wav_bytes(duration_sec=0.1)
            data2, sha2 = generate_sample_wav_bytes(duration_sec=0.11)

            cache = AudioCacheManager(cache_dir=Path(tmpdir), max_size_mb=1)
            # Set byte capacity so only one file can fit at a time
            cache.max_size_bytes = int(len(data1) * 1.2)

            # Store file 1
            cache.put_audio_bytes(sha1, data1)
            self.assertIsNotNone(cache.get_audio_bytes(sha1))

            time.sleep(0.05)
            # Store file 2 (exceeds byte limit, should evict file 1)
            cache.put_audio_bytes(sha2, data2)
            self.assertIsNotNone(cache.get_audio_bytes(sha2))
            self.assertIsNone(cache.get_audio_bytes(sha1), "Oldest file should have been evicted by LRU.")

    def test_drive_file_id_database_caching(self):
        """Verify drive_file_index SQLite table persists and resolves file IDs."""
        with tempfile.NamedTemporaryFile(suffix=".db") as tmp_db:
            db = DatabaseConnection(sqlite_path=tmp_db.name)
            db.init_schema()
            repo = AnnotationRepository(db=db)

            test_sha = "abcd" * 16
            test_file_id = "1A2B3C4D5E6F7G8H9I0J"

            # Initially missing
            self.assertIsNone(repo.get_drive_file_id(test_sha))

            # Save and retrieve
            repo.save_drive_file_id(test_sha, test_file_id, size_bytes=12345)
            self.assertEqual(repo.get_drive_file_id(test_sha), test_file_id)

            # Bulk save
            records = [
                ("1111" * 16, "FILE_ID_1", 100),
                ("2222" * 16, "FILE_ID_2", 200),
            ]
            repo.bulk_save_drive_file_ids(records)
            self.assertEqual(repo.get_drive_file_id("1111" * 16), "FILE_ID_1")
            self.assertEqual(repo.get_drive_file_id("2222" * 16), "FILE_ID_2")
            self.assertEqual(repo.get_indexed_drive_file_count(), 3)


if __name__ == "__main__":
    unittest.main()
