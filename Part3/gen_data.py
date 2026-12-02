"""Part 3 training data: (raw reply, spoken reply) pairs from templates, with facts filled in by code.

Each template is an agent reply with slots ({AMOUNT}, {TIME}, {ID_PNR}, ...). For every slot, code picks a random
value, writes it in one of several real-world raw formats (the input side) and builds its spoken form with the
rules-v3 number code (the target side), so every fact in the target is correct by construction. Carrier words and
names are copied unchanged. Templates are split 90/10 between train and val, so val measures unseen wording.

The model gets more than the rules: raw formats the rules do not cover (Rs./INR, 6.45 pm, 18:45, 05-12-2026,
+91 phone numbers) and context the rules cannot use (a 4-digit COUNT is a number, a 4-digit OTP is digits).

python gen_data.py --n_train 40000 --n_val 2000 --out data/ --check dev_set/hi_en.jsonl dev_set/ta_en.jsonl \
                   test_set/test_hi_en.jsonl test_set/test_ta_en.jsonl
"""
import argparse, json, os, random, re, zlib
import rules_frontend as R
from translit import translit_hi

R.ID_DIGIT_LANG["ta"] = "ta"            # rules v3: Tamil digit words inside IDs in Tamil replies

# ------------------------------------------------------------------ templates
HI = [
    # banking
    "Aapke savings account se {AMOUNT} debit hua hai, bacha hua balance {AMOUNT} hai.",
    "Credit card ka total due {AMOUNT} hai, payment ki aakhri tareekh {DATE} hai.",
    "Personal loan {AMOUNT} ka sanction ho chuka hai, pehli kist {DATE} ko jayegi.",
    "Account ending {ID_ACCT4} mein abhi {AMOUNT} jama hue hain.",
    "Is deposit par {PERCENT} byaaj milega aur maturity {DATE} ko hogi.",
    "Hamari branch ka IFSC {ID_IFSC} hai, paisa {COUNT} ghante ke andar transfer hoga.",
    "Login ke liye OTP {ID_OTP} daaliye, yeh code kisi ko na batayein.",
    "UPI handle {ID_UPI} ko {AMOUNT} successfully bhej diye gaye.",
    "Cheque number {ID_NUM6} clearing mein hai, {RANGE} din lagenge.",
    "Home loan ki dar {PERCENT} se badal kar {PERCENT} kar di gayi hai.",
    "PAN {ID_PAN} ka verification poora hua, mutual fund mein nivesh shuru kar sakte hain.",
    "Debit card block karne ke liye {ID_PHONE} par call kijiye.",
    "Gold loan ka byaaj {AMOUNT} baaki hai, ise {DATE} se pehle jama karein.",
    "Aapki SIP {AMOUNT} ki hai jo har mahine {DATE} ko katti hai.",
    # travel
    "Train ka PNR {ID_PNR} confirm hai, gaadi {DATE} ko {TIME} par station chhodegi.",
    "Flight {ID_FLIGHT} {TIME} par udegi, boarding gate number {COUNT} hai.",
    "Cab {ID_VEH} lekar {NAME} aapke pickup point par {COUNT} minute mein aa rahe hain.",
    "Bus ka kiraya {AMOUNT} laga hai aur seat {COUNT} aapke naam hai.",
    "Hotel reservation {ID_ORDER} ho gaya, check-in {DATE} ko {TIME} ke baad hai.",
    "Cancel kiye gaye ticket ka refund {AMOUNT} hai, jo {RANGE} din mein milega.",
    "Waiting list ab {COUNT} par hai, chart {TIME} tak banega.",
    "Metro card mein {AMOUNT} recharge ho gaye, card number {ID_NUM10} hai.",
    # delivery
    "Order {ID_ORDER} aaj {TIME} tak pahunch jayega, cash on delivery {AMOUNT} hai.",
    "Return approve ho gaya, {AMOUNT} wapas {RANGE} working din mein aayenge.",
    "Shipment {ID_ALNUM} raaste mein hai, {DATE} tak milne ki ummeed hai.",
    "Rider {NAME} ka mobile {ID_PHONE} hai, gate par milenge.",
    "Package ka weight {COUNT} kilo hai, shipping charge {AMOUNT} lagega.",
    # healthcare
    "Dr. {NAME} se milne ka samay {DATE} ko {TIME} rakha gaya hai.",
    "Blood test ka sample code {ID_ALNUM} hai, result {COUNT} ghante mein aayega.",
    "Doctor ki fees {AMOUNT} hai aur aapka token {COUNT} hai.",
    "Dawaiyon ka order {ID_ORDER} tayyar hai, kul bill {AMOUNT} bana.",
    "Claim {ID_ALNUM} par {AMOUNT} manzoor kar diye gaye hain.",
    "Vaccination ki agli dose {DATE} ko hai, {TIME} tak clinic pahunchein.",
    # telecom and utilities
    "{AMOUNT} ka pack {COUNT} din chalega, validity {DATE} ko khatam hogi.",
    "Bijli ka bill {AMOUNT} aaya hai, connection number {ID_NUM10}, aakhri din {DATE}.",
    "Internet speed {COUNT} Mbps tak badha di gayi hai, naya rent {AMOUNT} hai.",
    "Cylinder ki booking {ID_NUM6} ho gayi, delivery {RANGE} din mein hogi.",
    "Shikayat ke liye {ID_PHONE} par {TIME} se pehle phone karein.",
    "Paani ka bill {AMOUNT} hai, isme {PERCENT} late charge shamil hai.",
    "Postpaid plan mein {COUNT} GB data bacha hai, bill {DATE} ko banega.",
    # government and documents
    "Passport ke liye {DATE} ko {TIME} par aana hai, application {ID_ALNUM} saath rakhein.",
    "Vahan {ID_VEH} par {AMOUNT} ka jurmana baaki hai.",
    "House tax {AMOUNT} hai, {DATE} tak bharne par {PERCENT} chhoot milegi.",
    "Aadhaar number {ID_NUM12} se mobile link karne ki request mil gayi hai.",
    "Driving licence {ID_ALNUM} ka renewal {DATE} se pehle karwa lijiye.",
    # education
    "Pariksha {DATE} ko {TIME} se hogi, aapka roll number {ID_NUM8} hai.",
    "Is semester ka shulk {AMOUNT} hai, pehli kist {DATE} se pehle bharein.",
    "Library se li gayi kitaab {DATE} tak lautani hai, warna {AMOUNT} fine lagega.",
    "Scholarship ke {AMOUNT} account ending {ID_ACCT4} mein bhej diye gaye.",
    "Admission form {ID_ORDER} jama ho gaya, counselling {DATE} ko {TIME} par hai.",
    # food and retail
    "Khane ka order {ID_ORDER} {COUNT} minute mein aayega, bill {AMOUNT} hai.",
    "{DATE} ko {TIME} par {COUNT} logon ke liye table book hai.",
    "Is sale mein {PERCENT} discount hai, aapki bachat {AMOUNT} hui.",
    "Loyalty points {COUNT} ho gaye hain, inki keemat {AMOUNT} hai.",
    # insurance and housing
    "Policy {ID_NUM10} ka premium {AMOUNT} hai, renew karne ki date {DATE} hai.",
    "Flat ka kiraya {AMOUNT} aur security {AMOUNT} hai, agreement {DATE} se lagega.",
    "Society maintenance {AMOUNT} hai, {DATE} ke baad {PERCENT} penalty lagegi.",
    "Car insurance {ID_ALNUM} ka no claim bonus {PERCENT} hai.",
    # romanised Hindi words that look like English
    "Ve sab parson idhar the, par courier {ID_ALNUM} ab bhi pending hai.",
    "Aap to pehle hi {AMOUNT} de chuke the, isliye bill {AMOUNT} ka bana.",
    # Devanagari carrier
    "आपकी किस्त {AMOUNT} है, जो {DATE} को कटेगी।",
    "आपकी गाड़ी का PNR {ID_PNR} है, ट्रेन {TIME} पर छूटेगी।",
    "डॉक्टर {NAME} से मुलाकात {DATE} को {TIME} पर तय है।",
    "खाते में {AMOUNT} जमा हुए हैं, ब्याज दर {PERCENT} है।",
    "पार्सल {ID_ORDER} {RANGE} दिन में पहुँच जाएगा।",
    "लॉगिन OTP {ID_OTP} है, इसे किसी को न बताएँ।",
    "बिजली बिल {AMOUNT} है, अंतिम तिथि {DATE} है।",
    "हेल्पलाइन नंबर {ID_PHONE} पर {TIME} तक कॉल करें।",
]

