"""
Checkpoint validation and atomic file operations for robust pipeline inference.
"""

import os
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import pandas as pd


def atomic_write_parquet(
    df: pd.DataFrame,
    target_path: Union[str, Path],
) -> Path:
    """
    Atomically writes a pandas DataFrame to a Parquet file.
    Writes first to a temporary file in the target directory, then executes
    an atomic rename (os.replace) to ensure no partially-written files persist.
    """
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    # Create temporary file in the same directory to ensure atomic rename across filesystem boundaries
    fd, tmp_path_str = tempfile.mkstemp(
        dir=str(target.parent),
        prefix=f".{target.name}.tmp_",
        suffix=".parquet",
    )
    os.close(fd)
    tmp_path = Path(tmp_path_str)

    try:
        df.to_parquet(tmp_path, index=False)
        os.replace(tmp_path, target)
        return target
    except Exception as e:
        if tmp_path.exists():
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise IOError(f"Failed atomic write to {target}: {str(e)}") from e


def validate_checkpoint_chunk(
    chunk_path: Union[str, Path],
    expected_pair_ids: List[str],
    expected_columns: List[str],
    status_column: Optional[str] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Rigorous validation of an existing checkpoint Parquet file.
    Rejects stale, partial, or corrupted checkpoints.

    Validates:
    1. File existence and valid Parquet format.
    2. Expected columns exist.
    3. Row count matches expected_pair_ids count.
    4. Exact pair_id sequence match against expected slice.
    5. Zero duplicate pair_ids.
    6. Non-null status values if status_column is specified.

    Returns:
        (is_valid, error_reason)
    """
    path = Path(chunk_path)
    if not path.exists():
        return False, f"Checkpoint file does not exist: {path}"

    try:
        df = pd.read_parquet(path)
    except Exception as e:
        return False, f"Failed to read parquet file ({path}): {str(e)}"

    # 1. Row count validation
    if len(df) != len(expected_pair_ids):
        return False, f"Row count mismatch: expected {len(expected_pair_ids)}, got {len(df)}"

    # 2. Required columns validation
    missing_cols = [c for c in expected_columns if c not in df.columns]
    if missing_cols:
        return False, f"Missing required columns: {missing_cols}"

    if "pair_id" not in df.columns:
        return False, "Checkpoint missing 'pair_id' column"

    # 3. Duplicate check
    if df["pair_id"].duplicated().any():
        dup_count = df["pair_id"].duplicated().sum()
        return False, f"Found {dup_count} duplicate pair_ids in checkpoint"

    # 4. Exact sequence alignment
    actual_ids = list(df["pair_id"].astype(str))
    expected_ids = [str(x) for x in expected_pair_ids]
    if actual_ids != expected_ids:
        return False, "pair_id sequence does not exactly match expected baseline slice"

    # 5. Status column non-null check
    if status_column and status_column in df.columns:
        if df[status_column].isna().any():
            nan_count = df[status_column].isna().sum()
            return False, f"Found {nan_count} rows with null {status_column}"

    return True, None
