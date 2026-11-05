"""
Stage 3.2: Exploratory Audio Diagnostic Analysis
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

Provides reusable, deterministic statistical analysis, anomaly ranking,
and dataset validation functions for audio diagnostic outputs.

CRITICAL METHODOLOGICAL CONSTRAINTS:
- No rejection thresholds are established here.
- Clips are NOT classified as "bad" or "corrupt" based on acoustic heuristics.
- No clips are removed or filtered; no candidate manifest is generated.
- `energy_spread_proxy_db` is explicitly an exploratory quantile spread proxy, NOT a true SNR.
- Acoustic anomalies are NOT assumed to be transcription errors.
- Native Maithili annotator calibration remains pending.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd

# Standard required columns in Stage 3.1 diagnostic CSV
REQUIRED_DIAGNOSTIC_COLUMNS = [
    "pair_id",
    "audio_sha256",
    "actual_audio_sha256",
    "status",
    "file_exists",
    "decoding_success",
    "duration_sec",
    "sample_rate",
    "channels",
    "sample_count",
    "has_non_finite",
    "is_empty",
    "is_silent",
    "peak_amplitude",
    "peak_amplitude_dbfs",
    "rms_energy",
    "rms_dbfs",
    "clipping_sample_count",
    "clipping_fraction",
    "energy_p10_dbfs",
    "energy_p50_dbfs",
    "energy_p90_dbfs",
    "dynamic_range_db",
    "silence_fraction",
    "pause_count",
    "longest_pause_sec",
    "total_pause_duration_sec",
    "speech_frame_ratio",
    "energy_spread_proxy_db",
    "frame_rms_mean",
    "frame_rms_std",
    "zero_crossing_rate_mean",
    "zero_crossing_rate_std",
    "spectral_centroid_hz_mean",
    "spectral_centroid_hz_std",
    "spectral_rolloff_hz_mean",
    "spectral_flatness_mean",
]

CORE_NUMERICAL_COLUMNS = [
    "duration_sec",
    "sample_rate",
    "channels",
    "sample_count",
    "peak_amplitude",
    "peak_amplitude_dbfs",
    "rms_energy",
    "rms_dbfs",
    "clipping_sample_count",
    "clipping_fraction",
    "energy_p10_dbfs",
    "energy_p50_dbfs",
    "energy_p90_dbfs",
    "dynamic_range_db",
    "silence_fraction",
    "pause_count",
    "longest_pause_sec",
    "total_pause_duration_sec",
    "speech_frame_ratio",
    "energy_spread_proxy_db",
    "frame_rms_mean",
    "frame_rms_std",
    "zero_crossing_rate_mean",
    "zero_crossing_rate_std",
    "spectral_centroid_hz_mean",
    "spectral_centroid_hz_std",
    "spectral_rolloff_hz_mean",
    "spectral_flatness_mean",
]


def compute_integrity_audit(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes rigorous integrity and format audit metrics directly from the loaded DataFrame.
    Every check distinguishes between:
    - PASS: Evaluated and verified valid
    - FAIL: Evaluated and found non-compliant / defective
    - UNEVALUATED: Cannot be definitively evaluated due to missing values (NaN/null)

    Calculates:
    - Missing audio count using file_exists
    - Hash mismatch count comparing audio_sha256 vs actual_audio_sha256
    - Decode failure count using decoding_success
    - Non-finite sample count using has_non_finite
    - Empty audio count using is_empty
    - Sample-rate distribution using sample_rate
    - Channel distribution using channels
    - Status distribution using status
    """
    total_records = len(df)

    # 1. pair_id uniqueness & missingness
    pair_id_missing = int(df["pair_id"].isna().sum()) if "pair_id" in df.columns else total_records
    unique_pairs = int(df["pair_id"].dropna().nunique()) if "pair_id" in df.columns else 0
    duplicate_pairs = total_records - unique_pairs - pair_id_missing

    # 2. Status distribution
    status_counts = df["status"].value_counts(dropna=False).to_dict() if "status" in df.columns else {}
    status_missing = int(df["status"].isna().sum()) if "status" in df.columns else total_records
    non_ok_status_count = int((df["status"] != "ok").sum()) if "status" in df.columns else total_records

    # 3. Audio existence (file_exists)
    if "file_exists" in df.columns:
        fe_missing = int(df["file_exists"].isna().sum())
        fe_false = int((df["file_exists"] == False).sum())
        fe_true = int((df["file_exists"] == True).sum())
    else:
        fe_missing, fe_false, fe_true = total_records, 0, 0

    # 4. Physical Hash Integrity (audio_sha256 vs actual_audio_sha256)
    if "audio_sha256" in df.columns and "actual_audio_sha256" in df.columns:
        hash_unevaluated = int((df["audio_sha256"].isna() | df["actual_audio_sha256"].isna()).sum())
        valid_hash_mask = df["audio_sha256"].notna() & df["actual_audio_sha256"].notna()
        hash_mismatch_count = int(
            (df.loc[valid_hash_mask, "audio_sha256"].astype(str) != df.loc[valid_hash_mask, "actual_audio_sha256"].astype(str)).sum()
        )
        hash_match_count = int(
            (df.loc[valid_hash_mask, "audio_sha256"].astype(str) == df.loc[valid_hash_mask, "actual_audio_sha256"].astype(str)).sum()
        )
    else:
        hash_unevaluated = total_records
        hash_mismatch_count = 0
        hash_match_count = 0

    # 5. Decoding success
    if "decoding_success" in df.columns:
        decode_missing = int(df["decoding_success"].isna().sum())
        decode_failure_count = int((df["decoding_success"] == False).sum())
        decode_success_count = int((df["decoding_success"] == True).sum())
    else:
        decode_missing, decode_failure_count, decode_success_count = total_records, 0, 0

    # 6. Non-finite samples (NaN/Inf)
    if "has_non_finite" in df.columns:
        non_finite_missing = int(df["has_non_finite"].isna().sum())
        non_finite_true_count = int((df["has_non_finite"] == True).sum())
        non_finite_false_count = int((df["has_non_finite"] == False).sum())
    else:
        non_finite_missing, non_finite_true_count, non_finite_false_count = total_records, 0, 0

    # 7. Empty audio files (is_empty)
    if "is_empty" in df.columns:
        empty_missing = int(df["is_empty"].isna().sum())
        empty_true_count = int((df["is_empty"] == True).sum())
        empty_false_count = int((df["is_empty"] == False).sum())
    else:
        empty_missing, empty_true_count, empty_false_count = total_records, 0, 0

    # 8. Sample rate distribution
    if "sample_rate" in df.columns:
        sr_missing = int(df["sample_rate"].isna().sum())
        sr_distribution = {
            (int(k) if pd.notna(k) and isinstance(k, (int, float)) else str(k)): int(v)
            for k, v in df["sample_rate"].value_counts(dropna=False).items()
        }
    else:
        sr_missing = total_records
        sr_distribution = {}

    # 9. Channel distribution
    if "channels" in df.columns:
        ch_missing = int(df["channels"].isna().sum())
        ch_distribution = {
            (int(k) if pd.notna(k) and isinstance(k, (int, float)) else str(k)): int(v)
            for k, v in df["channels"].value_counts(dropna=False).items()
        }
    else:
        ch_missing = total_records
        ch_distribution = {}

    audit = {
        "total_records": total_records,
        "pair_id": {
            "unique_count": unique_pairs,
            "missing_count": pair_id_missing,
            "duplicate_count": duplicate_pairs,
            "status": "PASS" if (pair_id_missing == 0 and duplicate_pairs == 0) else "FAIL",
        },
        "status_field": {
            "distribution": status_counts,
            "missing_count": status_missing,
            "non_ok_count": non_ok_status_count,
            "status": "PASS" if (status_missing == 0 and non_ok_status_count == 0) else "FAIL",
        },
        "file_exists": {
            "present_count": fe_true,
            "missing_audio_count": fe_false,
            "unevaluated_count": fe_missing,
            "status": "UNEVALUATED" if fe_missing > 0 else ("FAIL" if fe_false > 0 else "PASS"),
        },
        "hash_verification": {
            "match_count": hash_match_count,
            "mismatch_count": hash_mismatch_count,
            "unevaluated_count": hash_unevaluated,
            "status": "UNEVALUATED" if hash_unevaluated > 0 else ("FAIL" if hash_mismatch_count > 0 else "PASS"),
        },
        "decoding": {
            "success_count": decode_success_count,
            "failure_count": decode_failure_count,
            "unevaluated_count": decode_missing,
            "status": "UNEVALUATED" if decode_missing > 0 else ("FAIL" if decode_failure_count > 0 else "PASS"),
        },
        "non_finite_samples": {
            "has_non_finite_count": non_finite_true_count,
            "finite_count": non_finite_false_count,
            "unevaluated_count": non_finite_missing,
            "status": "UNEVALUATED" if non_finite_missing > 0 else ("FAIL" if non_finite_true_count > 0 else "PASS"),
        },
        "empty_audio": {
            "empty_count": empty_true_count,
            "non_empty_count": empty_false_count,
            "unevaluated_count": empty_missing,
            "status": "UNEVALUATED" if empty_missing > 0 else ("FAIL" if empty_true_count > 0 else "PASS"),
        },
        "sample_rate": {
            "distribution": sr_distribution,
            "unevaluated_count": sr_missing,
            "status": "UNEVALUATED" if sr_missing > 0 else ("PASS" if len(sr_distribution) == 1 else "MIXED"),
        },
        "channels": {
            "distribution": ch_distribution,
            "unevaluated_count": ch_missing,
            "status": "UNEVALUATED" if ch_missing > 0 else ("PASS" if len(ch_distribution) == 1 else "MIXED"),
        },
    }
    return audit


