"""
Deterministic Audio Feature Extraction and Diagnostics
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Provides lightweight, fully deterministic audio feature extraction covering:
- Audio integrity (decoding, sample rate, channels, non-finite detection, silence/empty)
- Duration and signal diagnostics (peak, RMS, clipping fraction, energy percentiles)
- Temporal and silence structure (pause count, longest pause, silence fraction, speech activity)
- Exploratory acoustic diagnostics (energy spread proxy, zero-crossing rate, spectral centroid, rolloff, flatness)

IMPORTANT NOTICE:
Acoustic measurements (e.g. energy_spread_proxy_db, spectral_centroid) are exploratory descriptive
heuristics. They are NOT validated ground-truth measures of speech recording quality.
Specifically, energy_spread_proxy_db measures the quantile energy spread (p90 - p10 frame dBFS),
which serves as a dynamic range proxy and is NOT a true Signal-to-Noise Ratio (SNR) measurement.
"""

import hashlib
import io
import math
import wave
from pathlib import Path
from typing import Dict, Any, Optional, Union, Tuple
import numpy as np
import soundfile as sf


# Digital floor constant to prevent log(0)
EPSILON = 1e-12
DB_FLOOR = -120.0
CLIPPING_THRESHOLD = 0.999
SILENCE_THRESHOLD_DBFS = -45.0
PAUSE_MIN_DURATION_SEC = 0.250  # 250ms minimum for pause segmentation


