"""Text normalisation and CER, shared by pronunciation and minimal-pair scoring."""
import re
import unicodedata

import editdistance

NUKTA = "़"
# Zero-width joiners and the Devanagari danda/double danda carry no sound
_DROP = dict.fromkeys(map(ord, "‌‍।॥"))
# Unicode punctuation and symbols; letters, combining marks (matras, virama) and digits are kept
_PUNCT = re.compile(r"[^\w\sऀ-ॿ஀-௿]|_")


def normalize(text: str) -> str:
    """NFC, punctuation removed, nukta dropped, lowercase Latin, single spaces.
    Nukta is dropped because ASR output uses it inconsistently (ज़/ज); the Hindi
    perturbations never touch it, so no tested contrast is lost."""
    text = unicodedata.normalize("NFD", text).replace(NUKTA, "")
    text = unicodedata.normalize("NFC", text).translate(_DROP).lower()
    return " ".join(_PUNCT.sub(" ", text).split())


def cer(hyp: str, ref: str) -> float:
    """Character error rate on normalised text, spaces included."""
    hyp, ref = normalize(hyp), normalize(ref)
    return editdistance.eval(hyp, ref) / max(len(ref), 1)
