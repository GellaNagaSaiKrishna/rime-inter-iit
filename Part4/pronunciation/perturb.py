"""Inject known pronunciation errors into TTS input text, one native contrast per error.

A rule is a list of (src, dst) substrings for one contrast. An error rewrites one site in
one word; errors in the same sentence go in different words and, where possible, use
different contrasts. Edits are nested: the 2-error text is the 1-error text plus one more
edit, so within a sentence more errors always means a strictly worse rendition.
"""
import unicodedata
from collections import Counter

VIRAMA = {"hindi": "्", "tamil": "்"}
NUKTA = "़"
SCRIPT = {"hindi": (0x0900, 0x097F), "tamil": (0x0B80, 0x0BFF)}


def _both(pairs):
    return pairs + [(b, a) for a, b in pairs]


_HI_ASP = list(zip("कगचजटडतदपब", "खघछझठढथधफभ"))
_TA_STOPS = "கசடதபற"

RULES = {
    "hindi": {
        "aspiration": _both(_HI_ASP),                                       # पल -> फल
        "retroflex": _both(list(zip("टठडढण", "तथदधन"))),                    # टाल -> ताल
        "gemination": [(c + "्" + c, c) for c in "कगचजटडतदपबनमलसय"]   # पत्ता -> पता
                      + [(u + "्" + a, a) for u, a in _HI_ASP],          # बच्चा/अच्छा -> अछा
        "vowel_length": _both([("ी", "ि"), ("ू", "ु"), ("ई", "इ"), ("ऊ", "उ")]) + [("ा", "")],  # दीन -> दिन
        "nasal": [("ँ", ""), ("ं#", "#")],                                  # साँस -> सास; ं only word-final
    },
    "tamil": {
        "lateral": _both([("ள", "ல")]),                                    # வாள் -> வால்
        "nasal": _both([("ண", "ன")]),
        "rhotic": _both([("ற", "ர")]),
        "zha": [("ழ", "ள"), ("ழ", "ல")],                                    # வாழை -> வாளை
        "gemination": [(c + "்" + c, c) for c in _TA_STOPS],           # பட்டம் -> படம்
        "vowel_length": _both([("ீ", "ி"), ("ூ", "ு"), ("ே", "ெ"), ("ோ", "ொ"),
                               ("ஆ", "அ"), ("ஈ", "இ"), ("ஊ", "உ"), ("ஏ", "எ"), ("ஓ", "ஒ")]) + [("ா", "")],  # கால் -> கல்
    },
}


def in_script(word, lang):
    lo, hi = SCRIPT[lang]
    return all(lo <= ord(ch) <= hi for ch in word)


def sites(word, lang):
    """All (contrast, start, src, dst) rewrites possible in one word."""
    v, w, out = VIRAMA[lang], word + "#", []  # '#' marks the word end for word-final rules
    for contrast, pairs in RULES[lang].items():
        for src, dst in pairs:
            i = w.find(src)
            while i != -1:
                end = i + len(src)
                letter = len(src) == 1 and unicodedata.category(src) == "Lo"  # not a matra or sign
                # A letter is skipped when it carries a nukta or sits in a geminate
                # (त्त, ற்ற): changing one half would give a cluster no native word has
                if not (letter and (w[end:end + 1] == NUKTA or w[end:end + 2] == v + src
                                    or w[max(i - 2, 0):i] == src + v)):
                    out.append((contrast, i, src, dst))
                i = w.find(src, i + 1)
    return out


def apply_site(word, site):
    _, i, src, dst = site
    w = word + "#"
    return (w[:i] + dst + w[i + len(src):]).rstrip("#")


def plan_edits(text, lang, n, rng, usage: Counter):
    """Choose n edits in distinct words. Each picks the contrast used least so far across the
    whole dev set (usage is updated), preferring contrasts not yet used in this sentence.
    Returns None if the sentence has fewer than n perturbable words."""
    words = unicodedata.normalize("NFC", text).split()
    cands = {i: sites(w, lang) for i, w in enumerate(words) if len(w) > 1 and in_script(w, lang)}
    cands = {i: s for i, s in cands.items() if s}
    if len(cands) < n:
        return None
    edits, used = [], set()
    for _ in range(n):
        avail = {s[0] for i, ss in cands.items() for s in ss}
        # Fewest uses in this sentence first, then fewest across the set, then random
        contrast = min(avail, key=lambda c: (c in used, usage[c], rng.random()))
        word_ids = [i for i, ss in cands.items() if any(s[0] == contrast for s in ss)]
        i = word_ids[rng.integers(len(word_ids))]
        options = [s for s in cands.pop(i) if s[0] == contrast]
        site = options[rng.integers(len(options))]
        edits.append({"word_idx": i, "contrast": contrast, "from": words[i], "to": apply_site(words[i], site)})
        used.add(contrast)
        usage[contrast] += 1
    return edits


def apply_edits(text, edits):
    words = unicodedata.normalize("NFC", text).split()
    for e in edits:
        words[e["word_idx"]] = e["to"]
    return " ".join(words)
