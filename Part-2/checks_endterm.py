"""Extra end-term Part 2 checks on the locked outputs (not official measures; for the report's errors by category).

Reads the per_item.csv written by score_endterm.py (audio paths, texts, official CER) and adds:
  p_target        Whisper-large-v3 probability of the target language at the first decoding step, Urdu added to Hindi
                  (the language-ID measure of the frozen eval2.py, same pinned model)
  wrong_language  Whisper's most likely language (Urdu counted as Hindi) differs from the target
  digit split     official CER on items whose text has a digit, a symbol or % (dates, times, currency, units)
                  against plain-text items
for our system, the baseline and the reference recordings. 95% CIs use the Appendix A draws with our own keys
part2_p_target/<lang> and part2_wrong_language/<lang> (no official key exists for these checks), 1,000 replicates,
positions 24 and 974, paired across conditions, languages resampled separately and averaged with equal weight.

usage: python Part-2/checks_endterm.py --per-item <score_endterm out>/per_item.csv --seed 20261203 --out <dir>
"""
import argparse
import csv
import importlib.util
import json
import sys
import unicodedata
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "midterm phase-1"))
from p2common import DEVICE, WHISPER_REV, Whisper, load_16k  # noqa: E402

_spec = importlib.util.spec_from_file_location("part4_score", HERE.parent / "Part4" / "score.py")
p4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p4)

LANGS = ("hi", "ta", "en")
CONDS = ("system", "baseline", "reference")


def has_digit_or_symbol(text):
    return any(unicodedata.category(c) == "Nd" or unicodedata.category(c).startswith("S") or c == "%" for c in text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-item", required=True)
    ap.add_argument("--seed", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = list(csv.DictReader(open(a.per_item, encoding="utf-8")))
    if len(rows) != 225:
        sys.exit(f"expected 225 rows (75 items x 3 conditions), got {len(rows)}")
    R = {(r["pooled_id"], r["condition"]): r for r in rows}
    by_lang = {l: p4.utf8_sorted({r["pooled_id"] for r in rows if r["target_language"] == l}) for l in LANGS}

    # ------------------------------------------------------------ language ID (as in the frozen eval2.py)
    asr = Whisper(batch_size=1)
    lang_tok = {k.strip("<|>"): v for k, v in asr.model.generation_config.lang_to_id.items()}

    @torch.no_grad()
    def lid(path):
        f = asr.proc(load_16k(path).numpy(), sampling_rate=16000, return_tensors="pt").input_features.to(DEVICE, torch.float16)
        dec = torch.tensor([[asr.model.generation_config.decoder_start_token_id]], device=DEVICE)
        logits = asr.model(input_features=f, decoder_input_ids=dec).logits[0, -1].float()
        pr = torch.softmax(logits[list(lang_tok.values())], -1).cpu().numpy()
        probs = dict(zip(lang_tok, pr.tolist()))
        return max(probs, key=probs.get), probs

    for r in rows:
        det, probs = lid(r["audio"])
        det = {"ur": "hi"}.get(det, det)
        t = r["target_language"]
        r["detected_language"] = det
        r["p_target"] = probs[t] + (probs.get("ur", 0.0) if t == "hi" else 0.0)
        r["wrong_language"] = int(det != t)
        r["digits_or_symbols"] = int(has_digit_or_symbol(r["text"]))
    print("language ID done")

    cols = ["pooled_id", "target_language", "condition", "detected_language", "p_target", "wrong_language",
            "digits_or_symbols", "cer"]
    with open(out / "per_item_checks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        for l in LANGS:
            for pid in by_lang[l]:
                for c in CONDS:
                    r = R[(pid, c)]
                    w.writerow({**r, "p_target": f"{r['p_target']:.6f}"})

    # ------------------------------------------------------------ summaries with Appendix A CIs
    V = {m: {l: {c: np.array([float(R[(pid, c)][m]) for pid in by_lang[l]]) for c in CONDS} for l in LANGS}
         for m in ("p_target", "wrong_language")}

    def stats(idx):
        res = {}
        for m in ("p_target", "wrong_language"):
            for c in CONDS:
                for l in LANGS:
                    res[f"{m}/{c}/{l}"] = float(V[m][l][c][idx[(m, l)]].mean())
                res[f"{m}/{c}/avg"] = float(np.mean([res[f"{m}/{c}/{l}"] for l in LANGS]))
            for l in LANGS + ("avg",):
                res[f"{m}/difference/{l}"] = res[f"{m}/system/{l}"] - res[f"{m}/baseline/{l}"]
        return res

    point = stats({(m, l): np.arange(len(by_lang[l])) for m in ("p_target", "wrong_language") for l in LANGS})
    draws = {(m, l): p4.bootstrap_draws(a.seed, f"part2_{m}/{l}", len(by_lang[l]))
             for m in ("p_target", "wrong_language") for l in LANGS}
    reps = [stats({k: d[i] for k, d in draws.items()}) for i in range(p4.N_REPLICATES)]
    results = {}
    for k, v in point.items():
        lo, hi = p4.ci([rep[k] for rep in reps])
        results[k] = {"value": round(v, 6), "ci_lo": round(lo, 6), "ci_hi": round(hi, 6)}
    counts = {f"wrong_language_count/{c}/{l}": int(sum(int(R[(pid, c)]["wrong_language"]) for pid in by_lang[l]))
              for c in CONDS for l in LANGS}

    digit = {}
    for c in CONDS:
        d = [float(R[(pid, c)]["cer"]) for l in LANGS for pid in by_lang[l] if R[(pid, c)]["digits_or_symbols"]]
        p = [float(R[(pid, c)]["cer"]) for l in LANGS for pid in by_lang[l] if not R[(pid, c)]["digits_or_symbols"]]
        digit[c] = {"n_digit_items": len(d), "cer_digit_items": round(float(np.mean(d)), 6),
                    "n_plain_items": len(p), "cer_plain_items": round(float(np.mean(p)), 6),
                    "share_of_summed_cer_from_digit_items": round(sum(d) / (sum(d) + sum(p)), 6)}
    wrong_items = {c: [f"{r['pooled_id']} ({r['target_language']} heard as {r['detected_language']})"
                       for r in rows if r["condition"] == c and r["wrong_language"]] for c in CONDS}

    report = {"note": "extra checks, not official measures; CI keys are our own", "seed": a.seed,
              "model": f"openai/whisper-large-v3@{WHISPER_REV}", "results": results, "wrong_language_counts": counts,
              "wrong_language_items": wrong_items, "digit_split_official_cer": digit}
    json.dump(report, open(out / "checks.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for k in [f"p_target/{c}/{l}" for c in ("system", "baseline", "reference", "difference") for l in LANGS + ("avg",)] + \
             [f"wrong_language/{c}/avg" for c in ("system", "baseline", "reference", "difference")]:
        v = results[k]
        print(f" {k:32s} {v['value']:8.4f}  [{v['ci_lo']:.4f}, {v['ci_hi']:.4f}]")
    print(json.dumps({"wrong_language_items": wrong_items, "digit_split": digit}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
