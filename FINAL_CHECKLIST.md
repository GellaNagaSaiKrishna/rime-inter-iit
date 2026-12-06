# Final submission checklist (Team 3089, Track 1)

State on 6 Dec 2026. Outputs are locked (`IIT_3089.zip` submitted with `outputs.zip`, hash `9aa66254...`).

Deadline for the end-term upload: **confirm with the team / judges** (the guidelines PDF still shows 4 Dec).

Upload one archive named `3089_endterm.zip` with exactly these seven components and nothing else (extra files are
penalised). Confirm the name and whether a password is needed: the portal guidelines PDF says
`<teamcode>_<companyname>.zip` with a password, while the outputs lock used `IIT_3089.zip` without one.

```
3089_endterm.zip
  report.pdf  code.zip  outputs.zip  evaluation.zip  data_manifest.csv  demo.mp4  summary.md
```

## Remaining work plan (handoff, 6 Dec 2026 evening)

Work in `/mnt/HDD/rime/vedant-repos/*` only (`report`, `outputs`, `frozen`), never in `/home/rime/vedant/*`. Commit as
Vedant with concise conventional messages, no description, no attribution. Push only when the user asks. Report
text: no semicolons, follow `report/final-report/AGENTS.md`, compile with
`export PATH=/mnt/HDD/rime/texlive/bin/x86_64-linux:$PATH; latexmk -lualatex main.tex`, inspect every page.
Build the final files in `/mnt/HDD/rime/submission/` (already holds `code.zip`).

Done so far: outputs locked and audited; reruns reproduce Parts 1-3; Part 2 end-term scoring with Appendix A CIs;
Part 4 label-free metadata checks; Part 2 post-hoc run with the Part 3 frontend; `code.zip` built and tested
(`evidence/checks/code_zip_build.txt`); report merged, rewritten (humanizer pass, no semicolons) and pushed
(`report` at `a2ba679`); the report review against the guidelines is in progress in this session.

**Status, 6 Dec 2026 night.** `/mnt/HDD/rime/vedant-repos/submission/` holds six of the seven files: `code.zip`
(rebuilt on the submitted freeze commit `6d29ef3`, `543ca878...`), `outputs.zip` (hash checked), `evaluation.zip`, `data_manifest.csv`, `demo.mp4` (3:31),
`summary.md`. Only `report.pdf` is missing. `bash make_endterm.sh` rebuilds `evaluation.zip`, `data_manifest.csv` and
`summary.md` from `evidence/` and `submission_src/` and checks every file. After copying the final report to
`submission/report.pdf`, run `ARCHIVE=<name> ZIP_PASSWORD=<pw> bash make_endterm.sh --final` (password optional). It
writes the archive to `/mnt/HDD/rime/vedant-repos/` and verifies it in a clean folder.

- Task 2: Arpit's file was not found, so `tab:p3official` has no evidence in `evaluation.zip` yet.
- Task 3: all three weight links work from a fresh unpack of `code.zip` (`fetch_checkpoints.sh`, `fetch_adapter.sh`), and
  every file matches the frozen hashes (v1 `1ed31220...`, voice-gain baseline `1c584cae...`, Part 3 LoRA `3f2d51df...`). README has setup and one command per part, but
  does not point to `RUN_ENDTERM.md` (README is frozen, left unchanged).
- Task 4: also includes `part2_language_id_checks/` (p(target) and wrong-language rows of `tab:p2test`) and the
  Part 4 `summary_ci.csv`.
- Task 5: added one row for the organizers' end-term inputs (8.80 h, 7.64 h of it Part 4). The report now uses 18.06 h
  for the baseline manifest everywhere (18.44 h only remains in frozen Part 1 dev tables inside `code.zip`).
- Task 6: rewritten with the report's current numbers, 601 words, one A4 page at 11 pt.

