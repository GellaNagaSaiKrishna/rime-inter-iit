"""
Data Access Repository for Annotation Lab
Handles persistent storage of audio pairs, sequential queue navigation,
transactional annotation submissions, and revision histories.
"""

import uuid
import json
import logging
from typing import Optional, List, Dict, Any
from app.database.connection import DatabaseConnection, get_db
from src.annotation.rubric import derive_overall_correctness

logger = logging.getLogger(__name__)


class AnnotationRepository:
    """Manages audio pairs, assignments, and persistent review submissions."""

    def __init__(self, db: Optional[DatabaseConnection] = None):
        self.db = db or get_db()

    def add_audio_pair(
        self,
        pair_id: str,
        audio_path: str,
        audio_sha256: str,
        transcript: str,
        sample_group: str = "pilot",
        duration_sec: Optional[float] = None,
        district: Optional[str] = None
    ) -> str:
        """Adds an audio pair and creates an obfuscated blind clip token if not present."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"

            cur.execute(f"SELECT pair_id FROM audio_pairs WHERE pair_id = {p}", (pair_id,))
            if cur.fetchone():
                return pair_id

            pair_uuid = str(uuid.uuid4())
            cur.execute(
                f"""
                INSERT INTO audio_pairs (id, pair_id, audio_path, audio_sha256, transcript, sample_group, duration_sec, district)
                VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})
                """,
                (pair_uuid, pair_id, audio_path, audio_sha256, transcript, sample_group, duration_sec, district)
            )

            # Generate random, non-reversible blind token
            token_id = str(uuid.uuid4())
            import hashlib
            blind_token = "CLIP_" + hashlib.sha256(f"{pair_id}_{pair_uuid}".encode()).hexdigest()[:8].upper()

            cur.execute(
                f"INSERT INTO blind_clip_tokens (id, pair_id, blind_clip_token) VALUES ({p}, {p}, {p})",
                (token_id, pair_id, blind_token)
            )

            # Auto-create assignment entry in sequence for this sample group
            cur.execute(
                f"""
                SELECT COUNT(*) as cnt
                FROM annotation_assignments a
                JOIN audio_pairs p ON a.pair_id = p.pair_id
                WHERE p.sample_group = {p}
                """,
                (sample_group,)
            )
            row = cur.fetchone()
            seq_order = ((row["cnt"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]) or 0) + 1

            assign_id = str(uuid.uuid4())
            cur.execute(
                f"""
                INSERT INTO annotation_assignments (id, pair_id, blind_clip_token, status, sequence_order)
                VALUES ({p}, {p}, {p}, 'pending', {p})
                """,
                (assign_id, pair_id, blind_token, seq_order)
            )

            conn.commit()
            return pair_id
        finally:
            conn.close()

    def get_total_clip_count(self, sample_group: Optional[str] = None) -> int:
        """Returns the total number of clips in the specified sample group (or all if None)."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            if sample_group is not None:
                cur.execute(
                    f"""
                    SELECT COUNT(*) as cnt
                    FROM annotation_assignments a
                    JOIN audio_pairs p ON a.pair_id = p.pair_id
                    WHERE p.sample_group = {p}
                    """,
                    (sample_group,)
                )
            else:
                cur.execute("SELECT COUNT(*) as cnt FROM annotation_assignments")
            row = cur.fetchone()
            return (row["cnt"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]) or 0
        finally:
            conn.close()

    def get_first_pending_index(self, sample_group: Optional[str] = None) -> int:
        """
        Returns the 1-based sequence order of the first pending (unannotated) clip.
        Used to automatically resume annotation upon app restart.
        """
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            if sample_group:
                cur.execute(
                    f"""
                    SELECT a.sequence_order
                    FROM annotation_assignments a
                    JOIN audio_pairs p ON a.pair_id = p.pair_id
                    WHERE a.status = 'pending' AND p.sample_group = {p}
                    ORDER BY a.sequence_order ASC
                    LIMIT 1
                    """,
                    (sample_group,)
                )
            else:
                cur.execute(
                    """
                    SELECT sequence_order FROM annotation_assignments
                    WHERE status = 'pending'
                    ORDER BY sequence_order ASC
                    LIMIT 1
                    """
                )
            row = cur.fetchone()
            if row:
                return row["sequence_order"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]
            # If all are completed or none exist, return 1
            return 1
        finally:
            conn.close()

    def get_clip_by_sequence(self, sequence_order: int, sample_group: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieves a clip by its 1-based sequence order along with any current review."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"

            if sample_group:
                cur.execute(
                    f"""
                    SELECT a.id as assignment_id, a.pair_id, a.blind_clip_token, a.status, a.sequence_order,
                           p.transcript, p.audio_sha256, p.audio_path, p.duration_sec, p.sample_group
                    FROM annotation_assignments a
                    JOIN audio_pairs p ON a.pair_id = p.pair_id
                    WHERE a.sequence_order = {p} AND p.sample_group = {p}
                    """,
                    (sequence_order, sample_group)
                )
            else:
                cur.execute(
                    f"""
                    SELECT a.id as assignment_id, a.pair_id, a.blind_clip_token, a.status, a.sequence_order,
                           p.transcript, p.audio_sha256, p.audio_path, p.duration_sec, p.sample_group
                    FROM annotation_assignments a
                    JOIN audio_pairs p ON a.pair_id = p.pair_id
                    WHERE a.sequence_order = {p}
                    """,
                    (sequence_order,)
                )
            row = cur.fetchone()
            if not row:
                return None

            clip_data = dict(row)

            # Check for current existing review (for pre-filling form during revisit)
            cur.execute(
                f"""
                SELECT * FROM annotation_reviews
                WHERE pair_id = {p} AND is_current = 1
                """,
                (clip_data["pair_id"],)
            )
            rev_row = cur.fetchone()
            if rev_row:
                clip_data["current_review"] = dict(rev_row)
                if isinstance(clip_data["current_review"].get("error_categories"), str):
                    try:
                        clip_data["current_review"]["error_categories"] = json.loads(
                            clip_data["current_review"]["error_categories"]
                        )
                    except Exception:
                        clip_data["current_review"]["error_categories"] = []
            else:
                clip_data["current_review"] = None

            return clip_data
        finally:
            conn.close()

    def submit_annotation(
        self,
        pair_id: str,
        blind_clip_token: str,
        transcript_correctness: str,
        error_categories: List[str],
        audio_quality: str,
        language_identification: str,
        confidence_score: int,
        dialectal_variation: bool = False,
        orthography_issue: bool = False,
        requires_second_review: bool = False,
        notes: str = "",
        review_duration_sec: float = 0.0
    ) -> Dict[str, Any]:
        """
        Submits an annotation transactionally:
        - Automatically detects if an existing review exists (revision)
        - Archives prior review (is_current = 0) and records revision link
        - Computes derived overall_correctness deterministically
        - Updates assignment status to 'completed'
        """
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"

            # 1. Check for existing current review
            cur.execute(
                f"SELECT id FROM annotation_reviews WHERE pair_id = {p} AND is_current = 1",
                (pair_id,)
            )
            existing_rev = cur.fetchone()
            is_revision = existing_rev is not None
            prev_rev_id = (existing_rev["id"] if isinstance(existing_rev, dict) or hasattr(existing_rev, "keys") else existing_rev[0]) if is_revision else None

            # If revision, archive prior review
            if is_revision:
                cur.execute(
                    f"UPDATE annotation_reviews SET is_current = 0 WHERE id = {p}",
                    (prev_rev_id,)
                )

            # 2. Derive overall correctness deterministically
            derived_overall = derive_overall_correctness(
                transcript_correctness, audio_quality, language_identification
            ).value

            # 3. Insert new review record
            new_review_id = str(uuid.uuid4())
            errors_json = json.dumps(error_categories)

            cur.execute(
                f"""
                INSERT INTO annotation_reviews (
                    id, pair_id, blind_clip_token, transcript_correctness,
                    error_categories, audio_quality, language_identification,
                    dialectal_variation, orthography_issue, requires_second_review,
                    notes, confidence_score, overall_correctness, review_duration_sec,
                    is_revision, previous_review_id, is_current
                ) VALUES (
                    {p}, {p}, {p}, {p},
                    {p}, {p}, {p},
                    {p}, {p}, {p},
                    {p}, {p}, {p}, {p},
                    {p}, {p}, 1
                )
                """,
                (
                    new_review_id, pair_id, blind_clip_token, transcript_correctness,
                    errors_json, audio_quality, language_identification,
                    1 if dialectal_variation else 0, 1 if orthography_issue else 0,
                    1 if requires_second_review else 0, notes, confidence_score,
                    derived_overall, review_duration_sec, 1 if is_revision else 0,
                    prev_rev_id
                )
            )

            # 4. Update assignment status
            cur.execute(
                f"""
                UPDATE annotation_assignments
                SET status = 'completed', completed_at = datetime('now', 'utc')
                WHERE pair_id = {p}
                """ if not self.db.is_postgres else f"""
                UPDATE annotation_assignments
                SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                WHERE pair_id = {p}
                """,
                (pair_id,)
            )

            conn.commit()
            return {
                "review_id": new_review_id,
                "blind_clip_token": blind_clip_token,
                "overall_correctness": derived_overall,
                "is_revision": is_revision,
                "previous_review_id": prev_rev_id
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_summary_metrics(self, sample_group: Optional[str] = None) -> Dict[str, Any]:
        """Calculates dashboard metrics across clips in the specified sample group (or all if None)."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"

            if sample_group:
                cur.execute(
                    f"""
                    SELECT COUNT(*) as total_clips
                    FROM annotation_assignments a
                    JOIN audio_pairs p ON a.pair_id = p.pair_id
                    WHERE p.sample_group = {p}
                    """,
                    (sample_group,)
                )
            else:
                cur.execute("SELECT COUNT(*) as total_clips FROM annotation_assignments")
            row = cur.fetchone()
            total_clips = (row["total_clips"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]) or 0

            if sample_group:
                cur.execute(
                    f"""
                    SELECT COUNT(*) as completed
                    FROM annotation_assignments a
                    JOIN audio_pairs p ON a.pair_id = p.pair_id
                    WHERE a.status = 'completed' AND p.sample_group = {p}
                    """,
                    (sample_group,)
                )
            else:
                cur.execute("SELECT COUNT(*) as completed FROM annotation_assignments WHERE status = 'completed'")
            row = cur.fetchone()
            completed = (row["completed"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]) or 0

            pending = total_clips - completed

            # Outcomes distribution for current reviews
            if sample_group:
                cur.execute(
                    f"""
                    SELECT r.overall_correctness, COUNT(*) as cnt
                    FROM annotation_reviews r
                    JOIN audio_pairs p ON r.pair_id = p.pair_id
                    WHERE r.is_current = 1 AND p.sample_group = {p}
                    GROUP BY r.overall_correctness
                    """,
                    (sample_group,)
                )
            else:
                cur.execute(
                    """
                    SELECT overall_correctness, COUNT(*) as cnt
                    FROM annotation_reviews
                    WHERE is_current = 1
                    GROUP BY overall_correctness
                    """
                )
            outcomes = {
                (r["overall_correctness"] if isinstance(r, dict) or hasattr(r, "keys") else r[0]): (
                    r["cnt"] if isinstance(r, dict) or hasattr(r, "keys") else r[1]
                ) for r in cur.fetchall()
            }

            if sample_group:
                cur.execute(
                    f"""
                    SELECT COUNT(*) as rev_count
                    FROM annotation_reviews r
                    JOIN audio_pairs p ON r.pair_id = p.pair_id
                    WHERE r.is_revision = 1 AND p.sample_group = {p}
                    """,
                    (sample_group,)
                )
            else:
                cur.execute("SELECT COUNT(*) as rev_count FROM annotation_reviews WHERE is_revision = 1")
            row = cur.fetchone()
            revision_count = (row["rev_count"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]) or 0

            return {
                "total_clips": total_clips,
                "completed_clips": completed,
                "pending_clips": pending,
                "outcomes": outcomes,
                "revision_count": revision_count
            }
        finally:
            conn.close()

    def export_reviews(self, sample_group: Optional[str] = None) -> List[Dict[str, Any]]:
        """Exports all current active reviews for the specified sample group (or all if None)."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            where_clause = f"WHERE r.is_current = 1 AND p.sample_group = {p}" if sample_group else "WHERE r.is_current = 1"
            params = (sample_group,) if sample_group else ()
            cur.execute(
                f"""
                SELECT r.id as review_id, r.pair_id, r.blind_clip_token,
                       p.transcript, p.audio_sha256, p.sample_group, p.district,
                       r.transcript_correctness, r.error_categories, r.audio_quality,
                       r.language_identification, r.overall_correctness, r.confidence_score,
                       r.dialectal_variation, r.orthography_issue, r.requires_second_review,
                       r.notes, r.review_duration_sec, r.is_revision, r.created_at
                FROM annotation_reviews r
                JOIN audio_pairs p ON r.pair_id = p.pair_id
                {where_clause}
                ORDER BY r.created_at ASC
                """,
                params
            )
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def get_all_revisions(self, sample_group: Optional[str] = None) -> List[Dict[str, Any]]:
        """Exports all reviews including historical superseded revisions for sample group."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            where_clause = f"WHERE p.sample_group = {p}" if sample_group else ""
            params = (sample_group,) if sample_group else ()
            cur.execute(
                f"""
                SELECT r.id as review_id, r.pair_id, r.blind_clip_token, p.sample_group,
                       r.transcript_correctness, r.audio_quality, r.language_identification,
                       r.overall_correctness, r.confidence_score, r.notes,
                       r.is_revision, r.previous_review_id, r.is_current, r.created_at
                FROM annotation_reviews r
                JOIN audio_pairs p ON r.pair_id = p.pair_id
                {where_clause}
                ORDER BY r.created_at DESC
                """,
                params
            )
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def record_sample_batch(
        self,
        batch_id: str,
        sample_name: str,
        source_file: str,
        sample_size: int,
        seed: Optional[int],
        sampling_method: str,
        manifest_hash: str,
        is_active: bool = True
    ):
        """Records metadata for a loaded sampling batch."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            now_sql = "CURRENT_TIMESTAMP" if self.db.is_postgres else "datetime('now', 'utc')"
            cur.execute(
                f"""
                INSERT INTO sample_batches (
                    batch_id, sample_name, source_file, sample_size,
                    seed, sampling_method, manifest_hash, is_active, created_at
                ) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {now_sql})
                ON CONFLICT(batch_id) DO UPDATE SET
                    sample_name = excluded.sample_name,
                    source_file = excluded.source_file,
                    sample_size = excluded.sample_size,
                    seed = excluded.seed,
                    sampling_method = excluded.sampling_method,
                    manifest_hash = excluded.manifest_hash,
                    is_active = excluded.is_active
                """,
                (batch_id, sample_name, source_file, sample_size, seed, sampling_method, manifest_hash, 1 if is_active else 0)
            )
            conn.commit()
        finally:
            conn.close()

    def get_batch(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves sample batch metadata by batch_id."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            cur.execute(f"SELECT * FROM sample_batches WHERE batch_id = {p}", (batch_id,))
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_all_batches(self) -> List[Dict[str, Any]]:
        """Retrieves all sample batches."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM sample_batches ORDER BY created_at ASC")
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def get_drive_file_id(self, audio_sha256: str) -> Optional[str]:
        """Looks up a cached Google Drive file ID by audio SHA-256."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            cur.execute(f"SELECT file_id FROM drive_file_index WHERE audio_sha256 = {p}", (audio_sha256,))
            row = cur.fetchone()
            if not row:
                return None
            return row["file_id"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]
        finally:
            conn.close()

    def save_drive_file_id(self, audio_sha256: str, file_id: str, size_bytes: Optional[int] = None):
        """Caches a Google Drive file ID in the index."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            now_sql = "CURRENT_TIMESTAMP" if self.db.is_postgres else "datetime('now', 'utc')"
            cur.execute(
                f"""
                INSERT INTO drive_file_index (audio_sha256, file_id, size_bytes, created_at)
                VALUES ({p}, {p}, {p}, {now_sql})
                ON CONFLICT(audio_sha256) DO UPDATE SET
                    file_id = excluded.file_id,
                    size_bytes = excluded.size_bytes
                """,
                (audio_sha256, file_id, size_bytes)
            )
            conn.commit()
        finally:
            conn.close()

    def bulk_save_drive_file_ids(self, records: List[tuple]):
        """Bulk inserts (audio_sha256, file_id, size_bytes) mappings."""
        if not records:
            return
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            p = "%s" if self.db.is_postgres else "?"
            now_sql = "CURRENT_TIMESTAMP" if self.db.is_postgres else "datetime('now', 'utc')"
            cur.executemany(
                f"""
                INSERT INTO drive_file_index (audio_sha256, file_id, size_bytes, created_at)
                VALUES ({p}, {p}, {p}, {now_sql})
                ON CONFLICT(audio_sha256) DO UPDATE SET
                    file_id = excluded.file_id,
                    size_bytes = excluded.size_bytes
                """,
                records
            )
            conn.commit()
        finally:
            conn.close()

    def get_indexed_drive_file_count(self) -> int:
        """Returns the total number of indexed Drive file IDs."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) as count FROM drive_file_index")
            row = cur.fetchone()
            if not row:
                return 0
            return (row["count"] if isinstance(row, dict) or hasattr(row, "keys") else row[0]) or 0
        finally:
            conn.close()
