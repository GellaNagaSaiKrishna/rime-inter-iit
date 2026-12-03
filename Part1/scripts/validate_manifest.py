#!/usr/bin/env python3
"""
Manifest validation script for baseline and candidate manifests.
"""
import argparse
import json
import logging
from pathlib import Path
import sys

# Ensure local src is discoverable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.data.manifest import ManifestValidator
from src.utils.hashing import compute_file_sha256

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s")
logger = logging.getLogger("ValidateManifest")

EXPECTED_BASELINE_SHA256 = "a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d"
EXPECTED_BASELINE_ROWS = 10031


def audit_baseline_workspace(workspace_dir: str):
    base_dir = Path(workspace_dir).resolve()
    manifest_path = base_dir / "baseline_pipeline_manifest.csv"
    if not manifest_path.exists():
        raise FileNotFoundError(f"baseline_pipeline_manifest.csv not found in {base_dir}")

    metrics, rows = ManifestValidator.inspect_manifest(manifest_path)
    sha_match = metrics["sha256"].lower() == EXPECTED_BASELINE_SHA256.lower()
    row_match = metrics["row_count"] == EXPECTED_BASELINE_ROWS

    md_lines = [
        "# Baseline Manifest Audit",
        f"- **File:** `{metrics['path']}`",
        f"- **SHA-256:** `{metrics['sha256']}` (Expected match: {'✅ YES' if sha_match else '❌ NO'})",
        f"- **Row count:** {metrics['row_count']} (Expected match: {'✅ YES' if row_match else '❌ NO'})",
        f"- **Sorted by `pair_id`:** {'✅ YES' if metrics['is_sorted_by_pair_id'] else '❌ NO'}",
        f"- **Unique `pair_id`s:** {'✅ ALL UNIQUE' if metrics['all_pair_ids_unique'] else '❌ DUPLICATES'}",
    ]
    return {
        "metrics": metrics,
        "sha_match": sha_match,
        "row_match": row_match,
        "markdown": "\n".join(md_lines),
    }


def main():
    parser = argparse.ArgumentParser(description="Validate baseline or candidate manifest")
    parser.add_argument("--manifest", type=str, required=True, help="Path to manifest CSV")
    args = parser.parse_args()

    mpath = Path(args.manifest)
    metrics, _ = ManifestValidator.inspect_manifest(mpath)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
