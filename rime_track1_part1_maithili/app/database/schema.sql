-- PostgreSQL / SQLite Production Schema for Rime Track 1 Part 1 Annotation Lab
-- Aligned with the simplified single-queue internal architecture.

CREATE TABLE IF NOT EXISTS audio_pairs (
    id TEXT PRIMARY KEY,
    pair_id TEXT UNIQUE NOT NULL,
    audio_path TEXT NOT NULL,
    audio_sha256 TEXT NOT NULL,
    transcript TEXT NOT NULL,
    sample_group TEXT NOT NULL DEFAULT 'pilot',
    duration_sec REAL,
    district TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS blind_clip_tokens (
    id TEXT PRIMARY KEY,
    pair_id TEXT NOT NULL REFERENCES audio_pairs(pair_id) ON DELETE CASCADE,
    blind_clip_token TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS annotation_assignments (
    id TEXT PRIMARY KEY,
    pair_id TEXT NOT NULL REFERENCES audio_pairs(pair_id) ON DELETE CASCADE,
    blind_clip_token TEXT NOT NULL REFERENCES blind_clip_tokens(blind_clip_token) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending',
    sequence_order INTEGER NOT NULL DEFAULT 0,
    assigned_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE,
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
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS drive_file_index (
    audio_sha256 TEXT PRIMARY KEY,
    file_id TEXT NOT NULL,
    size_bytes INTEGER,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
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
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_assignments_status ON annotation_assignments(status);
CREATE INDEX IF NOT EXISTS idx_reviews_pair_current ON annotation_reviews(pair_id, is_current);
CREATE INDEX IF NOT EXISTS idx_drive_file_sha ON drive_file_index(audio_sha256);
