"""Controlled-mispronunciation dev set: sentence selection, error plans and the clip manifest.

texts/{lang}.csv (committed, frozen): one row per (sentence, n_errors) with the intended text,
  the perturbed TTS input, the edits and the dev/test split.
data/{lang}/REF/{text_id}.wav: real IndicVoices-R recording of the intended text (0 errors).
data/{lang}/{system}/{text_id}_e{n}.wav: TTS of the n-error text (written by synth.py).
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1]))  # Part4/, for common/

from common.hf import hf_token
from perturb import apply_edits, in_script, plan_edits

HERE = Path(__file__).parent
TEXT_DIR, DATA_DIR = HERE / "texts", HERE / "data"
MAX_ERRORS = 3


def indicvoices_rows(lang, n_shards=3):
    """Utterances from the first IndicVoices-R shards (test first), with audio bytes."""
    from huggingface_hub import hf_hub_download, list_repo_files
    repo, lang_dir = "ai4bharat/indicvoices_r", lang.capitalize()
    shards = sorted(f for f in list_repo_files(repo, repo_type="dataset", token=hf_token())
                    if f.startswith(f"{lang_dir}/") and f.endswith(".parquet"))
    shards = ([f for f in shards if "/test-" in f] + [f for f in shards if "/train-" in f])[:n_shards]
    df = pd.concat([pd.read_parquet(hf_hub_download(repo, s, repo_type="dataset", token=hf_token())) for s in shards])
    df["iv_cer"] = df["cer"].astype(str).str.extract(r"([\d.]+)", expand=False).astype(float)
    return df.reset_index(drop=True)


def build_texts(lang, n_sentences=100, per_speaker=3, seed=42):
    """Pick sentences, plan nested 1..3-error edits, save real audio. Created once; later runs reuse it.
    Intended text = IndicVoices-R 'verbatim' (what the speaker actually said), so the real
    recording is a true 0-error rendition."""
    path = TEXT_DIR / f"{lang}.csv"
    if path.exists():
        return pd.read_csv(path)
    rng, usage = np.random.default_rng(seed), Counter()
    df = indicvoices_rows(lang)
    df["n_words"] = df["verbatim"].str.split().str.len()
    df = df[df["duration"].between(2, 12) & (df["iv_cer"] <= 0.1) & df["n_words"].between(5, 25)
            & df["verbatim"].map(lambda t: all(in_script(w, lang) for w in t.split()))]
    df = df.sample(frac=1, random_state=seed)

    rows, per_spk = [], Counter()
    for r in df.itertuples():
        if per_spk[r.speaker_id] >= per_speaker:
            continue
        edits = plan_edits(r.verbatim, lang, MAX_ERRORS, rng, usage)
        if edits is None:
            continue
        text_id = f"{lang}_{len(rows) // (MAX_ERRORS + 1):03d}"
        ref = DATA_DIR / lang / "REF" / f"{text_id}.wav"
        ref.parent.mkdir(parents=True, exist_ok=True)
        ref.write_bytes(r.audio["bytes"])
        for n in range(MAX_ERRORS + 1):
            rows.append({"text_id": text_id, "n_errors": n, "text": " ".join(r.verbatim.split()),
                         "tts_text": apply_edits(r.verbatim, edits[:n]), "edits": json.dumps(edits[:n], ensure_ascii=False),
                         "speaker_id": r.speaker_id, "gender": r.gender.lower(), "ref_duration": round(r.duration, 2)})
        per_spk[r.speaker_id] += 1
        if len(rows) == n_sentences * (MAX_ERRORS + 1):
            break
    texts = pd.DataFrame(rows)
    # Split by sentence, 50/50, so a tuned threshold or head is never tested on its own sentences
    ids = texts["text_id"].unique()
    rng.shuffle(ids)
    texts["split"] = texts["text_id"].map({t: "dev" if i < len(ids) // 2 else "test" for i, t in enumerate(ids)})
    print(f"{lang}: {texts.text_id.nunique()} sentences, contrast usage {dict(usage)}")
    TEXT_DIR.mkdir(exist_ok=True)
    texts.to_csv(path, index=False)
    return texts


def wav_path(lang, system, text_id, n_errors):
    if system == "REF":
        return DATA_DIR / lang / "REF" / f"{text_id}.wav"
    return DATA_DIR / lang / system / f"{text_id}_e{n_errors}.wav"


def load_manifest(lang, systems=None):
    """One row per existing clip, in the competition input format plus the hidden labels:
    clip_id, audio_path, language, text | system, text_id, n_errors, edits, split."""
    texts = build_texts(lang)
    systems = systems or sorted(p.name for p in (DATA_DIR / lang).iterdir() if p.is_dir())
    rows = []
    for system in systems:
        t = texts[texts["n_errors"] == 0] if system == "REF" else texts
        for r in t.itertuples():
            p = wav_path(lang, system, r.text_id, r.n_errors)
            if p.exists():
                rows.append({"clip_id": f"{r.text_id}_{system}_e{r.n_errors}", "audio_path": str(p),
                             "language": lang.capitalize(), "text": r.text, "system": system,
                             "text_id": r.text_id, "n_errors": r.n_errors, "edits": r.edits, "split": r.split})
    return pd.DataFrame(rows)


def spotcheck_sheet(lang, n=20, seed=42):
    """1-error TTS clips, spread over contrasts and systems, for a native listener to confirm the
    error is audible (TTS may smooth it away). Fill 'audible' with y / n / unsure."""
    m = load_manifest(lang)
    m = m[(m["n_errors"] == 1) & (m["system"] != "REF")].copy()
    e = m["edits"].map(lambda s: json.loads(s)[0])
    m["contrast"], m["intended_word"], m["tts_word"] = e.str["contrast"], e.str["from"], e.str["to"]
    m = m.sample(frac=1, random_state=seed).groupby("contrast").head(-(-n // m["contrast"].nunique())).head(n)
    sheet = m[["clip_id", "audio_path", "system", "contrast", "intended_word", "tts_word", "text"]].assign(audible="")
    sheet.to_csv(TEXT_DIR / f"spotcheck_{lang}.csv", index=False)
    return sheet


if __name__ == "__main__":
    for lang in sys.argv[1:] or ["hindi", "tamil"]:
        build_texts(lang)
        spotcheck_sheet(lang)
