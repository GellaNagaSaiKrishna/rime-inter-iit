# Final Submission Checklist — Part 1 (Maithili)

## 1. Freeze Deliverables
- [ ] `freeze.txt`: Includes SHA-256 hashes of:
  - Final `pipeline_manifest.csv`
  - Unchanged `baseline_pipeline_manifest.csv`
  - All TTS checkpoint hashes and generation seeds.
- [ ] `code.zip`: Contains unchanged manifests and complete, reproducible pipeline code.

## 2. Outputs Lock Deliverables
- [ ] `outputs_hash.txt`: SHA-256 of `outputs.zip`.
- [ ] `outputs.zip`:
  - 200 sampled pairs from pipeline manifest.
  - 200 sampled pairs from baseline manifest.
  - Held-out sentences synthesized by pipeline model and baseline model.
- [ ] `evaluation.zip`: Measurements, diagnostic data, and human evaluation logs.
