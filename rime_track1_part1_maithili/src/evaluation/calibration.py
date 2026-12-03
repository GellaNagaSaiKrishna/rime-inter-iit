"""
Calibration and Empirical Evaluation Framework for Human Baseline Audits.

Implements:
1. Deterministic annotation precedence logic (DEC-007, DEC-008) with explicit handling
   of missing, uncertain, and mixed-language categories.
2. Exact 95% Wilson score confidence interval calculation for empirical precision (b).
3. Primary error taxonomy categorization.
4. Diagnostic signal discriminative power evaluation (AUC-ROC via Mann-Whitney U,
   reporting undefined/insufficient instead of artificial 0.5, raw and direction-adjusted Spearman correlations).
5. Partition-guarded Candidate Operating Point (OP1, OP2, OP3) simulation requiring approved
   partitions and verified ground-truth annotations without fabricated defaults.
"""

import math
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd


# =============================================================================
# STATISTICAL HELPERS: WILSON SCORE INTERVAL
# =============================================================================

def compute_wilson_score_interval(
    k: int,
    n: int,
    confidence: float = 0.95,
) -> Optional[Tuple[float, float, float]]:
    """
    Computes exact Wilson score confidence interval for a binomial proportion.

    Parameters:
        k: Number of successes.
        n: Total trials.
        confidence: Confidence level (default 0.95 -> z = 1.95996).

    Returns:
        Tuple of (point_estimate, lower_bound, upper_bound), clipped to [0.0, 1.0],
        or None if n <= 0.
    """
    if n <= 0:
        return None

    if abs(confidence - 0.95) < 1e-4:
        z = 1.959963984540054
    elif abs(confidence - 0.99) < 1e-4:
        z = 2.5758293035489004
    elif abs(confidence - 0.90) < 1e-4:
        z = 1.6448536269514722
    else:
        z = 1.96

    p = float(k) / float(n)
    denominator = 1.0 + (z**2) / n
    center = (p + (z**2) / (2.0 * n)) / denominator
    spread = (z / denominator) * math.sqrt((p * (1.0 - p) / n) + ((z**2) / (4.0 * (n**2))))

    lower = max(0.0, center - spread)
    upper = min(1.0, center + spread)

    return round(p, 4), round(lower, 4), round(upper, 4)


# =============================================================================
# HUMAN AUDIT PRECEDENCE & ERROR TAXONOMY (DEC-007, DEC-008)
# =============================================================================

def derive_annotation_correctness(
    transcript_choice: Optional[str],
    audio_choice: Optional[str],
    language_choice: Optional[str],
) -> Tuple[str, Optional[str]]:
    """
    Applies deterministic precedence logic (DEC-007, DEC-008):
    1. If any choice is missing (None, NaN, empty), returns ('MISSING_LABEL', None).
       Missing annotations are NEVER converted into default or uncertain labels.
    2. INCORRECT if any primary criterion explicitly fails (transcript 'Incorrect',
       audio 'Not clean or unintelligible', language 'Hindi' or 'Other'),
       unless the sole failure is mixed language.
    3. MIXED_LANGUAGE if and only if transcript is 'Correct', audio is 'Clean and intelligible',
       and language is 'Mixed Maithili-Hindi'.
    4. UNCERTAIN if no criterion explicitly fails and at least one criterion is 'Uncertain'.
    5. CORRECT if all three criteria pass.

    Returns:
        Tuple of (derived_status, primary_error_category)
        derived_status in {'CORRECT', 'INCORRECT', 'MIXED_LANGUAGE', 'UNCERTAIN', 'MISSING_LABEL'}
        primary_error_category in {None, 'TRANSCRIPT_MISMATCH', 'AUDIO_DEFECT', 'NON_MAITHILI', 'MIXED_LANGUAGE'}
    """
    # Guard against missing or null values
    if transcript_choice is None or audio_choice is None or language_choice is None:
        return "MISSING_LABEL", None

    if pd.isna(transcript_choice) or pd.isna(audio_choice) or pd.isna(language_choice):
        return "MISSING_LABEL", None

    t = str(transcript_choice).strip().lower()
    a = str(audio_choice).strip().lower()
    lang = str(language_choice).strip().lower()

    if not t or not a or not lang or t in ("none", "nan") or a in ("none", "nan") or lang in ("none", "nan"):
        return "MISSING_LABEL", None

    t_pass = ("correct" in t and "incorrect" not in t)
    t_fail = ("incorrect" in t)
    t_unc = ("uncertain" in t)

    a_pass = ("clean" in a and "not clean" not in a)
    a_fail = ("not clean" in a or "unintelligible" in a)
    a_unc = ("uncertain" in a)

    l_pass = (lang == "maithili" or lang == "mai")
    l_mixed = ("mixed" in lang)
    l_fail = (lang in ("hindi", "hin", "other") or ("other" in lang and "maithili" not in lang))
    l_unc = ("uncertain" in lang)

    # 1. Primary failure
    if t_fail or a_fail or l_fail:
        if t_fail:
            return "INCORRECT", "TRANSCRIPT_MISMATCH"
        elif a_fail:
            return "INCORRECT", "AUDIO_DEFECT"
        else:
            return "INCORRECT", "NON_MAITHILI"

    # 2. Mixed language isolated category
    if l_mixed:
        if t_pass and a_pass:
            return "MIXED_LANGUAGE", "MIXED_LANGUAGE"
        elif t_unc or a_unc:
            return "UNCERTAIN", None
        else:
            return "INCORRECT", "NON_MAITHILI"

    # 3. Uncertain
    if t_unc or a_unc or l_unc:
        return "UNCERTAIN", None

    # 4. Correct
    if t_pass and a_pass and l_pass:
        return "CORRECT", None

    return "UNCERTAIN", None


