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
