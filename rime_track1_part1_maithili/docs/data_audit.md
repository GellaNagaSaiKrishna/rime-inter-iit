# Data Audit Protocol — Stage 0

## 1. Scope
Independent, read-only audit of the baseline files residing on Google Drive:
- `baseline_pipeline_manifest.csv`
- `part1_pair_diagnostics.csv`
- `part1_development_summary.json`
- `internal_review_sample_baseline_seed42.csv`
- `records.jsonl`
- `progress.json`
- `audio_store/`

## 2. Integrity Checks
1. Binary SHA-256 computation of `baseline_pipeline_manifest.csv`.
2. Row count verification against expected historical 10,031 rows.
3. Verification that rows are strictly sorted by `pair_id`.
4. Verification that every audio hash in the manifest is unique.
5. Verification of sampled audio clips in `audio_store/` (16 kHz mono WAV, decodable, audio SHA-256 matches manifest).
