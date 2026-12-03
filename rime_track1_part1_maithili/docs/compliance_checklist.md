# Official Compliance Checklist & Regulatory Matrix
## Rime Voice AI Challenge | Track 1 Part 1 (Maithili)

---

## 1. Official Authority Documents
All rules and requirements derive strictly from:
1. **[`references/official/Rime.pdf`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/references/official/Rime.pdf):** Official Rime Voice AI Challenge Problem Statement.
2. **[`references/official/Rime Lab Doubt Session_ Track 1 Q&A.pdf`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/references/official/Rime%20Lab%20Doubt%20Session_%20Track%201%20Q&A.pdf):** Official doubt session clarifications.

---

## 2. Confirmed Compliance Constraints

| # | Domain | Constraint / Rule | Authority Reference | Verification Status |
| :---: | :--- | :--- | :--- | :---: |
| **1** | **Dataset Source** | Raw speech data pool is strictly `ARTPARK-IISc/Vaani` (`audio/Maithili`). | PS Page 8 | **CONFIRMED** |
| **2** | **Dataset Revision** | Locked commit hash: `9e6ed4f94f7060e633cbc500480623ae7521522c`. | PS Page 8 | **CONFIRMED** |
| **3** | **Dataset License** | Creative Commons Attribution 4.0 International (CC-BY-4.0). | PS Page 8 | **CONFIRMED** |
| **4** | **No External Audio** | Adding external recordings or synthetic speech to the Part 1 dataset is strictly prohibited. | PS Page 8 | **CONFIRMED** |
| **5** | **Baseline Cleaning** | Baseline manifest must follow official rules 1–6 without modification. | PS Page 9 | **CONFIRMED** |
| **6** | **Baseline Hash** | Baseline SHA-256 is immutable: `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d`. | Verified Ground Truth | **CONFIRMED** |
| **7** | **Script Conventions** | Spoken words must be in native Devanagari script; English code-switching in Latin script. | Q&A Page 2 | **CONFIRMED** |
| **8** | **Orthography Policy** | Teams may define/cite standardized orthography for underrepresented languages. | Q&A Page 2 | **CONFIRMED** |
| **9** | **Noise Tags** | Non-speech / acoustic tags are excluded from word accuracy; only spoken words count. | Q&A Page 2 | **CONFIRMED** |
| **10**| **Model Eligibility** | Any open model with research license; weights released before competition cutoff date. | PS Page 40 | **CONFIRMED** |
| **11**| **Model Packaging** | Commercial APIs are prohibited inside submitted pipelines or scored baselines. | PS Page 40 | **CONFIRMED** |
| **12**| **Appendix A Sampling**| Deterministic hash `SHA256(seed|selection|item_id)`, sorted ascending as hex uint. | PS Pages 42–43 | **CONFIRMED** |
| **13**| **Voice Gain Baseline**| Reference is fixed at 50%; candidate must be compared blind by $\ge 10$ listeners. | PS Page 10 | **CONFIRMED** |

---

## 3. Pretrained Model & Checkpoint Eligibility Matrix

Pretrained checkpoints must be vetted for release date, license, and training-set contamination before inclusion:

| Model Candidate | Purpose | Release Date | License | Vaani Data Overlap Risk | Eligibility Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MMS Maithili (`facebook/mms-1b-all`)** | ASR / Diagnostic Alignment | May 2023 | CC-BY-NC 4.0 | Pre-dates Vaani release | **ELIGIBLE** (Research use) |
| **IndicConformer (`ai4bharat/indicconformer`)** | ASR / CER Cross-check | 2023 | MIT | Trained on IndicVoices/Shruti | **ELIGIBLE** |
| **DeepFilterNet3** | Speech Enhancement Ablation | 2023 | MIT / Apache-2.0 | Synthetic/DNS datasets only | **ELIGIBLE** |
| **SraVaani (IISc)** | ASR / LID Validation | 2024 | TBD | **HIGH RISK:** SraVaani was trained directly on Vaani subsets. Cannot be treated as an independent evaluator without leak analysis. | **PENDING AUDIT** |
| **Vaani-LID Checkpoints** | Audio Language-ID | 2024 | TBD | **HIGH RISK:** Trained on Vaani splits. Potential circular validation. | **PENDING AUDIT** |

> [!WARNING]
> Do not infer model eligibility from paper publication dates. Check actual Git commit and Hugging Face release timestamps.

---

## 4. Unresolved Ambiguities & Open Questions

### Ambiguity 1: Official Whisper Measurement for Maithili
- **Observation:** Problem Statement mentions Whisper CER for intelligibility checks in some general sections (e.g. Parts 2/4). However, OpenAI Whisper (`whisper-large-v3`) does **not** natively include ISO-639-3 code `mai` (Maithili).
- **Compliance Policy:**
  - Do NOT silently replace Whisper with a different model while calling it Whisper.
  - Document this as an **explicit organizer clarification item**.
  - In internal diagnostics, use MMS-Maithili and IndicConformer-Maithili clearly labeled as internal proxies.

### Ambiguity 2: Training Data Contamination in IISc Checkpoints
- **Observation:** Pretrained models released by IISc/ARTPARK (e.g., SraVaani) may have seen the Vaani Maithili split during training.
- **Compliance Policy:** SraVaani may only be used as a supporting diagnostic tool, not as proof of generalization, until exact training splits are verified.

---

## 5. Distinction Between Four Evaluation Concepts

To avoid confounding internal development metrics with official competition scores:

```
+---------------------------------------------------------------------------------------------------+
| 1. INTERNAL SEED-42 REVIEW                                                                        |
| - Population: 200 clips drawn via Appendix A using seed=42 from baseline_pipeline_manifest.csv    |
| - Purpose: Historical sanity check created during baseline build.                                 |
| - Scope: Internal development only. NOT official evaluation data.                                 |
+---------------------------------------------------------------------------------------------------+
| 2. INTERNAL NATIVE-SPEAKER AUDIT                                                                  |
| - Population: Calibration (~100), Dev (~200), and Locked Holdout (~200) partitions                |
| - Purpose: Guide conservative filter design and validate ablation deltas.                         |
| - Evaluator: Team's native Maithili speaker (plus optional second annotator for agreement check). |
| - Scope: Internal engineering guidance.                                                           |
+---------------------------------------------------------------------------------------------------+
| 3. OFFICIAL PIPELINE PRECISION EVALUATION (2.5 Results Points)                                     |
| - Population: 200 pairs from pipeline_manifest.csv + 200 pairs from baseline_manifest.csv        |
| - Evaluator: Organizers' native listener panel (>= 2 listeners per pair, blind).                 |
| - Selection: Sampled using organizers' published seed AFTER dataset freeze.                       |
+---------------------------------------------------------------------------------------------------+
| 4. OFFICIAL VOICE GAIN EVALUATION (2.5 Results Points)                                            |
| - Population: 30 held-out sentences in Maithili written by other teams + 1 pooled speaker.        |
| - Evaluator: Organizers' panel (>= 10 listeners, blind head-to-head preference).                  |
| - Reference: 50% baseline score. Measured on trained TTS models.                                 |
+---------------------------------------------------------------------------------------------------+
```
