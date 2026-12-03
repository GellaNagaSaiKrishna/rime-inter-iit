# Human Annotation Protocol & Native Speaker Review Strategy
## Rime Voice AI Challenge | Track 1 Part 1 (Maithili)

---

## 1. Principles & Objectives

The official evaluation of Part 1 depends entirely on human perception:
- **Pipeline Precision:** $\ge 2$ native listeners marking whether: (1) text is verbatim, (2) audio is clean, (3) speech is Maithili rather than Hindi.
- **Voice Gain:** $\ge 10$ native listeners performing head-to-head blind preference comparisons.

Automated metrics (DNSMOS, ASR CER, LID) are supporting diagnostics—they cannot substitute for native speaker judgment. Our internal annotation strategy grounds all pipeline design in verified native Maithili speaker evaluation.

---

## 2. Multi-Criteria Annotation Rubric & Schema

The annotator evaluates each clip across the 3 official criteria independently, preventing confounding effects:

```
                                    +-----------------------------+
                                    |     Presented Audio Clip    |
                                    +--------------+--------------+
                                                   |
           +---------------------------------------+---------------------------------------+
           |                                       |                                       |
           v                                       v                                       v
+---------------------+                 +---------------------+                 +---------------------+
| Criterion 1: Text   |                 | Criterion 2: Audio  |                 | Criterion 3: Lang   |
| Is text verbatim    |                 | Is audio clean &    |                 | Is speech Maithili  |
| what is spoken?     |                 | clearly audible?    |                 | rather than Hindi?  |
| [Correct / Incorrect|                 | [Clean & Intel /    |                 | [Maithili / Hindi / |
|   / Uncertain]      |                 |  Not Clean / Uncert]|                 |  Mixed / Other / Un]|
+----------+----------+                 +----------+----------+                 +----------+----------+
           |                                       |                                       |
           +---------------------------------------+---------------------------------------+
                                                   |
                                                   v
                                   +-------------------------------+
                                   |       Overall Correct?        |
                                   |   [CORRECT iff all 3 Criteria |
                                   |    pass exactly; else         |
                                   |    INCORRECT, MIXED, UNCERTAIN|
                                   +-------------------------------+
```

### Full Annotation Fields (Synchronized with `docs/annotation_rubric.md`)

| Field Name | Type | Description | Accepted Values / Range |
| :--- | :--- | :--- | :--- |
| `annotator_id` | string | Identifier of the native speaker | `NS_01`, `NS_02` |
| `pair_id` | string | Canonical pair identifier (hidden in UI) | e.g. `IISc_VaaniProject_...` |
| `blind_clip_token` | string | Obfuscated session token presented in UI | e.g. `CLIP_00481` |
| `timestamp` | string | ISO 8601 UTC timestamp of submission | ISO 8601 string |
| `review_duration_sec` | float | Active listening & review time in seconds | $\ge 0.0$ |
| `is_revision` | bool | Flag indicating whether this is a revised annotation | `True` / `False` |
| `previous_annotation_id`| string | Pointer to prior annotation if revised | UUID / string or null |
| `confidence_score` | int | Annotator self-reported certainty | `1` (very uncertain) to `5` (completely certain) |
| `transcript_correctness` | enum | Verbatim accuracy of transcript relative to audio | `Correct`, `Incorrect`, `Uncertain` |
| `error_categories` | multi-select | Active if transcript is `Incorrect` or `Uncertain` | `Missing words`, `Extra words`, `Substituted words`, `Word segmentation`, `Orthography/spelling`, `Other` |
| `audio_quality` | enum | Acoustic clarity and intelligibility | `Clean and intelligible`, `Not clean or unintelligible`, `Uncertain` |
| `language_identification` | enum | Linguistic classification of spoken speech | `Maithili`, `Hindi`, `Mixed Maithili-Hindi`, `Other`, `Uncertain` |
| `overall_correctness` | enum | **Derived strictly:** `transcript_correctness == 'Correct' && audio_quality == 'Clean and intelligible' && language_identification == 'Maithili'` | `CORRECT`, `INCORRECT`, `MIXED_LANGUAGE`, `UNCERTAIN` |
| `dialectal_variation` | bool | Flag indicating presence of regional/dialectal forms | `True` / `False` |
| `orthography_issue`| bool | Flag indicating spelling ambiguity requiring guide review | `True` / `False` |
| `requires_second_review` | bool | Flag requesting independent inspection by 2nd rater | `True` / `False` |
| `notes` | string | Annotator observations, corrections, or dialect context | Free text |

*Detailed operational definitions and Streamlit UI specifications are documented in [`docs/annotation_rubric.md`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/docs/annotation_rubric.md). Orthography standardization rules and vocabulary are documented in [`docs/orthography_guide_template.md`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/docs/orthography_guide_template.md).*

---

## 3. Blind Review Protocol

