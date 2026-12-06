"""Build data/parts.json: the numbers and text examples app.py shows for Parts 1, 3 and 4 (nothing else is read at page
load, so the page needs no pandas/pyarrow). Text and numbers only: no Part 1 corpus audio is copied or linked.
usage: <demo venv python> -I make_part_data.py [--repo <code repo>]     (pandas + pyarrow, for the Part 1 diagnostics)
Sources, all committed in the repo:
  Part 1  Part1/outputs/manifests/pipeline_manifest.csv (+ _metadata.json), the baseline manifest, the diagnostics
          parquet (kept/dropped examples) and rime_track1_part1_maithili/outputs/manifests/ (with the untranscribed pool)
  Part 3  Part3/README.md section 6 (frozen results with the final voice)
  Part 4  Part4/naturalness/design_choices.md (MANGO dev), Part4/pronunciation/results/pair_dev/summary.csv,
          Part4/speaker_similarity/results/sanity_*_mango.csv"""
import argparse
import sys
import csv
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--repo", default=str(HERE.parents[1]))
a = ap.parse_args()
R = Path(a.repo)


def speakers_districts(pair_ids):
    # Vaani pair ids: IISc_VaaniProject_<x>_<State>_<District>_<speaker id>_...
    parts = [p.split("_") for p in pair_ids]
    return len({(p[4], p[5]) for p in parts if len(p) > 5}), len({p[4] for p in parts if len(p) > 4})


# ------------------------------------------------------------------ Part 1
p1 = R / "Part1"
meta = json.load(open(p1 / "outputs/manifests/pipeline_manifest_metadata.json", encoding="utf-8"))
man = pd.read_csv(p1 / "outputs/manifests/pipeline_manifest.csv")
base = pd.read_csv(p1 / meta["baseline_manifest"])
diag = pd.read_parquet(p1 / "outputs/pair_diagnostics.parquet")
spk_m, dist_m = speakers_districts(man["pair_id"])
spk_b, dist_b = speakers_districts(base["pair_id"])
final_meta_p = R / "rime_track1_part1_maithili/outputs/manifests/pipeline_manifest_metadata.json"
final_meta = json.load(open(final_meta_p, encoding="utf-8")) if final_meta_p.exists() else {}

kept = set(man["pair_id"])
d = diag[diag["status"] == "ok"].copy()
d["kept"] = d["pair_id"].isin(kept)


def why_dropped(r):
    if r["speech_frame_ratio"] < 0.50:
        return f"too little speech (speech ratio {r['speech_frame_ratio']:.2f} < 0.50)"
    if r["clipping_fraction"] > 0.001:
        return f"clipped audio ({r['clipping_fraction']:.4f} > 0.001)"
    if r["hindi_aux_marker_hits"] > 0:
        return f"Hindi auxiliary/copula in the transcript ({int(r['hindi_aux_marker_hits'])} hit(s))"
    if r["text_lid_pred"] == "und" and r["audio_lid_hin_prob"] > 0.20:
        return f"too few Maithili markers and the audio sounds Hindi (Hindi LID {r['audio_lid_hin_prob']:.2f} > 0.20)"
    if r["text_lid_pred"] == "und" and r["asr_cer"] > 0.45:
        return f"transcript does not match the audio (ASR CER {r['asr_cer']:.2f} > 0.45)"
    return "too few distinctive Maithili markers"


def why_kept(r):
    if r["maithili_distinctive_hits"] >= 1:
        return f"distinctive Maithili markers ({int(r['maithili_distinctive_hits'])}), no Hindi auxiliaries"
    return f"clean undetermined text, low Hindi LID ({r['audio_lid_hin_prob']:.2f}), ASR CER {r['asr_cer']:.2f}"


short = d[d["transcript"].str.len().between(20, 70)].sort_values("pair_id")
ex_kept = [{"text": r["transcript"], "why": why_kept(r), "seconds": round(float(r["duration_sec"]), 1)}
           for _, r in short[short["kept"]].head(400).sample(4, random_state=0).iterrows()]
