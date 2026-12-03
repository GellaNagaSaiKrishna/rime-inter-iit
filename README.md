# Rime problem statement

Repository for the Rime track 1

## Setup

```
uv sync --extra speaker            # Part 4 needs the speaker extra (ECAPA); add --extra naturalness for UTMOSv2/IndicMOS experiments
export HF_HOME=<disk with ~20 GB free>
```

All Hugging Face models are pinned to exact revisions (`Part4/common/hf.py`, `Part4/naturalness/ridge.py`);
`freeze.txt` lists the SHA-256 of every checkpoint.

## Part 1: data pipeline (Maithili)

Rebuild the frozen `pipeline_manifest.csv` and print both manifest hashes (details in `Part1/README.md`):

```
python Part1/scripts/pipeline.py build
```

After the seed is released, sample 200 pairs from each manifest with Appendix A:

```
python Part1/scripts/pipeline.py sample --seed <published seed> --out <outputs dir>/part1
```

## Part 2: cross-lingual voice cloning (and the Maithili voice)

Download the two frozen OmniVoice fine-tunes (our system `v1`, and the Part 1 voice-gain baseline) and check their hashes
(details and links in `Part-2/finetune/README.md`):

```
V1_URL=<link> BASELINE_URL=<link> bash Part-2/finetune/fetch_checkpoints.sh
```

Synthesize the released Part 2 inputs with our system and with the baseline (stock OmniVoice), from the OmniVoice env
(omnivoice 0.2.1):

```
python "Part-2/midterm phase-2/build_dev.py" --test-sets <released inputs>/part2/<team> [...] --out eval_manifest.csv
python "Part-2/midterm phase-2/synth2.py" --backend omnivoice --checkpoint Part-2/finetune/checkpoints/v1/checkpoint-600 --manifest eval_manifest.csv --out <outputs dir>
python "Part-2/midterm phase-2/synth2.py" --backend omnivoice --manifest eval_manifest.csv --out <outputs dir>
```

Part 1 voice gain: `build_dev.py --voice-test <sentences.csv> <speaker set dir> <speaker_id>`, then `synth2.py` with
`--checkpoint .../v1/checkpoint-600` (ours) and `.../baseline/checkpoint-600` (baseline).

## Part 3: facts, names and mixed-language replies

```
bash Part3/fetch_adapter.sh
VOICE_PY=<omnivoice env python> VOICE_CKPT=Part-2/finetune/checkpoints/v1/checkpoint-600 \
    bash Part3/run_final.sh <released part3 inputs> <pooled speaker enrollment.wav> <out dir>
```

Details, dev and test results: `Part3/README.md`.

## Part 4: automatic evaluator (Hindi, Tamil)

Score a set (manifest in the official input format) with our evaluator and with the baseline:

```
python Part4/evaluate.py --manifest <set>/inputs/manifest.csv --out part4_ours.csv     --system ours     --seed 0
python Part4/evaluate.py --manifest <set>/inputs/manifest.csv --out part4_baseline.csv --system baseline --seed 0
```

Score locked outputs once the answers are released (agreement with listeners, word identification,
pairwise ranking, with the Appendix A bootstrap; one `--set` per contributed set):

```
python Part4/score.py --seed <published seed> --set <team_id> <set dir> part4_ours.csv part4_baseline.csv --out part4_results.json
```

Reproduce the development results (each run writes to `Part4/*/results/`):

```
cd Part4/naturalness && python run_baseline.py --model utmos                                   # baseline on MANGO
cd Part4/naturalness && python run_baseline.py --model ssl_ridge --noise-aug --save-head      # ours; refits the frozen heads exactly
cd Part4/pronunciation && python run_baseline.py --pair-dev <part4_dev dir>                    # minimal pairs: Whisper vs MMS-match vs ours
```

Print the Part 4 block of `freeze.txt` (commit, checkpoint hashes, commands): `python Part4/evaluate.py --freeze`.
