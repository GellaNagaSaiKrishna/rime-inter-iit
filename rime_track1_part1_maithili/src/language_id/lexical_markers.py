"""
Lexical and morpho-syntactic marker extraction for Maithili and Hindi.

Identifies distinctive Maithili verbal inflections, pronouns, auxiliaries, and postpositions,
contrasting them with distinctive Hindi grammatical markers (such as the Hindi ergative 'ने'
and standard Hindi copulas/auxiliaries) as exploratory descriptive features.

IMPORTANT METHODOLOGICAL GOVERNANCE:
- Lexical markers are exploratory linguistic features, NOT proof of language identity.
- Shared or ambiguous words (e.g. 'हम', 'अपने') occur across Maithili, Bhojpuri, Magahi,
  and colloquial Eastern Hindi; they must be handled cautiously.
- Hindi 'ने' is an indicator of Hindi syntax, but presence alone does not establish
  that a clip is non-Maithili (e.g. Code-switched sentences or transcription noise).
- Lexical scores must NEVER be used as automatic rejection gates.
- Preserves dialectal and orthographic diversity across the Mithila region.
"""

import re
import unicodedata
from typing import Any, Dict, List, Set

# =============================================================================
# LINGUISTIC MARKER DICTIONARIES (TIERED CONFIDENCE)
# =============================================================================

# Tier 1: Highly distinctive Maithili markers (high linguistic specificity)
# Copulas, verbal inflections, past-aspect auxiliaries, and distinctive postpositions
MAITHILI_DISTINCTIVE_MARKERS: Set[str] = {
    # Verb auxiliaries / copulas / past-aspect inflections
    "अछि",
    "छथि",
    "छै",
    "छलाह",
    "छल",
    "छलहुँ",
    "छलैक",
    "भेल",
    "गेल",
    "रहलहुँ",
    "रहलाह",
    "करब",
    "करबै",
    "कहलक",
    "कहलन्हि",
    "देखलियैक",
    "होइत",
    "करैत",
    "जाइत",
    "कएल",
    "कयल",
    "गेलाह",
    "भेलाह",
    # Highly distinctive pronouns
    "अहाँ",
    "अहाँक",
    "तोहर",
    "तोरा",
    "ओकरा",
    "हुनक",
    "हुनका",
    # Distinctive postpositions & particles
    "सँ",
    "केँ",
    "लेल",
    "ताबत",
}

# Tier 2: Shared Eastern Indo-Aryan markers (common to Maithili, Bhojpuri, Magahi, Eastern Hindi)
# These markers must be handled with caution and not treated as definitive proof of Maithili.
SHARED_EASTERN_INDO_ARYAN_MARKERS: Set[str] = {
    "हम",
    "हमर",
    "हमरा",
    "अपने",
    "ओकर",
    "ककरा",
    "जेकरा",
    "तेकरा",
    "रहल",
    "सन",
    "तँ",
    "जँ",
}

# Combined set of all Maithili-associated markers
MAITHILI_MARKERS: Set[str] = MAITHILI_DISTINCTIVE_MARKERS.union(SHARED_EASTERN_INDO_ARYAN_MARKERS)

# Distinctive Hindi lexical markers:
# 1. Copulas & Auxiliaries: था, थी, थे, होगा, होगी, होंगे, गया, गई, गए, रहा, रही, रहे
# 2. Pronominals: उसका, उसकी, उसके, इसका, इसकी, इसके, मैंने, तुमने, उसने, इन्होंने, उन्होंने
HINDI_AUX_MARKERS: Set[str] = {
    # Past copulas & auxiliaries
    "था",
    "थी",
    "थे",
    "होगा",
    "होगी",
    "होंगे",
    "गया",
    "गई",
    "गए",
    "रहा",
    "रही",
    "रहे",
    # Pronouns with ergative/genitive
    "उसका",
    "उसकी",
    "उसके",
    "इसका",
    "इसकी",
    "इसके",
    "मैंने",
    "तुमने",
    "उसने",
    "इन्होंने",
    "उन्होंने",
    "हमारा",
    "हमारी",
    "हमारे",
    "तुम्हारा",
    "तुम्हारी",
    "तुम्हारे",
    "मुझको",
    "तुझको",
    # Ergative marker (standalone token)
    "ने",
}

# Punctuation and Devanagari danda regex
PUNCTUATION_PATTERN = re.compile(r"[\u0964\u0965।,!?;:\"\'\(\)\[\]\{\}\-\–\—\<\>\/\\«»“”‘’…\.]")

