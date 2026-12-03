#!/usr/bin/env python3
"""
CLI utility to pre-index Google Drive audio files into local SQLite drive_file_index.
Only downloads file metadata (name, file_id, size) - DOES NOT download any audio bytes.
"""

import sys
import argparse
from pathlib import Path

# Add project root to sys.path
repo_root = Path(__file__).resolve().parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from app.services.audio_service import index_drive_folder, DEFAULT_GDRIVE_FOLDER_ID
from app.database.repository import AnnotationRepository


def main():
    parser = argparse.ArgumentParser(description="Index Google Drive audio folder metadata into SQLite.")
    parser.add_argument(
        "--folder-id",
        type=str,
        default=DEFAULT_GDRIVE_FOLDER_ID,
        help="Google Drive folder ID"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Max pages to fetch (1000 files/page, default all)"
    )
    args = parser.parse_args()

    repo = AnnotationRepository()
    before_count = repo.get_indexed_drive_file_count()
    print(f"Current indexed files in SQLite: {before_count}")
    print(f"Querying Google Drive folder {args.folder_id}...")

    indexed = index_drive_folder(folder_id=args.folder_id, repo=repo, max_pages=args.max_pages)
    after_count = repo.get_indexed_drive_file_count()

    print(f"Indexing complete! Added/Updated {indexed} records.")
    print(f"Total indexed Drive files in SQLite: {after_count}")


if __name__ == "__main__":
    main()
