# Part 2: My Voice, My Languages (mid-term)

Cross-lingual voice cloning from one enrollment clip (at most 30 s, one of Hindi, Tamil or English) into
Hindi, Tamil and English, built on maya2-native (`maya-research/maya2-native`, Apache-2.0), the same voice system
Part 3 uses.

## Systems

All systems share the checkpoint, the sampler settings and the per-item seeds. Each one changes one thing.

| system | conditioning | enrollment use | samples |
|---|---|---|---|
| `baseline` | `icl_spk`: audio prompt and ECAPA (maya2-native's documented recipe) | first 5-10 s pause-bounded window | 1 |
| `icl` | audio prompt only | same window | 1 |
| `spk` | ECAPA speaker memory only, so no source-language audio in the prompt | same window | 1 |
| `pool_k0` | `icl_spk`, ECAPA averaged over every 5-10 s window, prompt = the window closest to that average | whole clip | 1 |
| `current` | `pool`, best of 4 by `ECAPA cos - CER(MMS-1b)` | whole clip | 4 |
| `preset` | control, no cloning: built-in voice of the speaker's gender (Vaidehi or Anirban) | F0 only | 1 |

The system sees only the enrollment audio. It transcribes the prompt window itself with Whisper-large-v3.
Reranking uses judges that are independent of the official measures (ECAPA instead of WavLM-SV, MMS greedy CTC
instead of Whisper), so a gain cannot come from fitting the scorer.

## Measures

`evaluate.py` implements the Part 2 automatic measures from the problem statement:

- `speaker_similarity`: cosine of `microsoft/wavlm-base-plus-sv` x-vectors between the enrollment clip and the output.
- `intelligibility`: CER of `openai/whisper-large-v3` with the language forced to the target. Text is normalised
  as in `Part4/common/text.py`.

Both are computed per target language and then averaged over hi, ta and en with equal weight. The ceiling is
the same measure on the speaker's real recordings. The script also writes 95% bootstrap CIs, paired bootstrap
tests against `baseline`, and per-item error categories: `wrong_language` (Whisper language ID differs from the
target), `content_failure` (CER > 0.5), `mispronunciation` (0.15 < CER <= 0.5) and `identity_drop` (similarity
more than 0.05 below the speaker's real recordings in that language).

## Files

| file | role |
|---|---|
| `run_all.sh` | the whole pipeline, from raw m4a to `results/results_part2.csv` |
| `transcribe.py` | Whisper drafts of every recording, later corrected by hand into `data/transcripts.csv` |
| `package_testset.py` | builds `test_set/part2/` and checks the recording specification |
| `synth.py` | prompt windows, voices, synthesis for every system |
| `rerank.py` | best-of-N selection, which produces `current` |
| `evaluate.py` | official measures, CIs, paired tests and error categories |
| `accent_errors.py` | Hindi aspiration loss and Tamil zha merger counts from the Whisper transcripts |
| `make_results.py` | Part 2 rows for the mid-term `results.csv` |
| `p2common.py` | shared Whisper, WavLM-SV and CER helpers |
| `data/transcripts.csv` | sentence texts and enrollment transcripts of our three speakers |
| `results/` | `per_item.csv`, `summary.csv`, `error_categories.csv`, `results_part2.csv`, `rerank.csv` |

## Mid-term results (60 items, 20 per target language)

| system | speaker_similarity | CER (avg) | CER hi | Hindi aspiration lost |
|---|---|---|---|---|
| real recordings (ceiling) | 0.970 | 0.039 | 0.083 | 19/61 |
| preset, no cloning | 0.918 | 0.018 | 0.034 | 0/61 |
| baseline | 0.974 | 0.021 | 0.038 | 2/61 |
| icl | 0.962 | 0.016 | 0.026 | 1/61 |
| spk | 0.969 | 0.023 | 0.039 | 2/61 |
| pool_k0 | 0.972 | 0.024 | 0.032 | 3/61 |
| current | 0.972 | 0.020 | 0.030 | 2/61 |

The baseline already meets the real-recording ceiling on these speakers. Dropping the speaker memory (`icl`) lowers
Hindi CER (p=0.009) but costs similarity, while dropping the audio prompt (`spk`) helps nothing. So the trade-off sits
in the speaker embedding, and H1 (prompt leakage) is rejected. Full numbers are in `results/summary.csv`, and the
write-up is in `midterm-report/sections/03_part2.tex` on the `report` branch.

## Our test set

There are three consenting speakers, A, B and C, with Hindi, Tamil and English enrollment respectively. Each speaker
read 10 sentences in each of the other two languages. The recordings are phone recordings (48 kHz AAC), converted to
mono 48 kHz 16-bit WAV. Speaker A's enrollment clip was 34 s, so it was cut at a sentence boundary to 24.1 s. The file
`B_h1_07` was renamed to `B_hi_07`. Sentence texts were drafted by Whisper and corrected by hand. A native speaker
still has to check them against the recordings.
