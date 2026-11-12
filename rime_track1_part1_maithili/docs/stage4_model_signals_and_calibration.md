# Stage 4: Multi-Signal Model Feature Extraction & Human Calibration

**Project:** Rime Voice AI Challenge — Inter-IIT Tech Meet 15.0 (Track 1 Part 1, Maithili)  
**Stage:** Stage 4 — Multi-Signal Model Feature Extraction & Human Calibration Infrastructure  
**Status:** Implementation & Integrity Hardening Complete; Model Inference Ready; Calibration PENDING Human Annotations & Partition Approval  
**Baseline Manifest SHA-256:** `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (Immutable)  
**Baseline Dataset Size:** 10,031 clips  
**Audit Set:** 200-clip Internal Baseline Audit (`internal_review_sample_baseline_seed42.csv`)  

---

## 1. Overview & Objective

Stage 4 expands upon the deterministic acoustic diagnostics computed in Stage 3.1 & 3.2 by integrating **deep learning model signals, linguistic lexical markers, and human annotator calibration infrastructure**.

### Core Architecture Goals
1. **Linguistic & Text LID Extraction:** Extract closed-class grammatical tokens for Maithili and Hindi, distinguishing high-specificity Maithili markers from shared regional pronominals (e.g. 'हम', 'अपने') and flagging Hindi syntactic indicators (e.g. 'ने').
2. **Acoustic Language Identification (Audio LID):** Interface Meta MMS-LID (`facebook/mms-lid-4017`) on GPU with robust atomic checkpointing to estimate language probabilities.
3. **Orthogonal ASR Cross-Checks & Posterior Statistics:** Interface Meta MMS-1B-All (`facebook/mms-1b-all` with `mai` adapter) to produce independent transcript hypotheses, Character Error Rate (CER), Word Error Rate (WER), and exploratory frame-level CTC maximum posterior means (`ctc_frame_max_posterior_mean`).
4. **Unified Diagnostics:** Compile all acoustic, linguistic, LID, and ASR diagnostics into `pair_diagnostics.parquet` (10,031 rows $\times$ 35+ features).
5. **Human Annotation & Partition Dependency:** Calibration of thresholds, precision estimation, signal discrimination, and operating point selection are strictly dependent on completed native speaker human annotations and an approved three-way partition (Calibration, Development, Locked Holdout).

---

## 2. Multi-Signal Model Architecture & Metric Terminology

```
+---------------------------------------------------------------------------------------------------+
|                                STAGE 4 MULTI-SIGNAL FEATURE STACK                                 |
+--------------------------+--------------------------+---------------------------------------------+
| 1. LINGUISTIC / TEXT     | 2. ACOUSTIC LID          | 3. ORTHOGONAL ASR & POSTERIOR STATS         |
|    (Lexical Markers)     |    (Meta MMS-LID)        |    (MMS-1B-All 'mai' CTC)                   |
+--------------------------+--------------------------+---------------------------------------------+
| - maithili_distinctive   | - audio_lid_pred         | - asr_hypothesis                            |
| - shared_eia_hits        | - audio_lid_mai_prob     | - asr_cer (Character Error Rate)            |
| - hindi_aux_marker_hits  | - audio_lid_hin_prob     | - asr_wer (Word Error Rate)                 |
| - lexical_marker_ratio   | - audio_lid_entropy      | - ctc_frame_max_posterior_mean              |
| - has_hindi_ne_marker    | - audio_lid_status       | - asr_status                                |
| - text_lid_pred          |                          |                                             |
+--------------------------+--------------------------+---------------------------------------------+
                                          |
                                          v
+---------------------------------------------------------------------------------------------------+
| 4. UNIFIED ENGINEERING DIAGNOSTICS: pair_diagnostics.parquet (10,031 rows x 35+ columns)          |
+---------------------------------------------------------------------------------------------------+
                                          |
                                          v
