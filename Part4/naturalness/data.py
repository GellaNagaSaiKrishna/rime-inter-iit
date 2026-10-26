"""MANGO loading, clip-level aggregation and the frozen train/dev/test split."""
from pathlib import Path

import numpy as np
import pandas as pd
from huggingface_hub import snapshot_download

SYSTEMS = ["FS2", "VITS", "ST2", "ANC", "REF"]  # ANC = low anchor, REF = human recording
SPLIT_DIR = Path(__file__).parent / "splits"


def mango_root() -> Path:
    # Only fetch what we need (csvs + Hindi/Tamil audio), not English
    return Path(snapshot_download("ai4bharat/MANGO", repo_type="dataset",
                                  allow_patterns=["csvs/*", "audios/Hindi/*", "audios/Tamil/*"]))


def load_mango(lang: str, variant: str = "MUSHRA") -> pd.DataFrame:
    """Long format: one row per (rater, clip) -> [clip_path, system, text_id, rater_id, score]."""
    root = mango_root()
    wide = pd.read_csv(root / "csvs" / f"{lang.lower()}_{variant.lower()}.csv")
    # Each wide row = one rater scoring the same sentence from all 5 systems side by side
    long = pd.concat([
        pd.DataFrame({"clip_path": wide[f"{s}_Audio"].map(lambda p: str(root / p)),
                      "system": s, "rater_id": wide["Rater_ID"], "score": wide[f"{s}_Score"]})
        for s in SYSTEMS
    ], ignore_index=True)
    # Same basename across system folders = same sentence, e.g. train_hindifullfemale_04370
    long["text_id"] = long["clip_path"].map(lambda p: Path(p).stem)
    long["variant"] = variant
    return long


def clip_level(long: pd.DataFrame) -> pd.DataFrame:
    """Mean human score per clip (the target we correlate against)."""
    return (long.groupby(["clip_path", "system", "text_id"], as_index=False)
                .agg(human=("score", "mean"), n_ratings=("score", "size")))


def get_split(text_ids, lang: str, ratios=(0.70, 0.15, 0.15), seed: int = 42) -> pd.DataFrame:
    """Split by text_id so all renditions of a sentence stay in one split.
    Created once and saved; later runs (and fine-tuning) reuse the same file."""
    path = SPLIT_DIR / f"{lang.lower()}.csv"
    if path.exists():
        return pd.read_csv(path)
    ids = np.array(sorted(set(text_ids)))
    np.random.default_rng(seed).shuffle(ids)
    n_train, n_dev = int(ratios[0] * len(ids)), int(ratios[1] * len(ids))
    split = pd.DataFrame({"text_id": ids,
                          "split": ["train"] * n_train + ["dev"] * n_dev + ["test"] * (len(ids) - n_train - n_dev)})
    SPLIT_DIR.mkdir(exist_ok=True)
    split.to_csv(path, index=False)
    return split