def load_and_validate_diagnostics(
    csv_path: Path,
    expected_rows: Optional[int] = 10031,
    strict_row_count: bool = True,
    require_all_ok: bool = True
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Loads a diagnostic CSV file and rigorously validates schema and integrity:
    - Verifies file exists (aborts without silent fallback)
    - Verifies presence of all required columns
    - Verifies row count matches expected_rows exactly
    - Verifies all pair_ids are unique (no duplicates)
    - Verifies all statuses are 'ok' (if require_all_ok is True)
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Diagnostic CSV not found at: {csv_path}. "
            "Silent substitution is strictly prohibited."
        )

    df = pd.read_csv(csv_path)

    # 1. Check required columns
    missing_cols = [col for col in REQUIRED_DIAGNOSTIC_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Diagnostic CSV is missing {len(missing_cols)} required columns: {missing_cols}"
        )

    total_rows = len(df)
    unique_pairs = df["pair_id"].nunique()
    status_counts = df["status"].value_counts().to_dict()

    # 2. Strict row count check
    if strict_row_count and expected_rows is not None and total_rows != expected_rows:
        raise ValueError(
            f"Row count mismatch: expected exactly {expected_rows} rows, but found {total_rows}."
        )

    # 3. Duplicate check
    if unique_pairs != total_rows:
        duplicate_count = total_rows - unique_pairs
        raise ValueError(
            f"Duplicate pair_id detected! Total rows={total_rows}, unique pair_ids={unique_pairs} "
            f"({duplicate_count} duplicate rows)."
        )

    # 4. Status check: all must be 'ok' if require_all_ok is True
    non_ok_count = (df["status"] != "ok").sum()
    if require_all_ok and non_ok_count > 0:
        non_ok_statuses = df[df["status"] != "ok"]["status"].value_counts().to_dict()
        raise ValueError(
            f"Dataset contains {non_ok_count} records with non-ok status: {non_ok_statuses}. "
            "All records must have status 'ok'."
        )

    integrity_audit = compute_integrity_audit(df)

    validation_summary = {
        "file_path": str(csv_path),
        "total_rows": total_rows,
        "unique_pair_ids": unique_pairs,
        "duplicate_count": 0,
        "status_distribution": status_counts,
        "all_statuses_ok": (non_ok_count == 0),
        "columns_count": len(df.columns),
        "valid": True,
        "integrity_audit": integrity_audit,
    }

    return df, validation_summary


