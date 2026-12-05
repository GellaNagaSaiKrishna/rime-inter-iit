# Understanding

I am writing this md file to check what my thoughts on submission of outputs. The inputs they have given are in working dir `/mnt/HDD/rime/endterm_work`.

## Part 1

We have given the 30 maithli sentences from 3 teams (5624, 9309 (OPP) & 3089 (Us)). We have to generate 30 clips from our baseline system (omnivoice trained on baseline manifest) & pipeline system (trained on pipeline manifest) in the given speaker voice.

Baseline manifest: Part1/references/original/baseline_artifacts/baseline_pipeline_manifest.csv
Pipeline manifest: Part1/outputs/manifests/pipeline_manifest.csv

1. 200 pairs from baseline + pipeline manifest
2. 30 + 30 clips from baseline + pipeline system

[x] Rerun gives same output

## Part 2

We need to run baseline and frozen system on 75 items. 3 teams (3962, 1960 and 5709) and us will compete for CMOS of naturalness and pronunciation. 

1. 75 clips from baseline + system

> The reference recordings that the automatic measures divide by are not released at this stage. They arrive with the answers.

[x] Rerun gives same output

## Part 3

We're given 50 replies, need to make basline rewrite and our rewrite read the same with part 2 system in the given voice.

> The accepted readings against which facts and names are judged are not released at this
stage. They arrive with the answers. 

[x] rerun gives same output (system and baseline rewrites identical; evidence/part3/rerun_check.txt)

## Part 4

We're given 3,720 clips from 14 teams (Hindi 1,863, Tamil 1,857), need to score each one on 3 criteria (naturalness, pronunciation, speaker similarity) with our frozen evaluator and the baseline evaluator. Every clip has a reference audio for speaker similarity.

| Language | Minimal-pair clips | Other clips | Total |
|---|---|---|---|
| Hindi | 950 | 913 | 1,863 |
| Tamil | 952 | 905 | 1,857 |
| Total | 1,902 | 1,818 | 3,720 |

Minimal-pair clip = has a `target_word` and a `contrast` (e.g. भात vs बात); the evaluator must also write `predicted_word` (target, contrast or `unclear`). Other clips leave `predicted_word` empty.

1. 3,720 x 3 = 11,160 rows from baseline + system (`part4/{system,baseline}_scores.csv`)
2. `predicted_word` filled for all 1,902 minimal-pair clips (system says `unclear` on 7, baseline on 179)

> The clip metadata (`clip_metadata.csv`: `clip_id, system_id, text_id`, i.e. which TTS system or human made each clip, and which clips share the same text) is not released at this stage. It arrives with the answers. Listener ratings (`ratings.csv`) and heard words (`heard_words.csv`) stay with the organizers, so the official Part 4 scores come only from them.

[x] rerun gives same output (not run; code has no sampling, seed 0, greedy Whisper, so it should)

## Outputs lock checklist (deadline 5 Dec 2026, 12:00 noon IST, confirmed with judge)

Done:
- [x] All outputs generated with frozen code: Part 1 (400 pairs + 30/30 voice), Part 2 (75/75), Part 3 (50/50), Part 4 (2 x 11,160 rows)
- [x] Reruns reproduce outputs: Parts 1-3 byte-identical, Part 4 by code reading (`evidence/part*/rerun_check.txt`)
- [x] Part 1 400 pairs match an independent Appendix A draw (`evidence/part1/appendix_a_check.txt`)
- [x] Rules audit of the zip passes: names `<team>/<item>`, counts, 24 kHz audio, no silent clips, Part 4 columns and values (`evidence/checks/audit_outputs.txt`)
- [x] `outputs.zip` built, SHA-256 `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380` in `outputs_hash.txt`, zip == `outputs/`
- [x] Branches `outputs` and `endterm-run` pushed; Daksh's `output` branch removed
- [x] Corpus on Drive unchanged for us (checked 5 Dec): `UPLOAD_TO_DRIVE.zip` re-downloaded, same SHA-256 `52cb1f82...` as our copy, same 4,662 files as `endterm_work/corpus/`. New `changes/` folder has 7 zips for Track 2 teams only (2477, 4389, 6621, 6739, 7532, 7882, 9786), each just `captioner/clips.csv`, `generator/descriptions.csv`, `selection.json`; nothing for Track 1, so outputs stay as they are

