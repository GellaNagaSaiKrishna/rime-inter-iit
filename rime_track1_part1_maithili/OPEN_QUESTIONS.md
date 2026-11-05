# Open Questions — Rime Voice AI Challenge (Track 1 | Part 1 | Maithili)

---

### OQ-001: Google Drive Directory Structure and Mounting Path
- **Question:** What is the exact path on Google Drive where `baseline_pipeline_manifest.csv`, `audio_store/`, and associated files reside?
- **Evidence:** Verified from original notebook `InterIIT_15_Rime_Part_1.ipynb` Cell 0 (lines 39, 45, 76).
- **Resolution:** Path is strictly `/content/drive/MyDrive/Rime_Track1_Part1/Maithili`.
- **Status:** **RESOLVED** (2026-11-04).

---

### OQ-002: Private Hugging Face Backup Verification
- **Question:** What is the private Hugging Face repository ID where the baseline is backed up?
- **Evidence:** Verified from original notebook `InterIIT_15_Rime_Part_1.ipynb` Cell 3 (line 116).
- **Resolution:** Repo ID is `dakshdesai00/rime-track1-part1-maithili-baseline`.
- **Status:** **RESOLVED** (2026-11-04).

---

### OQ-003: Exact Column Names in `baseline_pipeline_manifest.csv`
- **Question:** What are the exact column headers present in the existing `baseline_pipeline_manifest.csv`?
- **Evidence:** Extracted directly from CSV header.
- **Resolution:** Headers are `['pair_id', 'transcript', 'audio_path', 'audio_sha256']`.
- **Status:** **RESOLVED** (2026-11-04).

---

### OQ-004: Native Speaker Review Workflow
- **Question:** How will the native Maithili speaker conduct evaluations?
- **Evidence:** Doubt session notes state that teams can define their own orthography/transcription standards. `internal_review_sample_baseline_seed42.csv` has listener columns: `['listener_1_correct', 'listener_2_correct', 'review_notes']`.
- **Resolution Lead:** Streamlit/Gradio local or Colab web UI in `notebooks/04_human_annotation.ipynb`.
- **Status:** In progress (Planned for Stage 1/2).

---

### OQ-005: Paired Angle Tag Handling in Baseline Cleaning
- **Question:** How does the original baseline code handle paired tags like `<laughter>text</laughter>`?
- **Evidence:** In `cell_0.py`, the baseline cleaning function used:
  `ANGLE_OR_SQUARE_TAG_PATTERN = re.compile(r"(<[^>]*>|\[[^\]]*\])")`
  `text = ANGLE_OR_SQUARE_TAG_PATTERN.sub(" ", text)`
  Wait! Notice this: Problem statement rule 3 says:
  "3. In the rest, delete every other tag in angle or square brackets, such as <pause>, <static_noise>, </static_noise> or [breathing], keeping the words between paired tags."
  When `clean_baseline_transcript` runs `ANGLE_OR_SQUARE_TAG_PATTERN.sub(" ", text)`, it removes `<tag>` and `</tag>` separately, which indeed leaves the text between them intact unless the regex greedily ate the inner text. Since `[^>]*` is non-greedy/stops at `>`, it stripped `<tag>` and `</tag>` as independent tokens, leaving the middle words intact!
- **Status:** **VERIFIED** — The regex correctly preserves words between opening and closing tags.
