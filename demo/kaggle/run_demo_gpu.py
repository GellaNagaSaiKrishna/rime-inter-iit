"""Team 3089 demo.mp4 clips on a Kaggle T4, with the frozen code (43128ae) and the frozen checkpoints.
One generation per clip: seeds are per item ID, so a rerun gives the same audio. Nothing is picked or edited here.

Segments (demo.md), all in Part 2 speaker C's voice (English enrollment), one prompt window for every segment:
  1  Part 1+2  our 8 Maithili sentences: ours (v1/checkpoint-600) vs voice-gain baseline (baseline/checkpoint-600)
               Part-2/midterm phase-2: build_dev.py --voice-test, synth2.py --backend omnivoice --checkpoint
  2  Part 3    5 mixed-language replies, frozen dev-run rewrites (our frontend, sarvam-m) and the raw reply, each
               read by v1: Part3/ref_speaker.py on the same prompt window, Part3/synthesize.py --tts omnivoice
  3  Part 2    C (English) reading 3 Hindi/Tamil test sentences: ours (v1) vs stock OmniVoice c5fdb5cc
  4  Part 4    Part4/evaluate.py --system ours and --system baseline on every clip above (seed 0)
  +  check     Whisper-large-v3 transcript, CER and WavLM-SV similarity for every clip (Part 2's p2common)
Output: /kaggle/working/demo_clips.tgz (private: cloned voice) and run.log.
Input: the private dataset built by demo/kaggle/make_bundle.py (Kaggle), or its zip uploaded to Colab
(run_demo_colab.ipynb)."""
import csv
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Kaggle by default; on Colab set DEMO_OUT=/content/out (the notebook does)
WK, T = Path(os.environ.get("DEMO_OUT", "/kaggle/working")), Path("/tmp/demo")
WK.mkdir(parents=True, exist_ok=True)
LOG = open(WK / "run.log", "a", encoding="utf-8")
PY = sys.executable
DRIVE = {"v1": "125aGF63ixQaLyiDzcLnC8csoZ3xVuEbI", "baseline": "1wKguy1fDBIxqCgiLaQeVvoKpQd0ADn0r"}   # fetch_checkpoints.sh
ok = {}


