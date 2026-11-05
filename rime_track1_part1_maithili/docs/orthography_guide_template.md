# Maithili Orthography Guide & Standardization Template
## Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)

> **Document Status:** `WORKING TEMPLATE — ALL ENTRIES PENDING NATIVE SPEAKER REVIEW`  
> **Authority:** The official Rime Lab Doubt Clearing Session permits participating teams to establish and document a consistent orthographic convention. This template outlines proposed conventions for review and formal approval by our native Maithili speaker.  
> **Strict Guardrails:** No linguistic rule or variant equivalence is authoritative until explicitly reviewed and ratified by the native speaker. No automatic spelling normalization or single-marker language classification should be performed.

---

## 1. Executive Principles & Objectives

The goal of this orthography guide is to establish a rigorous, transparent, and linguistically sound standard for evaluating speech-transcript pairs in Maithili. 

For Text-to-Speech (TTS) curation, phonetic fidelity to spoken audio is paramount:
1. **Spoken Verbatim Fidelity:** The transcript must represent what the speaker *actually articulated*, not an idealized literary or classical Sanskritized form.
2. **Devanagari Script:** Standard modern Devanagari Unicode block (U+0900 to U+097F) is the target script.
3. **Dialectal Inclusivity:** Maithili exhibits substantial regional variation across Mithila (e.g., Central Madhubani/Darbhanga, Eastern Purnia/Katihar, Southern Samastipur/Begusarai, Thethi, and Angika border varieties). Genuine dialect vocabulary and grammatical endings must be **preserved**, not marked as spelling errors.
4. **No Arbitrary Equivalence:** Do not assume phonetically or grammatically distinct characters are automatically interchangeable.
5. **Native Speaker Sovereignty:** All rules, equivalences, and lexical entries remain pending until signed off by the native speaker in the Approval Table below.

---

## 2. Orthographic Categories & Proposed Rules (All Pending Review)

---

### Section 1: Nasalisation Conventions (Anusvara vs. Chandrabindu)
*Category Status: `PENDING NATIVE SPEAKER REVIEW`*

Maithili phonology distinguishes between true consonantal nasal codas (homorganic nasals) and vocalic nasalisation (nasal vowels):

#### A. Vocalic Nasalisation: Chandrabindu (`ँ`, Anunasika)
- **Usage:** Indicates that the preceding vowel is pronounced through both nose and mouth (nasalized vowel).
- **Proposed Occurrences:**
  - Instrumental/Ablative postposition: `सँ` (from / with).
  - Interrogative and locative adverbs: `कहाँ` (where), `जहाँ` (wherever), `तहाँ` (there), `यहाँ` (here).
  - Common nouns: `गाँव` (village), `हँसी` (laughter), `आँखि` (eye), `पाँखि` (wing/feather).
  - Honorific verb inflections: `छथिँ`, `करैत छीँ`.

#### B. True Nasal Consonant: Anusvara (`ं`)
- **Usage:** Represents a true consonantal nasal preceding an occlusive consonant (ङ, ञ, ण, न, म).
- **Proposed Occurrences:**
  - Velar: `अंग` (anga), `गंगा` (ganga).
  - Palatal: `चंचल` (chanchal).
  - Retroflex: `कंठ` (kantha).
  - Dental: `दन्त` / `दंत` (danta).
  - Labial: `सम्बन्ध` / `संबंध` (sambandha).

#### Proposed Evaluation Guidelines (Subject to Native Review):
- *Proposal 1.1:* In typographical environments where Devanagari vowel matras extend above the top line (shirorekha, e.g. `मेँ`, `सँ`), typographical limitations frequently force the use of Anusvara (`में`, `सं`). Accept `सं` for `सँ` and `में` for `मेँ` as **valid orthographic variants** when pronunciation is unchanged.
- *Proposal 1.2:* Replacing a true nasal consonant with vocalic nasalisation where it distorts the syllable structure (e.g., writing `अँग` for `अंग`) should be flagged as an orthography error.

---

### Section 2: Sibilants (श / ष / स)
*Category Status: `PENDING NATIVE SPEAKER REVIEW`*

- **Phonetic Reality:** Everyday spoken Maithili phonetically neutralizes all three Sanskrit sibilants (palatal [ɕ] / [ʃ], retroflex [ʂ], dental [s]) into the dental sibilant **[s]** (`स`).
- **Tatsama vs. Tadbhava/Deshaj:**
  - Tatsama words borrowed directly from Sanskrit retain historical spellings: `देश` (country), `विशेष` (special), `भाषा` (language), `शासन` (governance).
  - Tadbhava and indigenous words traditionally use dental: `सभ` (all), `सुनि` (hearing), `साँझ` (evening).

