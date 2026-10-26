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
