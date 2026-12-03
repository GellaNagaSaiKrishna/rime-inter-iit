#!/usr/bin/env python3
"""
CLI Script: Run Deterministic Audio Diagnostics
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Usage:
    # Run small pilot test locally:
    python scripts/run_audio_diagnostics.py --sample-size 25 --batch-name pilot_test

    # Run in Colab on the full baseline dataset:
    python scripts/run_audio_diagnostics.py \
        --manifest-path references/original/baseline_artifacts/baseline_pipeline_manifest.csv \
        --audio-dir /content/drive/MyDrive/Rime_Track1_Part1/Maithili/audio_store \
        --output-dir outputs/audio_diagnostics \
        --batch-name baseline_full
"""

import argparse
import logging
import sys
from pathlib import Path

# Ensure project root is in sys.path
repo_root = Path(__file__).resolve().parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from src.audio.processor import AudioDiagnosticsProcessor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("run_audio_diagnostics")


def main():
    parser = argparse.ArgumentParser(description="Extract deterministic audio diagnostics from dataset manifest.")
    parser.add_argument(
        "--manifest-path",
        type=str,
        default=str(repo_root / "references" / "original" / "baseline_artifacts" / "baseline_pipeline_manifest.csv"),
        help="Path to baseline pipeline manifest CSV."
    )
    parser.add_argument(
        "--audio-dir",
        type=str,
        default=None,
        help="Directory containing {audio_sha256}.wav audio files."
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Directory where diagnostics JSONL and CSV will be written (defaults to Colab Drive if mounted, else local outputs)."
    )
    parser.add_argument(
        "--batch-name",
        type=str,
        default="pilot_test",
        help="Batch identifier prefix for output files."
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=None,
        help="Maximum number of clips to process (omit to process entire manifest)."
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Do not resume from existing progress; reprocess from start."
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing output files for this batch."
    )

    args = parser.parse_args()

    manifest = Path(args.manifest_path)
    if not manifest.exists():
        logger.error(f"Manifest not found: {manifest}")
        sys.exit(1)

    audio_dirs = [Path(args.audio_dir)] if args.audio_dir else None

    # Resolve output directory: Drive if in Colab, otherwise local repo outputs
    colab_drive_out = Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics")
    if args.output_dir:
        resolved_output_dir = Path(args.output_dir)
    elif Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili").exists():
        resolved_output_dir = colab_drive_out
    else:
        resolved_output_dir = repo_root / "outputs" / "audio_diagnostics"

    logger.info("=" * 60)
    logger.info("STAGE 3.1: DETERMINISTIC AUDIO DIAGNOSTICS")
    logger.info("=" * 60)
    logger.info(f"Manifest:       {manifest}")
    logger.info(f"Audio Search:   {audio_dirs or 'Default Colab Drive + Local Cache'}")
    logger.info(f"Output Dir:     {resolved_output_dir}")
    logger.info(f"Batch Name:     {args.batch_name}")
    logger.info(f"Sample Size:    {args.sample_size or 'Full manifest'}")
    logger.info(f"Resume Mode:    {not args.no_resume}")
    logger.info(f"Overwrite Mode: {args.overwrite}")
    logger.info("=" * 60)

    processor = AudioDiagnosticsProcessor(
        manifest_path=manifest,
        audio_search_dirs=audio_dirs,
        output_dir=resolved_output_dir,
        batch_name=args.batch_name
    )

    summary = processor.process_records(
        sample_size=args.sample_size,
        resume=not args.no_resume,
        overwrite=args.overwrite
    )

    logger.info("=" * 60)
    logger.info("DIAGNOSTICS EXECUTION COMPLETED")
    logger.info(f"Processed this run: {summary['records_processed_this_run']}")
    logger.info(f"Successful (OK):    {summary['success_count']}")
    logger.info(f"Missing audio:      {summary['missing_count']}")
    logger.info(f"Hash mismatch:      {summary.get('hash_mismatch_count', 0)}")
    logger.info(f"Corrupt / Empty:    {summary['corrupt_count']}")
    logger.info(f"Errors:             {summary['error_count']}")
    logger.info(f"Elapsed time:       {summary['elapsed_seconds']}s ({summary['avg_ms_per_clip']} ms/clip)")
    logger.info(f"Output JSONL:       {summary['output_jsonl']}")
    logger.info(f"Output CSV:         {summary['output_csv']}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