| # | Task | Inputs / how | Done when |
|---|---|---|---|
| 1 | Confirm deadline, archive name (`3089_endterm.zip` vs `<teamcode>_<companyname>.zip`) and password | ask the user / judges | written at the top of this file |
| 2 | Arpit's Part 3 official-reply proxy (Table `tab:p3official`) | only if he provides his results file: add it to `evaluation.zip` under `part3_official_reply_proxy/`; otherwise leave it out | his file in the zip, or skipped |
| 3 | `code.zip`: check README weight links (OmniVoice v1, voice-gain baseline, Part 3 LoRA) download and match `freeze.txt` hashes; README has setup + one command per part | `frozen` (`endterm-run`) README.md, Part3/README.md, Part-2/finetune/fetch_checkpoints.sh | links verified; rebuild `code.zip` only if `endterm-run` changed (command in `code_zip_build.txt`) |
| 4 | `evaluation.zip`: only what the guidelines require ("measurements, the evidence for the automatic measures, and any additional comparisons") and what we have, no run logs, rerun checks or audio | required: `evidence/part2/scores_endterm/` (`summary.csv`, `points.json`, `per_item.csv` with transcripts and per-item CER, `command.sh`, `run.log`). Additional comparisons cited in the report, results only: `evidence/part2/frontend_posthoc/` (`README.md`, `digit_split.csv`, `scores_vs_v1/`, `scores_vs_stock/`, `commands.sh`) `evidence/part4/metadata_summary/` (`summary.csv`, `summary_ci.csv`, `summary.json`, `analyze.py`, `run.log`) and `evidence/part4/dev_ci/` (`*_ci.csv`, `*_ci.py`, `naturalness_ci.log`; the Table 8 CIs). Lay it out as `evaluation/part2_automatic_measures/`, `evaluation/part2_posthoc_frontend/`, `evaluation/part4_label_free_checks/`, `evaluation/part4_dev_cis/`, plus a short `README.md` mapping each folder to the report table it supports | zip built in `submission/`, contents listed |
| 5 | `data_manifest.csv`: final review of the 14 rows (sources, licences, hours) against what the report says | `frozen/data_manifest.csv`; copy to `submission/` | hours match the report (7.56, 18.06, 7.39, 2.83, MANGO 2.5 h, ...) |
| 6 | `summary.md`: add end-term results in plain language, keep to one page | `frozen/summary.md` has dev numbers only; add Part 2 official 3.446 vs 3.474 of 3.5 (on par), Part 3 official-reply proxy +0.27 [0.19, 0.36], Part 4: frozen naturalness head agrees 0.39 (Hindi) and 0.76 (Tamil) with listeners on dev, not the 0.41 and 0.77 in the current draft; end-term check: minimal pairs 0.75/0.67 vs 0.72/0.59, naturalness did not separate human from TTS in Hindi; write the final copy to `submission/summary.md` | one page, one example, final numbers |
| 7 | `demo.mp4` | being built on branch `demo` (Sai Krishna, `demo/video/build.py`); plan in `demo.md` | at most 4:00, consented voice, Maithili + mixed reply each next to baseline, one failure; copied to `submission/` |
| 8 | `report.pdf` | after the review fixes: final build of `report/final-report/main.pdf`, copy to `submission/report.pdf` | 8 + 4 pages, clean log, all numbers in `results.csv` |
| 9 | `outputs.zip` | copy `/mnt/HDD/rime/vedant-repos/outputs/outputs.zip` unchanged | `sha256sum` = `9aa66254...0320380` |
| 10 | Final archive | zip exactly the seven files from `submission/` | unzip in a clean folder: seven files, nothing else, outputs hash matches |
| 11 | Upload and finalize on the portal before the deadline | user | confirmation email |
| 12 | Slides for the in-person final | format pending | |

## Marks breakdown (problem statement, Scoring)

Total 100: mid-term 30 (done), final 60, presentation 10. Judged criteria get a 0-4 score per judge against the
anchors; points = average score / 4 x weight. Results are computed: weight x a share from 0 to 1.

