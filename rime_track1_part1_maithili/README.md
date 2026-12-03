# Rime Voice AI Challenge — Track 1 Part 1 (Maithili)
## Inter-IIT Tech Meet 15.0

### Objective
Build an automated pipeline that turns messy, predominantly untranscribed speech audio from the ARTPARK-IISc Vaani dataset into clean, high-precision text and audio pairs for text-to-speech (TTS) training in Maithili.

### Official Metrics
1. **Pipeline Precision (2.5 results points):**
   - 200 pairs sampled deterministically via Appendix A SHA-256 selection from `pipeline_manifest.csv` vs. 200 pairs from `baseline_pipeline_manifest.csv`.
   - Evaluated blind by at least two native Maithili listeners across three strict criteria:
     1. Text is verbatim what is spoken.
     2. Audio is clean.
     3. Speech is Maithili rather than Hindi (code-mixing is acceptable).
2. **Voice Gain Preference (2.5 results points):**
   - Head-to-head preference listening test with at least 10 native listeners comparing identical TTS models trained on `pipeline_manifest.csv` vs. `baseline_pipeline_manifest.csv`.
   - Scored over 30 held-out sentences. Baseline voice-gain reference is 50%.

### Reproducing the Final Pipeline (`pipeline_manifest.csv`)
Run the single-command pipeline runner to reproduce the `8,346`-clip (`14.95h`) `pipeline_manifest.csv` formatted per `Rime.pdf`:
```bash
# Fast deterministic reproduction from frozen diagnostics + untranscribed gold:
PYTHONPATH=.:rime_track1_part1_maithili python3 rime_track1_part1_maithili/scripts/run_pipeline.py

# Full end-to-end run from ARTPARK-IISc/Vaani (revision 9e6ed4f94f7060e633cbc500480623ae7521522c, requires GPU + HF_TOKEN):
HF_TOKEN=<your_token> PYTHONPATH=.:rime_track1_part1_maithili python3 rime_track1_part1_maithili/scripts/run_pipeline.py --from-vaani

# Validate manifest against Rime.pdf schema:
PYTHONPATH=.:rime_track1_part1_maithili python3 rime_track1_part1_maithili/scripts/validate_manifest.py --manifest rime_track1_part1_maithili/outputs/manifests/pipeline_manifest.csv
```

### Environment Architecture
- **Environment A (Local / Antigravity):** Source code, configs, notebooks, static checks, unit tests, and documentation.
- **Environment B (Google Colab):** Dataset access, streaming, audio processing, model training, and heavy GPU experiments.
- **Environment C (Google Drive):** Permanent storage for baseline files, `audio_store/`, dataset records, checkpoints, and evaluation results.
