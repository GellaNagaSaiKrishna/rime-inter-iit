"""
Audio Storage Integration, Google Drive Retrieval & Caching Service
Retrieves real Vaani audio from Google Drive (public folder or service account) and local storage.
Features:
- On-demand single-clip download with SHA-256 verification.
- Local WAV validation (16kHz mono).
- Persistent SQLite file ID indexing (drive_file_index).
- LRU disk cache with configurable size limit (default 500MB).
- Strictly NO synthetic audio generation (missing audio returns None).
"""

import os
import io
import time
import logging
import urllib.request
import urllib.parse
import urllib.error
import hashlib
from abc import ABC, abstractmethod
from typing import Optional, Dict, List, Tuple, Any
from pathlib import Path

from src.audio.validation import validate_wav_bytes
from app.database.repository import AnnotationRepository

logger = logging.getLogger(__name__)

# Default public Google Drive folder ID for audio_store
DEFAULT_GDRIVE_FOLDER_ID = "1aORxVDe4U_qxh-t9szcPyXiIF8RGew0E"

# Public web client API key embedded in Google Drive's public folder interface
PUBLIC_DRIVE_WEB_KEY = "AIzaSyAWGrfCCr7albM3lmCc937gx4uIphbpeKQ"

# Default local disk cache configuration
DEFAULT_CACHE_MAX_MB = int(os.environ.get("AUDIO_CACHE_MAX_MB", "500"))


class AudioProvider(ABC):
    """Abstract base class for audio retrieval."""

    @abstractmethod
    def get_audio_bytes(self, audio_sha256: str) -> Optional[bytes]:
        """Returns raw audio bytes for a given audio SHA-256 hash or None if missing."""
        pass