def sh(cmd, cwd=T, check=True):
    print("+", cmd, flush=True)
    LOG.write(f"\n+ {cmd}\n")
    LOG.flush()
    p = subprocess.run(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    LOG.write(p.stdout)
    LOG.flush()
    print(p.stdout[-4000:], flush=True)
    if check and p.returncode:
        raise SystemExit(f"failed ({p.returncode}): {cmd}")
    return p.returncode == 0


def q(p):
    return f"'{p}'"


# 0. bundle -> /tmp/demo
bundle = Path(sorted(glob.glob("/kaggle/input/**/BUNDLE_3089.txt", recursive=True)
                     + glob.glob("/content/**/BUNDLE_3089.txt", recursive=True), key=len)[0]).parent
shutil.copytree(bundle, T, dirs_exist_ok=True)
R, CK = T / "frozen", T / "checkpoints"
P2 = R / "Part-2" / "midterm phase-2"
sh("nvidia-smi --query-gpu=name,memory.total --format=csv")
sh(f"{PY} -m pip install -q omnivoice==0.2.1 editdistance")

# 1. the two frozen checkpoints from their public links, checked against the frozen SHA-256 lists
CK.mkdir(exist_ok=True)
for r, fid in DRIVE.items():
    url = f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"
    sh(f"curl -fsSL --retry 5 --retry-all-errors -o checkpoints/omnivoice_{r}.zip '{url}'")
    sh(f"unzip -q -o checkpoints/omnivoice_{r}.zip -d checkpoints/{r} && rm checkpoints/omnivoice_{r}.zip")
    sh(f"sha256sum -c --quiet frozen/Part-2/finetune/omnivoice_{r}.sha256 && echo '{r} checkpoint: sha256 OK'")
V1, BASE = CK / "v1" / "checkpoint-600", CK / "baseline" / "checkpoint-600"
sh(f"{PY} -m pip freeze > {WK}/pip_freeze_voice.txt")

# 2. segments 1 and 3: Part 2 synthesis (frozen synth2.py)
I = T / "inputs"
sh(f"{PY} build_dev.py --voice-test {q(I / 'mai.csv')} {q(I / 'demoC')} C --out {q(T / 'mai.csv')}", cwd=P2)
sh(f"{PY} build_dev.py --test-sets {q(I / 'demoC')} --out {q(T / 'xl.csv')}", cwd=P2)
for man, ck in (("mai", V1), ("mai", BASE), ("xl", V1), ("xl", None)):
    flag = f"--checkpoint {q(ck)}" if ck else ""
    ok[f"{man}:{ck.parent.name if ck else 'stock'}"] = sh(
        f"{PY} synth2.py --backend omnivoice {flag} --manifest {q(T / f'{man}.csv')} --out {q(T / man)}", cwd=P2,
        check=False)

# 3. segment 2: Part 3, the same prompt window as segment 1 (synth2's window of C's clip), frozen rewrites
pw = sorted((T / "mai" / "prompts").rglob("*.wav"))
print("prompt windows:", pw, flush=True)
P3, O3 = R / "Part3", T / "part3"
O3.mkdir(exist_ok=True)
ok["part3:ref"] = sh(f"{PY} ref_speaker.py --ref_wav {q(pw[0])} --out {q(O3 / 'ref.json')}", cwd=P3, check=False)
for name, src, field in (("system", "system", "rewrite"), ("baseline", "baseline", "rewrite"), ("raw", "system", "raw")):
    ok[f"part3:{name}"] = sh(
        f"{PY} synthesize.py --rewrites {q(I / 'part3' / f'{src}_rewrites.jsonl')} --field {field} "
        f"--ref_json {q(O3 / 'ref.json')} --out_dir {q(O3 / name)} --tts omnivoice --voice_ckpt {q(V1)}", cwd=P3,
        check=False)

# 4. transcripts, CER, similarity, same-prompt check (before Part 4 changes the environment)
ok["check"] = sh(f"{PY} check_demo.py {q(T)}", check=False)

# 5. segment 4: Part 4 evaluator, ours vs baseline, on every clip (Maithili scored with the Hindi models)
sh(f"{PY} -m pip install -q 'speechbrain>=1.0'", check=False)
check = json.load(open(T / "check.json", encoding="utf-8")) if (T / "check.json").exists() else {"clips": []}
O4 = T / "part4"
O4.mkdir(exist_ok=True)
with open(O4 / "manifest.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["clip_id", "audio_path", "language", "text", "reference_audio_path", "target_word", "contrast"])
    for i, c in enumerate(x for x in check["clips"] if x.get("exists")):
        w.writerow([f"c{i:03d}", c["path"], "Tamil" if c["lang"] == "ta" else "Hindi", c["text"],
                    "inputs/demoC/inputs/C_enroll_en.wav", "", ""])
for s in ("ours", "baseline"):
    ok[f"part4:{s}"] = sh(f"{PY} {q(R / 'Part4' / 'evaluate.py')} --manifest {q(O4 / 'manifest.csv')} --audio-root {q(T)} "
                          f"--out {q(O4 / f'part4_{s}.csv')} --system {s} --seed 0", check=False)
sh(f"{PY} -m pip freeze > {WK}/pip_freeze_part4.txt", check=False)

# 6. results
json.dump(ok, open(T / "steps.json", "w"), indent=1)
keep = [p for p in ("steps.json", "check.json", "mai.csv", "xl.csv", "mai", "xl", "part3", "part4", "inputs/part3",
                    "inputs/mai.csv", "inputs/demoC/inputs/sentences.csv") if (T / p).exists()]
sh(f"tar czf {WK}/demo_clips.tgz " + " ".join(q(p) for p in keep))
print("steps:", json.dumps(ok), flush=True)
LOG.write("\nsteps: " + json.dumps(ok) + "\n")
