# End-term run: how the submitted outputs were produced

This file was added after the freeze. It records the exact commands we ran on the released end-term inputs, the input
conversions they needed, and the one change to how Part 3 runs.

## Frozen code and what was added

- Frozen commit: `43128ae91b7bca1201138b423652ec2ca4653eb2`. Every file of the frozen commit that is in `code.zip`,
  `freeze.txt` included, is byte-identical to `43128ae`. Files were only added after the freeze, none was modified or
  deleted: `git diff --name-status 43128ae HEAD` lists eight `A` lines and nothing else.
- `freeze.txt` here is the one inside `43128ae`, whose "code commit" lines name its parent `afc9931` because a commit
  cannot contain its own hash. The `freeze.txt` we submitted at the freeze (commit `6d29ef3`) is this file with those
  three lines naming `43128ae`, and nothing else changed. Checkpoint hashes, commands and seeds are the same in both.
- Left out of `code.zip`: 75 document files that no code reads (24 PDF, 19 LaTeX sources, 12 fonts and other LaTeX
  build files). They are `midterm-report/`, `one-week-report/` (its LaTeX and `build.sh`), `org-guidelines/`,
  `Part-2/research_papers/`, the organizer PDFs in `Part-2/`, `Part-2/midterm phase-1/report/`,
  `Part-2/midterm phase-2/report*/` and `Part-2/part-2 submissions/report.pdf`.

The eight added files. None changes a model, a checkpoint, a prompt, a seed or a frozen script.

| Added file | What it contains | Why it was needed | Effect on the locked outputs |
|---|---|---|---|
| `Part-2/convert_voice_test.py` | Reads the released `part1/sentences.csv` and `speaker.csv` and writes the CSV and speaker folder that frozen `build_dev.py --voice-test` expects; asserts that sentences, IDs and order are unchanged | The released Part 1 files use other column names than our frozen code | None beyond the renaming: the frozen code reads the same 30 sentences |
| `Part-2/convert_test_items.py` | Splits the released `part2/items.csv` into the per-team folders that frozen `build_dev.py --test-sets` reads, keyed by pooled ID; asserts that items and texts are unchanged | Released column names differ, and bare item IDs repeat across teams | None beyond the renaming |
| `Part3/convert_replies.py` | Renames `pooled_id` to `id` and `language_pair` to `pair` in the released `part3/replies.csv` for frozen `prepare_inputs.py` | Released column names differ | None beyond the renaming |
| `Part4/convert_clips.py` | Renames `pooled_id` to `clip_id`, `corpus_audio` to `audio_path` and `corpus_reference_audio` to `reference_audio_path` in the released `part4/clips.csv` for frozen `evaluate.py` (the input contract of the problem statement) | Released column names differ from the contract | None beyond the renaming |
| `Part3/infer_frontend_guarded.py` | 24 lines: imports frozen `rules_frontend.py`, wraps its date rule so that a day/month match that is not a valid date (day not 1-31 or month not 1-12) is left unchanged, then runs frozen `infer_frontend.py` unchanged | Released reply `2259/hien_045` ("H.No. 2/14") made the frozen date rule raise `IndexError` and stop the whole Part 3 run (below) | Changes one reply, `2259/hien_045`, which the frozen code could not produce at all; the other 49 system rewrites are identical to the frozen code's |
| `Part-2/score_endterm.py` | Part 2 automatic measures on the locked outputs after the answers release: WavLM-SV similarity, Whisper-large-v3 CER, Appendix A bootstrap; imports the frozen models and helpers | Required end-term measurement | None: reads outputs only |
| `Part-2/checks_endterm.py` | Extra Part 2 checks for the report (Whisper language ID, CER on items with and without digits) | Report analysis | None: reads outputs only |
| `RUN_ENDTERM.md` | This note: commands, conversions, the Part 3 guard, output names | Documents the end-term run | None |

The conversions only rename columns or split one file into per-team folders. Texts, items and order are unchanged,
and each script asserts this. They are needed because the released CSVs use other column names than our frozen code
reads, and because bare item IDs repeat across teams, so every conversion keys items by the pooled ID.

The Part 3 guard: released reply `2259/hien_045` contains "H.No. 2/14". The frozen date rule
(`Part3/rules_frontend.py`) reads any d/m as a date, looks up month 14 and raises `IndexError`, which stops the whole
Part 3 run. `infer_frontend_guarded.py` leaves a d/m match unchanged when it is not a valid date (day not 1-31 or month
not 1-12); every valid date goes through the frozen code. Re-running the frozen verifier on the same model outputs
gives identical results for the other 49 replies; the frozen code crashes on `2259/hien_045`, which is now read as
"H.No. दो/चौदह" (*do/chaudah*). The check is in `evaluation.zip` (`part3_wrapper_check/identical_check.txt`).

All checkpoints used match the SHA-256 hashes in `freeze.txt`. Hardware: one RTX 5090 (shared). Every input is
generated once.

## Output names

