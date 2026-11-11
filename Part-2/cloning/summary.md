# Part 2 (My Voice, My Languages): mid-term summary

Dev data: our 3 speakers (A: Hindi enrollment, B: Tamil, C: English), 20 sentences each in their two other languages,
so 60 items in total and 20 per target language (hi, ta, en).
Measures (official, from the problem statement):
- Speaker similarity (Sim.): WavLM-base-plus-sv cosine between the enrollment clip and the output. Higher is better.
- Intelligibility (CER): Whisper-large-v3 character error rate against the sentence text. Lower is better.

The ceiling is the same measure computed on the speakers' real recordings. Values in brackets are 95% bootstrap
confidence intervals.

---

## 1. Baseline

**Model:** Maya3, `maya-research/maya2-native` (Hugging Face, Apache-2.0, 2026). It is a codec language model trained
on 11 Indic languages and English, and it is also the voice Part 3 uses.

**Setup (Maya3's documented zero-shot clone, nothing changed):**
- Mode `icl_spk`. The model gets two things:
  - an audio prompt: a 5-10 s window of the enrollment clip plus its transcript;
  - an ECAPA speaker embedding of the same window.
- Window: the first pause-bounded 5-10 s window of the enrollment clip.
- Prompt transcript: made by Whisper-large-v3, because at test time the system only gets audio.
- Default sampler and text normaliser, 1 sample per sentence, fixed seed per sentence.
- Compute: one RTX 5090. Synthesising all 480 clips took about 3 min, and the whole study used under 0.2 GPU-hours.

**Baseline results:**

| Target language | Sim. baseline | Sim. ceiling (real) | CER baseline | CER ceiling (real) |
|---|---|---|---|---|
| Hindi (hi) | 0.977 [0.974, 0.979] | 0.964 | 0.038 [0.029, 0.048] | 0.083 |
| Tamil (ta) | 0.976 [0.972, 0.981] | 0.974 | 0.021 [0.014, 0.030] | 0.026 |
| English (en) | 0.969 [0.963, 0.974] | 0.973 | 0.005 [0.000, 0.011] | 0.009 |
| **Average** | **0.974** [0.971, 0.976] | **0.970** | **0.021** [0.017, 0.026] | **0.039** |

Error categories for the baseline (60 outputs):
- wrong language: 0
- content failure (CER > 0.5): 0
- mispronunciation (CER 0.15-0.5): 0
- identity drop (Sim. more than 0.05 below the real recordings): 0
- accent errors:
  - Hindi aspirated words heard de-aspirated (घंटे *ghaṇṭe* -> गंटे *gaṇṭe*): 2/61
  - Tamil ழ (*zha*) heard as ல or ள: 0/11

**Takeaway:** on our 3 speakers the baseline already meets or beats the real-recording ceiling on both automatic
measures.

---

## 2. Changes made for the early results

The model weights are untouched. All changes are at inference time, and every system shares the checkpoint,
sampler, normaliser and seeds, so each one differs from the baseline in exactly one factor.

| System | What changed | Purpose |
|---|---|---|
| **ICL-only** | speaker embedding removed (audio prompt only) | diagnostic: what the speaker embedding adds |
| **Spk-only** | audio prompt removed (speaker embedding only) | diagnostic: tests H1, that the audio prompt leaks source-language sounds |
| **Pool** | ECAPA averaged over every 5-10 s window of the whole clip; prompt = the window closest to that average | uses the whole 30 s, not one window (speaker-conditioning change) |
| **Current** | Pool, 4 samples, keep the best by `ECAPA cosine - MMS-1b CER` | refinement after generation; the judges are independent of the official scorers, so they can't game the metric |
| **Preset (control)** | no cloning: built-in native Maya3 voice of the speaker's gender | shows how much of Sim. is real cloning rather than gender match |

New analysis: an accent-error count (Hindi aspiration, Tamil ழ) and per-item error categories, with paired bootstrap
tests against the baseline.

---

## 3. Early results

### 3.1 Current system vs baseline (the early results we submit)

Current is the pooled whole-clip speaker embedding plus best-of-4 selection (section 2). Both systems were scored on
the same 60 recorded items with the official measures. Diff = current - baseline. p is a paired bootstrap p-value
that current is *not* better than the baseline, so a small p means current is better.

| Language | Measure | Baseline | Current | Diff | p | Better? | Real (ceiling) |
|---|---|---|---|---|---|---|---|
| hi | speaker_similarity | 0.977 | 0.974 | -0.003 | 0.90 | no (n.s.) | 0.964 |
| ta | speaker_similarity | 0.976 | 0.973 | -0.003 | 0.88 | no (n.s.) | 0.974 |
| en | speaker_similarity | 0.969 | 0.970 | +0.002 | 0.29 | no (n.s.) | 0.973 |
| **avg** | **speaker_similarity** | **0.974** | **0.972** | -0.001 | 0.86 | no (n.s.) | 0.970 |
| hi | intelligibility (CER) | 0.038 | **0.030** | **-0.008** | **0.02** | **yes** | 0.083 |
| ta | intelligibility (CER) | 0.021 | 0.026 | +0.005 | 0.85 | no (n.s.) | 0.026 |
| en | intelligibility (CER) | 0.005 | 0.005 | 0.000 | 1.00 | no change | 0.009 |
| **avg** | **intelligibility (CER)** | **0.021** | **0.020** | -0.001 | 0.33 | no (n.s.) | 0.039 |

n = 20 items per language and 60 for avg. n.s. = not significant at p < 0.05.

Rows submitted in `results.csv` (`results/results_part2.csv`):

```
track,part,language,system,measure,value,n_items
1,2,hi,baseline,speaker_similarity,0.977,20
1,2,hi,current,speaker_similarity,0.974,20
1,2,ta,baseline,speaker_similarity,0.976,20
1,2,ta,current,speaker_similarity,0.973,20
1,2,en,baseline,speaker_similarity,0.969,20
1,2,en,current,speaker_similarity,0.970,20
1,2,hi,baseline,intelligibility,0.038,20
1,2,hi,current,intelligibility,0.030,20
1,2,ta,baseline,intelligibility,0.021,20
1,2,ta,current,intelligibility,0.026,20
1,2,en,baseline,intelligibility,0.005,20
1,2,en,current,intelligibility,0.005,20
```

**In one line:** current matches the baseline on voice similarity and improves Hindi intelligibility by 21% relative
(CER 0.038 -> 0.030). It is not better overall and costs 4x synthesis time.

### 3.2 All systems (ablations and control)

In the table, * marks a paired difference from the baseline with p < 0.05.

| System | Sim. avg | Sim. hi | Sim. ta | Sim. en | CER avg | CER hi | CER ta | CER en | Hindi aspiration lost | Tamil ழ lost |
|---|---|---|---|---|---|---|---|---|---|---|
| Real (ceiling) | 0.970 | 0.964 | 0.974 | 0.973 | 0.039 | 0.083 | 0.026 | 0.009 | 19/61 | 4/11 |
| Preset, no clone | 0.918* | 0.928* | 0.916* | 0.911* | 0.018* | 0.034 | 0.017 | 0.003 | 0/61 | 0/11 |
| **Baseline** | **0.974** | 0.977 | 0.976 | 0.969 | **0.021** | 0.038 | 0.021 | 0.005 | 2/61 | 0/11 |
| ICL-only | 0.962* | 0.964* | 0.968* | 0.955* | 0.016* | 0.026* | 0.019 | 0.003 | 1/61 | 0/11 |
| Spk-only | 0.969* | 0.967* | 0.975 | 0.963 | 0.023 | 0.039 | 0.027 | 0.003 | 2/61 | 2/11 |
| Pool | 0.972 | 0.976 | 0.969* | 0.972 | 0.024 | 0.032 | 0.034* (worse) | 0.006 | 3/61 | 0/11 |
| **Current** | **0.972** | 0.974 | 0.973 | 0.970 | **0.020** | **0.030*** | 0.026 | 0.005 | 2/61 | 0/11 |

Errors across the 360 synthetic outputs:
- wrong language: 4 (Preset 2, Spk-only 1, Current 1)
- identity drop: 27 (all Preset)
- content failure: 0
- mispronunciation: 0

**Findings:**
1. **Current is not significantly better than the baseline overall** (Sim. -0.001, CER -0.001). Its one significant
   gain is Hindi CER, 0.038 -> 0.030 (p = 0.02), and it costs 4x synthesis time.
2. **H1 (the audio prompt leaks the accent) is rejected.**
   - Removing the audio prompt (Spk-only) lowers similarity and does not improve CER.
   - Removing the speaker embedding (ICL-only) lowers Hindi CER from 0.038 to 0.026 (p = 0.009) but costs 0.011
     similarity.
   - So the trade-off between voice identity and intelligibility lives in the speaker embedding.
3. **Pooling alone does not help.** It makes Tamil CER worse (0.021 -> 0.034).
4. **The similarity measure is compressed.** A different native voice of the same gender still scores 0.918, so cloning
   only moves Sim. within about 0.92-0.97.
5. **The clones are more native than the speakers themselves.** The real recordings lose Hindi aspiration in 19/61
   words; the clones lose it in 0-3/61. The model does not copy the enrollee's L2 accent.

**Honest status:** we have a running baseline, controlled comparisons and diagnostics. We do not yet have an
implementation of either problem-statement route (Architecture or Post-processing).

---

## 4. Is the data sufficient?

**For the mid-term submission: yes.** The test set meets the format:
- 3 speakers, with Hindi, Tamil and English enrollment;
- enrollment clips of 24.1, 28.5 and 25.3 s, all within 10-30 s;
- 10 + 10 sentences per speaker, 60 in total, each 9-20 words;
- mono 16-bit WAV at 48 kHz.

**As development data: no.** It is too easy and too narrow to rank systems:
- The baseline already hits the ceiling, so the automatic measures saturate and every system lands within 0.01 Sim.
- All 3 speakers appear male (median F0 100, 131 and 126 Hz). There are no female or high-pitched voices.
- The audio is clean phone audio from a small set of recordings. There are no noisy or short (10 s) enrollments.
- Only 20 items per language, so the confidence intervals are wide (about ±0.01 CER).
- The official evaluation uses other teams' speakers, not ours, so our dev numbers will not predict the final score.
- The automatic measures can't see accent or naturalness. Those are judged by listeners (1.5 of the 5 points).

**Data issues found and fixed:**
- A's enrollment clip was 34 s (over the limit). It was cut to 24.1 s at a sentence boundary.
- `B_h1_07` was misnamed; it is now `B_hi_07`.
- No sentence texts were supplied. They were drafted with Whisper and corrected by hand, and still need a native
  speaker check.

---

## 5. Modifications needed

**Before submission (12 Nov):**
1. A native speaker checks the 60 texts in `Part-2/cloning/data/transcripts.csv`. One uncertain item is B_en_01:
   Whisper heard "traffic light", which was changed to "traffic". If the original reading script exists, use it instead.
2. Confirm the speakers' genders and the signed consent forms (Appendix D).
3. Get a judge's approval for Maya3 as the Part 2 baseline on Discord, if not done yet.

All dev and test data is our own recorded speech. No generated or synthetic data is used as data.

**After the mid-term (revised plan, in priority order):**
1. **A harder dev set:**
   - at least 10 public multilingual speakers, both genders;
   - noisy and 10 s enrollments;
   - automatic naturalness and minimal-pair pronunciation scores from our Part 4 evaluator, to stand in for listeners.
2. **Architecture route, the lead contribution: a language-neutral speaker embedding.**
   - Remove language-predictive directions from ECAPA (iterative nullspace projection), trained on multilingual
     speakers and then frozen.
   - LoRA-fine-tune Maya3 to use it.
   - Test it as a Pareto curve of Sim. against CER, sweeping the strength of the speaker embedding from 0 to 1.
   - Expected effect: lower CER at the same Sim. This follows from finding 2.
3. **Post-processing route:** native voice plus voice conversion, compared against route 2 and combined with it.
4. **Maithili:** Maya3 has no Maithili, so LoRA-fine-tune it on the Part 1 manifest. Part 1's voice-gain test needs this.
5. **Drop pooling.** Keep best-of-N only if its gain survives the harder dev set, and report its 4x compute cost.

---

## Where things are

| Item | Location |
|---|---|
| Code | branch `part-2`, `Part-2/cloning/` (commit 6162371); `run_all.sh` reproduces everything |
| Results CSVs | `Part-2/cloning/results/` (summary, per_item, error_categories, accent_errors, results_part2) |
| Report section | branch `report`, `midterm-report/sections/03_part2.tex` (commit e9eda38) |
| Test set | `Rime/part2_test_set.zip` (goes under `part2/` in the team `test_set.zip`) |
| GPU outputs (audio) | server `/mnt/HDD/rime/saikrishna/out/gen/` |
