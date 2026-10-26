# Automatic evaluator for Indian TTS

## Naturalness

Baselines: UTMOSv2, UTMOS
Languages: Hindi, Tamil
Dev data: MANGO

### Baseline results (MANGO MUSHRA, split by text 70/15/15, seed 42)

Code: `naturalness/run_baseline.py`. Human target = mean MUSHRA score per clip (0-100).

Two subsets: **all** = all 5 systems (FS2, VITS, ST2, ANC anchor, REF human); **TTS** = FS2/VITS/ST2 only (closest to the competition test sets, no MUSHRA anchor). Dev/test = 15 texts each (75 clips all, 45 clips TTS), so expect about ±0.1 noise.

| Model | Lang | SRCC all (dev / test) | Pairwise all (dev / test) | SRCC TTS (dev / test) | Pairwise TTS (dev / test) |
|---|---|---|---|---|---|
| UTMOSv2 | Hindi | -0.240 / -0.261 | 0.433 / 0.400 | 0.165 / 0.092 | 0.622 / 0.556 |
| UTMOSv2 | Tamil | 0.455 / 0.364 | 0.720 / 0.627 | 0.411 / 0.331 | 0.800 / 0.556 |
| **UTMOS** | Hindi | 0.142 / 0.106 | 0.533 / 0.533 | **0.441 / 0.509** | 0.644 / 0.733 |
| **UTMOS** | Tamil | **0.596 / 0.638** | 0.760 / 0.753 | **0.501 / 0.523** | 0.822 / 0.667 |
| IndicMOS | Hindi | -0.106 / -0.035 | 0.427 / 0.480 | -0.121 / 0.129 | 0.400 / 0.467 |
| IndicMOS | Tamil | -0.067 / 0.056 | 0.480 / 0.560 | -0.024 / 0.222 | 0.711 / 0.689 |

**Baseline to beat: UTMOS.** Hindi's low "all" score comes from REF and ANC: listeners rate both above the TTS systems, but UTMOS doesn't.

Note: Hindi listeners rated the ANC anchor 70.8/100, above all three TTS systems; the Tamil anchor got 20.1.

IndicMOS (SYSPIN/IndicMOS, base checkpoint = frozen IndicWav2Vec + linear head) is ~0 on both languages; the Hindi lang-ID variant is also ~0 (dev -0.06, test 0.09).

## Speaker similarity

Task input: `audio_path` and `reference_audio_path`. Scoring: Spearman against the listeners' mean 1–5 rating, plus pairwise accuracy on clips with the same text and the same reference (Rime.pdf p.18–20).

### Dev data
No public Hindi or Tamil speaker-similarity ratings exist. MANGO has naturalness only, and LIMMITS'24 published system-level SMOS but no per-clip ratings. So the dev data comes in three tiers:

1. **Indian, human-rated (main dev set):**
   - **Now:** a small in-house SMOS test. Pick about 10 speakers per language from IndicVoices-R or IndicTTS. Clone them with 3–4 public systems (e.g. IndicF5, XTTS-v2 for Hindi, our Part 2 system). Add a real recording of the same speaker (different sentence) and a different speaker as references. Two or more native team members rate each clip 1–5 against its reference. This is the same format as the competition.
   - **After mid-term:** the organizers' two-listener ratings of our own contributed test set (p.19). This is the best dev set, because it is exactly the competition format.
2. **Indian, no labels (sanity checks, available now):** on IndicVoices-R Hindi and Tamil, check that the score orders same speaker > cloned > different speaker of the same gender > different gender, and report EER on same/different-speaker trials.
3. **Public, human-rated, not Indian (for choosing a model and later training):**
   - **VoxSim:** VoxCeleb1 pairs, 70k ratings, CC-BY. Needs VoxCeleb1 audio.
   - **CodecMOS-Accent:** the VoiceMOS 2026 Track 3 data. Speaker-similarity MOS for TTS output against a reference, accented English. Release availability still needs checking.

Split: group by **target speaker**, not by text, so that a later trained model is never tested on speakers it was trained on.

### Baseline: cosine similarity between speaker embeddings of the clip and the reference
| Model | Why |
|---|---|
| `microsoft/wavlm-base-plus-sv` | The organizers use it to score Part 2 speaker similarity (p.13), so it is the natural "existing public evaluator" |
| `speechbrain/spkrec-ecapa-voxceleb` | The official zero-shot baseline in VoiceMOS 2026 Track 3 (B03-1) |
| WavLM-large SV (Seed-TTS-eval SIM), optional | The standard SIM metric in TTS papers |