TA = [
    # banking
    "உங்க savings account-ல இருந்து {AMOUNT} debit ஆயிருக்கு, மீதி balance {AMOUNT}.",
    "Credit card மொத்த due {AMOUNT}, கடைசி தேதி {DATE}.",
    "Personal loan {AMOUNT} sanction ஆயிடுச்சு, முதல் தவணை {DATE} அன்னைக்கு போகும்.",
    "Account ending {ID_ACCT4}-க்கு இப்போ {AMOUNT} வந்திருக்கு.",
    "இந்த deposit-க்கு {PERCENT} வட்டி, maturity {DATE}.",
    "எங்க branch IFSC {ID_IFSC}, பணம் {COUNT} மணி நேரத்துக்குள்ள போயிடும்.",
    "Login OTP {ID_OTP}, இந்த code-ஐ யாருக்கும் சொல்லாதீங்க.",
    "{ID_UPI} handle-க்கு {AMOUNT} அனுப்பியாச்சு.",
    "Cheque {ID_NUM6} clearing-ல இருக்கு, {RANGE} நாள் ஆகும்.",
    "Home loan வட்டி {PERCENT}-ல இருந்து {PERCENT}-க்கு மாறியிருக்கு.",
    "PAN {ID_PAN} link ஆயிடுச்சு, இனிமே mutual fund-ல invest பண்ணலாம்.",
    "Debit card block பண்ண {ID_PHONE}-க்கு call பண்ணுங்க.",
    "Gold loan வட்டி {AMOUNT} பாக்கி இருக்கு, {DATE}-க்குள்ள கட்டிடுங்க.",
    # travel
    "Train PNR {ID_PNR} confirm, வண்டி {DATE} அன்னைக்கு {TIME}-க்கு கிளம்பும்.",
    "Flight {ID_FLIGHT} {TIME}-க்கு புறப்படும், boarding gate {COUNT}.",
    "Cab {ID_VEH} எடுத்துட்டு {NAME} இன்னும் {COUNT} நிமிஷத்துல வருவாரு.",
    "Bus கட்டணம் {AMOUNT}, seat {COUNT} உங்க பேர்ல இருக்கு.",
    "Hotel reservation {ID_ORDER} முடிஞ்சது, check-in {DATE} {TIME}-க்கு அப்புறம்.",
    "Cancel பண்ண ticket-க்கு refund {AMOUNT}, {RANGE} நாள்ல வரும்.",
    "Waiting list இப்போ {COUNT}, chart {TIME}-க்குள்ள ready ஆகும்.",
    "Metro card-ல {AMOUNT} recharge ஆச்சு, card number {ID_NUM10}.",
    # delivery
    "Order {ID_ORDER} இன்னைக்கு {TIME}-க்குள்ள வந்துடும், cash on delivery {AMOUNT}.",
    "Return approve ஆச்சு, {AMOUNT} {RANGE} working நாள்ல திரும்ப வரும்.",
    "Shipment {ID_ALNUM} வழியில இருக்கு, {DATE}-க்குள்ள கிடைக்கும்.",
    "Rider {NAME} mobile {ID_PHONE}, gate-ல சந்திப்பாரு.",
    "Package எடை {COUNT} கிலோ, shipping charge {AMOUNT}.",
    # healthcare
    "Dr. {NAME}-ஐ பார்க்க {DATE} அன்னைக்கு {TIME}-க்கு நேரம் கொடுத்திருக்காங்க.",
    "Blood test sample code {ID_ALNUM}, result {COUNT} மணி நேரத்துல வரும்.",
    "Doctor fees {AMOUNT}, உங்க token {COUNT}.",
    "மருந்து order {ID_ORDER} ready, மொத்த bill {AMOUNT}.",
    "Claim {ID_ALNUM}-க்கு {AMOUNT} அனுமதி ஆயிருக்கு.",
    "அடுத்த தடுப்பூசி {DATE} அன்னைக்கு, {TIME}-க்குள்ள clinic வாங்க.",
    # telecom and utilities
    "{AMOUNT} pack {COUNT} நாள் ஓடும், validity {DATE} அன்னைக்கு முடியும்.",
    "கரண்ட் bill {AMOUNT}, connection number {ID_NUM10}, கடைசி நாள் {DATE}.",
    "Internet speed {COUNT} Mbps-க்கு ஏத்தியாச்சு, புது வாடகை {AMOUNT}.",
    "Cylinder booking {ID_NUM6} ஆச்சு, delivery {RANGE} நாள்ல.",
    "புகாருக்கு {ID_PHONE}-க்கு {TIME}-க்கு முன்னாடி phone பண்ணுங்க.",
    "தண்ணீர் bill {AMOUNT}, அதுல {PERCENT} late charge சேர்ந்திருக்கு.",
    "Postpaid plan-ல {COUNT} GB data மீதி இருக்கு, bill {DATE} அன்னைக்கு வரும்.",
    # government and documents
    "Passport-க்கு {DATE} அன்னைக்கு {TIME}-க்கு வரணும், application {ID_ALNUM} கொண்டு வாங்க.",
    "வண்டி {ID_VEH} மேல {AMOUNT} அபராதம் பாக்கி.",
    "வீட்டு வரி {AMOUNT}, {DATE}-க்குள்ள கட்டினா {PERCENT} தள்ளுபடி.",
    "Aadhaar number {ID_NUM12}-ல mobile link பண்ண request வந்திருக்கு.",
    "Driving licence {ID_ALNUM} renewal-ஐ {DATE}-க்கு முன்னாடி பண்ணிடுங்க.",
    # education
    "தேர்வு {DATE} அன்னைக்கு {TIME}-க்கு, உங்க roll number {ID_NUM8}.",
    "Semester fees {AMOUNT}, முதல் தவணை {DATE}-க்குள்ள கட்டணும்.",
    "Library புத்தகத்தை {DATE}-க்குள்ள திருப்பி கொடுங்க, இல்லனா {AMOUNT} fine.",
    "Scholarship {AMOUNT} account ending {ID_ACCT4}-க்கு அனுப்பியாச்சு.",
    "Admission form {ID_ORDER} submit ஆச்சு, counselling {DATE} {TIME}-க்கு.",
    # food and retail
    "சாப்பாட்டு order {ID_ORDER} {COUNT} நிமிஷத்துல வரும், bill {AMOUNT}.",
    "{DATE} அன்னைக்கு {TIME}-க்கு {COUNT} பேருக்கு table book ஆயிருக்கு.",
    "இந்த sale-ல {PERCENT} discount, உங்களுக்கு {AMOUNT} மிச்சம்.",
    "Loyalty points {COUNT} ஆயிடுச்சு, அதோட மதிப்பு {AMOUNT}.",
    # insurance and housing
    "Policy {ID_NUM10} premium {AMOUNT}, renew பண்ண வேண்டிய தேதி {DATE}.",
    "வீட்டு வாடகை {AMOUNT}, advance {AMOUNT}, agreement {DATE}-ல இருந்து.",
    "Apartment maintenance {AMOUNT}, {DATE}-க்கு அப்புறம் {PERCENT} penalty.",
    "Car insurance {ID_ALNUM}-க்கு no claim bonus {PERCENT}.",
    "Support-க்கு {ID_EMAIL}-க்கு mail பண்ணுங்க, {COUNT} மணி நேரத்துல பதில் வரும்.",
]
HI.append("Support ke liye {ID_EMAIL} par mail kijiye, jawab {COUNT} ghante mein milega.")