| Item | Criterion it feeds | Points | Top anchor (score 4) / formula |
|---|---|---|---|
| `outputs.zip` (+ `evaluation.zip` for our automatic measures) | Results (computed) | 20 | 5 per part, see below. Outputs that are edited or do not match the locked hash lose all 20 |
| `report.pdf` | Novelty and depth: lead part (Part 2) | 14 | A new method or insight explored in depth; a clearly explained negative result can reach 4 |
| `report.pdf` | Novelty and depth: rest of the system | 6 | Meaningful adaptations across the rest, all working in one system |
| `report.pdf` + `evaluation.zip` | Rigour | 10 | Controlled comparisons for every part, ablations, errors by category, CIs, honest limits. No controlled comparison for the lead part caps it at score 1 (2.5 points) |
| `code.zip` | Reproducibility | 10 | Runs as documented, and the frozen system reproduces the submitted outputs (score 2: runs after fixes; 0: does not run) |
| Final presentation (in person) | Final presentation | 8 | Clear, shows deep understanding, answers questions well |
| `summary.md` | summary.md | 2 | A non-specialist could explain what we built and found, with one concrete example |
| `demo.mp4` | No points of its own | - | Required component (missing or extra files are penalised); judges hear the system next to its baseline |
| `data_manifest.csv` | No points of its own | - | Required component; shows every source is licensed and the Part 1 data rules were followed |

Results, 5 points per part (computed from `outputs.zip`; a part with a missing output scores 0):

| Part | Measure | Points | Formula | Who scores |
|---|---|---|---|---|
| 1 | Pipeline precision | 2.5 | 2.5 x precision of our 200 pairs | Listeners |
| 1 | Voice | 2.5 | 2.5 x (mean CMOS + 3) / 6 vs teams 5624, 9309 | Listeners |
| 2 | Speaker similarity | 2 | 2 x our similarity / reference recordings', at most 2 | Us (WavLM-SV), verified by judges |
| 2 | Intelligibility | 1.5 | 1.5 x (1 - our CER) / (1 - reference CER), 0 to 1.5 | Us (Whisper CER), verified by judges |
| 2 | Naturalness, pronunciation | 0.75 + 0.75 | 0.75 x (mean CMOS + 3) / 6 each vs teams 3962, 1960, 5709 | Listeners |
| 3 | Facts and names | 3 | 3 x share of facts and names heard correctly | Listeners |
| 3 | Mixed-language reading | 2 | 2 x share of listeners passing all three questions | Listeners |
| 4 | Agreement with listeners | 3 | 3 x our Spearman / human reference, 0 to 3 | Organizers |
| 4 | Word identification | 1 | 1 x accuracy of `predicted_word` | Organizers |
| 4 | Pairwise ranking | 1 | 1 x pair-order accuracy | Organizers |

Ties: fewer total GPU-hours ranks higher, so report them accurately.

## 1. outputs.zip

- [x] Locked and submitted; audit passes (`evidence/checks/audit_outputs.txt`)
- [ ] Put the exact locked file in the final archive; check `sha256sum outputs.zip` = `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380` just before zipping. Never rebuild it.

## 2. code.zip (reproducibility, 10 points)

Build: `git archive` of branch `endterm-run` (frozen `43128ae` + 8 new files), not `main`.

- [x] Frozen source, `freeze.txt`, `RUN_ENDTERM.md` (commands for all four parts)
- [x] Pinned dependencies: `pyproject.toml` + `uv.lock`, `Part1/requirements.txt`, `Part3/requirements.txt`
- [x] Both Part 1 manifests, complete and unchanged (hashes match `freeze.txt`)
- [x] Part 3 frozen baseline prompt (`Part3/prompt_appendix_c.txt`)
- [x] Reruns reproduce outputs: Parts 1-3 byte-identical (`evidence/part*/rerun_check.txt`)
- [x] Check every weight download link in `README.md` / `Part3/README.md` still works and matches the frozen hashes (OmniVoice v1, voice-gain baseline, Part 3 LoRA)
- [x] Check README has setup steps and one command per part that reproduces its headline result
- [ ] Optional: add the input-format table to `RUN_ENDTERM.md` (Parts 1 and 4 conversions restore the pre-freeze contract; Parts 2 and 3 had no column spec)
- [x] Check the archive has no secrets (`.env`), personal or institute names, data or audio; decide whether `midterm-report/`, `one-week-report/`, `org-guidelines/` stay in (left out with other docs; first name remains in frozen paths and `Part-2/step3/labels.csv`; see `evidence/checks/code_zip_build.txt`)
- [x] Build `code.zip` and test it: unpack in a clean folder, follow the README for one part (`/mnt/HDD/rime/submission/code.zip`; Part 2 scoring reproduced byte for byte)