The baseline is whichever scores best on the Tier 1 dev set, approved by a judge on Discord. The models that are likely to beat it: fine-tune the embedding model or add a small head on top, warm-started on VoxSim and then CodecMOS-Accent. This is what the top VoiceMOS 2026 Track 3 team did.

### Code
`Part4/speaker_similarity/`, mirroring `naturalness/`:
- `scorers.py` with `.score(clips, refs)`.
- `data.py` for the dev manifests (`clip_path, ref_path, system, text_id, speaker, human`).
- `run_baseline.py`.
- `metrics.py` moves to `Part4/common/` and is shared. Its pairwise grouping becomes (text_id, ref).

### Tier-2 sanity results (no human labels; `speaker_similarity/run_sanity.py`)
Trials = (clip, real reference of a different sentence). AUC = P(score of first type > second type).
MANGO: 2 speakers per language, real recordings + speaker-specific TTS (FS2/VITS/ST2) + XTTS zero-shot cloning (Hindi only).
IndicVoices-R: 20 speakers per language (11 female, 9 male), 5 real utterances each.

| | WavLM-SV Hi | WavLM-SV Ta | ECAPA Hi | ECAPA Ta |
|---|---|---|---|---|
| IV-R: mean same / diff-same-gender / diff-gender | 0.96 / 0.85 / 0.63 | 0.96 / 0.86 / 0.67 | 0.66 / 0.23 / 0.12 | 0.74 / 0.33 / 0.23 |
| IV-R: AUC same > diff-same-gender | 0.93 | 0.96 | **0.97** | **0.99** |
| IV-R: EER | 8.7% | 6.2% | **7.0%** | **3.5%** |
| MANGO: AUC real > cloned | 0.56 | 0.58 | **0.69** | **0.64** |
| MANGO: mean XTTS vs speaker-trained TTS | 0.96 vs 0.97 | – | 0.68 vs 0.75–0.78 | – |

- Both models pass the basic ordering: same speaker > different speaker of the same gender > different gender.
- WavLM-SV squeezes everything into 0.85–0.97, so it barely separates cloned speech from real speech (AUC about 0.57). Separating clips at that top end is exactly what ranking TTS systems needs.
- ECAPA spreads scores wider, separates speakers of the same gender better, and ranks XTTS zero-shot cloning below the speaker-trained models, as expected. It is the likely stronger baseline. Confirm on the Tier 1 human ratings before choosing.

## Pronunciation

Task: a 1–5 rating of "how close the clip is to a native speaker". The evaluator gets the `text` the clip was meant to say. Scoring is the same as naturalness: Spearman plus pairwise accuracy (Rime.pdf p.13, 18–20).

### Dev data
No public pronunciation ratings exist for Hindi or Tamil speech. VoisTUTOR, L2-ARCTIC and speechocean762 are all English learner speech.
1. **Human-rated (main):** add a 1–5 pronunciation rating to the in-house listening test planned for speaker similarity, using the same clips and raters. After mid-term, use the organizers' ratings of our contributed set.
2. **Controlled mispronunciations (no listeners needed, build now):** take 100 sentences per language. Inject 0, 1, 2 or 3 known errors into the TTS *input text*, one contrast per error:
   - Hindi: aspiration (प→फ), retroflex/dental (ट↔त), gemination (त्त→त), vowel length (ी→ि), nasalisation (ँ removed).
   - Tamil: ள/ல, ண/ன, ற/ர, ழ, gemination (ட்ட→ட), vowel length (ா→ ).

   Synthesize each version with 2–3 public TTS systems (IndicF5, Indic Parler-TTS, our Part 2 system), and include real recordings from IndicVoices-R as the native top end. The label is the number of injected errors; a good score falls as errors rise. Metrics: Spearman against −#errors, and pairwise accuracy within the same sentence and system. A native speaker should spot-check about 20 clips per language, because TTS may smooth some errors away.

### Baseline: ASR proxy, score = 1 − CER(ASR transcript, text)
| Model | Notes |
|---|---|
| `openai/whisper-large-v3` | Organizers use it for Part 2 intelligibility. Hindi and Tamil are supported. |
| `ai4bharat/indic-conformer-600m-multilingual` | Gated on HF, our token works. Hybrid CTC/RNNT. Likely stronger on Hindi/Tamil. |

