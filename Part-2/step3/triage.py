"""Step 3 triage: pick the OmniVoice clips worth listening to, using automatic scores only as a filter.

Signals per clip (none of them is reported as a result; they only decide what people listen to):
  rel_gop          Part 4's pronunciation scorer (MMS CTC log-probability of the intended text, no language model),
                   minus a reference for the same sentence: the speaker's real recording if we have one (own set),
                   else the median over all speakers saying that sentence. So hard sentences (foreign names) do not
                   dominate; a clip ranks low only if it is worse than other renditions of the same sentence.
  mms_hyp          greedy MMS transcript (no language model); suspect_words = text words missing from it
  utmos            UTMOS naturalness (Part 4's baseline scorer; trained on non-Indian speech, so only a filter)
  from eval2.py    WavLM similarity, Whisper CER, wrong-language flag, accent flags (aspiration, zha)

Listening list, per target language (hi, ta, en), for omnivoice_k0:
  4 lowest rel_gop, 4 lowest similarity, 3 lowest utmos, every wrong-language clip, up to 3 accent-flagged clips,
  and 4 random others (seed 0). Duplicates are merged with all their reasons. Order is shuffled so listeners cannot
  guess the reason.

usage (repo .venv, which has Part 4's dependencies):
  .venv/bin/python Part-2/step3/triage.py
writes Part-2/step3/triage_scores.csv (every scored clip) and Part-2/step3/listen_list.csv"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
P2 = HERE.parent / "midterm phase-2"
sys.path.insert(0, str(HERE.parents[1] / "Part4" / "pronunciation"))
sys.path.insert(0, str(HERE.parents[1] / "Part4" / "naturalness"))
sys.path.insert(0, str(HERE.parents[1] / "Part4"))

ap = argparse.ArgumentParser()
ap.add_argument("--gen", default="/mnt/HDD/rime/saikrishna/p2/gen")
ap.add_argument("--scores", default=str(P2 / "results" / "rebaseline" / "per_item.csv"))
ap.add_argument("--systems", default="omnivoice_k0,inlp3_bo4", help="scored; the first one is triaged")
ap.add_argument("--out", default=str(HERE))
ap.add_argument("--mms-device", default="cuda-fp16", choices=["cuda-fp16", "cuda", "cpu"],
                help="cuda-fp16 needs ~2 GB of GPU memory (the GPU is shared); fine for ranking clips")
a = ap.parse_args()
GEN, OUT = Path(a.gen), Path(a.out)
SYSTEMS = a.systems.split(",")
LANG = {"hi": "hindi", "ta": "tamil", "en": "english"}

man = pd.read_csv(P2 / "results" / "dev_manifest.csv", keep_default_na=False).set_index("item_id")
ev = pd.read_csv(a.scores, keep_default_na=False)
ev = ev[ev.system.isin(SYSTEMS + ["real"])].copy()
ev["wav"] = [man.ref_path[i] if s == "real" else str(GEN / s / f"{i}.wav") for s, i in zip(ev.system, ev.item_id)]
ev["text"] = [man.text[i] for i in ev.item_id]

# ---- Part 4 pronunciation scorer (+ greedy transcript from the same pass)
import ctc_gop  # noqa: E402
from common.text import normalize  # noqa: E402
ctc_gop.ISO3["english"] = "eng"  # MMS has an English adapter; Part 4 only registers hindi and tamil
import torch  # noqa: E402
if a.mms_device == "cuda-fp16":
    ctc_gop.DEVICE = "cpu"  # load on CPU, then move a half-precision copy to the GPU
    sc = ctc_gop.CTCScorer()
    sc.model = sc.model.half().to("cuda:0")
    _set_lang = sc._set_lang

    def set_lang_fp16(lang):  # adapters load in fp32 on CPU; keep the model half precision on the GPU
        if lang != sc.lang:
            sc.model.to("cpu").float()
            _set_lang(lang)
            sc.model.half().to("cuda:0")
    sc._set_lang = set_lang_fp16

    @torch.no_grad()
    def log_probs_fp16(path, _cache=sc._logp):
        if path not in sc._logp:
            import soundfile as sf
            import torchaudio
            x, sr = sf.read(path, dtype="float32", always_2d=True)
            x = torchaudio.functional.resample(torch.from_numpy(x.mean(1)), sr, 16000).numpy()
            iv = sc.processor(x, sampling_rate=16000, return_tensors="pt").input_values.half().to("cuda:0")
            sc._logp[path] = sc.model(iv).logits[0].float().log_softmax(-1).cpu()
        return sc._logp[path]
    sc._log_probs = log_probs_fp16
else:
    ctc_gop.DEVICE = "cuda:0" if a.mms_device == "cuda" else "cpu"
    sc = ctc_gop.CTCScorer()
gop, hyp = [], []
for tl in ("hi", "ta", "en"):  # one adapter switch per language
    for idx in ev.index[ev.target_lang == tl]:
        w, t = ev.at[idx, "wav"], ev.at[idx, "text"]
        gop.append((idx, sc.text_logprob(w, t, LANG[tl])))
        hyp.append((idx, sc.processor.decode(sc._log_probs(w).argmax(-1))))
ev["gop"] = pd.Series(dict(gop))
ev["mms_hyp"] = pd.Series(dict(hyp))
ev["suspect_words"] = [" ".join(x for x in normalize(t).split() if x not in set(normalize(h).split()))
                       for t, h in zip(ev.text, ev.mms_hyp)]
del sc
torch.cuda.empty_cache()

# ---- UTMOS (Part 4's naturalness baseline)
from scorers import UTMOSScorer  # noqa: E402
ev["utmos"] = UTMOSScorer().score(list(ev.wav))

# ---- pronunciation relative to the same sentence: real recording if any, else median over speakers
real = ev[ev.system == "real"].set_index("item_id").gop
med = ev[ev.system != "real"].groupby(["system", "target_lang", "text"]).gop.median()
ev["gop_ref"] = [real[i] if i in real.index else med[(s, tl, t)] if s != "real" else np.nan
                 for s, i, tl, t in zip(ev.system, ev.item_id, ev.target_lang, ev.text)]
ev["rel_gop"] = ev.gop - ev.gop_ref
ev.drop(columns=["wav"]).to_csv(OUT / "triage_scores.csv", index=False)

# ---- listening list for the first system
P = json.load(open(GEN / "prompts.json", encoding="utf-8"))
base = ev[ev.system == SYSTEMS[0]].copy()
base["wrong_language"] = base.detected_lang != base.target_lang
reasons = {}
rng = np.random.default_rng(0)


def add(df, why):
    for i in df.item_id:
        reasons.setdefault(i, []).append(why)


for tl in ("hi", "ta", "en"):
    d = base[base.target_lang == tl]
    add(d.nsmallest(4, "rel_gop"), "pronunciation")
    add(d.nsmallest(4, "speaker_similarity"), "similarity")
    add(d.nsmallest(3, "utmos"), "naturalness")
    add(d[d.wrong_language], "wrong_language")
    add(d[d.accent_err.astype(int) > 0].nsmallest(3, "rel_gop"), "accent_flag")
    rest = d[~d.item_id.isin(reasons)]
    add(rest.iloc[rng.choice(len(rest), min(4, len(rest)), replace=False)], "random")

L = base[base.item_id.isin(reasons)].copy()
L["reasons"] = [";".join(reasons[i]) for i in L.item_id]
L["wav_path"] = [str(GEN / SYSTEMS[0] / f"{i}.wav") for i in L.item_id]
L["enroll_path"] = [man.enroll_path[i] for i in L.item_id]
L["prompt_path"] = [P[s]["path"] for s in L.speaker]
L["ref_path"] = [man.ref_path[i] for i in L.item_id]
L = L.sample(frac=1, random_state=0)  # shuffled, so listeners cannot guess why a clip is on the list
cols = ["item_id", "system", "set", "speaker", "gender", "enroll_lang", "target_lang", "text", "reasons",
        "speaker_similarity", "intelligibility", "detected_lang", "accent_err", "gop", "rel_gop", "utmos",
        "mms_hyp", "suspect_words", "hyp", "wav_path", "enroll_path", "prompt_path", "ref_path"]
L[cols].to_csv(OUT / "listen_list.csv", index=False)
print(f"scored {len(ev)} clips; listening list {len(L)} clips:",
      L.groupby("target_lang").size().to_dict(), "| reasons:",
      pd.Series([r for rs in reasons.values() for r in rs]).value_counts().to_dict())
