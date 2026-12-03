# Evaluation Protocol — Part 1 (Maithili)

## 1. Pipeline Precision (2.5 Points)
- **Population:**
  - 200 pairs from `pipeline_manifest.csv`
  - 200 pairs from `baseline_pipeline_manifest.csv`
- **Sampling Algorithm (Appendix A):**
  - Compute SHA-256 of `seed|part1_pipeline_pairs|pair_id` and `seed|part1_baseline_pairs|pair_id`.
  - Sort in ascending hex integer order.
  - Select first 200.
- **Scoring Protocol:**
  - $\ge 2$ native Maithili listeners evaluate each pair blind.
  - Pair is correct iff:
    1. Text is verbatim what is spoken.
    2. Audio is clean.
    3. Speech is Maithili rather than Hindi.
  - Score = fraction of listeners marking it correct. Precision = average across pairs.

## 2. Voice Gain Preference (2.5 Points)
- **Sentences:** 30 held-out sentences written by other teams in Maithili, selected via seed.
- **Speaker:** 1 speaker from pooled Part 2 enrollment clips.
- **Model:** Identical TTS training recipe trained on `pipeline_manifest.csv` vs. `baseline_pipeline_manifest.csv`.
- **Judging:** $\ge 10$ native listeners pick the better version blind. 50% = no gain, 100% = ceiling.
