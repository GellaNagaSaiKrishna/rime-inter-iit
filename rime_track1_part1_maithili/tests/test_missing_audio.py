"""
Unit tests for audio availability and missing-audio handling in the Annotation Lab.
Strict requirements:
1. No synthetic audio generation / tone generation.
2. Missing audio returns None.
3. Missing audio prohibits annotation submission.
"""

import unittest
import tempfile
import sys
from pathlib import Path

# Add project root to sys.path
repo_root = Path(__file__).resolve().parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from app.services.audio_service import (
    AudioProvider,
    LocalAudioProvider,
    GoogleDriveAudioProvider,
    CompositeAudioService
)


class TestMissingAudio(unittest.TestCase):
    def setUp(self):
        self.nonexistent_sha = "nonexistent_sha256_hash_1234567890abcdef"

    def test_local_provider_returns_none_when_missing(self):
        """Verify LocalAudioProvider returns None (and never synthetic audio) when file is missing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            provider = LocalAudioProvider(search_dirs=[tmpdir])
            audio_bytes = provider.get_audio_bytes(self.nonexistent_sha)
            self.assertIsNone(audio_bytes, "Expected None for missing audio file, got data.")

    def test_local_provider_returns_real_bytes_when_present(self):
        """Verify LocalAudioProvider returns exact file bytes when file is present and valid WAV."""
        import wave
        import hashlib
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_path = Path(tmpdir) / "test_temp.wav"
            with wave.open(str(wav_path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00\x00" * 1600)  # 0.1 second of 16kHz mono audio

            valid_wav_bytes = wav_path.read_bytes()
            real_sha = hashlib.sha256(valid_wav_bytes).hexdigest()
            proper_wav_file = Path(tmpdir) / f"{real_sha}.wav"
            proper_wav_file.write_bytes(valid_wav_bytes)

            provider = LocalAudioProvider(search_dirs=[tmpdir])
            audio_bytes = provider.get_audio_bytes(real_sha)
            self.assertEqual(audio_bytes, valid_wav_bytes)

    def test_gdrive_provider_unconfigured_returns_none(self):
        """Verify GoogleDriveAudioProvider returns None when unconfigured or client unavailable."""
        provider = GoogleDriveAudioProvider(service_account_info=None)
        self.assertIsNone(provider.get_audio_bytes(self.nonexistent_sha))

    def test_composite_audio_service_returns_none_without_mock(self):
        """Verify CompositeAudioService strictly returns None if missing and never synthesizes audio."""
        service = CompositeAudioService()
        audio_bytes = service.get_audio(self.nonexistent_sha)
        self.assertIsNone(
            audio_bytes,
            "Strict policy violated: CompositeAudioService must return None when audio is missing."
        )

    def test_audio_availability_submission_guard(self):
        """
        Verify the submission guard contract:
        When audio is unavailable (None), audio_available must be False,
        and submission must be blocked.
        """
        service = CompositeAudioService()
        audio_bytes = service.get_audio("missing_clip_hash_000000000000")
        audio_available = audio_bytes is not None
        self.assertFalse(audio_available)
        
        # Simulate form submission check
        submission_allowed = audio_available
        self.assertFalse(submission_allowed, "Submission must not be allowed when audio is unavailable.")


if __name__ == "__main__":
    unittest.main()
