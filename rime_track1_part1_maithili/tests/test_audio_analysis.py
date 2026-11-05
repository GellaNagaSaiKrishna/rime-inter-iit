"""
Unit Tests for Stage 3.2: Exploratory Audio Diagnostic Analysis
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Tests:
1. Strict schema and integrity validation (missing files, duplicate pair_ids, non-ok statuses, row counts)
2. Summary statistics calculation and percentile profiling
3. Correlation matrix and collinearity identification
4. Anomaly ranking and consolidated review table assembly
5. Report generation adherence to methodological constraints
6. End-to-end execution on real pilot diagnostic data
"""

import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

from src.audio.analysis import (
    REQUIRED_DIAGNOSTIC_COLUMNS,
    CORE_NUMERICAL_COLUMNS,
    load_and_validate_diagnostics,
    compute_integrity_audit,
    compute_summary_statistics,
    compute_correlation_matrix,
    identify_redundant_correlations,
    rank_exploratory_anomalies,
    generate_markdown_report,
)
from src.audio.plotting import (
    plot_distribution_overview,
    plot_correlation_heatmap,
    plot_feature_scatter_plots,
)


class TestAudioAnalysis(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_dir = Path(self.temp_dir.name)

        # Create a valid minimal synthetic DataFrame
        n_rows = 10
        records = []
        for i in range(n_rows):
            p_id = f"pair_{i:04d}"
            rec = {col: 0.0 for col in REQUIRED_DIAGNOSTIC_COLUMNS}
            rec["pair_id"] = p_id
            rec["audio_sha256"] = f"sha_{i:04d}"
            rec["actual_audio_sha256"] = f"sha_{i:04d}"
            rec["status"] = "ok"
            rec["file_exists"] = True
            rec["decoding_success"] = True
            rec["duration_sec"] = float(1.0 + i * 0.5)
            rec["sample_rate"] = 16000
            rec["channels"] = 1
            rec["sample_count"] = int(rec["duration_sec"] * 16000)
            rec["has_non_finite"] = False
            rec["is_empty"] = False
            rec["is_silent"] = False
            rec["rms_dbfs"] = -25.0 + i
            rec["peak_amplitude_dbfs"] = -10.0 + i
            rec["clipping_fraction"] = 0.01 if i == 0 else 0.0
            rec["silence_fraction"] = float(i) / 10.0
            rec["speech_frame_ratio"] = float(10 - i) / 10.0
            rec["energy_spread_proxy_db"] = 15.0 + i * 2.0
            rec["dynamic_range_db"] = rec["energy_spread_proxy_db"]  # perfectly collinear
            records.append(rec)

        self.synth_df = pd.DataFrame(records)
        self.synth_csv = self.test_dir / "valid_synthetic_diagnostics.csv"
        self.synth_df.to_csv(self.synth_csv, index=False)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_and_validate_diagnostics_success(self):
        """1. Verify valid CSV passes strict validation."""
        df, summary = load_and_validate_diagnostics(
            self.synth_csv,
            expected_rows=10,
            strict_row_count=True
        )
        self.assertEqual(len(df), 10)
        self.assertTrue(summary["valid"])
        self.assertTrue(summary["all_statuses_ok"])
        self.assertEqual(summary["duplicate_count"], 0)

    def test_missing_file_raises(self):
        """2. Verify missing file raises FileNotFoundError (no silent fallback)."""
        non_existent = self.test_dir / "missing_file.csv"
        with self.assertRaises(FileNotFoundError):
            load_and_validate_diagnostics(non_existent)

    def test_missing_required_column_raises(self):
        """3. Verify missing required columns raise ValueError."""
        bad_df = self.synth_df.drop(columns=["speech_frame_ratio"])
        bad_csv = self.test_dir / "missing_col.csv"
        bad_df.to_csv(bad_csv, index=False)

        with self.assertRaises(ValueError) as ctx:
            load_and_validate_diagnostics(bad_csv)
        self.assertIn("missing 1 required columns", str(ctx.exception))

    def test_row_count_mismatch_raises(self):
        """4. Verify row count mismatch raises ValueError when strict."""
        with self.assertRaises(ValueError) as ctx:
            load_and_validate_diagnostics(self.synth_csv, expected_rows=10031, strict_row_count=True)
        self.assertIn("Row count mismatch", str(ctx.exception))

    def test_duplicate_pair_id_raises(self):
        """5. Verify duplicate pair_id raises ValueError."""
        dup_df = pd.concat([self.synth_df, self.synth_df.iloc[[0]]], ignore_index=True)
        dup_csv = self.test_dir / "dup.csv"
        dup_df.to_csv(dup_csv, index=False)

        with self.assertRaises(ValueError) as ctx:
            load_and_validate_diagnostics(dup_csv, strict_row_count=False)
        self.assertIn("Duplicate pair_id detected", str(ctx.exception))

    def test_non_ok_status_raises(self):
        """6. Verify non-ok status raises ValueError."""
        bad_status_df = self.synth_df.copy()
        bad_status_df.loc[3, "status"] = "corrupt_audio"
        bad_status_csv = self.test_dir / "bad_status.csv"
        bad_status_df.to_csv(bad_status_csv, index=False)

        with self.assertRaises(ValueError) as ctx:
            load_and_validate_diagnostics(bad_status_csv, strict_row_count=False)
        self.assertIn("contains 1 records with non-ok status", str(ctx.exception))

    def test_compute_summary_statistics(self):
        """7. Verify comprehensive percentile and moment calculation."""
        stats_df = compute_summary_statistics(self.synth_df)
        self.assertIn("feature", stats_df.columns)
        self.assertIn("p50_median", stats_df.columns)
        self.assertIn("p01", stats_df.columns)
        self.assertIn("p99", stats_df.columns)
        self.assertIn("skewness", stats_df.columns)

        dur_row = stats_df[stats_df["feature"] == "duration_sec"].iloc[0]
        self.assertEqual(dur_row["min"], 1.0)
        self.assertEqual(dur_row["max"], 5.5)
        self.assertEqual(dur_row["count"], 10)
        self.assertEqual(dur_row["missing_count"], 0)

    def test_correlation_and_redundancy(self):
        """8. Verify correlation calculation and collinear feature detection."""
        corr_df = compute_correlation_matrix(self.synth_df)
        self.assertNotIn("sample_rate", corr_df.columns)  # constant column omitted

        redundant = identify_redundant_correlations(corr_df, threshold=0.85)
        self.assertTrue(len(redundant) > 0)
        # dynamic_range_db and energy_spread_proxy_db should be perfectly correlated (r=1.0)
        dr_esp = [
            p for p in redundant
            if set([p["feature_1"], p["feature_2"]]) == {"dynamic_range_db", "energy_spread_proxy_db"}
        ]
        self.assertEqual(len(dr_esp), 1)
        self.assertAlmostEqual(dr_esp[0]["pearson_r"], 1.0, places=3)

    def test_rank_exploratory_anomalies(self):
        """9. Verify anomaly slices and consolidated review table assembly."""
        anomalies, review_df = rank_exploratory_anomalies(self.synth_df, top_n=3)
        self.assertIn("high_silence_fraction", anomalies)
        self.assertIn("digital_clipping", anomalies)
        self.assertEqual(len(anomalies["digital_clipping"]), 1)  # only 1 has clipping > 0

        self.assertIn("pair_id", review_df.columns)
        self.assertIn("observational_tags", review_df.columns)
        self.assertTrue(len(review_df) > 0)

    def test_generate_markdown_report_governance(self):
        """10. Verify markdown report strictly adheres to governance rules."""
        stats_df = compute_summary_statistics(self.synth_df)
        corr_df = compute_correlation_matrix(self.synth_df)
        redundant = identify_redundant_correlations(corr_df)
        _, review_df = rank_exploratory_anomalies(self.synth_df)

        report = generate_markdown_report(
            validation_summary={"total_rows": 10, "unique_pair_ids": 10, "status_distribution": {"ok": 10}},
            stats_df=stats_df,
            redundant_pairs=redundant,
            consolidated_review_df=review_df,
            total_anomalies_count=len(review_df)
        )

        self.assertIn("No Rejection Thresholds", report)
        self.assertIn("No Candidate Manifest", report)
        self.assertIn("Energy Spread Proxy != True SNR", report)
        self.assertIn("10", report)

    def test_compute_integrity_audit_all_pass(self):
        """12. Verify correct calculation of integrity counts on valid dataset."""
        audit = compute_integrity_audit(self.synth_df)
        self.assertEqual(audit["total_records"], 10)
        self.assertEqual(audit["pair_id"]["status"], "PASS")
        self.assertEqual(audit["pair_id"]["unique_count"], 10)
        self.assertEqual(audit["pair_id"]["duplicate_count"], 0)
        self.assertEqual(audit["pair_id"]["missing_count"], 0)

        self.assertEqual(audit["file_exists"]["status"], "PASS")
        self.assertEqual(audit["file_exists"]["missing_audio_count"], 0)
        self.assertEqual(audit["file_exists"]["present_count"], 10)

        self.assertEqual(audit["hash_verification"]["status"], "PASS")
        self.assertEqual(audit["hash_verification"]["mismatch_count"], 0)
        self.assertEqual(audit["hash_verification"]["match_count"], 10)

        self.assertEqual(audit["decoding"]["status"], "PASS")
        self.assertEqual(audit["decoding"]["failure_count"], 0)
        self.assertEqual(audit["decoding"]["success_count"], 10)

        self.assertEqual(audit["non_finite_samples"]["status"], "PASS")
        self.assertEqual(audit["non_finite_samples"]["has_non_finite_count"], 0)

        self.assertEqual(audit["empty_audio"]["status"], "PASS")
        self.assertEqual(audit["empty_audio"]["empty_count"], 0)

        self.assertEqual(audit["sample_rate"]["status"], "PASS")
        self.assertEqual(audit["sample_rate"]["distribution"], {16000: 10})

        self.assertEqual(audit["channels"]["status"], "PASS")
        self.assertEqual(audit["channels"]["distribution"], {1: 10})

    def test_integrity_audit_missing_values_and_failures(self):
        """13. Verify handling of missing values, hash mismatches, and failures in integrity audit."""
        bad_df = self.synth_df.copy()
        bad_df["file_exists"] = bad_df["file_exists"].astype(object)
        bad_df["actual_audio_sha256"] = bad_df["actual_audio_sha256"].astype(object)
        # Missing values (NaN)
        bad_df.loc[0, "file_exists"] = np.nan
        bad_df.loc[1, "actual_audio_sha256"] = np.nan
        # Hash mismatch
        bad_df.loc[2, "actual_audio_sha256"] = "mismatched_sha256_hash_value"
        # Decode failure
        bad_df.loc[3, "decoding_success"] = False
        # Non-finite sample
        bad_df.loc[4, "has_non_finite"] = True
        # Empty audio
        bad_df.loc[5, "is_empty"] = True
        # Mixed sample rate
        bad_df.loc[6, "sample_rate"] = 8000
        # Mixed channels
        bad_df.loc[7, "channels"] = 2

        audit = compute_integrity_audit(bad_df)

        # file_exists has 1 NaN -> UNEVALUATED
        self.assertEqual(audit["file_exists"]["status"], "UNEVALUATED")
        self.assertEqual(audit["file_exists"]["unevaluated_count"], 1)

        # hash verification has 1 NaN -> UNEVALUATED, 1 mismatch
        self.assertEqual(audit["hash_verification"]["status"], "UNEVALUATED")
        self.assertEqual(audit["hash_verification"]["unevaluated_count"], 1)
        self.assertEqual(audit["hash_verification"]["mismatch_count"], 1)

        # decoding has 1 failure -> FAIL
        self.assertEqual(audit["decoding"]["status"], "FAIL")
        self.assertEqual(audit["decoding"]["failure_count"], 1)

        # non-finite has 1 non-finite -> FAIL
        self.assertEqual(audit["non_finite_samples"]["status"], "FAIL")
        self.assertEqual(audit["non_finite_samples"]["has_non_finite_count"], 1)

        # empty audio has 1 empty -> FAIL
        self.assertEqual(audit["empty_audio"]["status"], "FAIL")
        self.assertEqual(audit["empty_audio"]["empty_count"], 1)

        # sample_rate is mixed -> MIXED
        self.assertEqual(audit["sample_rate"]["status"], "MIXED")
        self.assertEqual(audit["sample_rate"]["distribution"], {16000: 9, 8000: 1})

        # channels is mixed -> MIXED
        self.assertEqual(audit["channels"]["status"], "MIXED")
        self.assertEqual(audit["channels"]["distribution"], {1: 9, 2: 1})

    def test_deterministic_anomaly_ranking_with_tie_breaking_and_missing_values(self):
        """14. Verify deterministic tie-breaking on pair_id and exclusion of NaNs in anomaly ranking."""
        df_ties = self.synth_df.copy()
        # Set identical duration to test tie-breaking
        df_ties.loc[0, "duration_sec"] = 3.0
        df_ties.loc[1, "duration_sec"] = 3.0
        df_ties.loc[2, "duration_sec"] = 3.0
        # Set NaN duration for row 3 to verify exclusion
        df_ties.loc[3, "duration_sec"] = np.nan
        # Set NaN silence_fraction for row 4 to verify exclusion
        df_ties.loc[4, "silence_fraction"] = np.nan

        anomalies, review_df = rank_exploratory_anomalies(df_ties, top_n=5)

        # Verify row 3 (NaN duration) is never in longest or shortest duration
        self.assertNotIn("pair_0003", anomalies["longest_duration"]["pair_id"].values)
        self.assertNotIn("pair_0003", anomalies["shortest_duration"]["pair_id"].values)

        # Verify row 4 (NaN silence) is never in high_silence_fraction
        self.assertNotIn("pair_0004", anomalies["high_silence_fraction"]["pair_id"].values)

        # Verify tie-breaking: pair_0000, pair_0001, pair_0002 should appear in ascending pair_id order
        tied_slice = anomalies["longest_duration"][anomalies["longest_duration"]["duration_sec"] == 3.0]
        if len(tied_slice) > 1:
            pids = list(tied_slice["pair_id"])
            self.assertEqual(pids, sorted(pids))

    def test_consolidated_review_table_uniqueness_and_no_quality_score(self):
        """15. Verify consolidated review table has unique pair_ids, tags, and no composite quality score."""
        anomalies, review_df = rank_exploratory_anomalies(self.synth_df, top_n=5)

        # 1. strictly unique pair_ids
        self.assertEqual(len(review_df["pair_id"].unique()), len(review_df))

        # 2. observational tags column present and populated
        self.assertIn("observational_tags", review_df.columns)
        self.assertTrue(all(review_df["observational_tags"].str.len() > 0))

        # 3. NO composite quality score or defect rating column
        forbidden_cols = ["tag_count", "score", "quality_score", "rank_score", "defect_rating"]
        for col in forbidden_cols:
            self.assertNotIn(col, review_df.columns)

    def test_report_generation_uses_computed_values_and_neutral_language(self):
        """16. Verify report uses strictly computed values and neutral evidence-based language."""
        stats_df = compute_summary_statistics(self.synth_df)
        corr_df = compute_correlation_matrix(self.synth_df)
        redundant = identify_redundant_correlations(corr_df)
        _, review_df = rank_exploratory_anomalies(self.synth_df)
        audit = compute_integrity_audit(self.synth_df)

        report = generate_markdown_report(
            validation_summary={"total_rows": 10, "unique_pair_ids": 10, "status_distribution": {"ok": 10}, "integrity_audit": audit},
            stats_df=stats_df,
            redundant_pairs=redundant,
            consolidated_review_df=review_df,
            total_anomalies_count=len(review_df),
            integrity_audit=audit
        )

        # Verify computed values appear
        self.assertIn("`[PASS]`", report)
        self.assertIn("0 missing files, 10 present", report)
        self.assertIn("0 mismatches, 10 verified matches", report)
        self.assertIn("0 decode failures, 10 successful decodes", report)
        self.assertIn("0 clips containing NaN/Inf samples", report)
        self.assertIn("{16000: 10} Hz", report)
        self.assertIn("{1: 10} channels", report)

        # Verify forbidden subjective claims are absent
        report_lower = report.lower()
        self.assertNotIn("suitable for asr fine-tuning", report_lower)
        self.assertNotIn("comfortable digital recording range", report_lower)
        self.assertNotIn("normal head-room maintained", report_lower)
        self.assertNotIn("negligible digital hard-clipping", report_lower)
        self.assertNotIn("strong energy concentration", report_lower)
        self.assertNotIn("correlate with listener difficulty", report_lower)

        # Verify explicit SNR warning is present
        self.assertIn("Energy Spread Proxy != True SNR", report)

        # Verify annotator calibration status is Pending without In Progress
        self.assertIn("**Human Annotator Calibration:** Pending", report)
        self.assertNotIn("in progress", report.lower())

        # Verify rms_dbfs range uses computed min/max from stats_df, NOT hardcoded -120.0
        self.assertIn("[-25.00 dBFS, -16.00 dBFS]", report)
        self.assertNotIn("[-120.0", report)

        # Verify r ≈ 0.99 has no ASCII bell escape (\x07) and renders proper LaTeX
        self.assertNotIn("\x07", report)
        self.assertIn(r"$r \approx 0.99$", report)

    def test_report_statistics_consistency_and_escaping(self):
        """19. Verify report statistics match summary_statistics rows and format small values properly."""
        # Create a test stats dataframe with small nonzeros and known extrema
        custom_data = {
            "duration_sec": [1.5, 4.5],
            "rms_dbfs": [-48.27, -12.50],
            "peak_amplitude_dbfs": [-15.20, -0.50],
            "clipping_fraction": [0.0, 0.00015],
            "silence_fraction": [0.05, 0.65],
            "speech_frame_ratio": [0.35, 0.95],
            "energy_spread_proxy_db": [8.50, 28.20],
        }
        df = pd.DataFrame(custom_data)
        stats_df = compute_summary_statistics(df, columns=list(custom_data.keys()))
        audit = compute_integrity_audit(df)

        report = generate_markdown_report(
            validation_summary={"total_rows": len(df), "unique_pair_ids": len(df), "status_distribution": {"ok": len(df)}, "integrity_audit": audit},
            stats_df=stats_df,
            redundant_pairs=[],
            consolidated_review_df=pd.DataFrame(),
            total_anomalies_count=0,
            integrity_audit=audit
        )

        # 1. rms_dbfs minimum must be -48.27 dBFS
        self.assertIn("[-48.27 dBFS, -12.50 dBFS]", report)

        # 2. clipping_fraction range must show small nonzero, NOT [0.0, 0.00]
        self.assertNotIn("[0.0, 0.00]", report)
        self.assertIn("0.0001", report)

        # 3. silence_fraction and speech_frame_ratio ranges must match data, NOT hardcoded [0.0, 1.0]
        self.assertIn("[0.05, 0.65]", report)
        self.assertIn("[0.35, 0.95]", report)

        # 4. peak_amplitude_dbfs and energy_spread_proxy_db ranges must match data
        self.assertIn("[-15.20 dBFS, -0.50 dBFS]", report)
        self.assertIn("[8.50 dB, 28.20 dB]", report)

        # 5. escaping check
        self.assertNotIn("\x07", report)
        self.assertIn(r"$r \approx 0.99$", report)

    def test_plot_save_and_figure_lifecycle(self):
        """17. Verify plotting functions save correctly and support inline display/close lifecycle."""
        import matplotlib.pyplot as plt
        dist_path = self.test_dir / "test_dist.png"
        heat_path = self.test_dir / "test_heat.png"
        scatter_path = self.test_dir / "test_scatter.png"

        # 1. Distribution plot
        fig_dist = plot_distribution_overview(self.synth_df, output_path=dist_path)
        self.assertTrue(dist_path.exists())
        self.assertGreater(dist_path.stat().st_size, 1000)
        self.assertIsInstance(fig_dist, plt.Figure)
        plt.close(fig_dist)  # Closes cleanly without error

        # 2. Correlation heatmap
        corr_df = compute_correlation_matrix(self.synth_df)
        fig_heat = plot_correlation_heatmap(corr_df, output_path=heat_path)
        self.assertTrue(heat_path.exists())
        self.assertGreater(heat_path.stat().st_size, 1000)
        self.assertIsInstance(fig_heat, plt.Figure)
        plt.close(fig_heat)

        # 3. Scatter plots
        fig_scatter = plot_feature_scatter_plots(self.synth_df, output_path=scatter_path)
        self.assertTrue(scatter_path.exists())
        self.assertGreater(scatter_path.stat().st_size, 1000)
        self.assertIsInstance(fig_scatter, plt.Figure)
        plt.close(fig_scatter)

    def test_plotting_module_does_not_globally_force_agg_backend(self):
        """18. Verify that src.audio.plotting does not hardcode matplotlib.use('Agg') and respects active backend."""
        import inspect
        import matplotlib
        import matplotlib.pyplot as plt
        import src.audio.plotting as plotting_mod

        # Verify source code does not contain hardcoded backend configuration
        source = inspect.getsource(plotting_mod)
        self.assertNotIn("matplotlib.use(", source)
        self.assertNotIn('use("Agg")', source)
        self.assertNotIn("use('Agg')", source)

        # Verify executing plotting functions preserves the active backend
        backend_before = matplotlib.get_backend()
        fig = plot_distribution_overview(self.synth_df)
        backend_after = matplotlib.get_backend()
        self.assertEqual(backend_before, backend_after)
        plt.close(fig)

    def test_correlation_reporting_and_anomaly_procedure_description(self):
        """20. Verify all qualifying correlation pairs are reported and anomaly procedure is accurately described."""
        # Create a synthetic redundant pairs list with 28 pairs
        redundant_pairs = [
            {"feature_1": f"feat_a_{i}", "feature_2": f"feat_b_{i}", "pearson_r": round(0.85 + (i * 0.005), 4), "abs_r": round(0.85 + (i * 0.005), 4)}
            for i in range(28)
        ]
        stats_df = compute_summary_statistics(self.synth_df)
        audit = compute_integrity_audit(self.synth_df)
        _, review_df = rank_exploratory_anomalies(self.synth_df)

        report = generate_markdown_report(
            validation_summary={"total_rows": len(self.synth_df), "unique_pair_ids": len(self.synth_df), "status_distribution": {"ok": len(self.synth_df)}, "integrity_audit": audit},
            stats_df=stats_df,
            redundant_pairs=redundant_pairs,
            consolidated_review_df=review_df,
            total_anomalies_count=145,
            integrity_audit=audit,
        )

        # 1. Verify 28 qualifying pairs explicitly stated and present in table
        self.assertIn("A total of **28 unique off-diagonal feature pairs** satisfy the collinearity threshold", report)
        for i in range(28):
            self.assertIn(f"`feat_a_{i}`", report)
            self.assertIn(f"`feat_b_{i}`", report)

        # 2. Verify accurate anomaly description of 7 directional slices spanning 5 dimensions
        self.assertIn("7 directional extreme slices (up to top-25 per slice) spanning 5 core acoustic dimensions", report)
        self.assertIn("longest_duration", report)
        self.assertIn("shortest_duration", report)
        self.assertIn("high_energy_spread_proxy", report)
        self.assertIn("low_energy_spread_proxy", report)
        self.assertIn("high_silence_fraction", report)
        self.assertIn("low_speech_frame_ratio", report)
        self.assertIn("digital_clipping", report)
        self.assertIn("175 slice memberships", report)
        self.assertIn("145 unique clips", report)


if __name__ == "__main__":
    unittest.main()
