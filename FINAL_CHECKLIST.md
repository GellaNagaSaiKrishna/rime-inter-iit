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

## 1. outputs.zip

- [x] Locked and submitted; audit passes (`evidence/checks/audit_outputs.txt`)
- [ ] Put the exact locked file in the final archive; check `sha256sum outputs.zip` = `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380` just before zipping. Never rebuild it.

## 2. code.zip (reproducibility, 10 points)

Build: `git archive` of branch `endterm-run` (frozen `43128ae` + 6 new files), not `main`.

- [x] Frozen source, `freeze.txt`, `RUN_ENDTERM.md` (commands for all four parts)
- [x] Pinned dependencies: `pyproject.toml` + `uv.lock`, `Part1/requirements.txt`, `Part3/requirements.txt`
- [x] Both Part 1 manifests, complete and unchanged (hashes match `freeze.txt`)
- [x] Part 3 frozen baseline prompt (`Part3/prompt_appendix_c.txt`)
- [x] Reruns reproduce outputs: Parts 1-3 byte-identical (`evidence/part*/rerun_check.txt`)
- [ ] Check every weight download link in `README.md` / `Part3/README.md` still works and matches the frozen hashes (OmniVoice v1, voice-gain baseline, Part 3 LoRA)
- [ ] Check README has setup steps and one command per part that reproduces its headline result
- [ ] Optional: add the input-format table to `RUN_ENDTERM.md` (Parts 1 and 4 conversions restore the pre-freeze contract; Parts 2 and 3 had no column spec)
- [ ] Check the archive has no secrets (`.env`), personal or institute names, data or audio; decide whether `midterm-report/`, `one-week-report/`, `org-guidelines/` stay in
- [ ] Build `code.zip` and test it: unpack in a clean folder, follow the README for one part

## 3. evaluation.zip (measurements and evidence)

- [x] Run evidence for Parts 1-4 (`evidence/part*`), Appendix A check, rerun checks, outputs audit
- [ ] Wait for the answers package (Part 2 reference recordings, Part 3 accepted-reading index, Part 4 clip metadata); not received yet
- [ ] Part 2 speaker similarity (WavLM-SV) and intelligibility (Whisper-large-v3 CER, NFC, lowercase, no punctuation, collapsed whitespace), system and baseline, each language, with Appendix A bootstrap CIs (keys `part2_speaker_similarity/<lang>`, `part2_intelligibility/<lang>`, 1,000 replicates, positions 24 and 974); per-item values, transcripts, logs
- [ ] Optional: Part 3 ASR check of facts against accepted readings; Part 4 scores by `system_id` and pairwise order from clip metadata (own analysis, not official)
- [ ] Any commercial API comparison: provider, model/version, settings, run date, returned outputs
- [ ] Build `evaluation.zip` = `evidence/` + measurements

## 4. report.pdf (rigour, novelty, part of results)

Source: `/home/rime/vedant/report/final-report`, branch `report` (last commit `69a0144`, not pushed). No LaTeX on the server: compile on Overleaf.

- [ ] Commit the unstaged appendix paragraph "Reproduction checks" with a rebuilt `main.pdf`
- [ ] Add a line on the Part 3 date-rule wrapper (one reply, `2259/hien_045`) and the input conversions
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