Every output is named after its pooled ID as released, `team/item`, as a folder and a file: `<team>/<item>.wav`. Our
scripts write `<team>__<item>.wav` in two places (Part 1 voice test, Part 3); those files were moved, unchanged, to
`<team>/<item>.wav` when copied into `outputs.zip`. Part 1 sampled pairs keep our manifests' `pair_id`s.

```
outputs.zip
  part1/pairs/part1_sampled_pairs.csv        pipeline, pair_id, transcript, audio_path, audio_sha256 (200 + 200)
  part1/pairs/audio/{pipeline,baseline}/     the 400 sampled clips
  part1/voice/{system,baseline}/<team>/<item>.wav     30 + 30
  part2/{system,baseline}/<team>/<item>.wav           75 + 75
  part3/{system,baseline}/<team>/<item>.wav           50 + 50
  part4/{system,baseline}_scores.csv         clip_id (pooled), criterion, score, predicted_word
```

## Part 1

Seed 20261203 (`SEED.txt`). Bare `sentence_id`s repeat across teams (`mai_059`, `mai_031`), so the conversion uses the
pooled ID as the sentence ID.

```bash
python Part1/scripts/pipeline.py sample --seed 20261203 --out <out>/pairs          # 200 + 200 pairs, with audio
python Part-2/convert_voice_test.py <released>/part1 <out>/voice_input              # prints: <sentences csv> <speaker dir> <speaker id>
cd "Part-2/midterm phase-2"
python build_dev.py --voice-test <sentences csv> <speaker dir> t03 --out <out>/voice.csv
python synth2.py --backend omnivoice --checkpoint <ckpt>/v1/checkpoint-600 --manifest <out>/voice.csv --out <out>/voice        # our system
python synth2.py --backend omnivoice --checkpoint <ckpt>/baseline/checkpoint-600 --manifest <out>/voice.csv --out <out>/voice  # voice-gain baseline
```

Both voices use the same prompt: the 0-9.28 s window of `1960/t03`'s Tamil clip and its Whisper transcript. All 30
sentences are read, including our own 8.

## Part 2

75 items, 34 pooled speakers. `build_dev.py --test-sets` names each item `<team>/<item_id>`, which is the pooled ID.

```bash
python Part-2/convert_test_items.py <released>/part2 <out>/items      # prints the 14 team folders
cd "Part-2/midterm phase-2"
python build_dev.py --test-sets <the 14 team folders> --out <out>/eval_manifest.csv
python synth2.py --backend omnivoice --checkpoint <ckpt>/v1/checkpoint-600 --manifest <out>/eval_manifest.csv --out <out>/gen   # our system
python synth2.py --backend omnivoice --manifest <out>/eval_manifest.csv --out <out>/gen                                         # baseline: stock OmniVoice c5fdb5cc
```

## Part 3

Bare `reply_id`s repeat across teams (`ta-en-029`), so the conversion uses the pooled ID.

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
torch 2.8.0+cu128) and the OmniVoice env (omnivoice 0.2.1, torch 2.8.0+cu128). The voice seed is CRC32(id). The
baseline needs about 15 GB of free GPU memory for `sarvam-m` in 4-bit; with less, bitsandbytes refuses to load.

## Part 4

3,720 clips. Paths in `clips.csv` are relative to the working folder (the package unpacked next to `corpus/`).

```bash
python Part4/convert_clips.py <working folder>/part4/clips.csv clips_converted.csv
python Part4/evaluate.py --manifest clips_converted.csv --audio-root <working folder> --out part4_ours.csv     --system ours     --seed 0
python Part4/evaluate.py --manifest clips_converted.csv --audio-root <working folder> --out part4_baseline.csv --system baseline --seed 0
```

`predicted_word` is filled for every minimal-pair clip (target word, contrast word or `unclear`).

## Scoring after the answers (Part 2 automatic measures)

Speaker similarity (WavLM-base-plus-sv) and intelligibility (Whisper-large-v3, language forced, CER with the official
normalisation: NFC, lowercase, punctuation deleted, whitespace collapsed) for our system, the baseline and the
organizers' reference recordings. It gives per-language clipped ratios, points, and Appendix A 95% CIs (seed
`20261203`, keys `part2_speaker_similarity/<lang>` and `part2_intelligibility/<lang>`, paired draws). Models,
revisions and the bootstrap helpers are imported unchanged from the frozen `p2common.py` and `Part4/score.py`.
Two runs give byte-identical files (about 1.5 min on the RTX 5090).

```bash
python Part-2/score_endterm.py --items <released>/part2/items.csv --references <answers>/part2/references.csv \
    --system <outputs>/part2/system --baseline <outputs>/part2/baseline --seed 20261203 --out <out>
```

Writes `per_item.csv` (similarity, transcript and CER for each item and condition), `summary.csv` and
`points.json`; the run is in `evaluation.zip` (`part2/scores_endterm/`).

Extra checks for the report (Whisper language ID as in the frozen `eval2.py`, wrong-language outputs, CER on items
with digits or symbols; CI keys `part2_p_target/<lang>` and `part2_wrong_language/<lang>` are our own):

```bash
python Part-2/checks_endterm.py --per-item <out>/per_item.csv --seed 20261203 --out <out_checks>
```