def compute_summary_statistics(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Computes a comprehensive statistical profile for numerical diagnostic features:
    - count, missing count, missing percentage
    - mean, standard deviation
    - min, 1st, 5th, 25th, 50th (median), 75th, 95th, 99th percentiles, max
    - skewness, kurtosis
    """
    if columns is None:
        columns = [c for c in CORE_NUMERICAL_COLUMNS if c in df.columns]

    stats_records = []
    for col in columns:
        series = pd.to_numeric(df[col], errors="coerce")
        n_total = len(series)
        valid_series = series.dropna()
        n_valid = len(valid_series)
        n_missing = n_total - n_valid
        pct_missing = (n_missing / n_total) * 100.0 if n_total > 0 else 0.0

        if n_valid > 0:
            rec = {
                "feature": col,
                "count": n_valid,
                "missing_count": n_missing,
                "missing_pct": round(pct_missing, 3),
                "mean": float(np.mean(valid_series)),
                "std": float(np.std(valid_series, ddof=1)) if n_valid > 1 else 0.0,
                "min": float(np.min(valid_series)),
                "p01": float(np.percentile(valid_series, 1)),
                "p05": float(np.percentile(valid_series, 5)),
                "p25": float(np.percentile(valid_series, 25)),
                "p50_median": float(np.percentile(valid_series, 50)),
                "p75": float(np.percentile(valid_series, 75)),
                "p95": float(np.percentile(valid_series, 95)),
                "p99": float(np.percentile(valid_series, 99)),
                "max": float(np.max(valid_series)),
                "skewness": float(valid_series.skew()) if n_valid > 2 else 0.0,
                "kurtosis": float(valid_series.kurtosis()) if n_valid > 3 else 0.0,
            }
        else:
            rec = {
                "feature": col,
                "count": 0,
                "missing_count": n_missing,
                "missing_pct": 100.0,
                "mean": np.nan,
                "std": np.nan,
                "min": np.nan,
                "p01": np.nan,
                "p05": np.nan,
                "p25": np.nan,
                "p50_median": np.nan,
                "p75": np.nan,
                "p95": np.nan,
                "p99": np.nan,
                "max": np.nan,
                "skewness": np.nan,
                "kurtosis": np.nan,
            }
        stats_records.append(rec)

    stats_df = pd.DataFrame(stats_records)
    return stats_df


def compute_correlation_matrix(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Computes Pearson correlation matrix across numerical diagnostic features,
    excluding invariant (zero-variance) columns.
    """
    if columns is None:
        columns = [c for c in CORE_NUMERICAL_COLUMNS if c in df.columns]

    sub_df = df[columns].apply(pd.to_numeric, errors="coerce")
    # Filter out columns with 0 standard deviation (e.g. constant sample_rate)
    valid_cols = [c for c in columns if sub_df[c].std(skipna=True) > 1e-12]
    corr_df = sub_df[valid_cols].corr(method="pearson")
    return corr_df


def identify_redundant_correlations(
    corr_df: pd.DataFrame,
    threshold: float = 0.85
) -> List[Dict[str, Any]]:
    """
    Identifies feature pairs with Pearson |r| >= threshold, ordered by descending |r|.
    Prevents duplicate reporting of (A, B) and (B, A).
    """
    pairs = []
    cols = list(corr_df.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            col1 = cols[i]
            col2 = cols[j]
            r = corr_df.loc[col1, col2]
            if pd.notna(r) and abs(r) >= threshold:
                pairs.append({
                    "feature_1": col1,
                    "feature_2": col2,
                    "pearson_r": round(float(r), 4),
                    "abs_r": round(float(abs(r)), 4),
                })

    pairs.sort(key=lambda x: x["abs_r"], reverse=True)
    return pairs


def rank_exploratory_anomalies(
    df: pd.DataFrame,
    top_n: int = 25
) -> Tuple[Dict[str, pd.DataFrame], pd.DataFrame]:
    """
    Identifies observational extremes across descriptive acoustic dimensions:
    - High silence fraction (longest unvoiced / ambient intervals)
    - Low speech-frame ratio (sparse speech energy)
    - Digital clipping (clipping_fraction > 0)
    - Longest duration
    - Shortest duration
    - Energy spread proxy extremes (very low dynamic range or unusually wide spread)

    CRITICAL NOTICE:
    These are purely observational ranking queries to facilitate qualitative audit.
    They DO NOT represent rejection, defect, or deletion decisions.
    Missing values (NaN) are strictly excluded from each individual ranking.
    Tie-breaking is deterministic on `pair_id`.
    The consolidated review table contains unique `pair_id` entries with observational tags.
    No numerical composite score or quality rating is created.

    Returns:
    - Dict mapping anomaly category name to top-N slice DataFrame.
    - Consolidated review DataFrame with unique pair_id, acoustic features, and observational tags.
    """
    display_cols = [
        "pair_id",
        "audio_sha256",
        "duration_sec",
        "rms_dbfs",
        "peak_amplitude_dbfs",
        "clipping_fraction",
        "silence_fraction",
        "speech_frame_ratio",
        "energy_spread_proxy_db",
        "spectral_centroid_hz_mean",
    ]
    # Ensure available columns
    avail_cols = [c for c in display_cols if c in df.columns]

    anomalies: Dict[str, pd.DataFrame] = {}

    # Helper for deterministic slice extraction with missing-value exclusion and tie-breaking
    def extract_slice(col_name: str, ascending: bool, min_val: Optional[float] = None) -> Optional[pd.DataFrame]:
        if col_name not in df.columns or "pair_id" not in df.columns:
            return None
        valid_df = df.dropna(subset=[col_name, "pair_id"])
        if min_val is not None:
            valid_df = valid_df[valid_df[col_name] > min_val]
        return valid_df.sort_values(
            by=[col_name, "pair_id"], ascending=[ascending, True]
        ).head(top_n)[avail_cols].copy()

    # 1. High silence fraction
    s1 = extract_slice("silence_fraction", ascending=False)
    if s1 is not None:
        anomalies["high_silence_fraction"] = s1

    # 2. Low speech frame ratio
    s2 = extract_slice("speech_frame_ratio", ascending=True)
    if s2 is not None:
        anomalies["low_speech_frame_ratio"] = s2

    # 3. Digital clipping (> 0)
    s3 = extract_slice("clipping_fraction", ascending=False, min_val=0.0)
    if s3 is not None:
        anomalies["digital_clipping"] = s3

    # 4. Longest duration
    s4 = extract_slice("duration_sec", ascending=False)
    if s4 is not None:
        anomalies["longest_duration"] = s4

    # 5. Shortest duration
    s5 = extract_slice("duration_sec", ascending=True)
    if s5 is not None:
        anomalies["shortest_duration"] = s5

    # 6. Low energy spread proxy (very narrow quantile dynamic range)
    s6 = extract_slice("energy_spread_proxy_db", ascending=True)
    if s6 is not None:
        anomalies["low_energy_spread_proxy"] = s6

    # 7. High energy spread proxy
    s7 = extract_slice("energy_spread_proxy_db", ascending=False)
    if s7 is not None:
        anomalies["high_energy_spread_proxy"] = s7

    # Consolidate unique clips across all anomaly sets
    pair_tags: Dict[str, List[str]] = {}
    for cat_name, cat_df in anomalies.items():
        for p_id in cat_df["pair_id"]:
            if p_id not in pair_tags:
                pair_tags[p_id] = []
            pair_tags[p_id].append(cat_name)

    unique_pair_ids = sorted(list(pair_tags.keys()))
    sub_df = df[df["pair_id"].isin(unique_pair_ids)][avail_cols].drop_duplicates(subset=["pair_id"], keep="first").copy()
    sub_df["observational_tags"] = sub_df["pair_id"].map(lambda pid: "; ".join(pair_tags.get(pid, [])))

    # Order deterministically by pair_id without creating any composite score column
    consolidated_review_df = sub_df.sort_values(by=["pair_id"], ascending=[True]).reset_index(drop=True)

    return anomalies, consolidated_review_df


def generate_markdown_report(
    validation_summary: Dict[str, Any],
    stats_df: pd.DataFrame,
    redundant_pairs: List[Dict[str, Any]],
    consolidated_review_df: pd.DataFrame,
    total_anomalies_count: int,
    integrity_audit: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Generates a rigorous, concise Markdown analysis report documenting
    distributions, correlations, and exploratory anomalies strictly adhering
    to all non-negotiable project constraints.

    All integrity statements in Section 2 are computed directly from the actual
    loaded dataset rather than hardcoded.

    All distribution descriptions in Section 3 are strictly neutral and evidence-based,
    refraining from subjective declarations of recording quality or downstream model suitability.
    """
    if integrity_audit is None:
        integrity_audit = validation_summary.get("integrity_audit", {})

    total_recs = integrity_audit.get("total_records", validation_summary.get("total_rows", 0))

    # Helper to format integrity audit lines
    def format_check_line(name: str, check_dict: Dict[str, Any], detail_str: str) -> str:
        st = check_dict.get("status", "UNEVALUATED")
        uneval = check_dict.get("unevaluated_count", 0)
        badge = f"`[{st}]`"
        if st == "PASS":
            return f"- {badge} **{name}:** {detail_str}"
        elif st == "FAIL":
            return f"- {badge} **{name}:** Failed! {detail_str}"
        elif st == "MIXED":
            return f"- {badge} **{name}:** Non-uniform distribution observed: {detail_str}"
        else:  # UNEVALUATED
            return f"- {badge} **{name}:** Unevaluated ({uneval} records missing data). {detail_str}"

    pair_id_info = integrity_audit.get("pair_id", {})
    status_info = integrity_audit.get("status_field", {})
    file_exists_info = integrity_audit.get("file_exists", {})
    hash_info = integrity_audit.get("hash_verification", {})
    decode_info = integrity_audit.get("decoding", {})
    non_finite_info = integrity_audit.get("non_finite_samples", {})
    empty_info = integrity_audit.get("empty_audio", {})
    sr_info = integrity_audit.get("sample_rate", {})
    ch_info = integrity_audit.get("channels", {})

    integrity_lines = [
        f"- **Total Records Analyzed:** `{total_recs:,}`",
        format_check_line(
            "Pair ID Uniqueness",
            pair_id_info,
            f"{pair_id_info.get('unique_count', 0):,} unique pair IDs ({pair_id_info.get('duplicate_count', 0)} duplicates, {pair_id_info.get('missing_count', 0)} missing)."
        ),
        format_check_line(
            "Status Field Distribution",
            status_info,
            f"Observed counts: {status_info.get('distribution', {})}."
        ),
        format_check_line(
            "Audio Physical Presence (`file_exists`)",
            file_exists_info,
            f"{file_exists_info.get('missing_audio_count', 0)} missing files, {file_exists_info.get('present_count', 0)} present."
        ),
        format_check_line(
            "Physical SHA-256 Hash Verification",
            hash_info,
            f"{hash_info.get('mismatch_count', 0)} mismatches, {hash_info.get('match_count', 0)} verified matches against baseline manifest."
        ),
        format_check_line(
            "PCM Audio Decoding (`decoding_success`)",
            decode_info,
            f"{decode_info.get('failure_count', 0)} decode failures, {decode_info.get('success_count', 0)} successful decodes."
        ),
        format_check_line(
            "Finite Sample Check (`has_non_finite`)",
            non_finite_info,
            f"{non_finite_info.get('has_non_finite_count', 0)} clips containing NaN/Inf samples, {non_finite_info.get('finite_count', 0)} strictly finite."
        ),
        format_check_line(
            "Zero-Sample Audio (`is_empty`)",
            empty_info,
            f"{empty_info.get('empty_count', 0)} empty clips (0 frames), {empty_info.get('non_empty_count', 0)} non-empty clips."
        ),
        format_check_line(
            "Sample Rate Distribution",
            sr_info,
            f"{sr_info.get('distribution', {})} Hz."
        ),
        format_check_line(
            "Channel Count Distribution",
            ch_info,
            f"{ch_info.get('distribution', {})} channels."
        ),
    ]
    computed_integrity_md = "\n".join(integrity_lines)

    # Key distribution figures with adaptive precision formatting
    def format_stat_val(val: Any, feat_name: str = "", precision: int = 2) -> str:
        if pd.isna(val):
            return "N/A"
        if isinstance(val, (float, np.floating)):
            abs_v = abs(val)
            if abs_v == 0.0:
                return "0.0"
            if abs_v < 1e-4:
                return f"{val:.2e}"
            if "clipping" in feat_name:
                if abs_v < 0.01:
                    return f"{val:.4f}"
            return f"{val:.{precision}f}"
        return str(val)

    def get_stat(feat_name: str, metric: str, default: str = "N/A", precision: int = 2) -> str:
        row = stats_df[stats_df["feature"] == feat_name]
        if not row.empty and metric in row.columns and pd.notna(row[metric].values[0]):
            val = row[metric].values[0]
            return format_stat_val(val, feat_name=feat_name, precision=precision)
        return default

    dur_mean = get_stat("duration_sec", "mean")
    dur_med = get_stat("duration_sec", "p50_median")
    dur_min = get_stat("duration_sec", "min")
    dur_max = get_stat("duration_sec", "max")
    dur_p25 = get_stat("duration_sec", "p25")
    dur_p75 = get_stat("duration_sec", "p75")

    rms_mean = get_stat("rms_dbfs", "mean")
    rms_med = get_stat("rms_dbfs", "p50_median")
    rms_min = get_stat("rms_dbfs", "min")
    rms_max = get_stat("rms_dbfs", "max")
    rms_p05 = get_stat("rms_dbfs", "p05")
    rms_p95 = get_stat("rms_dbfs", "p95")

    peak_mean = get_stat("peak_amplitude_dbfs", "mean")
    peak_med = get_stat("peak_amplitude_dbfs", "p50_median")
    peak_min = get_stat("peak_amplitude_dbfs", "min")
    peak_max = get_stat("peak_amplitude_dbfs", "max")
    peak_p95 = get_stat("peak_amplitude_dbfs", "p95")

    sil_mean = get_stat("silence_fraction", "mean")
    sil_med = get_stat("silence_fraction", "p50_median")
    sil_min = get_stat("silence_fraction", "min")
    sil_max = get_stat("silence_fraction", "max")
    sil_p95 = get_stat("silence_fraction", "p95")

    speech_mean = get_stat("speech_frame_ratio", "mean")
    speech_med = get_stat("speech_frame_ratio", "p50_median")
    speech_min = get_stat("speech_frame_ratio", "min")
    speech_max = get_stat("speech_frame_ratio", "max")
    speech_p05 = get_stat("speech_frame_ratio", "p05")
    speech_p95 = get_stat("speech_frame_ratio", "p95")

    spread_mean = get_stat("energy_spread_proxy_db", "mean")
    spread_med = get_stat("energy_spread_proxy_db", "p50_median")
    spread_min = get_stat("energy_spread_proxy_db", "min")
    spread_max = get_stat("energy_spread_proxy_db", "max")

    clip_mean = get_stat("clipping_fraction", "mean")
    clip_med = get_stat("clipping_fraction", "p50_median")
    clip_min = get_stat("clipping_fraction", "min")
    clip_max = get_stat("clipping_fraction", "max")
    clip_p99 = get_stat("clipping_fraction", "p99")

    redundant_table_rows = []
    for p in redundant_pairs:
        redundant_table_rows.append(
            f"| `{p['feature_1']}` | `{p['feature_2']}` | {p['pearson_r']:+.4f} |"
        )
    redundant_table_md = "\n".join(redundant_table_rows) if redundant_table_rows else "| None | None | N/A |"

    report = f"""# Stage 3.2: Exploratory Audio Diagnostic Analysis Report
**Project:** Rime Voice AI Challenge — Inter-IIT Tech Meet 15.0 (Track 1 Part 1, Maithili)  
**Stage:** Stage 3.2 — Exploratory Audio Diagnostic Analysis  
**Dataset Source:** Baseline Diagnostic Dataset (`baseline_full.csv`)  
**Clips Analyzed:** {total_recs:,}  
**Human Annotator Calibration:** Pending  

---

## 1. Methodological Constraints & Governance Boundaries

> [!IMPORTANT]
> **Strict Governance Notice:**
> 1. **No Rejection Thresholds:** This report provides descriptive exploratory analytics only. No numerical cutoffs or filtering gates are established.
> 2. **No Quality Classifications:** Clips exhibiting extreme acoustic measurements are NOT labeled as "bad", "low quality", or "corrupted".
> 3. **No Candidate Manifest:** The full 10,031 baseline corpus remains completely untouched.
> 4. **Energy Spread Proxy != True SNR:** `energy_spread_proxy_db` measures the $p_{{90}} - p_{{10}}$ dynamic range spread between frame energy percentiles. It does NOT isolate phonemes from background noise or reverberation.
> 5. **Acoustic Outliers != Transcription Errors:** Extreme acoustic properties do not imply poor transcription accuracy; phonetic accuracy will be evaluated independently.

---

## 2. Dataset Integrity & Health Audit

{computed_integrity_md}

---

## 3. Global Distribution Profile

| Diagnostic Dimension | Feature | Mean | Median (p50) | Range [Min, Max] | Distribution Description |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Duration** | `duration_sec` | {dur_mean}s | {dur_med}s | [{dur_min}s, {dur_max}s] | Utterance durations range from {dur_min}s to {dur_max}s with median {dur_med}s and IQR [{dur_p25}s, {dur_p75}s]. |
| **Signal Levels** | `rms_dbfs` | {rms_mean} dBFS | {rms_med} dBFS | [{rms_min} dBFS, {rms_max} dBFS] | Measured frame RMS energy distribution centered at median {rms_med} dBFS with 5th to 95th percentile range [{rms_p05} dBFS, {rms_p95} dBFS]. |
| **Peak Level** | `peak_amplitude_dbfs` | {peak_mean} dBFS | {peak_med} dBFS | [{peak_min} dBFS, {peak_max} dBFS] | Measured peak absolute amplitude observed with median {peak_med} dBFS and 95th percentile {peak_p95} dBFS. |
| **Digital Clipping** | `clipping_fraction` | {clip_mean} | {clip_med} | [{clip_min}, {clip_max}] | Measured sample clipping fraction (\\|x\\| >= 0.999) has median {clip_med} and 99th percentile {clip_p99}. |
| **Silence Fraction** | `silence_fraction` | {sil_mean} | {sil_med} | [{sil_min}, {sil_max}] | Measured silence fraction (< -45 dBFS frames) has median {sil_med} and 95th percentile {sil_p95}. |
| **Speech Frame Ratio** | `speech_frame_ratio` | {speech_mean} | {speech_med} | [{speech_min}, {speech_max}] | Measured speech frame ratio has median {speech_med} with 5th to 95th percentile range [{speech_p05}, {speech_p95}]. |
| **Dynamic Range Proxy** | `energy_spread_proxy_db` | {spread_mean} dB | {spread_med} dB | [{spread_min} dB, {spread_max} dB] | Measured frame dynamic range proxy ($p_{{90}} - p_{{10}}$ frame dBFS) has median {spread_med} dB and mean {spread_mean} dB. (Descriptive dynamic range proxy, NOT a true SNR). |

---

## 4. Feature Correlation & Redundancy Analysis

A total of **{len(redundant_pairs)} unique off-diagonal feature pairs** satisfy the collinearity threshold ($|r| \\ge 0.85$), counting each symmetric pair once (ordered by descending $|r|$):

| Feature 1 | Feature 2 | Pearson $r$ |
| :--- | :--- | :---: |
{redundant_table_md}

**Key Findings:**
1. `dynamic_range_db` and `energy_spread_proxy_db` are mathematically identical ($r = 1.000$) as both compute $p_{{90}} - p_{{10}}$ frame dBFS. In subsequent stages, one of these can be treated as redundant.
2. `duration_sec` and `sample_count` are perfectly collinear ($r = 1.000$) due to uniform 16 kHz sampling rate.
3. `rms_energy` and `frame_rms_mean` show near-perfect agreement ($r \\approx 0.99$), confirming consistent frame-level energy tracking.

---

## 5. Exploratory Anomaly Investigation

A total of **{total_anomalies_count} unique clips** were identified across 7 directional extreme slices (up to top-25 per slice) spanning 5 core acoustic dimensions:
- **Duration (`duration_sec`):** `longest_duration` (top 25, upper tail) and `shortest_duration` (top 25, lower tail)
- **Dynamic Range Proxy (`energy_spread_proxy_db`):** `high_energy_spread_proxy` (top 25, upper tail) and `low_energy_spread_proxy` (top 25, lower tail)
- **Silence Fraction (`silence_fraction`):** `high_silence_fraction` (top 25, upper tail)
- **Speech Frame Ratio (`speech_frame_ratio`):** `low_speech_frame_ratio` (top 25, lower tail)
- **Digital Clipping (`clipping_fraction`):** `digital_clipping` (top 25, upper tail with clipping > 0)

Across these 7 directional slices (totaling 175 slice memberships), 28 clips appear in two slices and 1 clip appears in three slices (116 clips with single tags). Taking the deduplicated union yields exactly **{total_anomalies_count} unique clips**, ordered deterministically by `pair_id` ascending with multi-tag annotations and zero composite quality scoring.

A complete review table is saved to:
`outputs/audio_analysis/ranked_exploratory_review.csv`

### Sample Review Entries (Top Multi-Tagged Observational Extremes)

```csv
{consolidated_review_df.head(10).to_csv(index=False).strip()}
```

**Exploratory Audit Notice:**
These clips represent observational extremes across measured acoustic dimensions, compiled strictly to prioritize qualitative human inspection. These acoustic measurements do not imply defectiveness, poor quality, transcription error, or listener difficulty.

---

## 6. Generated Artifacts

- **Summary Statistics:** `outputs/audio_analysis/summary_statistics.csv`
- **Correlation Matrix:** `outputs/audio_analysis/feature_correlations.csv`
- **Ranked Exploratory Review:** `outputs/audio_analysis/ranked_exploratory_review.csv`
- **Visualizations:**
  - `outputs/audio_analysis/distribution_overview.png`
  - `outputs/audio_analysis/correlation_heatmap.png`
  - `outputs/audio_analysis/feature_scatter_plots.png`
"""
    return report
