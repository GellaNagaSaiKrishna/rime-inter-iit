# Internal Baseline Audit Specification & Verification Record (Batch 1)

**Project:** Rime Voice AI Challenge — Inter-IIT Tech Meet 15.0 (Track 1 Part 1, Maithili)  
**Creation Date / Timestamp:** 2026-11-04T21:58:00+05:30  
**Updated Date / Timestamp:** 2026-11-04T22:06:00+05:30  
**Database Table:** `sample_batches` (`batch_id = 'batch1'`)  
**Audit Designation:** Internal Baseline Audit (200 clips)

---

## 1. Sample Identity & Integrity

| Property | Value / Verification |
| :--- | :--- |
| **Batch Identifier** | `batch1` (Database primary key preserved) |
| **Batch / Display Name** | **Baseline Audit — 200 clips** |
| **Audit Classification** | **Internal baseline audit** (NOT official evaluation data) |
| **Source File** | [`references/original/baseline_artifacts/internal_review_sample_baseline_seed42.csv`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/references/original/baseline_artifacts/internal_review_sample_baseline_seed42.csv) |
| **Sample Size** | 200 clips |
| **Parent Population** | Full 10,031-row baseline manifest (`baseline_pipeline_manifest.csv`) |
| **Baseline Manifest SHA-256** | `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` |
| **Random Seed** | `42` (`DEV_SEED` — Internal preview only) |
| **Selection Algorithm** | Official Rime Appendix A hash selection (`appendix_a_select`) |
| **Unique Pair IDs** | 200 / 200 (0 duplicates) |
| **Unique Audio Hashes** | 200 / 200 (0 duplicates) |
| **Audio Hash Alignment** | 100% exact match against baseline manifest |
| **Audio File Availability** | 100% present in Google Drive folder `1aORxVDe4U_qxh-t9szcPyXiIF8RGew0E` |

---

## 2. Mathematical Sampling Verification

The 200 clips in `internal_review_sample_baseline_seed42.csv` were verified by reconstructing the exact sampling code from the original baseline notebook ([`InterIIT_15_Rime_Part_1.ipynb`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/references/original/InterIIT_15_Rime_Part_1.ipynb#L4786-L4795)):

```python
def sha256_uint(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16)

def appendix_a_select(seed: int, selection_name: str, candidate_ids: List[str], m: int = 200) -> List[str]:
    seed_str = str(int(seed))
    scored = [
        (sha256_uint(f"{seed_str}|{selection_name}|{item_id}"), item_id.encode("utf-8"), item_id)
        for item_id in candidate_ids
    ]
    scored.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in scored[:m]]
```

When evaluated with `seed = 42`, `selection_name = "part1_baseline_pairs"`, and all 10,031 `pair_id`s:
- **Set Match:** 200 / 200 (100.0%)
- **List Order Match:** 200 / 200 (100.0%)
- **Integrity Result:** The sample is strictly authentic and mathematically reproducible.

---

## 3. Evaluation Protocol & Governance Clarifications

1. **Internal Baseline Audit Role:**
   - This 200-clip sample serves strictly as an **internal baseline audit** to diagnose verbatim errors, dialectal friction, and audio issues in the original 10,031-clip baseline pipeline.
   - It is **not** an official evaluation dataset and its precision bounds must never be reported as official evaluation results.

2. **Independent Official Evaluation:**
   - The competition organisers conduct the official evaluation independently under the Rime Problem Statement protocol using secret seeds, independent raters, and official bootstrap scoring.

3. **Independent Filtered Candidate Evaluation Required:**
   - When our conservative multi-signal filtering pipeline produces candidate subsets (e.g. 100-hour or filtered pools), candidate evaluation cannot reuse or extrapolate from this baseline audit.
   - The filtered candidate pool will require its own independently sampled evaluation batch.

4. **Queue Architecture & Pilot Isolation:**
   - **Active Queue:** The primary annotation queue in [`app/streamlit_app.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/app/streamlit_app.py) targets `batch1` (labeled in UI as "Baseline Audit — 200 clips", numbered `1` through `200`).
   - **Pilot Isolation:** The earlier 25 pilot sample clips remain in the SQLite database under `sample_group = 'pilot'` along with their completed reviews and revisions.
   - **Dashboard Filtering:** The Researcher Dashboard provides a dedicated scope dropdown (`Baseline Audit — 200 clips`, `Pilot (25 clips)`, `All Batches Combined`). Precision bounds and outcome counts for the baseline audit are computed exclusively on `batch1` clips, maintaining strict mathematical and operational isolation from pilot reviews.
   - **Persistent Resumption:** The application automatically resumes from the first pending clip in the baseline audit upon restart.
