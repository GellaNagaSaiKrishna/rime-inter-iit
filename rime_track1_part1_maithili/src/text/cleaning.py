"""
Baseline text cleaning rules according to official Problem Statement (Page 9).
"""
import re
from typing import Optional

# Regex for tags that cause an immediate drop (case-insensitive)
DROP_TAGS_PATTERN = re.compile(
    r"\[unintelligible\]|\[inaudible\]|<unknown_segment>", re.IGNORECASE
)

# Regex for paired tags: <tag>content</tag> -> retain content
PAIRED_ANGLE_TAGS = re.compile(r"<([a-zA-Z0-9_\-]+)>(.*?)</\1>", re.DOTALL)

# Regex for remaining single angle brackets <...> or square brackets [...]
BRACKET_TAGS = re.compile(r"<[^>]+>|\[[^\]]+\]")

# Regex for curly braces {...}
CURLY_SPELLINGS = re.compile(r"\{[^\}]+\}")

# Regex for whitespace normalization
WHITESPACE = re.compile(r"\s+")


def apply_baseline_cleaning(raw_text: Optional[str]) -> Optional[str]:
    """
    Applies the official 6 baseline cleaning rules:
    1. Start with non-empty transcript.
    2. Drop if contains [unintelligible], [inaudible], or <UNKNOWN_SEGMENT>.
    3. Strip other tags in <> or [] while keeping words between paired tags.
    4. Delete any text in curly braces {}.
    5. Delete '--', collapse whitespace, drop empty.
    Returns the cleaned transcript, or None if the clip is dropped.
    """
    if raw_text is None:
        return None

    text = raw_text.strip()
    if not text:
        return None

    # Rule 2: Check for drop tags
    if DROP_TAGS_PATTERN.search(text):
        return None

    # Rule 3: Strip paired tags first to preserve enclosed words
    # Repeatedly unwrap in case of nested tags
    prev_text = None
    while prev_text != text:
        prev_text = text
        text = PAIRED_ANGLE_TAGS.sub(r"\2", text)

    # Strip remaining angle/square bracket tags (e.g. <pause>, <static_noise>, [breathing])
    text = BRACKET_TAGS.sub(" ", text)

    # Rule 4: Delete text in curly braces
    text = CURLY_SPELLINGS.sub(" ", text)

    # Rule 5: Delete double hyphens '--'
    text = text.replace("--", " ")

    # Collapse whitespace
    text = WHITESPACE.sub(" ", text).strip()

    # Drop if left empty
    if not text:
        return None

    return text