Text is normalised before CER: Unicode NFC, punctuation removed, nukta handled consistently. The baseline is the stronger of the two on dev.

### Tier-2 dev set as built (`pronunciation/data.py`, `synth.py`)
- **Sentences:** 100 per language from IndicVoices-R (first 3 shards, test first): 2–12 s, IV-R CER ≤ 0.1, 5–25 words, all words in native script, at most 3 per speaker (48 Hindi and 60 Tamil speakers). The intended `text` is IV-R `verbatim`, i.e. what the speaker actually said, so the real recording (`REF`) is a true 0-error rendition. Tamil `text` is a formal rewrite of colloquial speech, so it would not work for this.
- **Errors:** 3 nested edits per sentence (the 2-error text is the 1-error text plus one edit), each in a different word with a different contrast where possible, balanced across the set. Hindi: aspiration/retroflex/vowel length/nasal 68 each, gemination 29. Tamil: 55 each, ழ 25. Rules in `perturb.py`. A letter that is part of a geminate or carries a nukta is never changed by itself.
- **Frozen files:** `texts/{hindi,tamil}.csv` (400 rows each: intended text, TTS input, edits, 50/50 dev/test split by sentence). Audio goes in `data/` (gitignored).
- **Systems so far:** REF (100 per language) and MMS-TTS (`facebook/mms-tts-{hin,tam}`, VITS on raw characters, so spelling errors reach the audio): 400 per language. **Total: 500 clips per language.**
- **Native spot-check:** `texts/spotcheck_{hindi,tamil}.csv`, 20 one-error clips per language spread over contrasts. Fill in `audible` = y/n/unsure.

