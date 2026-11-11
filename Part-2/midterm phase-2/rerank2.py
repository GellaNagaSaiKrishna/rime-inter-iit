"""Post-processing route (refine the output after generation): best-of-4 selection.
For each item, keep the candidate <name>_k0..k3 that maximises
    ECAPA cosine(candidate, enrollment prompt) - CER_MMS(candidate, text)
Both judges differ from the official scorers (ECAPA, not WavLM-SV; greedy-CTC MMS-1b-all, not Whisper), and the
weight 1 was fixed in phase 1 before any result, so selection cannot fit the official metric. The ECAPA reference is
the *original* (unprojected) enrollment embedding, so for INLP candidates the judge still rewards the real voice.
Writes <name>_bo4/.

usage: python rerank2.py --manifest dev_manifest.csv --gen <dir> --names baseline,inlp4"""
import argparse
import csv
import shutil
from pathlib import Path

import numpy as np
import torch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "midterm phase-1"))
from p2common import DEVICE, cer, load_16k  # noqa: E402

ISO3 = {"hi": "hin", "ta": "tam", "en": "eng"}
ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--gen", required=True)
ap.add_argument("--names", required=True)
a = ap.parse_args()
gen = Path(a.gen)
items = list(csv.DictReader(open(a.manifest, encoding="utf-8")))

from maya3 import hub  # noqa: E402
from maya3.api import Ecapa, load_audio  # noqa: E402
ec = Ecapa(hub.resolve("maya-research/maya2-native")["ecapa_dir"], DEVICE)
ref = {s: np.load(gen / "prompts" / f"{s}_ecapa.npy") for s in {it["speaker"] for it in items}}
from transformers import AutoProcessor, Wav2Vec2ForCTC  # noqa: E402
proc = AutoProcessor.from_pretrained("facebook/mms-1b-all")
mms = Wav2Vec2ForCTC.from_pretrained("facebook/mms-1b-all").to(DEVICE).eval()

log = []
for l in ("hi", "ta", "en"):
    proc.tokenizer.set_target_lang(ISO3[l])
    mms.load_adapter(ISO3[l])
    for it in (x for x in items if x["target_lang"] == l):
        for name in a.names.split(","):
            best = None
            for k in range(4):
                p = gen / f"{name}_k{k}" / f"{it['item_id']}.wav"
                with torch.no_grad():
                    x = proc(load_16k(p).numpy(), sampling_rate=16000, return_tensors="pt").to(DEVICE)
                    hyp = proc.decode(mms(**x).logits.argmax(-1)[0])
                sc = float(ec(load_audio(str(p))) @ ref[it["speaker"]]) - cer(hyp, it["text"])
                log.append({"name": name, "item_id": it["item_id"], "k": k, "score": round(sc, 4)})
                if best is None or sc > best[0]:
                    best = (sc, p)
            d = gen / f"{name}_bo4"
            d.mkdir(exist_ok=True)
            shutil.copy(best[1], d / f"{it['item_id']}.wav")
with open(gen / "rerank_log.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["name", "item_id", "k", "score"])
    w.writeheader()
    w.writerows(log)
print("reranked", a.names)