def compute_audio_diagnostics_from_array(
    audio: np.ndarray,
    sample_rate: int,
    original_channels: int = 1
) -> Dict[str, Any]:
    """
    Computes deterministic audio features from an in-memory numpy array.

    Args:
        audio: 1D or 2D numpy array containing audio samples (float32 or float64 in range [-1.0, 1.0]).
        sample_rate: Sampling frequency in Hz.
        original_channels: Number of channels in the source file before any mono downmix.

    Returns:
        Dict of computed diagnostic metrics.
    """
    if audio is None or len(audio) == 0:
        return {
            "decoding_success": True,
            "status": "empty_audio",
            "error_message": "Audio array has 0 samples",
            "sample_rate": sample_rate,
            "channels": original_channels,
            "sample_count": 0,
            "duration_sec": 0.0,
            "has_non_finite": False,
            "is_empty": True,
            "is_silent": True,
            "peak_amplitude": 0.0,
            "peak_amplitude_dbfs": DB_FLOOR,
            "rms_energy": 0.0,
            "rms_dbfs": DB_FLOOR,
            "clipping_sample_count": 0,
            "clipping_fraction": 0.0,
            "energy_p10_dbfs": None,
            "energy_p50_dbfs": None,
            "energy_p90_dbfs": None,
            "dynamic_range_db": None,
            "silence_fraction": 1.0,
            "pause_count": 0,
            "longest_pause_sec": 0.0,
            "total_pause_duration_sec": 0.0,
            "speech_frame_ratio": 0.0,
            "energy_spread_proxy_db": None,
            "frame_rms_mean": None,
            "frame_rms_std": None,
            "zero_crossing_rate_mean": None,
            "zero_crossing_rate_std": None,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        }

    # Handle multi-channel arrays: average across channels for 1D analysis
    if audio.ndim == 2:
        channels = audio.shape[1]
        mono_audio = np.mean(audio, axis=1)
    else:
        channels = original_channels
        mono_audio = audio

    sample_count = len(mono_audio)
    duration_sec = round(sample_count / float(sample_rate), 4) if sample_rate > 0 else 0.0

    # Non-finite check (NaN / Inf)
    has_non_finite = bool(np.isnan(mono_audio).any() or np.isinf(mono_audio).any())
    if has_non_finite:
        return {
            "decoding_success": True,
            "status": "non_finite_samples",
            "error_message": "Audio contains NaN or Inf values",
            "sample_rate": sample_rate,
            "channels": channels,
            "sample_count": sample_count,
            "duration_sec": duration_sec,
            "has_non_finite": True,
            "is_empty": False,
            "is_silent": None,
            "peak_amplitude": None,
            "peak_amplitude_dbfs": None,
            "rms_energy": None,
            "rms_dbfs": None,
            "clipping_sample_count": None,
            "clipping_fraction": None,
            "energy_p10_dbfs": None,
            "energy_p50_dbfs": None,
            "energy_p90_dbfs": None,
            "dynamic_range_db": None,
            "silence_fraction": None,
            "pause_count": None,
            "longest_pause_sec": None,
            "total_pause_duration_sec": None,
            "speech_frame_ratio": None,
            "energy_spread_proxy_db": None,
            "frame_rms_mean": None,
            "frame_rms_std": None,
            "zero_crossing_rate_mean": None,
            "zero_crossing_rate_std": None,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        }

    # Cast to float64 for stable accumulation
    samples = mono_audio.astype(np.float64)

    # 1. Peak & RMS
    abs_samples = np.abs(samples)
    peak_amplitude = float(np.max(abs_samples))
    peak_amplitude_dbfs = float(np.clip(20.0 * np.log10(peak_amplitude + EPSILON), DB_FLOOR, 0.0))

    mean_square = float(np.mean(samples ** 2))
    rms_energy = float(math.sqrt(mean_square))
    rms_dbfs = float(np.clip(20.0 * np.log10(rms_energy + EPSILON), DB_FLOOR, 0.0))

    is_silent = bool(peak_amplitude < 1e-5 or rms_energy < 1e-5)

    # 2. Clipping measurement
    clipping_mask = abs_samples >= CLIPPING_THRESHOLD
    clipping_sample_count = int(np.sum(clipping_mask))
    clipping_fraction = float(clipping_sample_count / sample_count)

    # Frame-level analysis (25ms window, 10ms hop)
    frame_len = int(round(0.025 * sample_rate))
    frame_hop = int(round(0.010 * sample_rate))

    # Guard for clips shorter than a single frame
    if sample_count < frame_len or frame_hop <= 0:
        return {
            "decoding_success": True,
            "status": "ok",
            "error_message": None,
            "sample_rate": sample_rate,
            "channels": channels,
            "sample_count": sample_count,
            "duration_sec": duration_sec,
            "has_non_finite": False,
            "is_empty": False,
            "is_silent": is_silent,
            "peak_amplitude": round(peak_amplitude, 6),
            "peak_amplitude_dbfs": round(peak_amplitude_dbfs, 2),
            "rms_energy": round(rms_energy, 6),
            "rms_dbfs": round(rms_dbfs, 2),
            "clipping_sample_count": clipping_sample_count,
            "clipping_fraction": round(clipping_fraction, 6),
            "energy_p10_dbfs": round(rms_dbfs, 2),
            "energy_p50_dbfs": round(rms_dbfs, 2),
            "energy_p90_dbfs": round(rms_dbfs, 2),
            "dynamic_range_db": 0.0,
            "silence_fraction": 1.0 if is_silent else 0.0,
            "pause_count": 0,
            "longest_pause_sec": 0.0,
            "total_pause_duration_sec": 0.0,
            "speech_frame_ratio": 0.0 if is_silent else 1.0,
            "energy_spread_proxy_db": 0.0,
            "frame_rms_mean": round(rms_energy, 6),
            "frame_rms_std": 0.0,
            "zero_crossing_rate_mean": 0.0,
            "zero_crossing_rate_std": 0.0,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        }

    # Strided frame windowing (vectorized)
    frames = np.lib.stride_tricks.sliding_window_view(samples, frame_len)[::frame_hop]
    n_frames = len(frames)

    # Frame RMS and dBFS
    frame_means_sq = np.mean(frames ** 2, axis=-1)
    frame_rms = np.sqrt(frame_means_sq)
    frame_dbfs = np.clip(20.0 * np.log10(frame_rms + EPSILON), DB_FLOOR, 0.0)

    # 3. Energy Distribution
    energy_p10 = float(np.percentile(frame_dbfs, 10))
    energy_p50 = float(np.percentile(frame_dbfs, 50))
    energy_p90 = float(np.percentile(frame_dbfs, 90))
    dynamic_range_db = float(max(0.0, energy_p90 - energy_p10))

    # 4. Silence & Speech Fraction
    # A frame is considered silence if below SILENCE_THRESHOLD_DBFS (-45 dBFS)
    silence_mask = frame_dbfs < SILENCE_THRESHOLD_DBFS
    silence_frames_count = int(np.sum(silence_mask))
    silence_fraction = float(silence_frames_count / n_frames)

    # Speech frame threshold: adaptive relative to noise floor (p10 + 10dB) or fixed gate (-45dB)
    speech_threshold_db = max(SILENCE_THRESHOLD_DBFS, energy_p10 + 10.0)
    speech_mask = frame_dbfs >= speech_threshold_db
    speech_frame_ratio = float(np.sum(speech_mask) / n_frames)

    # 5. Pause Segmentation (consecutive silence frames >= PAUSE_MIN_DURATION_SEC)
    frame_step_sec = frame_hop / float(sample_rate)
    min_pause_frames = int(math.ceil(PAUSE_MIN_DURATION_SEC / frame_step_sec))

    pause_durations = []
    current_silence_run = 0
    for is_sil in silence_mask:
        if is_sil:
            current_silence_run += 1
        else:
            if current_silence_run >= min_pause_frames:
                pause_durations.append(current_silence_run * frame_step_sec)
            current_silence_run = 0
    if current_silence_run >= min_pause_frames:
        pause_durations.append(current_silence_run * frame_step_sec)

    pause_count = len(pause_durations)
    longest_pause_sec = float(max(pause_durations)) if pause_durations else 0.0
    total_pause_duration_sec = float(sum(pause_durations)) if pause_durations else 0.0

    # 6. Zero Crossing Rate (ZCR)
    # ZCR = fraction of sign changes in each frame
    sign_changes = np.abs(np.diff(np.signbit(frames), axis=-1))
    zcr_per_frame = np.mean(sign_changes, axis=-1)
    zcr_mean = float(np.mean(zcr_per_frame))
    zcr_std = float(np.std(zcr_per_frame))

    # 7. Spectral Measurements via FFT
    # Window frames with Hanning window to avoid spectral leakage
    hanning_win = np.hanning(frame_len)
    windowed_frames = frames * hanning_win
    fft_magnitudes = np.abs(np.fft.rfft(windowed_frames, axis=-1))
    freqs = np.fft.rfftfreq(frame_len, 1.0 / sample_rate)

    mag_sums = np.sum(fft_magnitudes, axis=-1)
    safe_mag_sums = mag_sums + EPSILON

    # Spectral Centroid: weighted average of frequencies
    centroids = np.sum(fft_magnitudes * freqs, axis=-1) / safe_mag_sums
    # Restrict spectral stats to non-silent frames if present, else all frames
    active_frames = ~silence_mask
    if np.any(active_frames):
        active_centroids = centroids[active_frames]
        active_mags = fft_magnitudes[active_frames]
    else:
        active_centroids = centroids
        active_mags = fft_magnitudes

    centroid_mean = float(np.mean(active_centroids))
    centroid_std = float(np.std(active_centroids))

    # Spectral Rolloff: frequency below which 85% of magnitude energy lies
    cumsum_mags = np.cumsum(active_mags, axis=-1)
    total_mags = cumsum_mags[:, -1:]
    rolloff_threshold = 0.85 * total_mags
    rolloff_indices = np.argmax(cumsum_mags >= rolloff_threshold, axis=-1)
    rolloff_freqs = freqs[rolloff_indices]
    rolloff_mean = float(np.mean(rolloff_freqs))

    # Spectral Flatness: geometric mean / arithmetic mean of power spectrum
    power_mags = active_mags ** 2 + EPSILON
    log_power = np.log(power_mags)
    geom_mean = np.exp(np.mean(log_power, axis=-1))
    arith_mean = np.mean(power_mags, axis=-1)
    flatness_per_frame = geom_mean / (arith_mean + EPSILON)
    flatness_mean = float(np.clip(np.mean(flatness_per_frame), 0.0, 1.0))

    # 8. Energy Spread Proxy: difference between p90 (speech peaks) and p10 (noise floor)
    # NOT a true acoustic SNR measurement; represents the frame dynamic range / quantile spread in dB.
    energy_spread_proxy_db = float(dynamic_range_db)

    return {
        "decoding_success": True,
        "status": "ok",
        "error_message": None,
        "sample_rate": int(sample_rate),
        "channels": int(channels),
        "sample_count": int(sample_count),
        "duration_sec": round(duration_sec, 4),
        "has_non_finite": False,
        "is_empty": False,
        "is_silent": is_silent,
        "peak_amplitude": round(peak_amplitude, 6),
        "peak_amplitude_dbfs": round(peak_amplitude_dbfs, 2),
        "rms_energy": round(rms_energy, 6),
        "rms_dbfs": round(rms_dbfs, 2),
        "clipping_sample_count": clipping_sample_count,
        "clipping_fraction": round(clipping_fraction, 6),
        "energy_p10_dbfs": round(energy_p10, 2),
        "energy_p50_dbfs": round(energy_p50, 2),
        "energy_p90_dbfs": round(energy_p90, 2),
        "dynamic_range_db": round(dynamic_range_db, 2),
        "silence_fraction": round(silence_fraction, 4),
        "pause_count": pause_count,
        "longest_pause_sec": round(longest_pause_sec, 4),
        "total_pause_duration_sec": round(total_pause_duration_sec, 4),
        "speech_frame_ratio": round(speech_frame_ratio, 4),
        "energy_spread_proxy_db": round(energy_spread_proxy_db, 2),
        "frame_rms_mean": round(float(np.mean(frame_rms)), 6),
        "frame_rms_std": round(float(np.std(frame_rms)), 6),
        "zero_crossing_rate_mean": round(zcr_mean, 6),
        "zero_crossing_rate_std": round(zcr_std, 6),
        "spectral_centroid_hz_mean": round(centroid_mean, 2),
        "spectral_centroid_hz_std": round(centroid_std, 2),
        "spectral_rolloff_hz_mean": round(rolloff_mean, 2),
        "spectral_flatness_mean": round(flatness_mean, 6),
    }


