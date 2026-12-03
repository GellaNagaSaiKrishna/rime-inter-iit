"""Minimal-pair dev set (no listener ratings needed) and its two measures.

Our recordings come in minimal pairs: sentence a and sentence b differ in one word (फल / पल).
We know what every clip says (its own script sentence), so each clip gives two items:
  matched     text = the clip's own sentence    -> the correct heard word is target_word
  mismatched  text = the partner's sentence     -> the correct heard word is contrast
The mismatched item is a one-sound pronunciation error (asked for पल, said फल).

Measures
  word_identification  accuracy of predicted_word over all items (official measure; "unclear" is wrong,
                       since every item here has a known word)
  error_detection      share of clips whose pronunciation score is higher for the matched text than for
                       the mismatched text (ties wrong); a stand-in for agreement with listeners until
                       ratings exist, reported per contrast category
"""
import csv
import shutil
from pathlib import Path

import editdistance
import pandas as pd

from ctc_gop import CTCScorer, to_score

import sys
sys.path.insert(0, str(Path(__file__).parents[1]))
from common.text import cer, normalize

# Contrast category of every recorded pair (see the Part 4 test-set notes)
CATEGORY = {
    "hi": {"01": "aspiration", "07": "aspiration", "11": "aspiration",
           "02": "dental_retroflex", "06": "dental_retroflex", "12": "dental_retroflex",
           "03": "vowel_length", "08": "vowel_length", "13": "vowel_length",
           "04": "gemination", "09": "gemination", "14": "gemination",
           "05": "nasalisation", "10": "nasalisation", "15": "nasalisation"},
    "ta": {"01": "lateral_l_ll", "02": "zha", "10": "zha",
           "03": "nasal_n_nn", "09": "nasal_n_nn", "15": "nasal_n_nn",
           "06": "rhotic_r_rr", "07": "rhotic_r_rr", "14": "rhotic_r_rr",
           "12": "dental_retroflex", "04": "vowel_length", "05": "vowel_length",
           "08": "vowel_length", "11": "vowel_length", "13": "vowel_length"},
}
# Pairs kept for our own dev use; every other pair goes to the contributed test set
DEV_PAIRS = {"hi": ["08", "10", "11", "12"], "ta": ["08", "09", "10", "14"]}
LANG = {"hi": "hindi", "ta": "tamil", "Hindi": "hindi", "Tamil": "tamil"}


def words(text):
    return normalize(text).split()


def pair_texts(text, target, contrast):
    """The sentence with target_word and the same sentence with contrast, whichever of the two `text` holds.
    Teams may write either word in `text`; a whole-word match is tried first, then a substring (an inflected
    form), and if `text` holds neither word, or is empty, the two words alone are compared."""
    toks, t, c = words(text), normalize(target), normalize(contrast)
    if t in toks:
        return " ".join(toks), " ".join(c if w == t else w for w in toks)
    if c in toks:
        return " ".join(t if w == c else w for w in toks), " ".join(toks)
    line = " ".join(toks)
    if t and t in line:
        return line, line.replace(t, c, 1)
    if c and c in line:
        return line.replace(c, t, 1), line
    return t, c


def build(source_root, script_csv, out_root):
    """Copy the dev pairs' clips from a built test-set folder and write the item list."""
    script = {r["Filename"].removesuffix(".wav").removeprefix("human_"): r["Sentence to Record"].strip()
              for r in csv.DictReader(open(script_csv, encoding="utf-8"))}
    manifest = pd.read_csv(source_root / "inputs" / "manifest.csv")
    meta = pd.read_csv(source_root / "answers" / "clip_metadata.csv")
    df = manifest.merge(meta, on="clip_id")
    df["lang"] = df["text_id"].str[:2]
    df["pair"] = df["text_id"].str[-3:-1]
    df = df[[p in DEV_PAIRS[l] for l, p in zip(df["lang"], df["pair"])]]

    (out_root / "clips").mkdir(parents=True, exist_ok=True)
    items = []
    for r in df.itertuples():
        dst = out_root / "clips" / Path(r.audio_path).name
        shutil.copy(source_root / r.audio_path, dst)
        partner_id = r.text_id[:-1] + ("b" if r.text_id.endswith("a") else "a")
        own, other = script[r.text_id], script[partner_id]
        diff = [(x, y) for x, y in zip(words(own), words(other)) if x != y]
        assert len(diff) == 1, (r.text_id, diff)
        said, not_said = diff[0]
        base = {"clip_id": r.clip_id, "audio_path": f"clips/{dst.name}", "language": r.lang,
                "system_id": r.system_id, "pair": f"{r.lang}_{r.pair}", "category": CATEGORY[r.lang][r.pair]}
        # target_word is always the word in `text`, as in the official manifest
        items.append({**base, "condition": "matched", "text": own, "target_word": said,
                      "contrast": not_said, "heard_word": said})
        items.append({**base, "condition": "mismatched", "text": other, "target_word": not_said,
                      "contrast": said, "heard_word": said})
    pd.DataFrame(items).to_csv(out_root / "items.csv", index=False)
    return len(df), len(items)


