# Handoff: end-term outputs (Team 3089, Track 1)

State on 4 Dec 2026, 22:45 IST. Read this first if you pick up the end-term run. This file lives only here:
`/mnt/HDD/rime/vedant-repos/outputs/HANDOFF.md` (branch `outputs`).

## Deadlines

- Outputs lock: **5 Dec 2026, 9:00 PM IST** (extended from noon, which a judge had confirmed earlier; the package README says 11:59 PM). Submit `outputs.zip` + `outputs_hash.txt`.
- End-term submission (report, code.zip, outputs.zip, evaluation.zip, data_manifest.csv, demo.mp4, summary.md): ask the
  team for the final date; `outputs.zip` must still match the locked hash.

## Rules that shaped what we did

- Run the system frozen in `freeze.txt` (code commit `43128ae`) and every scored baseline; one output per input; never
  edit outputs or choose between generations.
- Name every output after its pooled ID exactly, `team/item`, no other separator (`Rime End-Term Instructions for
  Teams.pdf`). We use folders: `<team>/<item>.wav`.
- Reproducibility (10 points) is judged on `code.zip`: "runs as documented and reproduces the submitted outputs".
- After the answers release, score the locked outputs on the automatic measures only; nothing in the answers may change
  the outputs; report measurements as they come out.

## Where everything is

| What | Path |
|---|---|
| Released inputs (original, untouched) | `/home/rime/vedant/outputs/` (`TEAM_3089_inputs.zip` unpacked; seed `20261203`) |
| Guidelines and report (copy of `/home/rime/vedant/report`) | `/mnt/HDD/rime/vedant-repos/report/`: `org-guidelines/` (problem statement, `Rime EndTerm Submission Guidelines.pdf`, `Rime End-Term Instructions for Teams.pdf`, Q&A), `final-report/` (branch `report`) |
| Working folder per instructions (`corpus/` next to the package) | `/mnt/HDD/rime/endterm_work/` (corpus from the Drive link, 2.09 GB, all Part 4 paths verified) |
| Code used for the run | `/mnt/HDD/rime/vedant-repos/frozen/`, branch `endterm-run` (pushed to origin) |
| Outputs, evidence, viewer, this file | `/mnt/HDD/rime/vedant-repos/outputs/`, branch `outputs` (orphan, pushed to origin) |
| Run folders (raw, before copying) | `/mnt/HDD/rime/p1run/`, `p2run/`, `p3run/`, `p4run/` (all under `/mnt/HDD/rime/`) |
| Checkpoints | v1 `/mnt/HDD/rime/p1p2/exp/v1/checkpoint-600`, voice-gain baseline `/mnt/HDD/rime/p1p2/exp/baseline/checkpoint-600` (hashes match `freeze.txt`) |
| Envs (under `/mnt/HDD/rime/venvs/`) | `part3` (Part 3 main: transformers 4.57.6, peft 0.22.0, bitsandbytes, torchaudio 2.8), `p2-omnivoice` (voice), `rime-inter-iit` (Part 1 sampling, Part 4, ASR), `viewer` (Streamlit, gdown) |

## Code branch `endterm-run` (frozen `43128ae` + new files only)

`git diff --stat 43128ae endterm-run` lists only these 6 files; no frozen file is modified. `RUN_ENDTERM.md` on that
branch has the exact commands for all four parts.

| New file | Why |
|---|---|
| `Part3/infer_frontend_guarded.py` | Released reply `2259/hien_045` ("H.No. 2/14") crashed the frozen date rule and stopped the whole Part 3 run. The wrapper runs the frozen `infer_frontend.py` but leaves an invalid d/m unchanged. The other 49 rewrites are identical to the frozen code's (`evidence/part3/identical_check.txt`). |
| `Part-2/convert_voice_test.py` | Part 1 voice-test inputs -> layout of frozen `build_dev.py --voice-test` |
| `Part-2/convert_test_items.py` | Part 2 `items.csv` -> per-team folders for frozen `build_dev.py --test-sets` |
| `Part3/convert_replies.py` | `pooled_id`->`id`, `language_pair`->`pair` for frozen `prepare_inputs.py` |
| `Part4/convert_clips.py` | `pooled_id`->`clip_id`, `corpus_audio`->`audio_path`, `corpus_reference_audio`->`reference_audio_path` for frozen `evaluate.py` |
| `RUN_ENDTERM.md` | Exact commands, the reasons above, output names |

All conversions only rename columns or split files; texts, items and order are unchanged and each script asserts it.
They are needed because the released CSVs use other column names than our frozen code and bare IDs repeat across teams.

## Outputs (all done)

```
outputs/                          = content of outputs.zip (build: bash make_outputs_zip.sh -> outputs.zip, outputs_hash.txt)
  part1/pairs/                    part1_sampled_pairs.csv (pipeline column) + audio/{pipeline,baseline}/<pair_id>.wav, 200 + 200
  part1/voice/{system,baseline}/  <team>/<item>.wav, 30 + 30 (speaker 1960/t03; system = v1, baseline = voice-gain baseline)
  part2/{system,baseline}/        <team>/<item>.wav, 75 + 75 (system = v1 fine-tune, baseline = stock OmniVoice c5fdb5cc)
  part3/{system,baseline}/        <team>/<item>.wav, 50 + 50 (speaker 5709/spk2; same v1 voice, frontend differs)
  part4/{system,baseline}_scores.csv   3,720 clips x 3 criteria; predicted_word on the 1,902 minimal-pair clips
evidence/part{1,2,3,4}/           conversions, run scripts and logs, prompts, Part 3 rewrites, identical-output check
viewer.py                         Streamlit viewer (Part 1 voice, Part 1 pairs, Part 3)
```

