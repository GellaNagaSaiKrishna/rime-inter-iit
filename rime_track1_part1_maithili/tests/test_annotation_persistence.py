"""
Unit Tests for Database Persistence, Submissions, Revisions, and Export
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)
"""

import os
import tempfile
import unittest
from app.database.connection import DatabaseConnection
from app.database.repository import AnnotationRepository
from app.services.assignment_service import AssignmentService
from app.utils.export import reviews_to_csv_bytes, reviews_to_json_bytes


class TestAnnotationPersistence(unittest.TestCase):
    def setUp(self):
        # Create an isolated temporary SQLite database for each test run
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_annotation.db")
        self.db = DatabaseConnection(sqlite_path=self.db_path)
        self.db.init_schema()
        self.repo = AnnotationRepository(self.db)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_database_initialization(self):
        """Verify tables are created successfully and persist."""
        conn = self.db.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = {row[0] for row in cur.fetchall()}
        conn.close()

        expected = {"audio_pairs", "blind_clip_tokens", "annotation_assignments", "annotation_reviews"}
        self.assertTrue(expected.issubset(tables))

    def test_audio_pair_and_blind_token_generation(self):
        """Verify audio pairs generate decoupled, random blind clip tokens."""
        pair_id = "IISc_VaaniProject_M_Bihar_Samastipur_1001_0_5000.wav_abcdef123456"
        res_pair = self.repo.add_audio_pair(
            pair_id=pair_id,
            audio_path="/mock/path/audio.wav",
            audio_sha256="abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
            transcript="ई मैथिली भाषा अछि।",
            sample_group="pilot"
        )
        self.assertEqual(res_pair, pair_id)

        # Retrieve blind token
        conn = self.db.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT blind_clip_token FROM blind_clip_tokens WHERE pair_id = ?", (pair_id,))
        token = cur.fetchone()[0]
        conn.close()

        self.assertTrue(token.startswith("CLIP_"))
        # Blind token must NOT reveal the pair_id or audio path
        self.assertNotIn("IISc", token)
        self.assertNotIn("Samastipur", token)

    def test_annotation_submission_and_revision_history(self):
        """Verify submission derivation, assignment completion, and revision archiving."""
        pair_id = "pair_test_sub"
        self.repo.add_audio_pair(pair_id, "/path", "sha_sub", "मैथिली वाक्य अछि।")

        clip = self.repo.get_clip_by_sequence(1)
        token = clip["blind_clip_token"]

        # 1. Initial Submission: Correct + Clean + Maithili -> CORRECT
        sub1 = self.repo.submit_annotation(
            pair_id=pair_id,
            blind_clip_token=token,
            transcript_correctness="correct",
            error_categories=[],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=5,
            notes="First review"
        )
        self.assertEqual(sub1["overall_correctness"], "CORRECT")
        self.assertFalse(sub1["is_revision"])
        self.assertIsNone(sub1["previous_review_id"])

        # 2. Revision Submission: Annotator notices a word error -> INCORRECT
        sub2 = self.repo.submit_annotation(
            pair_id=pair_id,
            blind_clip_token=token,
            transcript_correctness="incorrect",
            error_categories=["missing_words"],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=4,
            notes="Correction: noticed missing word"
        )
        self.assertEqual(sub2["overall_correctness"], "INCORRECT")
        self.assertTrue(sub2["is_revision"])
        self.assertEqual(sub2["previous_review_id"], sub1["review_id"])

        # 3. Verify Database Audit State: Exactly 1 review is current, 2 reviews total
        all_revs = self.repo.get_all_revisions()
        self.assertEqual(len(all_revs), 2)

        active_revs = self.repo.export_reviews()
        self.assertEqual(len(active_revs), 1)
        self.assertEqual(active_revs[0]["overall_correctness"], "INCORRECT")
        self.assertEqual(active_revs[0]["is_revision"], 1)

    def test_resuming_from_last_saved_annotation(self):
        """Verify resuming from the first pending clip after restart."""
        # Add 3 clips
        self.repo.add_audio_pair("pair_1", "/p1", "sha1", "Transcript 1")
        self.repo.add_audio_pair("pair_2", "/p2", "sha2", "Transcript 2")
        self.repo.add_audio_pair("pair_3", "/p3", "sha3", "Transcript 3")

        # Initially, first pending clip should be #1
        self.assertEqual(self.repo.get_first_pending_index(), 1)

        # Annotate clip #1
        clip1 = self.repo.get_clip_by_sequence(1)
        self.repo.submit_annotation(
            pair_id=clip1["pair_id"],
            blind_clip_token=clip1["blind_clip_token"],
            transcript_correctness="correct",
            error_categories=[],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=5
        )

        # After annotating clip #1, restarting application should resume at clip #2
        self.assertEqual(self.repo.get_first_pending_index(), 2)

        # Annotate clip #2
        clip2 = self.repo.get_clip_by_sequence(2)
        self.repo.submit_annotation(
            pair_id=clip2["pair_id"],
            blind_clip_token=clip2["blind_clip_token"],
            transcript_correctness="correct",
            error_categories=[],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=5
        )

        # Resumes at clip #3
        self.assertEqual(self.repo.get_first_pending_index(), 3)

    def test_export_utilities(self):
        """Verify CSV and JSON export data generation."""
        pair_id = "pair_exp"
        self.repo.add_audio_pair(pair_id, "/path", "sha_exp", "परीक्षण", sample_group="pilot", district="Madhubani")

        clip = self.repo.get_clip_by_sequence(1)
        self.repo.submit_annotation(
            pair_id=pair_id,
            blind_clip_token=clip["blind_clip_token"],
            transcript_correctness="correct",
            error_categories=[],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=5
        )

        all_reviews = self.repo.export_reviews()
        self.assertEqual(len(all_reviews), 1)

        csv_bytes = reviews_to_csv_bytes(all_reviews)
        self.assertIn(b"Madhubani", csv_bytes)
        self.assertIn(b"CORRECT", csv_bytes)

        json_bytes = reviews_to_json_bytes(all_reviews)
        self.assertIn(b"record_count", json_bytes)
        self.assertIn(b"Madhubani", json_bytes)

    def test_batch1_loading_and_isolation(self):
        """Verify Batch 1 loading from CSV, sample_batches metadata, sequence ordering, and isolation from pilot."""
        svc = AssignmentService(self.repo)

        # 1. Load a small pilot (3 clips) and Batch 1 (all 200 clips)
        pilot_loaded = svc.load_pilot_from_manifest(sample_size=3)
        self.assertEqual(pilot_loaded, 3)

        batch1_loaded = svc.load_batch_from_csv()
        self.assertEqual(batch1_loaded, 200)

        # 2. Check total counts partitioned by sample_group
        self.assertEqual(self.repo.get_total_clip_count("pilot"), 3)
        self.assertEqual(self.repo.get_total_clip_count("batch1"), 200)
        self.assertEqual(self.repo.get_total_clip_count(None), 203)

        # 3. Check sequence ordering (Batch 1 sequence numbers must run 1..200)
        first_clip = self.repo.get_clip_by_sequence(1, sample_group="batch1")
        self.assertIsNotNone(first_clip)
        self.assertEqual(first_clip["sequence_order"], 1)

        last_clip = self.repo.get_clip_by_sequence(200, sample_group="batch1")
        self.assertIsNotNone(last_clip)
        self.assertEqual(last_clip["sequence_order"], 200)

        out_of_bounds = self.repo.get_clip_by_sequence(201, sample_group="batch1")
        self.assertIsNone(out_of_bounds)

        # 4. Verify batch metadata in sample_batches table
        batch_meta = self.repo.get_batch("batch1")
        self.assertIsNotNone(batch_meta)
        self.assertEqual(batch_meta["sample_size"], 200)
        self.assertEqual(batch_meta["seed"], 42)
        self.assertEqual(batch_meta["manifest_hash"], "a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d")
        self.assertEqual(batch_meta["is_active"], 1)

        # 5. Verify pending queue isolation between pilot and batch1
        self.assertEqual(self.repo.get_first_pending_index("batch1"), 1)
        self.assertEqual(self.repo.get_first_pending_index("pilot"), 1)

        # Annotate pilot clip #1
        pilot_clip1 = self.repo.get_clip_by_sequence(1, sample_group="pilot")
        self.repo.submit_annotation(
            pair_id=pilot_clip1["pair_id"],
            blind_clip_token=pilot_clip1["blind_clip_token"],
            transcript_correctness="incorrect",
            error_categories=["missing_words"],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=4
        )

        # Pilot advances to 2; Batch 1 must still be pending at 1
        self.assertEqual(self.repo.get_first_pending_index("pilot"), 2)
        self.assertEqual(self.repo.get_first_pending_index("batch1"), 1)

        # Annotate batch1 clip #1
        self.repo.submit_annotation(
            pair_id=first_clip["pair_id"],
            blind_clip_token=first_clip["blind_clip_token"],
            transcript_correctness="correct",
            error_categories=[],
            audio_quality="clean_and_intelligible",
            language_identification="maithili",
            confidence_score=5
        )

        # Batch 1 advances to 2
        self.assertEqual(self.repo.get_first_pending_index("batch1"), 2)

        # 6. Verify summary metrics isolation
        pilot_metrics = self.repo.get_summary_metrics(sample_group="pilot")
        self.assertEqual(pilot_metrics["completed_clips"], 1)
        self.assertEqual(pilot_metrics["pending_clips"], 2)
        self.assertEqual(pilot_metrics["outcomes"].get("CORRECT", 0), 0)
        self.assertEqual(pilot_metrics["outcomes"].get("INCORRECT", 0), 1)

        batch1_metrics = self.repo.get_summary_metrics(sample_group="batch1")
        self.assertEqual(batch1_metrics["completed_clips"], 1)
        self.assertEqual(batch1_metrics["pending_clips"], 199)
        self.assertEqual(batch1_metrics["outcomes"].get("CORRECT", 0), 1)
        self.assertEqual(batch1_metrics["outcomes"].get("INCORRECT", 0), 0)


if __name__ == "__main__":
    unittest.main()