class WhisperMatch:
    """Baseline: Whisper transcript; pronunciation = 1 + 4 max(0, 1 - CER); word = nearest by edit distance."""
    def __init__(self):
        from common.asr import WhisperASR
        self.asr = WhisperASR()
        self.cache = {}

    def transcript(self, path, lang):
        if path not in self.cache:
            self.cache[path] = self.asr.transcribe([path], LANG[lang])[0]
        return self.cache[path]

    def pronunciation(self, path, text, lang):
        return 1 + 4 * max(0.0, 1 - cer(self.transcript(path, lang), text))

    def word(self, path, text, target, contrast, lang):
        toks = words(self.transcript(path, lang))
        def dist(w):
            w = normalize(w)
            return min((editdistance.eval(w, t) / max(len(w), 1) for t in toks), default=1.0)
        dt, dc = dist(target), dist(contrast)
        return "unclear" if dt == dc else (target if dt < dc else contrast)

class MMSMatch(WhisperMatch):
    """Ablation: the baseline's transcribe-then-match recipe, but with our acoustic model (MMS-1b-all,
    greedy CTC, no language model). Separates the two changes from the baseline to CTCPair:
    the model (Whisper -> MMS) and the method (free transcription -> scoring both candidate texts)."""
    def __init__(self):
        from common.asr import MMSASR
        self.asr = MMSASR()
        self.cache = {}


class CTCPair:
    """Current: MMS CTC likelihood; pronunciation = mean char log-prob; word = likelier of the two texts."""
    def __init__(self, tau=0.0):
        self.ctc = CTCScorer()
        self.tau = tau

    def pronunciation(self, path, text, lang):
        return to_score(self.ctc.text_logprob(path, text, LANG[lang]))

    def word(self, path, text, target, contrast, lang):
        with_target, with_contrast = pair_texts(text, target, contrast)
        lt = self.ctc.text_logprob(path, with_target, LANG[lang])
        lc = self.ctc.text_logprob(path, with_contrast, LANG[lang])
        return "unclear" if abs(lt - lc) <= self.tau else (target if lt > lc else contrast)


class IndicPair:
    """IndicConformer CTC: word = the likelier of the two texts (total log-likelihood); pronunciation is
    still MMS's per-character score (CTCPair), so only the word decision changes."""
    def __init__(self, tau=0.0):
        from indic_ctc import IndicCTCScorer
        self.indic = IndicCTCScorer()
        self.mms = None
        self.tau = tau

    def pronunciation(self, path, text, lang):
        if self.mms is None:
            self.mms = CTCScorer()
        return to_score(self.mms.text_logprob(path, text, LANG[lang]))

    def margin(self, path, text, swapped, lang):
        return self.indic.text_logprob(path, text, LANG[lang]) - self.indic.text_logprob(path, swapped, LANG[lang])

    def word(self, path, text, target, contrast, lang):
        swapped = " ".join(contrast if w == normalize(target) else w for w in words(text))
        d = self.margin(path, text, swapped, lang)
        return "unclear" if abs(d) <= self.tau else (target if d > 0 else contrast)


class ComboPair(IndicPair):
    """Product of experts: word decided by MMS total log-likelihood + IndicConformer total log-likelihood."""
    def margin(self, path, text, swapped, lang):
        if self.mms is None:
            self.mms = CTCScorer()
        def mms_total(t):
            return self.mms.text_logprob(path, t, LANG[lang]) * max(len(self.mms._targets(t)), 1)
        return super().margin(path, text, swapped, lang) + mms_total(text) - mms_total(swapped)


def evaluate(root, method):
    items = pd.read_csv(root / "items.csv")
    items = items.sort_values(["language", "clip_id", "condition"]).reset_index(drop=True)
    preds, scores = [], []
    for r in items.itertuples():
        path = str(root / r.audio_path)
        preds.append(method.word(path, r.text, r.target_word, r.contrast, r.language))
        scores.append(method.pronunciation(path, r.text, r.language))
    items["predicted_word"], items["score"] = preds, scores
    items["word_correct"] = items["predicted_word"] == items["heard_word"]
    return items, wide_from_items(items)


def wide_from_items(items):
    """One row per clip with its matched and mismatched scores, and whether matched scored higher."""
    wide = items.pivot_table(index=["language", "clip_id", "system_id", "category"], columns="condition",
                             values="score").reset_index()
    wide["detected"] = wide["matched"] > wide["mismatched"]
    return wide


def summarise(items, wide, name):
    rows = []
    for lang, g in items.groupby("language"):
        w = wide[wide["language"] == lang]
        # 95% CI over items (Appendix A draws, seed 0); the same draws for every method
        from common.bootstrap import proportion_ci
        g = g.sort_values(["clip_id", "condition"])
        lo, hi = proportion_ci(g["word_correct"].astype(float), f"dev/part4_word_identification/{lang}")
        rows.append({"method": name, "language": lang, "n_items": len(g), "n_clips": len(w),
                     "word_identification": g["word_correct"].mean(), "word_id_ci_lo": lo, "word_id_ci_hi": hi,
                     "error_detection": w["detected"].mean(),
                     "unclear": (g["predicted_word"] == "unclear").mean()})
    by_cat = wide.groupby(["language", "category"])["detected"].agg(["mean", "size"]).reset_index()
    by_cat_word = items.groupby(["language", "category"])["word_correct"].mean().reset_index()
    by_sys = wide.groupby(["language", "system_id"])["detected"].mean().reset_index()
    return pd.DataFrame(rows), by_cat.merge(by_cat_word, on=["language", "category"]), by_sys
