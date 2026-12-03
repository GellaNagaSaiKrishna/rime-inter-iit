"""Rebuild Daksh's audio_store/ from the Vaani dataset (no Google Drive needed).

Daksh named every transcribed clip by the SHA-256 of its raw audio bytes as stored in Vaani
(ARTPARK-IISc/Vaani, audio/Maithili, revision 9e6ed4f9...). So hashing each Vaani row's audio bytes and keeping the
hashes listed in baseline_pipeline_manifest.csv (which contains every v1 clip) gives byte-identical files.

Runs alongside the download: processes each shard once its .done marker exists, until all 146 are done.
usage: python extract_audio_store.py
"""
import hashlib
import time
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

SHARDS = Path("/mnt/HDD/rime/vaani/audio/Maithili")
OUT = Path("/mnt/HDD/rime/daksh/audio_store")
MAN = Path("/mnt/HDD/rime/vedant-repos/rime-inter-iit-latest/rime_track1_part1_maithili/references/original/"
           "baseline_artifacts/baseline_pipeline_manifest.csv")
OUT.mkdir(parents=True, exist_ok=True)
want = set(pd.read_csv(MAN).audio_sha256)
done = set()
while len(done) < 146:
    for marker in sorted(SHARDS.glob("*.parquet.done")):
        shard = marker.with_suffix("")  # strip .done
        if shard.name in done or not shard.exists():
            continue
        f = pq.ParquetFile(shard)
        n = 0
        for rg in range(f.num_row_groups):  # one row group at a time keeps memory low
            for a in f.read_row_group(rg, columns=["audio"]).column("audio").to_pylist():
                h = hashlib.sha256(a["bytes"]).hexdigest()
                if h in want:
                    p = OUT / f"{h}.wav"
                    if not p.exists():
                        p.write_bytes(a["bytes"])
                    n += 1
        done.add(shard.name)
        have = sum(1 for _ in OUT.glob("*.wav"))
        print(f"{shard.name}: {n} manifest clips | shards {len(done)}/146 | audio_store {have}/{len(want)}", flush=True)
    time.sleep(20)
print("EXTRACT DONE")