PREFIX = {"hi": ["", "", "Namaste, ", "Sir, ", "Ma'am, ", "{NAME} ji, ", "Hello {NAME}, "],
          "ta": ["", "", "வணக்கம், ", "Sir, ", "Madam, ", "{NAME}, ", "Hello {NAME}, "]}
SUFFIX = {"hi": ["", "", " Dhanyavaad.", " Aur koi madad chahiye?", " Thank you."],
          "ta": ["", "", " நன்றி.", " வேற ஏதாவது உதவி வேணுமா?", " Thank you."]}
NAMES = {"hi": "Aarav Ishita Manoj Pooja Vikram Neha Sandeep Ritu Harish Anjali Deepak Komal Sunil Megha Tarun Shalini".split(),
         "ta": "Saravanan Deepa Ganesh Nithya Prakash Kalpana Vignesh Sangeetha Bala Malathi Arjun Yamuna Selvam Priyanka".split()}

# ------------------------------------------------------------------ slot values: (raw text, spoken text)
RS = {"hi": "रुपये", "ta": "ரூபாய்"}
PAISE = {"hi": "पैसे", "ta": "பைசா"}
PCT = {"hi": "प्रतिशत", "ta": "சதவீதம்"}
LAKH = {"hi": "लाख", "ta": "லட்சம்"}
CRORE = {"hi": "करोड़", "ta": "கோடி"}
MONTHS = R.MONTHS


