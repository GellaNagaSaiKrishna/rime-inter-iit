"""
Appendix A Deterministic Sampling and Evaluation Protocol Implementation.
"""
import hashlib
from typing import List, Dict, Any, Tuple


def compute_item_hash(seed: int, selection: str, item_id: str) -> str:
    """
    Computes SHA-256 hash of seed|selection|item_id using UTF-8 bytes.
    Literal '|' separators, no added spaces, BOM or trailing newline.
    """
    text = f"{seed}|{selection}|{item_id}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sample_candidates_deterministic(
    candidate_ids: List[str],
    seed: int,
    selection: str,
    m: int = 200,
) -> List[str]:
    """
    Deterministic Appendix A candidate selection:
    1. For each candidate, compute SHA-256 of seed|selection|item_id.
    2. Sort by hash read as unsigned hex integer, lowest to highest.
       Break ties by item_id in ascending UTF-8 byte order.
    3. Take first m items.
    """
    scored = []
    for cid in candidate_ids:
        h_str = compute_item_hash(seed, selection, cid)
        h_int = int(h_str, 16)
        scored.append((h_int, cid))

    # Sort by (hash_int, item_id)
    scored.sort(key=lambda x: (x[0], x[1]))

    return [item[1] for item in scored[:m]]
