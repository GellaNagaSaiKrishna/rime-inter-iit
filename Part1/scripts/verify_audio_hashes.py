#!/usr/bin/env python3
"""
Verify audio SHA-256 hashes against manifest entries.
"""
import argparse
import csv
import logging
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.utils.hashing import compute_file_sha256

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s")
logger = logging.getLogger("VerifyAudioHashes")


def verify_audio_hashes(manifest_path: Path, audio_store_dir: Path, sample_limit: int = 100):
    with open(manifest_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    logger.info("Total rows in manifest: %d. Verifying up to %d audio files...", len(rows), sample_limit)
    mismatches = 0
    missing = 0
    checked = 0

    for r in rows[:sample_limit]:
        pid = r.get("pair_id", "")
        expected_hash = r.get("audio_sha256", r.get("audio_hash", "")).strip()
        audio_path_str = r.get("audio_path", r.get("audio_filepath", ""))

        target_file = audio_store_dir / f"{pid}.wav"
        if not target_file.exists() and audio_path_str:
            target_file = audio_store_dir / Path(audio_path_str).name
        if not target_file.exists() and audio_path_str:
            target_file = Path(audio_path_str)

        if not target_file.exists():
            missing += 1
            continue

        actual_hash = compute_file_sha256(target_file)
        if expected_hash and actual_hash.lower() != expected_hash.lower():
            mismatches += 1
        checked += 1

    logger.info("Checked: %d | Missing: %d | Hash Mismatches: %d", checked, missing, mismatches)
    return {"checked": checked, "missing": missing, "mismatches": mismatches}


def main():
    parser = argparse.ArgumentParser(description="Verify audio file hashes against manifest")
    parser.add_argument("--manifest", type=str, required=True)
    parser.add_argument("--audio_store", type=str, required=True)
    parser.add_argument("--sample_limit", type=int, default=100)
    args = parser.parse_args()

    verify_audio_hashes(Path(args.manifest), Path(args.audio_store), args.sample_limit)


if __name__ == "__main__":
    main()