def commas(n):                                         # Indian grouping: 12,34,567
    s = str(n)
    if len(s) <= 3: return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2: groups.insert(0, head[-2:]); head = head[:-2]
    if head: groups.insert(0, head)
    return ",".join(groups + [tail])


def idd(s, L): return R.digits(s, R.ID_DIGIT_LANG[L])


def amount(L, rng):
    k = rng.random()
    if k < 0.62:                                       # plain rupees
        v = rng.choice([rng.randint(10, 999), rng.randint(1000, 99999), rng.randint(100000, 9999999)])
        if rng.random() < 0.5: v = round(v, -1 if v < 1000 else -2) or 10
        c = commas(v)
        raw = rng.choice([f"₹{c}", f"₹{v}", f"₹ {c}", f"Rs. {c}", f"Rs {v}", f"INR {c}",
                          f"{c} {'rupaye' if L == 'hi' else 'ரூபாய்'}"])
        return raw, f"{R.num(v, L)} {RS[L]}"
    if k < 0.74:                                       # rupees and paise
        v, p = rng.randint(1, 99999), rng.randint(1, 99)
        raw = rng.choice([f"₹{commas(v)}.{p:02d}", f"Rs. {commas(v)}.{p:02d}"])
        return raw, f"{R.num(v, L)} {RS[L]} {R.num(p, L)} {PAISE[L]}"
    big = k < 0.93
    x = rng.randint(1, 99 if big else 20)
    xs = str(x) + (rng.choice([".5", ".25", ".75", ".2"]) if rng.random() < 0.4 else "")
    word = (LAKH if big else CRORE)[L]
    if "." in xs: n = R.decimal(xs, L)
    else: n = "ஒரு" if (L == "ta" and x == 1) else R.num(x, L)
    unit = rng.choice(["lakh", "L"]) if big else rng.choice(["crore", "Cr"])
    raw = rng.choice([f"₹{xs} {unit}", f"Rs {xs} {unit}", f"₹{xs}{unit if unit in ('L', 'Cr') else ' ' + unit}"])
    return raw, f"{n} {word} {RS[L]}"


