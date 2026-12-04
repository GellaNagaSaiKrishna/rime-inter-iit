# Handoff: end-term outputs (Team 3089, Track 1)

State on 4 Dec 2026, 21:10 IST. Read this first if you pick up the end-term run.

## Deadlines

- Outputs lock: **5 Dec 2026, 11:59 PM IST**. Submit `outputs.zip` + `outputs_hash.txt` (the organizers' README in the
  inputs package supersedes the 2 Dec date in the guidelines PDF).
- End-term submission (report, code.zip, outputs.zip, evaluation.zip, data_manifest.csv, demo.mp4, summary.md): ask the
  team for the final date; `outputs.zip` must still match the locked hash.

## Rules that shaped what we did

- Run the system frozen in `freeze.txt` (code commit `43128ae`) and every scored baseline; one output per input; never
  edit outputs or choose between generations.
- Name every output after its pooled ID exactly, `team/item`, no other separator (`Rime End-Term Instructions for
  Teams.pdf`). We use folders: `<team>/<item>.wav`.
- Reproducibility (10 points) is judged on `code.zip`: "runs as documented and reproduces the submitted outputs".

## Where everything is

| What | Path |
|---|---|
| Released inputs (original, untouched) | `/home/rime/vedant/outputs/` (`TEAM_3089_inputs.zip` unpacked; seed `20261203`) |
| Working folder per instructions (`corpus/` next to the package) | `/mnt/HDD/rime/endterm_work/` (corpus from the Drive link, 2.09 GB, all Part 4 paths verified) |
| Code used for the run | `/mnt/HDD/rime/vedant-repos/frozen/`, branch `endterm-run` (local only, not pushed) |
| Outputs + evidence | `/mnt/HDD/rime/vedant-repos/outputs/`, branch `outputs` (orphan, local only, not pushed) |
| Run folders (raw, before copying) | `/mnt/HDD/rime/p1run/`, `/mnt/HDD/rime/p2run/`, `/mnt/HDD/rime/p3run/` |
| Checkpoints | v1 `/mnt/HDD/rime/p1p2/exp/v1/checkpoint-600`, voice-gain baseline `/mnt/HDD/rime/p1p2/exp/baseline/checkpoint-600` (hashes match `freeze.txt`) |
| Envs | `venvs/part3` (Part 3 main: transformers 4.57.6, peft 0.22.0, bitsandbytes, torchaudio 2.8), `venvs/p2-omnivoice` (voice), `venvs/rime-inter-iit` (Part 1 sampling, ASR), `venvs/viewer` (Streamlit, gdown); all under `/mnt/HDD/rime/` |

## Code branch `endterm-run` (on top of frozen `43128ae`; only new files)

`git diff --stat 43128ae endterm-run` lists only these, no frozen file is modified:

- `Part3/infer_frontend_guarded.py` (`acda879`): runs the frozen `infer_frontend.py` but leaves an invalid d/m (month not
  1-12, day not 1-31) unchanged. Reason: released reply `2259/hien_045` has "H.No. 2/14", which crashed the frozen date
  rule and stopped the whole Part 3 run. Checked: the frozen verifier on the same model outputs gives identical results
  for the other 49 replies (`evidence/part3/identical_check.txt`).
- `Part3/convert_replies.py`: `pooled_id`->`id`, `language_pair`->`pair` (frozen `prepare_inputs.py` column names).
- `Part-2/convert_voice_test.py`: Part 1 voice-test inputs -> layout of frozen `build_dev.py --voice-test`.
- `Part-2/convert_test_items.py`: Part 2 `items.csv` -> per-team folders for frozen `build_dev.py --test-sets`.
  Committed (`4e1d805`).
- `RUN_ENDTERM.md`: exact commands. Has Part 1 and Part 3; **Part 2 and Part 4 sections still to add**, and it still
  says Part 3 outputs are named `<team>__<reply>.wav`: update to `<team>/<item>.wav` (files were renamed after the run).

All conversions only rename columns or split files; texts, items and order are unchanged and each script asserts it.
They are needed because the released CSVs use other column names than our frozen code and bare IDs repeat across teams.

## Outputs branch `outputs`

```
outputs/                          = content of outputs.zip (build: bash make_outputs_zip.sh -> outputs.zip, outputs_hash.txt)
  part1/pairs/                    part1_sampled_pairs.csv (pipeline column) + audio/{pipeline,baseline}/<pair_id>.wav, 200 + 200
  part1/voice/{system,baseline}/  <team>/<item>.wav, 30 + 30 (speaker 1960/t03)
  part2/{system,baseline}/        <team>/<item>.wav, 75 + 75 (system = v1 fine-tune, baseline = stock OmniVoice c5fdb5cc)
  part3/system/                   <team>/<item>.wav, 50 (speaker 5709/spk2)
  part3/baseline/                 <team>/<item>.wav, 50
  part4/{system,baseline}_scores.csv   3,720 clips x 3 criteria each; predicted_word on the 1,902 minimal-pair clips
evidence/part{1,2,3}/             conversion inputs, run scripts and logs, prompts, rewrites, identical-output check (for evaluation.zip)
viewer.py                         Streamlit viewer (Part 1 voice, Part 1 pairs, Part 3)
```

