# Implementation Specification — Rime Track 1 Part 1 (Maithili)
## Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0

---

## 1. System Architecture & Environment Responsibilities

The project strictly follows a three-tier execution and storage separation:

```
+--------------------------------------------------------------------------+
|                     ENVIRONMENT A: LOCAL MAC (Antigravity)               |
| - Source code authoring, linting, packaging, and unit tests (pytest)     |
| - Notebook preparation and static validation                             |
| - Architecture documentation, data contracts, and decision logs          |
| - Output review, error taxonomy analysis, and report generation          |
| * STRICT RULE: No audio storage, no raw dataset downloads, no GPU runs  |
+------------------------------------+-------------------------------------+
                                     | Code & Notebook Sync
                                     v
+------------------------------------+-------------------------------------+
|                     ENVIRONMENT B: GOOGLE COLAB (Compute)                |
| - Mounts Google Drive workspace at /content/drive/MyDrive/Rime_...       |
| - Dataset access via Hugging Face datasets streaming                     |
| - Audio decoding (soundfile/wave), feature extraction, and SNR analysis  |
| - Pretrained model inference (MMS, IndicConformer, LID) on CPU/GPU       |
| - Candidate manifest generation and deterministic Appendix A sampling    |
+------------------------------------+-------------------------------------+
                                     | Read/Write Checkpoints & Artifacts
                                     v
+------------------------------------+-------------------------------------+
|                  ENVIRONMENT C: GOOGLE DRIVE (Persistent Storage)        |
| - Canonical workspace: /content/drive/MyDrive/Rime_Track1_Part1/Maithili |
| - Baseline artifacts (baseline_pipeline_manifest.csv, audio_store/)      |
| - Candidate manifests (outputs/candidates/candidate_v*.csv)             |
| - Full diagnostics (outputs/diagnostics/pair_diagnostics_v*.csv)        |
| - Human annotation sheets, checkpoints, and model weights                |
+------------------------------------+-------------------------------------+
                                     | Backup (Read-Only Mirror)
                                     v
+------------------------------------+-------------------------------------+
|                  ENVIRONMENT D: HUGGING FACE PRIVATE BACKUP             |
| - Repository: dakshdesai00/rime-track1-part1-maithili-baseline           |
| - Immutable remote backup of original baseline artifacts                 |
| * STRICT RULE: Never overwrite or push without explicit approval         |
+--------------------------------------------------------------------------+
```

### Stage 0 Verification Scope Clarification
- **Locally Performed Integrity Checks (Antigravity):**
  - Binary SHA-256 computation of local baseline copy in `references/original/baseline_artifacts/baseline_pipeline_manifest.csv` matched `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d`.
  - Verified exact row count of 10,031 rows and unique audio SHA-256 hashes.
  - Verified `records.jsonl` (259,081 lines) and `part1_pair_diagnostics.csv` (10,031 rows).
  - Decompiled and audited original baseline construction notebook `InterIIT_15_Rime_Part_1.ipynb`.
- **Google Drive Cloud Verification (Google Colab):**
  - Confirmed via historical `progress.json` and `part1_development_summary.json` records that the workspace exists at `/content/drive/MyDrive/Rime_Track1_Part1/Maithili`.
  - Independent live verification against Google Drive is scheduled via `01_baseline_integrity_audit.ipynb` to be run by the user in Colab. No live Google Drive connection was made locally.

---

## 2. Notebook Execution Order & Workflow

Colab notebooks must be executed sequentially to ensure deterministic outputs:

| Sequence | Notebook File | Objective | Primary Environment | Output Artifact |
| :---: | :--- | :--- | :---: | :--- |
| **00** | `00_drive_and_environment_inspection.ipynb` | Mount Drive, verify paths, check hardware & dependencies | Colab (CPU) | Environment check log |
| **01** | `01_baseline_integrity_audit.ipynb` | Live read-only cryptographic verification of Drive files | Colab (CPU) | `stage0_audit_report.json` |
| **02** | `02_dataset_exploration.ipynb` | **Stage 1: Existing Baseline Artifact Exploration** | Colab (CPU) | Stage 1 summary tables & JSON |
| **03** | `03_audio_diagnostics.ipynb` | Extract continuous acoustic diagnostic signals | Colab (GPU) | Extended diagnostics parquet |
| **04** | `04_human_annotation.ipynb` | Interactive blind review UI for native Maithili speaker | Colab / Local | Annotation CSVs |
| **05** | `05_pipeline_development.ipynb` | Extract LID & ASR signals; build candidate manifests OP1/OP2/OP3 | Colab (GPU) | Candidate manifests |
| **06** | `06_candidate_evaluation.ipynb` | Dev-set benchmark, leave-one-gate-out ablations, holdout evaluation | Colab (GPU) | Evaluation ablation tables |
| **07** | `07_final_submission.ipynb` | Generate `freeze.txt`, `outputs.zip`, `outputs_hash.txt` | Colab (CPU) | Submission bundle |

---

## 3. Acoustic Diagnostic Signals: Rationalization & Justification

Rather than proliferating redundant models, the acoustic diagnostic suite reconciles previously reviewed tools (WadaSNR, DNSMOS, Brouhaha, SQUIM). **All objective acoustic metrics are strictly exploratory diagnostics and routing signals, NOT universal hard filters.**

