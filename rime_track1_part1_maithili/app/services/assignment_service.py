"""
Pilot Sample Loader & Queue Management
Populates reproducible pilot clips into the persistent database.
"""

import os
import csv
import logging
from typing import Optional
from pathlib import Path
from app.database.repository import AnnotationRepository

logger = logging.getLogger(__name__)


class AssignmentService:
    """Manages audio pair inventory and sequential assignment."""

    def __init__(self, repo: Optional[AnnotationRepository] = None):
        self.repo = repo or AnnotationRepository()

    def load_pilot_from_manifest(
        self,
        manifest_path: Optional[str] = None,
        sample_size: int = 25
    ) -> int:
        """
        Loads a reproducible pilot subset from baseline manifest into audio_pairs.
        Does NOT modify the baseline manifest.
        """
        if not manifest_path:
            repo_root = Path(__file__).resolve().parent.parent.parent
            manifest_path = repo_root / "references" / "original" / "baseline_artifacts" / "baseline_pipeline_manifest.csv"

        manifest_file = Path(manifest_path)
        if not manifest_file.exists():
            logger.error(f"Manifest not found at {manifest_file}")
            return 0

        inserted = 0
        with open(manifest_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if idx >= sample_size:
                    break

                pair_id = row.get("pair_id", "").strip()
                transcript = row.get("transcript", "").strip()
                audio_path = row.get("audio_path", "").strip()
                audio_sha256 = row.get("audio_sha256", "").strip()

                if not pair_id or not audio_sha256:
                    continue

                self.repo.add_audio_pair(
                    pair_id=pair_id,
                    audio_path=audio_path,
                    audio_sha256=audio_sha256,
                    transcript=transcript,
                    sample_group="pilot",
                    duration_sec=None,
                    district=None
                )
                inserted += 1

        self.repo.record_sample_batch(
            batch_id="pilot",
            sample_name="Pilot (25 clips)",
            source_file="baseline_pipeline_manifest.csv (head 25)",
            sample_size=inserted,
            seed=None,
            sampling_method="Sequential top-25 baseline clips",
            manifest_hash="a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d",
            is_active=False
        )

        logger.info(f"Loaded {inserted} pilot clips into database.")
        return inserted

    def load_batch_from_csv(
        self,
        csv_path: Optional[str] = None,
        sample_group: str = "batch1",
        sample_name: str = "Baseline Audit — 200 clips",
        seed: Optional[int] = 42,
        sampling_method: str = "Rime Appendix A hash selection: sha256_uint(seed|selection_name|pair_id)",
        manifest_hash: str = "a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d"
    ) -> int:
        """
        Loads the 200-clip internal baseline audit from CSV into audio_pairs under the specified sample_group.
        Preserves existing annotations and records batch metadata.
        """
        if not csv_path:
            repo_root = Path(__file__).resolve().parent.parent.parent
            csv_path = repo_root / "references" / "original" / "baseline_artifacts" / "internal_review_sample_baseline_seed42.csv"

        csv_file = Path(csv_path)
        if not csv_file.exists():
            logger.error(f"Sample CSV not found at {csv_file}")
            return 0

        inserted = 0
        with open(csv_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                pair_id = row.get("pair_id", "").strip()
                transcript = row.get("transcript", "").strip()
                audio_path = row.get("audio_path", "").strip()
                audio_sha256 = row.get("audio_sha256", "").strip()

                if not pair_id or not audio_sha256:
                    continue

                self.repo.add_audio_pair(
                    pair_id=pair_id,
                    audio_path=audio_path,
                    audio_sha256=audio_sha256,
                    transcript=transcript,
                    sample_group=sample_group,
                    duration_sec=None,
                    district=None
                )
                inserted += 1

        # Record batch metadata in database
        self.repo.record_sample_batch(
            batch_id=sample_group,
            sample_name=sample_name,
            source_file=csv_file.name,
            sample_size=inserted,
            seed=seed,
            sampling_method=sampling_method,
            manifest_hash=manifest_hash,
            is_active=True
        )

        logger.info(f"Loaded {inserted} clips for {sample_group} from {csv_file.name}.")
        return inserted
