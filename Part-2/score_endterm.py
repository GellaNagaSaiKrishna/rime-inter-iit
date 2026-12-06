"""End-term Part 2 automatic measures on the locked outputs, against the organizers' reference recordings.

Implements "After the answers are released" (End-Term Instructions) and Appendix A of the problem statement:
  speaker similarity  microsoft/wavlm-base-plus-sv cosine between the item's enrollment clip and the audio
  intelligibility     openai/whisper-large-v3, language forced to the item's target language, CER against `text`
Per target language (hi, ta, en; 25 items each), for our system, the baseline and the reference recordings:
  similarity ratio    = clip(mean sim / mean reference sim, 0, 1)       (reference <= 0: clip(own mean, 0, 1))
  intelligibility     = clip((1 - mean CER) / (1 - mean ref CER), 0, 1)  (1 - ref CER <= 0: clip(1 - own CER, 0, 1))
  points              = 2 x mean ratio over the 3 languages + 1.5 x mean ratio over the 3 languages (max 3.5)
CER text normalisation is the official one: Unicode NFC, lowercase, punctuation (Unicode category P*) deleted,
whitespace collapsed; spaces count as characters. The frozen p2common.normalize (which also drops the nukta and
zero-width characters) is reported beside it as a side check only.

95% CIs follow Appendix A: items of a language sorted by pooled ID in UTF-8 byte order; replicate r = 1..1000,
draw j = 0..24 -> position sha256("<seed>|bootstrap|<key>|r|j") mod 25, with keys
part2_speaker_similarity/<lang> and part2_intelligibility/<lang>; system, baseline and reference use the same draws
(paired). In each replicate both our mean and the reference mean are recomputed on the drawn items, then the clipped
ratio, then the equal-weight average over the three languages. Interval = sorted replicate values at zero-based
positions 24 and 974.

Models, revisions, audio loading and the bootstrap helpers are imported unchanged from the frozen code
(Part-2/midterm phase-1/p2common.py, Part4/score.py). Nothing is written next to the inputs or outputs.

usage: python Part-2/score_endterm.py --items <part2>/items.csv --references <answers>/part2/references.csv \
           --system outputs/part2/system --baseline outputs/part2/baseline --seed 20261203 --out <dir>
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import platform
import sys
import unicodedata
from pathlib import Path

import editdistance
import numpy as np
import soundfile as sf
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "midterm phase-1"))
import p2common  # noqa: E402
from p2common import WHISPER_REV, WAVLM_REV, Whisper, WavLMSV  # noqa: E402

_spec = importlib.util.spec_from_file_location("part4_score", HERE.parent / "Part4" / "score.py")
p4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p4)  # main-guarded: defines functions only

LANGS = ("hi", "ta", "en")
CONDS = ("system", "baseline", "reference")
SIM_FLAG, CER_FLAG = 0.85, 0.30  # sanity flags for reference recordings (reported, never dropped)


def normalize_official(text: str) -> str:
    """NFC, lowercase, punctuation removed, whitespace collapsed (End-Term Instructions, Part 2)."""
    text = unicodedata.normalize("NFC", text).lower()
    text = "".join(c for c in text if not unicodedata.category(c).startswith("P"))
    return " ".join(text.split())


def cer_official(hyp: str, ref: str) -> float:
    h, r = normalize_official(hyp), normalize_official(ref)
    return editdistance.eval(h, r) / max(len(r), 1)


def clip01(x):
    return float(min(max(x, 0.0), 1.0))


def sim_ratio(own, ref):
    return clip01(own / ref if ref > 0 else own)


def int_ratio(own_cer, ref_cer):
    return clip01((1 - own_cer) / (1 - ref_cer) if (1 - ref_cer) > 0 else 1 - own_cer)


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True, help="released part2/items.csv (enrollment_audio relative to it)")
    ap.add_argument("--references", required=True, help="answers part2/references.csv (reference_recording relative to it)")
    ap.add_argument("--system", required=True, help="locked outputs/part2/system (<team>/<item>.wav)")
    ap.add_argument("--baseline", required=True, help="locked outputs/part2/baseline (<team>/<item>.wav)")
    ap.add_argument("--seed", required=True, help="Appendix A seed (SEED.txt)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--asr-batch", type=int, default=8, help="Whisper batch size (fixed for reproducibility)")
    a = ap.parse_args()

    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items_csv, refs_csv = Path(a.items), Path(a.references)

    # ------------------------------------------------------------ inputs and checks
    items = list(csv.DictReader(open(items_csv, encoding="utf-8")))
    refs = {r["pooled_id"]: r for r in csv.DictReader(open(refs_csv, encoding="utf-8"))}
    problems = []
    if len(items) != 75 or set(refs) != {it["pooled_id"] for it in items}:
        problems.append(f"item/reference ID sets differ: {len(items)} items, {len(refs)} references")
    for it in items:
        r = refs.get(it["pooled_id"])
        if r and (r["text"] != it["text"] or r["target_language"] != it["target_language"]
                  or r["pooled_speaker_id"] != it["pooled_speaker_id"]):
            problems.append(f"{it['pooled_id']}: reference text/language/speaker differs from items.csv")
        if it["target_language"] not in LANGS:
            problems.append(f"{it['pooled_id']}: unknown target language {it['target_language']}")
        it["enroll_path"] = str(items_csv.parent / it["enrollment_audio"])
        team, item = it["pooled_id"].split("/", 1)
        it["path_system"] = str(Path(a.system) / team / f"{item}.wav")
        it["path_baseline"] = str(Path(a.baseline) / team / f"{item}.wav")
        it["path_reference"] = str(refs_csv.parent / r["reference_recording"]) if r else ""
    for it in items:
        for p in [it["enroll_path"]] + [it[f"path_{c}"] for c in CONDS]:
            if not p or not Path(p).is_file():
                problems.append(f"{it['pooled_id']}: missing audio {p}")
            elif sf.info(p).frames == 0:
                problems.append(f"{it['pooled_id']}: empty audio {p}")
    if problems:
        sys.exit("input check failed:\n  " + "\n  ".join(problems))
    by_lang = {l: p4.utf8_sorted([it["pooled_id"] for it in items if it["target_language"] == l]) for l in LANGS}
    for l in LANGS:
        if len(by_lang[l]) != 25:
            sys.exit(f"{l}: {len(by_lang[l])} items, expected 25")
    print("inputs ok: 75 items, 25 per language; every enrollment, system, baseline and reference file present")

    rows = {(it["pooled_id"], c): {"pooled_id": it["pooled_id"], "target_language": it["target_language"],
                                   "enrollment_language": it["enrollment_language"], "condition": c,
                                   "audio": it[f"path_{c}"], "duration_s": round(sf.info(it[f"path_{c}"]).duration, 3),
                                   "text": it["text"]}
            for it in items for c in CONDS}
    long = [k for k, r in rows.items() if r["duration_s"] > 30]
    if long:
        print("warning: clips over 30 s (Whisper reads the first 30 s only):", long)

    # ------------------------------------------------------------ speaker similarity
    sv = WavLMSV()
    enroll = {}
    for it in items:
        if it["enroll_path"] not in enroll:
            enroll[it["enroll_path"]] = sv.embed(it["enroll_path"])
    for it in items:
        for c in CONDS:
            rows[(it["pooled_id"], c)]["similarity"] = sv.cos(enroll[it["enroll_path"]], sv.embed(it[f"path_{c}"]))
    del sv
    torch.cuda.empty_cache()
    print("similarity done")

    # ------------------------------------------------------------ intelligibility
    asr = Whisper(batch_size=a.asr_batch)
    for l in LANGS:
        for c in CONDS:
            keys = [(pid, c) for pid in by_lang[l]]
            for k, h in zip(keys, asr([rows[k]["audio"] for k in keys], l)):
                rows[k]["hypothesis"] = h
                rows[k]["cer"] = cer_official(h, rows[k]["text"])
                rows[k]["cer_frozen_normalize"] = p2common.cer(h, rows[k]["text"])
        print(f"ASR {l} done")
    del asr
    torch.cuda.empty_cache()

    cols = ["pooled_id", "target_language", "enrollment_language", "condition", "similarity", "cer",
            "cer_frozen_normalize", "duration_s", "hypothesis", "text", "audio"]
    with open(out / "per_item.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        for l in LANGS:
            for pid in by_lang[l]:
                for c in CONDS:
                    w.writerow({**rows[(pid, c)], "similarity": f"{rows[(pid, c)]['similarity']:.6f}",
                                "cer": f"{rows[(pid, c)]['cer']:.6f}",
                                "cer_frozen_normalize": f"{rows[(pid, c)]['cer_frozen_normalize']:.6f}"})

    # ------------------------------------------------------------ point values and Appendix A bootstrap
    # arrays [lang][cond] -> per-item values in UTF-8 order
    V = {m: {l: {c: np.array([rows[(pid, c)][m] for pid in by_lang[l]]) for c in CONDS} for l in LANGS}
         for m in ("similarity", "cer", "cer_frozen_normalize")}

    def measures(idx, cer_key="cer"):
        """All reported quantities for item positions idx = {(measure, lang): positions}."""
        res = {}
        for c in CONDS:
            for l in LANGS:
                res[f"similarity/{c}/{l}"] = float(V["similarity"][l][c][idx[("sim", l)]].mean())
                res[f"cer/{c}/{l}"] = float(V[cer_key][l][c][idx[("int", l)]].mean())
            res[f"similarity/{c}/avg"] = float(np.mean([res[f"similarity/{c}/{l}"] for l in LANGS]))
            res[f"cer/{c}/avg"] = float(np.mean([res[f"cer/{c}/{l}"] for l in LANGS]))
        for c in ("system", "baseline"):
            for l in LANGS:
                res[f"similarity_ratio/{c}/{l}"] = sim_ratio(res[f"similarity/{c}/{l}"], res[f"similarity/reference/{l}"])
                res[f"intelligibility_ratio/{c}/{l}"] = int_ratio(res[f"cer/{c}/{l}"], res[f"cer/reference/{l}"])
            res[f"similarity_ratio/{c}/avg"] = float(np.mean([res[f"similarity_ratio/{c}/{l}"] for l in LANGS]))
            res[f"intelligibility_ratio/{c}/avg"] = float(np.mean([res[f"intelligibility_ratio/{c}/{l}"] for l in LANGS]))
            res[f"points_similarity/{c}"] = 2.0 * res[f"similarity_ratio/{c}/avg"]
            res[f"points_intelligibility/{c}"] = 1.5 * res[f"intelligibility_ratio/{c}/avg"]
            res[f"points_total/{c}"] = res[f"points_similarity/{c}"] + res[f"points_intelligibility/{c}"]
        for k in [k for k in res if "/system" in k]:
            res[k.replace("/system", "/difference", 1)] = res[k] - res[k.replace("/system", "/baseline", 1)]
        return res

    full = {(m, l): np.arange(25) for m in ("sim", "int") for l in LANGS}
    point = measures(full)
    point_frozen_norm = measures(full, "cer_frozen_normalize")

    draws = {("sim", l): p4.bootstrap_draws(a.seed, f"part2_speaker_similarity/{l}", 25) for l in LANGS}
    draws.update({("int", l): p4.bootstrap_draws(a.seed, f"part2_intelligibility/{l}", 25) for l in LANGS})
    reps = [measures({k: d[r] for k, d in draws.items()}) for r in range(p4.N_REPLICATES)]
    results = {}
    for k, v in point.items():
        lo, hi = p4.ci([rep[k] for rep in reps])
        results[k] = {"value": round(v, 6), "ci_lo": round(lo, 6), "ci_hi": round(hi, 6)}

    flags = []
    for l in LANGS:
        for pid in by_lang[l]:
            r = rows[(pid, "reference")]
            if r["similarity"] < SIM_FLAG:
                flags.append({"pooled_id": pid, "flag": f"reference similarity {r['similarity']:.3f} < {SIM_FLAG}"})
            if r["cer"] > CER_FLAG:
                flags.append({"pooled_id": pid, "flag": f"reference CER {r['cer']:.3f} > {CER_FLAG}",
                              "hypothesis": r["hypothesis"], "text": r["text"]})

    report = {
        "seed": a.seed,
        "n_replicates": p4.N_REPLICATES,
        "ci_positions": [24, 974],
        "bootstrap_keys": [f"part2_speaker_similarity/{l}" for l in LANGS] + [f"part2_intelligibility/{l}" for l in LANGS],
        "ratio_in_replicate": "both our mean and the reference mean recomputed on the drawn items, then the clipped ratio",
        "normalisation": "official: NFC, lowercase, Unicode punctuation (P*) removed, whitespace collapsed",
        "models": {"whisper": f"openai/whisper-large-v3@{WHISPER_REV}", "wavlm": f"microsoft/wavlm-base-plus-sv@{WAVLM_REV}"},
        "inputs_sha256": {"items.csv": sha256_file(items_csv), "references.csv": sha256_file(refs_csv)},
        "environment": {"python": platform.python_version(), "torch": torch.__version__,
                        "transformers": __import__("transformers").__version__,
                        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
                        "asr_batch": a.asr_batch},
        "results": results,
        "side_check_frozen_normalize": {k: round(v, 6) for k, v in point_frozen_norm.items()
                                        if k.startswith(("cer/", "intelligibility_ratio/", "points_"))},
        "reference_flags": flags,
    }
    json.dump(report, open(out / "points.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["quantity", "value", "ci_lo", "ci_hi"])
        for k, v in results.items():
            w.writerow([k, v["value"], v["ci_lo"], v["ci_hi"]])

    print("\n quantity                              value     95% CI")
    show = [f"similarity/{c}/{l}" for c in CONDS for l in LANGS + ("avg",)] + \
           [f"cer/{c}/{l}" for c in CONDS for l in LANGS + ("avg",)] + \
           [f"{m}/{c}" for m in ("points_similarity", "points_intelligibility", "points_total")
            for c in ("system", "baseline", "difference")]
    for k in show:
        v = results[k]
        print(f" {k:36s} {v['value']:8.4f}  [{v['ci_lo']:.4f}, {v['ci_hi']:.4f}]")
    print(f"\n reference flags: {len(flags)}")
    for fl in flags:
        print("  ", fl)
    print("wrote", out)


if __name__ == "__main__":
    main()
