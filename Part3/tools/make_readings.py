"""Builds part3/answers/readings.csv from part3/inputs/{hi_en,ta_en}.csv.

English + Hindi readings are generated; Tamil readings are hand-written (TA dict).
Currency words (rupees / रुपये / ரூபாய்) are optional before or after an amount and are not repeated in each reading.
IDs: the listed readings are canonical; Appendix B also accepts digits read in groups of two, in either language.
"""
import csv, sys, os

BASE = sys.argv[1] if len(sys.argv) > 1 else "part3"

# ---------------------------------------------------------------- English (Indian system)
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

def en99(n):
    return ONES[n] if n < 20 else TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])

def en(n, and_=False):
    if n < 100: return en99(n)
    parts = []
    for unit, name in [(10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred")]:
        if n >= unit:
            parts.append(f"{en(n // unit)} {name}"); n %= unit
    if n: parts.append(("and " if and_ else "") + en99(n))
    return " ".join(parts)

def en_variants(n):
    v = [en(n)]
    if n % 100 and n > 100: v.append(en(n, True))
    if 1100 <= n <= 9999 and n % 1000 and n // 100 % 10:      # "eleven forty eight", "eleven hundred forty eight"
        h, r = divmod(n, 100)
        v.append(f"{en99(h)} hundred" + (f" {en99(r)}" if r else ""))
        if r: v.append(f"{en99(h)} {en99(r) if r >= 10 else 'oh ' + en99(r)}")
    return v

ORD = {1: "first", 2: "second", 3: "third", 5: "fifth", 8: "eighth", 9: "ninth", 12: "twelfth"}
def en_ord(n):
    if n in ORD: return ORD[n]
    if n < 20: return ONES[n] + "th"
    t, o = divmod(n, 10)
    if o == 0: return TENS[t][:-1] + "ieth"
    return f"{TENS[t]} {ORD.get(o, ONES[o] + 'th')}"

MONTHS = "_ January February March April May June July August September October November December".split()

# ---------------------------------------------------------------- Hindi
HI99 = ("शून्य एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
        "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस "
        "सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
        "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ "
        "अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी "
        "बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे "
        "सत्तानवे अट्ठानवे निन्यानवे").split()
assert len(HI99) == 100

def hi(n):
    if n < 100: return HI99[n]
    parts = []
    for unit, name in [(10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ")]:
        if n >= unit:
            parts.append(f"{hi(n // unit)} {name}"); n %= unit
    if n: parts.append(HI99[n])
    return " ".join(parts)

def hi_variants(n):
    v = [hi(n)]
    if 1100 <= n <= 9999 and n % 1000 and n // 100 % 10:
        h, r = divmod(n, 100)
        v.append(f"{HI99[h]} सौ" + (f" {HI99[r]}" if r else ""))
    if n == 100: v.append("सौ")
    return v

HI_MONTHS = "_ जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()

# ---------------------------------------------------------------- digit/letter reading for IDs
EN_DIG = ONES[:10]
TA_DIG = "பூஜ்ஜியம் ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது".split()
SEP_WORD = {"@": "at the rate", ".": "dot"}

def id_reading(s, digits, words=()):
    out, i, low = [], 0, s.lower()
    while i < len(s):
        w = next((w for w in words if low.startswith(w, i)), None)
        if w: out.append(w); i += len(w); continue
        c = s[i]; i += 1
        if c.isdigit(): out.append(digits[int(c)])
        elif c.isalpha(): out.append(c.upper())
        elif c in SEP_WORD: out.append(SEP_WORD[c])
    return " ".join(out)

def id_readings(s, lang, words=()):
    r = [id_reading(s, EN_DIG, words)]
    r.append(id_reading(s, HI99 if lang == "hi" else TA_DIG, words))
    if "@" in s: r += [x.replace("at the rate", "at") for x in r]
    return r

ID_NOTE = ("Letters as English letter names; digits one at a time or in groups of two, in either language; "
           "every character in order. '-', '/', '#' and spaces may be skipped or read (dash, slash, hash).")

# ---------------------------------------------------------------- times (Hindi + English generated)
def en_time(h, m, suffix=""):
    s = [f"{en99(h)}" if m == 0 else (f"{en99(h)} {en99(m)}" if m >= 10 else f"{en99(h)} oh {en99(m)}")]
    if m == 0: s.append(f"{en99(h)} o'clock")
    if m == 15: s.append(f"quarter past {en99(h)}")
    if m == 30: s.append(f"half past {en99(h)}")
    if m == 45: s.append(f"quarter to {en99(h % 12 + 1)}")
    if suffix: s += [f"{x} {suffix}" for x in s]
    return s

def hi_time(h, m):
    nxt = h % 12 + 1
    if m == 0: return [f"{HI99[h]} बजे", HI99[h]]
    s = [f"{HI99[h]} बजकर {HI99[m]} मिनट", f"{HI99[h]} {HI99[m]}"]
    if m == 15: s.insert(0, f"सवा {HI99[h]}")
    if m == 30: s.insert(0, {1: "डेढ़", 2: "ढाई"}.get(h, f"साढ़े {HI99[h]}"))
    if m == 45: s.insert(0, f"पौने {HI99[nxt]}")
    return s

# ---------------------------------------------------------------- hand-written Tamil
TA = {
 38450: ["முப்பத்தெட்டாயிரத்து நானூற்று ஐம்பது", "முப்பத்தி எட்டாயிரத்தி நானூத்தி அம்பது"],
 1299950: [],  # unused
 "12999.50": ["பன்னிரண்டாயிரத்து தொள்ளாயிரத்து தொண்ணூற்று ஒன்பது ரூபாய் ஐம்பது பைசா"],
 750: ["எழுநூற்று ஐம்பது"], 10000: ["பத்தாயிரம்"], 590: ["ஐநூற்று தொண்ணூறு"], 45000: ["நாற்பத்தைந்தாயிரம்"],
 2385: ["இரண்டாயிரத்து முந்நூற்று எண்பத்தைந்து"], 1148: ["ஆயிரத்து நூற்று நாற்பத்தெட்டு"],
 18760: ["பதினெட்டாயிரத்து எழுநூற்று அறுபது"], "200.75": ["இருநூறு ரூபாய் எழுபத்தைந்து பைசா"],
 299: ["இருநூற்று தொண்ணூற்று ஒன்பது"], 2640: ["இரண்டாயிரத்து அறுநூற்று நாற்பது"],
 9416: ["ஒன்பதாயிரத்து நானூற்று பதினாறு"], 1179: ["ஆயிரத்து நூற்று எழுபத்தொன்பது"],
 14382: ["பதினான்காயிரத்து முந்நூற்று எண்பத்திரண்டு"], 27600: ["இருபத்தேழாயிரத்து அறுநூறு"],
 125000: ["ஒரு லட்சத்து இருபத்தைந்தாயிரம்", "ஒன்றேகால் லட்சம்"], 48000: ["நாற்பத்தெட்டாயிரம்"],
 386: ["முந்நூற்று எண்பத்தாறு"], 23500: ["இருபத்து மூவாயிரத்து ஐநூறு", "இருபத்து மூன்றரை ஆயிரம்"],
 7850: ["ஏழாயிரத்து எண்ணூற்று ஐம்பது"], 2500: ["இரண்டாயிரத்து ஐநூறு", "இரண்டரை ஆயிரம்"],
 "3.75L": ["மூன்றே முக்கால் லட்சம்", "மூன்று லட்சத்து எழுபத்தைந்தாயிரம்", "மூன்று புள்ளி ஏழு ஐந்து லட்சம்"],
 "1.2L": ["ஒரு லட்சத்து இருபதாயிரம்", "ஒன்று புள்ளி இரண்டு லட்சம்"],
 "5L": ["ஐந்து லட்சம்"], "2.35L": ["இரண்டு லட்சத்து முப்பத்தைந்தாயிரம்", "இரண்டு புள்ளி மூன்று ஐந்து லட்சம்"],
 "1.5Cr": ["ஒன்றரை கோடி", "ஒரு கோடியே ஐம்பது லட்சம்", "ஒன்று புள்ளி ஐந்து கோடி"],
 "6.8%": ["ஆறு புள்ளி எட்டு சதவீதம்"], "6.4%": ["ஆறு புள்ளி நான்கு சதவீதம்"], "5%": ["ஐந்து சதவீதம்"],
 "8.35%": ["எட்டு புள்ளி மூன்று ஐந்து சதவீதம்"],
 "35kg": ["முப்பத்தைந்து கிலோ"], "1284u": ["ஆயிரத்து இருநூற்று எண்பத்து நான்கு யூனிட்"], "300mbps": ["முந்நூறு எம் பி பி எஸ்"],
 "seat23": ["இருபத்து மூன்று", "இரண்டு மூன்று"], "seat24": ["இருபத்து நான்கு", "இரண்டு நான்கு"],
 (3, 15): ["மூன்றே கால்", "மூன்று பதினைந்து"], (5, 40): ["ஐந்து நாற்பது"], (10, 30): ["பத்தரை", "பத்து முப்பது"],
 (12, 0): ["பன்னிரண்டு மணி"], (10, 0): ["பத்து மணி"], (2, 45): ["இரண்டே முக்கால்", "இரண்டு நாற்பத்தைந்து"],
 (8, 20): ["எட்டு இருபது", "எட்டு மணி இருபது நிமிடம்"], (7, 0): ["ஏழு மணி"], (11, 0): ["பதினொரு மணி"],
 (9, 30): ["ஒன்பதரை", "ஒன்பது முப்பது"], (4, 5): ["நான்கு ஐந்து", "நாலு மணி அஞ்சு நிமிஷம்"],
 (6, 30): ["ஆறரை", "ஆறு முப்பது"], (4, 30): ["நாலரை", "நான்கரை", "நான்கு முப்பது"],
 "d12-7": ["டிசம்பர் ஏழு", "டிசம்பர் ஏழாம் தேதி"], "d2-15-2027": ["பிப்ரவரி பதினைந்து", "பதினைந்து பிப்ரவரி"],
 "d28": ["இருபத்தெட்டாம் தேதி"], "d3-21": ["மார்ச் இருபத்தொன்று", "மார்ச் இருபத்தொன்றாம் தேதி"],
 "d1-9": ["ஜனவரி ஒன்பது", "ஜனவரி ஒன்பதாம் தேதி"], "d7-31": ["ஜூலை முப்பத்தொன்று", "ஜூலை முப்பத்தொன்றாம் தேதி"],
 "d11-3": ["நவம்பர் மூன்று", "நவம்பர் மூன்றாம் தேதி"], "d12-6": ["டிசம்பர் ஆறு", "டிசம்பர் ஆறாம் தேதி"],
 "d6-19": ["ஜூன் பத்தொன்பது", "ஜூன் பத்தொன்பதாம் தேதி"], "d8-10": ["ஆகஸ்ட் பத்து", "ஆகஸ்ட் பத்தாம் தேதி"],
 "d3-14": ["மார்ச் பதினான்கு", "மார்ச் பதினான்காம் தேதி"], "d5": ["ஐந்தாம் தேதி", "அஞ்சாம் தேதி"],
}

# ---------------------------------------------------------------- item constructors (return type, readings, note)
CUR_NOTE = "Currency word (rupees / रुपये / ரூபாய்) optional, before or after."

def money(n, lang):
    r = en_variants(n) + (hi_variants(n) if lang == "hi" else TA[n])
    return "amount", r, CUR_NOTE

def money_paise(rs, p, lang, ta_key=None):
    r = [f"{en(rs)} rupees {en99(p)} paise", f"{en(rs)} rupees and {en99(p)} paise"]
    r += [f"{hi(rs)} रुपये {HI99[p]} पैसे"] if lang == "hi" else TA[ta_key]
    return "amount", r, "Rupees and paise read separately; 'point …' readings also accepted."

def special(key, en_r, hi_r, lang, note=CUR_NOTE):
    return "amount", en_r + (hi_r if lang == "hi" else TA[key]), note

def pct(key, en_r, hi_r, lang):
    return "amount", en_r + (hi_r if lang == "hi" else TA[key]), "percent / प्रतिशत / परसेंट / சதவீதம் all accepted."

def qty(key, en_r, hi_r, lang):
    return "amount", en_r + (hi_r if lang == "hi" else TA[key]), ""

def date(d, m, lang, year=None, ta_key=None):
    r = [f"{en_ord(d)} {MONTHS[m]}", f"{MONTHS[m]} {en_ord(d)}", f"{en99(d)} {MONTHS[m]}", f"{MONTHS[m]} {en99(d)}"]
    if lang == "hi": r += [f"{HI99[d]} {HI_MONTHS[m]}"]
    else: r += TA[ta_key]
    note = ""
    if year:
        note = f"Year optional; if said: twenty twenty seven / two thousand twenty seven / {'दो हज़ार सत्ताईस' if lang == 'hi' else 'இரண்டாயிரத்து இருபத்தேழு'}."
    return "date", r, note

def day_only(d, lang, ta_key):
    r = [en_ord(d)] + ([f"{HI99[d]} तारीख"] if lang == "hi" else TA[ta_key])
    return "date", r, ""

def time(h, m, lang, suffix=""):
    r = en_time(h, m, suffix) + (hi_time(h, m) if lang == "hi" else TA[(h, m)])
    return "time", r, ("AM/PM, subah/shaam/raat, காலை/மாலை/இரவு optional." if True else "")

def ident(s, lang, words=()):
    return "id", id_readings(s, lang, words), ID_NOTE

def seat(n, lang):
    r = [en99(n), " ".join(EN_DIG[int(c)] for c in str(n))]
    r += [HI99[n], " ".join(HI99[int(c)] for c in str(n))] if lang == "hi" else TA[f"seat{n}"]
    return "id", r, "Seat number: as a number or digit by digit."

# ---------------------------------------------------------------- items per reply: (span, item)
def items(lang):
    L = lang
    tl = lambda d: ("बजे" if L == "hi" else "மணி")
    return {
     1: [("₹38,450", money(38450, L)), ("7 December" if L == "hi" else "December 7", date(7, 12, L, ta_key="d12-7"))],
     2: [("4417", ident("4417", L)),
         (("₹12,09,999.50", money_paise(1209999, 50, L)) if L == "hi" else ("₹12,999.50", money_paise(12999, 50, L, "12999.50")))],
     3: [("₹3.75 lakh", special("3.75L", ["three point seven five lakh", "three lakh seventy five thousand", "three and three quarter lakh"],
                                ["पौने चार लाख", "तीन लाख पचहत्तर हज़ार", "तीन दशमलव सात पांच लाख", "तीन पॉइंट सात पांच लाख"], L)),
         ("15/02/2027", date(15, 2, L, year=2027, ta_key="d2-15-2027")),
         ("6.8%", pct("6.8%", ["six point eight percent"], ["छह दशमलव आठ प्रतिशत", "छह पॉइंट आठ परसेंट"], L))],
     4: [(("tejaswini.r22@okhdfcbank", ident("tejaswini.r22@okhdfcbank", L, ["tejaswini", "bank"])) if L == "hi"
          else ("sowmya.k22@okaxis", ident("sowmya.k22@okaxis", L, ["sowmya", "axis"]))),
         ("₹750", money(750, L))],
     5: [(("SBIN004521", ident("SBIN004521", L)) if L == "hi" else ("IOBA0001823", ident("IOBA0001823", L))),
         ("30827715964", ident("30827715964", L))],
     6: [("₹10,000", money(10000, L)), ("₹590", money(590, L))],
     7: [(("28 tareekh", day_only(28, L, "d28")) if L == "hi" else ("28-ஆம்", day_only(28, L, "d28"))),
         ("₹1.2 lakh", special("1.2L", ["one point two lakh", "one lakh twenty thousand"],
                               ["एक लाख बीस हज़ार", "एक दशमलव दो लाख", "एक पॉइंट दो लाख"], L))],
     8: [("004517", ident("004517", L)), ("3:15 PM", time(3, 15, L, "p m")), ("₹45,000", money(45000, L))],
     9: [("6E 6173", ident("6E6173", L)), ("5:40", time(5, 40, L))],
     10: [("8204617735", ident("8204617735", L)), ("S4", ident("S4", L))],
     11: [("10:30", time(10, 30, L)), ("23", seat(23, L)), ("24", seat(24, L))],
     12: [("HTL-2209-QX", ident("HTL-2209-QX", L)), ("21 March" if L == "hi" else "March 21", date(21, 3, L, ta_key="d3-21")),
          ("12 baje" if L == "hi" else "12 மணி", time(12, 0, L))],
     13: [("₹2,385", money(2385, L)), ("10 baje" if L == "hi" else "10 மணி", time(10, 0, L))],
     14: [(("KA 05 MN 7731", ident("KA05MN7731", L)) if L == "hi" else ("TN 22 BK 7731", ident("TN22BK7731", L)))]
         + ([] if L == "hi" else [("98450 31277", ident("9845031277", L))]),
     15: [(("24-1009875531" if L == "hi" else "24/1009875531"), ident("24-1009875531" if L == "hi" else "24/1009875531", L))],
     16: [("2:45 PM", time(2, 45, L, "p m"))],
     17: [("LB7781203", ident("LB7781203", L)), ("6.4%", pct("6.4%", ["six point four percent"], ["छह दशमलव चार प्रतिशत", "छह पॉइंट चार परसेंट"], L))],
     18: [("9 January" if L == "hi" else "January 9", date(9, 1, L, ta_key="d1-9")), ("8:20", time(8, 20, L))],
     19: [("7718 2094 5560", ident("771820945560", L)), ("₹5 lakh", special("5L", ["five lakh"], ["पांच लाख"], L))],
     20: [(("PH-5190" if L == "hi" else "PH-55190"), ident("PH-5190" if L == "hi" else "PH-55190", L)), ("₹1,148", money(1148, L)), ("7 baje" if L == "hi" else "7 மணி", time(7, 0, L))],
     21: [(("98450 31277", ident("9845031277", L)) if L == "hi" else ("94440 18265", ident("9444018265", L)))],
     22: [("ABCPK4729L", ident("ABCPK4729L", L))],
     23: [("₹18,760", money(18760, L)), ("31st July" if L == "hi" else "July 31", date(31, 7, L, ta_key="d7-31")),
          ("5%", pct("5%", ["five percent"], ["पांच प्रतिशत", "पांच परसेंट"], L))],
     24: [(("DL-1420190034871", ident("DL-1420190034871", L)) if L == "hi" else ("TN-0920190034871", ident("TN-0920190034871", L)))],
     25: [(("RC/UP/2231/0874", ident("RC/UP/2231/0874", L)) if L == "hi" else ("33-TN-2231-0874", ident("33-TN-2231-0874", L))),
          ("35 kilo" if L == "hi" else "35 கிலோ", qty("35kg", ["thirty five kilo", "thirty five kilos"], ["पैंतीस किलो"], L))],
     26: [("₹200.75", money_paise(200, 75, L, "200.75")), ("3 November" if L == "hi" else "November 3", date(3, 11, L, ta_key="d11-3"))],
     27: [(("XKP1234567", ident("XKP1234567", L)) if L == "hi" else ("TNX1234567", ident("TNX1234567", L))),
          ("11 baje" if L == "hi" else "11 மணி", time(11, 0, L))],
     28: [(("#FK4458213", ident("FK4458213", L)) if L == "hi" else ("#AMZ4458213", ident("AMZ4458213", L))), ("4821", ident("4821", L))],
     29: [("₹299", money(299, L)), ("6 December" if L == "hi" else "December 6", date(6, 12, L, ta_key="d12-6"))],
     30: [("CMP90217", ident("CMP90217", L))],
     31: [("₹2,640", money(2640, L))],
     32: [("0045193320", ident("0045193320", L)),
          ("1,284 units", qty("1284u", [f"{x} units" for x in en_variants(1284)], [f"{x} यूनिट" for x in hi_variants(1284)], L)),
          ("₹9,416", money(9416, L))],
     33: [("300 Mbps", qty("300mbps", ["three hundred M B P S", "three hundred megabits per second", "three hundred mbps"],
                          ["तीन सौ एमबीपीएस", "तीन सौ M B P S"], L)), (("₹1,169", money(1169, L)) if L == "hi" else ("₹1,179", money(1179, L)))],
     34: [(("ZD-778041" if L == "hi" else "ZD/778041"), ident("ZD-778041" if L == "hi" else "ZD/778041", L)), ("help@quickfix.in", ident("help@quickfix.in", L, ["help", "quickfix", "quick fix"]))],
     35: [("739205", ident("739205", L))],
     36: [("3001/52731198/00", ident("3001/52731198/00", L)), ("₹14,382", money(14382, L)),
          ("19 June" if L == "hi" else "June 19", date(19, 6, L, ta_key="d6-19"))],
     37: [("₹2.35 lakh", special("2.35L", ["two point three five lakh", "two lakh thirty five thousand"],
                                ["दो लाख पैंतीस हज़ार", "दो दशमलव तीन पांच लाख", "दो पॉइंट तीन पांच लाख"], L))],
     38: [("₹27,600", money(27600, L))],
     39: [("₹1,25,000", special(125000, ["one lakh twenty five thousand", "one and a quarter lakh"],
                               ["एक लाख पच्चीस हज़ार", "सवा लाख"], L)),
          ("10 August" if L == "hi" else "August 10", date(10, 8, L, ta_key="d8-10")), ("23B1047", ident("23B1047", L))],
     40: [("14/03", date(14, 3, L, ta_key="d3-14")), ("9:30", time(9, 30, L)),
          (("DL-0412", ident("DL-0412", L)) if L == "hi" else ("TN/0412", ident("TN/0412", L)))],
     41: [("₹48,000", money(48000, L)), ("6612", ident("6612", L))],
     42: [("B-204", ident("B-204", L))],
     43: [("₹386", money(386, L)), ("4:05", time(4, 5, L))],
     44: [("Z71234095", ident("Z71234095", L))],
     45: [("₹23,500", money(23500, L))],
     46: [("₹7,850", money(7850, L)),
          (("MH 02 DK 9045", ident("MH02DK9045", L)) if L == "hi" else ("TN 09 DK 9045", ident("TN09DK9045", L))), ("6:30", time(6, 30, L))],
     47: [("₹2,500", money(2500, L)), (("5 tareekh", day_only(5, L, "d5")) if L == "hi" else ("5-ஆம்", day_only(5, L, "d5"))),
          ("11893347/62", ident("11893347/62", L))],
     48: [("LN00449283", ident("LN00449283", L))],
     49: [("4:30", time(4, 30, L))],
     50: [("₹1.5 crore", special("1.5Cr", ["one point five crore", "one crore fifty lakh", "one and a half crore"],
                                ["डेढ़ करोड़", "एक करोड़ पचास लाख", "एक दशमलव पांच करोड़", "वन पॉइंट फाइव करोड़"], L)),
          (("8.35", ("amount", ["eight point three five", "आठ दशमलव तीन पांच", "आठ पॉइंट तीन पांच"], "Interest rate; 'percent / प्रतिशत / दर' after it optional."))
           if L == "hi" else ("8.35%", pct("8.35%", ["eight point three five percent"], ["आठ दशमलव तीन पांच प्रतिशत", "आठ पॉइंट तीन पांच परसेंट"], L)))],
    }

# readings heard in the human recordings and confirmed correct
EXTRA = {
 "hi-001-1": ["thirty eight thousand four fifty"],
 "hi-002-2": ["बारह लाख नौ हज़ार नौ सौ निन्यानवे पॉइंट पचास", "twelve lakh nine thousand nine hundred ninety nine point fifty"],
 "hi-003-2": ["पंद्रह दो दो हज़ार सत्ताईस"],
 "hi-004-2": ["साढ़े सात सौ"],
 "hi-006-2": ["five ninety"],
 "hi-040-1": ["चौदह तीन"],
 "hi-042-1": ["B दो सौ चार", "B two hundred four", "B two oh four"],
 # Tamil-English: colloquial forms heard in the recordings
 "ta-001-1": ["முப்பத்தி எட்டாயிரத்தி நானூற்றி ஐம்பது"],
 "ta-002-2": ["பன்னெண்டாயிரத்தி தொள்ளாயிரத்தி தொண்ணூத்தொன்பது ரூபாய் ஐம்பது பைசா", "பன்னெண்டாயிரத்தி தொள்ளாயிரத்தி தொண்ணூத்தொன்பது புள்ளி ஐம்பது"],
 "ta-003-1": ["மூனு புள்ளி எழுவத்தஞ்சு லட்சம்", "மூன்று புள்ளி எழுபத்தைந்து லட்சம்"],
 "ta-003-2": ["பதினஞ்சு இரண்டு இரண்டாயிரத்தி இருபத்தி ஏழு"],
 "ta-004-2": ["எழுநூற்றி ஐம்பது"],
 "ta-006-2": ["ஐநூத்தி தொன்னூறு"],
 "ta-007-2": ["ஒன்னு புள்ளி இரண்டு லட்சம்"],
 "ta-008-2": ["மூனு பதினஞ்சு"],
 "ta-008-3": ["நாப்பத்தஞ்சாயிரம்"],
 "ta-011-2": ["இருபத்தி மூணு"],
 "ta-011-3": ["இருபத்தி நாலு"],
 "ta-013-1": ["இரண்டாயிரத்தி முன்னூத்தி எண்பத்தஞ்சு"],
 "ta-016-1": ["ரெண்டு நாற்பத்தஞ்சு"],
 "ta-023-1": ["பதினெட்டாயிரத்தி எழுநூத்தி அறுபது"],
 "ta-023-2": ["ஜூலை முப்பத்தி ஒன்னு"],
 "ta-025-1": ["முப்பத்தி மூணு T N இருபத்தி ரெண்டு முப்பத்தி ஒன்று ஜீரோ எட்டு எழுபத்தி நாலு"],
 "ta-026-1": ["இருநூறு புள்ளி எழுபத்தைந்து", "two hundred point seventy five"],
 "ta-026-2": ["நவம்பர் மூணு"],
 "ta-029-1": ["இருநூற்றி தொண்ணூற்றி ஒன்பது"],
 "ta-031-1": ["இரண்டாயிரத்தி அறுநூத்தி நாப்பது"],
 "ta-032-1": ["ஜீரோ ஜீரோ நாற்பத்தி ஐந்து பத்தொன்பது முப்பத்தி மூணு இருபது"],
 "ta-033-2": ["ஆயிரத்தி நூத்தி எழுபத்தி ஒன்பது"],
 "ta-037-1": ["ரெண்டு புள்ளி முப்பத்தைந்து லட்சம்", "two point thirty five lakh"],
 "ta-038-1": ["இருபத்தேழாயிரத்தி அறுநூறு"],
 "ta-039-1": ["ஒரு லட்சத்தி இருபத்தி ஐந்தாயிரம்"],
 "ta-040-1": ["பதினாலு மூணு"],
 "ta-043-1": ["முன்னூத்தி எண்பத்தி ஆறு"],
 "ta-043-2": ["நாலு ஐந்து"],
 "ta-045-1": ["இருபத்தி மூணாயிரத்தி ஐநூறு"],
 "ta-046-1": ["ஏழாயிரத்தி எண்ணூத்தி ஐம்பது"],
 "ta-047-1": ["ரெண்டாயிரத்தி ஐநூறு"],
 "ta-049-1": ["நாலு முப்பது"],
}

def main():
    out, problems = [], []
    for lang, fname in [("hi", "hi_en.csv"), ("ta", "ta_en.csv")]:
        texts = {r["reply_id"]: r["text"] for r in csv.DictReader(open(os.path.join(BASE, "inputs", fname), encoding="utf-8"))}
        its = items(lang)
        for i in range(1, 51):
            rid = f"{lang}-{i:03d}"
            for k, (span, (typ, readings, note)) in enumerate(its[i], 1):
                if span not in texts[rid]:
                    problems.append(f"{rid}: span {span!r} not found")
                seen, uniq = set(), []
                for r in readings + EXTRA.get(f"{rid}-{k}", []):
                    r = " ".join(r.split())
                    if r and r not in seen: seen.add(r); uniq.append(r)
                out.append([rid, f"{rid}-{k}", lang + "-en", typ, span, " | ".join(uniq), note])
    path = os.path.join(BASE, "answers", "readings.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["reply_id", "item_id", "pair", "type", "span", "accepted_readings", "notes"])
        w.writerows(out)
    print(len(out), "items ->", path)
    print("\n".join(problems) or "all spans found in reply text")

if __name__ == "__main__":
    main()