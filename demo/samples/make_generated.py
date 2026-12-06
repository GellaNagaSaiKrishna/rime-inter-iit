"""Make the clips in samples/generated/ through the app's worker (same synthesis and seeds as the app).

Voice: the Part 3 reference speaker (our own recording, consent recorded in data_manifest). The A/B/C test speakers
are not used here: their consent to a demo is not confirmed.
usage: <demo venv python> -I make_generated.py [--systems v1,stock]
Writes generated/<item>__<system>.wav and generated/manifest.csv (Whisper-large-v3 transcript, CER and WavLM-SV
similarity to the enrollment clip for each clip)."""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
S = Path(__file__).resolve().parent
DEMO = S.parent
REPO = DEMO.parent
CK = REPO / "Part-2" / "finetune" / "checkpoints"
VOICE, VOICE_LANG = S / "voices" / "part3_reference_hindi.wav", "hi"

ap = argparse.ArgumentParser()
ap.add_argument("--systems", default="v1,stock")
a = ap.parse_args()
systems = a.systems.split(",")

mai = {r["id"]: r for r in csv.DictReader(open(S / "texts" / "maithili.csv", encoding="utf-8"))}
rep = {r["id"]: r for r in csv.DictReader(open(S / "texts" / "part3_replies.csv", encoding="utf-8"))}
OURS, BASE = "our Part 3 rewrite", "sarvam-m baseline rewrite"
# (output name, text, language, seed key as the app derives it, systems or None for all of --systems)
ITEMS = [("mai_073", mai["mai_073"]["text"], "mai", "voice/3089__mai_073", None),
         ("mai_045", mai["mai_045"]["text"], "mai", "voice/3089__mai_045", None),
         ("mai_028_failure", mai["mai_028"]["text"], "mai", "voice/3089__mai_028", ["v1"]),
         ("ta-en-005_raw", rep["ta-en-005"]["raw reply"], "ta", "ta-en-005", ["v1"]),
         ("ta-en-005_our_rewrite", rep["ta-en-005"][OURS], "ta", rep["ta-en-005"][OURS], ["v1"]),
         ("hi-en-001_our_rewrite", rep["hi-en-001"][OURS], "hi", rep["hi-en-001"][OURS], ["v1"]),
         ("hi-en-001_sarvam_rewrite", rep["hi-en-001"][BASE], "hi", rep["hi-en-001"][BASE], ["v1"])]

work = Path(tempfile.mkdtemp(prefix="demo_samples_"))
py = DEMO / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
env = dict(os.environ, HF_HOME=os.environ.get("HF_HOME", str(DEMO / ".hf")))
p = subprocess.Popen([str(py), str(DEMO / "app" / "worker.py"), "--frozen", str(REPO),
                      "--v1", str(CK / "v1" / "checkpoint-600"), "--voicegain", str(CK / "baseline" / "checkpoint-600"),
                      "--out", str(work)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=open(work / "worker.log", "w"), text=True, encoding="utf-8", env=env)


def req(**r):
    p.stdin.write(json.dumps(r, ensure_ascii=False) + "\n")
    p.stdin.flush()
    res = json.loads(p.stdout.readline())
    if not res.get("ok"):
        sys.exit(f"{r['op']} failed: {res.get('error')} (log: {work / 'worker.log'})")
    return res


out = S / "generated"
out.mkdir(exist_ok=True)
pr = req(op="prompt", wav=str(VOICE), lang=VOICE_LANG)
print(f"prompt window {pr['window']} s: {pr['text']}", flush=True)
rows = []
for sysk in systems:   # one system at a time: on a CPU only one model fits in memory
    for name, text, lang, key, only in ITEMS:
        if only and sysk not in only:
            continue
        seed = zlib.crc32(key.encode()) % 2 ** 31
        r = req(op="synth", system=sysk, text=text, lang=lang, prompt_path=pr["path"], prompt_text=pr["text"],
                seed=seed, name=f"{name}_{sysk}")
        dst = out / f"{name}__{sysk}.wav"
        shutil.copyfile(r["path"], dst)
        rows.append({"file": dst.name, "system": sysk, "lang": lang, "seed": seed, "text": text,
                     "seconds": r["seconds"], "gen_seconds": r["gen_seconds"]})
        print(f"{dst.name}: {r['seconds']} s audio in {r['gen_seconds']} s", flush=True)
sc = req(op="score", items=[{"path": str(out / x["file"]), "text": x["text"], "lang": x["lang"]} for x in rows],
         enroll=str(VOICE))["items"]
for x, s in zip(rows, sc):
    x.update(asr=s["asr"], cer=s["cer"], sim_enroll=s["sim_enroll"])
p.stdin.close()
p.wait()
with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
shutil.rmtree(work, ignore_errors=True)
print(f"wrote {len(rows)} clips and manifest.csv to {out}")
