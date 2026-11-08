"""MANGO loading, clip-level aggregation and the frozen train/dev/test split."""
from pathlib import Path

import numpy as np
import pandas as pd
from huggingface_hub import snapshot_download

SYSTEMS = ["FS2", "VITS", "ST2", "ANC", "REF"]  # ANC = low anchor, REF = human recording
SPLIT_DIR = Path(__file__).parent / "splits"
MANGO_REVISION = "4626e0c72c4d0aa70ce97be3755c0fbc3a2fd8cf"  # the commit results/preds_*.csv were scored on


def mango_root() -> Path:
    # Only fetch what we need (csvs + Hindi/Tamil audio), not English
    # Points to path ~/.cache/huggingface/hub/datasets--ai4bharat--MANGO/snapshots/<commit_hash>/
    return Path(snapshot_download("ai4bharat/MANGO", repo_type="dataset", revision=MANGO_REVISION,
                                  allow_patterns=["csvs/*", "audios/Hindi/*", "audios/Tamil/*"]))

def load_mango(lang: str, variant: str = "MUSHRA") -> pd.DataFrame:
    """Load the human ratings for one language and rating protocol.

    Returns one row per (rater, clip), with columns:
    clip_path, system, rater_id, score, text_id, variant.
    """
    root = mango_root()
    csv_path = root / "csvs" / f"{lang.lower()}_{variant.lower()}.csv"

    # The CSV is "wide": each row is one rater scoring the same sentence from all 5
    # systems side by side, with two columns per system (FS2_Audio, FS2_Score, VITS_Audio, ...)
    wide = pd.read_csv(csv_path)

    # Build one small table per system, holding only that system's audio and score
    per_system_tables = []
    for system in SYSTEMS:
        table = pd.DataFrame({
            # The CSV stores paths relative to the dataset folder, so make them full paths
            "clip_path": wide[f"{system}_Audio"].map(lambda p: str(root / p)),
            "system": system,
            "rater_id": wide["Rater_ID"],
            "score": wide[f"{system}_Score"],
        })
        per_system_tables.append(table)

    # Stack the tables into "long" format: each wide row becomes 5 rows, one per system
    long = pd.concat(per_system_tables, ignore_index=True)

    # The same filename across system folders means the same sentence,
    # e.g. .../FS2/train_hindifullfemale_04370.wav -> train_hindifullfemale_04370
    long["text_id"] = long["clip_path"].map(lambda p: Path(p).stem)

    # Which rating protocol these scores came from (MUSHRA, MUSHRA_DG, ...)
    long["variant"] = variant
    return long


def clip_level(long: pd.DataFrame) -> pd.DataFrame:
    """Mean human score per clip (the target we correlate against)."""
    return (long.groupby(["clip_path", "system", "text_id"], as_index=False)
                .agg(human=("score", "mean"), n_ratings=("score", "size")))


def get_split(text_ids, lang: str, ratios=(0.70, 0.15, 0.15), seed: int = 42) -> pd.DataFrame:
    """Assign each sentence to train, dev or test. Returns columns: text_id, split.

    Splits by text_id so all renditions of a sentence (the same sentence spoken by
    each system) stay in one split. Otherwise a model could be tested on a sentence
    it already heard in training, and its score would look better than it really is.

    Created once and saved; later runs (and fine-tuning) reuse the same file.
    """
    path = SPLIT_DIR / f"{lang.lower()}.csv"

    # Reuse the saved split, so every run and every model is judged on the same sentences
    if path.exists():
        return pd.read_csv(path)

    # text_ids has one entry per clip, so set() reduces it to one entry per sentence.
    # Sorting first means the shuffle below always starts from the same order.
    ids = np.array(sorted(set(text_ids)))

    # Random order, so a group isn't biased by how the sentences were listed.
    # A fixed seed gives the same shuffle every time.
    np.random.default_rng(seed).shuffle(ids)

    # How many sentences go to train and dev, e.g. 100 sentences -> 70 and 15
    n_train, n_dev = int(ratios[0] * len(ids)), int(ratios[1] * len(ids))

    # Label the shuffled sentences in order: first train, then dev, and test gets
    # whatever is left, so rounding can never drop a sentence
    split = pd.DataFrame({"text_id": ids,
                          "split": ["train"] * n_train + ["dev"] * n_dev + ["test"] * (len(ids) - n_train - n_dev)})

    # Save it, so the path.exists() check above finds it on every later run
    SPLIT_DIR.mkdir(exist_ok=True)
    split.to_csv(path, index=False)
    return split
