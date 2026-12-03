# Experiment Plan & Ablation Programme
## Rime Voice AI Challenge | Track 1 Part 1 (Maithili)

---

## 1. Objectives & Principles

The experiment programme evaluates candidate manifests against the official baseline reference under rigorous experimental controls:
1. **Concept Separation:** Baseline Precision ($b$) vs. Candidate Precision ($x$) vs. Voice Gain preference.
2. **Partition Discipline:**
   - **Calibration Set:** Used exclusively for threshold tuning and signal alignment.
   - **Development Set:** Used for comparing operating points (OP1/OP2/OP3) and ablations.
   - **Locked Holdout:** Evaluated strictly **once** on the frozen finalist candidate. No post-hoc rescue selection.
3. **Controlled Comparisons:** Every ablation isolates a single decision variable.

---

## 2. Core Experiment Matrix

| Experiment ID | Arm Description | Filtering Rules / Gates Applied | Target Operating Point | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **EXP-BASE** | Official Baseline Manifest | Official 6 rules (exact baseline reference) | 10,031 clips (~18.44 hrs) | Fixed reference baseline |
| **EXP-RAND** | Hours-Matched Random Control | Random sample of baseline matching candidate hours | Matches candidate duration | Tests whether gains come from filtering vs. data volume |
| **EXP-OP1** | Candidate Operating Point 1 | Conservative hard rejects + tight multi-signal agreement | Empirical (TBD post-audit) | Evaluates tight multi-modal consensus |
| **EXP-OP2** | Candidate Operating Point 2 | Conservative hard rejects + moderate multi-signal agreement | Empirical (TBD post-audit) | Evaluates balanced multi-modal consensus |
| **EXP-OP3** | Candidate Operating Point 3 | Conservative hard rejects only + minimal noise filtering | Empirical (TBD post-audit) | Evaluates broad lexical retention |

> [!NOTE]
> OP1, OP2, and OP3 are designated neutrally. Their precision, retention volume, and acoustic characteristics will be documented from empirical measurements on the Development Set rather than assumed in advance.

---

## 3. Leave-One-Gate-Out Ablation Suite (Evaluated on Development Set)

To measure the incremental contribution of each diagnostic signal:
- **Ablation A1: `[- Acoustic Diagnostic]`** — Disables WADA-SNR / Brouhaha routing.
- **Ablation A2: `[- Language-ID]`** — Disables text and audio LID routing.
- **Ablation A3: `[- ASR-CER Cross-check]`** — Disables MMS/IndicConformer transcript checks.
- **Ablation A4: `[- CTC Alignment]`** — Disables duration/alignment ratio gating.

### Evaluation Measures for Each Ablation
1. **Precision Delta ($\Delta$ Precision):** Measured against dev-set native speaker labels.
2. **False Rejection Rate (FRR):** Fraction of valid Maithili speech incorrectly discarded.
3. **Retained Hours & Clips:** Impact on usable speech volume.
4. **Vocabulary Coverage:** Unique Devanagari lexical types preserved.

---

## 4. Optional Modular Ablations

### A. DeepFilterNet Speech Enhancement (Controlled On/Off)
- `EXP-ENH-OFF`: Candidate pipeline using raw audio.
- `EXP-ENH-ON`: Candidate pipeline where noisy clips are enhanced via DeepFilterNet.
- **Rule:** Original raw audio must be preserved; enhanced audio is stored separately as `{sha256}_enhanced.wav`. Both are evaluated blind by native listeners.

### B. Untranscribed Data Expansion (Controlled On/Off)
- Kept strictly separate. Evaluated only if human-transcribed data demonstrates an irrecoverable coverage gap and the approach complies fully with challenge rules.

---

## 5. Controlled TTS Model Comparison (Voice Gain)

TTS fine-tuning is conducted only for the frozen finalist candidate and baseline controls:
- **Base Checkpoint:** Identical pretrained weights across all runs.
- **Hyperparameters & Steps:** Identical training schedule, optimizer, and learning rate.
- **Seeds:** Evaluated across 3 deterministic random seeds.
- **Voice Gain Test:** Blind preference test on the 30 held-out sentences with $\ge 10$ native listeners against the 50% baseline reference.
