# Part 2, midterm phase 2: language-neutral speaker embedding

**Report:** [`report/main.pdf`](report/main.pdf) is the Part 2 section for the team report: no title block, about 1.5 pages of content plus 8 references, 2 pages in total, covering every mid-term rubric item. The section source is `report/part2.tex`. A longer 4-page version with more detail is in `report_full_4p/`.

## What changed since phase 1, and why

| Change | Why |
|---|---|
| **Added a harder public dev set: FLEURS** (`google/fleurs`, CC-BY-4.0) | Phase 1's 3 speakers were all male and already at the ceiling, so systems could not be ranked. FLEURS is real read speech, is not gated, and covers hi, ta and en with gender labels. We use 12 speakers (6 female, 6 male; 4 per enrollment language, 21-25 s enrollments), each cloned into 10 parallel sentences in the other two languages: 240 items. IndicVoices-R is better but needs an HF token; it is planned for the next iteration. |
| **Route 1, Architecture: language-neutral speaker embedding (INLP)** | Phase 1 showed the trade-off sits in maya2-native's ECAPA speaker memory. A linear probe predicts the enrollment *language* from that embedding with 99.5% accuracy. INLP (Ravfogel et al. 2020) removes the 6 of 192 directions that predict language (held-out language-ID accuracy falls to 42.5%, chance 39%; gender stays 100%). We feed the projected vector to maya2-native as speaker memory. The weights are unchanged; it is a new speaker conditioning. |
| **Route 2, Post-processing: best-of-4 selection** | Sampling varies between seeds. We keep the sample with the highest `ECAPA cosine - MMS CER`. The judges are independent of the official WavLM and Whisper scorers. |
| **Current system = INLP-3 + best-of-4** | Both routes combined. |
| **Added an independent ECAPA similarity check; Whisper "ur" counted as "hi"** | So a gain cannot come only from the official scorer, and Hindi is not miscounted as the wrong language. |

The projection is learned on FLEURS **dev**; evaluation uses FLEURS **test** and our own speakers, so no speaker is shared.
The number of directions removed (K=3 iterations) was fixed by a rule set before synthesis: the fewest iterations that bring
language-ID accuracy within 5 points of chance.

## Early results (CER = Whisper-large-v3, Sim. = WavLM-SV; average over hi/ta/en)

| System | FLEURS Sim. | FLEURS CER | FLEURS wrong-language | Own Sim. | Own CER |
|---|---|---|---|---|---|
| Baseline (maya2-native clone) | 0.915 | 0.119 | 38/240 | 0.973 | 0.022 |
| INLP-3 only | 0.882 | 0.073 | 8/240 | 0.973 | 0.020 |
| **Current (INLP-3 + best-of-4)** | 0.888 | **0.059** (-50%) | **5/240** (-87%) | 0.972 | **0.018** |
| ICL-only (no speaker memory) | 0.842 | 0.047 | 2/240 | 0.960 | 0.022 |

The current system halves CER on the harder set. It removes every wrong-language output from English-enrolled
speakers (29 -> 0) and closes the female-voice gap (CER 0.169 -> 0.060). It costs 0.027 WavLM similarity, while
ECAPA similarity is unchanged (p=0.87). On our own speakers it is not worse on similarity and lowers CER
(Hindi 0.038 -> 0.026, p=0.002).

Remaining failures:
- the identity cost;
- Hindi -> English drift, which comes from the audio prompt;
- Hindi aspiration, which selection made worse.

The plan is in the report.

## Files

| File | Role |
|---|---|
| `run_phase2.sh` | the whole pipeline: `bash run_phase2.sh <fleurs> <own wav> <transcripts.csv> <work dir>` |
| `build_dev.py` | dev manifest (FLEURS test + own 60 items) |
| `inlp.py` | ECAPA language probe and INLP projection (`inlp.npz`, `inlp_stats.json`) |
| `synth2.py` | maya2-native synthesis for all systems (same seeds and prompts) |
| `rerank2.py` | best-of-4 selection |
| `eval2.py` | official measures, ECAPA, language ID, accent errors, bootstrap tests |
| `categories.py` | error categories and `results_part2.csv` (rows for the team results.csv) |
| `results/` | `summary.csv`, `per_item.csv`, `error_categories.csv`, `accent_errors.csv`, `inlp_stats.json`, `results_part2.csv`, `dev_manifest.csv`, `prompts.json` |

Compute: under 0.5 GPU-hours on one RTX 5090 (3,300 synthesised clips plus scoring). All data is real recorded speech;
no generated data is used as training or test data.
