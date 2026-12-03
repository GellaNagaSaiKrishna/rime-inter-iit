"""
Audio format validation and inspection utilities.
"""
import io
import wave
from pathlib import Path
from typing import Dict, Any, Union


def validate_wav_bytes(audio_bytes: bytes, expected_sr: int = 16000, expected_ch: int = 1) -> Dict[str, Any]:
    """
    Validates that raw audio bytes represent a valid 16kHz mono WAV file.
    Returns status dict with duration, sample rate, channels, and validity.
    """
    if not audio_bytes:
        return {"exists": False, "valid": False, "error": "Empty audio bytes"}

    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            channels = wf.getnchannels()
            sample_rate = wf.getframerate()
            n_frames = wf.getnframes()
            sampwidth = wf.getsampwidth()
            duration = round(n_frames / float(sample_rate), 4) if sample_rate > 0 else 0.0

            valid = (channels == expected_ch) and (sample_rate == expected_sr) and (duration > 0.0)
            return {
                "exists": True,
                "valid": valid,
                "channels": channels,
                "sample_rate": sample_rate,
                "duration_seconds": duration,
                "sample_width_bytes": sampwidth,
                "n_frames": n_frames,
                "error": None if valid else f"Format mismatch (ch={channels}, sr={sample_rate})"
            }
    except Exception as e:
        return {"exists": True, "valid": False, "error": str(e)}


def validate_wav_file(filepath: Union[str, Path], expected_sr: int = 16000, expected_ch: int = 1) -> Dict[str, Any]:
    """
    Validates that an audio file is a valid 16kHz mono WAV file.
    Returns status dict with duration, sample rate, channels, and validity.
    """
    path = Path(filepath)
    if not path.exists():
        return {"exists": False, "valid": False, "error": "File does not exist"}

    try:
        with wave.open(str(path), "rb") as wf:
            channels = wf.getnchannels()
            sample_rate = wf.getframerate()
            n_frames = wf.getnframes()
            sampwidth = wf.getsampwidth()
            duration = round(n_frames / float(sample_rate), 4) if sample_rate > 0 else 0.0

            valid = (channels == expected_ch) and (sample_rate == expected_sr) and (duration > 0.0)
            return {
                "exists": True,
                "valid": valid,
                "channels": channels,
                "sample_rate": sample_rate,
                "duration_seconds": duration,
                "sample_width_bytes": sampwidth,
                "n_frames": n_frames,
                "error": None if valid else f"Format mismatch (ch={channels}, sr={sample_rate})"
            }
    except Exception as e:
        return {"exists": True, "valid": False, "error": str(e)}
