# Project State — Rime Track 1 Part 1 (Maithili)

## Git & Checkpoint State
- **Active Branch:** `daksh/rime-track1-part1-maithili`
- **Starting Commit:** `d22ec5a9bbd5677ae900b248fb55d7836346e6e1`
- **Current Head Commit:** `ddfc6f1` (`feat(project): Synchronize full repository state across Stages 0-3.2`)
- **Upstream Tracking:** `origin/daksh/rime-track1-part1-maithili` (Synchronized & Pushed)
- **Git Modifications:** Stage 4 integrity corrections and regression tests staged locally.
- **Checkpoint Artifact:** [`outputs/branch_checkpoint.md`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/outputs/branch_checkpoint.md)

## Current Stage
**Stage 4 — Multi-Signal Model Feature Extraction & Human Calibration: INTEGRITY HARDENING COMPLETE.**
- **Stage 3.1 & 3.2 Completed & Audited:**
  - Full baseline dataset (10,031 clips) processed and verified in Colab.
  - Exactly 10,031 unique pair IDs with 100% status `ok`.
  - Physical SHA-256 audio verification passed; 0 hash mismatches, 0 corrupt files, 0 missing files.
- **Stage 4 Implementation & Integrity Hardening:**
  1. **Zero Fabrication of Missing Annotations:**
     - Removed all default positive assignment logic.
     - `derive_annotation_correctness` strictly returns `MISSING_LABEL` when any required field is null/NaN/empty.
     - Missing annotations are NEVER converted into default positive or uncertain labels.
  2. **Zero Fabrication of Model Inferences:**
     - MMS-LID and MMS-1B-All wrappers strictly return `None` / `np.nan` with explicit status (`model_not_loaded`, `audio_file_not_found`, `inference_error`) when unrun or failed.
     - NEVER copies reference transcript into ASR hypothesis. NEVER fabricates probabilities (e.g. `0.90`) or CER/WER/CTC values.
  3. **CTC Terminology & Limitations Hardening ([`src/alignment/ctc_aligner.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/alignment/ctc_aligner.py)):**
     - Renamed metric to `ctc_frame_max_posterior_mean`.
     - Documented that it is the average maximum frame-level softmax posterior, heavily influenced by blank tokens ($\epsilon$), and is NOT genuine reference-conditioned forced alignment.
  4. **Linguistic Marker Tiering ([`src/language_id/lexical_markers.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/language_id/lexical_markers.py)):**
     - Separated high-distinctive Maithili markers (`MAITHILI_DISTINCTIVE_MARKERS`) from shared Eastern Indo-Aryan pronominals (`SHARED_EASTERN_INDO_ARYAN_MARKERS`, e.g. 'हम', 'अपने').
     - Flagged Hindi ergative 'ने' as an indicator while explicitly noting it cannot independently establish non-Maithili speech.
     - Lexical scores remain exploratory descriptive features, not automatic rejection rules.
  5. **Validated Checkpointing & Atomic Writes ([`src/utils/checkpoint.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/utils/checkpoint.py)):**
     - Built `validate_checkpoint_chunk`: validates schema, row count, sequence alignment, duplicate absence, and status non-nullness.
     - Built `atomic_write_parquet`: writes to temporary file and renames via `os.replace` to prevent corrupted files on interrupted runs.
  6. **Statistical Reporting Rigor ([`src/evaluation/calibration.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/evaluation/calibration.py)):**
     - Full sample accounting: reports total, positive, negative, mixed, uncertain, missing label, and missing signal counts.
     - `compute_auc_roc`: returns `None` with status `insufficient_classes` when only one class is present (never returns artificial 0.50).
     - Reports both raw and direction-adjusted Spearman correlations (using rank-based Pearson correlation without fragile scipy dependencies).
     - Removed arbitrary fallback baseline precision of 0.70.
  7. **Guarded Operating Point Simulation:**
     - Requires approved dataset partition and valid empirical baseline precision. Returns explicit blocker statuses (`pending_partition`, `pending_annotations`).
- **Test Suite Status:**
  - **89 unit tests passing 100%** (`Ran 89 tests in 3.8s - OK`).
  - Added dedicated regression tests in `tests/test_checkpoint.py`, `tests/test_calibration.py`, `tests/test_lexical_markers.py`, and `tests/test_cer_and_alignment.py`.
- **Database Verification:**
  - Queried `app/data/annotation_lab.db`: exactly 3 current reviews completed out of 200 in Batch 1. Native speaker audit is incomplete.
- **Partition Blocker:**
  - No authoritative 3-way partition definition (Calibration, Dev, Holdout) currently exists in the repository.

## Verified Baseline Facts
- **Baseline Manifest Hash (SHA-256):** `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (VERIFIED UNTOUCHED)
- **Manifest Row Count:** `10,031` data rows + 1 header row = 10,032 lines (VERIFIED MATCH)
- **Full Pool Scanned:** `259,081` clips (~465.51 hours known duration) (VERIFIED in `records.jsonl`)
- **`records.jsonl` SHA-256:** `ba81a0998f3290de2c0aa5624f2e809bcf122a13cf830bd0f7d54a59e987627e` (VERIFIED MATCH)
- **Google Drive Canonical Location:** `/content/drive/MyDrive/Rime_Track1_Part1/Maithili`

## Next Tasks
1. Execute `notebooks/05_pipeline_development.ipynb` in Google Colab (GPU T4/V100/A100) to extract model features for the 10,031 baseline recordings into `pair_diagnostics.parquet`.
2. Await native speaker completion of the 200-clip Baseline Audit in the Streamlit Annotation Lab.
3. Review and approve the proposed reproducible 3-way partition strategy (Calibration vs Dev vs Locked Holdout).
