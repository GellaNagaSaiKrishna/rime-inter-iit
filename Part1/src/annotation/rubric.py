"""
Human Annotation Rubric & Precedence Rules
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)
"""

from enum import Enum
from typing import Union, List, Optional
from dataclasses import dataclass, field
import datetime


class TranscriptCorrectness(str, Enum):
    CORRECT = "correct"
    INCORRECT = "incorrect"
    UNCERTAIN = "uncertain"

    @property
    def label(self) -> str:
        return {
            "correct": "Correct",
            "incorrect": "Incorrect",
            "uncertain": "Uncertain"
        }[self.value]

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            val_clean = value.strip().lower()
            for member in cls:
                if member.value.lower() == val_clean or member.label.lower() == val_clean:
                    return member
        return None


class AudioQuality(str, Enum):
    CLEAN = "clean_and_intelligible"
    NOT_CLEAN = "not_clean_or_unintelligible"
    UNCERTAIN = "uncertain"

    @property
    def label(self) -> str:
        return {
            "clean_and_intelligible": "Clean and intelligible",
            "not_clean_or_unintelligible": "Not clean or unintelligible",
            "uncertain": "Uncertain"
        }[self.value]

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            val_clean = value.strip().lower()
            for member in cls:
                if member.value.lower() == val_clean or member.label.lower() == val_clean:
                    return member
        return None


class LanguageID(str, Enum):
    MAITHILI = "maithili"
    HINDI = "hindi"
    MIXED = "mixed_maithili_hindi"
    OTHER = "other"
    UNCERTAIN = "uncertain"

    @property
    def label(self) -> str:
        return {
            "maithili": "Maithili",
            "hindi": "Hindi",
            "mixed_maithili_hindi": "Mixed Maithili-Hindi",
            "other": "Other",
            "uncertain": "Uncertain"
        }[self.value]

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            val_clean = value.strip().lower()
            for member in cls:
                if member.value.lower() == val_clean or member.label.lower() == val_clean:
                    return member
        return None


class OverallCorrectness(str, Enum):
    CORRECT = "CORRECT"
    INCORRECT = "INCORRECT"
    MIXED_LANGUAGE = "MIXED_LANGUAGE"
    UNCERTAIN = "UNCERTAIN"

    @property
    def label(self) -> str:
        return {
            "CORRECT": "Correct (Pass)",
            "INCORRECT": "Incorrect (Fail)",
            "MIXED_LANGUAGE": "Mixed Language (Isolated Contamination)",
            "UNCERTAIN": "Uncertain (Ambiguous)"
        }[self.value]

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            val_clean = value.strip().upper()
            for member in cls:
                if member.value.upper() == val_clean or member.name.upper() == val_clean:
                    return member
        return None


class TranscriptErrorCategory(str, Enum):
    MISSING_WORDS = "missing_words"
    EXTRA_WORDS = "extra_words"
    SUBSTITUTED_WORDS = "substituted_words"
    WORD_SEGMENTATION = "word_segmentation"
    ORTHOGRAPHY_SPELLING = "orthography_spelling"
    OTHER = "other"

    @property
    def label(self) -> str:
        return {
            "missing_words": "Missing words",
            "extra_words": "Extra words",
            "substituted_words": "Substituted words",
            "word_segmentation": "Word segmentation",
            "orthography_spelling": "Orthography/spelling",
            "other": "Other"
        }[self.value]


def _to_transcript_enum(val: Union[TranscriptCorrectness, str]) -> TranscriptCorrectness:
    if isinstance(val, TranscriptCorrectness):
        return val
    s = str(val).strip().lower()
    for item in TranscriptCorrectness:
        if s in (item.value.lower(), item.label.lower()):
            return item
    return TranscriptCorrectness(val)


def _to_audio_enum(val: Union[AudioQuality, str]) -> AudioQuality:
    if isinstance(val, AudioQuality):
        return val
    s = str(val).strip().lower()
    for item in AudioQuality:
        if s in (item.value.lower(), item.label.lower()):
            return item
    return AudioQuality(val)


def _to_language_enum(val: Union[LanguageID, str]) -> LanguageID:
    if isinstance(val, LanguageID):
        return val
    s = str(val).strip().lower()
    for item in LanguageID:
        if s in (item.value.lower(), item.label.lower()):
            return item
    return LanguageID(val)


def derive_overall_correctness(
    transcript: Union[TranscriptCorrectness, str],
    audio: Union[AudioQuality, str],
    language: Union[LanguageID, str]
) -> OverallCorrectness:
    """
    Derives pair-level correctness strictly according to project precedence rules:
    
    1. INCORRECT if any primary criterion explicitly fails, except for the special
       case where the only failure is mixed language.
       (Explicit failure: transcript is Incorrect, audio is Not Clean, or language is
        Hindi/Other, or language is Mixed when transcript/audio is not both Correct & Clean).
    2. MIXED_LANGUAGE if and only if:
       - Transcript is Correct
       - Audio is Clean and intelligible
       - Language is Mixed Maithili-Hindi
    3. UNCERTAIN if no criterion explicitly fails and at least one criterion is Uncertain.
    4. CORRECT if all three criteria pass (Transcript Correct, Audio Clean, Language Maithili).
    """
    t = _to_transcript_enum(transcript)
    a = _to_audio_enum(audio)
    l = _to_language_enum(language)

    # Rule 2: Special case for clean, verbatim mixed-language speech
    if t == TranscriptCorrectness.CORRECT and a == AudioQuality.CLEAN and l == LanguageID.MIXED:
        return OverallCorrectness.MIXED_LANGUAGE

    # Rule 1: INCORRECT if any primary criterion explicitly fails
    is_explicit_fail = (
        t == TranscriptCorrectness.INCORRECT or
        a == AudioQuality.NOT_CLEAN or
        l in (LanguageID.HINDI, LanguageID.OTHER) or
        (l == LanguageID.MIXED)  # Mixed speech that failed either transcript or audio quality
    )
    if is_explicit_fail:
        return OverallCorrectness.INCORRECT

    # Rule 3: UNCERTAIN if no criterion explicitly fails and at least one is Uncertain
    if (
        t == TranscriptCorrectness.UNCERTAIN or
        a == AudioQuality.UNCERTAIN or
        l == LanguageID.UNCERTAIN
    ):
        return OverallCorrectness.UNCERTAIN

    # Rule 4: CORRECT if all three criteria pass
    if t == TranscriptCorrectness.CORRECT and a == AudioQuality.CLEAN and l == LanguageID.MAITHILI:
        return OverallCorrectness.CORRECT

    return OverallCorrectness.UNCERTAIN


@dataclass
class AnnotationSubmission:
    """Represents a validated human annotation submission."""
    annotator_id: str
    pair_id: str
    blind_clip_token: str
    transcript_correctness: TranscriptCorrectness
    audio_quality: AudioQuality
    language_identification: LanguageID
    confidence_score: int
    error_categories: List[TranscriptErrorCategory] = field(default_factory=list)
    dialectal_variation: bool = False
    orthography_issue: bool = False
    requires_second_review: bool = False
    notes: str = ""
    review_duration_sec: float = 0.0
    is_revision: bool = False
    previous_annotation_id: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

    @property
    def overall_correctness(self) -> OverallCorrectness:
        return derive_overall_correctness(
            self.transcript_correctness,
            self.audio_quality,
            self.language_identification
        )
