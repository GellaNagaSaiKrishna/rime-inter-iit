# Human Annotation Rubric & Streamlit Interface Specification
## Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

---

## 1. Executive Context & Methodological Purpose

Track 1 Part 1 evaluation for the Rime Voice AI Challenge is anchored in subjective human perception:
1. **Pipeline Precision:** $\ge 2$ native listeners independently verify whether:
   - Text is verbatim what is spoken.
   - Audio is clean and intelligible.
   - Speech is Maithili rather than Hindi.
2. **Voice Gain Preference:** $\ge 10$ native listeners evaluate 30 held-out sentences in a blind head-to-head preference test against a 50% baseline reference.

Automated metrics (DNSMOS, ASR CER, LID confidence) are supportive diagnostic signals, but **native speaker judgment is our ultimate source of truth**. 

### Role of Internal Annotation & Annotator Identity
We currently have **one native Maithili speaker** available for project development, with a potential second native speaker available later for cross-validation on a shared subset.
- One annotator's judgments constitute an **internal empirical audit and calibration baseline**, not the official two-or-more-listener organizer panel.
- **Configurable & Extensible Annotator Identities:** Annotators are not hardcoded or restricted to fixed IDs (e.g. `NS_01`, `NS_02`). The identity system must be fully configurable and extensible in the database to onboard additional native annotators smoothly without schema modifications.
- **Privacy Protection:** Private annotator details (real names, contact information, personal demographic records) must **never** be exposed to other annotators or displayed in annotator-facing UI views.
- The annotator must **never** be tasked with reviewing all 10,031 baseline clips.

### Structured Review Phases & Pilot Terminology
All annotation work is divided into structured phases:
- **Phase 1: Pilot Study (20–30 clips):** An initial exercise specifically for **interface usability, active annotation-time measurement, and qualitative workload observations**. It must **not** be claimed to establish a statistically reliable annotator fatigue rate or definitive population parameters.
- **Phase 2: Stratified Baseline Audit (~200 clips):** To establish internal precision baselines using statistically valid sampling.
- **Phase 3: Targeted Diagnostic Calibration (~100 edge-case clips):** Kept strictly isolated from representative random samples.

---

## 2. Sampling Discipline & Population Estimation

To maintain statistical validity across all internal reports:
1. **Simple Random Representative Sampling:** Every clip in the pool has an equal probability of selection. Unweighted sample mean directly estimates population precision.
2. **Stratified Representative Sampling with Statistical Weighting:** Clips sampled across strata (e.g. duration bins, source districts). If sampling fractions differ across strata, **population precision MUST be computed using sampling weights (Horvitz-Thompson / inverse probability weighting)**:
   $$\hat{P}_{\text{stratified}} = \frac{\sum_{h} N_h \cdot \hat{p}_h}{N}$$
   **Crucial Rule:** Never calculate an unweighted sample average from a deliberately disproportionate stratified sample and present it as population precision.
3. **Targeted Diagnostic Sampling:** Clips selected intentionally because of model disagreement, borderline clipping, high Hindi marker hits, or acoustic anomalies. Targeted samples are strictly diagnostic and must **never** be pooled directly into population precision estimates.
4. **Sample Sizes Unlocked:** Final sample sizes and sample allocations are not permanently locked; they will be finalized based on the empirical time-per-clip measured in the initial pilot.

---

## 3. Complete Annotation Data Schema

The Streamlit Annotation Lab presents each clip to the native speaker with a fully randomized, obfuscated identifier (`blind_clip_token`). The annotator independently evaluates each clip across three primary criteria and associated diagnostic dimensions.

### Data Dictionary

