# Team 3089 end-term outputs (branch `outputs`)

`outputs/` is exactly the content of `outputs.zip`. `evidence/` holds run logs and checks for `evaluation.zip`.
Build both with `bash make_outputs_zip.sh` (writes `outputs.zip` and `outputs_hash.txt`).
Code: branch `endterm-run` (frozen `43128ae` + new files only; see its `RUN_ENDTERM.md`).

File names: pooled ID with `/` written as `__`, e.g. `8511__hi-en-14.wav`.

| Part | Folder | Status |
|---|---|---|
| 1 | `outputs/part1/` | to do: 200 + 200 sampled pairs, 30 sentences by system and voice-gain baseline |
| 2 | `outputs/part2/` | to do: 75 items by system and baseline |
| 3 | `outputs/part3/system/`, `outputs/part3/baseline/` | system: 50/50 WAVs and `system_rewrites.jsonl`; baseline: running |
| 4 | `outputs/part4/` | to do: score CSVs of our evaluator and the baseline |
