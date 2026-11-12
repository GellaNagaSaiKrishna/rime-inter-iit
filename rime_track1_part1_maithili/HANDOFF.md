# Handoff — Session 2026-11-05 (Stage 4: Code Integrity Corrections & Calibration Readiness)

## 1. What was done in this session
1. **Eliminated All Fabricated Data and Default Labels:**
   - In [`notebooks/05_pipeline_development.ipynb`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/notebooks/05_pipeline_development.ipynb):
     - Removed all logic assigning default positive human labels (`transcript_quality = Correct`, etc.). Missing annotations remain missing.
     - Removed all logic creating fake MMS-LID predictions (`mai`, `0.90`, `0.05`). Unloaded/failed inference strictly stores `None` / `np.nan` with status `pending_gpu_inference` or explicit error.
     - Removed all logic copying reference transcripts into ASR hypotheses or creating fake CER (`0.12`), WER (`0.20`), or CTC confidence (`0.88`).
     - Removed arbitrary fallback baseline precision of 0.70.
2. **Corrected CTC Metric Terminology & Documented Limitations ([`src/alignment/ctc_aligner.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/alignment/ctc_aligner.py)):**
   - Renamed metric to `ctc_frame_max_posterior_mean`.
   - Explicitly documented that it is the average maximum frame-level softmax posterior:
     $$\frac{1}{T} \sum_{t=1}^T \max_c P(c \mid x_t)$$
   - Documented blank-frame limitation (unvoiced frames emit blank token $\epsilon$ with near 1.0 probability, inflating this mean).
   - Documented that it is NOT genuine reference-conditioned forced alignment; marked reference-trellis forced alignment as future work.
3. **Hardened Precedence Logic & Statistical Reporting ([`src/evaluation/calibration.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/evaluation/calibration.py)):**
   - `derive_annotation_correctness` now returns `MISSING_LABEL` when any required input is null/NaN/empty. Missing annotations are never converted into default or uncertain labels.
   - Preserves 4 derived states for completed annotations: `CORRECT`, `INCORRECT`, `MIXED_LANGUAGE`, `UNCERTAIN`.
   - `compute_baseline_precision_report` reports full sample breakdown (`total_sample_count`, `completed_count`, `positive_count`, `negative_count`, `mixed_count`, `uncertain_count`, `missing_label_count`). If no completed reviews exist, returns status `pending_annotations` and precision `None`.
   - `compute_auc_roc`: returns `None` with status `insufficient_classes` when only one class is present (never returns artificial 0.50).
   - `evaluate_signal_discriminative_power`: computes Spearman correlation via pure rank-based Pearson correlation without fragile scipy dependencies, and reports both raw and direction-adjusted correlations.
4. **Linguistic Marker Refinement & Cautious Shared Handling ([`src/language_id/lexical_markers.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/language_id/lexical_markers.py)):**
   - Divided markers into `MAITHILI_DISTINCTIVE_MARKERS` and `SHARED_EASTERN_INDO_ARYAN_MARKERS` (e.g. 'हम', 'अपने').
   - Handled shared markers cautiously; documented that lexical scores are exploratory features, not automatic rejection gates.
   - Refined Hindi ergative 'ने' handling in `score_text_lid` to avoid artificial confidence spikes.
5. **Checkpoint Validation & Atomic Parquet Operations ([`src/utils/checkpoint.py`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/src/utils/checkpoint.py)):**
   - Implemented `validate_checkpoint_chunk`: validates Parquet format, row count, sequence alignment, duplicate absence, and status non-nullness.
   - Implemented `atomic_write_parquet`: writes to temporary file and renames via `os.replace` to prevent corrupted files on interrupted runs.
   - Clarified that 500 clips is a checkpoint interval for sequential inference, not a model batch size.
6. **Annotation Status & Partition Blocker Resolution:**
   - Queried `app/data/annotation_lab.db`: found only 3 current completed reviews in the database out of 200 in Batch 1. Native speaker audit is incomplete.
   - Inspected repository for partitions: confirmed NO authoritative 3-way partition currently exists.
   - Proposed a reproducible Appendix A hash-based partition strategy (Calibration ~200, Dev ~300, Locked Holdout ~300) for user approval.
   - Guarded `simulate_operating_point`: returns `pending_partition` until an approved partition is established.
7. **Regression Tests:**
   - Complete project test suite: **89 tests passing 100% OK** (`Ran 89 tests in 3.8s - OK`).
   - Added `tests/test_checkpoint.py` and updated `tests/test_calibration.py`, `tests/test_lexical_markers.py`, and `tests/test_cer_and_alignment.py`.

---

## 2. Current State
- **Active Branch:** `daksh/rime-track1-part1-maithili`
- **Baseline Manifest SHA-256:** `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (Immutable & Untouched)
- **Unit Test Suite:** 89 tests passing (100% OK).
- **Stage 4 Code Status:** Complete, verified, and hardened.
- **Stage 4 Inference Status:** Ready for execution in Google Colab (GPU).
- **Stage 4 Calibration Status:** PENDING human annotations and partition approval.

---

## 3. How to Execute Stage 4 Inference in Google Colab

1. Open [`notebooks/05_pipeline_development.ipynb`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/notebooks/05_pipeline_development.ipynb) on Colab with a GPU runtime (T4, V100, or A100).
2. Run Cells 1–3 to verify baseline manifest integrity and extract lexical markers across all 10,031 clips on CPU (~1-2 minutes).
3. Run Cell 4 to execute MMS-LID sequential inference with verified atomic checkpoints every 500 clips.
4. Run Cell 5 to execute MMS-1B-All ASR inference, CER, and CTC posterior extraction with atomic checkpoints.
5. Run Cell 6 to compile and export `pair_diagnostics.parquet` and `pair_diagnostics.csv` to Google Drive.
6. Cells 7–9 will inspect annotation status and partition status, transparently reporting `pending_annotations` and `pending_partition` without fabricating results.