| Field Name | Type | Options / Format | Mandatory? | Description |
| :--- | :--- | :--- | :--- | :--- |
| `annotator_id` | string | Configurable identifier (e.g. `NS_MITHILA_01`) | Yes | Unique identifier of the native speaker. |
| `pair_id` | string | Canonical string (e.g. `IISc_...`) | System | Canonical pair ID (hidden in UI; stored in backend database). |
| `blind_clip_token` | string | e.g. `CLIP_00481` | System | Obfuscated session token presented in the UI to ensure blinding. |
| `timestamp` | string | ISO 8601 UTC timestamp | System | Time when annotation was submitted. |
| `review_duration_sec` | float | $\ge 0.0$ | System | Total active playback and review time spent on this clip. |
| `is_revision` | boolean | `True` / `False` | System | `False` on first submission; `True` if reviewer revises a past judgment. |
| `previous_annotation_id`| string | UUID or null | System | Reference to prior submission if this record is a revision. |
| `confidence_score` | integer | `1` to `5` | Yes | **Confidence in the annotation judgment** (1 = very uncertain of decision, 5 = completely certain of decision). |
| **A. `transcript_correctness`** | enum | `Correct`, `Incorrect`, `Uncertain` | Yes | Verbatim accuracy of the transcript relative to audio. |
| **B. `error_categories`** | multi-select | List of error tags (see below) | Conditional | Required if `transcript_correctness` is `Incorrect` or `Uncertain`. |
| **C. `audio_quality`** | enum | `Clean and intelligible`, `Not clean or unintelligible`, `Uncertain` | Yes | Acoustic clarity, background noise, clipping, and intelligibility. |
| **D. `language_identification`** | enum | `Maithili`, `Hindi`, `Mixed Maithili-Hindi`, `Other`, `Uncertain` | Yes | Linguistic classification of the spoken utterance. |
| `dialectal_variation` | boolean | `True` / `False` | Yes | Checkbox indicating whether speech exhibits regional/dialectal forms. |
| `orthography_issue` | boolean | `True` / `False` | Yes | Checkbox indicating ambiguous spelling requiring orthography guide review. |
| `requires_second_review` | boolean | `True` / `False` | Yes | Flag requesting independent inspection by a second native speaker/linguist. |
| `notes` | string | Free text | Optional | Observations, transcription corrections, or dialectal context. |
| **`overall_correctness`** | enum | `CORRECT`, `INCORRECT`, `MIXED_LANGUAGE`, `UNCERTAIN` | Derived | System-derived pair-level status based on strict precedence logic. |

---

## 4. Primary Evaluation Criteria & Label Definitions

### Criterion A: Transcript Correctness
Does the presented text exactly match the spoken words?

- **`Correct`**: Every spoken word is accurately represented in the transcript verbatim. Documented spelling variants representing the same spoken word are accepted.
- **`Incorrect`**: The transcript diverges from the spoken audio (missing words, extra words, word substitutions, severe spelling distortions, or truncated sentences).
- **`Uncertain`**: The audio is muffled, whispered, spoken too rapidly, or phonetically ambiguous such that verbatim accuracy cannot be established with confidence.

### Criterion B: Transcript Error Categories (Multi-Select)
Active whenever `transcript_correctness` is marked `Incorrect` or `Uncertain`. Annotators can select multiple categories:
1. **`Missing words` (Deletion):** Spoken words or syllables heard in the audio are absent from the text.
2. **`Extra words` (Insertion / Hallucination):** The text contains words or phrases never articulated by the speaker.
3. **`Substituted words` (Substitution):** The speaker said one word, but a different word is written.
4. **`Word segmentation` (Boundary Error):** Valid words are merged together incorrectly or split into nonsensical fragments.
5. **`Orthography/spelling` (Spelling Error):** The text uses a misspelled form that violates accepted orthography rather than representing a legitimate dialectal pronunciation.
6. **`Other`:** Distorting punctuation or unclassifiable transcription errors.

### Criterion C: Audio Quality
Is the audio recording acoustically suitable for training a high-quality Text-to-Speech model?

- **`Clean and intelligible`**: 
  - Clear human speech with high intelligibility.
  - Free from disruptive environmental noise (traffic horns, machinery, loud wind, music).
  - No digital clipping, harsh distortion, or heavy reverberation.
  - Only one speaker audible throughout the entire clip.
