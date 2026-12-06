"""Check every demo clip: Whisper-large-v3 transcript, CER, duration, WavLM-SV similarity to speaker C's enrollment
clip (and, for the cross-language sentences, to C's real recording of the same sentence), plus whether every Part 2
run used the same prompt window and transcript. Uses the frozen Part 2 helpers (p2common), so the numbers match the
Part 2 scoring. Maithili has no Whisper language: it is transcribed as Hindi (Devanagari), so its CER is a rough guide.
usage: python check_demo.py <work dir>   -> <work dir>/check.json"""
import csv
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
sys.path.insert(0, str(W / "frozen" / "Part-2" / "midterm phase-1"))
import soundfile as sf  # noqa: E402
from p2common import WavLMSV, Whisper, cer  # noqa: E402

INP = W / "inputs"
ENROLL = INP / "demoC" / "inputs" / "C_enroll_en.wav"
REAL = {f"demoC/{p.stem}": p for p in (INP / "real").glob("*.wav")}   # xl item ids are <folder>/<sentence_id>
LABEL = {"omnivoice_v1_k0": "ours", "omnivoice_baseline_k0": "voice-gain baseline", "omnivoice_k0": "stock OmniVoice",
         "system": "ours (our frontend's rewrite)", "baseline": "sarvam-m baseline rewrite", "raw": "raw reply"}

clips, windows = [], {}
for seg in ("mai", "xl"):
    if not (W / f"{seg}.csv").exists():
        continue
    man = {r["item_id"]: r for r in csv.DictReader(open(W / f"{seg}.csv", encoding="utf-8"))}
    for d in sorted(p for p in (W / seg).glob("*_k0") if p.is_dir()):
        pj = W / seg / f"prompts_{d.name.removesuffix('_k0')}.json"
        if pj.exists():
            windows[f"{seg}/{d.name}"] = {k: [v.get("window"), v.get("text")] for k, v in json.load(open(pj, encoding="utf-8")).items()}
        for item, r in man.items():
            p = d / f"{item}.wav"
            clips.append({"segment": seg, "system": LABEL.get(d.name, d.name), "dir": d.name, "item_id": item,
                          "path": str(p.relative_to(W)), "lang": r["target_lang"], "text": r["text"], "exists": p.exists()})
for sysdir in ("system", "baseline", "raw"):
    src = "baseline" if sysdir == "baseline" else "system"
    rw = INP / "part3" / f"{src}_rewrites.jsonl"
    if not rw.exists():
        continue
    for line in open(rw, encoding="utf-8"):
        r = json.loads(line)
        p = W / "part3" / sysdir / f"{r['id']}.wav"
        clips.append({"segment": "part3", "system": LABEL[sysdir], "dir": sysdir, "item_id": r["id"],
                      "path": str(p.relative_to(W)), "lang": "hi" if r["id"].startswith("hi") else "ta",
                      "text": r["raw"] if sysdir == "raw" else r["rewrite"], "raw": r["raw"], "exists": p.exists()})
ref = json.load(open(W / "part3" / "ref.json", encoding="utf-8")) if (W / "part3" / "ref.json").exists() else {}
same = len({json.dumps(v, ensure_ascii=False, sort_keys=True) for v in windows.values()}) == 1 if windows else None

asr, sv = Whisper(), WavLMSV()
e_enroll = sv.embed(str(ENROLL))
e_real = {k: sv.embed(str(v)) for k, v in REAL.items()}
for c in clips:
    if not c["exists"]:
        continue
    p = W / c["path"]
    c["seconds"] = round(sf.info(str(p)).duration, 2)
    c["asr"] = asr([str(p)], "hi" if c["lang"] in ("mai", "hi") else c["lang"])[0]
    c["cer"] = round(cer(c["asr"], c["text"]), 3)
    e = sv.embed(str(p))
    c["sim_enroll"] = round(sv.cos(e, e_enroll), 4)
    if c["item_id"] in e_real:
        c["sim_real_recording"] = round(sv.cos(e, e_real[c["item_id"]]), 4)
real = {}
for k, v in REAL.items():   # C's real recordings, transcribed and compared the same way, as a reference point
    lang = "ta" if "_ta_" in k else "hi"
    real[k] = {"seconds": round(sf.info(str(v)).duration, 2), "asr": asr([str(v)], lang)[0],
               "sim_enroll": round(sv.cos(e_real[k], e_enroll), 4)}

out = {"same_prompt_window_all_part2_runs": same, "part2_prompts": windows, "part3_ref": ref,
       "missing": [c["path"] for c in clips if not c["exists"]], "clips": clips, "real_recordings": real,
       "enroll_seconds": round(sf.info(str(ENROLL)).duration, 2)}
json.dump(out, open(W / "check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for c in clips:
    print(f"{c['segment']:5} {c['system'][:24]:24} {c['item_id']:22} {c.get('seconds', '-'):>6}s "
          f"cer={c.get('cer', '-')} sim={c.get('sim_enroll', '-')} | {c.get('asr', 'MISSING')}")
print("same prompt window in all Part 2 runs:", same, "| missing:", len(out["missing"]))
