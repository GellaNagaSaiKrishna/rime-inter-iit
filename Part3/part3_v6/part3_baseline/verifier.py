"""Checks a model rewrite and falls back to rules v3 when it fails.

A model output is accepted only if all three hold:
  1. no digits, ₹, % or @ are left (everything must be spoken);
  2. for every fact the rules read reliably (₹ amounts, %, h:mm times, dd/mm dates, month-name dates, emails/UPI,
     vehicle numbers, phone numbers, alphanumeric IDs), the rules' spoken form appears in the output;
     formats the rules do not cover (Rs., 6.45 pm, 25.03.2027, counts) are left to the model;
  3. at least 90% of the reply's own words (non-fact words) are still there (no translation, no dropped words).
Otherwise the reply is replaced by the rules-v3 rewrite.
"""
import re
import rules_frontend as R
from translit import LEX

R.ID_DIGIT_LANG["ta"] = "ta"
# rules whose readings we trust, by their position in R.RULES
RELIABLE = {0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 13}
FORMAT_WORDS = {"rs", "inr", "rupaye", "ரூபாய்", "l", "cr", "lakh", "crore", "am", "pm", "percent", "to",
                "st", "nd", "rd", "th", "#", "plus", "ji"}
FORMAT_WORDS |= {m.lower() for m in R.MONTHS[1:]} | {m[:3].lower() for m in R.MONTHS[1:]} | {"+", "+91"}


def reliable_readings(raw, L):
    taken, out = [], []
    for i, (pat, fn) in enumerate(R.RULES):
        for m in re.finditer(pat, raw):
            if any(m.start() < b and a < m.end() for a, b in taken): continue
            taken.append((m.start(), m.end()))
            if i == 3 and int(m.group(1)) > 12: continue      # 18:45 is left to the model
            if i == 13 and re.fullmatch(r"\d{1,2}(st|nd|rd|th)", m.group(0)): continue   # 22nd is an ordinal, not an ID
            if i in RELIABLE:
                sp = fn(m, L)
                if sp != m.group(0): out.append((m.group(0), sp))
    return out, taken


def own_words(raw, taken):
    keep = [raw[i] if not any(a <= i < b for a, b in taken) else " " for i in range(len(raw))]
    ws = re.split(r"[\s.,!?;:()\"'\-–/।]+", "".join(keep))
    return [w for w in ws if w and not re.search(r"[\d₹%@]", w) and w.lower() not in FORMAT_WORDS]


def check(raw, out, L):
    if re.search(r"[0-9₹%@]", out): return False, "symbols left"
    norm = " ".join(out.split())
    facts, taken = reliable_readings(raw, L)
    for span, sp in facts:
        if " ".join(sp.split()) not in norm: return False, f"fact {span!r}"
    ws = own_words(raw, taken)
    if ws:
        outw = set(re.split(r"[\s.,!?;:()\"'\-–/।]+", out))
        kept = sum(w in outw or LEX.get(w.lower()) in outw for w in ws) / len(ws)   # आपका counts as aapka
        if kept < 0.9: return False, f"words kept {kept:.2f}"
    return True, "ok"


TRANSLIT = [False]                                    # set True for a v6 model: the fallback also transliterates


def verified(raw, out, L):
    ok, why = check(raw, out, L)
    if ok: return out, ok, why
    fb = R.rewrite(raw, L)
    if TRANSLIT[0] and L == "hi":
        from translit import translit_hi
        fb = translit_hi(fb)
    return fb, ok, why
