# Part 2 post-hoc: frozen Part 3 frontend in front of the frozen Part 2 voice

Run on 6 Dec 2026, after the answers release. Not part of the locked outputs (`outputs.zip`, hash `9aa66254...`), and it
does not change any submitted result. It measures what integrating the Part 3 frontend into the Part 2 system would
have done to the official automatic measures.

## What was run (frozen code only, one generation per item, nothing chosen)

1. `frontend_input.csv`: the 50 Hindi and Tamil items of `/mnt/HDD/rime/p2run/eval_manifest.csv` (the locked Part 2
   manifest), pair `hi-en` for Hindi targets and `ta-en` for Tamil targets. The 25 English items are left unchanged:
   the frontend was built for Hindi-English and Tamil-English replies and would write numbers as Hindi words.
2. Frozen Part 3 frontend (`Part3/prepare_inputs.py`, `Part3/infer_frontend_guarded.py --adapter lora_out`):
   `inputs.jsonl`, `rewrites.jsonl` (model output kept for 45 of 50, rules fallback for 5).
3. `eval_manifest_frontend.csv`: the locked manifest with the 50 rewrites as text (item IDs unchanged, so seeds and
   prompts are unchanged).
4. Frozen Part 2 synthesis: `synth2.py --backend omnivoice --checkpoint v1/checkpoint-600` into `gen/omnivoice_v1_k0/`.
   Check: the 25 English clips are byte-identical to `outputs/part2/system`, and exactly the 17 items whose text the
   frontend changed (10 Hindi, 7 Tamil) differ.
5. Frozen end-term scorer `Part-2/score_endterm.py` (official text normalisation, Appendix A bootstrap, seed 20261203),
   against the released `items.csv` text and the organizers' reference recordings: `scores_vs_v1/` (baseline = locked
   v1) and `scores_vs_stock/` (baseline = locked stock OmniVoice). Commands in `commands.sh`, logs in `*.log`.
6. `digit_split.py` -> `digit_split.csv`: official CER on the 13 items with a digit or symbol and the 62 plain items.

## Results

| System | Points (of 3.5) | vs stock, 95% CI | CER digit (13) | CER plain (62) | CER Hindi |
|---|---|---|---|---|---|
| v1, locked | 3.446 | -0.029 [-0.067, +0.007] | 0.472 | 0.066 | 0.188 |
| v1 + Part 3 frontend | 3.462 [3.396, 3.488] | -0.013 [-0.054, +0.021] | 0.399 | 0.068 | 0.167 |
| stock OmniVoice | 3.474 | | 0.383 | 0.064 | 0.139 |
| reference recordings | | | 0.247 | 0.074 | 0.132 |

v1 + frontend against locked v1: +0.016 points [-0.024, +0.047]. Hindi CER against stock: +0.028 [-0.011, +0.081]
(locked v1: +0.049 [+0.005, +0.105]). Similarity is capped at the full 2 points for every system.

Frontend errors outside its domain (plain Hindi and Tamil sentences, units it was not trained on), kept as generated:
6 plain items changed (for example अच्छी -> अच्ची, कक्षा -> कक्कीस, चेतावनी -> चौवन, a Tamil word replaced by
"நேரத்து நான்கு"), and "45°C", "1250.75 USD" and "0.5 L" got wrong readings. The verifier passes these because it allows
up to 10% of a reply's words to change.
