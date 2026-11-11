"""Phase-2 evaluation of every system on both dev sets (own: our 3 speakers; fleurs: 12 public speakers).
Official Part 2 measures:
  speaker_similarity  WavLM-base-plus-sv cosine, whole enrollment clip vs output (higher is better)
  intelligibility     Whisper-large-v3 CER, language forced to the target (lower is better)
Extra checks:
  ecapa_similarity    ECAPA (speechbrain VoxCeleb) cosine; an independent speaker model, so a gain cannot come from the
                      official scorer alone
  wrong_language      Whisper language ID differs from the target
  accent errors       Hindi aspirated word heard de-aspirated; Tamil zha heard as la/La
Per set and target language, plus the equal-weight average over hi/ta/en; 95% bootstrap CIs and paired bootstrap
p-values against baseline_k0 on the same items. `real` (own set only) is the ceiling.

usage: python eval2.py --manifest dev_manifest.csv --gen <dir> --systems a,b,c --out <dir>"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "midterm phase-1"))
from p2common import DEVICE, Whisper, WavLMSV, cer, load_16k, normalize  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--gen", required=True)
ap.add_argument("--systems", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
items = list(csv.DictReader(open(a.manifest, encoding="utf-8")))
systems = a.systems.split(",")
LANGS = ("hi", "ta", "en")


def path(s, it):
    return it["ref_path"] if s == "real" else str(Path(a.gen) / s / f"{it['item_id']}.wav")


rows = [dict(system=s, **it) for s in ["real"] + systems for it in items if s != "real" or it["ref_path"]]

sv = WavLMSV()
from maya3 import hub  # noqa: E402
from maya3.api import Ecapa, load_audio  # noqa: E402
ec = Ecapa(hub.resolve("maya-research/maya2-native")["ecapa_dir"], DEVICE)
ew, ee = {}, {}
for it in items:
    if it["enroll_path"] not in ew:
        ew[it["enroll_path"]] = sv.embed(it["enroll_path"])
        ee[it["enroll_path"]] = ec(load_audio(it["enroll_path"]))
for r in rows:
    p = path(r["system"], r)
    r["speaker_similarity"] = sv.cos(ew[r["enroll_path"]], sv.embed(p))
    r["ecapa_similarity"] = float(ec(load_audio(p)) @ ee[r["enroll_path"]])
del sv, ec
torch.cuda.empty_cache()

asr = Whisper(batch_size=16)
for l in LANGS:
    sub = [r for r in rows if r["target_lang"] == l]
    for r, h in zip(sub, asr([path(r["system"], r) for r in sub], l)):
        r["hyp"] = h
        r["intelligibility"] = cer(h, r["text"])


@torch.no_grad()
def lid(p):
    f = asr.proc(load_16k(p).numpy(), sampling_rate=16000, return_tensors="pt").input_features
    return asr.proc.tokenizer.decode([int(asr.model.detect_language(f.to(DEVICE, torch.float16))[0])]).strip("<|>")


for r in rows:
    # Whisper often labels spoken Hindi as Urdu (near-identical speech); count ur as hi.
    r["detected_lang"] = {"ur": "hi"}.get(lid(path(r["system"], r)), lid(path(r["system"], r)))

ASP = {"ख": "क", "घ": "ग", "छ": "च", "झ": "ज", "ठ": "ट", "ढ": "ड", "थ": "त", "ध": "द", "फ": "प", "भ": "ब"}
ZHA = {"ழ": ("ல", "ள")}


def accent(r):
    """(errors, opportunities): contrastive words in the text heard with the merged sound in the hypothesis."""
    if r["target_lang"] not in ("hi", "ta"):
        return 0, 0
    tab = ASP if r["target_lang"] == "hi" else ZHA
    hyp = set(normalize(r["hyp"]).split())
    e = n = 0
    for w in normalize(r["text"]).split():
        v = set()
        for i, ch in enumerate(w):
            reps = tab.get(ch, ())
            for rep in ((reps,) if isinstance(reps, str) else reps):
                v.add(w[:i] + rep + w[i + 1:])
        if v:
            n += 1
            e += int(w not in hyp and bool(v & hyp))
    return e, n


for r in rows:
    r["accent_err"], r["accent_opp"] = accent(r)
    cats = []
    if r["detected_lang"] != r["target_lang"]:
        cats.append("wrong_language")
    if r["intelligibility"] > 0.5:
        cats.append("content_failure")
    elif r["intelligibility"] > 0.15:
        cats.append("mispronunciation")
    if r["accent_err"]:
        cats.append("accent_error")
    r["errors"] = ";".join(cats) or "ok"

cols = ["system", "set", "item_id", "speaker", "gender", "enroll_lang", "target_lang", "speaker_similarity",
        "ecapa_similarity", "intelligibility", "detected_lang", "accent_err", "accent_opp", "errors", "hyp"]
with open(out / "per_item.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)

# ---------------------------------------------------------------- summary
rng = np.random.default_rng(0)
B = 2000
M = ("speaker_similarity", "ecapa_similarity", "intelligibility")
by = defaultdict(dict)
for r in rows:
    by[(r["system"], r["set"], r["target_lang"])][r["item_id"]] = r
summ = []
for st in ("own", "fleurs"):
    for s in ["real"] + systems:
        for m in M:
            vals, ids = {}, {}
            for l in LANGS:
                d = by.get((s, st, l), {})
                ids[l] = sorted(d)
                vals[l] = np.array([d[i][m] for i in ids[l]])
            if not all(len(v) for v in vals.values()):
                continue
            for l in LANGS + ("avg",):
                ls = LANGS if l == "avg" else (l,)
                v = float(np.mean([vals[k].mean() for k in ls]))
                bt = np.mean([[vals[k][rng.integers(0, len(vals[k]), len(vals[k]))].mean() for _ in range(B)]
                              for k in ls], 0)
                row = {"set": st, "system": s, "language": l, "measure": m, "value": round(v, 4),
                       "ci_lo": round(float(np.percentile(bt, 2.5)), 4), "ci_hi": round(float(np.percentile(bt, 97.5)), 4),
                       "n_items": int(sum(len(vals[k]) for k in ls))}
                if s not in ("real", "baseline_k0"):
                    diffs = []
                    for k in ls:
                        base = by[("baseline_k0", st, k)]
                        diffs.append(np.array([by[(s, st, k)][i][m] - base[i][m] for i in ids[k]]))
                    bd = np.mean([[d_[rng.integers(0, len(d_), len(d_))].mean() for _ in range(B)] for d_ in diffs], 0)
                    dm = float(np.mean([d_.mean() for d_ in diffs]))
                    better = bd < 0 if m == "intelligibility" else bd > 0
                    row["diff_vs_baseline"] = round(dm, 4)
                    row["p_not_better"] = round(float(1 - better.mean()), 4)
                summ.append(row)
with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["set", "system", "language", "measure", "value", "ci_lo", "ci_hi", "n_items",
                           "diff_vs_baseline", "p_not_better"])
    w.writeheader()
    w.writerows(summ)

err = defaultdict(int)
acc = defaultdict(lambda: [0, 0])
for r in rows:
    for c in r["errors"].split(";"):
        err[(r["set"], r["system"], c)] += 1
    acc[(r["set"], r["system"], r["target_lang"])][0] += r["accent_err"]
    acc[(r["set"], r["system"], r["target_lang"])][1] += r["accent_opp"]
with open(out / "error_categories.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["set", "system", "category", "count"])
    for k in sorted(err):
        w.writerow([*k, err[k]])
with open(out / "accent_errors.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["set", "system", "target_lang", "errors", "opportunities"])
    for k in sorted(acc):
        if acc[k][1]:
            w.writerow([*k, *acc[k]])
print("wrote", out)
