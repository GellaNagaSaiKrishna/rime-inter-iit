"""Part 3 'current' system (mid-term): a rules-only frontend.

Finds amounts, percentages, times, dates, IDs and numbers with regexes and replaces each with its spoken
form; everything else in the reply is left unchanged (no LLM, so no translation, no invented numbers).
Hindi-English: Hindi number words in Devanagari (IDs: English letter names + English digits).
Tamil-English (v2): Tamil number, date and time words (v1 used English words, which the Tamil voice read badly).

python rules_frontend.py --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/rules_rewrites.jsonl
Output rows match rewrite.py: {"id","pair","raw","rewrite","llm_seconds"} (llm_seconds = rule time).
"""
import argparse, json, re, time

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
HI99 = ("शून्य एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
        "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस "
        "सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
        "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ "
        "अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी "
        "बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे "
        "सत्तानवे अट्ठानवे निन्यानवे").split()
MONTHS = "_ January February March April May June July August September October November December".split()
TA_MONTHS = "_ ஜனவரி பிப்ரவரி மார்ச் ஏப்ரல் மே ஜூன் ஜூலை ஆகஸ்ட் செப்டம்பர் அக்டோபர் நவம்பர் டிசம்பர்".split()
HI_MONTHS = "_ जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
MON_IDX = {m.lower(): i for i, m in enumerate(MONTHS) if i} | {m[:3].lower(): i for i, m in enumerate(MONTHS) if i}
ORD = {1: "first", 2: "second", 3: "third", 5: "fifth", 8: "eighth", 9: "ninth", 12: "twelfth"}


