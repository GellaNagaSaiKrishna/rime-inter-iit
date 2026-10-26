"""Tier-2 sanity trials (no human labels): (clip, reference) pairs of known type.
Expected order of scores: same_real > cloned > diff_same_gender > diff_gender."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

TRIAL_TYPES = ["same_real", "cloned", "diff_same_gender", "diff_gender"]


def mango_corpus(lang):
    """MANGO: 2 speakers per language (one female, one male). REF = real recordings,
    other folders = TTS trained on / cloning that speaker. ANC (degraded anchor) is skipped."""
    from naturalness.data import mango_root  # Part4/ is on sys.path (see run_sanity.py)
    rows = []
    for p in (mango_root() / "audios" / lang.capitalize()).glob("*/*.wav"):
        system = p.parent.name
        if system == "ANC":
            continue
        speaker = p.stem.rsplit("_", 1)[0]  # e.g. train_hindifullfemale
        rows.append({"path": str(p), "system": system, "speaker": speaker, "text_id": p.stem,
                     "gender": "female" if "female" in speaker else "male"})
    return pd.DataFrame(rows)


def hf_token():
    """HF_TOKEN from the environment, else from Kaggle secrets (IndicVoices-R is gated)."""
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    from kaggle_secrets import UserSecretsClient
    return UserSecretsClient().get_secret("HF_TOKEN")


def indicvoices_corpus(lang, n_speakers=20, utts_per_speaker=5, seed=42):
    """IndicVoices-R: real speech only (no TTS), many speakers -> same/different-speaker trials.
    Reads test shards first, then train shards, until n_speakers are found; wavs are cached to disk."""
    import soundfile as sf
    from huggingface_hub import hf_hub_download, list_repo_files

    repo, lang_dir = "ai4bharat/indicvoices_r", lang.capitalize()
    out_dir = Path(__file__).parent / "data" / "indicvoices_r" / lang
    shards = sorted(f for f in list_repo_files(repo, repo_type="dataset", token=hf_token())
                    if f.startswith(f"{lang_dir}/") and f.endswith(".parquet"))
    shards = [f for f in shards if "/test-" in f] + [f for f in shards if "/train-" in f]

    rows, speakers = [], set()
    for shard in shards:
        df = pd.read_parquet(hf_hub_download(repo, shard, repo_type="dataset", token=hf_token()))
        df = df[df["duration"].between(3, 15)]  # drop very short / long utterances
        for spk, g in df.groupby("speaker_id"):
            if spk in speakers or len(g) < utts_per_speaker or len(speakers) >= n_speakers:
                continue
            speakers.add(spk)
            for i, r in enumerate(g.sample(utts_per_speaker, random_state=seed).itertuples()):
                path = out_dir / f"{spk}_{i}.wav"
                if not path.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(r.audio["bytes"])
                rows.append({"path": str(path), "system": "REF", "speaker": spk,
                             "text_id": f"{spk}_{i}", "gender": r.gender.lower()})
        if len(speakers) >= n_speakers:
            break
    return pd.DataFrame(rows)


def make_trials(corpus, seed=42):
    """One trial per clip and type. The reference is always a real recording (REF) of a
    different sentence, so trials never compare a clip with itself or its own text."""
    rng = np.random.default_rng(seed)
    refs = corpus[corpus["system"] == "REF"]
    out = []
    for c in corpus.itertuples():
        pools = {"same_spk": refs[(refs.speaker == c.speaker) & (refs.text_id != c.text_id)],
                 "same_gender": refs[(refs.speaker != c.speaker) & (refs.gender == c.gender)],
                 "diff_gender": refs[refs.gender != c.gender]}
        types = ({"same_real": "same_spk", "diff_same_gender": "same_gender", "diff_gender": "diff_gender"}
                 if c.system == "REF" else {"cloned": "same_spk"})
        for ttype, key in types.items():
            pool = pools[key]
            if len(pool):  # e.g. MANGO has no second speaker of the same gender
                ref = pool.iloc[rng.integers(len(pool))]
                out.append({"clip": c.path, "ref": ref.path, "type": ttype, "system": c.system, "speaker": c.speaker})
    return pd.DataFrame(out)
