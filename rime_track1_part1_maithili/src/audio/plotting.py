"""
Plotting and Visualization Utilities for Exploratory Audio Analysis
Stage 3.2 | Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0

Generates high-resolution diagnostic distribution figures, correlation heatmaps,
and bivariate acoustic relationship charts with standard axes, units, and labels.
"""

import os
from pathlib import Path
from typing import Optional
import numpy as np
import pandas as pd

# Ensure safe matplotlib cache directory
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
import matplotlib.pyplot as plt
import seaborn as sns


def plot_distribution_overview(
    df: pd.DataFrame,
    output_path: Optional[Path] = None,
    dpi: int = 200
) -> plt.Figure:
    """
    Plots a 3x3 multi-panel distribution grid (histogram + KDE) covering
    duration, signal levels, silence/temporal structure, and spectral features.
    """
    sns.set_theme(style="whitegrid", palette="muted")
    fig, axes = plt.subplots(3, 3, figsize=(18, 14))
    axes = axes.flatten()

    features_to_plot = [
        ("duration_sec", "Duration (seconds)", "Blues_d"),
        ("rms_dbfs", "RMS Energy (dBFS)", "Greens_d"),
        ("peak_amplitude_dbfs", "Peak Amplitude (dBFS)", "YlOrBr_d"),
        ("silence_fraction", "Silence Fraction [0, 1]", "Purples_d"),
        ("speech_frame_ratio", "Speech Frame Ratio [0, 1]", "Reds_d"),
        ("energy_spread_proxy_db", "Energy Spread Proxy (p90 - p10 dBFS)", "mako"),
        ("spectral_centroid_hz_mean", "Spectral Centroid Mean (Hz)", "crest"),
        ("spectral_rolloff_hz_mean", "Spectral Rolloff Mean (Hz)", "viridis"),
        ("spectral_flatness_mean", "Spectral Flatness Mean (Wiener Entropy)", "flare"),
    ]

    for idx, (col, label, pal) in enumerate(features_to_plot):
        ax = axes[idx]
        if col in df.columns:
            series = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(series) > 0:
                sns.histplot(
                    series,
                    kde=True,
                    ax=ax,
                    color=sns.color_palette(pal)[-2] if isinstance(pal, str) and not pal.startswith("v") else "steelblue",
                    bins=40,
                    alpha=0.6,
                    edgecolor="white"
                )
                mean_val = series.mean()
                median_val = series.median()
                ax.axvline(mean_val, color="red", linestyle="--", linewidth=1.5, label=f"Mean: {mean_val:.2f}")
                ax.axvline(median_val, color="black", linestyle=":", linewidth=1.5, label=f"Median: {median_val:.2f}")
                ax.set_title(label, fontsize=12, fontweight="bold")
                ax.set_xlabel(label, fontsize=10)
                ax.set_ylabel("Clip Count", fontsize=10)
                ax.legend(loc="upper right", fontsize=8)
        else:
            ax.set_visible(False)

    fig.suptitle(
        "Acoustic Diagnostic Distributions — Maithili Baseline Dataset (10,031 clips)",
        fontsize=16,
        fontweight="bold",
        y=0.99
    )
    plt.tight_layout()

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=dpi, bbox_inches="tight")

    return fig


def plot_correlation_heatmap(
    corr_df: pd.DataFrame,
    output_path: Optional[Path] = None,
    dpi: int = 200
) -> plt.Figure:
    """
    Renders a Pearson correlation heatmap across numerical acoustic features.
    """
    sns.set_theme(style="white", palette="muted")
    fig, ax = plt.subplots(figsize=(16, 13))

    mask = np.triu(np.ones_like(corr_df, dtype=bool))
    cmap = sns.diverging_palette(230, 20, as_cmap=True)

    sns.heatmap(
        corr_df,
        mask=mask,
        cmap=cmap,
        vmax=1.0,
        vmin=-1.0,
        center=0,
        square=True,
        linewidths=0.5,
        cbar_kws={"shrink": 0.75, "label": "Pearson Correlation Coefficient (r)"},
        ax=ax,
        fmt=".2f"
    )

    ax.set_title(
        "Correlation Matrix of Deterministic Audio Diagnostics",
        fontsize=16,
        fontweight="bold",
        pad=15
    )
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=dpi, bbox_inches="tight")

    return fig


def plot_feature_scatter_plots(
    df: pd.DataFrame,
    output_path: Optional[Path] = None,
    dpi: int = 200
) -> plt.Figure:
    """
    Generates a 2x2 multi-panel bivariate scatter plot illustrating
    key relationships:
    1. Duration (s) vs Silence Fraction
    2. RMS (dBFS) vs Peak Amplitude (dBFS)
    3. Speech Frame Ratio vs Silence Fraction
    4. Energy Spread Proxy (dB) vs Spectral Flatness
    """
    sns.set_theme(style="whitegrid", palette="muted")
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))

    pairs = [
        (
            "duration_sec", "silence_fraction",
            "Duration (s) vs Silence Fraction",
            "Duration (s)", "Silence Fraction [0, 1]",
            axes[0, 0]
        ),
        (
            "rms_dbfs", "peak_amplitude_dbfs",
            "RMS Energy vs Peak Amplitude",
            "RMS Energy (dBFS)", "Peak Amplitude (dBFS)",
            axes[0, 1]
        ),
        (
            "silence_fraction", "speech_frame_ratio",
            "Silence Fraction vs Speech Frame Ratio",
            "Silence Fraction [0, 1]", "Speech Frame Ratio [0, 1]",
            axes[1, 0]
        ),
        (
            "energy_spread_proxy_db", "spectral_flatness_mean",
            "Energy Spread Proxy vs Spectral Flatness",
            "Energy Spread Proxy (p90 - p10 dBFS)", "Spectral Flatness Mean",
            axes[1, 1]
        ),
    ]

    for x_col, y_col, title, x_label, y_label, ax in pairs:
        if x_col in df.columns and y_col in df.columns:
            sub = df[[x_col, y_col]].dropna()
            sns.scatterplot(
                data=sub,
                x=x_col,
                y=y_col,
                ax=ax,
                alpha=0.25,
                color="navy",
                s=20,
                edgecolor="none"
            )
            ax.set_title(title, fontsize=12, fontweight="bold")
            ax.set_xlabel(x_label, fontsize=10)
            ax.set_ylabel(y_label, fontsize=10)

    fig.suptitle(
        "Bivariate Relationships Across Diagnostic Acoustic Metrics",
        fontsize=16,
        fontweight="bold",
        y=0.99
    )
    plt.tight_layout()

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=dpi, bbox_inches="tight")

    return fig
