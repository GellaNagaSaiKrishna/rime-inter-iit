"""
Unit Tests for Deterministic Audio Diagnostics
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Tests all edge cases and guarantees:
1. Valid WAV input
2. Empty audio (0 bytes and 0 frames)
3. Silent audio (all zeros)
4. Corrupt audio (garbage payload)
5. Mono and stereo handling
6. Different sample rates (8kHz, 16kHz, 44.1kHz)
7. Clipping measurement accuracy
8. Duration calculation
9. Missing files handling
10. Deterministic repeated output
11. Error recording in batch processor
12. Identity preservation (pair_id, audio_sha256)
"""

import io
import os
import tempfile
import unittest
import wave
from pathlib import Path
import numpy as np
import soundfile as sf

from src.audio.diagnostics import (
    compute_audio_diagnostics_from_file,
    compute_audio_diagnostics_from_array,
    CLIPPING_THRESHOLD,
    DB_FLOOR
)
from src.audio.processor import AudioDiagnosticsProcessor


class TestAudioDiagnostics(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _create_synthetic_wav(
        self,
        filename: str,
        duration_sec: float = 1.0,
        sample_rate: int = 16000,
        channels: int = 1,
        frequency_hz: float = 440.0,
        amplitude: float = 0.5,
        clip_samples: int = 0
    ) -> Path:
        """Helper to create synthetic test WAV files."""
        filepath = self.test_dir / filename
        n_samples = int(duration_sec * sample_rate)
        t = np.linspace(0, duration_sec, n_samples, endpoint=False)

        # Pure tone plus minor harmonic
        sig = amplitude * np.sin(2 * np.pi * frequency_hz * t)

        # Inject artificial clipping if requested
        if clip_samples > 0:
            sig[:clip_samples] = 1.0

        if channels > 1:
            sig = np.column_stack([sig] * channels)

        sf.write(str(filepath), sig.astype(np.float32), sample_rate, subtype="PCM_16")
        return filepath

    def test_valid_wav_input(self):
        """1. Verify standard valid 16kHz mono WAV extraction."""
        path = self._create_synthetic_wav("valid_16k.wav", duration_sec=1.5, sample_rate=16000, channels=1)
        res = compute_audio_diagnostics_from_file(path, pair_id="pair_valid", audio_sha256="sha_valid_123")

        self.assertTrue(res["file_exists"])
        self.assertTrue(res["decoding_success"])
        self.assertEqual(res["status"], "ok")
        self.assertIsNone(res["error_message"])
        self.assertEqual(res["sample_rate"], 16000)
        self.assertEqual(res["channels"], 1)
        self.assertEqual(res["sample_count"], 24000)
        self.assertEqual(res["duration_sec"], 1.5)
        self.assertFalse(res["has_non_finite"])
        self.assertFalse(res["is_empty"])
        self.assertFalse(res["is_silent"])
        self.assertAlmostEqual(res["peak_amplitude"], 0.5, places=2)
        self.assertGreater(res["rms_energy"], 0.0)
        self.assertEqual(res["clipping_sample_count"], 0)
        self.assertEqual(res["clipping_fraction"], 0.0)
        self.assertIsNotNone(res["energy_spread_proxy_db"])
        self.assertIsNotNone(res["spectral_centroid_hz_mean"])

    def test_empty_audio_files(self):
        """2. Verify handling of 0-byte file and 0-frame WAV."""
        # A. 0-byte file
        empty_path = self.test_dir / "zero_bytes.wav"
        empty_path.touch()

        res_zero = compute_audio_diagnostics_from_file(empty_path)
        self.assertTrue(res_zero["file_exists"])
        self.assertFalse(res_zero["decoding_success"])
        self.assertEqual(res_zero["status"], "empty_file")
        self.assertTrue(res_zero["is_empty"])
        self.assertEqual(res_zero["sample_count"], 0)
        self.assertEqual(res_zero["duration_sec"], 0.0)

        # B. Valid WAV header with 0 audio frames
        zero_frames_path = self.test_dir / "zero_frames.wav"
        with wave.open(str(zero_frames_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(b"")

        res_frames = compute_audio_diagnostics_from_file(zero_frames_path)
        self.assertTrue(res_frames["file_exists"])
        self.assertTrue(res_frames["decoding_success"])
        self.assertEqual(res_frames["status"], "empty_audio")
        self.assertTrue(res_frames["is_empty"])
        self.assertEqual(res_frames["sample_count"], 0)
        self.assertEqual(res_frames["duration_sec"], 0.0)

    def test_silent_audio(self):
        """3. Verify detection and metrics on purely silent audio."""
        silent_path = self.test_dir / "silent.wav"
        n_samples = 16000
        zeros = np.zeros(n_samples, dtype=np.float32)
        sf.write(str(silent_path), zeros, 16000, subtype="PCM_16")

        res = compute_audio_diagnostics_from_file(silent_path)
        self.assertTrue(res["decoding_success"])
        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["is_silent"])
        self.assertEqual(res["peak_amplitude"], 0.0)
        self.assertEqual(res["peak_amplitude_dbfs"], DB_FLOOR)
        self.assertEqual(res["rms_energy"], 0.0)
        self.assertEqual(res["rms_dbfs"], DB_FLOOR)
        self.assertEqual(res["silence_fraction"], 1.0)
        self.assertEqual(res["speech_frame_ratio"], 0.0)

    def test_corrupt_audio(self):
        """4. Verify rejection of corrupted / non-audio data."""
        corrupt_path = self.test_dir / "corrupted.wav"
        with open(corrupt_path, "wb") as f:
            f.write(b"RIFF\x00\x00\x00\x00WAVEfmt \x10\x00\x00\x00GarbagePayloadInvalidBytes")

        res = compute_audio_diagnostics_from_file(corrupt_path)
        self.assertTrue(res["file_exists"])
        self.assertFalse(res["decoding_success"])
        self.assertEqual(res["status"], "corrupt_audio")
        self.assertIsNotNone(res["error_message"])
        self.assertIsNone(res["rms_energy"])
        self.assertIsNone(res["peak_amplitude"])

    def test_mono_and_stereo_handling(self):
        """5. Verify mono and stereo channel detection and downmixing."""
        # Mono
        p_mono = self._create_synthetic_wav("mono.wav", channels=1)
        res_m = compute_audio_diagnostics_from_file(p_mono)
        self.assertEqual(res_m["channels"], 1)

        # Stereo
        p_stereo = self._create_synthetic_wav("stereo.wav", channels=2)
        res_s = compute_audio_diagnostics_from_file(p_stereo)
        self.assertEqual(res_s["channels"], 2)
        self.assertTrue(res_s["decoding_success"])
        self.assertAlmostEqual(res_s["duration_sec"], 1.0, places=2)
        self.assertAlmostEqual(res_s["peak_amplitude"], 0.5, places=2)

    def test_different_sample_rates(self):
        """6. Verify feature extraction across different sample rates without silent resampling."""
        for sr in (8000, 16000, 44100):
            p = self._create_synthetic_wav(f"sr_{sr}.wav", duration_sec=1.0, sample_rate=sr)
            res = compute_audio_diagnostics_from_file(p)
            self.assertEqual(res["sample_rate"], sr)
            self.assertEqual(res["duration_sec"], 1.0)
            self.assertEqual(res["sample_count"], sr)

    def test_clipping_measurement(self):
        """7. Verify precise count and fraction of clipped samples."""
        n_samples = 10000
        n_clipped = 150
        p = self._create_synthetic_wav(
            "clipped.wav",
            duration_sec=1.0,
            sample_rate=10000,
            amplitude=0.5,
            clip_samples=n_clipped
        )
        res = compute_audio_diagnostics_from_file(p)
        self.assertEqual(res["clipping_sample_count"], n_clipped)
        expected_fraction = n_clipped / float(n_samples)
        self.assertAlmostEqual(res["clipping_fraction"], expected_fraction, places=4)

    def test_missing_files(self):
        """8. Verify graceful handling of non-existent files."""
        missing = self.test_dir / "does_not_exist_999.wav"
        res = compute_audio_diagnostics_from_file(missing, pair_id="pair_missing", audio_sha256="sha_missing")

        self.assertFalse(res["file_exists"])
        self.assertFalse(res["decoding_success"])
        self.assertEqual(res["status"], "missing_file")
        self.assertIn("File not found", res["error_message"])
        self.assertIsNone(res["rms_energy"])
        self.assertIsNone(res["duration_sec"])

    def test_deterministic_repeated_output(self):
        """9. Verify repeated diagnostic extraction produces bit-for-bit identical results."""
        p = self._create_synthetic_wav("deterministic.wav", duration_sec=2.0)
        res1 = compute_audio_diagnostics_from_file(p)
        res2 = compute_audio_diagnostics_from_file(p)

        self.assertEqual(res1, res2)

    def test_processor_manifest_and_identity_preservation(self):
        """10. Verify processor processes subset, preserves identity, handles missing files, and writes CSV."""
        # Create 2 valid audio files and 1 missing reference
        import hashlib
        p1 = self._create_synthetic_wav("clip1.wav", duration_sec=1.0)
        p2 = self._create_synthetic_wav("clip2.wav", duration_sec=2.0)

        with open(p1, "rb") as f:
            sha1 = hashlib.sha256(f.read()).hexdigest()
        with open(p2, "rb") as f:
            sha2 = hashlib.sha256(f.read()).hexdigest()
        sha3 = "3333333333333333333333333333333333333333333333333333333333333333"

        # Rename to sha256 filename convention
        target1 = self.test_dir / f"{sha1}.wav"
        target2 = self.test_dir / f"{sha2}.wav"
        p1.rename(target1)
        p2.rename(target2)

        # Write dummy manifest
        dummy_manifest = self.test_dir / "dummy_manifest.csv"
        with open(dummy_manifest, "w", encoding="utf-8") as f:
            f.write("pair_id,transcript,audio_path,audio_sha256\n")
            f.write(f"pair_001,पहिला वाक्य,{target1},{sha1}\n")
            f.write(f"pair_002,दोसर वाक्य,{target2},{sha2}\n")
            f.write(f"pair_003,तेसर वाक्य,/nonexistent/{sha3}.wav,{sha3}\n")

        proc_out_dir = self.test_dir / "proc_outputs"
        processor = AudioDiagnosticsProcessor(
            manifest_path=dummy_manifest,
            audio_search_dirs=[self.test_dir],
            output_dir=proc_out_dir,
            batch_name="test_proc"
        )

        summary = processor.process_records(resume=False, overwrite=True)

        self.assertEqual(summary["records_processed_this_run"], 3)
        self.assertEqual(summary["success_count"], 2)
        self.assertEqual(summary["missing_count"], 1)

        # Verify output CSV exists and contains all 3 rows with exact identity
        csv_file = proc_out_dir / "audio_diagnostics_test_proc.csv"
        self.assertTrue(csv_file.exists())

        import pandas as pd
        df = pd.read_csv(csv_file)
        self.assertEqual(len(df), 3)
        self.assertListEqual(list(df["pair_id"]), ["pair_001", "pair_002", "pair_003"])
        self.assertListEqual(list(df["audio_sha256"]), [sha1, sha2, sha3])
        self.assertListEqual(list(df["status"]), ["ok", "ok", "missing_file"])
        self.assertEqual(df.loc[df["pair_id"] == "pair_001", "duration_sec"].values[0], 1.0)
        self.assertEqual(df.loc[df["pair_id"] == "pair_002", "duration_sec"].values[0], 2.0)
        self.assertTrue(pd.isna(df.loc[df["pair_id"] == "pair_003", "duration_sec"].values[0]))

    def test_audio_sha256_verification_and_mismatch(self):
        """11. Verify exact audio SHA-256 calculation and hash mismatch enforcement."""
        p = self._create_synthetic_wav("hash_test.wav", duration_sec=1.0)
        
        # Calculate expected hash of created file
        import hashlib
        with open(p, "rb") as f:
            true_sha = hashlib.sha256(f.read()).hexdigest()

        # A. Correct expected hash matches -> status OK
        res_ok = compute_audio_diagnostics_from_file(
            file_path=p,
            pair_id="pair_match",
            audio_sha256=true_sha,
            expected_sha256=true_sha
        )
        self.assertEqual(res_ok["status"], "ok")
        self.assertTrue(res_ok["decoding_success"])
        self.assertEqual(res_ok["actual_audio_sha256"], true_sha)
        self.assertIsNotNone(res_ok["duration_sec"])

        # B. Incorrect expected hash -> status hash_mismatch, never decoded
        fake_sha = "0000000000000000000000000000000000000000000000000000000000000000"
        res_mismatch = compute_audio_diagnostics_from_file(
            file_path=p,
            pair_id="pair_mismatch",
            audio_sha256=fake_sha,
            expected_sha256=fake_sha
        )
        self.assertEqual(res_mismatch["status"], "hash_mismatch")
        self.assertFalse(res_mismatch["decoding_success"])
        self.assertEqual(res_mismatch["actual_audio_sha256"], true_sha)
        self.assertIn("Audio SHA-256 mismatch", res_mismatch["error_message"])
        self.assertIsNone(res_mismatch["duration_sec"])
        self.assertIsNone(res_mismatch["rms_energy"])

    def test_safe_resume_and_retry_behaviour(self):
        """12. Verify safe resume: only 'ok' is completed; missing/corrupt is retried without duplicates."""
        import hashlib
        p1 = self._create_synthetic_wav("retry_clip1.wav", duration_sec=1.0)
        with open(p1, "rb") as f:
            sha1 = hashlib.sha256(f.read()).hexdigest()
        p1.rename(self.test_dir / f"{sha1}.wav")

        sha2 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

        manifest_file = self.test_dir / "resume_test_manifest.csv"
        with open(manifest_file, "w", encoding="utf-8") as f:
            f.write("pair_id,transcript,audio_path,audio_sha256\n")
            f.write(f"pair_001,पहिला,{self.test_dir / f'{sha1}.wav'},{sha1}\n")
            f.write(f"pair_002,दोसर,{self.test_dir / f'{sha2}.wav'},{sha2}\n")

        out_dir = self.test_dir / "resume_proc_outputs"
        processor = AudioDiagnosticsProcessor(
            manifest_path=manifest_file,
            audio_search_dirs=[self.test_dir],
            output_dir=out_dir,
            batch_name="resume_batch"
        )

        # Run 1: pair_001 exists and succeeds; pair_002 is missing
        summary1 = processor.process_records(resume=True, overwrite=True)
        self.assertEqual(summary1["records_processed_this_run"], 2)
        self.assertEqual(summary1["success_count"], 1)
        self.assertEqual(summary1["missing_count"], 1)

        # Verify completed_pair_ids: only pair_001 should be completed!
        completed_ids = processor.get_completed_pair_ids()
        self.assertIn("pair_001", completed_ids)
        self.assertNotIn("pair_002", completed_ids)

        # Now create the audio file for pair_002
        p2 = self._create_synthetic_wav("retry_clip2.wav", duration_sec=2.0)
        # We need p2's content to match sha2
        # Let's adjust manifest sha2 to match p2
        with open(p2, "rb") as f:
            actual_sha2 = hashlib.sha256(f.read()).hexdigest()
        p2.rename(self.test_dir / f"{actual_sha2}.wav")

        # Update manifest to point to actual_sha2
        with open(manifest_file, "w", encoding="utf-8") as f:
            f.write("pair_id,transcript,audio_path,audio_sha256\n")
            f.write(f"pair_001,पहिला,{self.test_dir / f'{sha1}.wav'},{sha1}\n")
            f.write(f"pair_002,दोसर,{self.test_dir / f'{actual_sha2}.wav'},{actual_sha2}\n")

        # Run 2 with resume=True:
        # pair_001 is already 'ok' -> skipped!
        # pair_002 was 'missing_file' -> retried and succeeds!
        summary2 = processor.process_records(resume=True, overwrite=False)
        self.assertEqual(summary2["records_processed_this_run"], 1)
        self.assertEqual(summary2["success_count"], 1)
        self.assertEqual(summary2["missing_count"], 0)

        # Check final CSV: should have exactly 2 rows, 0 duplicate pair_ids, both status 'ok'
        import pandas as pd
        df = pd.read_csv(out_dir / "audio_diagnostics_resume_batch.csv")
        self.assertEqual(len(df), 2)
        self.assertListEqual(list(df["pair_id"]), ["pair_001", "pair_002"])
        self.assertListEqual(list(df["status"]), ["ok", "ok"])

    def test_non_finite_samples_detection(self):
        """13. Verify handling of NaN and Inf samples without crashing."""
        sr = 16000
        # Test with NaN
        sig_nan = np.zeros(sr, dtype=np.float32)
        sig_nan[100] = np.nan
        res_nan = compute_audio_diagnostics_from_array(sig_nan, sample_rate=sr)
        self.assertEqual(res_nan["status"], "non_finite_samples")
        self.assertTrue(res_nan["has_non_finite"])
        self.assertIsNone(res_nan["energy_spread_proxy_db"])
        self.assertNotIn("snr_estimate_db", res_nan)

        # Test with +Inf and -Inf
        sig_inf = np.zeros(sr, dtype=np.float32)
        sig_inf[200] = np.inf
        sig_inf[300] = -np.inf
        res_inf = compute_audio_diagnostics_from_array(sig_inf, sample_rate=sr)
        self.assertEqual(res_inf["status"], "non_finite_samples")
        self.assertTrue(res_inf["has_non_finite"])
        self.assertIsNone(res_inf["energy_spread_proxy_db"])
        self.assertNotIn("snr_estimate_db", res_inf)



if __name__ == "__main__":
    unittest.main()
