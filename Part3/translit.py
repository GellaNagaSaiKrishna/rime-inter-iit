"""Mixed-word handling for Hindi-English replies: romanised Hindi words -> Devanagari, English words unchanged.

A lexicon of common romanised Hindi words (written from general Hindi, not from the dev/test replies) maps each word
to Devanagari. Words not in the lexicon are left as they are, so English words (loan, refund, EMI) stay in Latin.
Short words that are also English (the, to, is, main, me, hi, bas) are written in Devanagari only when a
word within two places is Hindi, so "woh log kal yahan the" -> "...थे" but an English phrase keeps "the".

translit_hi(text) works on any text; numbers already written in Devanagari by the rules are untouched.
"""
import re

LEX = {}
_RAW = """
aa आ|aaj आज|aakhri आखिरी|aana आना|aap आप|aapka आपका|aapke आपके|aapki आपकी|aapko आपको|aapne आपने|aaya आया|aayega आएगा
aayegi आएगी|aayenge आएंगे|aaiye आइए|ab अब|abhi अभी|accha अच्छा|agar अगर|agla अगला|agle अगले|agli अगली|andar अंदर
apna अपना|apne अपने|apni अपनी|aur और|baad बाद|baaki बाकी|baat बात|bacha बचा|bachat बचत|badal बदल|badha बढ़ा|baje बजे
bana बना|banega बनेगा|bas बस|bataiye बताइए|batayein बताएं|bhai भाई|bharein भरें|bharne भरने|bhej भेज|bheja भेजा
bhi भी|bijli बिजली|byaaj ब्याज|chahiye चाहिए|chalega चलेगा|chalegi चलेगी|chhodegi छोड़ेगी|chhoot छूट|chuka चुका
chuke चुके|daaliye डालिए|dar दर|dawaiyon दवाइयों|dawai दवाई|de दे|dekhiye देखिए|dhanyavaad धन्यवाद|dhanyawad धन्यवाद
di दी|dijiye दीजिए|din दिन|diya दिया|diye दिए|dopahar दोपहर|gaadi गाड़ी|gaya गया|gaye गए|gayi गई|ghanta घंटा
ghante घंटे|ghar घर|hafte हफ्ते|hai है|hain हैं|hamara हमारा|hamare हमारे|hamari हमारी|har हर|haan हाँ|hi ही
ho हो|hoga होगा|hogi होगी|honge होंगे|hoon हूँ|hum हम|hua हुआ|hue हुए|hui हुई|idhar इधर|inki इनकी|inka इनका
is इस|ise इसे|iska इसका|iski इसकी|isliye इसलिए|isme इसमें|jaiye जाइए|jaldi जल्दी|jama जमा|jab जब|jawab जवाब
jayega जाएगा|jayegi जाएगी|jayenge जाएंगे|ji जी|jo जो|jurmana जुर्माना|ka का|kaam काम|kab कब|kahan कहाँ
kaise कैसे|kal कल|kam कम|kar कर|karein करें|karega करेगा|karegi करेगी|karenge करेंगे|karna करना|karne करने
karwa करवा|karte करते|katti कटती|kategi कटेगी|ke के|keemat कीमत|khane खाने|khatam खत्म|ki की|kijiye कीजिए
kisi किसी|kist किस्त|kitaab किताब|kiya किया|kiye किए|ko को|koi कोई|kripya कृपया|kuch कुछ|kul कुल|kya क्या
kyun क्यों|laga लगा|lagega लगेगा|lagegi लगेगी|lagenge लगेंगे|lautani लौटानी|lekar लेकर|lekin लेकिन|li ली
lijiye लीजिए|liya लिया|liye लिए|log लोग|logon लोगों|madad मदद|magar मगर|mahina महीना|mahine महीने|main मैं
manzoor मंज़ूर|mat मत|me में|mein में|mil मिल|mila मिला|mile मिले|milega मिलेगा|milegi मिलेगी|milenge मिलेंगे
mili मिली|milne मिलने|na न|naam नाम|nahi नहीं|nahin नहीं|namaste नमस्ते|naya नया|nayi नई|nivesh निवेश|paani पानी
pahunch पहुँच|pahunchega पहुँचेगा|pahunchegi पहुँचेगी|pahunchein पहुँचें|paisa पैसा|paise पैसे|par पर
pariksha परीक्षा|parson परसों|pehle पहले|pehli पहली|phir फिर|poora पूरा|pura पूरा|raaste रास्ते|raat रात
raha रहा|rahe रहे|rahi रही|rakha रखा|rakhein रखें|rakhiye रखिए|ruk रुक|rukiye रुकिए|saal साल|saath साथ|sab सब
sabhi सभी|sakta सकता|sakte सकते|sakti सकती|samay समय|se से|shaam शाम|shamil शामिल|shikayat शिकायत|shukriya शुक्रिया
shulk शुल्क|shuru शुरू|sirf सिर्फ|subah सुबह|tab तब|tak तक|tareekh तारीख|tarah तरह|tayyar तैयार|tha था|the थे
thi थी|theek ठीक|to तो|toh तो|tum तुम|udegi उड़ेगी|ummeed उम्मीद|unka उनका|unke उनके|unki उनकी|uska उसका
ve वे|wala वाला|wale वाले|wali वाली|wapas वापस|warna वरना|wahan वहाँ|woh वो|wo वो|ya या|yahan यहाँ
yeh यह|zaroor ज़रूर|zyada ज़्यादा|kiraya किराया|chhutegi छूटेगी|jayengi जाएंगी
"""
for item in _RAW.replace("\n", "|").split("|"):
    if item.strip():
        k, v = item.split(); LEX[k] = v

AMBIG = {"the", "to", "is", "main", "me", "hi", "bas", "par", "log", "do", "ve", "de", "na", "mat", "kal", "jab",
         "tab", "har", "ab", "aa", "dar", "di", "li", "ya"}
WORD = re.compile(r"[A-Za-z]+")


def _is_hindi(tok):
    t = tok.lower()
    return (t in LEX and t not in AMBIG) or bool(re.search(r"[ऀ-ॿ]", tok))


def translit_hi(text):
    toks = re.split(r"(\s+)", text)
    out = list(toks)
    words = [i for i, t in enumerate(toks) if t.strip()]
    for k, i in enumerate(words):
        core = WORD.search(toks[i])
        if not core or core.group(0) != re.sub(r"[^\w]", "", toks[i]): continue      # skip mixed tokens like AI-700
        w = core.group(0).lower()
        if w not in LEX: continue
        if w in AMBIG:
            nb = [toks[words[j]] for j in (k - 2, k - 1, k + 1, k + 2) if 0 <= j < len(words)]
            if not any(_is_hindi(re.sub(r"[^\wऀ-ॿ]", "", n)) for n in nb): continue
        out[i] = toks[i][:core.start()] + LEX[w] + toks[i][core.end():]
    return "".join(out)
