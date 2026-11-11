"""Part 2 automatic measures, as in the problem statement's Part 2 scoring table.
  speaker_similarity: cosine(WavLM-base-plus-sv x-vector of the enrollment clip, of the output), mean over items.
  intelligibility:    CER of Whisper-large-v3 (language forced to the target) against the sentence text, mean over items.
Each measure is computed per target language, then averaged over hi/ta/en with equal weight.
The ceiling ("real") is the same measure on the speaker's real reference recordings.

Also writes per-item error categories, 95% bootstrap CIs and paired bootstrap tests against the baseline.

usage: python Part-2/cloning/evaluate.py --wav-dir <real wavs> --gen <synth out> --transcripts ... --out Part-2/cloning/results"""
import argparse
import csv
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from p2common import DEVICE, LANGS, Whisper, WavLMSV, cer, load_16k

ap = argparse.ArgumentParser()
ap.add_argument("--wav-dir", required=True)
ap.add_argument("--gen", required=True)
ap.add_argument("--transcripts", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--systems", default="baseline,icl,spk,pool_k0,current,preset")
a = ap.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
rows = list(csv.DictReader(open(a.transcripts, encoding="utf-8")))
items = [r for r in rows if r["kind"] == "reference"]
enroll = {r["speaker"]: Path(a.wav_dir) / r["file"] for r in rows if r["kind"] == "enroll"}
systems = ["real"] + a.systems.split(",")


def path(sysname, r):
    return Path(a.wav_dir) / r["file"] if sysname == "real" else Path(a.gen) / sysname / r["file"]


sv = WavLMSV()
e_emb = {s: sv.embed(p) for s, p in enroll.items()}
per = []
for s in systems:
    for r in items:
        p = path(s, r)
        per.append({"system": s, "file": r["file"], "speaker": r["speaker"], "language": r["language"],
                    "speaker_similarity": sv.cos(e_emb[r["speaker"]], sv.embed(p)),
                    "duration_s": sf.info(str(p)).duration})
del sv
torch.cuda.empty_cache()

asr = Whisper()
for lang in LANGS:
    sub = [x for x in per if x["language"] == lang]
    text = {r["file"]: r["text"] for r in items}
    hyps = asr([path(x["system"], x) for x in sub], lang)
    for x, h in zip(sub, hyps):
        x["hyp"] = h
        x["intelligibility"] = cer(h, text[x["file"]])


@torch.no_grad()
def detect(p):
    """Whisper's language ID on the clip (unforced), to catch outputs spoken in the wrong language."""
    f = asr.proc(load_16k(p).numpy(), sampling_rate=16000, return_tensors="pt").input_features
    tok = asr.model.detect_language(f.to(DEVICE, torch.float16))[0]
    return asr.proc.tokenizer.decode([int(tok)]).strip("<|>")


for x in per:
    try:
        x["detected_lang"] = detect(path(x["system"], x))
    except Exception as ex:  # detect_language is not in every transformers release
        x["detected_lang"] = ""
        print("language ID unavailable:", ex)
        break

# ---------------------------------------------------------------- error categories (synthetic items)
real_sim = {(x["speaker"], x["language"]): [] for x in per}
for x in per:
    if x["system"] == "real":
        real_sim[(x["speaker"], x["language"])].append(x["speaker_similarity"])
real_sim = {k: float(np.mean(v)) for k, v in real_sim.items()}
for x in per:
    cats = []
    if x.get("detected_lang") and x["detected_lang"] != x["language"]:
        cats.append("wrong_language")
    if x["intelligibility"] > 0.5:
        cats.append("content_failure")
    elif x["intelligibility"] > 0.15:
        cats.append("mispronunciation")
    if x["speaker_similarity"] < real_sim[(x["speaker"], x["language"])] - 0.05:
        cats.append("identity_drop")
    x["errors"] = ";".join(cats) or "ok"

cols = ["system", "file", "speaker", "language", "speaker_similarity", "intelligibility", "detected_lang",
        "duration_s", "errors", "hyp"]
with open(out / "per_item.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(per)

# ---------------------------------------------------------------- summary with bootstrap CIs
rng = np.random.default_rng(0)
B = 2000


def vec(s, lang, m):
    return np.array([x[m] for x in per if x["system"] == s and x["language"] == lang])


summ = []
for s in systems:
    for m in ("speaker_similarity", "intelligibility"):
        vals = {l: vec(s, l, m) for l in LANGS}
        for l in LANGS + ("avg",):
            if l == "avg":
                v = np.mean([vals[k].mean() for k in LANGS])
                boots = np.mean([[vals[k][rng.integers(0, len(vals[k]), len(vals[k]))].mean() for _ in range(B)]
                                 for k in LANGS], 0)
                n = sum(len(vals[k]) for k in LANGS)
            else:
                v = vals[l].mean()
                boots = [vals[l][rng.integers(0, len(vals[l]), len(vals[l]))].mean() for _ in range(B)]
                n = len(vals[l])
            lo, hi = np.percentile(boots, [2.5, 97.5])
            row = {"system": s, "language": l, "measure": m, "value": round(float(v), 4), "ci_lo": round(lo, 4),
                   "ci_hi": round(hi, 4), "n_items": n}
            if s not in ("real", "baseline"):  # paired bootstrap of the difference vs baseline (same items)
                if l == "avg":
                    d = np.mean([vec(s, k, m) - vec("baseline", k, m) for k in LANGS], 0)  # equal n per language
                else:
                    d = vec(s, l, m) - vec("baseline", l, m)
                bd = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(B)])
                row["diff_vs_baseline"] = round(float(d.mean()), 4)
                better = bd > 0 if m == "speaker_similarity" else bd < 0
                row["p_not_better"] = round(float(1 - better.mean()), 4)
            summ.append(row)
with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["system", "language", "measure", "value", "ci_lo", "ci_hi", "n_items", "diff_vs_baseline",
                           "p_not_better"])
    w.writeheader()
    w.writerows(summ)

err = {}
for x in per:
    for c in x["errors"].split(";"):
        err[(x["system"], x["language"], c)] = err.get((x["system"], x["language"], c), 0) + 1
with open(out / "error_categories.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["system", "language", "category", "count"])
    for k in sorted(err):
        w.writerow([*k, err[k]])

for r in summ:
    print(r)