Every part checked against the released ID lists: Part 1 (400 pairs + 30/30), Part 2 (75/75), Part 3 (50/50 + 50/50),
Part 4 (3,720 x 3 criteria, numeric scores, valid minimal-pair words, both files).

## outputs.zip (built 4 Dec 22:30, not submitted)

- 713 files, 168 MB; SHA-256 `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380` (`outputs_hash.txt`).
- Built from `outputs` commit `e3372f7`; every file byte-identical to `outputs/`. Copies here and in `/mnt/HDD/rime/endterm_work/`.
- If anything changes (judges' answer, a discrepancy found below), regenerate through code, rebuild, and record the new
  hash before submitting. The submitted hash locks the zip.

## Next: automatic-score checks on the outputs (before the noon lock)

Goal: find discrepancies (failed or silent clips, wrong language, truncation, a system much worse than its baseline,
anything that would score as missing) while there is still time to fix them through code. Only measure; never edit
outputs by hand. Use the official tools and text normalisation (NFC, lowercase, no punctuation, collapsed whitespace)
and Appendix A bootstrap CIs (1,000 replicates, endpoints at zero-based positions 24 and 974).

| Part | What can be measured now (no answers needed) | Needs the answers release |
|---|---|---|
| All audio | duration, silence share, clipping, sample rate (>= 24 kHz) for every WAV; flag clips under 1 s, mostly silent, or much longer than the text | - |
| 1 | Appendix A selection of the 200 + 200 pairs re-derived from the seed; every audio hash vs the frozen manifests; voice test: Maithili CER (IndicConformer, MMS) and WavLM-SV similarity to `1960/t03`, system vs voice-gain baseline (as in `Part-2/finetune/maithili_eval.py`) | nothing (no answers for Part 1) |
| 2 | WavLM-SV (`microsoft/wavlm-base-plus-sv`) similarity to each enrollment clip; Whisper-large-v3 CER with the language set to the target, system vs baseline, paired bootstrap | the official ratios divide by the 75 reference recordings |
| 3 | ASR (IndicConformer) of both systems: residual digits, wrong script, translated replies, empty or truncated audio; rewrites compared side by side (viewer) | facts and names need the accepted readings |
| 4 | Score ranges and distributions per criterion and language; minimal-pair agreement between ours and the baseline; share of `unclear` | agreement and word identification need the listener ratings (not released) and clip metadata |

Write the measurements to `evidence/` (for `evaluation.zip`). Existing scorers to reuse: `Part-2/midterm phase-2/eval2.py`
(WavLM-SV, Whisper CER, paired bootstrap), `Part-2/finetune/maithili_eval.py`, `Part3/transcribe.py` + `score.py` +
`mixed_lang.py`, `Part4/score.py` (after answers).

## Open items

1. Judges (Discord): asked to approve the input conversions (Parts 1-4) and the Part 3 wrapper, and whether Part 4
   non-minimal-pair rows need `unclear` in `predicted_word` (currently empty, as the frozen evaluator writes). If they
   want `unclear`, add a small post-freeze wrapper that fills it, regenerate, rebuild the zip.
2. `endterm-run` and `outputs` pushed to origin (4 Dec). Repo must stay private: outputs contain other teams' inputs
   and clones of pooled speakers' voices, so never publish.
3. `code.zip` = `git archive` of `endterm-run` (frozen + new files). `evaluation.zip` = `evidence/` + the measurements.
4. Final report draft: `/home/rime/vedant/report/final-report` (copy in `/mnt/HDD/rime/vedant-repos/report/final-report`), branch `report`, committed `69a0144`, not pushed. Edit one of the two, not both.

## Other context

- Viewer: http://10.0.205.141:8599 (LAN only; or `ssh -L 8599:localhost:8599 rime@10.0.205.141`). Restart:
  `cd /mnt/HDD/rime/vedant-repos/outputs && /mnt/HDD/rime/venvs/viewer/bin/streamlit run viewer.py --server.port 8599 --server.address 0.0.0.0`
- `main` on GitHub has two post-freeze commits by Daksh (old `rime_track1_part1_maithili/` with an 8,346-clip manifest).
  The frozen manifest is v1 (4,338 clips, `d0b904cd...`); build `code.zip` from `endterm-run`, not `main`.
- `origin/output` (Daksh, `5098e8a`, `TEAM_3089_outputs/part1/`; deleted from origin 4 Dec, kept locally as `backup/daksh-output`) was NOT the same Part 1 sample as `outputs`. Baseline
  200 pairs: identical (ids, order, transcripts, audio bytes). Pipeline 200: 83 differ, because he sampled from his
  post-freeze 8,346-clip manifest (`rime_track1_part1_maithili/`); all 200 of ours come from the frozen v1 manifest
  (`d0b904cd...`). The 317 shared pairs are byte-identical. Submit `outputs`, not `output`.
- The GPU (RTX 5090, 32.6 GB) is shared with other teams' jobs. The Part 3 baseline (`sarvam-m` 4-bit) needs ~15 GB free;
  with less, bitsandbytes refuses to load (`/mnt/HDD/rime/p3run/retry_baseline.sh` waits for memory and retries).
- The internet link here is ~11 MB/s; Hugging Face Xet downloads stalled, plain HTTP (`HF_HUB_DISABLE_XET=1`) works.
- In shell commands, do not `pkill -f <pattern>` with a pattern that also appears in your own command line: it kills
  the shell running it. Kill by PID from `ps` instead.
