"""
Manifest parsing, validation, and schema definitions.
"""
import csv
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
from ..utils.hashing import compute_file_sha256


class ManifestValidator:
    """Validates baseline and pipeline manifests against competition rules."""

    @staticmethod
    def inspect_manifest(manifest_path: Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")

        file_sha256 = compute_file_sha256(manifest_path)
        rows: List[Dict[str, Any]] = []
        pair_ids: List[str] = []
        audio_hashes: List[str] = []

        with open(manifest_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            for row in reader:
                pid = row.get("pair_id", "").strip()
                pair_ids.append(pid)
                ahash = row.get("audio_sha256", row.get("audio_hash", "")).strip()
                if ahash:
                    audio_hashes.append(ahash)
                rows.append(row)

        row_count = len(rows)
        unique_pids = len(set(pair_ids))
        unique_hashes = len(set(audio_hashes)) if audio_hashes else None
        is_sorted = pair_ids == sorted(pair_ids)

        metrics = {
            "path": str(manifest_path),
            "sha256": file_sha256,
            "row_count": row_count,
            "fieldnames": fieldnames,
            "unique_pair_ids": unique_pids,
            "all_pair_ids_unique": unique_pids == row_count,
            "unique_audio_hashes": unique_hashes,
            "all_audio_hashes_unique": (unique_hashes == row_count) if unique_hashes else None,
            "is_sorted_by_pair_id": is_sorted,
        }
        return metrics, rows
