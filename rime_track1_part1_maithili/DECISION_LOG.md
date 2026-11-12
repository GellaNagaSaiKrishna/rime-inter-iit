# Decision Log — Rime Voice AI Challenge (Track 1 | Part 1 | Maithili)

This log records every important technical decision, rationale, alternatives considered, supporting evidence, and whether the decision is final or provisional. Historical decisions are never erased; superseded decisions are marked accordingly.

---

### DEC-001: Strict Three-Tier Environment Architecture
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** The local machine has constrained disk storage and no GPU suitable for 466 hours of audio data or full pipeline execution.
- **Decision:**
  - **Environment A (Local Computer / Antigravity):** Code development, static checks, unit tests, notebook maintenance, git/repo management, and permanent memory documentation. NEVER download or store raw Vaani audio, `audio_store`, large checkpoints, or heavy outputs locally.
  - **Environment B (Google Colab):** All heavy dataset operations, streaming, audio decoding, model training, GPU experiments, and diagnostic generation.
  - **Environment C (Google Drive):** Permanent storage for original baseline files, `audio_store`, dataset cache, checkpoints, experiment logs, and final submission artifacts.
- **Rationale:** Prevents local disk exhaustion and ensures reproducible, cloud-backed execution.
- **Alternatives Considered:** Local streaming or caching subsets locally (rejected due to disk limits and risk of incomplete artifacts).
- **Evidence:** Master project instructions Section 1.

---