def compute_audio_diagnostics_from_file(
    file_path: Union[str, Path],
    pair_id: Optional[str] = None,
    audio_sha256: Optional[str] = None,
    expected_sha256: Optional[str] = None
) -> Dict[str, Any]:
    """
    Safely inspects an audio file on disk, verifies its SHA-256 checksum,
    decodes it without resampling, and returns a complete diagnostic record.

    Args:
        file_path: Path to the WAV audio file.
        pair_id: Optional dataset pair_id for manifest identity preservation.
        audio_sha256: Optional SHA-256 hash string for identity preservation.
        expected_sha256: Optional expected SHA-256 hash to strictly enforce.

    Returns:
        Dict conforming to the audio diagnostics schema.
    """
    path = Path(file_path)
    target_sha = expected_sha256 or audio_sha256
    base_info = {
        "pair_id": pair_id or path.stem,
        "audio_sha256": target_sha or (path.stem if len(path.stem) == 64 else None),
        "actual_audio_sha256": None,
        "audio_path": str(path),
        "file_exists": path.exists(),
        "decoding_success": False,
        "status": "pending",
        "error_message": None,
    }

    if not path.exists():
        base_info.update({
            "status": "missing_file",
            "error_message": f"File not found: {path}",
            "sample_rate": None,
            "channels": None,
            "sample_count": None,
            "duration_sec": None,
            "has_non_finite": None,
            "is_empty": None,
            "is_silent": None,
            "peak_amplitude": None,
            "peak_amplitude_dbfs": None,
            "rms_energy": None,
            "rms_dbfs": None,
            "clipping_sample_count": None,
            "clipping_fraction": None,
            "energy_p10_dbfs": None,
            "energy_p50_dbfs": None,
            "energy_p90_dbfs": None,
            "dynamic_range_db": None,
            "silence_fraction": None,
            "pause_count": None,
            "longest_pause_sec": None,
            "total_pause_duration_sec": None,
            "speech_frame_ratio": None,
            "energy_spread_proxy_db": None,
            "frame_rms_mean": None,
            "frame_rms_std": None,
            "zero_crossing_rate_mean": None,
            "zero_crossing_rate_std": None,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        })
        return base_info

    # Check file size (0 bytes is unreadable)
    if path.stat().st_size == 0:
        base_info.update({
            "status": "empty_file",
            "error_message": "Audio file is 0 bytes on disk",
            "sample_rate": None,
            "channels": None,
            "sample_count": 0,
            "duration_sec": 0.0,
            "has_non_finite": False,
            "is_empty": True,
            "is_silent": True,
            "peak_amplitude": 0.0,
            "peak_amplitude_dbfs": DB_FLOOR,
            "rms_energy": 0.0,
            "rms_dbfs": DB_FLOOR,
            "clipping_sample_count": 0,
            "clipping_fraction": 0.0,
            "energy_p10_dbfs": None,
            "energy_p50_dbfs": None,
            "energy_p90_dbfs": None,
            "dynamic_range_db": None,
            "silence_fraction": 1.0,
            "pause_count": 0,
            "longest_pause_sec": 0.0,
            "total_pause_duration_sec": 0.0,
            "speech_frame_ratio": 0.0,
            "energy_spread_proxy_db": None,
            "frame_rms_mean": None,
            "frame_rms_std": None,
            "zero_crossing_rate_mean": None,
            "zero_crossing_rate_std": None,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        })
        return base_info

    # Calculate actual physical file SHA-256
    try:
        hasher = hashlib.sha256()
        with open(path, "rb") as f_hash:
            for chunk in iter(lambda: f_hash.read(65536), b""):
                hasher.update(chunk)
        actual_sha256 = hasher.hexdigest()
        base_info["actual_audio_sha256"] = actual_sha256
    except Exception as e_hash:
        base_info.update({
            "status": "read_error",
            "error_message": f"Failed to compute file SHA-256: {e_hash}",
            "sample_rate": None,
            "channels": None,
            "sample_count": None,
            "duration_sec": None,
            "has_non_finite": None,
            "is_empty": None,
            "is_silent": None,
            "peak_amplitude": None,
            "peak_amplitude_dbfs": None,
            "rms_energy": None,
            "rms_dbfs": None,
            "clipping_sample_count": None,
            "clipping_fraction": None,
            "energy_p10_dbfs": None,
            "energy_p50_dbfs": None,
            "energy_p90_dbfs": None,
            "dynamic_range_db": None,
            "silence_fraction": None,
            "pause_count": None,
            "longest_pause_sec": None,
            "total_pause_duration_sec": None,
            "speech_frame_ratio": None,
            "energy_spread_proxy_db": None,
            "frame_rms_mean": None,
            "frame_rms_std": None,
            "zero_crossing_rate_mean": None,
            "zero_crossing_rate_std": None,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        })
        return base_info

    # Enforce hash verification: never process a file whose hash does not match
    if target_sha and len(target_sha) == 64 and actual_sha256.lower() != target_sha.lower():
        base_info.update({
            "status": "hash_mismatch",
            "error_message": f"Audio SHA-256 mismatch: expected {target_sha}, got {actual_sha256}",
            "sample_rate": None,
            "channels": None,
            "sample_count": None,
            "duration_sec": None,
            "has_non_finite": None,
            "is_empty": None,
            "is_silent": None,
            "peak_amplitude": None,
            "peak_amplitude_dbfs": None,
            "rms_energy": None,
            "rms_dbfs": None,
            "clipping_sample_count": None,
            "clipping_fraction": None,
            "energy_p10_dbfs": None,
            "energy_p50_dbfs": None,
            "energy_p90_dbfs": None,
            "dynamic_range_db": None,
            "silence_fraction": None,
            "pause_count": None,
            "longest_pause_sec": None,
            "total_pause_duration_sec": None,
            "speech_frame_ratio": None,
            "energy_spread_proxy_db": None,
            "frame_rms_mean": None,
            "frame_rms_std": None,
            "zero_crossing_rate_mean": None,
            "zero_crossing_rate_std": None,
            "spectral_centroid_hz_mean": None,
            "spectral_centroid_hz_std": None,
            "spectral_rolloff_hz_mean": None,
            "spectral_flatness_mean": None,
        })
        return base_info

    # Attempt decoding via soundfile (handles 16-bit, 24-bit, 32-bit float PCM)
    try:
        audio, sample_rate = sf.read(str(path), dtype="float32", always_2d=False)
        channels = 1 if audio.ndim == 1 else audio.shape[1]
    except Exception as e_sf:
        # Fallback to standard library wave module if soundfile encounters an issue
        try:
            with wave.open(str(path), "rb") as wf:
                channels = wf.getnchannels()
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                sampwidth = wf.getsampwidth()
                raw_bytes = wf.readframes(n_frames)

                if sampwidth == 2:
                    audio_int = np.frombuffer(raw_bytes, dtype=np.int16)
                    audio = audio_int.astype(np.float32) / 32768.0
                elif sampwidth == 1:
                    audio_uint = np.frombuffer(raw_bytes, dtype=np.uint8)
                    audio = (audio_uint.astype(np.float32) - 128.0) / 128.0
                else:
                    raise ValueError(f"Unsupported sample width: {sampwidth} bytes")

                if channels > 1:
                    audio = audio.reshape(-1, channels)
        except Exception as e_wave:
            base_info.update({
                "status": "corrupt_audio",
                "error_message": f"Soundfile error: {str(e_sf)}; Wave error: {str(e_wave)}",
                "sample_rate": None,
                "channels": None,
                "sample_count": None,
                "duration_sec": None,
                "has_non_finite": None,
                "is_empty": None,
                "is_silent": None,
                "peak_amplitude": None,
                "peak_amplitude_dbfs": None,
                "rms_energy": None,
                "rms_dbfs": None,
                "clipping_sample_count": None,
                "clipping_fraction": None,
                "energy_p10_dbfs": None,
                "energy_p50_dbfs": None,
                "energy_p90_dbfs": None,
                "dynamic_range_db": None,
                "silence_fraction": None,
                "pause_count": None,
                "longest_pause_sec": None,
                "total_pause_duration_sec": None,
                "speech_frame_ratio": None,
                "energy_spread_proxy_db": None,
                "frame_rms_mean": None,
                "frame_rms_std": None,
                "zero_crossing_rate_mean": None,
                "zero_crossing_rate_std": None,
                "spectral_centroid_hz_mean": None,
                "spectral_centroid_hz_std": None,
                "spectral_rolloff_hz_mean": None,
                "spectral_flatness_mean": None,
            })
            return base_info

    # Compute features from in-memory array
    features = compute_audio_diagnostics_from_array(
        audio=audio,
        sample_rate=sample_rate,
        original_channels=channels
    )

    base_info.update(features)
    return base_info
