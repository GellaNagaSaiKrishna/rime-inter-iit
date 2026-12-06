"""Download the public models the app loads, at the pinned revisions, into HF_HOME (default demo/.hf), so the first
request does not wait for the downloads. Only the files transformers/omnivoice load are fetched (Whisper's repo
is 24.7 GB with every format; this takes its 3.1 GB safetensors).
usage: <demo venv python> prefetch_models.py [--part4]
--part4 also fetches what our Part 4 evaluator (Part4/evaluate.py --system ours) loads: MMS-1b-all with its Hindi and
Tamil adapters, wav2vec2-base, ECAPA-TDNN and UTMOS22 (about 4.7 GB more; UTMOS goes to TORCH_HOME, default
demo/.hf/torch). The baseline evaluator needs only Whisper, WavLM-SV and UTMOS."""
import argparse
import os
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HOME", str(DEMO / ".hf"))
os.environ.setdefault("TORCH_HOME", str(Path(os.environ["HF_HOME"]) / "torch"))
from huggingface_hub import snapshot_download  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--part4", action="store_true")
a = ap.parse_args()

MODELS = [
    ("k2-fsa/OmniVoice", "c5fdb5ccb189668d56333f77ba2629f4cd7535f4", None),                  # Part 2 baseline
    ("openai/whisper-large-v3", "06f233fe06e710322aca913c1bc4249a0d71fce1",                   # prompt transcript
     ["*.json", "model.safetensors", "*.txt", "*.tiktoken"]),
    ("microsoft/wavlm-base-plus-sv", "feb593a6c23c1cc3d9510425c29b0a14d2b07b1e", None),       # similarity score
]
if a.part4:   # revisions as in Part4/common/hf.py and Part4/naturalness/ridge.py (freeze.txt, Part 4 block)
    MODELS += [
        ("facebook/mms-1b-all", "3d33597edbdaaba14a8e858e2c8caa76e3cec0cd",
         ["*.json", "model.safetensors", "adapter.hin.safetensors", "adapter.tam.safetensors"]),
        ("facebook/wav2vec2-base", "0b5b8e868dd84f03fd87d01f9c4ff0f080fecfe8", ["*.json", "pytorch_model.bin"]),
        ("speechbrain/spkrec-ecapa-voxceleb", "0f99f2d0ebe89ac095bcc5903c4dd8f72b367286", None),
    ]
for repo, rev, allow in MODELS:
    p = snapshot_download(repo, revision=rev, allow_patterns=allow)
    print(f"{repo}@{rev[:8]} -> {p}", flush=True)
if a.part4:
    import torch
    torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True)
    print("UTMOS22 strong (tarepan/SpeechMOS:v1.2.0) ->", torch.hub.get_dir(), flush=True)
print("HF_HOME =", os.environ["HF_HOME"])