| Metric / Tool | Purpose | Expected Output | Limitations | Justification |
| :--- | :--- | :--- | :--- | :--- |
| **Frame Energy Contrast (built-in)** | Signal-level energy dynamics | dB contrast (P90 vs P10 RMS) | Sensitive to prolonged silence; not true SNR | Already computed in baseline diagnostics; zero inference cost. |
| **Clipping Ratio (built-in)** | Sensor saturation detection | Fraction of samples $\ge 0.999$ | Does not distinguish hard digital clipping from high volume | Already computed; essential for catching obvious hardware distortion. |
| **Speech Frame Ratio (built-in)** | Voice activity proxy | Active frames / total frames | Low energy consonants may be misclassified | Already computed; useful for identifying dead air. |
| **WADA-SNR** | Signal-to-Noise Ratio estimation | Continuous dB value ($\sim 0$ to $40$ dB) | Assumes stationary background noise; degrades on non-stationary babble | Lightweight, standard C/Python signal estimator; avoids heavy neural network inference. |
| **Brouhaha (or DNSMOS)** | Non-intrusive speech quality & SNR | Quality score (1–5), SNR (dB), C50 (reverberation) | Neural estimators trained predominantly on Western/English datasets | Evaluated on calibration set against native listener judgment before adopting. |
| **Torchaudio SQUIM** | Multi-dimensional speech assessment | PESQ, STOI, and SI-SDR estimates | Proxy estimates only; known to diverge on spontaneous Indian speech | Retained as secondary diagnostic for edge cases; excluded from primary routing. |

> [!IMPORTANT]
> **No Universal Hard Acoustic Thresholds:** Short utterances, quiet speech, or emotionally expressive variations must never be discarded by rigid SNR or speech-ratio cutoffs. Only verified defective clips (e.g. total silence, severe full-clip clipping) are eligible for hard rejection.

---

## 4. Evaluation Separation: Calibration, Development, and Locked Holdout

To maintain scientific integrity and prevent data snooping, all data partitions are strictly firewalled:

```
+-------------------------------------------------------------------------------------------------------+
|                                  LABELED DATA PARTITIONS                                              |
+-----------------------------------+-----------------------------------+-------------------------------+
|       1. CALIBRATION SET          |        2. DEVELOPMENT SET         |      3. LOCKED HOLDOUT        |
|           (~100 Clips)            |           (~200 Clips)            |           (~200 Clips)        |
+-----------------------------------+-----------------------------------+-------------------------------+
| - Rubric alignment with native spk| - Operating point comparisons     | - Frozen before access        |
| - Diagnostic vs label correlation | - Leave-one-gate-out ablations    | - Evaluated STRICTLY ONCE     |
| - ALL threshold exploration occurs| - Candidate model selection       | - ZERO tuning or rescue runs  |
|   exclusively here.               | - Controls & ablation benchmarks  | - Final internal benchmark    |
+-----------------------------------+-----------------------------------+-------------------------------+
```

### Strict Rules of Partition Isolation
1. **Calibration Set:** All threshold calibration, error analysis, and metric alignment occur exclusively on this partition.
2. **Development Set:** Used solely for comparing competing configurations (OP1 vs. OP2 vs. OP3) and running leave-one-gate-out ablations.
3. **Locked Holdout Set:** Sealed at the start of human annotation. The chosen candidate pipeline must be frozen **before** the locked holdout is unblinded. It is evaluated exactly **once**. No candidate modification, threshold re-tuning, or "rescue" re-selection is permitted based on holdout performance.

---

## 5. Candidate Operating Points: OP1, OP2, and OP3

Candidate manifests are designated neutrally as **OP1**, **OP2**, and **OP3**. They are **not** labeled as "high precision", "balanced", or "high retention" until empirical measurements on the Development Set establish their actual characteristics:

- **Operating Point 1 (OP1):** Conservative hard rejections combined with tight multi-signal agreement across acoustic, LID, and ASR diagnostics.
- **Operating Point 2 (OP2):** Conservative hard rejections combined with moderate multi-signal agreement, permitting minor dialectal code-mixing.
- **Operating Point 3 (OP3):** Conservative hard rejections only, retaining the broad lexical pool while discarding verified corrupt audio and empty transcripts.

---

## 6. Data Contracts & Standardized Schemas

### A. Official Baseline Manifest (`baseline_pipeline_manifest.csv`)
- `pair_id` (string): Stable clip identifier.
- `transcript` (string): Cleaned strictly by baseline rules 1–6.
- `audio_path` (string): Path to 16kHz mono WAV clip.
- `audio_sha256` (string): 64-char lowercase hexadecimal SHA-256 hash.

### B. Candidate Pipeline Manifest (`pipeline_manifest.csv`)
- Same 4 columns: `pair_id, transcript, audio_path, audio_sha256`.
- Sorted deterministically by `pair_id` UTF-8 bytes. All audio hashes unique.

### C. Engineering Diagnostics Record (`pair_diagnostics.parquet` / `.csv`)
Maintained separately to preserve full observability:
- Identifiers (`pair_id`, `source_id`, `source_index`, `audio_sha256`, `audio_path`).
- Text lineage (`raw_transcript`, `cleaned_transcript`, `cleaning_ops_applied`).
- Acoustic diagnostics (`duration_sec`, `clipping_ratio`, `speech_frame_ratio`, `frame_energy_contrast_db`, `wada_snr_db`, `brouhaha_snr`).
- Linguistic diagnostics (`maithili_marker_hits`, `hindi_aux_marker_hits`, `text_lid_lang`, `audio_lid_lang`).
- ASR diagnostics (`asr_mms_cer`, `asr_indicconformer_cer`, `ctc_alignment_score`).
- Provenance (`hard_rejected`, `hard_rejection_reason`, `operating_point_retained`).

### D. Human Annotation Record (`human_annotations.csv`)
- `review_id, blind_clip_id, annotator_id, transcript_correct, audio_clean, language, overall_correct, primary_error, orthographic_flag, dialect_notes, confidence, duration_sec`.