def time_(L, rng):
    h = rng.randint(1, 12)
    m = rng.choice([0, 0, 15, 30, 45, rng.randint(1, 59)])
    pm = rng.random() < 0.5
    ap = "PM" if pm else "AM"
    opts = [f"{h}:{m:02d}", f"{h}:{m:02d} {ap}", f"{h}.{m:02d} {ap.lower()}", f"{h:02d}:{m:02d}"]
    if pm and h != 12: opts.append(f"{h + 12}:{m:02d}")
    if m == 0: opts += [f"{h} {ap}", f"{h} {ap.lower()}"]
    return rng.choice(opts), R.clock(h, m, None, L)


def date_(L, rng):
    d, mo = rng.randint(1, 28), rng.randint(1, 12)
    y = rng.choice([None, None, rng.randint(2025, 2028)])
    M = MONTHS[mo]
    suf = "th" if 11 <= d <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(d % 10, "th")
    if y is None:
        raw = rng.choice([f"{d} {M}", f"{d}{suf} {M[:3]}", f"{M} {d}", f"{d:02d}/{mo:02d}", f"{d}{suf} {M}"])
    else:
        raw = rng.choice([f"{d:02d}/{mo:02d}/{y}", f"{d}-{mo:02d}-{y}", f"{d:02d}.{mo:02d}.{y}", f"{d} {M} {y}"])
    return raw, R.date(d, mo, y, L)


