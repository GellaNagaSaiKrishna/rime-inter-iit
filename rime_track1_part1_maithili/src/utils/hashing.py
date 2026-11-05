"""Hashing, paths, and logging utilities."""
import hashlib
from pathlib import Path
from typing import Union


def compute_file_sha256(filepath: Union[str, Path], chunk_size: int = 1024 * 1024) -> str:
    """Computes binary SHA-256 hash of a file."""
    path = Path(filepath)
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_string_sha256(text: str) -> str:
    """Computes SHA-256 hash of UTF-8 encoded string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