### DEC-002: Immutability and Preservation of the Original Baseline
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** The original baseline has been created and backed up to a private Hugging Face repository. Reported SHA-256 is `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (10,031 rows).
- **Decision:**
  - The original baseline files on Google Drive and private Hugging Face backup must never be overwritten, modified, or deleted.
  - Stage 0 and all verification scripts must operate strictly in read-only mode.
  - Every subsequent candidate pipeline or manifest correction must be stored in a separate, versioned path and compared against this original reference.
- **Rationale:** The baseline manifest is the scored reference for Pipeline Precision and Voice Gain in the competition rules. Overwriting it destroys experimental reproducibility and historical integrity.
- **Alternatives Considered:** In-place updates or rebuilding the baseline (strictly rejected).
- **Evidence:** Master project instructions Section 3; Problem Statement p. 9.

---

### DEC-003: Sequential Stage-by-Stage Methodology (Starting with Stage 0)
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** Rushing into model development, filtering experiments, or transcription without independently verifying the existing baseline introduces latent compounding errors.
- **Decision:** Begin with Stage 0 (read-only audit of Google Drive baseline artifacts). Proceed to Stage 1 (baseline diagnostic analysis & error taxonomy) only after Stage 0 audit is complete and verified.
- **Rationale:** Ensures all claims, sizes, hashes, and data assumptions are backed by verified evidence before computational resources are spent.
- **Alternatives Considered:** Skipping straight to building pipeline enhancements (rejected).
- **Evidence:** Master project instructions Section 7 & 8.

---

### DEC-004: Strict Adherence to Official Problem Statement & Compliance Constraints
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** Part 1 has strict data provenance rules and evaluation constraints.
- **Decision:**
  - Raw audio pool is strictly `ARTPARK-IISc/Vaani` configuration `audio/Maithili` at commit `9e6ed4f94f7060e633cbc500480623ae7521522c` (CC-BY-4.0).
  - No external recordings or synthetic speech can be added to the Part 1 dataset.
  - Pretrained checkpoints used for any Part 1 components (e.g. ASR, LID, denoisers, alignments) must strictly comply with official eligibility rules (open models, research license, released before the cutoff).
  - Human evaluation scores will never be fabricated; internal proxies must be explicitly distinguished from official human evaluations.
- **Rationale:** Avoids disqualification and ensures complete regulatory and competition rule compliance.
- **Alternatives Considered:** None.
- **Evidence:** `Rime.pdf` pages 8–10, 40–44.


---

### DEC-005: Verified Baseline Artifacts & Provenance Discovery
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** Original baseline notebook (`InterIIT_15_Rime_Part_1.ipynb`) and artifact files in `references/original/` were discovered and audited.
- **Decision:**
  - Independently confirmed that the reported SHA-256 (`a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d`) exactly matches `baseline_pipeline_manifest.csv`.
  - Confirmed exactly 10,031 rows in the baseline manifest and 259,081 records in `records.jsonl`.
  - Confirmed the permanent Google Drive path: `/content/drive/MyDrive/Rime_Track1_Part1/Maithili`.
  - Confirmed the private Hugging Face backup repository: `dakshdesai00/rime-track1-part1-maithili-baseline`.
  - These artifacts are permanently marked as the frozen reference baseline.
- **Rationale:** Establishes mathematical and forensic ground truth for Part 1 without guessing or assumptions.
- **Alternatives Considered:** None.
- **Evidence:** Cryptographic hash verification and schema inspection on 2026-11-04.


---

### DEC-006: Diagnostic Rationalization & Partition Isolation
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** Reconciled technical review feedback regarding acoustic diagnostics, partition discipline, and operating point designations.
- **Decision:**
  - **Acoustic Diagnostics:** Reconciled WadaSNR and DNSMOS with Brouhaha and SQUIM. Recorded specific purpose, expected outputs, limitations, and justifications. All objective acoustic metrics are defined strictly as exploratory diagnostics and routing signals, NOT universal hard filters.
  - **Partition Isolation:** Strictly firewalled Calibration, Development, and Locked Holdout sets. All threshold tuning occurs exclusively on calibration data; configuration/ablation comparisons occur on development data. The finalist candidate must be frozen before evaluating the locked holdout, which is evaluated strictly once with zero rescue runs.
  - **Operating Points:** Neutral designations OP1, OP2, and OP3 adopted. Characteristics (precision vs. retention) will be derived from development set measurements rather than assumed in advance.
  - **Stage 0 Verification Clarity:** Distinguished local cryptographic verification (performed on local copies in `references/original/`) from Google Drive verification (executed in Colab via notebook).
- **Rationale:** Prevents metric proliferation, data snooping, and premature performance claims.
- **Alternatives Considered:** Universal hard SNR gates or premature "high-precision" labeling (rejected).
- **Evidence:** Problem Statement compliance and peer review consensus.


---

### DEC-007: Human Annotation Rubric & Native Speaker Specification
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** Formalized human annotation specification and orthographic standardization for Streamlit Annotation Lab.
- **Decision:**
  - **Three-State Choices:** Transcripts (`Correct`, `Incorrect`, `Uncertain`), Audio Quality (`Clean and intelligible`, `Not clean or unintelligible`, `Uncertain`), and Language Identification (`Maithili`, `Hindi`, `Mixed Maithili-Hindi`, `Other`, `Uncertain`).
  - **Derived Correctness Rule:** A pair is `CORRECT` if and only if transcript is `Correct`, audio is `Clean and intelligible`, and language is `Maithili`. Mixed language is treated as an isolated category (`MIXED_LANGUAGE`), not a passing state.
  - **Zero Silent Conversion:** `Uncertain` labels are never collapsed into `Incorrect` or `Correct`; upper, lower, and resolved precision bounds must be reported.
  - **Orthography Sovereignty:** Established `docs/orthography_guide_template.md` with all non-ratified phonetic/spelling rules marked `PENDING NATIVE SPEAKER REVIEW`. Dialectal variants must not be marked incorrect.
  - **Sample Separation:** Stratified 20–30 clip pilot study to benchmark annotation duration and calibrate guidelines before any full baseline audit (~200 clips) or targeted diagnostic sampling (~100 clips).
- **Rationale:** Ensures subjective evaluations are unforced, mathematically rigorous, scientifically auditable, and grounded in native speaker consensus without cognitive anchoring.
- **Alternatives Considered:** Binary True/False forced-choice ratings, or treating mixed-language speech as passing (rejected).
- **Evidence:** Master Reference specifications, official doubt session Q&A guidelines, and linguistic analysis.


---

### DEC-008: Annotation Precedence Logic, Confidence Semantics & Pilot Scope
- **Date:** 2026-11-04
- **Status:** Final
- **Context:** Refined overall correctness derivation, annotator confidence definition, sampling rigor, and linguistic approval structure prior to building Streamlit Annotation Lab.
- **Decision:**
  - **Deterministic Precedence Logic:**
    1. `INCORRECT` if any primary criterion explicitly fails (transcript `Incorrect`, audio `Not clean`, language `Hindi` or `Other`), except when the sole failure is mixed language.
    2. `MIXED_LANGUAGE` if and only if transcript is `Correct`, audio is `Clean and intelligible`, and language is `Mixed Maithili-Hindi`.
    3. `UNCERTAIN` if no criterion explicitly fails and at least one criterion is `Uncertain`.
    4. `CORRECT` if all three criteria pass.
  - **Confidence Semantics:** Defined `confidence_score` as confidence in the annotation judgment, NOT confidence that the pair is correct. Annotators can mark `Uncertain` with high confidence.
  - **Annotator Identity & Privacy:** Configurable and extensible database schema; no hardcoded annotator list; private details never exposed across annotators.
  - **Sampling Discipline:** Explicit separation of simple random, weighted stratified, and targeted diagnostic samples. Prohibited calculating unweighted precision from disproportionate stratified samples.
  - **Audio Truncation Guidance:** Clarified that natural sentence endings must not be rejected merely because the audio recording cuts off cleanly after speech stops.
  - **Linguistic Sovereignty Table:** Added formal 9-topic Ratification & Approval Table in `docs/orthography_guide_template.md` with all rules pending native speaker review (`UNRESOLVED`).
  - **Pilot Terminology:** Designated initial 20–30 clip run as a usability, timing, and workload pilot, without claiming statistically reliable fatigue rates.
- **Rationale:** Eliminates ambiguity, prevents statistical bias, and respects native speaker authority.
- **Alternatives Considered:** Collapsing mixed language into incorrect, or assuming rules are finalized without native speaker sign-off (rejected).
- **Evidence:** Problem Statement guidelines and team technical alignment.

---

### DEC-009: Stage 4 Multi-Signal Model Feature Extraction & Human Calibration Architecture
- **Date:** 2026-11-05
- **Status:** Final
- **Context:** Transitioning to Stage 4 required defining the multi-signal model stack (lexical markers, Text LID, Audio LID, orthogonal ASR, CTC alignment) and formalizing the data-driven calibration methodology using native speaker audit labels.
- **Decision:**
  - **Morpho-Syntactic Lexical Extraction:** Implemented closed-class Maithili marker dictionary (`MAITHILI_MARKERS`) and Hindi contrastive auxiliary dictionary (`HINDI_AUX_MARKERS`), explicitly detecting the Hindi ergative case marker ('ने') which is absent in Maithili.
  - **Acoustic LID:** Adopted Meta MMS-LID (`facebook/mms-lid-4017`) as the acoustic language identification model, extracting target Maithili softmax probability (`audio_lid_mai_prob`), Hindi probability (`audio_lid_hin_prob`), and prediction entropy.
  - **Orthogonal ASR & Alignment:** Adopted Meta MMS-1B-All (`facebook/mms-1b-all` with `mai` adapter) for independent transcript generation, Character Error Rate (CER) calculation on Devanagari NFC-normalized text, and CTC frame-to-token lattice confidence scoring.
  - **Human Baseline Calibration:** Built empirical precision calculator applying 95% Wilson score confidence intervals across lower, upper, and resolved bounds, primary error taxonomy breakdown, and AUC-ROC discriminative power evaluation.
  - **Candidate Operating Point Simulation:** Operating point exploration (OP1, OP2, OP3) is restricted exclusively to the Calibration partition. Voice Gain proxy is computed strictly as $(P_{\text{cand}} / P_{\text{base}}) \times \sqrt{Y_{\text{cand}} / Y_{\text{base}}}$.
  - **Colab GPU Batching & Checkpointing:** Configured batch chunking (500 clips per chunk) with persistent parquet checkpoints on Google Drive to ensure seamless recovery across Colab session disconnections.
- **Rationale:** Grounding candidate filtering criteria in empirical native speaker calibration and multi-signal model consensus prevents arbitrary or biased threshold selection.
- **Alternatives Considered:** Relying solely on Whisper (rejected due to lack of native Maithili support) or applying uncalibrated hard acoustic cutoffs (strictly prohibited).
- **Evidence:** Problem Statement p. 8–10; DEC-006; Stage 4 technical specification.