### Baseline results (`pronunciation/run_baseline.py`)
Score = 1 + 4·max(0, 1 − CER). spearman = Spearman(score, −#errors); _tts excludes REF. Pairwise = same sentence and system, different #errors (a tie counts as wrong). detect = share of 1-error clips scored strictly below their clean clip. Per contrast that is only about 17–20 clips across all splits, so it is noisy.

| Model | Lang | Spearman all (dev / test) | Spearman TTS (dev / test) | Pairwise (dev / test) |
|---|---|---|---|---|
| **Whisper-large-v3** | Hindi | **0.297 / 0.110** | **0.314 / 0.120** | **0.647 / 0.533** |
| Whisper-large-v3 | Tamil | -0.166 / -0.114 | 0.075 / 0.144 | 0.553 / 0.527 |
| MMS-1b-all (CTC, no LM) | Hindi | 0.174 / 0.083 | 0.218 / 0.147 | 0.587 / 0.590 |
| MMS-1b-all (CTC, no LM) | Tamil | -0.177 / -0.109 | 0.080 / 0.151 | 0.507 / 0.607 |

detect, all splits (Whisper / MMS):
- Hindi: aspiration .58/.50, retroflex .36/.36, gemination .70/.82, vowel length .54/.54, nasal .35/.59.
- Tamil: ள/ல .39/.50, ண/ன .42/.63, ற/ர .40/.50, ழ .52/.44, gemination .71/.82, vowel length .55/.55.

**Provisional baseline: Whisper-large-v3 CER.** It is clearly ahead on Hindi, and on Tamil both ASRs are near chance. IndicConformer is not run yet (see below).

What the numbers show:
- **CER barely sees one-word errors.** Mean score drops only 4.53 → 4.37 (Hindi) and 4.41 → 4.32 (Tamil) from 0 to 3 errors. With Whisper, a 1-error clip scores *above* its clean version in 31% (Hindi) and 40% (Tamil) of sentences. Two causes: noise elsewhere in the sentence (VITS draws new noise whenever the input changes, and the ASR's errors elsewhere vary) outweighs a one-character change, and the LM fix-up (e.g. अछी → अच्छी, झो → जो).
- **Real Tamil speech scores lowest of all** (REF 3.81 vs clean TTS 4.41), which is why Spearman over all clips is negative for Tamil. Colloquial pronunciation and spelling (`verbatim`) and real-room audio both raise CER. A CER metric would rank a native speaker below TTS, the opposite of the criterion.
- Gemination is the easiest contrast to detect. Retroflex/dental, Hindi nasals and ள/ல are the hardest.
- So the methods to beat it should be local and alignment-based, not whole-sentence CER: CTC GOP over `text`, scoring only phones, and comparing within the sentence.

### Blocked / to do
- **Gated repos:** the HF account `Vedant-acharya` (the token in Kaggle secrets) has **not** been granted `ai4bharat/indic-conformer-600m-multilingual`, `ai4bharat/IndicF5` or `ai4bharat/indic-parler-tts` (GatedRepoError). Accept the gates, then run `python run_baseline.py --model indicconformer_cer` (wrapper in `common/asr.py`, untested until then).
- **Second and third TTS systems:** Indic-TTS (AI4Bharat FastPitch + HiFi-GAN, male/female) checkpoints are downloaded to `/root/.cache/indic_tts/{hi,ta}` and `coqui-tts` is installed. To run: `python synth.py --system indic_tts`. IndicF5 and Indic Parler-TTS need the gates above. Parler also needs a separate env pinned to transformers 4.46.
- Rerun `run_baseline.py` after each new system. Transcripts are cached per clip, so only new clips get transcribed.

Known weakness to beat: the ASR's language model fixes up near-miss words, so a subtle contrast error (पल/फल) often still gets the right transcript. Ways to improve:
- CTC goodness-of-pronunciation (GOP): forced-align `text` with the IndicConformer CTC head and score each phone's logit or posterior. See papers/logit-based-gop.pdf; max-logit GOP agrees best with humans.
- A phone recogniser, `facebook/wav2vec2-xlsr-53-espeak-cv-ft`, compared against espeak-ng Hindi/Tamil G2P, gives a phone error rate. GOP also gives per-word or per-phone "explained scores", which are a listed extra.

## Minimal pairs

Task: the input has `target_word` and `contrast`. The output `predicted_word` is one of target, contrast or unclear. Scoring is accuracy on items where both listeners agree (p.19–20). The mid-term test set must contain **at least 20 minimal-pair items per language**.

### Dev data
No public Hindi or Tamil minimal-pair speech set exists, so we build one. It also forms the core of our mid-term submission.
1. **Pair list:** 60–100 pairs per language, balanced across contrast types, drafted by native team members.
   - Hindi: पल/फल, काना/खाना (aspiration); टाल/ताल (retroflex/dental); पता/पत्ता (gemination); दिन/दीन (vowel length); सास/साँस (nasal).
   - Tamil: வாள்/வால் (ள/ல), பட்டம்/படம் (gemination), கல்/கால் (vowel length), plus ண/ன, ற/ர and ழ pairs.

   Each word goes in a neutral carrier sentence, so the clip is a sentence and the item names the word.
2. **Clips with known labels:**
   - (a) Real speech: native team members record both words. These need written consent (p.13).
   - (b) TTS clips of both words from 3+ systems.
   - (c) Error clips: synthesize the *contrast* sentence but label it with the target pair. These test whether the classifier catches a wrong word.
3. **Labels:** two team listeners independently mark target, contrast or unclear, the same protocol the organizers use. Accuracy is computed only on items where they agree.
4. **Free bonus set:** search IndicVoices-R transcripts for words from our pair list, which gives real speech of each word with its transcript as the label. That gives a larger set with automatic labels for tuning the "unclear" threshold.

### Baseline: Whisper-large-v3 transcription plus string match
This is the method suggested in the task notes. Transcribe the clip, then find the transcript token with the smallest normalised edit distance to target and to contrast. Pick whichever word is closer. Output unclear if they tie or neither is within a set distance.

Stronger method of our own: constrained scoring. Compute the CTC log-likelihood of the full `text` with the target word versus the contrast word (IndicConformer CTC head, or MMS). Pick the higher one, and output unclear when |Δ| < τ, with τ tuned on dev. This needs no language model, so it avoids the fix-up problem above.

### Code
- `Part4/pronunciation/`: `perturb.py` (contrast rules per language), `data.py` (sentence selection, frozen texts, manifest, spot-check sheet), `synth.py` (TTS), `scorers.py` (whisper_cer, indicconformer_cer, mms_cer), `run_baseline.py`. Shared: `Part4/common/` (`text.py` normalise + CER, `asr.py` ASR wrappers, `hf.py` token).
- `Part4/minimal_pair/`: `pairs_{hi,ta}.csv`, `classifiers.py` (whisper_match, ctc_contrast), `run_baseline.py`.
- Text normalisation and the ASR wrappers are shared between the two in `Part4/common/`.
