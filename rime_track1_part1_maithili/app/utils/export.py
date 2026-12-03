"""
Export Utilities for Admin Dashboard
Produces CSV and JSON downloads of human reviews.
"""

import io
import csv
import json
from typing import List, Dict, Any


def reviews_to_csv_bytes(reviews: List[Dict[str, Any]]) -> bytes:
    """Converts a list of review dictionaries into UTF-8 CSV bytes."""
    if not reviews:
        return b"review_id,annotator_id,blind_clip_token,overall_correctness\n"

    output = io.StringIO()
    fieldnames = list(reviews[0].keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for r in reviews:
        writer.writerow(r)

    return output.getvalue().encode("utf-8")


def reviews_to_json_bytes(reviews: List[Dict[str, Any]]) -> bytes:
    """Converts a list of review dictionaries into UTF-8 JSON bytes."""
    payload = {
        "record_count": len(reviews),
        "reviews": reviews
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
