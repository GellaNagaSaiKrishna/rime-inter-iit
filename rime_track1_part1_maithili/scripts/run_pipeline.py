#!/usr/bin/env python3
"""
One-Command Reproducible Pipeline Runner (Track 1 Part 1 — Maithili).

Reproduces the final 8,346-clip (14.95h) `pipeline_manifest.csv` formatted
according to Rime.pdf (columns: pair_id, transcript, audio_path, audio_sha256;
unique pair_id; unique audio_sha256; sorted ascending by pair_id; UTF-8 LF).

Usage:
    # Fast deterministic reproduction from frozen pair diagnostics + untranscribed gold:
    python rime_track1_part1_maithili/scripts/run_pipeline.py

    # Full end-to-end re-run streaming ARTPARK-IISc/Vaani (requires GPU + HF_TOKEN):
    HF_TOKEN=... python rime_track1_part1_maithili/scripts/run_pipeline.py --from-vaani
"""

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = REPO_ROOT / "rime_track1_part1_maithili"
for p in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from rime_track1_part1_maithili.src.data.manifest import ManifestValidator

MANIFEST_COLS = ["pair_id", "transcript", "audio_path", "audio_sha256"]

HINDI_SURFACE_RE = re.compile(
    r"(?:^|\s)(?:है|हैं|हूँ|हुआ|हुई|हुए|में|था|थी|थे|रहा|रही|रहे|गया|गयी|गई|गए|लगता|लगती|करता|करती|होता|होती|बा|बाटे|भइले|भईल)(?=\s|[।,.?!]|$)"
)


def select_transcribed_gold(
    baseline_csv: Path,
    diagnostics_parquet: Path,
) -> pd.DataFrame:
    """Apply OP2_DistinctiveOrCleanUND deterministically to the transcribed pool."""
    base = pd.read_csv(baseline_csv, dtype=str)
    diag = pd.read_parquet(diagnostics_parquet)

    df = base.merge(diag, on="pair_id", how="inner", suffixes=("", "_diag"))
    if "transcript_diag" in df.columns:
        df["transcript"] = df["transcript"].fillna(df["transcript_diag"])
    if "audio_sha256_diag" in df.columns:
        df["audio_sha256"] = df["audio_sha256"].fillna(df["audio_sha256_diag"])

    has_hindi_surface = df["transcript"].fillna("").str.contains(HINDI_SURFACE_RE, regex=True)

    distinctive_branch = (
        (df["maithili_distinctive_hits"] >= 1)
        & (df["lexical_marker_ratio"] >= 0.55)
        & (df["hindi_aux_marker_hits"] == 0)
    )
    clean_und_branch = (
        (df["text_lid_pred"] == "und")
        & (~has_hindi_surface)
        & (df["audio_lid_hin_prob"] <= 0.20)
        & (df["asr_cer"] <= 0.45)
    )
    acoustic_gate = (df["speech_frame_ratio"] >= 0.50) & (df["clipping_fraction"] <= 0.001)

    keep_mask = (distinctive_branch | clean_und_branch) & acoustic_gate
    return df.loc[keep_mask, MANIFEST_COLS].copy()


def run_or_load_untranscribed_gold(
    untranscribed_csv: Path,
    from_vaani: bool,
) -> pd.DataFrame:
    """Load or recompute the +7h untranscribed Maithili gold manifest from Vaani."""
    if from_vaani or not untranscribed_csv.exists():
        from rime_track1_part1_maithili.scripts import run_untranscribed_gold_pipeline as ugp

        os.environ.setdefault("UNTRANSCRIBED_WORK_DIR", str(untranscribed_csv.parent))
        ugp.main()
        produced = Path(os.environ["UNTRANSCRIBED_WORK_DIR"]) / "untranscribed_gold_7h.csv"
        return pd.read_csv(produced, dtype=str)[MANIFEST_COLS]
    return pd.read_csv(untranscribed_csv, dtype=str)[MANIFEST_COLS]


def build_and_validate_manifest(
    transcribed_df: pd.DataFrame,
    untranscribed_df: pd.DataFrame,
    output_manifest: Path,
) -> dict:
    """Merge, deduplicate, sort by pair_id, write LF CSV, and validate per Rime.pdf."""
    pid_overlap = set(transcribed_df["pair_id"]).intersection(set(untranscribed_df["pair_id"]))
    sha_overlap = set(transcribed_df["audio_sha256"]).intersection(set(untranscribed_df["audio_sha256"]))
    if pid_overlap or sha_overlap:
        raise ValueError(
            f"Overlap detected: {len(pid_overlap)} pair_ids, {len(sha_overlap)} audio_sha256 hashes"
        )

    merged = (
        pd.concat([transcribed_df[MANIFEST_COLS], untranscribed_df[MANIFEST_COLS]], ignore_index=True)
        .sort_values("pair_id", ascending=True)
        .reset_index(drop=True)
    )
    merged["audio_path"] = "audio_store/" + merged["audio_sha256"].astype(str).str.strip() + ".wav"

    if merged["transcript"].isna().any() or (merged["transcript"].str.strip() == "").any():
        raise ValueError("Empty transcript found in merged manifest")

    output_manifest.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_manifest, index=False, lineterminator="\n")

    metrics, _ = ManifestValidator.inspect_manifest(output_manifest)
    if not (metrics["all_pair_ids_unique"] and metrics["all_audio_hashes_unique"] and metrics["is_sorted_by_pair_id"]):
        raise RuntimeError(f"Manifest validation failed: {metrics}")
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Reproduce Track 1 Part 1 pipeline_manifest.csv in one command.")
    parser.add_argument(
        "--from-vaani",
        action="store_true",
        help="Re-run the 4-stage untranscribed Vaani Maithili pipeline from HuggingFace (requires GPU + HF_TOKEN).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "outputs" / "manifests" / "pipeline_manifest.csv",
        help="Output manifest path.",
    )
    args = parser.parse_args()

    baseline_csv = PROJECT_ROOT / "references" / "original" / "baseline_artifacts" / "baseline_pipeline_manifest.csv"
    diagnostics_parquet = PROJECT_ROOT / "outputs" / "pair_diagnostics.parquet"
    untranscribed_csv = PROJECT_ROOT / "outputs" / "manifests" / "untranscribed_gold_7h.csv"

    transcribed_df = select_transcribed_gold(baseline_csv, diagnostics_parquet)
    untranscribed_df = run_or_load_untranscribed_gold(untranscribed_csv, from_vaani=args.from_vaani)
    metrics = build_and_validate_manifest(transcribed_df, untranscribed_df, args.output)

    sha256 = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(f"[Pipeline] Transcribed gold: {len(transcribed_df)} clips")
    print(f"[Pipeline] Untranscribed gold: {len(untranscribed_df)} clips")
    print(f"[Pipeline] Final manifest: {args.output} ({metrics['row_count']} clips, sha256={sha256})")


if __name__ == "__main__":
    main()
