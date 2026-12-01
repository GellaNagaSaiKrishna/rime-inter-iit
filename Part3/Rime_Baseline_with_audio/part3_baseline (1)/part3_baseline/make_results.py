"""Merge outputs/*_summary.csv + timing into outputs/results_part3.csv (rows for the mid-term results.csv)."""
import csv, glob, json, os, statistics as st, sys
d = sys.argv[1] if len(sys.argv) > 1 else "outputs"
rows = []
for p in sorted(glob.glob(os.path.join(d, "*_summary.csv"))):
    rows += list(csv.DictReader(open(p)))
lat = os.path.join(d, "baseline_wavs", "synth_log.jsonl")
if os.path.exists(lat):
    L = [json.loads(l) for l in open(lat)]
    ttfa = sorted(x["time_to_first_audio"] for x in L)
    rows.append({"system": "baseline_latency", "pair": "all", "n_replies": len(L),
                 "median_llm_s": st.median(x["llm_seconds"] or 0 for x in L),
                 "median_tts_s": st.median(x["tts_seconds"] for x in L),
                 "median_time_to_first_audio_s": st.median(ttfa)})
keys = []
for r in rows:
    keys += [k for k in r if k not in keys]
with open(os.path.join(d, "results_part3.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
print(open(os.path.join(d, "results_part3.csv")).read())
