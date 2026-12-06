"""Build the private Kaggle dataset and kernel folders for the demo.mp4 clips (Team 3089, Track 1).

Voice: Part 2 speaker C (English enrollment, 25.3 s). The team chose Kaggle for this run; C's clip and C's real
Hindi/Tamil recordings go into a PRIVATE Kaggle dataset only. Never make the dataset or the kernel public.

usage (repo root, any Python 3):  python -I demo/kaggle/make_bundle.py [--owner <kaggle user>]
  then:  kaggle datasets create  -p demo/kaggle/build/dataset -r zip          (first time; later: datasets version)
         kaggle kernels push     -p demo/kaggle/build/kernel
         kaggle kernels output   <owner>/rime-3089-demo-gpu -p demo/kaggle/out
build/ holds a voice clip: it is git-ignored and must stay out of git.

Bundle contents (demo_bundle/):
  frozen/   git archive of the frozen code commit 43128ae: Part 2 (midterm phase-1, phase-2, finetune hashes), Part3, Part4
  inputs/   mai.csv (our 8 Maithili sentences), demoC/inputs (C's enrollment clip, enrollment.csv, sentences.csv with
            3 cross-language test sentences), real/ (C's real recordings of those sentences), part3/ (the frozen
            dev-run rewrites of 5 replies: our frontend and sarvam-m)
  check_demo.py"""
import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

FROZEN = "43128ae"
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TS = REPO / "Part-2" / "part-2 submissions" / "test_set" / "part2"
XL = ["C_hi_01", "C_hi_02", "C_ta_01"]                                  # segment 3: C (English) in Hindi and Tamil
REPLIES = ["ta-en-007", "ta-en-013", "ta-en-018", "hi-en-001", "hi-en-014"]   # segment 2 candidates + failure
PATHS = ["Part-2/midterm phase-1", "Part-2/midterm phase-2", "Part-2/finetune/omnivoice_v1.sha256",
         "Part-2/finetune/omnivoice_baseline.sha256", "Part-2/finetune/fetch_checkpoints.sh", "Part3", "Part4"]

ap = argparse.ArgumentParser()
ap.add_argument("--owner", default="gellanagasaikrishna")
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")

build = HERE / "build"
shutil.rmtree(build, ignore_errors=True)
B = build / "dataset" / "demo_bundle"
(B / "frozen").mkdir(parents=True)

# 1. frozen code, straight from the commit (not the working tree)
tar = build / "frozen.tar"
subprocess.run(["git", "-C", str(REPO), "-c", "core.autocrlf=false", "archive", "--format=tar", "-o", str(tar), FROZEN, "--", *PATHS], check=True)
shutil.unpack_archive(str(tar), str(B / "frozen"))
tar.unlink()
for p in list((B / "frozen").rglob("*")):   # no audio from the code tree (e.g. Part3/dev_ref): only C's voice goes up
    if p.suffix.lower() in (".wav", ".flac", ".mp3"):
        p.unlink()

# 2. inputs
I = B / "inputs"
(I / "demoC" / "inputs").mkdir(parents=True)
(I / "real").mkdir()
(I / "part3").mkdir()
with open(I / "mai.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["sentence_id", "text"])
    for r in csv.DictReader(open(REPO / "demo" / "app" / "data" / "maithili_3089.csv", encoding="utf-8")):
        w.writerow([r["sentence_id"], r["text"]])
shutil.copyfile(TS / "inputs" / "enrollment" / "C_enroll_en.wav", I / "demoC" / "inputs" / "C_enroll_en.wav")
with open(I / "demoC" / "inputs" / "enrollment.csv", "w", newline="", encoding="utf-8") as f:
    f.write("speaker_id,enrollment_file,enrollment_language,duration_s\nC,C_enroll_en.wav,en,25.3\n")
sent = {r["sentence_id"]: r for r in csv.DictReader(open(TS / "inputs" / "sentences.csv", encoding="utf-8"))}
with open(I / "demoC" / "inputs" / "sentences.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["sentence_id", "speaker_id", "language", "text"], lineterminator="\n")
    w.writeheader()
    for s in XL:
        w.writerow({k: sent[s][k] for k in w.fieldnames})
        shutil.copyfile(TS / "answers" / f"{s}.wav", I / "real" / f"{s}.wav")
for src, dst in (("model_rewrites.jsonl", "system_rewrites.jsonl"), ("baseline_rewrites.jsonl", "baseline_rewrites.jsonl")):
    rows = {json.loads(l)["id"]: l for l in open(REPO / "Part3" / "outputs" / src, encoding="utf-8") if l.strip()}
    with open(I / "part3" / dst, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(rows[i] if rows[i].endswith("\n") else rows[i] + "\n" for i in REPLIES)
shutil.copyfile(HERE / "check_demo.py", B / "check_demo.py")
(B / "BUNDLE_3089.txt").write_text(f"Team 3089 demo bundle, frozen code {FROZEN}. Private: contains a voice clip.\n")
json.dump({"title": "rime-3089-demo-inputs", "id": f"{a.owner}/rime-3089-demo-inputs",
           "licenses": [{"name": "other"}]}, open(build / "dataset" / "dataset-metadata.json", "w"), indent=1)

# 3. kernel
K = build / "kernel"
K.mkdir()
shutil.copyfile(HERE / "run_demo_gpu.py", K / "run_demo_gpu.py")
json.dump({"id": f"{a.owner}/rime-3089-demo-gpu", "title": "rime-3089-demo-gpu", "code_file": "run_demo_gpu.py",
           "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True,
           "enable_tpu": False, "enable_internet": True, "keywords": [],
           "dataset_sources": [f"{a.owner}/rime-3089-demo-inputs"], "kernel_sources": [],
           "competition_sources": [], "model_sources": [], "machine_shape": "NvidiaTeslaT4"},
          open(K / "kernel-metadata.json", "w"), indent=1)

n = sum(1 for _ in B.rglob("*") if _.is_file())
mb = sum(p.stat().st_size for p in B.rglob("*") if p.is_file()) / 1e6
print(f"bundle: {n} files, {mb:.1f} MB -> {build}")

# 4. Colab fallback: the same bundle plus the job script in one zip, and the notebook next to it
C = build / "colab"
C.mkdir()
shutil.copyfile(HERE / "run_demo_gpu.py", B / "run_demo_gpu.py")
shutil.make_archive(str(C / "demo_bundle_colab"), "zip", root_dir=str(build / "dataset"), base_dir="demo_bundle")
(B / "run_demo_gpu.py").unlink()
shutil.copyfile(HERE / "run_demo_colab.ipynb", C / "run_demo_colab.ipynb")
print(f"colab: {C / 'demo_bundle_colab.zip'} + run_demo_colab.ipynb")