Remaining:
- [ ] Judges: does Part 4 need `unclear` in `predicted_word` for the 1,818 non-minimal-pair clips (now empty)? If yes: post-freeze wrapper, regenerate both Part 4 CSVs, rebuild zip, new hash (~15 min, no GPU). If no answer by ~11:00, submit as is.
- [ ] Judges: approval of the input conversions (Parts 1-4) and the Part 3 date-rule wrapper (asked on Discord, no answer yet; doesn't block the lock)
- [ ] Submit `outputs.zip` + `outputs_hash.txt` on the official link before 12:00 noon
- [ ] After submitting: never rebuild or touch `outputs.zip` (rebuilding can change the hash even with the same files); keep the submitted copy for the end-term upload

## Answers: what is released and why it can't be used for tuning

"Answers" = hidden data needed to score a measure. Only 2 of the 11 measures are computed by us (Part 2 speaker similarity and intelligibility); listeners score the rest. Part 3 and 4 answers are for our own analysis only.

| Part | Measure | Points | Who scores it | Answers released? | What the answer is |
|---|---|---|---|---|---|
| 1 | Pipeline precision | 2.5 | Listeners check the 400 pairs | No | Nothing: listeners decide |
| 1 | Voice (CMOS vs other teams) | 2.5 | Listeners | No | Nothing |
| 2 | Speaker similarity | 2 | Us (WavLM-SV) | Yes | The 75 real reference recordings; our similarity is divided by theirs |
| 2 | Intelligibility | 1.5 | Us (Whisper CER) | Yes | Same recordings; our CER is compared with theirs |
| 2 | Naturalness | 0.75 | Listeners (CMOS vs opponents) | No | Nothing |
| 2 | Pronunciation | 0.75 | Listeners | No | Nothing |
| 3 | Facts and names | 3 | Listeners write down what they heard | Yes, for own analysis | Accepted readings of each fact, e.g. "₹700" = "saat sau rupaye" |
| 3 | Mixed-language reading | 2 | Listeners (3 yes/no questions) | No | Nothing |
| 4 | Agreement with listeners | 3 | Organizers (our scores vs listener ratings) | Partly | Clip metadata; listener ratings not released |
| 4 | Word identification | 1 | Organizers | Partly | Agreed heard word comes from listeners, not released |
| 4 | Pairwise ranking | 1 | Organizers | Partly | Metadata (e.g. which system made each clip); preferences not released |

Examples:
- Part 2: item `4860/SP2_HI1`, an English-enrolled speaker made to say a Hindi sentence. The answer is a real recording of that person saying it.
- Part 3: reply `8511/hi-en-14` ("... sawa 3 baje ... ₹700 fee ..."). The answer lists which spoken forms of each fact count as correct.
- Part 4: clip `1960/c05a7c141` with target भात (bhaat) vs contrast बात (baat). The metadata describes the clip.

How tuning is prevented (order of events):
1. Freeze: `freeze.txt` fixes the code commit and the SHA-256 of every checkpoint and manifest. The system can't change after this.
2. Inputs + seed released: run the frozen system once per input; no choosing between generations.
3. Outputs lock: submit the SHA-256 of `outputs.zip` (ours `9aa66254...`). This fingerprints every byte of every output.
4. Answers released: only now can we see the reference recordings.
5. End-term: upload `outputs.zip`. If its hash differs from step 3 by even one byte, it counts as edited outputs and all results points are lost.

So the answers arrive after the model (step 1) and the outputs (step 3) are fixed. Judges can also rerun the frozen code and check it reproduces the locked outputs, so a different model can't be swapped in.