To prevent bias and cognitive anchoring:
1. **Source Obfuscation:** The annotator must not see whether a clip comes from the baseline manifest, candidate manifest, or an ablation run.
2. **Signal Obfuscation:** All model-generated scores (DNSMOS, ASR CER, LID confidence) must be completely hidden during review.
3. **Randomized Presentation:** Clip ordering is randomized with a fixed seed across speakers, districts, and audio lengths.
4. **Playback Interface:** Embedded HTML5 audio player supporting looped playback, slow-speed playback (0.8x), and waveform visualization.

---

## 4. Annotation Phases & Sample Partitions

```
                                      Total Labeled Data Budget
                                                  |
           +--------------------------------------+--------------------------------------+
           |                                                                             |
           v                                                                             v
+--------------------+                                                        +--------------------+
|  Phase 1: Pilot    |                                                        |  Phase 2: Partition|
|  20-30 Clips       |                                                        +----------+---------+
|  - Time benchmark  |                                                                   |
|  - Rubric alignment|                                       +---------------------------+---------------------------+
+--------------------+                                       |                           |                           |
                                                             v                           v                           v
                                                   +-------------------+       +-------------------+       +-------------------+
                                                   | Calibration Set   |       | Development Set   |       |  Locked Holdout   |
                                                   | ~100 Clips        |       | ~200 Clips        |       | ~200 Clips        |
                                                   | - Signal alignment|       | - Gate selection  |       | - Evaluated ONCE  |
                                                   | - Error analysis  |       | - Ablations       |       | - Never tuned on  |
                                                   +-------------------+       +-------------------+       +-------------------+
```

### Phase 1: Pilot Study (20–30 Clips)
- **Objective:** Measure empirical review throughput (seconds per clip) and resolve ambiguous edge cases with the native speaker.
- **Outcome:** Calibrated guidelines and formal definition of the full annotation budget.

### Phase 2: Partitioning Strategy
Annotated clips are partitioned into three strictly isolated subsets:
1. **Calibration Set (~100 clips):**
   - Used for initial error taxonomy, feature-to-judgment correlation, and exploratory threshold analysis.
2. **Development Set (~200 clips):**
   - Used for tuning conservative multi-signal gates, selecting candidate operating points, and running leave-one-gate-out ablations.
3. **Locked Holdout Set (~200 clips):**
   - **Sealed and frozen.** Never examined during pipeline design.
   - All threshold tuning happens exclusively on calibration data; all model and operating point comparisons happen on development data.
   - The selected candidate pipeline must be frozen **before** accessing locked holdout results.
   - The locked holdout is evaluated strictly **once**.
   - **Zero-Tolerance Rule:** No candidate modification, parameter re-tuning, or rescue selection is permitted based on holdout results.

---

## 5. Dual-Annotator Agreement Protocol

If feasible, a second native speaker will independently annotate a shared subset of approximately 30 clips:
- **Raw Agreement Percentage:** Computed separately for:
  $$\text{Agreement}_{\text{text}} = \frac{N_{\text{text match}}}{N}, \quad \text{Agreement}_{\text{audio}} = \frac{N_{\text{audio match}}}{N}, \quad \text{Agreement}_{\text{lang}} = \frac{N_{\text{lang match}}}{N}$$
- **Cohen's Kappa ($\kappa$):** Calculated for overall binary correctness:
  $$\kappa = \frac{p_o - p_e}{1 - p_e}$$
- **Interpretation & Limitations:** In high-prevalence categories (e.g. where 85% of samples pass), $\kappa$ can be artificially depressed due to the prevalence paradox. Both raw agreement percentage and category confusion matrices must be reported alongside $\kappa$.
- **Official Status Note:** This dual-annotator study is strictly an internal calibration tool; it is not the official organizer evaluation panel.

---

## 6. Sampling Strategy: Random vs. Targeted Edge Cases

To ensure statistical rigor without sacrificing discovery of failure modes:
1. **Random Representative Sample:** Stratified randomly across duration bins and source districts. Reflects true population precision.
2. **Targeted Edge-Case Sample:** Samples selected from regions of high model uncertainty:
   - High text-LID Maithili confidence but high Hindi auxiliary hits.
   - Low ASR agreement with the transcript but high acoustic SNR.
   - Borderline clipping ratio ($0.005 \le \text{clipping} \le 0.02$).
3. **Strict Separation:** Targeted edge cases must **never** be pooled directly with random samples to claim overall precision unless inverse probability weighting (IPW) is applied.

---

## 7. Metadata Governance (Fairness & Coverage)

Vaani metadata fields (`district`, `gender`, `image_category`) provide valuable contextual signals:
- **Permitted Uses:** Stratified sampling, regional dialect coverage analysis (e.g. Mithila central vs. border districts), speaker demographic fairness checks, and leakage detection.
- **Prohibited Uses:** Metadata fields must **never** be used as direct rejection filters (e.g., dropping clips simply because they originate from a specific district or demographic).