## 3. evaluation.zip (measurements and evidence)

- [x] Run evidence for Parts 1-4 (`evidence/part*`), Appendix A check, rerun checks, outputs audit
- [x] Answers package received 6 Dec 2026, IDs checked (`evidence/answers_manifest.txt`)
- [x] Part 2 speaker similarity (WavLM-SV) and intelligibility (Whisper-large-v3 CER, NFC, lowercase, no punctuation, collapsed whitespace), system and baseline, each language, with Appendix A bootstrap CIs (keys `part2_speaker_similarity/<lang>`, `part2_intelligibility/<lang>`, 1,000 replicates, positions 24 and 974); per-item values, transcripts, logs (`evidence/part2/scores_endterm/`, `Part-2/score_endterm.py`)
- [ ] Optional: Part 3 ASR check of facts against accepted readings; Part 4 scores by `system_id` and pairwise order from clip metadata (own analysis, not official)
- [ ] Any commercial API comparison: provider, model/version, settings, run date, returned outputs
- [ ] Build `evaluation.zip` = `evidence/` + measurements

## 4. report.pdf (rigour, novelty, part of results)

Source: `/home/rime/vedant/report/final-report`, branch `report` (last commit `69a0144`, not pushed). No LaTeX on the server: compile on Overleaf.

- [x] Appendix "Reproduction checks" paragraph committed
- [x] Part 3 date-rule wrapper and input conversions disclosed (Part 3, "Locked outputs and a disclosed deviation"; Part 4 "End-term run")
- [ ] End-term results for every part with 95% CIs next to baselines: Part 2 automatic measures once answers arrive; listener measures as the organizers release them
- [ ] Pareto frontier of quality against model size and compute for each model (required; not in the report yet)
- [ ] Compute figures complete: GPU type, total GPU-hours including failed runs and baselines, hours of audio (partly in `06_discussion.tex`)
- [ ] Lead part (Part 2): controlled comparison present (without it, rigour is capped at 2.5 of 10)
- [ ] Ablations and errors by category for every part; honest limits
- [ ] Limits: at most 8 pages main content (references excluded) + 4 pages appendix; double-column conference format

## 5. data_manifest.csv

- [x] Exists in the code repo (14 sources, licences, hours)
- [ ] Review against everything used in the final systems and baselines (Vaani Maithili, FLEURS replay set, Part 3 training data, Part 4 sources, pooled test sets); hours correct

## 6. demo.mp4 (at most 4 minutes)

- [ ] Not made yet. Show one cloned voice of a speaker who agreed to the demo (written consent), speaking Maithili and reading a mixed-language agent reply, each next to the baseline, plus one failure that remains

## 7. summary.md (presentation, 2 points)

- [x] Draft exists (`summary.md` in the code repo, 540 words)
- [ ] Check it fits one page, is plain language for a non-specialist, has one example, and uses final numbers

## Also

- [ ] Presentation slides for the in-person final (format pending)
- [ ] Judges' replies still open: Part 3 date-rule wrapper, input conversions, empty `predicted_word` on non-minimal-pair Part 4 rows (outputs are locked, so these only affect what the report says)
- [ ] Final check: unzip `3089_endterm.zip` in a clean folder, confirm seven files, `outputs.zip` hash, nothing else
