import unittest
import tempfile
import wave
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.audio.validation import validate_wav_file


class TestAudioValidation(unittest.TestCase):
    def test_validate_wav_file(self):
        with tempfile.NamedTemporaryFile("wb", suffix=".wav", delete=False) as tf:
            tpath = tf.name

        try:
            with wave.open(tpath, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00\x00" * 16000)  # 1 second silence

            res = validate_wav_file(tpath, expected_sr=16000, expected_ch=1)
            self.assertTrue(res["valid"])
            self.assertEqual(res["channels"], 1)
            self.assertEqual(res["sample_rate"], 16000)
            self.assertEqual(res["duration_seconds"], 1.0)
        finally:
            Path(tpath).unlink()


if __name__ == "__main__":
    unittest.main()