def en99(n): return ONES[n] if n < 20 else TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
def en(n):
    if n < 100: return en99(n)
    out = []
    for u, w in [(10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred")]:
        if n >= u: out.append(f"{en(n // u)} {w}"); n %= u
    if n: out.append(en99(n))
    return " ".join(out)
def hi(n):
    if n < 100: return HI99[n]
    out = []
    for u, w in [(10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ")]:
        if n >= u: out.append(f"{hi(n // u)} {w}"); n %= u
    if n: out.append(HI99[n])
    return " ".join(out)
# ---- Tamil number words (v2: Tamil-English replies get Tamil words, not English) ----
TA_U = "_ ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது".split()
TA_TEEN = "பத்து பதினொன்று பன்னிரண்டு பதின்மூன்று பதினான்கு பதினைந்து பதினாறு பதினேழு பதினெட்டு பத்தொன்பது".split()
TA_T = "_ _ இருபது முப்பது நாற்பது ஐம்பது அறுபது எழுபது எண்பது தொண்ணூறு".split()
TA_TC = "_ _ இருபத்து முப்பத்து நாற்பத்து ஐம்பத்து அறுபத்து எழுபத்து எண்பத்து தொண்ணூற்று".split()
TA_H = "_ நூறு இருநூறு முந்நூறு நானூறு ஐநூறு அறுநூறு எழுநூறு எண்ணூறு தொள்ளாயிரம்".split()
TA_DIGIT = ["பூஜ்ஜியம்"] + TA_U[1:]
VSIGN = {"அ": "", "ஆ": "ா", "இ": "ி", "ஈ": "ீ", "உ": "ு", "ஊ": "ூ", "எ": "ெ", "ஏ": "ே", "ஐ": "ை", "ஒ": "ொ", "ஓ": "ோ"}

def ta_join(a, b):
    """Fuse a word ending in -u with a vowel-initial word: இருபத்து + ஒன்று -> இருபத்தொன்று."""
    if a.endswith("ு") and b[:1] in VSIGN:
        return a[:-1] + VSIGN[b[0]] + b[1:]
    return f"{a} {b}"

def ta_comb(w):
    """Combining form used when more follows: ஆயிரம் -> ஆயிரத்து, நூறு -> நூற்று, லட்சம் -> லட்சத்து."""
    if w.endswith("ம்"): return w[:-2] + "த்து"
    if w.endswith("று"): return w[:-2] + "ற்று"
    if w.endswith("டி"): return w + "யே"
    return w

def ta99(n):
    if n < 10: return TA_U[n] if n else "பூஜ்ஜியம்"
    if n < 20: return TA_TEEN[n - 10]
    t, u = divmod(n, 10)
    return TA_T[t] if u == 0 else ta_join(TA_TC[t], TA_U[u])

def ta_thousands(n):                       # n thousand, fused: மூவாயிரம், நாலாயிரம், எழுபத்தைந்தாயிரம்
    if n == 1: return "ஆயிரம்"
    w = ta(n)
    if w.endswith("மூன்று"): return w[:-len("மூன்று")] + "மூவாயிரம்"
    return ta_join(w, "ஆயிரம்")

def ta(n):
    if n < 100: return ta99(n)
    parts = []
    for u, unit in [(10**7, "கோடி"), (10**5, "லட்சம்")]:
        if n >= u:
            q = n // u; parts.append(f"{'ஒரு' if q == 1 else ta(q)} {unit}"); n %= u
    if n >= 1000: parts.append(ta_thousands(n // 1000)); n %= 1000
    if n >= 100: parts.append(TA_H[n // 100]); n %= 100
    if n: parts.append(ta99(n))
    # every part except the last takes its combining form
    out = [p.rsplit(" ", 1) for p in parts]
    words = [(" ".join(x[:-1] + [ta_comb(x[-1])]) if i < len(out) - 1 else " ".join(x)) for i, x in enumerate(out)]
    return " ".join(words)

def num(n, L): return hi(n) if L == "hi" else ta(n)
def digits(s, L): return " ".join((HI99[int(c)] if L == "hi" else TA_DIGIT[int(c)] if L == "ta" else ONES[int(c)]) for c in s)
def en_ord(n):
    if n in ORD: return ORD[n]
    if n < 20: return ONES[n] + "th"
    t, o = divmod(n, 10)
    return TENS[t][:-1] + "ieth" if o == 0 else f"{TENS[t]} {ORD.get(o, ONES[o] + 'th')}"
def year(y, L):
    if L == "hi": return hi(y)
    if L == "ta": return ta(y)
    return f"{en99(y // 100)} {en99(y % 100)}" if y % 100 >= 10 else en(y)

def decimal(s, L):                       # "2.35" -> "two point three five"
    a, b = s.split(".")
    return f"{num(int(a), L)} {'दशमलव' if L == 'hi' else 'புள்ளி'} {digits(b, L)}"

def amount(m, L):
    whole, dec, scale = m.group(1).replace(",", ""), m.group(2), (m.group(3) or "").lower()
    rs = "रुपये" if L == "hi" else "ரூபாய்"
    scale_w = {"lakh": ("लाख", "லட்சம்"), "l": ("लाख", "லட்சம்"), "crore": ("करोड़", "கோடி"), "cr": ("करोड़", "கோடி")}.get(scale)
    if scale_w:
        n = decimal(whole + dec, L) if dec else ("ஒரு" if L == "ta" and int(whole) == 1 else num(int(whole), L))
        return f"{n} {scale_w[0] if L == 'hi' else scale_w[1]} {rs}"
    if dec and int(dec[1:] or 0):
        p = int(dec[1:3].ljust(2, "0"))
        return f"{num(int(whole), L)} {rs} {num(p, L)} {'पैसे' if L == 'hi' else 'பைசா'}"
    return f"{num(int(whole), L)} {rs}"

def clock(h, m, ap, L):
    h, m = int(h), int(m)
    if L == "hi":
        if m == 0: return f"{HI99[h]} बजे"
        if m == 15: return f"सवा {HI99[h]}"
        if m == 30: return {1: "डेढ़", 2: "ढाई"}.get(h, f"साढ़े {HI99[h]}")
        if m == 45: return f"पौने {HI99[h % 12 + 1]}"
        return f"{HI99[h]} बजकर {HI99[m]} मिनट"
    hw = ta99(h)                         # Tamil: ஆறே கால், நாலரை, ஆறே முக்கால், else "ஆறு மணி நாற்பது"
    if m == 0: return f"{hw} மணி"
    if m == 15: return (hw[:-1] + "ே" if hw.endswith("ு") else hw) + " கால்"
    if m == 30: return ta_join(hw, "அரை").replace(" ", "") if hw.endswith("ு") else f"{hw} அரை"
    if m == 45: return (hw[:-1] + "ே" if hw.endswith("ு") else hw) + " முக்கால்"
    return f"{hw} {ta99(m)}"

def date(d, mo, y, L):
    d, mo = int(d), int(mo)
    s = f"{HI99[d]} {HI_MONTHS[mo]}" if L == "hi" else f"{TA_MONTHS[mo]} {ta99(d)}"
    return s + (f" {year(int(y), L)}" if y else "")

LETTER = lambda c: c.upper()
ID_DIGIT_LANG = {"hi": "en", "ta": "en"}      # --ta_id_digits ta -> Tamil digit words inside Tamil IDs
EMAIL_WORDS = {"gmail", "yahoo", "outlook", "hotmail", "rediffmail", "com", "org", "net", "in", "co", "help", "support", "info"}
def spell_id(tok, L):
    out, after_at = [], False
    for part in re.findall(r"[A-Za-z]+|\d+|[@.]", tok):
        if part == "@": after_at = True
        if after_at and part.isalpha() and part.lower() not in EMAIL_WORDS:
            out.append(" ".join(LETTER(c) for c in part)); continue
        if part == "@": out.append("at the rate")
        elif part == ".": out.append("dot")
        elif part.isdigit(): out.append(digits(part, ID_DIGIT_LANG[L]))
        elif part.islower() and len(part) >= 3: out.append(part)          # word part of an email / UPI id
        else: out.append(" ".join(LETTER(c) for c in part))
    return " ".join(out)

MONTH_RE = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
RULES = [
    # emails / UPI ids
    (r"[\w.]+@[\w.]+", lambda m, L: spell_id(m.group(0).rstrip("."), L)),
    # amounts
    (r"₹\s?(\d[\d,]*)(\.\d+)?(?:\s?((?i:lakh|crore|cr|l))\b)?", amount),
    # percentages
    (r"(\d+(?:\.\d+)?)\s?%", lambda m, L: (decimal(m.group(1), L) if "." in m.group(1) else num(int(m.group(1)), L))
                                           + (" प्रतिशत" if L == "hi" else " சதவீதம்")),
    # times
    (r"\b(\d{1,2}):(\d{2})(?:\s?(AM|PM))?", lambda m, L: clock(m.group(1), m.group(2), m.group(3), L)),
    # numeric dates dd/mm(/yyyy)
    (r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b", lambda m, L: date(m.group(1), m.group(2), m.group(3), L)),
    # "7 December", "5th March"
    (r"\b(\d{1,2})(?:st|nd|rd|th)?\s" + MONTH_RE, lambda m, L: date(m.group(1), MON_IDX[m.group(2).lower()], None, L)),
    # "December 7"
    (MONTH_RE + r"\s(\d{1,2})\b", lambda m, L: date(m.group(2), MON_IDX[m.group(1).lower()], None, L)),
    # Tamil ordinal date "7-ஆம்"
    (r"\b(\d{1,2})-ஆம்", lambda m, L: ta_join(ta99(int(m.group(1))), "ஆம்").replace(" ", "")),
    # vehicle numbers "MH 12 AB 4567"
    (r"\b[A-Z]{2}\s?\d{1,2}\s?[A-Z]{1,3}\s?\d{4}\b", lambda m, L: spell_id(m.group(0).replace(" ", ""), L)),
    # IDs joined by - or / ("33-TN-2231-0874", "11893347/62"), at least 6 characters
    (r"\b(?=[A-Za-z0-9/-]*\d)[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)+\b",
     lambda m, L: spell_id(re.sub(r"[-/]", "", m.group(0)), L) if len(re.sub(r"[-/]", "", m.group(0))) >= 6 else m.group(0)),
    # phone numbers with dashes / spaces
    (r"\b\d{3,5}(?:[-\s]\d{3,6}){1,3}\b", lambda m, L: digits(re.sub(r"\D", "", m.group(0)), ID_DIGIT_LANG[L])),
    # comma-grouped numbers without ₹ ("1,284 units")
    (r"\b\d{1,3}(?:,\d{2,3})+\b", lambda m, L: num(int(m.group(0).replace(",", "")), L)),
    # ranges "2-3"
    (r"\b(\d{1,2})-(\d{1,2})\b", lambda m, L: f"{num(int(m.group(1)), L)} {'से ' if L == 'hi' else ''}{num(int(m.group(2)), L)}"),
    # alphanumeric IDs (letters+digits), '#' prefix dropped
    (r"#?\b(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{2,}\b", lambda m, L: spell_id(m.group(0).lstrip("#"), L)),
    # long digit runs = IDs
    (r"\b\d{4,}\b", lambda m, L: digits(m.group(0), ID_DIGIT_LANG[L])),
    # remaining small numbers
    (r"\b\d{1,3}\b", lambda m, L: num(int(m.group(0)), L)),
]

def rewrite(text, L):
    for pat, fn in RULES:
        text = re.sub(pat, lambda m: fn(m, L), text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--translit", action="store_true", help="v4: romanised Hindi words -> Devanagari in hi-en replies")
    ap.add_argument("--ta_id_digits", default="en", choices=["en", "ta"], help="digit words used inside IDs in Tamil replies")
    a = ap.parse_args()
    ID_DIGIT_LANG["ta"] = a.ta_id_digits
    if a.translit:
        from translit import translit_hi
    with open(a.out, "w", encoding="utf-8") as fo:
        for p in a.inputs:
            for l in open(p, encoding="utf-8"):
                if not l.strip(): continue
                r = json.loads(l)
                L = "hi" if (r.get("pair") or r["id"]).startswith("hi") else "ta"
                t0 = time.perf_counter(); out = rewrite(r["text"], L)
                if a.translit and L == "hi": out = translit_hi(out)
                dt = time.perf_counter() - t0
                fo.write(json.dumps({"id": r["id"], "pair": r.get("pair"), "raw": r["text"], "rewrite": out,
                                     "llm_seconds": round(dt, 6)}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