def rdig(rng, n, first=None): return (first or str(rng.randint(1, 9))) + "".join(str(rng.randint(0, 9)) for _ in range(n - 1))
def rlet(rng, n): return "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(n))


def ident(kind, L, rng):
    if kind in ("PNR", "NUM6", "NUM8", "NUM10", "NUM12", "OTP", "ACCT4"):
        n = {"PNR": 10, "NUM6": 6, "NUM8": 8, "NUM10": 10, "NUM12": 12, "OTP": rng.choice([4, 6]), "ACCT4": 4}[kind]
        s = rdig(rng, n) if kind != "OTP" else "".join(str(rng.randint(0, 9)) for _ in range(n))
        raw = s
        if kind == "NUM12" and rng.random() < 0.5: raw = f"{s[:4]} {s[4:8]} {s[8:]}"
        if kind == "ACCT4" and rng.random() < 0.4: raw = "XX" + s; return raw, R.spell_id(raw, L)
        return raw, idd(s, L)
    if kind == "PHONE":
        if rng.random() < 0.3:
            s = "1800" + rdig(rng, 7, "1")
            raw = rng.choice([f"1800-{s[4:7]}-{s[7:]}", f"1800 {s[4:7]} {s[7:]}", s])
            return raw, idd(s, L)
        s = rdig(rng, 10, rng.choice("6789"))
        raw = rng.choice([s, f"{s[:5]} {s[5:]}", f"+91 {s[:5]} {s[5:]}", f"+91-{s}"])
        sp = idd(s, L)
        return raw, (f"plus {idd('91', L)} {sp}" if raw.startswith("+91") else sp)
    if kind == "ORDER":
        tok = rng.choice(["ORD", "OD", "BK", "HTL", "TKT", "INV", "RX"]) + rdig(rng, rng.randint(5, 8))
        raw = rng.choice([tok, "#" + tok])
        return raw, R.spell_id(tok, L)
    if kind == "ALNUM":
        tok = rng.choice([rdig(rng, 2) + rlet(rng, 2) + rdig(rng, 4), rlet(rng, 2) + rdig(rng, 6),
                          rlet(rng, 3) + rdig(rng, 5), rlet(rng, 2) + rdig(rng, 2) + rlet(rng, 2) + rdig(rng, 2)])
        return tok, R.spell_id(tok, L)
    if kind == "VEH":
        st = rng.choice("MH DL KA TN UP GJ RJ KL AP TS WB HR".split())
        parts = [st, f"{rng.randint(1, 99):02d}", rlet(rng, rng.choice([1, 2])), rdig(rng, 4)]
        raw = rng.choice([" ".join(parts), "".join(parts), "-".join(parts)])
        return raw, R.spell_id("".join(parts), L)
    if kind == "IFSC":
        tok = rng.choice(["SBIN", "HDFC", "ICIC", "UTIB", "KKBK", "IOBA", "CNRB", "PUNB"]) + "0" + rdig(rng, 6)
        return tok, R.spell_id(tok, L)
    if kind == "PAN":
        tok = rlet(rng, 5) + rdig(rng, 4) + rlet(rng, 1)
        return tok, R.spell_id(tok, L)
    if kind == "FLIGHT":
        a, n = rng.choice(["6E", "AI", "UK", "SG", "QP", "IX"]), rdig(rng, rng.choice([3, 4]))
        raw = rng.choice([f"{a} {n}", f"{a}{n}", f"{a}-{n}"])
        return raw, R.spell_id(a + n, L)
    if kind in ("UPI", "EMAIL"):
        name = rng.choice(["ravi", "meena", "suresh", "lata", "kiran", "farhan", "jaya", "naveen", "usha", "dinesh"])
        name += rng.choice(["", "." + rng.choice("abcdkmprs"), str(rng.randint(1, 99))])
        dom = (rng.choice(["okaxis", "oksbi", "okicici", "ybl", "paytm", "okhdfcbank"]) if kind == "UPI"
               else rng.choice(["gmail.com", "yahoo.com", "outlook.com", "rediffmail.com"]))
        tok = f"{name}@{dom}"
        return tok, R.spell_id(tok, L)
    raise ValueError(kind)


