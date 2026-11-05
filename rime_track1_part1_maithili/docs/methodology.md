# Technical Methodology — Part 1 Pipeline Design

## 1. Stage-by-Stage Plan
- **Stage 0:** Baseline Verification & Drive Audit (Current)
  - Verify baseline manifest hash (`a5cee32...`), row count (10,031), decodability, and Google Drive integrity.
- **Stage 1:** Baseline Diagnostic Analysis & Error Taxonomy
  - Analyze SNR, noise levels, clipping, duration distribution, and text-audio alignment.
  - Classify failure modes (Hindi vs. Maithili lexical leakage, hallucinated words, background noise).
- **Stage 2:** Pipeline Architecture Exploration
  - High-precision audio filtering (DNSMOS/WadaSNR, speech quality metrics).
  - Language Identification (LID) tuned for Maithili vs. Hindi discrimination.
  - ASR re-transcription / forced alignment verification.
- **Stage 3:** Candidate Manifest Generation & Benchmark
  - Generate versioned candidates (`candidate_v1`, `candidate_v2`).
  - Compare internal precision proxies against baseline.
- **Stage 4:** Native Speaker Evaluation & Final Freezing
  - Conduct human listening validation with the native Maithili speaker.
  - Final freeze of `pipeline_manifest.csv` and `baseline_pipeline_manifest.csv`.
