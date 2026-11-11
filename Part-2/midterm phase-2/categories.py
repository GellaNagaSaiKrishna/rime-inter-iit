"""Recompute error categories and accent-error counts from results/per_item.csv (no GPU needed).
Whisper labels spoken Hindi as Urdu ("ur") for near-identical speech, so ur counts as hi.
Writes results/error_categories.csv and results/results_part2.csv (pooled own + FLEURS dev, n=100 per language;
baseline = baseline_k0, current = inlp3_bo4).

usage: python categories.py [--results results] [--current inlp3_bo4]"""
import argparse
import csv
from collections import defaultdict

ap = argparse.ArgumentParser()
ap.add_argument("--results", default="results")
ap.add_argument("--current", default="inlp3_bo4")
a = ap.parse_args()
rows = list(csv.DictReader(open(f"{a.results}/per_item.csv", encoding="utf-8")))
err = defaultdict(int)
for r in rows:
    det = "hi" if r["detected_lang"] == "ur" else r["detected_lang"]
    c = float(r["intelligibility"])
    cats = (["wrong_language"] if det != r["target_lang"] else []) + \
           (["content_failure"] if c > 0.5 else ["mispronunciation"] if c > 0.15 else []) + \
           (["accent_error"] if int(r["accent_err"]) else [])
    for k in cats or ["ok"]:
        err[(r["set"], r["system"], k)] += 1
with open(f"{a.results}/error_categories.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["set", "system", "category", "count"])
    for k in sorted(err):
        w.writerow([*k, err[k]])

agg = defaultdict(list)
for r in rows:
    if r["system"] in ("baseline_k0", a.current):
        agg[(r["system"], r["target_lang"], "speaker_similarity")].append(float(r["speaker_similarity"]))
        agg[(r["system"], r["target_lang"], "intelligibility")].append(float(r["intelligibility"]))
with open(f"{a.results}/results_part2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["track", "part", "language", "system", "measure", "value", "n_items"])
    for m in ("speaker_similarity", "intelligibility"):
        for l in ("hi", "ta", "en"):
            for s, name in (("baseline_k0", "baseline"), (a.current, "current")):
                v = agg[(s, l, m)]
                w.writerow([1, 2, l, name, m, f"{sum(v) / len(v):.3f}", len(v)])
print(open(f"{a.results}/results_part2.csv").read())
