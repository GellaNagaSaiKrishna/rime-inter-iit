"""
Evaluation, Calibration, and Sampling Package.
"""

from rime_track1_part1_maithili.src.evaluation.sampling import (
    compute_item_hash,
    sample_candidates_deterministic,
)
from rime_track1_part1_maithili.src.evaluation.calibration import (
    compute_wilson_score_interval,
    derive_annotation_correctness,
    compute_baseline_precision_report,
    compute_auc_roc,
    evaluate_signal_discriminative_power,
    simulate_operating_point,
)

__all__ = [
    "compute_item_hash",
    "sample_candidates_deterministic",
    "compute_wilson_score_interval",
    "derive_annotation_correctness",
    "compute_baseline_precision_report",
    "compute_auc_roc",
    "evaluate_signal_discriminative_power",
    "simulate_operating_point",
]
