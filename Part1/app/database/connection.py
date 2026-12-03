"""
Database Connection & Persistence Manager
Local operation uses persistent SQLite storage.
Modular design allows future PostgreSQL connection if genuinely required.
"""

import os
import sqlite3
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Detect optional PostgreSQL connection string from environment or Streamlit secrets
DATABASE_URL = os.environ.get("DATABASE_URL")
try:
    import streamlit as st
    if hasattr(st, "secrets") and "postgres" in st.secrets:
        DATABASE_URL = st.secrets["postgres"].get("url")
    elif hasattr(st, "secrets") and "DATABASE_URL" in st.secrets:
        DATABASE_URL = st.secrets["DATABASE_URL"]
except Exception:
    pass

# Canonical local SQLite database path
DEFAULT_SQLITE_PATH = Path(__file__).resolve().parent.parent / "data" / "annotation_lab.db"


class DatabaseConnection:
    """Manages persistent database connections."""

    def __init__(self, db_url: Optional[str] = None, sqlite_path: Optional[str] = None):
        self.db_url = db_url or DATABASE_URL
        self.is_postgres = bool(self.db_url and self.db_url.startswith(("postgres://", "postgresql://")))

        if not self.is_postgres:
            self.sqlite_path = Path(sqlite_path) if sqlite_path else DEFAULT_SQLITE_PATH
            self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
            logger.info(f"Using persistent SQLite database at: {self.sqlite_path}")
        else:
            self.sqlite_path = None
            logger.info("Configured for PostgreSQL production database.")

    def get_db_path(self) -> Optional[Path]:
        """Returns the local SQLite database file path, if using SQLite."""
        return self.sqlite_path

    def get_connection(self):
        """Returns an active database connection."""
        if self.is_postgres:
            try:
                import psycopg2
                import psycopg2.extras
                return psycopg2.connect(self.db_url, cursor_factory=psycopg2.extras.RealDictCursor)
            except ImportError:
                raise RuntimeError(
                    "PostgreSQL URL provided but 'psycopg2' is not installed. "
                    "Install psycopg2-binary or use local SQLite."
                )
        else:
            conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False)
            conn.row_factory = sqlite3.Row
            # Enable SQLite foreign key constraints
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn

    def init_schema(self):
        """Initializes tables idempotently using IF NOT EXISTS (never resets existing data)."""
        if self.is_postgres:
            schema_file = Path(__file__).resolve().parent / "schema.sql"
            with open(schema_file, "r", encoding="utf-8") as f:
                ddl = f.read()
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(ddl)
                conn.commit()
        else:
            ddl = """
            CREATE TABLE IF NOT EXISTS audio_pairs (
                id TEXT PRIMARY KEY,
                pair_id TEXT UNIQUE NOT NULL,
                audio_path TEXT NOT NULL,
                audio_sha256 TEXT NOT NULL,
                transcript TEXT NOT NULL,
                sample_group TEXT NOT NULL DEFAULT 'pilot',
                duration_sec REAL,
                district TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
            );

            CREATE TABLE IF NOT EXISTS blind_clip_tokens (
                id TEXT PRIMARY KEY,
                pair_id TEXT NOT NULL REFERENCES audio_pairs(pair_id) ON DELETE CASCADE,
                blind_clip_token TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
            );

            CREATE TABLE IF NOT EXISTS annotation_assignments (
                id TEXT PRIMARY KEY,
                pair_id TEXT NOT NULL REFERENCES audio_pairs(pair_id) ON DELETE CASCADE,
                blind_clip_token TEXT NOT NULL REFERENCES blind_clip_tokens(blind_clip_token) ON DELETE CASCADE,
                status TEXT NOT NULL DEFAULT 'pending',
                sequence_order INTEGER NOT NULL DEFAULT 0,
                assigned_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                completed_at TEXT,
                UNIQUE (pair_id)
            );

            CREATE TABLE IF NOT EXISTS annotation_reviews (
                id TEXT PRIMARY KEY,
                pair_id TEXT NOT NULL REFERENCES audio_pairs(pair_id) ON DELETE CASCADE,
                blind_clip_token TEXT NOT NULL,
                transcript_correctness TEXT NOT NULL,
                error_categories TEXT NOT NULL DEFAULT '[]',
                audio_quality TEXT NOT NULL,
                language_identification TEXT NOT NULL,
                dialectal_variation INTEGER NOT NULL DEFAULT 0,
                orthography_issue INTEGER NOT NULL DEFAULT 0,
                requires_second_review INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                confidence_score INTEGER NOT NULL CHECK (confidence_score BETWEEN 1 AND 5),
                overall_correctness TEXT NOT NULL,
                review_duration_sec REAL NOT NULL DEFAULT 0.0,
                is_revision INTEGER NOT NULL DEFAULT 0,
                previous_review_id TEXT REFERENCES annotation_reviews(id) ON DELETE SET NULL,
                is_current INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
            );

            CREATE TABLE IF NOT EXISTS drive_file_index (
                audio_sha256 TEXT PRIMARY KEY,
                file_id TEXT NOT NULL,
                size_bytes INTEGER,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
            );

            CREATE TABLE IF NOT EXISTS sample_batches (
                batch_id TEXT PRIMARY KEY,
                sample_name TEXT NOT NULL,
                source_file TEXT NOT NULL,
                sample_size INTEGER NOT NULL,
                seed INTEGER,
                sampling_method TEXT NOT NULL,
                manifest_hash TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc'))
            );

            CREATE INDEX IF NOT EXISTS idx_assignments_status ON annotation_assignments(status);
            CREATE INDEX IF NOT EXISTS idx_reviews_pair_current ON annotation_reviews(pair_id, is_current);
            CREATE INDEX IF NOT EXISTS idx_drive_file_sha ON drive_file_index(audio_sha256);
            """
            conn = self.get_connection()
            try:
                conn.executescript(ddl)
                conn.commit()
            finally:
                conn.close()


# Global database connection singleton
_db_instance = None

def get_db() -> DatabaseConnection:
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseConnection()
        _db_instance.init_schema()
    return _db_instance
