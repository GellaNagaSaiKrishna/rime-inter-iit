"""Loudness normalization helpers, used through `run_baseline.py --normalize-db`.

Why this exists: UTMOS was trained on audio normalized to a common loudness with sv56,
but SpeechMOS and the authors' own demo do not normalize at inference. These helpers
normalize clips the same way and measure whether that changes the results.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile
import torch
import torchaudio
from scipy.signal import lfilter
from scipy.stats import spearmanr

from metrics import clip_spearman, pairwise_acc, system_spearman

SAMPLE_RATE = 16000


def load_audio(path):
    """Read a wav file as a tensor of shape (channels, samples) with values between -1 and 1.

    Replaces torchaudio.load, which needs torchcodec, and the torchcodec installed here
    expects CUDA 13 libraries while this environment has CUDA 12.8.
    """
    audio, sr = soundfile.read(path, dtype="float32", always_2d=True)  # (samples, channels)
    return torch.from_numpy(audio).T, sr


def active_speech_level_db(x):
    """Loudness of the speech only, ignoring pauses (the ITU-T P.56 method that sv56 uses).

    Plain average loudness would call a clip with long pauses "quiet" even if the speech
    itself is loud. P.56 first works out which parts are speech, then measures only those.
    x is a 16 kHz mono numpy waveform with values between -1 and 1.
    Returns dB relative to full scale, or None for pure silence.
    """
    total_energy = np.sum(x ** 2)
    if total_energy == 0:
        return None

    # Envelope: a smoothed version of |x| that follows the overall rise and fall of the
    # voice instead of each individual wave (two 30 ms smoothing filters in a row)
    g = np.exp(-1 / (SAMPLE_RATE * 0.03))
    envelope = lfilter([(1 - g) ** 2], [1, -2 * g, g * g], np.abs(x))

    # A sample counts as "active" if the envelope is above a threshold, or was within
    # the last 200 ms, so short gaps between words still count as speech
    hangover = int(np.ceil(0.2 * SAMPLE_RATE))

    # We don't know the right threshold in advance, so try 15 of them, from quiet to loud
    thresholds = 2.0 ** np.arange(-15, 0)
    active_counts = np.zeros(len(thresholds))
    for j, threshold in enumerate(thresholds):
        above = np.flatnonzero(envelope >= threshold)
        if len(above):
            # Each sample above the threshold, plus the hangover after it (capped by the
            # gap to the next one, or by the end of the clip, so nothing is counted twice)
            gaps = np.diff(above) - 1
            active_counts[j] = len(above) + np.minimum(gaps, hangover).sum() \
                + min(len(x) - 1 - above[-1], hangover)

    # For each threshold: the loudness of the active part, and how far that is above the threshold
    with np.errstate(divide="ignore"):
        level_db = 10 * np.log10(total_energy / active_counts)
    margin_db = level_db - 20 * np.log10(thresholds)

    # P.56 defines the speech level as the point where that gap falls to 15.9 dB.
    # Find the first threshold at or below it, then interpolate from the previous one.
    target_margin = 15.9
    crossing = np.flatnonzero(margin_db <= target_margin)
    if len(crossing) == 0:
        return 10 * np.log10(total_energy / len(x))  # No crossing: use plain average loudness
    j = crossing[0]
    if j == 0:
        return level_db[0]
    fraction = (margin_db[j - 1] - target_margin) / (margin_db[j - 1] - margin_db[j])
    return level_db[j - 1] + fraction * (level_db[j] - level_db[j - 1])


def normalize_loudness(wav, target_db):
    """Scale a 16 kHz mono tensor of shape (1, samples) so its speech level is target_db."""
    level = active_speech_level_db(wav[0].numpy())
    if level is None:
        return wav  # Silence has no loudness to adjust
    scaled = wav * 10 ** ((target_db - level) / 20)

    # Values beyond +/-1 can't exist in real audio, so turn the clip down just enough
    peak = scaled.abs().max()
    return scaled / peak if peak > 1 else scaled


def speech_level_of_file(path):
    """Speech level of an audio file, loaded the same way UTMOSScorer loads it."""
    wav, sr = load_audio(path)
    wav = torchaudio.functional.resample(wav.mean(0, keepdim=True), sr, SAMPLE_RATE)
    return active_speech_level_db(wav[0].numpy())


def _sentence_tables(df, pred_col):
    """Per sentence: its scores for Spearman, and its (correct, total) pairwise counts."""
    tables = []
    for _, g in df.groupby("text_id"):
        human, pred = g["human"].to_numpy(), g[pred_col].to_numpy()
        # Compare every pair within the sentence. Same rules as metrics.pairwise_acc:
        # skip pairs where humans tied, and count a tied prediction as wrong.
        i, j = np.triu_indices(len(g), k=1)
        human_order = np.sign(human[i] - human[j])
        keep = human_order != 0
        correct = np.sum(np.sign(pred[i] - pred[j])[keep] == human_order[keep])
        tables.append((human, pred, correct, keep.sum()))
    return tables


def _spearman_and_pairwise(tables, sentence_ids):
    """Compute both metrics on a chosen list of sentences (repeats allowed)."""
    human = np.concatenate([tables[i][0] for i in sentence_ids])
    pred = np.concatenate([tables[i][1] for i in sentence_ids])
    total = sum(tables[i][3] for i in sentence_ids)
    pairwise = sum(tables[i][2] for i in sentence_ids) / total if total else np.nan
    return spearmanr(pred, human).statistic, pairwise


def _bootstrap_difference(df, n_boot=2000, seed=0):
    """90% range for (normalized - original), to tell a real change from luck.

    Bootstrap: redraw the sentences at random, with repeats, and recompute the difference
    many times. The spread of those answers shows how much it depends on which sentences
    we happened to have. Both conditions use the same redraw, so only the audio differs.
    """
    original, normalized = _sentence_tables(df, "pred_orig"), _sentence_tables(df, "pred")
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n_boot):
        ids = rng.integers(0, len(original), len(original))
        diffs.append(np.subtract(_spearman_and_pairwise(normalized, ids),
                                 _spearman_and_pairwise(original, ids)))
    return np.percentile(diffs, [5, 95], axis=0)


def compare_with_original(df, saved_preds_file, subsets):
    """Compare normalized scores (df["pred"]) with the saved scores on the original audio.

    Returns one row per system group, or None if there are no saved scores to compare with.
    """
    if not saved_preds_file.exists():
        print(f"No saved original scores at {saved_preds_file}; run without --normalize-db first")
        return None

    # Saved paths start differently on each machine, so match on the system/filename ending
    ending = lambda p: "/".join(Path(p).parts[-2:])
    saved = pd.read_csv(saved_preds_file).assign(key=lambda d: d["clip_path"].map(ending))
    saved = saved.drop_duplicates("key", keep="last").rename(columns={"pred": "pred_orig"})
    df = df.assign(key=df["clip_path"].map(ending)).merge(saved[["key", "pred_orig"]], on="key")

    # Do the systems really differ in loudness? If not, normalizing can't change much.
    df["level_db"] = df["clip_path"].map(speech_level_of_file)
    df["score_change"] = df["pred"] - df["pred_orig"]
    print("\nSpeech level by system (dB) and the mean score change from normalizing:")
    print(df.groupby("system").agg(level_mean=("level_db", "mean"), level_std=("level_db", "std"),
                                   score_orig=("pred_orig", "mean"), score_change=("score_change", "mean")).round(3))

    rows = []
    for subset, systems in subsets.items():
        s = df[df["system"].isin(systems)]
        original = s.assign(pred=s["pred_orig"])
        (spearman_low, pairwise_low), (spearman_high, pairwise_high) = _bootstrap_difference(s)
        rows.append({
            "subset": subset, "n_clips": len(s),
            "spearman_orig": clip_spearman(original), "spearman_norm": clip_spearman(s),
            "spearman_diff_90": f"[{spearman_low:+.3f}, {spearman_high:+.3f}]",
            "pairwise_orig": pairwise_acc(original), "pairwise_norm": pairwise_acc(s),
            "pairwise_diff_90": f"[{pairwise_low:+.3f}, {pairwise_high:+.3f}]",
            "system_spearman_orig": system_spearman(original), "system_spearman_norm": system_spearman(s),
            # 1.0 would mean normalizing never changes the order of the clips
            "rank_match_with_original": spearmanr(s["pred"], s["pred_orig"]).statistic,
        })
    return pd.DataFrame(rows)
