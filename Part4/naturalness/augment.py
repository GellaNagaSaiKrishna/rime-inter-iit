"""Noise augmentation for the ridge naturalness head (run_baseline.py --model ssl_ridge --noise-aug).

Why: in MANGO the human recordings (REF) are studio-clean, so a model fitted on MANGO can learn
"clean background = natural". On our own test set the ridge then scored phone-quality human
recordings below every TTS system. Background noise is a recording condition, not part of how
natural the voice sounds, so we add noisy copies of MANGO clips that keep the clean clip's
listener score. The ridge then has to find cues that survive the noise.

Noise: synthetic coloured noise (a random mix of white, pink and brown) at a random SNR, because
no real noise corpus is available here. Each clip gets N_COPIES copies; the noise is generated
from a hash of the clip's path, so the files are the same on every run.
"""
import hashlib
from pathlib import Path

import numpy as np
import soundfile as sf

from data import MANGO_REVISION

TAG = "noise_v1"                       # bump when the recipe changes, so caches never mix
N_COPIES = 2
SNR_DB = (5.0, 30.0)                   # uniform; our Hindi human clips measure about 23 dB
AUG_ROOT = Path("/mnt/HDD/rime/naturalness_aug")  # large audio stays off the small root disk


def coloured_noise(rng, n):
    """White, pink (1/f) and brown (1/f^2) noise mixed with random weights, unit RMS."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.maximum(np.fft.rfftfreq(n), 1.0 / n)
    pink = np.fft.irfft(spec / np.sqrt(f), n)
    brown = np.fft.irfft(spec / f, n)
    parts = [x / (x.std() + 1e-12) for x in (white, pink, brown)]
    w = rng.dirichlet([1.0, 1.0, 1.0])
    noise = sum(wi * p for wi, p in zip(w, parts))
    return noise / (noise.std() + 1e-12)


def noisy_path(clean_path, copy):
    """Where copy `copy` of a MANGO clip lives. The path contains MANGO_REVISION, so ridge.clip_key
    gives 'noise_v1_c<copy>/audios/...', which never collides with a clean clip's key."""
    key = str(clean_path).split(MANGO_REVISION + "/")[-1]
    return AUG_ROOT / MANGO_REVISION / f"{TAG}_c{copy}" / key


def make_noisy(clean_path, copy):
    """Write (once) and return the path of a noisy copy of one clip."""
    out = noisy_path(clean_path, copy)
    if out.exists():
        return out
    x, sr = sf.read(clean_path, dtype="float32", always_2d=True)
    x = x.mean(1)
    seed = int(hashlib.sha256(f"{TAG}|{copy}|{out.relative_to(AUG_ROOT)}".encode()).hexdigest(), 16) % 2**32
    rng = np.random.default_rng(seed)
    snr = rng.uniform(*SNR_DB)
    # Signal power from the speech frames only (frames within 30 dB of the loudest), so long pauses
    # do not make the noise quieter than intended
    f = max(1, int(0.025 * sr)); n = len(x) // f
    frame_pow = (x[: n * f].reshape(n, f) ** 2).mean(1) if n else np.array([(x ** 2).mean()])
    speech_pow = frame_pow[frame_pow > frame_pow.max() * 10 ** (-3)].mean()
    y = x + coloured_noise(rng, len(x)) * np.sqrt(speech_pow / 10 ** (snr / 10))
    peak = np.abs(y).max()
    if peak > 0.99:  # avoid clipping; scaling keeps the SNR
        y *= 0.99 / peak
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, y.astype(np.float32), sr)
    return out


def noisy_copies(clips):
    """clips: rows with clip_path (+ any label columns). Returns the same rows once per copy, with
    clip_path pointing at the noisy file and a 'copy' column (1..N_COPIES)."""
    out = []
    for c in range(1, N_COPIES + 1):
        d = clips.copy()
        d["clip_path"] = [str(make_noisy(p, c)) for p in d["clip_path"]]
        d["copy"] = c
        out.append(d)
    import pandas as pd
    return pd.concat(out, ignore_index=True)