- **`Not clean or unintelligible`**: 
  - Severe background noise that obscures speech.
  - Digital clipping, distortion, or electrical hum/buzz that degrades acoustic quality.
  - Multiple simultaneous speakers (crosstalk or background chatter).
  - **Actual speech truncation:** The speaker was visibly cut off mid-word or mid-sentence before completing their thought.
- **`Uncertain`**: 
  - Borderline acoustic clarity where mild background noise or room reverberation is present, but intelligibility is partially maintained.

> **Important Audio-Quality Guidance on Truncation:**  
> Distinguish actual speech truncation (where a speaker is cut off mid-syllable or mid-sentence) from a recording that simply ends promptly after a natural, complete utterance. **Do NOT automatically reject a clip merely because its waveform ends abruptly** if the spoken thought and final syllable are fully articulated and intelligible.

### Criterion D: Language Identification
What language is spoken in the audio?

- **`Maithili`**: The utterance is unambiguously Maithili (phonology, core vocabulary, or characteristic grammatical markers e.g. auxiliaries `अछि`, `छल`, `गेल`; pronouns `हम`, `तोहर`, `अपने`; verb inflections `-लक`, `-लनि`, `-हुँ`).
- **`Hindi`**: The utterance is standard or colloquial Hindi (Hindi grammar, auxiliaries `है`, `था`, `गया`, and pronouns `मैं`, `तू`, `आप`).
- **`Mixed Maithili-Hindi`**: Code-mixed or code-switched speech containing both Maithili and Hindi elements (e.g. Hindi verb stems with Maithili inflections, or Hindi clauses mixed with Maithili clauses).
- **`Other`**: Speech in another regional language (Bhojpuri, Magahi, Bengali, English) or non-speech vocalizations.
- **`Uncertain`**: Utterance is too short (1–2 shared cognates like `हाँ`, `ठीक`) or phonetically ambiguous to determine language identity reliably.

---

## 5. Confidence Definition

**`confidence_score` (1 to 5) measures the annotator's confidence in their own annotation judgment, NOT confidence that the pair is high quality or correct.**

- **Rating 5 (Completely Certain):** The annotator is 100% certain of their labels. 
  *Example:* The annotator marks `Uncertain` for a clip because the speaker is whispering behind a loud generator, and gives a confidence of `5` because they are completely certain that this clip cannot be reliably judged.
- **Rating 1 (Very Uncertain):** The annotator is unsure whether their choice between `Maithili` and `Mixed` or `Correct` and `Incorrect` is right.

---

## 6. Overall Pair Correctness: Exact Precedence Logic

Overall pair correctness is **automatically derived** by a deterministic Python function and can never be manually edited.

### Exact Precedence Order:
1. **`INCORRECT`** if any primary criterion explicitly fails, **except** for the special case where the only failure is mixed language.
   - An explicit failure occurs if:
     - `transcript_correctness == Incorrect`, OR
     - `audio_quality == Not clean or unintelligible`, OR
     - `language_identification in ['Hindi', 'Other']`.
2. **`MIXED_LANGUAGE`** if and only if:
   - `transcript_correctness == Correct` AND
   - `audio_quality == Clean and intelligible` AND
   - `language_identification == Mixed Maithili-Hindi`.
   *(If transcript is Incorrect or audio is Poor, rule 1 applies and result is `INCORRECT`).*
3. **`UNCERTAIN`** if no criterion explicitly fails and at least one criterion is `Uncertain`.
   - Examples: `(Correct, Uncertain, Maithili)`, `(Uncertain, Clean, Maithili)`.
4. **`CORRECT`** if all three primary criteria pass exactly:
   - `transcript_correctness == Correct` AND
   - `audio_quality == Clean and intelligible` AND
   - `language_identification == Maithili`.

### Deterministic Truth Table Examples:

