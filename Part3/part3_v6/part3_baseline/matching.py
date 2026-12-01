"""Matching utilities shared by score_text.py and score_audio.py.

Two modes:
  strict  - token equality after light same-script normalisation (nukta, chandrabindu, case, punctuation)
  lenient - also accepts cross-script / spelling variants via a loose phonetic romanisation + fuzzy ratio
Both modes treat the LAST token of a reading as a prefix (Tamil/Hindi suffixes: முக்காலுக்கு, बजे etc.).
"""
import re, unicodedata
from functools import lru_cache
from indic_transliteration import sanscript
from rapidfuzz.fuzz import ratio

DEVA = (0x0900, 0x097F)
TAML = (0x0B80, 0x0BFF)


def script_of(tok):
    for ch in tok:
        o = ord(ch)
        if DEVA[0] <= o <= DEVA[1]: return "deva"
        if TAML[0] <= o <= TAML[1]: return "taml"
        if ch.isascii() and ch.isalpha(): return "latn"
    return "other"


def norm_text(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("़", "")            # nukta: ज़ -> ज, ड़ -> ड
    s = s.replace("ँ", "ं")      # chandrabindu -> anusvara: पाँच -> पांच
    s = s.replace("‌", "").replace("‍", "")
    return s.lower()


def tokenize(s):
    s = norm_text(s)
    out, cur = [], []
    for ch in s:
        cat = unicodedata.category(ch)
        if ch.isspace() or cat[0] in "PSZ":      # punctuation / symbols / separators split tokens
            if cur: out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    if cur: out.append("".join(cur))
    # split digit runs from letters (e.g. "4:30" -> "4","30"; keeps residual digits visible)
    res = []
    for t in out:
        res += [p for p in re.split(r"(\d+)", t) if p]
    return res


@lru_cache(maxsize=100000)
def loose(tok):
    sc = script_of(tok)
    if sc == "deva":
        r = sanscript.transliterate(tok, sanscript.DEVANAGARI, sanscript.IAST)
    elif sc == "taml":
        r = sanscript.transliterate(tok, sanscript.TAMIL, sanscript.IAST)
    else:
        r = tok
    r = unicodedata.normalize("NFKD", r)
    r = "".join(c for c in r if not unicodedata.combining(c)).lower()
    r = re.sub(r"[^a-z0-9]", "", r)
    if sc in ("deva", "taml") and len(r) > 2 and r.endswith("a") and not r.endswith("aa"):
        r = r[:-1]                              # inherent schwa
    for a, b in [("ph", "f"), ("sh", "s"), ("ch", "c"), ("w", "v"), ("z", "j"), ("q", "k"), ("x", "ks"),
                 ("ee", "i"), ("oo", "u"), ("ou", "u"), ("au", "o"), ("ai", "e"), ("ay", "e"), ("y", "i")]:
        r = r.replace(a, b)
    r = r.replace("h", "")
    r = re.sub(r"(.)\1+", r"\1", r)             # collapse doubles
    return r


def tok_eq(out_tok, ref_tok, lenient, prefix=False):
    if out_tok == ref_tok: return True
    if prefix:
        stem = ref_tok.rstrip("்्")    # drop final pulli/virama
        if len(stem) >= 2 and out_tok.startswith(stem): return True
    if not lenient: return False
    a, b = loose(out_tok), loose(ref_tok)
    if not a or not b: return False
    if a == b: return True
    if prefix and len(b) >= 5 and a.startswith(b[:-1]): return True
    if min(len(a), len(b)) >= 4 and abs(len(a) - len(b)) <= 2 and ratio(a, b) >= 85: return True
    return False


def find_phrase(out_toks, ref_toks, lenient):
    n = len(ref_toks)
    for i in range(len(out_toks) - n + 1):
        if all(tok_eq(out_toks[i + j], ref_toks[j], lenient, prefix=(j == n - 1)) for j in range(n)):
            return True
    return False


def match_any_reading(out_toks, readings, lenient):
    return any(find_phrase(out_toks, tokenize(r), lenient) for r in readings if tokenize(r))


# ---------------------------------------------------------------- IDs (Appendix B, generated readings)
EN_D = "zero one two three four five six seven eight nine".split()
HI_D = "शून्य एक दो तीन चार पांच छह सात आठ नौ".split()
HI_D_ALT = {0: ["जीरो", "ज़ीरो", "सुन्न"], 6: ["छः", "छे"]}
EN_D_DEVA = "जीरो वन टू थ्री फोर फाइव सिक्स सेवन एट नाइन".split()
TA_D = "பூஜ்ஜியம் ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது".split()
TA_D_ALT = {0: ["சைபர்", "ஜீரோ", "பூஜ்யம்"], 1: ["ஒண்ணு", "ஒன்னு"], 2: ["ரெண்டு"], 3: ["மூணு"], 4: ["நாலு"], 5: ["அஞ்சு"]}
EN_D_TAML = "ஜீரோ ஒன் டூ த்ரீ ஃபோர் ஃபைவ் சிக்ஸ் செவன் எய்ட் நைன்".split()

HI_1_99 = ("एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
           "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस "
           "सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
           "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ "
           "अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी "
           "बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे "
           "सत्तानवे अट्ठानवे निन्यानवे").split()
assert len(HI_1_99) == 99
EN_TEENS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
EN_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

LETTERS_LATN = {
    "a": ["a", "ay", "ae", "ei"], "b": ["b", "bee", "bi"], "c": ["c", "see", "si"], "d": ["d", "dee", "di"],
    "e": ["e", "ee", "i"], "f": ["f", "ef", "eff"], "g": ["g", "gee", "ji", "jee"], "h": ["h", "aitch", "etch", "ech", "edge"],
    "i": ["i", "eye", "ai"], "j": ["j", "jay", "je"], "k": ["k", "kay", "ke"], "l": ["l", "el", "ell"], "m": ["m", "em"],
    "n": ["n", "en"], "o": ["o", "oh"], "p": ["p", "pee", "pi"], "q": ["q", "queue", "kyu", "cue"], "r": ["r", "ar", "aar"],
    "s": ["s", "es", "ess"], "t": ["t", "tee", "ti"], "u": ["u", "you", "yu"], "v": ["v", "vee", "vi"],
    "w": ["w", "double you", "double u", "dabalyu"], "x": ["x", "ex", "eks"], "y": ["y", "why", "wai"], "z": ["z", "zed", "zee", "jed"],
}
LETTERS_DEVA = dict(zip("abcdefghijklmnopqrstuvwxyz",
    ["ए", "बी", "सी", "डी", "ई", "एफ", "जी", "एच", "आई", "जे", "के", "एल", "एम", "एन", "ओ", "पी", "क्यू", "आर", "एस", "टी", "यू",
     "वी", "डब्ल्यू", "एक्स", "वाई", "जेड"]))
LETTERS_DEVA_ALT = {"h": ["एचं", "ऐच"], "z": ["जी", "ज़ेड", "ज़ी"], "w": ["डबल्यू", "डबल यू"], "r": ["आर"], "o": ["ओ"]}
LETTERS_TAML = dict(zip("abcdefghijklmnopqrstuvwxyz",
    ["ஏ", "பி", "சி", "டி", "ஈ", "எஃப்", "ஜி", "எச்", "ஐ", "ஜே", "கே", "எல்", "எம்", "என்", "ஓ", "பி", "க்யூ", "ஆர்", "எஸ்", "டி",
     "யூ", "வி", "டபிள்யூ", "எக்ஸ்", "வை", "இசட்"]))
LETTERS_TAML_ALT = {"h": ["ஹெச்", "ஹெச்"], "f": ["எப்"], "z": ["ஜெட்", "ஸெட்"], "w": ["டபுள்யூ"]}

AT = ["at", "at the rate", "at rate", "एट", "ऐट", "एट द रेट", "एट दि रेट", "ऐट द रेट", "ஆட்", "அட்", "ஆட் தி ரேட்", "அட் தி ரேட்"]
DOT = ["dot", "डॉट", "डोट", "டாட்", "டாட்"]


def _digit_alts(d):
    alts = [EN_D[d], HI_D[d], EN_D_DEVA[d], TA_D[d], EN_D_TAML[d]] + HI_D_ALT.get(d, []) + TA_D_ALT.get(d, [])
    if d == 0: alts += ["o", "oh"]
    return alts


TA_TEEN_P = "பத்து பதினொன்று பன்னிரண்டு பதின்மூன்று பதினான்கு பதினைந்து பதினாறு பதினேழு பதினெட்டு பத்தொன்பது".split()
TA_TENS_P = "_ _ இருபது முப்பது நாற்பது ஐம்பது அறுபது எழுபது எண்பது தொண்ணூறு".split()
TA_TC_P = "_ _ இருபத்து முப்பத்து நாற்பத்து ஐம்பத்து அறுபத்து எழுபத்து எண்பத்து தொண்ணூற்று".split()
_VS = {"அ": "", "ஆ": "ா", "இ": "ி", "ஈ": "ீ", "உ": "ு", "ஊ": "ூ", "எ": "ெ", "ஏ": "ே", "ஐ": "ை", "ஒ": "ொ", "ஓ": "ோ"}


def _ta_pair(n):
    """Tamil readings of a two-digit group 10-99 (spaced, colloquial -தி and fused forms)."""
    if n < 20: return [TA_TEEN_P[n - 10]]
    a, b = divmod(n, 10)
    if b == 0: return [TA_TENS_P[a]]
    u = TA_D[b]; c = TA_TC_P[a]
    out = [f"{c} {u}", f"{c[:-1]}ி {u}"]
    if u[0] in _VS: out.append(c[:-1] + _VS[u[0]] + u[1:])
    return out


def _pair_alts(a, b):
    n = 10 * a + b
    if a == 0: return []
    en = EN_TEENS[n - 10] if n < 20 else (EN_TENS[a] if b == 0 else f"{EN_TENS[a]} {EN_D[b]}")
    alts = [en, HI_1_99[n - 1]] + _ta_pair(n)
    if a == b: alts += [f"double {EN_D[a]}", f"डबल {EN_D_DEVA[a]}", f"டபுள் {EN_D_TAML[a]}"]
    return alts


def _letter_alts(c):
    return (LETTERS_LATN[c] + [LETTERS_DEVA[c]] + LETTERS_DEVA_ALT.get(c, []) +
            [LETTERS_TAML[c]] + LETTERS_TAML_ALT.get(c, []))


def id_units(id_str, word_parts):
    s, units, i = id_str.lower(), [], 0
    wps = sorted([w.lower() for w in word_parts], key=len, reverse=True)
    while i < len(s):
        w = next((w for w in wps if s.startswith(w, i)), None)
        if w:
            units.append(("word", w)); i += len(w); continue
        c = s[i]; i += 1
        if c.isdigit(): units.append(("digit", int(c)))
        elif c.isalpha(): units.append(("letter", c))
        elif c == "@": units.append(("at", c))
        elif c == ".": units.append(("dot", c))
        # spaces, '-', '#', '/' are not read
    return units


def _unit_readings(u):
    k, v = u
    if k == "digit": return _digit_alts(v)
    if k == "letter": return _letter_alts(v) + ([v] if False else [])
    if k == "word": return [v]   # cross-script spellings handled by lenient loose() matching
    if k == "at": return AT
    if k == "dot": return DOT


def match_id(out_toks, id_str, word_parts, lenient):
    units = id_units(id_str, word_parts)
    U = len(units)
    read = [[tokenize(r) for r in _unit_readings(u)] for u in units]
    letter_only = [u[0] == "letter" for u in units]

    def consume(seq_toks, ti):
        n = len(seq_toks)
        if ti + n > len(out_toks): return None
        if all(tok_eq(out_toks[ti + j], seq_toks[j], lenient) for j in range(n)): return ti + n
        return None

    memo = {}

    def dp(ui, ti):
        if ui == U: return True
        key = (ui, ti)
        if key in memo: return memo[key]
        ok = False
        for seq in read[ui]:                                   # one unit
            nt = consume(seq, ti)
            if nt is not None and dp(ui + 1, nt): ok = True; break
        if not ok and ui + 1 < U and units[ui][0] == units[ui + 1][0] == "digit":   # digit pair
            for alt in _pair_alts(units[ui][1], units[ui + 1][1]):
                nt = consume(tokenize(alt), ti)
                if nt is not None and dp(ui + 2, nt): ok = True; break
        if not ok and ti < len(out_toks):                      # several letters fused in one token (एमएच, MH)
            t = out_toks[ti]
            for k in range(2, 5):
                if ui + k > U or not all(letter_only[ui:ui + k]): break
                chars = "".join(units[ui + j][1] for j in range(k))
                if t == chars or (script_of(t) != "latn" and _fused(t, units[ui:ui + k])):
                    if dp(ui + k, ti + 1): ok = True; break
        memo[key] = ok
        return ok

    return any(dp(0, s) for s in range(len(out_toks)))


def _fused(tok, letter_units):
    cands = [""]
    for _, c in letter_units:
        forms = [LETTERS_DEVA[c], LETTERS_TAML[c]] + LETTERS_DEVA_ALT.get(c, []) + LETTERS_TAML_ALT.get(c, [])
        cands = [p + norm_text(f) for p in cands for f in forms][:400]
    return tok in cands


RESIDUAL = re.compile(r"[0-9०-९₹%@]|\b(?:rs|inr)\b", re.I)


def residual_symbols(text):
    """Characters a TTS frontend should never see (digits, ₹, %, @). Count of occurrences."""
    return len(RESIDUAL.findall(text))
