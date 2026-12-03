"""Does a fine-tuned OmniVoice speak Maithili, and still sound like the speaker?

For each model: the speakers (default our 3, A, B, C; --speakers all adds the 12 FLEURS dev speakers; each uses
its 5-10 s prompt window, as in Part 2) read 10 unseen Maithili sentences (Maithili Wikipedia; in no manifest, not
the held-out 100), with language="mai" and the Part 2 seed rule.
Scores per clip:
  p_mai, p_hin  MMS-LID-4017 probabilities (the model Daksh's pipeline uses to tell Maithili from Hindi)
  cer_mai       MMS-1b-all with its Maithili adapter, greedy CTC, against the sentence
  cer_ic        IndicConformer-600M (mai, RNNT) against the sentence: not used to select any Part 1 data for v1
  similarity    WavLM-SV cosine to the speaker's enrollment clip (A, B, C) or prompt clip (FLEURS speakers)
With --compare a,b: paired bootstrap (1,000 resamples of sentence x speaker items, seed 0) of a - b per measure.

usage: python maithili_eval.py --model stock=<snapshot dir> --model v1=<checkpoint dir> --out <dir>
Generation needs omnivoice (p2-omnivoice env); when every WAV exists it is skipped, so scoring can run in an env
with onnxruntime for IndicConformer (the repo env).
"""
import argparse
import csv
import json
import sys
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

sys.path.insert(0, "/home/rime/vedant/rime-inter-iit/Part-2/midterm phase-1")
from p2common import WavLMSV, cer, load_16k, write_wav  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", action="append", required=True, help="name=path (OmniVoice snapshot or checkpoint dir)")
ap.add_argument("--out", required=True)
ap.add_argument("--sentences", default="/mnt/HDD/rime/p1p2/data/maithili_dev_sentences.csv")
ap.add_argument("--prompts", default="/mnt/HDD/rime/saikrishna/p2/gen/prompts.json")
ap.add_argument("--speakers", default="A,B,C", help="comma list, or 'all' (every speaker in --prompts)")
ap.add_argument("--generate-only", action="store_true", help="stop after writing the WAVs")
ap.add_argument("--compare", action="append", default=[], help="a,b: paired bootstrap of model a minus model b")
a = ap.parse_args()
out = Path(a.out)
sents = list(csv.DictReader(open(a.sentences, encoding="utf-8")))
P = json.load(open(a.prompts, encoding="utf-8"))
if a.speakers != "all":
    P = {s: P[s] for s in a.speakers.split(",")}
ENROLL = {s: p["path"] for s, p in P.items()}
ENROLL.update({s: f for s, f in {"A": "/mnt/HDD/rime/saikrishna/wav/A_enroll_hi.wav",
                                  "B": "/mnt/HDD/rime/saikrishna/wav/B_enroll_ta.wav",
                                  "C": "/mnt/HDD/rime/saikrishna/wav/C_enroll_en.wav"}.items() if s in P})
MMS_LID_REV, MMS_ASR_REV = "6adb04d61a52e5989b0e65f0d59d4755d81a94e3", "3d33597edbdaaba14a8e858e2c8caa76e3cec0cd"
CONFORMER_REV = "2a77d305038dfc502fd9464e7d028b90381976cb"

# ---- generate
clips = []
for spec in a.model:
    name, path = spec.split("=", 1)
    m = None
    for spk, p in P.items():
        for s in sents:
            iid = f"{spk}_{s['sentence_id']}"
            f = out / name / f"{iid}.wav"
            if not f.exists():
                if m is None:
                    from omnivoice import OmniVoice
                    m = OmniVoice.from_pretrained(path, device_map="cuda:0", dtype=torch.float16)
                torch.manual_seed(zlib.crc32(iid.encode()) % 2 ** 31)
                w = m.generate(text=s["text"], language="mai", ref_audio=p["path"], ref_text=p["text"])[0]
                write_wav(f, np.asarray(w, np.float32), 24000)
            clips.append({"model": name, "speaker": spk, "sentence_id": s["sentence_id"], "text": s["text"], "path": str(f)})
    del m
    torch.cuda.empty_cache()

if a.generate_only:
    sys.exit(f"generated {len(clips)} clips")