| Transcript | Audio Quality | Language ID | Derived Result | Rule Applied |
| :--- | :--- | :--- | :--- | :--- |
| `Correct` | `Clean and intelligible` | `Maithili` | **`CORRECT`** | Rule 4: All pass |
| `Correct` | `Clean and intelligible` | `Mixed Maithili-Hindi` | **`MIXED_LANGUAGE`** | Rule 2: Clean/Correct but Mixed |
| `Incorrect` | `Clean and intelligible` | `Mixed Maithili-Hindi` | **`INCORRECT`** | Rule 1: Transcript failed |
| `Correct` | `Not clean or unintelligible` | `Mixed Maithili-Hindi` | **`INCORRECT`** | Rule 1: Audio failed |
| `Uncertain` | `Clean and intelligible` | `Hindi` | **`INCORRECT`** | Rule 1: Language explicitly Hindi |
| `Correct` | `Clean and intelligible` | `Hindi` | **`INCORRECT`** | Rule 1: Language explicitly Hindi |
| `Correct` | `Uncertain` | `Maithili` | **`UNCERTAIN`** | Rule 3: Audio uncertain, none failed |
| `Uncertain` | `Clean and intelligible` | `Maithili` | **`UNCERTAIN`** | Rule 3: Text uncertain, none failed |
| `Uncertain` | `Uncertain` | `Maithili` | **`UNCERTAIN`** | Rule 3: Text/Audio uncertain |
| `Uncertain` | `Clean and intelligible` | `Mixed Maithili-Hindi` | **`INCORRECT`** | Rule 1: Language is Mixed (non-passing) and not Rule 2 |

### Uncertainty Governance in Reporting (Zero Silent Conversion)
- **Do not silently convert `Uncertain` into `Incorrect` or `Correct`.**
- Reports must display three bounded precision metrics:
  $$\text{Precision}_{\text{pessimistic}} = \frac{N_{\text{CORRECT}}}{N_{\text{Total}}} \quad (\text{treats Uncertain as failure})$$
  $$\text{Precision}_{\text{optimistic}} = \frac{N_{\text{CORRECT}} + N_{\text{UNCERTAIN}}}{N_{\text{Total}}} \quad (\text{treats Uncertain as passing})$$
  $$\text{Precision}_{\text{resolved}} = \frac{N_{\text{CORRECT}}}{N_{\text{CORRECT}} + N_{\text{INCORRECT}} + N_{\text{MIXED\_LANGUAGE}}} \quad (\text{resolved pairs only})$$
  $$\text{Uncertainty Rate} = \frac{N_{\text{UNCERTAIN}}}{N_{\text{Total}}} \times 100\%$$

---

## 7. Native Speaker Instructions

Displayed prominently in the Annotation Lab UI:

> ### 🎧 Instructions for Native Speaker Reviewer
> 1. **Listen First:** Listen to the complete audio clip before reading the transcript or selecting any options.
> 2. **Replay Freely:** Replay the audio as often as needed. Use playback speed controls (`0.8x`) if speech is rapid.
> 3. **Word-for-Word Accuracy:** Compare spoken words against the text. If words are missing, added, or substituted, select **Incorrect** and check matching error categories.
> 4. **Preserve Dialectal Variation:** Do NOT mark a word as incorrect simply because it reflects a genuine regional dialect (e.g. Thethi, Central Madhubani, Supaul, Angika border) rather than standard textbook spelling. Check the **Dialectal variation** box.
> 5. **Distinguish Maithili from Hindi:** Pay close attention to verb inflections (`अछि`, `गेल`, `भेल`), pronouns (`हम`, `तोहर`), and case markers.
> 6. **Do Not Guess:** If audio is too faint, noisy, fast, or ambiguous, select **Uncertain** and flag **Requires second review**.
> 7. **Rate Confidence:** Rate your confidence in your judgment (1 = unsure of judgment, 5 = fully confident).
> 8. **Submit:** Click submit to record your annotation and proceed to the next clip.