#### Proposed Evaluation Guidelines (Subject to Native Review):
- *Proposal 2.1:* If a speaker articulates dental [s], but the transcript uses the etymological Tatsama spelling (`देश` vs `देस`), accept both forms as valid orthographic variants, provided the audio clearly articulates the word. Do NOT fail a clip merely because the transcript writes `देश` when the speaker says [des].
- *Proposal 2.2:* Non-etymological substitutions where neither Sanskrit nor Maithili warrants it (e.g., writing `शभ` for `सभ`) should be flagged as orthography errors.

---

### Section 3: Flaps and Liquids (ड़ / ढ़ vs. र / ढ)
*Category Status: `PENDING NATIVE SPEAKER REVIEW`*

- **Phonetic Phenomenon:** In many Maithili regional varieties, the retroflex flap [ɽ] (`ड़`) and the alveolar liquid [r] (`र`) exhibit dialectal interchange, or intervocalic [ɽ] alternates with [r].
- **Examples:** `बड़का` $\leftrightarrow$ `बरका`, `पेड़` $\leftrightarrow$ `पेर`, `घोड़ा` $\leftrightarrow$ `घोरा`.

#### Proposed Evaluation Guidelines (Subject to Native Review):
- *Proposal 3.1:* The transcript should reflect the **actual sound articulated by the speaker**:
  - If the audio articulates the flap [ɽ], `ड़` is expected.
  - If the speaker articulates the tap [r], `र` is expected.
  - If audio and transcript differ, record whether native listeners consider this acceptable dialectal variation or a transcription defect.

---

### Section 4: Semi-Vowels vs. Full Vowels (य / ए, व / ओ / ब)
*Category Status: `PENDING NATIVE SPEAKER REVIEW`*

- **Verbal Inflections:** `गेलय` $\leftrightarrow$ `गेले`, `कयलक` $\leftrightarrow$ `कएलक` $\leftrightarrow$ `कैलक`, `भेल` $\leftrightarrow$ `भैल`.
- **Labial Alternation (व vs. ब):** Eastern Indo-Aryan historically merges Sanskrit [v]/[w] into bilabial [b] (`ब`): `विहार` $\rightarrow$ `बिहार`, `विद्या` $\rightarrow$ `बिद्या`.

#### Proposed Evaluation Guidelines (Subject to Native Review):
- *Proposal 4.1:* Both `कएलक` and `कयलक` are common in modern writing. Accept both if matching the spoken syllable.
- *Proposal 4.2:* When the speaker articulates [b], writing `ब` is preferred; writing `व` is accepted for formal loanwords.

---

### Section 5: Word Segmentation, Postpositions & Clitics
*Category Status: `PENDING NATIVE SPEAKER REVIEW`*

- **Postpositions:** `केँ` / `के`, `सँ` / `से`, `मे` / `पर`, `लेल` / `खातिर`.
  - *Proposal 5.1:* Separating postpositions (`राम के`, `घर मे`) is preferred in modern typesetting. Joined postpositions (`रामके`, `घरमे`) should be accepted during baseline evaluation without failing the clip for verbatim accuracy.
- **Emphatic Clitics (`-हि`, `-ओ`, `-ए`):** `हमहि`, `आबहि`, `अखने`.
  - *Proposal 5.2:* Attached writing is standard; detached forms (`हम हि`) should be accepted as minor typographical variants.
- **Conjunctive Participle (`कऽ` / `कय` / `के`):** `सुनि कऽ`, `देखि कऽ`.
  - *Proposal 5.3:* Separate writing is preferred (`सुनि कऽ`).

---

### Section 6: Hindi-Maithili Grammatical Boundaries
*Category Status: `CRITICAL — PENDING NATIVE SPEAKER REVIEW`*

Lexical overlap is extensive. Grammatical morphology (verb inflections, copulas, and pronouns) determines language identity. **Do not automatically classify language based on a single isolated word or marker.**

#### Diagnostic Morphology Reference:

| Grammatical Feature | Maithili Markers (Illustrative) | Hindi Markers (Illustrative) |
| :--- | :--- | :--- |
| **Present Copula / Auxiliary** | `अछि`, `छथि`, `छी`, `हए`, `हय`, `बाटे` | `है`, `हैं`, `हो`, `हूँ` |
| **Past Copula / Auxiliary** | `छल`, `छलाह`, `छलीह`, `रहय` | `था`, `थे`, `थी`, `थीं` |
| **1st Person Pronouns** | `हम`, `हमर`, `हमरा` | `मैं`, `मेरा`, `मुझे`, `मुझको` |
| **2nd Person Pronouns** | `तोहर`, `तोरा`, `अहाँ`, `अपने` | `तू`, `तेरा`, `तुम`, `तुम्हारा`, `आप` |
| **3rd Person Pronouns** | `ओ`, `हुनका`, `ओकरा`, `ई` | `वह`, `उसका`, `उनको`, `यह` |
| **Past Verb Inflection** | `-लक` (`गेलक`), `-लनि` (`गेलनि`), `-लहुँ` | `-या` (`गया`), `-ए` (`गए`), `-ई` (`गई`) |
| **Future Verb Inflection** | `-ब` (`करब`), `-तै` (`करतै`), `-तिन्ह` | `-एगा` (`करेगा`), `-एंगे` (`करेंगे`) |

