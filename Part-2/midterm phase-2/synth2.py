"""Phase-2 synthesis with Maya3 (maya-research/maya2-native) for every system on the dev manifest.

All systems share the checkpoint, sampler, text normaliser, prompt window (first 5-10 s pause-bounded window of the
enrollment, transcribed by Whisper-large-v3) and per-item seeds. Each differs from the baseline in one factor.
  baseline_k{0..3}   Maya3 icl_spk clone; k0 is the baseline, k1..3 are extra seeds for best-of-4.
  inlp{K}_k{0..3}    Architecture route: same, but the ECAPA speaker memory is replaced by its language-neutral
                     projection e' = normalize(P_K (e - mu) + mu) learned by inlp.py.
  inlp{k}_k0         a lighter projection (fewer directions removed), for the Pareto curve.
  icl_k0             no speaker memory at all (the far end of the curve).
  preset_k0          control: built-in voice of the speaker's gender, no cloning.

usage: python synth2.py --manifest dev_manifest.csv --inlp inlp.npz --kfull 4 --klight 1 --out <dir>"""
import argparse
import csv
import json
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "midterm phase-1"))
from p2common import Whisper, write_wav  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--inlp", required=True)
ap.add_argument("--kfull", type=int, required=True)
ap.add_argument("--klight", type=int, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--max-seats", type=int, default=16)
a = ap.parse_args()
out = Path(a.out)
SR = 24000
items = list(csv.DictReader(open(a.manifest, encoding="utf-8")))
Z = np.load(a.inlp)
mu = Z["mu"]


def pause_cuts(w, sr, floor_db=-35.0, min_pause=0.2, hop=0.02):
    n = int(hop * sr)
    fr = w[: len(w) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    q = db < db.max() + floor_db
    cuts, st = [0.0], None
    for i, x in enumerate(np.append(q, False)):
        if x and st is None:
            st = i
        elif not x and st is not None:
            if (i - st) * hop >= min_pause:
                cuts.append((st + i) / 2 * hop)
            st = None
    cuts.append(len(w) / sr)
    return sorted(set(cuts))


def first_window(w, sr):
    """Earliest-starting, then longest, pause-bounded span of 5-10 s; else the first 10 s (short FLEURS clips)."""
    c = pause_cuts(w, sr)
    wins = [(s, e) for i, s in enumerate(c) for e in c[i + 1:] if 5 <= e - s <= 10]
    if wins:
        return min(wins, key=lambda x: (x[0], -x[1]))
    return 0.0, min(len(w) / sr, 10.0)


# ---------------------------------------------------------------- prompts (one per speaker)
spk = {}
for it in items:
    spk.setdefault(it["speaker"], it)
pdir = out / "prompts"
pdir.mkdir(parents=True, exist_ok=True)
P = {}
for s, it in spk.items():
    w, sr = sf.read(it["enroll_path"], dtype="float32")
    if w.ndim > 1:
        w = w.mean(1)
    b, e = first_window(w, sr)
    p = pdir / f"{s}.wav"
    write_wav(p, w[int(b * sr):int(e * sr)], sr)
    P[s] = {"path": str(p), "lang": it["enroll_lang"], "gender": it["gender"], "window": [round(b, 2), round(e, 2)]}
asr = Whisper()
for s in P:
    P[s]["text"] = asr([P[s]["path"]], P[s]["lang"])[0]
del asr
import torch  # noqa: E402
torch.cuda.empty_cache()

from maya3 import Maya3TTS  # noqa: E402
from maya3.api import load_audio  # noqa: E402

tts = Maya3TTS.from_pretrained("maya-research/maya2-native", max_seats=a.max_seats)


def project(e, k):
    v = Z[f"P_{k}"] @ (e - mu) + mu
    return (v / np.linalg.norm(v)).astype(np.float32)


for s, p in P.items():
    e = tts._embed(load_audio(p["path"]))
    np.save(pdir / f"{s}_ecapa.npy", e)
    tts.register_voice(f"{s}-baseline", p["path"], p["text"], p["lang"], mode="icl_spk")
    tts.register_voice(f"{s}-icl", p["path"], p["text"], p["lang"], mode="icl")
    for k in (a.kfull, a.klight):
        tts.register_voice(f"{s}-inlp{k}", p["path"], p["text"], p["lang"], mode="icl_spk", ecapa=project(e, k))
    p["preset"] = "Vaidehi" if p["gender"] == "female" else "Anirban"
json.dump(P, open(out / "prompts.json", "w"), ensure_ascii=False, indent=1)

systems = [("baseline", 4), (f"inlp{a.kfull}", 4), (f"inlp{a.klight}", 1), ("icl", 1), ("preset", 1)]
jobs = []
for it in items:
    seed0 = zlib.crc32(it["item_id"].encode()) % (2 ** 31)
    for name, n in systems:
        for k in range(n):
            voice = P[it["speaker"]]["preset"] if name == "preset" else f"{it['speaker']}-{name}"
            jobs.append((f"{name}_k{k}", voice, it, seed0 + k))


def run(j):
    d, voice, it, seed = j
    p = out / d / f"{it['item_id']}.wav"
    if p.exists():
        return d, None
    wav, info = tts.generate(it["text"], lang=it["target_lang"], voice=voice, seed=seed, normalize=True,
                             return_info=True)
    write_wav(p, wav, SR)
    return d, info.get("reason")


reasons = {}
with ThreadPoolExecutor(a.max_seats) as ex:
    for d, r in ex.map(run, jobs):
        reasons[r] = reasons.get(r, 0) + 1
print("done", len(jobs), "clips; stop reasons:", reasons)
tts.close()