# ---- language ID (Maithili vs Hindi)
from transformers import AutoFeatureExtractor, AutoModelForAudioClassification, AutoProcessor, Wav2Vec2ForCTC  # noqa
fe = AutoFeatureExtractor.from_pretrained("facebook/mms-lid-4017", revision=MMS_LID_REV)
lid = AutoModelForAudioClassification.from_pretrained("facebook/mms-lid-4017", revision=MMS_LID_REV).to("cuda:0").eval()
l2i = {v: int(k) for k, v in lid.config.id2label.items()}  # label2id is empty in this transformers version
i_mai, i_hin = l2i["mai"], l2i["hin"]
with torch.no_grad():
    for c in clips:
        x = fe(load_16k(c["path"]).numpy(), sampling_rate=16000, return_tensors="pt").to("cuda:0")
        pr = lid(**x).logits[0].float().softmax(-1)
        c["p_mai"], c["p_hin"] = float(pr[i_mai]), float(pr[i_hin])
del lid
torch.cuda.empty_cache()

# ---- Maithili ASR CER
proc = AutoProcessor.from_pretrained("facebook/mms-1b-all", revision=MMS_ASR_REV)
asr = Wav2Vec2ForCTC.from_pretrained("facebook/mms-1b-all", revision=MMS_ASR_REV).to("cuda:0").eval()
proc.tokenizer.set_target_lang("mai")
asr.load_adapter("mai")
with torch.no_grad():
    for c in clips:
        x = proc(load_16k(c["path"]).numpy(), sampling_rate=16000, return_tensors="pt").to("cuda:0")
        c["hyp"] = proc.decode(asr(**x).logits.argmax(-1)[0])
        c["cer_mai"] = cer(c["hyp"], c["text"])
del asr
torch.cuda.empty_cache()

# ---- IndicConformer CER (independent of the MMS ASR that scored Pipeline 1's clips)
from transformers import AutoModel  # noqa: E402
ic = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True,
                               revision=CONFORMER_REV)
with torch.no_grad():
    for c in clips:
        h = ic(load_16k(c["path"]).unsqueeze(0), "mai", "rnnt")
        c["hyp_ic"] = h[0] if isinstance(h, (list, tuple)) else str(h)
        c["cer_ic"] = cer(c["hyp_ic"], c["text"])
del ic
torch.cuda.empty_cache()

# ---- speaker similarity (official WavLM-SV)
sv = WavLMSV()
ref = {s: sv.embed(p) for s, p in ENROLL.items()}
for c in clips:
    c["similarity"] = sv.cos(ref[c["speaker"]], sv.embed(c["path"]))

with open(out / "maithili_eval.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(clips[0]))
    w.writeheader()
    w.writerows(clips)
print(f"{len(P)} speakers x {len(sents)} sentences")
print(f"{'model':8} {'P(Maithili)':>11} {'P(Hindi)':>9} {'heard as Maithili':>18} {'CER(mms)':>9} {'CER(ic)':>8} {'similarity':>11}")
for name in dict.fromkeys(c["model"] for c in clips):
    g = [c for c in clips if c["model"] == name]
    mai = np.mean([c["p_mai"] > c["p_hin"] for c in g])
    print(f"{name:8} {np.mean([c['p_mai'] for c in g]):11.3f} {np.mean([c['p_hin'] for c in g]):9.3f} "
          f"{mai:18.0%} {np.mean([c['cer_mai'] for c in g]):9.3f} {np.mean([c['cer_ic'] for c in g]):8.3f} "
          f"{np.mean([c['similarity'] for c in g]):11.3f}")

rows = []
for pair in a.compare:
    x, y = pair.split(",")
    by = {(c["model"], c["speaker"], c["sentence_id"]): c for c in clips}
    keys = sorted({(c["speaker"], c["sentence_id"]) for c in clips})
    rng = np.random.default_rng(0)
    draws = rng.integers(0, len(keys), (1000, len(keys)))
    for meas in ("cer_mai", "cer_ic", "similarity", "p_mai", "p_hin"):
        d = np.array([by[(x, *k)][meas] - by[(y, *k)][meas] for k in keys])
        boot = d[draws].mean(1)
        rows.append({"a": x, "b": y, "measure": meas, "mean_a": np.mean([by[(x, *k)][meas] for k in keys]),
                     "mean_b": np.mean([by[(y, *k)][meas] for k in keys]), "diff": d.mean(),
                     "ci_lo": np.percentile(boot, 2.5), "ci_hi": np.percentile(boot, 97.5), "n": len(keys)})
if rows:
    with open(out / "maithili_compare.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    print(f"\n{'a - b':18} {'measure':11} {'a':>7} {'b':>7} {'diff':>8} {'95% CI':>18}")
    for r in rows:
        print(f"{r['a'] + ' - ' + r['b']:18} {r['measure']:11} {r['mean_a']:7.3f} {r['mean_b']:7.3f} {r['diff']:8.4f} "
              f"[{r['ci_lo']:7.4f}, {r['ci_hi']:7.4f}]")