+---------------------------------------------------------------------------------------------------+
| 5. NATIVE SPEAKER CALIBRATION & EVALUATION (BLOCKED: PENDING HUMAN ANNOTATIONS & PARTITION)      |
|    - Empirical Baseline Precision (b) [PENDING: only 3 reviews complete in DB]                    |
|    - Diagnostic AUC-ROC vs Human Ground Truth [PENDING annotations]                               |
|    - Operating Point Simulation [PENDING approved Calibration/Dev/Holdout partition]              |
+---------------------------------------------------------------------------------------------------+
```

### Signal 1: Morpho-Syntactic Lexical Markers
- **Tier 1 (`MAITHILI_DISTINCTIVE_MARKERS`):** High-specificity verb auxiliaries, inflections, and postpositions: `अछि`, `छथि`, `छै`, `छलाह`, `छल`, `छलहुँ`, `छलैक`, `भेल`, `गेल`, `कहलक`, `कहलन्हि`, `देखलियैक`, `करब`, `करबै`, `सँ`, `केँ`, `लेल`, `ताबत`, `अहाँ`, `अहाँक`, `तोहर`, `तोरा`, `ओकरा`, `हुनक`, `हुनका`.
- **Tier 2 (`SHARED_EASTERN_INDO_ARYAN_MARKERS`):** Common pronominals and particles shared across Maithili, Bhojpuri, Magahi, and colloquial Eastern Hindi (`हम`, `हमर`, `हमरा`, `अपने`, `ओकर`, `ककरा`, `जेकरा`, `तेकरा`, `सन`, `तँ`, `जँ`). These are tracked separately and treated with caution; they are NOT treated as definitive proof that the utterance is Maithili.
- **Hindi Contrastive Markers (`HINDI_AUX_MARKERS`):** Past copulas and auxiliaries (`था`, `थी`, `थे`, `होगा`, `होगी`, `होंगे`, `गया`, `गई`, `गए`, `रहा`, `रही`, `रहे`) and pronouns (`उसका`, `उसकी`, `मैंने`, `तुमने`, `उसने`...).
- **Hindi Ergative Marker (`has_hindi_ne_marker`):** Standalone token `ने`. An indicator of Hindi grammatical syntax, but its presence alone does NOT automatically establish that a clip is non-Maithili (e.g. natural code-switching or transcription noise).
- **Linguistic Governance:** Lexical scores remain exploratory descriptive features, NOT automatic rejection gates. Dialectal and orthographic diversity is preserved.

### Signal 2: Text LID & Code-Switching Detection
- Evaluates token densities of distinctive vs. shared markers.
- Produces: `text_lid_pred` (`mai` | `hin` | `mixed` | `und`), `text_lid_confidence` (0.0–0.90), and `is_code_switched` flag.

### Signal 3: Acoustic Language Identification (Audio LID)
- Utilizes `facebook/mms-lid-4017` on GPU.
- Evaluates `audio_lid_pred`, `audio_lid_mai_prob`, `audio_lid_hin_prob`, `audio_lid_entropy`.
- **Integrity Rule:** If the model is not loaded, audio is missing, or inference fails, all metric fields store `None` / `np.nan` with an explicit status (`model_not_loaded`, `audio_file_not_found`, `inference_error`). Default or fabricated predictions (e.g. `mai`, `0.90`) are strictly forbidden.

### Signal 4: Orthogonal ASR Cross-Checks & Character Error Rate
- Utilizes `facebook/mms-1b-all` with adapter `mai`.
- Computes Character Error Rate (CER) and Word Error Rate (WER) against reference transcripts normalized with Unicode NFC, stripped dandas/punctuation, and collapsed whitespace.
- **Integrity Rule:** If inference cannot be run, `asr_hypothesis`, `asr_cer`, and `asr_wer` store `None` / `np.nan`. Copying the reference transcript into hypothesis or fabricating CER values is strictly prohibited.

### Signal 5: CTC Posterior Statistics (`ctc_frame_max_posterior_mean`)
- Computes the mean maximum softmax posterior across acoustic frames:
  $$\text{ctc\_frame\_max\_posterior\_mean} = \frac{1}{T} \sum_{t=1}^T \max_c P(c \mid x_t)$$
- **CRITICAL METHODOLOGICAL LIMITATION:**
  - This metric is **NOT genuine reference-conditioned forced alignment**.
  - CTC models routinely emit the blank token ($\epsilon$) with probability $> 0.99$ during pauses, silence, and unvoiced segments, which can inflate this metric even when the transcript or speech has severe discrepancies.
  - It does **NOT** verify whether acoustic frames match the phonetic sequence of the reference transcript. Genuine reference-conditioned forced alignment (e.g. Viterbi alignment along the reference-constrained trellis or `ctc-segmentation`) is distinct and marked as future work.

---

## 3. Checkpointing & Atomic Write Architecture

To guarantee fault tolerance during Google Colab GPU execution across 10,031 clips:
1. **Checkpointing Interval:** Every 500 clips (sequential inference, not GPU batch size).
2. **Pre-Load Validation (`validate_checkpoint_chunk`):**
   - File existence and valid Parquet format.
   - Row count strictly equals the expected chunk slice length.
   - Exact `pair_id` alignment against the baseline manifest slice.
   - Zero duplicate `pair_id`s.
   - All expected columns present with non-null status values.
   - Incompatible or stale checkpoints are rejected and recomputed.
3. **Atomic Writes (`atomic_write_parquet`):**
   - Writes first to a temporary file in the target directory (`.{name}.tmp_{uuid}.parquet`).
   - Executes atomic rename via `os.replace` to eliminate partially-written or corrupt files on interruption.

---

## 4. Human Baseline Audit Ground-Truth Dependency

Ground truth for calibration originates exclusively from native Maithili annotator reviews in the Streamlit Annotation Lab.

### Precedence Logic (DEC-007, DEC-008)
- `MISSING_LABEL`: Any required annotation field is None, NaN, or empty. Missing annotations are NEVER converted into default positive or uncertain labels.
- `INCORRECT`: Any primary criterion fails (transcript `Incorrect`, audio `Not clean`, language `Hindi` or `Other`).
- `MIXED_LANGUAGE`: Transcript is `Correct`, audio is `Clean`, and language is `Mixed Maithili-Hindi`.
- `UNCERTAIN`: No criterion fails and at least one is `Uncertain`.
- `CORRECT`: Transcript is `Correct`, audio is `Clean`, and language is `Maithili`.

### Annotation Completion Status
- Current inspection of `app/data/annotation_lab.db`:
  - Exactly 4 total review rows exist, of which **3 are current completed reviews** (`is_current = 1`).
  - Total clips in internal review sample: 200.
  - **Audit Status:** **INCOMPLETE / PENDING.**
- **Consequence:**
  - Empirical baseline precision ($b$) cannot be computed.
  - Diagnostic signal discriminative power (AUC-ROC, Spearman correlation) cannot be evaluated.
  - Threshold calibration and candidate operating point selection cannot be performed.
  - All calibration outputs are guarded and return `pending_annotations`.

---

## 5. Dataset Partitioning Blocker & Proposed Strategy

### Blocker Status
- An authoritative, immutable three-way partition definition (Calibration vs. Development vs. Locked Holdout) does not currently exist in the repository.
- The 200-clip Baseline Audit sample (`internal_review_sample_baseline_seed42.csv`) is an **Internal Baseline Audit** to evaluate baseline errors; it must NOT be repurposed as Calibration, Dev, and Holdout simultaneously.
- Operating point simulation is guarded: `simulate_operating_point` returns `status: "pending_partition"` until an approved partition is established.

### Proposed Reproducible Partition Strategy (For Approval)
To partition the 10,031 baseline corpus without bias, we propose applying the official Rime Appendix A hash-based selection with distinct cryptographic salts:
1. **Calibration Set (~200 clips):**
   `sha256_uint("42|part1_calibration_pairs|pair_id")`
2. **Development Set (~300 clips):**
   `sha256_uint("42|part1_development_pairs|pair_id")` (disjoint from Calibration)
3. **Locked Holdout Set (~300 clips):**
   `sha256_uint("42|part1_locked_holdout_pairs|pair_id")` (disjoint from Calibration & Dev, sealed until final freeze)
4. **Unallocated Training/Corpus Pool:** Remaining 9,231 clips.

---

## 6. What Is Complete vs. What Must Wait

| Component | Status | Blocker / Dependency |
| :--- | :--- | :--- |
| **Lexical Marker Extraction Module** | COMPLETE | None (CPU, fully functional) |
| **Acoustic LID Model Wrapper** | COMPLETE | None (ready for Colab GPU execution) |
| **ASR & CTC Posterior Wrapper** | COMPLETE | None (ready for Colab GPU execution) |
| **Checkpoint & Atomic Write System** | COMPLETE | None |
| **Interactive Pipeline Notebook** | COMPLETE | None (ready for Colab GPU execution) |
| **Unit Test Suite (89 tests)** | COMPLETE (100% PASS) | None |
| **MMS-LID & ASR Inference (10,031 clips)** | READY | GPU runtime required (Google Colab) |
| **Empirical Baseline Precision ($b$)** | PENDING | Native speaker audit completion (200 clips) |
| **Signal AUC-ROC & Correlation** | PENDING | Native speaker audit completion |
| **Authoritative Partition Assignment** | PENDING | Partition proposal approval |
| **Operating Point Simulation (OP1-OP3)** | PENDING | Annotations & Partition approval |
| **Candidate Manifest Generation** | PENDING | Operating point derivation from calibration data |