---

## 3. Illustrative Working Vocabulary (Pending Native Speaker Review)

*Note: This table is an illustrative reference of observed words, NOT an authoritative or finalized lexicon.*

| Spoken Phonetics (Approx) | Proposed Devanagari | Proposed Variant(s) | Proposed Rejected Form(s) | Category | Current Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| /sə̃/ | `सँ` | `सं`, `से` (dialectal) | `स` | Postposition | `PENDING NATIVE SPEAKER REVIEW` |
| /kə̃/ | `केँ` | `के` | `कैं` | Postposition | `PENDING NATIVE SPEAKER REVIEW` |
| /ət͡ʃʰɪ/ | `अछि` | `अइछ`, `छै` | `है` (Hindi) | Auxiliary | `PENDING NATIVE SPEAKER REVIEW` |
| /t͡ʃʰəl/ | `छल` | `छेलिक`, `छलाह` | `था` (Hindi) | Auxiliary | `PENDING NATIVE SPEAKER REVIEW` |
| /bʱel/ | `भेल` | `भैल` (colloquial) | `हुआ` (Hindi) | Verb | `PENDING NATIVE SPEAKER REVIEW` |
| /ɡel/ | `गेल` | `गेलहुँ`, `गेलै` | `गया` (Hindi) | Verb | `PENDING NATIVE SPEAKER REVIEW` |
| /kəelək/ | `कएलक` | `कयलक`, `कैलक` | `किया` (Hindi) | Verb | `PENDING NATIVE SPEAKER REVIEW` |
| /səbʱ/ | `सभ` | `सभे` | `सब` (Hindi) | Quantifier | `PENDING NATIVE SPEAKER REVIEW` |
| /əɦãː/ | `अहाँ` | `अहाँक` | `आप` (Hindi) | Pronoun | `PENDING NATIVE SPEAKER REVIEW` |
| /toɦəɾ/ | `तोहर` | `तोहरा` | `तुम्हारा` (Hindi) | Pronoun | `PENDING NATIVE SPEAKER REVIEW` |
| /ɦəməɾ/ | `हमर` | `हमरा` | `मेरा` (Hindi) | Pronoun | `PENDING NATIVE SPEAKER REVIEW` |
| /baːɾ/ | `बड़का` | `बरका` (dialectal) | `बड़ा` | Adjective | `PENDING NATIVE SPEAKER REVIEW` |
| /ɡãːw/ | `गाँव` | `गाम` (standard) | `गाव` | Noun | `PENDING NATIVE SPEAKER REVIEW` |
| /d̪ekʰɪ kəʔ/ | `देखि कऽ` | `देखि कय`, `देखिकऽ` | `देख के` (Hindi) | Participle | `PENDING NATIVE SPEAKER REVIEW` |

---

## 4. Native Speaker Rule Ratification & Approval Table

The native speaker will inspect each rule and record their formal decision below:

| # | Topic | Proposed Rule | Decision (`APPROVED` / `MODIFIED` / `REJECTED` / `UNRESOLVED`) | Native-Speaker Notes & Conditions | Review Date |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Nasalisation | Typographical Anusvara (`में`, `सं`) accepted for Chandrabindu (`मेँ`, `सँ`) | `UNRESOLVED` | Awaiting review in pilot study | — |
| 2 | Sibilants | Tatsama `श`/`ष` accepted alongside phonetic dental `स` when audio articulates [s] | `UNRESOLVED` | Awaiting review in pilot study | — |
| 3 | Flaps/Liquids | Spoken [ɽ] vs [r] must match transcript; dialectal `बड़का`/`बरका` tolerated | `UNRESOLVED` | Awaiting review in pilot study | — |
| 4 | Verbal Glides | `कएलक` $\leftrightarrow$ `कयलक` $\leftrightarrow$ `कैलक` accepted if matching spoken syllable | `UNRESOLVED` | Awaiting review in pilot study | — |
| 5 | Postposition Joining | Detached writing (`राम के`) preferred; joined (`रामके`) accepted without penalty | `UNRESOLVED` | Awaiting review in pilot study | — |
| 6 | Emphatic Clitics | Attached `हमहि`, `आबहि` accepted alongside detached `हम हि` | `UNRESOLVED` | Awaiting review in pilot study | — |
| 7 | Conjunctive `कऽ` | Detached `देखि कऽ` preferred; `देखि कय` accepted | `UNRESOLVED` | Awaiting review in pilot study | — |
| 8 | Mixed Utterances | Utterances with Maithili grammar and English loan nouns classified as Maithili | `UNRESOLVED` | Awaiting review in pilot study | — |
| 9 | Boundary Hindi | Utterances mixing Hindi copula (`है`) with Maithili nouns classified as Mixed | `UNRESOLVED` | Awaiting review in pilot study | — |