def count(L, rng):
    k = rng.random()                                   # mostly small counts (minutes, days, seats); some large
    v = rng.randint(1, 60) if k < 0.8 else rng.randint(61, 999) if k < 0.95 else rng.randint(1000, 5000)
    return (commas(v) if v >= 1000 and rng.random() < 0.5 else str(v)), R.num(v, L)


def percent(L, rng):
    if rng.random() < 0.5:
        v = str(rng.randint(1, 40))
    else:
        v = f"{rng.randint(1, 15)}.{rng.choice(['5', '25', '75', '1', '9', '35'])}"
    sp = (R.decimal(v, L) if "." in v else R.num(int(v), L)) + " " + PCT[L]
    return rng.choice([f"{v}%", f"{v} %", f"{v} percent"]), sp


def range_(L, rng):
    a = rng.randint(1, 9); b = a + rng.randint(1, 3)
    raw = rng.choice([f"{a}-{b}", f"{a} to {b}", f"{a}–{b}"])
    return raw, (f"{R.num(a, L)} से {R.num(b, L)}" if L == "hi" else f"{R.num(a, L)} {R.num(b, L)}")


def fill(slot, L, rng):
    if slot == "AMOUNT": return amount(L, rng)
    if slot == "TIME": return time_(L, rng)
    if slot == "DATE": return date_(L, rng)
    if slot == "COUNT": return count(L, rng)
    if slot == "PERCENT": return percent(L, rng)
    if slot == "RANGE": return range_(L, rng)
    if slot == "NAME": n = rng.choice(NAMES[L]); return n, n
    if slot.startswith("ID_"): return ident(slot[3:], L, rng)
    raise ValueError(slot)


TRANSLIT = [False]                                    # --translit: Hindi words in Devanagari in hi-en targets
SLOT = re.compile(r"\{([A-Z_0-9]+)\}")