Done and checked against the released ID lists: Part 1 (400 pairs + 30/30), Part 2 (75/75), Part 3 (50/50 + 50/50), Part 4 (3,720 x 3, both).

## Running now: Part 3 baseline

- `sarvam-m@01534a53` is downloaded into the HF cache (`/mnt/HDD/rime/hf`) and all 10 shard hashes match `freeze.txt`.
- First attempt failed at 21:05: another team's job (`ideaforge`, ~18.5 GB) left too little GPU memory, and
  bitsandbytes refused to load with layers on the CPU. No output was written.
- `/mnt/HDD/rime/p3run/retry_baseline.sh` (log `retry_baseline.log`) waits for >= 17 GB free, reruns
  `run_baseline.sh` (frozen `rewrite.py`, then the v1 voice, then the WAV check), and retries on memory failures.
- `/mnt/HDD/rime/p3run/save_baseline.sh` waits for `BASELINE_DONE`, copies the WAVs to `outputs/part3/baseline/<team>/<item>.wav`
  and the rewrites/logs to `evidence/part3/`, checks 50/50 and commits.
- Expected run time once memory is free: ~10-20 min. Check `nvidia-smi` and `retry_baseline.log`.

## To do

1. Part 4: convert `endterm_work/part4/clips.csv` (`pooled_id`->`clip_id`, `corpus_audio`->`audio_path`,
   `corpus_reference_audio`->`reference_audio_path`), then from `frozen/`:
   `python Part4/evaluate.py --manifest <converted> --audio-root /mnt/HDD/rime/endterm_work --out part4_ours.csv --system ours --seed 0`
   and the same with `--system baseline`. Needs the speaker extra (ECAPA); ~30-60 min on the GPU; run after the Part 3
   baseline (memory). Put both CSVs in `outputs/part4/`; `clip_id` must be the pooled ID.
2. Add Part 2 + Part 4 sections to `RUN_ENDTERM.md` (fix the naming line).
3. Build `outputs.zip` + hash with `make_outputs_zip.sh`; submit before the lock.
4. Decide with the team whether to push `endterm-run` and `outputs` (repo is private; outputs contain other teams'
   inputs and clones of pooled speakers' voices, so do not publish).
5. Judges: a Discord message was drafted asking to approve the input conversions (Parts 1, 2, 3, 4 need them) and the
   Part 3 wrapper file. Check for their answer.
6. `code.zip` = `git archive` of `endterm-run` (frozen + new files). `evaluation.zip` should include `evidence/`.

## Other context

- Viewer: http://10.0.205.141:8599 (LAN only; or `ssh -L 8599:localhost:8599 rime@10.0.205.141`). Restart:
  `cd /mnt/HDD/rime/vedant-repos/outputs && /mnt/HDD/rime/venvs/viewer/bin/streamlit run viewer.py --server.port 8599 --server.address 0.0.0.0`
- `main` on GitHub has two post-freeze commits by Daksh (old `rime_track1_part1_maithili/` with an 8,346-clip manifest).
  The frozen manifest is v1 (4,338 clips, `d0b904cd...`); build `code.zip` from `endterm-run`, not `main`.
- Final report draft: `/home/rime/vedant/report/final-report`, branch `report`, committed `69a0144`, not pushed.
- The internet link here is ~11 MB/s; Hugging Face Xet downloads stalled, plain HTTP (`HF_HUB_DISABLE_XET=1`) works.
- In shell commands, do not `pkill -f <pattern>` with a pattern that also appears in your own command line: it kills
  the shell running it. Kill by PID from `ps` instead.

## outputs.zip (built 4 Dec 22:30)

- `outputs.zip`: 713 files, 168 MB; SHA-256 `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380` (in `outputs_hash.txt`).
- Built from outputs branch commit `e3372f7` with `make_outputs_zip.sh`; every file checked byte-identical to `outputs/`.
- Copies: `/mnt/HDD/rime/vedant-repos/outputs/` and `/mnt/HDD/rime/endterm_work/`. Not yet submitted. If the judges ask for a change (e.g. `unclear` in Part 4 non-minimal-pair rows), regenerate and rebuild before submitting: the hash locks the zip.