class AudioCacheManager(AudioProvider):
    """
    Manages local filesystem caching of downloaded WAV audio clips.
    Implements LRU (Least Recently Used) eviction when cache exceeds max_size_mb.
    """

    def __init__(self, cache_dir: Optional[Path] = None, max_size_mb: int = DEFAULT_CACHE_MAX_MB):
        app_dir = Path(__file__).resolve().parent.parent
        self.cache_dir = Path(cache_dir) if cache_dir else app_dir / "data" / "audio_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_size_bytes = max_size_mb * 1024 * 1024

    def get_audio_bytes(self, audio_sha256: str) -> Optional[bytes]:
        """Retrieves and validates an audio file from local disk cache."""
        target = self.cache_dir / f"{audio_sha256}.wav"
        if not target.exists() or not target.is_file():
            return None

        try:
            data = target.read_bytes()
            # Verify SHA-256 integrity
            calc_sha = hashlib.sha256(data).hexdigest()
            if calc_sha != audio_sha256:
                logger.warning(f"Cache corrupt for {audio_sha256}: SHA-256 mismatch. Evicting file.")
                target.unlink(missing_ok=True)
                return None

            # Validate WAV structure
            val = validate_wav_bytes(data)
            if not val.get("valid"):
                logger.warning(f"Cache corrupt for {audio_sha256}: invalid WAV header. Evicting file.")
                target.unlink(missing_ok=True)
                return None

            # Update access time for LRU tracking
            try:
                os.utime(target, None)
            except Exception:
                pass

            return data
        except Exception as e:
            logger.error(f"Error reading cache file {target}: {e}")
            return None

    def put_audio_bytes(self, audio_sha256: str, data: bytes) -> bool:
        """
        Validates, caches, and enforces LRU eviction limit.
        Returns True if successfully cached, False otherwise.
        """
        if not data:
            return False

        # Validate SHA-256
        calc_sha = hashlib.sha256(data).hexdigest()
        if calc_sha != audio_sha256:
            logger.error(f"Refusing to cache {audio_sha256}: payload SHA-256 mismatch ({calc_sha}).")
            return False

        # Validate WAV format
        val = validate_wav_bytes(data)
        if not val.get("valid"):
            logger.error(f"Refusing to cache {audio_sha256}: invalid WAV format: {val.get('error')}.")
            return False

        file_size = len(data)

        # Enforce LRU eviction if needed
        self._enforce_capacity(incoming_bytes=file_size)

        target = self.cache_dir / f"{audio_sha256}.wav"
        try:
            # Atomic write via temporary file
            temp_target = target.with_suffix(".tmp")
            temp_target.write_bytes(data)
            temp_target.replace(target)
            return True
        except Exception as e:
            logger.error(f"Failed to write cache file {target}: {e}")
            return False

    def _enforce_capacity(self, incoming_bytes: int):
        """Evicts oldest files if adding incoming_bytes exceeds max_size_bytes."""
        try:
            files = [f for f in self.cache_dir.glob("*.wav") if f.is_file()]
            total_size = sum(f.stat().st_size for f in files)

            if total_size + incoming_bytes <= self.max_size_bytes:
                return

            # Sort by access time (oldest first)
            files.sort(key=lambda f: f.stat().st_atime)
            for f in files:
                if total_size + incoming_bytes <= self.max_size_bytes:
                    break
                size = f.stat().st_size
                f.unlink(missing_ok=True)
                total_size -= size
                logger.info(f"LRU evicted cached audio: {f.name} ({size} bytes)")
        except Exception as e:
            logger.warning(f"Error enforcing cache capacity: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Returns cache usage statistics."""
        files = [f for f in self.cache_dir.glob("*.wav") if f.is_file()]
        total_size = sum(f.stat().st_size for f in files)
        return {
            "file_count": len(files),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "max_size_mb": round(self.max_size_bytes / (1024 * 1024), 2),
            "cache_dir": str(self.cache_dir)
        }


class LocalAudioProvider(AudioProvider):
    """Serves actual audio files from configured local filesystem directories."""

    def __init__(self, search_dirs: Optional[list] = None):
        self.search_dirs = [Path(d) for d in (search_dirs or [])]
        app_dir = Path(__file__).resolve().parent.parent
        repo_dir = app_dir.parent
        self.search_dirs.extend([
            app_dir / "data" / "audio_store",
            repo_dir / "data" / "audio_store",
            repo_dir / "audio_store",
            repo_dir / "references" / "original" / "audio_store",
            Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili/audio_store")
        ])

    def get_audio_bytes(self, audio_sha256: str) -> Optional[bytes]:
        filename = f"{audio_sha256}.wav"
        for directory in self.search_dirs:
            candidate = directory / filename
            if candidate.exists() and candidate.is_file():
                try:
                    data = candidate.read_bytes()
                    val = validate_wav_bytes(data)
                    if val.get("valid"):
                        return data
                    else:
                        logger.warning(f"Local audio file {candidate} failed WAV validation.")
                except Exception as e:
                    logger.error(f"Failed to read local audio file {candidate}: {e}")
        return None


class GoogleDriveAudioProvider(AudioProvider):
    """
    Retrieves real Vaani audio clips from Google Drive.
    Supports:
    1. Public folder retrieval (without user credentials, using standard public endpoints).
    2. Persistent local indexing of file IDs to eliminate repeated Drive API lookups.
    3. Optional authenticated service-account fallback if credentials are provided in secrets.
    """

    def __init__(
        self,
        folder_id: Optional[str] = None,
        service_account_info: Optional[Dict] = None,
        repo: Optional[AnnotationRepository] = None
    ):
        self.folder_id = folder_id or os.environ.get("GDRIVE_FOLDER_ID", DEFAULT_GDRIVE_FOLDER_ID)
        self.service_account_info = service_account_info
        self.repo = repo or AnnotationRepository()
        self._drive_service = None
        self._init_authenticated_client()

    def _init_authenticated_client(self):
        """Initializes Service Account client if explicitly supplied."""
        if not self.service_account_info:
            return

        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            scopes = ["https://www.googleapis.com/auth/drive.readonly"]
            creds = service_account.Credentials.from_service_account_info(
                self.service_account_info, scopes=scopes
            )
            self._drive_service = build("drive", "v3", credentials=creds)
            logger.info("Authenticated Google Drive API client initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize authenticated Google Drive client: {e}")

    def resolve_file_id(self, audio_sha256: str) -> Optional[str]:
        """
        Resolves the Google Drive file ID for {audio_sha256}.wav.
        Checks local persistent SQLite database first before performing network lookup.
        """
        # 1. Check local persistent index in SQLite
        cached_id = self.repo.get_drive_file_id(audio_sha256)
        if cached_id:
            return cached_id

        filename = f"{audio_sha256}.wav"

        # 2. Try authenticated Drive service if configured
        if self._drive_service:
            try:
                query = f"name = '{filename}' and '{self.folder_id}' in parents and trashed = false"
                res = self._drive_service.files().list(
                    q=query, spaces="drive", fields="files(id, name, size)", pageSize=1
                ).execute()
                files = res.get("files", [])
                if files:
                    file_id = files[0]["id"]
                    size = int(files[0].get("size", 0)) if files[0].get("size") else None
                    self.repo.save_drive_file_id(audio_sha256, file_id, size)
                    return file_id
            except Exception as e:
                logger.warning(f"Authenticated file ID query failed for {filename}: {e}")

        # 3. Public Drive API query using web endpoint
        try:
            query = f"name = '{filename}' and '{self.folder_id}' in parents and trashed = false"
            encoded_query = urllib.parse.quote(query)
            url = (
                f"https://www.googleapis.com/drive/v3/files?"
                f"q={encoded_query}&fields=files(id,name,size)&key={PUBLIC_DRIVE_WEB_KEY}"
            )
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                import json
                data = json.loads(resp.read().decode("utf-8"))
                files = data.get("files", [])
                if files:
                    file_id = files[0]["id"]
                    size = int(files[0].get("size", 0)) if files[0].get("size") else None
                    self.repo.save_drive_file_id(audio_sha256, file_id, size)
                    return file_id
                else:
                    logger.warning(f"File '{filename}' not found in Drive folder {self.folder_id}.")
                    return None
        except urllib.error.HTTPError as e:
            logger.error(f"Drive API HTTP error resolving {filename}: {e.code} {e.reason}")
            return None
        except Exception as e:
            logger.error(f"Error resolving file ID for {filename}: {e}")
            return None

    def get_audio_bytes(self, audio_sha256: str) -> Optional[bytes]:
        """Downloads and validates audio file bytes from Google Drive."""
        file_id = self.resolve_file_id(audio_sha256)
        if not file_id:
            return None

        # Download using public export endpoint with retry
        download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
        alt_media_url = f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&key={PUBLIC_DRIVE_WEB_KEY}"

        audio_bytes = None
        for attempt_url in [download_url, alt_media_url]:
            for attempt in range(2):
                try:
                    req = urllib.request.Request(
                        attempt_url,
                        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                    )
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        content = resp.read()
                        if content and len(content) > 100:
                            # Verify SHA-256
                            calc_sha = hashlib.sha256(content).hexdigest()
                            if calc_sha == audio_sha256:
                                audio_bytes = content
                                break
                            else:
                                logger.warning(f"Downloaded audio SHA-256 mismatch: {calc_sha} vs {audio_sha256}")
                except urllib.error.HTTPError as e:
                    logger.warning(f"HTTP error {e.code} downloading {file_id} (attempt {attempt+1}): {e.reason}")
                    time.sleep(1)
                except Exception as e:
                    logger.warning(f"Error downloading {file_id} (attempt {attempt+1}): {e}")
                    time.sleep(1)
            if audio_bytes:
                break

        if not audio_bytes:
            logger.error(f"Failed to retrieve valid audio bytes for {audio_sha256} from Google Drive.")
            return None

        # Format verification
        val = validate_wav_bytes(audio_bytes)
        if not val.get("valid"):
            logger.error(f"Audio file {audio_sha256} retrieved from Drive is not a valid WAV: {val.get('error')}")
            return None

        return audio_bytes


class CompositeAudioService:
    """
    Orchestrates layered audio retrieval and caching.
    Resolution Order:
    1. Local Disk Cache (AudioCacheManager)
    2. Local Audio Directories (LocalAudioProvider)
    3. Google Drive (GoogleDriveAudioProvider) -> Automatically saved to Disk Cache on retrieval.
    Strictly prohibits synthetic audio fallback: returns None if real audio is missing.
    """

    def __init__(self, cache_manager: Optional[AudioCacheManager] = None):
        self.cache = cache_manager or AudioCacheManager()
        self.local_provider = LocalAudioProvider()
        self.drive_provider = self._init_drive_provider()

    def _init_drive_provider(self) -> GoogleDriveAudioProvider:
        folder_id = None
        service_account = None
        try:
            import streamlit as st
            if hasattr(st, "secrets") and "gdrive" in st.secrets:
                folder_id = st.secrets["gdrive"].get("folder_id")
                service_account = st.secrets["gdrive"].get("service_account")
        except Exception:
            pass

        return GoogleDriveAudioProvider(
            folder_id=folder_id or DEFAULT_GDRIVE_FOLDER_ID,
            service_account_info=service_account
        )

    def get_audio(self, audio_sha256: str) -> Optional[bytes]:
        """
        Retrieves real audio bytes.
        Layer 1: Check Disk Cache
        Layer 2: Check Local Audio Store
        Layer 3: Download from Google Drive & Cache Locally
        """
        # 1. Disk Cache
        cached_bytes = self.cache.get_audio_bytes(audio_sha256)
        if cached_bytes:
            return cached_bytes

        # 2. Local Storage
        local_bytes = self.local_provider.get_audio_bytes(audio_sha256)
        if local_bytes:
            # Populate disk cache for consistency
            self.cache.put_audio_bytes(audio_sha256, local_bytes)
            return local_bytes

        # 3. Google Drive
        drive_bytes = self.drive_provider.get_audio_bytes(audio_sha256)
        if drive_bytes:
            # Cache locally for instant subsequent access
            self.cache.put_audio_bytes(audio_sha256, drive_bytes)
            return drive_bytes

        # No synthetic audio allowed
        return None

    def get_cache_stats(self) -> Dict[str, Any]:
        """Returns statistics on local audio caching."""
        return self.cache.get_stats()


def index_drive_folder(
    folder_id: str = DEFAULT_GDRIVE_FOLDER_ID,
    repo: Optional[AnnotationRepository] = None,
    max_pages: Optional[int] = None
) -> int:
    """
    Lightweight utility to index all files in the Drive folder into the local SQLite database.
    Downloads only metadata (filename, file_id, size) - zero audio bytes downloaded.
    Returns the count of newly indexed files.
    """
    repository = repo or AnnotationRepository()
    page_token = None
    indexed_count = 0
    pages_processed = 0

    logger.info(f"Indexing Google Drive folder {folder_id}...")

    while True:
        query = f"'{folder_id}' in parents and trashed = false"
        encoded_query = urllib.parse.quote(query)
        url = (
            f"https://www.googleapis.com/drive/v3/files?"
            f"q={encoded_query}&pageSize=1000&fields=nextPageToken,files(id,name,size)&key={PUBLIC_DRIVE_WEB_KEY}"
        )
        if page_token:
            url += f"&pageToken={urllib.parse.quote(page_token)}"

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                import json
                result = json.loads(resp.read().decode("utf-8"))
                files = result.get("files", [])
                records = []
                for f in files:
                    name = f.get("name", "")
                    if name.endswith(".wav"):
                        sha = name[:-4]
                        size = int(f.get("size", 0)) if f.get("size") else None
                        records.append((sha, f["id"], size))

                if records:
                    repository.bulk_save_drive_file_ids(records)
                    indexed_count += len(records)

                pages_processed += 1
                page_token = result.get("nextPageToken")
                if not page_token:
                    break
                if max_pages and pages_processed >= max_pages:
                    break
        except Exception as e:
            logger.error(f"Error during Drive folder indexing (page {pages_processed+1}): {e}")
            break

    logger.info(f"Drive folder indexing finished: {indexed_count} files indexed across {pages_processed} pages.")
    return indexed_count


# Global service singleton
_audio_service = None

def get_audio_service() -> CompositeAudioService:
    global _audio_service
    if _audio_service is None:
        _audio_service = CompositeAudioService()
    return _audio_service
