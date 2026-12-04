# End-term run: how the submitted outputs were produced

This file was added after the freeze. It records the exact commands we ran on the released end-term inputs, and the one
post-freeze change.

## Frozen code and the one change

- Frozen commit (in `freeze.txt`): `43128ae91b7bca1201138b423652ec2ca4653eb2`.
- Post-freeze commits (branch `endterm-run`) only add new files: `Part3/infer_frontend_guarded.py`,
  `Part3/convert_replies.py`, `Part-2/convert_voice_test.py` and this note. No frozen file is modified: `git diff --stat 43128ae HEAD` lists only them.
- Why: released Part 3 reply `2259/hien_045` contains "H.No. 2/14". The frozen date rule (`Part3/rules_frontend.py`)
  reads any d/m as a date, so it looks up month 14 and raises `IndexError`. That stops the whole Part 3 run, for our
  system and the baseline.
- The fix: the wrapper runs the frozen `infer_frontend.py` unchanged, but leaves a d/m match as it is when it is not
  a valid date (day not 1-31 or month not 1-12). Every valid date goes through the frozen code.
- Effect: re-running the frozen verifier on the same model outputs gives identical results for 49 of 50 replies; the
  frozen code crashes on the 50th (`2259/hien_045`), which the wrapper reads as "H.No. दो/चौदह" (*do/chaudah*).
  The check is in `evaluation.zip` (`part3/identical_check.txt`).
- All checkpoints used match the SHA-256 hashes in `freeze.txt`.

## Part 3

The released `part3/replies.csv` uses the columns `pooled_id`, `language_pair` and `text`; our frozen
`prepare_inputs.py` reads `id`, `pair` and `text`, and bare `reply_id`s repeat across teams (`ta-en-029`). We copy
the file with the two columns renamed. Texts, rows and order are unchanged; the script checks this.

```bash
cd Part3
python convert_replies.py <released>/part3/replies.csv replies_converted.csv
bash fetch_adapter.sh                                   # frozen LoRA adapter, hashes checked
OUT=<run dir>
python prepare_inputs.py --inputs replies_converted.csv --out $OUT/inputs.jsonl
python infer_frontend_guarded.py --adapter lora_out --inputs $OUT/inputs.jsonl --out $OUT/system_rewrites.jsonl
python rewrite.py --inputs $OUT/inputs.jsonl --out $OUT/baseline_rewrites.jsonl          # baseline, frozen
python ref_speaker.py --ref_wav <released>/part3/speaker/5709_spk2.wav --out $OUT/ref.json
for S in system baseline; do
  <omnivoice env python> synthesize.py --rewrites $OUT/${S}_rewrites.jsonl --ref_json $OUT/ref.json \
      --out_dir $OUT/part3/$S --tts omnivoice --voice_ckpt Part-2/finetune/checkpoints/v1/checkpoint-600
done
```

These are the steps of `run_final.sh`, with `infer_frontend_guarded.py` in place of `infer_frontend.py`.
Environments: the main env from `Part3/requirements.txt` (transformers 4.57.6, peft 0.22.0, bitsandbytes 0.50.2,
torch 2.8.0+cu128) and the OmniVoice env (omnivoice 0.2.1, torch 2.8.0+cu128). One RTX 5090. Every reply is
generated once; the voice seed is CRC32(id) as in `freeze.txt`.

Outputs: `outputs.zip` `part3/system/<team>__<reply>.wav` and `part3/baseline/<team>__<reply>.wav` (pooled ID with
`/` written as `__`), plus both rewrite files.

## Part 1

Seed 20261203 (`SEED.txt`). The released `part1/sentences.csv` and `part1/speaker.csv` use pooled IDs and other
column names than the frozen `build_dev.py --voice-test` reads, and bare `sentence_id`s repeat across teams
(`mai_059`, `mai_031`), which would make two outputs overwrite two others. `convert_voice_test.py` copies them into the
layout `build_dev.py` reads, with the pooled ID (`/` as `__`) as the sentence ID. Texts and order are unchanged.

```bash
python Part1/scripts/pipeline.py sample --seed 20261203 --out <out>/pairs          # 200 + 200 pairs, with audio
python Part-2/convert_voice_test.py <released>/part1 <out>/voice_input              # prints: <sentences csv> <speaker dir> <speaker id>
cd "Part-2/midterm phase-2"
python build_dev.py --voice-test <sentences csv> <speaker dir> t03 --out <out>/voice.csv
python synth2.py --backend omnivoice --checkpoint <ckpt>/v1/checkpoint-600 --manifest <out>/voice.csv --out <out>/voice        # our system
python synth2.py --backend omnivoice --checkpoint <ckpt>/baseline/checkpoint-600 --manifest <out>/voice.csv --out <out>/voice  # voice-gain baseline
```

Both voices use the same prompt: the 0-9.28 s window of `1960/t03`'s Tamil clip and its Whisper transcript. All 30
sentences are read, including our own 8. Outputs: `outputs.zip` `part1/pairs/` (`part1_sampled_pairs.csv` with the
`pipeline` column, and the audio of all 400 pairs) and `part1/voice/{system,baseline}/<team>__<sentence>.wav`.

## Parts 2 and 4

To be added when they are run.