drop = short[~short["kept"]].copy()
drop["why"] = drop.apply(why_dropped, axis=1)
ex_drop = []
for key in ("Hindi auxiliary", "audio sounds Hindi", "too little speech", "does not match"):
    g = drop[drop["why"].str.contains(key)]
    if len(g):
        r = g.iloc[len(g) // 2]
        ex_drop.append({"text": r["transcript"], "why": r["why"], "seconds": round(float(r["duration_sec"]), 1)})

sent = list(csv.DictReader(open(p1 / "test_set/part1/inputs/sentences.csv", encoding="utf-8")))
part1 = {
    "source": "ARTPARK-IISc/Vaani @ 9e6ed4f9, Maithili config",
    "frozen": {"pairs": len(man), "hours": meta["pipeline_manifest_hours"], "speakers": spk_m, "districts": dist_m,
               "sha256": meta["pipeline_manifest_sha256"], "file": "Part1/outputs/manifests/pipeline_manifest.csv"},
    "baseline": {"pairs": len(base), "hours": 18.06, "speakers": spk_b, "districts": dist_b,
                 "sha256": meta["baseline_manifest_sha256"]},
    "with_untranscribed": ({"pairs": final_meta.get("pipeline_manifest_clips"),
                            "hours": final_meta.get("pipeline_manifest_hours"),
                            "sha256": final_meta.get("pipeline_manifest_sha256"),
                            "file": "rime_track1_part1_maithili/outputs/manifests/pipeline_manifest.csv"}
                           if final_meta else None),
    "yield": meta["pipeline1_transcribed"]["yield"],
    "rule": meta["pipeline1_transcribed"]["rule"],
    "audit": {"reviewed": final_meta.get("batch1_eval_n_reviewed", 196), "retained": final_meta.get("batch1_retained", 89),
              "baseline_precision": final_meta.get("batch1_baseline_ps_precision", 0.766),
              "pipeline_precision": final_meta.get("batch1_pipeline_ps_precision", 0.978),
              "pipeline_ci95": final_meta.get("batch1_pipeline_ps_ci95", [0.922, 0.994])},
    "examples_kept": ex_kept,
    "examples_dropped": ex_drop,
    "held_out_sentences": len(sent),
}

# ------------------------------------------------------------------ Part 3 (Part3/README.md section 6, final voice)
part3 = {
    "rows": [["Baseline (sarvam-m + Appendix C prompt)", 0.721, 0.358, 0.857, 0.313],
             ["Rules v3", 0.763, 0.808, None, None],
             ["Ours: model v5 + verifier (final)", 0.813, 0.808, 0.857, 0.740]],
    "cols": ["System", "Dev hi-en", "Dev ta-en", "Test hi-en", "Test ta-en"],
    "note": "Facts and names read correctly (lenient), through the same Part 2 voice (v1/checkpoint-600) and ASR. "
            "Dev 20 + 20 replies, test 50 + 50. Tamil replies translated into Hindi on dev: baseline 8/20, ours 0/20.",
    "source": "Part3/README.md, section 6",
}

# ------------------------------------------------------------------ Part 4 (dev results)
pp = list(csv.DictReader(open(R / "Part4/pronunciation/results/pair_dev/summary.csv", encoding="utf-8")))
wid = {(r["method"], r["language"]): float(r["word_identification"]) for r in pp}
sim = {}
for model in ("ecapa", "wavlm_sv"):
    for r in csv.DictReader(open(R / f"Part4/speaker_similarity/results/sanity_{model}_mango.csv", encoding="utf-8")):
        sim[(model, r["lang"])] = float(r["auc_same_real>cloned"])
part4 = {
    "cols": ["Criterion (dev measure)", "Language", "Baseline evaluator", "Our evaluator"],
    "rows": [["Naturalness: agreement with listeners (Spearman, MANGO dev, 75 clips)", "Hindi", 0.087, 0.414],
             ["Naturalness: agreement with listeners (Spearman, MANGO dev, 75 clips)", "Tamil", 0.495, 0.770],
             ["Naturalness: pairwise ranking accuracy", "Hindi", 0.558, 0.742],
             ["Naturalness: pairwise ranking accuracy", "Tamil", 0.734, 0.895],
             ["Pronunciation: minimal-pair word identification (40 clips)", "Hindi",
              wid[("whisper_match", "hi")], wid[("ctc_mms", "hi")]],
             ["Pronunciation: minimal-pair word identification (40 clips)", "Tamil",
              wid[("whisper_match", "ta")], wid[("ctc_mms", "ta")]],
             ["Speaker similarity: real recording ranked above its clone (AUC, MANGO)", "Hindi",
              sim[("wavlm_sv", "hindi")], sim[("ecapa", "hindi")]],
             ["Speaker similarity: real recording ranked above its clone (AUC, MANGO)", "Tamil",
              sim[("wavlm_sv", "tamil")], sim[("ecapa", "tamil")]]],
    "systems": {"ours": "naturalness: ridge on a wav2vec2 layer + UTMOS (trained on MANGO); pronunciation: MMS-1b-all "
                        "CTC log-probability of the text; speaker similarity: ECAPA-TDNN cosine",
                "baseline": "naturalness: UTMOS; pronunciation: Whisper-large-v3, 1 + 4 max(0, 1 - CER); speaker "
                            "similarity: WavLM-SV cosine"},
    "source": "Part4/naturalness/design_choices.md, Part4/pronunciation/results/pair_dev/summary.csv, "
              "Part4/speaker_similarity/results/sanity_*_mango.csv",
}

out = HERE / "data" / "parts.json"
json.dump({"part1": part1, "part3": part3, "part4": part4}, open(out, "w", encoding="utf-8"), ensure_ascii=False,
          indent=1)
print(f"wrote {out}")
print(json.dumps({k: part1[k] for k in ("frozen", "baseline", "with_untranscribed", "audit")}, indent=1))
for e in part1["examples_kept"] + part1["examples_dropped"]:
    print(e)