# Regex for tokenization into word tokens (excluding punctuation and dandas)
WORD_TOKEN_PATTERN = re.compile(r"[\u0900-\u0963\u0970-\u097F]+|[a-zA-Z0-9]+")


def normalize_devanagari_text(text: str) -> str:
    """
    Normalizes Devanagari text using Unicode NFC normalization,
    stripping zero-width joiners/non-joiners for uniform token comparison.
    """
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", text)
    # Remove zero-width non-joiner (ZWNJ: \u200c) and zero-width joiner (ZWJ: \u200d)
    normalized = normalized.replace("\u200c", "").replace("\u200d", "")
    return normalized


def extract_lexical_markers(text: str) -> Dict[str, Any]:
    """
    Extracts Maithili and Hindi lexical markers from a given transcript.

    Returns:
        Dict containing:
        - total_word_count: Total tokens in normalized text.
        - maithili_distinctive_hits: Count of high-specificity Maithili markers.
        - shared_eia_hits: Count of shared Eastern Indo-Aryan markers (e.g. 'हम', 'अपने').
        - maithili_marker_hits: Total count of recognized Maithili marker tokens.
        - hindi_aux_marker_hits: Count of recognized Hindi marker tokens.
        - maithili_markers_found: Sorted unique list of Maithili markers detected.
        - hindi_markers_found: Sorted unique list of Hindi markers detected.
        - maithili_marker_density: maithili_marker_hits / total_word_count (or 0.0).
        - hindi_marker_density: hindi_aux_marker_hits / total_word_count (or 0.0).
        - lexical_marker_ratio: mai_hits / (mai_hits + hin_hits) if total > 0, else 0.5.
        - has_hindi_ne_marker: Boolean flag indicating presence of standalone Hindi ergative 'ने'.
    """
    if not text or not isinstance(text, str):
        return {
            "total_word_count": 0,
            "maithili_distinctive_hits": 0,
            "shared_eia_hits": 0,
            "maithili_marker_hits": 0,
            "hindi_aux_marker_hits": 0,
            "maithili_markers_found": [],
            "hindi_markers_found": [],
            "maithili_marker_density": 0.0,
            "hindi_marker_density": 0.0,
            "lexical_marker_ratio": 0.5,
            "has_hindi_ne_marker": False,
        }

    normalized = normalize_devanagari_text(text)
    clean_text = PUNCTUATION_PATTERN.sub(" ", normalized)
    tokens = WORD_TOKEN_PATTERN.findall(clean_text)
    total_tokens = len(tokens)

    if total_tokens == 0:
        return {
            "total_word_count": 0,
            "maithili_distinctive_hits": 0,
            "shared_eia_hits": 0,
            "maithili_marker_hits": 0,
            "hindi_aux_marker_hits": 0,
            "maithili_markers_found": [],
            "hindi_markers_found": [],
            "maithili_marker_density": 0.0,
            "hindi_marker_density": 0.0,
            "lexical_marker_ratio": 0.5,
            "has_hindi_ne_marker": False,
        }

    mai_dist_hits = 0
    shared_hits = 0
    hin_hits = 0
    mai_found = set()
    hin_found = set()
    has_ne = False

    for tok in tokens:
        if tok in MAITHILI_DISTINCTIVE_MARKERS:
            mai_dist_hits += 1
            mai_found.add(tok)
        elif tok in SHARED_EASTERN_INDO_ARYAN_MARKERS:
            shared_hits += 1
            mai_found.add(tok)

        if tok in HINDI_AUX_MARKERS:
            hin_hits += 1
            hin_found.add(tok)
            if tok == "ने":
                has_ne = True

    total_mai_hits = mai_dist_hits + shared_hits
    total_hits = total_mai_hits + hin_hits
    if total_hits > 0:
        marker_ratio = float(total_mai_hits) / float(total_hits)
    else:
        marker_ratio = 0.5

    return {
        "total_word_count": total_tokens,
        "maithili_distinctive_hits": mai_dist_hits,
        "shared_eia_hits": shared_hits,
        "maithili_marker_hits": total_mai_hits,
        "hindi_aux_marker_hits": hin_hits,
        "maithili_markers_found": sorted(list(mai_found)),
        "hindi_markers_found": sorted(list(hin_found)),
        "maithili_marker_density": round(total_mai_hits / total_tokens, 4),
        "hindi_marker_density": round(hin_hits / total_tokens, 4),
        "lexical_marker_ratio": round(marker_ratio, 4),
        "has_hindi_ne_marker": has_ne,
    }
