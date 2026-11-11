"""Best-of-N selection for the `current` system.

For each item, pick the candidate in pool_k0..pool_k{N-1} that maximises
    ecapa_cos(candidate, pooled enrollment ECAPA) - lam * CER_MMS(candidate, text).
Both judges are independent of the official measures: ECAPA-TDNN (speechbrain VoxCeleb, the encoder Maya3 conditions on)
instead of WavLM-base-plus-sv, and greedy-CTC MMS-1b-all (no language model) instead of Whisper-large-v3.
So the selection cannot overfit the scorer's own quirks; any gain must transfer across models.

usage: python Part-2/cloning/rerank.py --gen <synth out dir> --transcripts Part-2/cloning/data/transcripts.csv [--lam 1.0]"""
import argparse
import csv
import shutil
from pathlib import Path

import numpy as np
import torch

from p2common import DEVICE, cer, load_16k

ISO3 = {"hi": "hin", "ta": "tam", "en": "eng"}

ap = argparse.ArgumentParser()
ap.add_argument("--gen", required=True)
ap.add_argument("--transcripts", required=True)
ap.add_argument("--lam", type=float, default=1.0)
a = ap.parse_args()
gen = Path(a.gen)
cands = sorted(d.name for d in gen.glob("pool_k*"))
items = [r for r in csv.DictReader(open(a.transcripts, encoding="utf-8")) if r["kind"] == "reference"]

from maya3 import hub  # noqa: E402
from maya3.api import Ecapa, load_audio  # noqa: E402
ecapa = Ecapa(hub.resolve("maya-research/maya2-native")["ecapa_dir"], DEVICE)
pooled = {s: np.load(gen / "prompts" / f"{s}_pooled_ecapa.npy") for s in "ABC"}

from transformers import AutoProcessor, Wav2Vec2ForCTC  # noqa: E402
proc = AutoProcessor.from_pretrained("facebook/mms-1b-all")
mms = Wav2Vec2ForCTC.from_pretrained("facebook/mms-1b-all").to(DEVICE).eval()

rows = []
for lang in ("hi", "ta", "en"):
    proc.tokenizer.set_target_lang(ISO3[lang])
    mms.load_adapter(ISO3[lang])
    for r in (x for x in items if x["language"] == lang):
        stem = Path(r["file"]).stem
        for c in cands:
            p = gen / c / f"{stem}.wav"
            with torch.no_grad():
                x = proc(load_16k(p).numpy(), sampling_rate=16000, return_tensors="pt").to(DEVICE)
                hyp = proc.decode(mms(**x).logits.argmax(-1)[0])
            spk = float(ecapa(load_audio(str(p))) @ pooled[r["speaker"]])
            e = cer(hyp, r["text"])
            rows.append({"stem": stem, "language": lang, "cand": c, "ecapa_cos": spk, "cer_mms": e,
                         "score": spk - a.lam * e})

out_dir = gen / "current"
out_dir.mkdir(exist_ok=True)
picked = []
for stem in sorted({r["stem"] for r in rows}):
    best = max((r for r in rows if r["stem"] == stem), key=lambda r: r["score"])
    best["picked"] = 1
    shutil.copy(gen / best["cand"] / f"{stem}.wav", out_dir / f"{stem}.wav")
    picked.append(best["cand"])
with open(gen / "rerank.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["stem", "language", "cand", "ecapa_cos", "cer_mms", "score", "picked"])
    w.writeheader()
    w.writerows(rows)
print("picked:", {c: picked.count(c) for c in cands})