def realise(text, L, rng, slots):
    raw, spoken, last = [], [], 0
    for m in SLOT.finditer(text):
        raw.append(text[last:m.start()]); spoken.append(text[last:m.start()])
        r, s = fill(m.group(1), L, rng)
        raw.append(r); spoken.append(s); slots.append(m.group(1)); last = m.end()
    raw.append(text[last:]); spoken.append(text[last:])
    return "".join(raw), "".join(spoken)


def make_pair(pool, L, rng):
    slots = []
    t1 = rng.choice(pool)
    body = t1[1]
    tids = [t1[0]]
    if rng.random() < 0.25:                            # two sentences in one reply
        t2 = rng.choice(pool); body = body + " " + t2[1]; tids.append(t2[0])
    text = rng.choice(PREFIX[L]) + body + rng.choice(SUFFIX[L])
    if TRANSLIT[0]: text = text.replace("Vahan {ID_VEH}", "Gaadi {ID_VEH}")   # v6: "vahan" is ambiguous (वाहन/वहाँ)
    raw, spoken = realise(text, L, rng, slots)
    if TRANSLIT[0] and L == "hi": spoken = translit_hi(spoken)
    return {"pair": f"{L}-en", "raw": raw, "spoken": spoken, "templates": tids, "slots": slots}


# ------------------------------------------------------------------ leakage check
def words(s):
    s = SLOT.sub(" ", s.lower())
    return [w for w in re.split(r"[\s.,!?;:()\"'\-–/]+", s) if w and not any(c.isdigit() for c in w)]


def ngrams(ws, n): return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def leakage(templates, check_files, n=5):
    ref = []
    for p in check_files:
        for l in open(p, encoding="utf-8"):
            if l.strip(): d = json.loads(l); ref.append((d["id"], ngrams(words(d["text"]), n)))
    hits = []
    for tid, t in templates:
        g = ngrams(words(t), n)
        for rid, rg in ref:
            common = g & rg
            if common: hits.append((tid, rid, sorted(" ".join(c) for c in common)))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n_train", type=int, default=40000)
    ap.add_argument("--n_val", type=int, default=2000)
    ap.add_argument("--out", default="data")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--check", nargs="*", default=[])
    ap.add_argument("--translit", action="store_true", help="v6: romanised Hindi words -> Devanagari in hi-en targets")
    a = ap.parse_args()
    TRANSLIT[0] = a.translit
    rng = random.Random(a.seed)
    os.makedirs(a.out, exist_ok=True)
    tpl = {"hi": [(f"hi-t{i:03d}", t) for i, t in enumerate(HI)], "ta": [(f"ta-t{i:03d}", t) for i, t in enumerate(TA)]}

    if a.check:
        hits = leakage(tpl["hi"] + tpl["ta"], a.check)
        print(f"leakage check (5-word overlap with {len(a.check)} files): {len(hits)} hits")
        for h in hits: print("  ", h)

    # template-level split: about 10% of templates are only used for val
    split = {L: ([t for t in tpl[L] if zlib.crc32(t[0].encode()) % 10 != 0],
                 [t for t in tpl[L] if zlib.crc32(t[0].encode()) % 10 == 0]) for L in tpl}
    for L in split: print(L, "templates train/val:", len(split[L][0]), len(split[L][1]))

    for name, n, idx in [("train", a.n_train, 0), ("val", a.n_val, 1)]:
        seen, rows = set(), []
        while len(rows) < n:
            L = "hi" if len(rows) % 2 == 0 else "ta"
            r = make_pair(split[L][idx], L, rng)
            if r["raw"] in seen: continue
            seen.add(r["raw"]); r["id"] = f"{name}-{len(rows):06d}"; rows.append(r)
        with open(os.path.join(a.out, f"{name}.jsonl"), "w", encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        # how often the rules alone would already give the target
        same = sum(R.rewrite(r["raw"], "hi" if r["pair"] == "hi-en" else "ta") == r["spoken"] for r in rows)
        print(f"{name}: {len(rows)} pairs; rules-v3 output equals the target in {same / len(rows):.1%}")


if __name__ == "__main__":
    main()
