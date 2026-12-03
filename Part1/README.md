# Part 1: Data from Almost Nothing (Maithili)

Turns the Maithili subset of ARTPARK-IISc/Vaani (revision `9e6ed4f94f7060e633cbc500480623ae7521522c`)
into clean, aligned text-audio pairs for TTS training.

## Frozen manifests

| File | Pairs | Hours | SHA-256 |
|---|---|---|---|
| `outputs/manifests/pipeline_manifest.csv` | 4,338 | 7.56 | `d0b904cdf8d988d17435d71a656ee324bfa3d00f3d98cd53e0b978f67dc4d79a` |
| `references/original/baseline_artifacts/baseline_pipeline_manifest.csv` | 10,031 | 18.06 | `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` |

Both have the columns `pair_id, transcript, audio_path, audio_sha256`, are sorted by `pair_id` and repeat no audio.
`audio_sha256` is the SHA-256 of the WAV file's bytes.

The pipeline manifest is Pipeline 1 on the transcribed pool. It is exactly the Maithili data our final voice was trained
on (Part 2, `Part-2/finetune/`). The voice-gain baseline is the same recipe trained on the baseline manifest.

- Pipeline 1, the transcribed pool (4,338 pairs, 7.56 h). Baseline rows are kept unchanged when they pass the OP2
  rule on the per-clip signals in `outputs/pair_diagnostics.parquet`. The rule keeps a clip when either:
  - its transcript has Maithili lexical markers, or
  - its transcript is a clean undetermined one with low Hindi audio-LID and low ASR CER.

  Every kept clip must also be within the speech-ratio and clipping limits.
- Pipeline 2, the untranscribed pool (4,008 pairs, 7.39 h), is an experiment and not frozen. A clip is kept when it
  meets all of these:
  - clean audio, 4-10 s long;
  - MMS-LID Hindi probability at most 0.15;
  - MMS-1B-all and IndicConformer agree within 0.40 CER;
  - CTC posterior at least 0.90;
  - Maithili markers present and no Hindi copulas.

  The IndicConformer hypothesis is the transcript. Two pilot fine-tunes used it, but its transcripts are ASR output
  and it has not been audited. `build --with-untranscribed` writes the combined 8,346-pair manifest.

The baseline manifest follows the problem statement's six steps (`references/original/InterIIT_15_Rime_Part_1.ipynb`).

## Commands

```
python Part1/scripts/pipeline.py build [--verify-audio]   # rebuilds pipeline_manifest.csv (Pipeline 1) from the committed files (CPU)
python Part1/scripts/pipeline.py run                      # Pipeline 2 stages 1-4 from the Vaani stream (GPU, HF_TOKEN; experiment)
python Part1/scripts/pipeline.py sample --seed <published seed> --out <outputs dir>/part1   # Appendix A, 200 pairs per manifest
```

`build` prints both manifest hashes. `--verify-audio` and `sample` need the audio. Manifest paths are where the
clips were written: Colab Drive `audio_store/` and `UNTRANSCRIBED_WORK_DIR/wavs/`. Give other locations as
`AUDIO_DIRS=dir1:dir2`.

Model revisions: `facebook/mms-lid-4017@6adb04d6`, `facebook/mms-1b-all@3d33597e` (adapter `mai`),
`ai4bharat/indic-conformer-600m-multilingual@2a77d305`. Their hashes are in `freeze.txt`.

## Development audit

Batch 1 is 200 baseline pairs picked with Appendix A at seed 42; 196 have been reviewed (`outputs/evaluation/`).
Under the problem statement's rule, Hindi or English words mixed into Maithili are fine. By that rule:

- Baseline precision is 0.766.
- The 89 of these pairs that Pipeline 1 keeps score 0.978 (95% CI 0.922-0.994).

The operating point was chosen on these same pairs, so 0.978 is optimistic. A larger blind audit is still needed.

## Layout

- `scripts/pipeline.py`: the pipeline entry point.
- `scripts/`: also the Stage 0/3 audit and diagnostics scripts, and `create_sentences.py`, which writes our
  100 held-out sentences (`test_set/`).
- `src/`: audio diagnostics, lexical markers and LID, CTC/ASR wrappers, calibration, Appendix A sampling.
- `notebooks/`: Colab runs that produced the diagnostics (03-05) and the untranscribed expansion (05b).
- `app/`: the Streamlit annotation tool used for the audit.
- `docs/`, `DECISION_LOG.md`, `DATA_PROVENANCE.md`: protocol, rubric and decisions.

Tests: `cd Part1 && PYTHONPATH=. python -m unittest discover -s tests`. The plotting tests need `seaborn`.
