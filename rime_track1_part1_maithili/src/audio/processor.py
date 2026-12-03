"""
Batch Audio Diagnostics Processor
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Processes audio clips from a manifest, extracts deterministic audio diagnostics,
and persists results incrementally to JSONL and CSV files with resumption support.
"""

import csv
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Set
import pandas as pd

from src.audio.diagnostics import compute_audio_diagnostics_from_file

logger = logging.getLogger(__name__)


class AudioDiagnosticsProcessor:
    """
    Orchestrates deterministic audio feature extraction over dataset manifests.
    Guarantees:
    - Zero modification to input manifests or audio files.
    - Exact pair_id and audio_sha256 identity preservation.
    - Robust error recording (missing files, corrupt audio) without dropping records.
    - Safe incremental resumption to support large-scale Colab execution.
    """

    def __init__(
        self,
        manifest_path: Union[str, Path],
        audio_search_dirs: Optional[List[Union[str, Path]]] = None,
        output_dir: Optional[Union[str, Path]] = None,
        batch_name: str = "baseline"
    ):
        self.manifest_path = Path(manifest_path)
        if not self.manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {self.manifest_path}")

        # Resolve search directories for audio files ({audio_sha256}.wav)
        self.audio_search_dirs: List[Path] = []
        if audio_search_dirs:
            for d in audio_search_dirs:
                if d:
                    self.audio_search_dirs.append(Path(d))

        # Default fallback search paths (Colab Drive path and local cache)
        default_colab_dir = Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili/audio_store")
        repo_root = Path(__file__).resolve().parent.parent.parent
        default_local_cache = repo_root / "app" / "data" / "audio_cache"

        if default_colab_dir not in self.audio_search_dirs:
            self.audio_search_dirs.append(default_colab_dir)
        if default_local_cache not in self.audio_search_dirs:
            self.audio_search_dirs.append(default_local_cache)

        # Output directory setup
        default_colab_out = Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics")
        if output_dir:
            self.output_dir = Path(output_dir)
        elif Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili").exists():
            self.output_dir = default_colab_out
        else:
            self.output_dir = repo_root / "outputs" / "audio_diagnostics"
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.batch_name = batch_name
        self.jsonl_path = self.output_dir / f"audio_diagnostics_{batch_name}.jsonl"
        self.csv_path = self.output_dir / f"audio_diagnostics_{batch_name}.csv"

    def locate_audio_file(self, audio_sha256: str, audio_path_manifest: Optional[str] = None) -> Optional[Path]:
        """
        Locates the physical audio file corresponding to a given SHA-256 hash or manifest path.
        """
        filename = f"{audio_sha256}.wav" if not audio_sha256.endswith(".wav") else audio_sha256

        # 1. Check configured audio search directories
        for sdir in self.audio_search_dirs:
            candidate = sdir / filename
            if candidate.exists():
                return candidate

        # 2. Check path specified in manifest directly
        if audio_path_manifest:
            candidate_manifest = Path(audio_path_manifest)
            if candidate_manifest.exists():
                return candidate_manifest

        return None

    def get_completed_pair_ids(self) -> Set[str]:
        """
        Reads existing JSONL output to identify already-processed pair_ids for resumption.
        Strict rule: ONLY records with status == 'ok' are considered completed.
        Missing, corrupt, hash_mismatch, and error records are NOT considered completed,
        making them eligible for retry without duplicating completed records.
        """
        completed = set()
        if not self.jsonl_path.exists():
            return completed

        try:
            with open(self.jsonl_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                        pair_id = record.get("pair_id")
                        status = record.get("status")
                        if pair_id and status == "ok":
                            completed.add(pair_id)
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logger.warning(f"Error reading existing progress from {self.jsonl_path}: {e}")

        return completed

    def process_records(
        self,
        sample_size: Optional[int] = None,
        pair_ids_filter: Optional[Set[str]] = None,
        resume: bool = True,
        overwrite: bool = False
    ) -> Dict[str, Any]:
        """
        Processes audio diagnostics across the manifest.

        Args:
            sample_size: Maximum number of records to process (None for entire manifest).
            pair_ids_filter: Optional set of specific pair_ids to process.
            resume: If True, skips records already present in the output JSONL.
            overwrite: If True, clears existing output files and restarts from scratch.

        Returns:
            Dict containing processing execution summary and metrics.
        """
        start_time = time.time()

        if overwrite and self.jsonl_path.exists():
            self.jsonl_path.unlink()
        if overwrite and self.csv_path.exists():
            self.csv_path.unlink()

        completed_pair_ids = self.get_completed_pair_ids() if resume else set()

        # Read manifest records
        records_to_process: List[Dict[str, str]] = []
        with open(self.manifest_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if sample_size is not None and idx >= sample_size:
                    break

                pair_id = row.get("pair_id", "").strip()
                if not pair_id:
                    continue

                if pair_ids_filter is not None and pair_id not in pair_ids_filter:
                    continue

                if resume and pair_id in completed_pair_ids:
                    continue

                records_to_process.append(row)

        total_to_process = len(records_to_process)
        logger.info(
            f"Starting audio diagnostics on {total_to_process} clips (Batch: {self.batch_name}, "
            f"Resume: {resume}, Completed prior: {len(completed_pair_ids)})."
        )

        success_count = 0
        missing_count = 0
        hash_mismatch_count = 0
        corrupt_count = 0
        error_count = 0

        # Open JSONL in append mode
        with open(self.jsonl_path, "a", encoding="utf-8") as f_out:
            for idx, row in enumerate(records_to_process):
                pair_id = row.get("pair_id", "").strip()
                audio_sha256 = row.get("audio_sha256", "").strip()
                manifest_path = row.get("audio_path", "").strip()

                # Locate file
                located_file = self.locate_audio_file(audio_sha256, manifest_path)
                file_to_inspect = located_file or Path(manifest_path)

                # Extract diagnostics with strict hash verification
                diag = compute_audio_diagnostics_from_file(
                    file_path=file_to_inspect,
                    pair_id=pair_id,
                    audio_sha256=audio_sha256,
                    expected_sha256=audio_sha256
                )

                # Track counts
                status = diag.get("status")
                if status == "ok":
                    success_count += 1
                elif status == "missing_file":
                    missing_count += 1
                elif status == "hash_mismatch":
                    hash_mismatch_count += 1
                elif status in ("corrupt_audio", "empty_file", "empty_audio"):
                    corrupt_count += 1
                else:
                    error_count += 1

                # Append record
                f_out.write(json.dumps(diag, ensure_ascii=False) + "\n")
                f_out.flush()

        elapsed = time.time() - start_time

        # Export tabular CSV from the aggregated JSONL file
        total_records_in_output = self.export_to_csv()

        summary = {
            "batch_name": self.batch_name,
            "manifest_path": str(self.manifest_path),
            "output_jsonl": str(self.jsonl_path),
            "output_csv": str(self.csv_path),
            "records_processed_this_run": total_to_process,
            "total_records_in_dataset": total_records_in_output,
            "success_count": success_count,
            "missing_count": missing_count,
            "hash_mismatch_count": hash_mismatch_count,
            "corrupt_count": corrupt_count,
            "error_count": error_count,
            "elapsed_seconds": round(elapsed, 3),
            "avg_ms_per_clip": round((elapsed / total_to_process * 1000), 2) if total_to_process > 0 else 0.0
        }

        logger.info(
            f"Finished audio diagnostics for {self.batch_name}: {success_count} ok, "
            f"{missing_count} missing, {hash_mismatch_count} hash mismatch, {corrupt_count} corrupt in {elapsed:.2f}s."
        )
        return summary

    def export_to_csv(self) -> int:
        """
        Reads all records in the JSONL output and exports a flat CSV.
        Deduplicates by pair_id (keeping the latest attempt) to guarantee
        that retries do not create duplicate rows in the CSV.
        """
        if not self.jsonl_path.exists():
            return 0

        rows = []
        with open(self.jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

        if not rows:
            return 0

        df = pd.DataFrame(rows)
        # Deduplicate by pair_id, keeping the latest record so retried records update in place
        df = df.drop_duplicates(subset=["pair_id"], keep="last")

        # Ensure priority identity columns appear first
        priority_cols = [
            "pair_id", "audio_sha256", "actual_audio_sha256", "status",
            "file_exists", "decoding_success", "duration_sec", "sample_rate"
        ]
        all_cols = list(df.columns)
        ordered_cols = [c for c in priority_cols if c in all_cols] + [c for c in all_cols if c not in priority_cols]
        df = df[ordered_cols]

        df.to_csv(self.csv_path, index=False, encoding="utf-8")
        return len(df)
