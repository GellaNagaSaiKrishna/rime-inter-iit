"""
Language Identification (LID) and Lexical Marker Extraction Package.
"""

from rime_track1_part1_maithili.src.language_id.lexical_markers import (
    MAITHILI_MARKERS,
    HINDI_AUX_MARKERS,
    extract_lexical_markers,
    normalize_devanagari_text,
)
from rime_track1_part1_maithili.src.language_id.lid_service import (
    score_text_lid,
    compute_prediction_entropy,
    AudioLIDModelWrapper,
)

__all__ = [
    "MAITHILI_MARKERS",
    "HINDI_AUX_MARKERS",
    "extract_lexical_markers",
    "normalize_devanagari_text",
    "score_text_lid",
    "compute_prediction_entropy",
    "AudioLIDModelWrapper",
]
