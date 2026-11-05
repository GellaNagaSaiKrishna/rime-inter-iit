# Experiment Log — Rime Voice AI Challenge (Track 1 | Part 1 | Maithili)

All experiments, benchmarks, and diagnostic audits are cataloged here. Do not overwrite prior experiments.

---

### EXP-000: Historical Baseline Manifest Generation
- **Experiment ID:** EXP-000
- **Date Verified:** 2026-11-04
- **Dataset Revision:** `ARTPARK-IISc/Vaani` (`audio/Maithili`, revision `9e6ed4f94f7060e633cbc500480623ae7521522c`)
- **Code Provenance:** `InterIIT_15_Rime_Part_1.ipynb`
- **Configuration:**
  - Rule 1: Non-empty transcript.
  - Rule 2: Drop `[unintelligible]`, `[inaudible]`, `<UNKNOWN_SEGMENT>`.
  - Rule 3: Strip angle/square tags while preserving inner text.
  - Rule 4: Strip `{}` spellings.
  - Rule 5: Strip `--`, collapse whitespace, drop empty.
  - Rule 6: Keep each clip once with original audio (deduplicated by audio SHA-256).
- **Verified Results:**
  - Total scanned clips: 259,081 (465.51 hours known duration)
  - Dropped clips: 249,050 (447.07 hours)
  - Kept baseline clips: 10,031 (18.4372 hours)
  - Kept share: 3.872% clips, 3.961% hours
  - Baseline Manifest SHA-256: `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (VERIFIED MATCH)
- **Verified Output Locations:**
  - Google Drive: `/content/drive/MyDrive/Rime_Track1_Part1/Maithili/`
  - Hugging Face: `dakshdesai00/rime-track1-part1-maithili-baseline`
  - Local Mirror: `rime_track1_part1_maithili/references/original/baseline_artifacts/`
- **Status:** **VERIFIED BASELINE GROUND TRUTH**