def compute_baseline_precision_report(annotations_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calculates empirical baseline precision with lower, upper, and resolved bounds
    plus error taxonomy breakdown from a DataFrame of human annotations.

    If annotations are empty or incomplete, returns status 'pending_annotations'
    with precision bounds as None. NEVER uses fabricated fallback precision.
    """
    if annotations_df is None or annotations_df.empty:
        return {
            "status": "pending_annotations",
            "total_sample_count": 0,
            "completed_count": 0,
            "positive_count": 0,
            "negative_count": 0,
            "mixed_count": 0,
            "uncertain_count": 0,
            "missing_label_count": 0,
            "precision_resolved": None,
            "precision_lower_bound": None,
            "precision_upper_bound": None,
            "error_taxonomy": {},
        }

    derived_statuses = []
    error_categories = []

    for _, row in annotations_df.iterrows():
        t = row.get("transcript_quality", row.get("transcript_correctness", row.get("transcript_choice", None)))
        a = row.get("audio_quality", row.get("audio_choice", None))
        l = row.get("language_id", row.get("language_identification", row.get("language_choice", None)))
        status, err = derive_annotation_correctness(t, a, l)
        derived_statuses.append(status)
        if err:
            error_categories.append(err)

    status_series = pd.Series(derived_statuses)
    n_total = len(status_series)
    n_correct = int((status_series == "CORRECT").sum())
    n_incorrect = int((status_series == "INCORRECT").sum())
    n_mixed = int((status_series == "MIXED_LANGUAGE").sum())
    n_uncertain = int((status_series == "UNCERTAIN").sum())
    n_missing = int((status_series == "MISSING_LABEL").sum())
    n_completed = n_correct + n_incorrect + n_mixed + n_uncertain

    # If no completed annotations exist, return pending status
    if n_completed == 0:
        return {
            "status": "pending_annotations",
            "total_sample_count": n_total,
            "completed_count": 0,
            "positive_count": 0,
            "negative_count": 0,
            "mixed_count": 0,
            "uncertain_count": 0,
            "missing_label_count": n_missing,
            "precision_resolved": None,
            "precision_lower_bound": None,
            "precision_upper_bound": None,
            "error_taxonomy": {},
        }

    # Resolved bound: UNCERTAIN excluded from denominator
    n_resolved = n_correct + n_incorrect + n_mixed
    p_res = compute_wilson_score_interval(n_correct, n_resolved) if n_resolved > 0 else None

    # Lower bound: UNCERTAIN counted as incorrect
    p_lower = compute_wilson_score_interval(n_correct, n_completed)

    # Upper bound: UNCERTAIN counted as correct
    p_upper = compute_wilson_score_interval(n_correct + n_uncertain, n_completed)

    # Error taxonomy
    err_series = pd.Series(error_categories)
    taxonomy = err_series.value_counts().to_dict()

    return {
        "status": "ok",
        "total_sample_count": n_total,
        "completed_count": n_completed,
        "positive_count": n_correct,
        "negative_count": n_incorrect,
        "mixed_count": n_mixed,
        "uncertain_count": n_uncertain,
        "missing_label_count": n_missing,
        "precision_resolved": p_res,
        "precision_lower_bound": p_lower,
        "precision_upper_bound": p_upper,
        "error_taxonomy": taxonomy,
    }


# =============================================================================
# DIAGNOSTIC SIGNAL DISCRIMINATIVE POWER (ROC / PR / CORRELATION)
# =============================================================================

def compute_auc_roc(y_true: np.ndarray, y_score: np.ndarray) -> Tuple[Optional[float], str]:
    """
    Computes exact Area Under the ROC Curve (AUC-ROC) via Mann-Whitney U test formula.

    Returns:
        (auc_roc, status)
        If only one class is present, returns (None, "insufficient_classes").
        NEVER returns an artificial 0.50!
    """
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)

    pos_mask = (y_true == 1)
    neg_mask = (y_true == 0)

    n_pos = int(np.sum(pos_mask))
    n_neg = int(np.sum(neg_mask))

    if n_pos == 0 or n_neg == 0:
        return None, "insufficient_classes"

    # Sort scores with ranks
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(y_score) + 1)

    # Handle ties: average ranks for identical scores
    unique_scores, counts = np.unique(y_score, return_counts=True)
    for score, count in zip(unique_scores, counts):
        if count > 1:
            tie_mask = (y_score == score)
            ranks[tie_mask] = np.mean(ranks[tie_mask])

    sum_ranks_pos = np.sum(ranks[pos_mask])
    u_stat = sum_ranks_pos - (n_pos * (n_pos + 1)) / 2.0
    auc = u_stat / (n_pos * n_neg)

    return round(float(auc), 4), "ok"


def evaluate_signal_discriminative_power(
    df: pd.DataFrame,
    signal_column: str,
    ground_truth_column: str = "is_correct",
    higher_is_better: bool = True,
) -> Dict[str, Any]:
    """
    Evaluates the predictive association between an objective diagnostic signal
    and binary human ground-truth correctness label.

    Distinguishes raw Spearman correlation from direction-adjusted correlation,
    and returns undefined/insufficient instead of artificial values when data is insufficient.
    """
    total_count = len(df)
    if total_count == 0 or signal_column not in df.columns or ground_truth_column not in df.columns:
        return {
            "signal": signal_column,
            "higher_is_better": higher_is_better,
            "status": "missing_column_or_empty",
            "total_sample_count": total_count,
            "missing_signal_count": total_count,
            "missing_label_count": total_count,
            "evaluated_sample_count": 0,
            "positive_count": 0,
            "negative_count": 0,
            "auc_roc": None,
            "raw_spearman_corr": None,
            "direction_adjusted_spearman_corr": None,
        }

    signal_series = df[signal_column]
    label_series = df[ground_truth_column]

    missing_signal = int(signal_series.isna().sum())
    missing_label = int(label_series.isna().sum())

    valid_mask = signal_series.notna() & label_series.notna()
    valid_df = df[valid_mask]
    eval_count = len(valid_df)

    if eval_count == 0:
        return {
            "signal": signal_column,
            "higher_is_better": higher_is_better,
            "status": "no_valid_data",
            "total_sample_count": total_count,
            "missing_signal_count": missing_signal,
            "missing_label_count": missing_label,
            "evaluated_sample_count": 0,
            "positive_count": 0,
            "negative_count": 0,
            "auc_roc": None,
            "raw_spearman_corr": None,
            "direction_adjusted_spearman_corr": None,
        }

    labels = valid_df[ground_truth_column].to_numpy(dtype=int)
    pos_count = int(np.sum(labels == 1))
    neg_count = int(np.sum(labels == 0))

    if eval_count < 5 or pos_count == 0 or neg_count == 0:
        reason = "insufficient_classes" if (pos_count == 0 or neg_count == 0) else "insufficient_data"
        return {
            "signal": signal_column,
            "higher_is_better": higher_is_better,
            "status": reason,
            "total_sample_count": total_count,
            "missing_signal_count": missing_signal,
            "missing_label_count": missing_label,
            "evaluated_sample_count": eval_count,
            "positive_count": pos_count,
            "negative_count": neg_count,
            "auc_roc": None,
            "raw_spearman_corr": None,
            "direction_adjusted_spearman_corr": None,
        }

    raw_scores = valid_df[signal_column].to_numpy(dtype=float)
    directional_scores = raw_scores if higher_is_better else -raw_scores

    auc, auc_status = compute_auc_roc(labels, directional_scores)

    # Compute Spearman rank correlation without scipy dependency
    rank_signal = valid_df[signal_column].rank()
    rank_target = valid_df[ground_truth_column].rank()
    raw_corr = rank_signal.corr(rank_target, method="pearson")
    if pd.isna(raw_corr):
        raw_corr_val = None
        adj_corr_val = None
    else:
        raw_corr_val = round(float(raw_corr), 4)
        adj_corr_val = raw_corr_val if higher_is_better else round(-raw_corr_val, 4)

    return {
        "signal": signal_column,
        "higher_is_better": higher_is_better,
        "status": "ok",
        "total_sample_count": total_count,
        "missing_signal_count": missing_signal,
        "missing_label_count": missing_label,
        "evaluated_sample_count": eval_count,
        "positive_count": pos_count,
        "negative_count": neg_count,
        "auc_roc": auc,
        "raw_spearman_corr": raw_corr_val,
        "direction_adjusted_spearman_corr": adj_corr_val,
    }


# =============================================================================
# OPERATING POINT SIMULATION (PARTITION-GUARDED)
# =============================================================================

def simulate_operating_point(
    df: pd.DataFrame,
    filters: Dict[str, Any],
    baseline_precision: Optional[float],
    partition_approved: bool = False,
) -> Dict[str, Any]:
    """
    Simulates a candidate operating point by applying non-destructive gate criteria
    strictly on an approved Calibration partition.

    Requires:
    - partition_approved = True (prevents data snooping or repurposing holdouts)
    - valid empirical baseline_precision from human annotations (no fallback 0.70)

    Returns:
        Dict with metrics or explicit blocker status.
    """
    if not partition_approved:
        return {
            "status": "pending_partition",
            "reason": (
                "Authoritative dataset partition (Calibration vs Development vs Locked Holdout) "
                "is not established. Operating point evaluation cannot proceed without partition approval."
            ),
            "retained_count": 0,
            "retention_yield": 0.0,
            "empirical_precision": None,
            "voice_gain_proxy": None,
        }

    if baseline_precision is None or baseline_precision <= 0:
        return {
            "status": "pending_annotations",
            "reason": (
                "Empirical baseline precision requires completed native speaker human annotations. "
                "Voice Gain cannot be calculated with arbitrary or fabricated baseline precision."
            ),
            "retained_count": 0,
            "retention_yield": 0.0,
            "empirical_precision": None,
            "voice_gain_proxy": None,
        }

    total = len(df)
    if total == 0:
        return {
            "status": "empty_input",
            "total_calibration_pool": 0,
            "retained_count": 0,
            "retention_yield": 0.0,
            "empirical_precision": None,
            "voice_gain_proxy": None,
        }

    mask = pd.Series(True, index=df.index)

    if "min_audio_lid_mai_prob" in filters and "audio_lid_mai_prob" in df.columns:
        mask = mask & (df["audio_lid_mai_prob"].notna()) & (df["audio_lid_mai_prob"] >= filters["min_audio_lid_mai_prob"])

    if "max_cer" in filters and "asr_cer" in df.columns:
        mask = mask & (df["asr_cer"].notna()) & (df["asr_cer"] <= filters["max_cer"])

    if "min_speech_ratio" in filters and "speech_frame_ratio" in df.columns:
        mask = mask & (df["speech_frame_ratio"].notna()) & (df["speech_frame_ratio"] >= filters["min_speech_ratio"])

    if "min_lexical_marker_ratio" in filters and "lexical_marker_ratio" in df.columns:
        mask = mask & (df["lexical_marker_ratio"].notna()) & (df["lexical_marker_ratio"] >= filters["min_lexical_marker_ratio"])

    if "max_clipping_fraction" in filters and "clipping_fraction" in df.columns:
        mask = mask & (df["clipping_fraction"].notna()) & (df["clipping_fraction"] <= filters["max_clipping_fraction"])

    retained = df[mask]
    n_retained = len(retained)
    yield_ratio = float(n_retained) / float(total)

    if n_retained > 0 and "is_correct" in retained.columns:
        valid_labels = retained["is_correct"].dropna()
        if len(valid_labels) > 0:
            n_correct = int((valid_labels == 1).sum())
            p_res = compute_wilson_score_interval(n_correct, len(valid_labels))
            p_est = p_res[0] if p_res else 0.0
        else:
            p_res = None
            p_est = 0.0
    else:
        p_res = None
        p_est = 0.0

    if p_res and baseline_precision > 0:
        voice_gain = round((p_est / baseline_precision) * math.sqrt(yield_ratio), 4)
    else:
        voice_gain = None

    return {
        "status": "ok",
        "total_calibration_pool": total,
        "retained_count": n_retained,
        "retention_yield": round(yield_ratio, 4),
        "empirical_precision": p_res,
        "voice_gain_proxy": voice_gain,
    }
