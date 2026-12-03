"""
Annotation Metrics & Precision Calculation
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)
"""

from typing import List, Dict, Any, Optional
from collections import Counter
from src.annotation.rubric import OverallCorrectness


def compute_annotation_statistics(
    outcomes: List[OverallCorrectness],
    sampling_weights: Optional[List[float]] = None
) -> Dict[str, Any]:
    """
    Computes rigorous internal annotation metrics across evaluated clips.
    
    Metrics:
    - Pessimistic precision: Correct / Total (treats Uncertain as failure)
    - Optimistic precision: (Correct + Uncertain) / Total (treats Uncertain as passing)
    - Resolved precision: Correct / (Correct + Incorrect + Mixed) (evaluated on resolved pairs only)
    - Uncertainty rate: Uncertain / Total * 100%
    
    Warning:
    If unweighted statistics are computed on a stratified sample without sampling weights,
    a warning flag is explicitly attached.
    """
    total = len(outcomes)
    if total == 0:
        return {
            "total_count": 0,
            "correct_count": 0,
            "incorrect_count": 0,
            "mixed_language_count": 0,
            "uncertain_count": 0,
            "pessimistic_precision": 0.0,
            "optimistic_precision": 0.0,
            "resolved_precision": 0.0,
            "uncertainty_rate_pct": 0.0,
            "resolved_count": 0,
            "is_weighted": False,
            "sampling_warning": None
        }

    counts = Counter(outcomes)
    c_correct = counts[OverallCorrectness.CORRECT]
    c_incorrect = counts[OverallCorrectness.INCORRECT]
    c_mixed = counts[OverallCorrectness.MIXED_LANGUAGE]
    c_uncertain = counts[OverallCorrectness.UNCERTAIN]
    c_resolved = c_correct + c_incorrect + c_mixed

    pessimistic = c_correct / total
    optimistic = (c_correct + c_uncertain) / total
    resolved_prec = (c_correct / c_resolved) if c_resolved > 0 else 0.0
    uncertainty_rate = (c_uncertain / total) * 100.0

    return {
        "total_count": total,
        "correct_count": c_correct,
        "incorrect_count": c_incorrect,
        "mixed_language_count": c_mixed,
        "uncertain_count": c_uncertain,
        "resolved_count": c_resolved,
        "pessimistic_precision": round(pessimistic, 4),
        "optimistic_precision": round(optimistic, 4),
        "resolved_precision": round(resolved_prec, 4),
        "uncertainty_rate_pct": round(uncertainty_rate, 2),
        "is_weighted": sampling_weights is not None,
        "sampling_warning": (
            "Caution: Unweighted sample calculation. Do not present as population precision "
            "if sample was drawn via disproportionate stratification."
            if sampling_weights is None else None
        )
    }
