"""Training JSONLs for the frozen manifests (id = the clip's SHA-256: Vaani pair_ids contain ".wav_", which the
webdataset tar format cuts at the dot), with every clip's SHA-256 checked against the manifest.
Audio: /mnt/HDD/rime/daksh/audio_store/<sha256>.wav (rebuilt from Vaani by extract_audio_store.py). Stops on any
missing or mismatched file, so the trained data is exactly the frozen manifest."""
import hashlib, json, sys
from pathlib import Path
import pandas as pd
P = "/mnt/HDD/rime/vedant-repos/rime-inter-iit-latest/rime_track1_part1_maithili"
A = Path("/mnt/HDD/rime/daksh/audio_store")
for run, man in (("v1", f"{P}/outputs/manifests/pipeline_manifest.csv"),
                 ("baseline", f"{P}/references/original/baseline_artifacts/baseline_pipeline_manifest.csv")):
    d = pd.read_csv(man); bad = []
    with open(f"/mnt/HDD/rime/p1p2/data/mai_{run}.jsonl", "w", encoding="utf-8") as f:
        for r in d.itertuples():
            p = A / f"{r.audio_sha256}.wav"
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != r.audio_sha256:
                bad.append(r.pair_id); continue
            f.write(json.dumps({"id": r.audio_sha256, "audio_path": str(p), "text": r.transcript, "language_id": "mai"},
                               ensure_ascii=False) + "\n")
    print(f"{run}: {len(d) - len(bad)}/{len(d)} clips verified")
    if bad:
        sys.exit(f"{run}: {len(bad)} clips missing or mismatched, e.g. {bad[:3]}")
