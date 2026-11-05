#!/usr/bin/env python3
"""
CLI Execution Script for Stage 3.2: Exploratory Audio Diagnostic Analysis
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Usage:
    python scripts/run_audio_diagnostic_analysis.py \
        --input-csv /content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics/audio_diagnostics_baseline_full.csv \
        --output-dir /content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_analysis
"""

import argparse
import os
import sys
from pathlib import Path

# Configure headless Agg backend for CLI execution prior to importing plotting/pyplot
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
import matplotlib
matplotlib.use("Agg")

# Ensure project root is in sys.path
script_dir = Path(__file__).resolve().parent
project_root = script_dir.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.audio.analysis import (
    load_and_validate_diagnostics,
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


def main():
    parser = argparse.ArgumentParser(
        description="Run Stage 3.2 Exploratory Audio Diagnostic Analysis"
    )
    parser.add_argument(
        "--input-csv",
        type=str,
        default=None,
        help="Path to audio_diagnostics_baseline_full.csv"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Path to output directory for analysis artifacts"
    )
    parser.add_argument(
        "--expected-rows",
        type=int,
        default=10031,
        help="Expected total row count in baseline diagnostic CSV (default: 10031)"
    )
    parser.add_argument(
        "--allow-subset",
        action="store_true",
        help="Allow fewer rows than expected (for testing/pilot datasets)"
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=25,
        help="Number of clips to select for each exploratory anomaly dimension (default: 25)"
    )
    args = parser.parse_args()

    # Determine default paths
    colab_input = Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics/audio_diagnostics_baseline_full.csv")
    colab_output = Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_analysis")

    local_input = project_root / "outputs" / "audio_diagnostics" / "audio_diagnostics_baseline_full.csv"
    local_output = project_root / "outputs" / "audio_analysis"

    if args.input_csv:
        input_csv_path = Path(args.input_csv)
    elif colab_input.exists():
        input_csv_path = colab_input
    elif local_input.exists():
        input_csv_path = local_input
    else:
        # Check if local pilot exists and mention it explicitly
        pilot_path = project_root / "outputs" / "audio_diagnostics" / "audio_diagnostics_pilot_test.csv"
        raise FileNotFoundError(
            f"Baseline full diagnostic CSV not found at '{colab_input}' or '{local_input}'.\n"
            "Silent substitution is strictly prohibited by project protocol.\n"
            f"If testing locally on pilot data, explicitly pass '--input-csv {pilot_path} --allow-subset'."
        )

    if args.output_dir:
        output_dir = Path(args.output_dir)
    elif Path("/content/drive/MyDrive/Rime_Track1_Part1/Maithili").exists():
        output_dir = colab_output
    else:
        output_dir = local_output

    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("Stage 3.2: Exploratory Audio Diagnostic Analysis")
    print(f"Input CSV:  {input_csv_path}")
    print(f"Output Dir: {output_dir}")
    print(f"Expected Rows: {args.expected_rows} (Strict: {not args.allow_subset})")
    print("=" * 70)

    # 1. Load and validate
    df, validation_summary = load_and_validate_diagnostics(
        input_csv_path,
        expected_rows=args.expected_rows if not args.allow_subset else None,
        strict_row_count=not args.allow_subset,
        require_all_ok=not args.allow_subset
    )
    if args.allow_subset and (df["status"] != "ok").any():
        non_ok_count = (df["status"] != "ok").sum()
        print(f"Notice: Subset mode filtered {non_ok_count} non-ok records ({len(df) - non_ok_count} records with status 'ok' retained).")
        df = df[df["status"] == "ok"].copy()
    print(f"PASS: Dataset validated ({len(df):,} valid rows analyzed)")

    # 2. Compute summary statistics
    print("\nComputing numerical summary statistics...")
    stats_df = compute_summary_statistics(df)
    stats_csv_path = output_dir / "summary_statistics.csv"
    stats_df.to_csv(stats_csv_path, index=False)
    print(f"Saved summary statistics: {stats_csv_path}")

    # 3. Compute correlation matrix & redundancy
    print("\nComputing Pearson correlation matrix...")
    corr_df = compute_correlation_matrix(df)
    corr_csv_path = output_dir / "feature_correlations.csv"
    corr_df.to_csv(corr_csv_path)
    print(f"Saved correlation matrix: {corr_csv_path}")

    redundant_pairs = identify_redundant_correlations(corr_df, threshold=0.85)
    print(f"Found {len(redundant_pairs)} highly collinear feature pairs (|r| >= 0.85):")
    for p in redundant_pairs[:5]:
        print(f"  - {p['feature_1']} vs {p['feature_2']}: r = {p['pearson_r']:+.4f}")

    # 4. Rank exploratory anomalies
    print(f"\nRanking observational anomalies (top {args.top_n} per dimension)...")
    anomalies, review_df = rank_exploratory_anomalies(df, top_n=args.top_n)
    review_csv_path = output_dir / "ranked_exploratory_review.csv"
    review_df.to_csv(review_csv_path, index=False)
    print(f"Saved ranked exploratory review table ({len(review_df)} unique clips): {review_csv_path}")

    # 5. Visualizations
    import matplotlib.pyplot as plt
    print("\nGenerating diagnostic visualizations...")
    dist_fig_path = output_dir / "distribution_overview.png"
    fig_dist = plot_distribution_overview(df, output_path=dist_fig_path)
    plt.close(fig_dist)
    print(f"Saved distribution grid: {dist_fig_path}")

    heatmap_fig_path = output_dir / "correlation_heatmap.png"
    fig_heat = plot_correlation_heatmap(corr_df, output_path=heatmap_fig_path)
    plt.close(fig_heat)
    print(f"Saved correlation heatmap: {heatmap_fig_path}")

    scatter_fig_path = output_dir / "feature_scatter_plots.png"
    fig_scatter = plot_feature_scatter_plots(df, output_path=scatter_fig_path)
    plt.close(fig_scatter)
    print(f"Saved feature scatter plots: {scatter_fig_path}")

    # 6. Generate Markdown Report
    print("\nSynthesizing Markdown analysis report...")
    report_content = generate_markdown_report(
        validation_summary=validation_summary,
        stats_df=stats_df,
        redundant_pairs=redundant_pairs,
        consolidated_review_df=review_df,
        total_anomalies_count=len(review_df)
    )
    report_md_path = output_dir / "audio_diagnostic_analysis_report.md"
    with open(report_md_path, "w", encoding="utf-8") as f:
        f.write(report_content)
    print(f"Saved Markdown analysis report: {report_md_path}")

    print("\n" + "=" * 70)
    print("Stage 3.2 Exploratory Analysis Completed Successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
