"""Cross-lingual voice cloning with Maya3 (maya-research/maya2-native, Apache-2.0).

Input: one enrollment clip (<= 30 s, one language) per speaker and the target sentences.
The system sees only the enrollment audio; its transcript (needed for ICL prompting) comes from Whisper-large-v3
inside the system, never from our hand-checked transcripts.

Systems (all share the checkpoint, sampler settings and seeds; each varies one thing):
  baseline   Maya3's documented recipe: icl_spk, first 5-10 s pause-bounded window of the enrollment, 1 sample.
  icl        same window, ICL audio prompt only (no ECAPA speaker memory).
  spk        same window, ECAPA speaker memory only (no audio prompt, so no source-language phonetics).
  pool       icl_spk, ECAPA averaged over every window of the full enrollment, prompt = window closest to it, sample 0.
  pool_k     pool, candidates k = 0..N-1 (different seeds); rerank.py picks one -> the `current` system.
  preset     control, no cloning: a built-in Maya3 voice of the speaker's gender (Vaidehi or Anirban, both trained on
             all our languages). Gender is set from the enrollment's median F0. Its speaker similarity is the
             same-gender impostor floor, so a system's gain over it is what cloning adds beyond gender.

usage: python Part-2/cloning/synth.py --wav-dir <wav> --transcripts Part-2/cloning/data/transcripts.csv --out <dir> [--n-cand 4]"""
import argparse
import csv
import json
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

from p2common import ENROLL_LANG, Whisper, write_wav

SR = 24000
ap = argparse.ArgumentParser()
ap.add_argument("--wav-dir", required=True)
ap.add_argument("--transcripts", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--n-cand", type=int, default=4)
ap.add_argument("--systems", default="baseline,icl,spk,pool,preset")
ap.add_argument("--max-seats", type=int, default=8)
a = ap.parse_args()
out = Path(a.out)
systems = a.systems.split(",")


def pause_cuts(w, sr, floor_db=-35.0, min_pause=0.2, hop=0.02):
    """Times (s) at the middle of pauses: 20 ms frames more than 35 dB below the loudest frame for >= 0.2 s."""
    n = int(hop * sr)
    frames = w[: len(w) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-9)
    quiet = db < db.max() + floor_db
    cuts, start = [0.0], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            if (i - start) * hop >= min_pause:
                cuts.append((start + i) / 2 * hop)
            start = None
    cuts.append(len(w) / sr)
    return sorted(set(cuts))


def windows(w, sr, lo=5.0, hi=10.0):
    """Every pause-bounded span of lo..hi seconds, as (start, end)."""
    c = pause_cuts(w, sr)
    return [(s, e) for i, s in enumerate(c) for e in c[i + 1:] if lo <= e - s <= hi]


rows = list(csv.DictReader(open(a.transcripts, encoding="utf-8")))
items = [r for r in rows if r["kind"] == "reference"]
speakers = sorted(ENROLL_LANG)

# ---------------------------------------------------------------- prompt preparation (from enrollment audio only)
pdir = out / "prompts"
pdir.mkdir(parents=True, exist_ok=True)
prompts = {}
for spk in speakers:
    lang = ENROLL_LANG[spk]
    src = Path(a.wav_dir) / f"{spk}_enroll_{lang}.wav"
    w, sr = sf.read(src, dtype="float32")
    wins = windows(w, sr)
    assert wins, f"no 5-10 s window in {src}"
    paths = []
    for j, (s, e) in enumerate(wins):
        p = pdir / f"{spk}_win{j:02d}.wav"
        write_wav(p, w[int(s * sr):int(e * sr)], sr)
        paths.append(p)
    first = min(range(len(wins)), key=lambda j: (wins[j][0], -wins[j][1]))  # earliest start, longest
    import torch, torchaudio  # noqa: E401
    x = torch.from_numpy(w)
    f0 = torchaudio.functional.detect_pitch_frequency(x[None], sr, freq_low=60, freq_high=400)[0].numpy()
    f0 = float(np.median(f0[(f0 > 60) & (f0 < 400)]))
    prompts[spk] = {"f0_median": f0, "gender": "female" if f0 > 165 else "male", "lang": lang, "enroll": str(src), "wins": wins, "paths": [str(p) for p in paths], "first": first}

asr = Whisper()
for spk, P in prompts.items():
    P["texts"] = asr(P["paths"], P["lang"])
del asr
import torch  # noqa: E402
torch.cuda.empty_cache()

from maya3 import Maya3TTS  # noqa: E402
from maya3.api import load_audio  # noqa: E402  (any file -> float32 mono 24 kHz)

tts = Maya3TTS.from_pretrained("maya-research/maya2-native", max_seats=a.max_seats)
PRESET = {}
for spk, P in prompts.items():
    embs = np.stack([tts._embed(load_audio(p)) for p in P["paths"]])
    pooled = embs.mean(0)
    pooled /= np.linalg.norm(pooled)
    P["pooled"] = pooled
    P["best"] = int(np.argmax(embs @ pooled))
    np.save(pdir / f"{spk}_pooled_ecapa.npy", pooled)
    f, b = P["first"], P["best"]
    tts.register_voice(f"{spk}-baseline", P["paths"][f], P["texts"][f], P["lang"], mode="icl_spk")
    tts.register_voice(f"{spk}-icl", P["paths"][f], P["texts"][f], P["lang"], mode="icl")
    tts.register_voice(f"{spk}-spk", P["paths"][f], P["texts"][f], P["lang"], mode="spk")
    PRESET[spk] = "Vaidehi" if P["gender"] == "female" else "Anirban"
    tts.register_voice(f"{spk}-pool", P["paths"][b], P["texts"][b], P["lang"], mode="icl_spk", ecapa=pooled)

json.dump({s: {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in P.items() if k != "pooled"}
           for s, P in prompts.items()}, open(out / "prompts.json", "w"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- synthesis
jobs = []
for r in items:
    stem = Path(r["file"]).stem
    base_seed = zlib.crc32(stem.encode()) % (2 ** 31)
    for sysname in systems:
        ks = range(a.n_cand) if sysname == "pool" else [0]
        for k in ks:
            d = f"pool_k{k}" if sysname == "pool" else sysname
            voice = PRESET[r["speaker"]] if sysname == "preset" else f"{r['speaker']}-{sysname}"
            jobs.append((d, voice, r, stem, base_seed + k))


def run(job):
    d, voice, r, stem, seed = job
    p = out / d / f"{stem}.wav"
    if p.exists():
        return d, stem, None
    wav, info = tts.generate(r["text"], lang=r["language"], voice=voice, seed=seed, normalize=True, return_info=True)
    write_wav(p, wav, SR)
    return d, stem, {k: info.get(k) for k in ("reason", "frames", "ttfa_s")}


log = {}
with ThreadPoolExecutor(a.max_seats) as ex:
    for d, stem, info in ex.map(run, jobs):
        log[f"{d}/{stem}"] = info
json.dump(log, open(out / "synth_log.json", "w"), indent=1)
print(f"done: {len(jobs)} clips in {out}")
tts.close()
