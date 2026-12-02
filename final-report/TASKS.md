# Final Tasks by Part

Deadline: 4 Dec 2026, 11:30 PM IST. Freeze, input release, outputs lock and answers release dates are pending from the organizers (asked on Discord).

Order: merge code, freeze, run on released inputs, lock outputs, score automatic measures, finish report.

## Shared

Code (one frozen commit on `main`):
- `part-2` and `part-2-midterm` are already in `main`. Nothing to merge.
- Merge `part3` (8 commits ahead of `main`).
- Merge `daksh/rime-track1-part1-maithili` (4 commits ahead, 143 files, about 51k lines). Check it for data files, audio, secrets and the IIT name before merging.
- `report` stays separate and does not go into `code.zip`.
- One `README.md` with setup steps and one command per part that reproduces its headline result.
- Pinned dependencies (`pyproject.toml` + `uv.lock`).
- Shared Appendix A code: SHA-256 selection and bootstrap (1,000 replicates, exact keys), used by every part.
- Model weights behind a download link that matches the frozen hashes, with no IIT name in the link or account.
- `freeze.txt`: commit hash, checkpoint SHA-256s, commands and seeds for every system and baseline, plus both Part 1 manifest hashes.

Other deliverables:
- `data_manifest.csv`: every source, licence, hours.
- `demo.mp4` (at most 4 min): cloned voice speaking Maithili and reading a mixed reply, each next to the baseline, plus one failure.
- `summary.md`: one page, plain language, one example.
- Presentation slides (in person; format pending).

Report (shared sections):
- `00_abstract.tex`, `01_introduction.tex`: update to the final system.
- `06_discussion.tex`: results summary, GPU type, total GPU-hours (failed runs and baselines included), hours of audio, Pareto frontier, limits.
- `07_appendix.tex`: overflow from each part.

## Part 1: Data from Almost Nothing (Daksh)

Code and system:
- Finish the filter (ASR gating, acoustic thresholds) and freeze `pipeline_manifest.csv`.
- Build `baseline_pipeline_manifest.csv` with the 7 prescribed steps, no other change.
- Both manifests: stable `pair_id`, transcript, audio path, audio SHA-256, sorted, no duplicate audio.
- With Part 2: train our voice on the pipeline manifest, and the voice-gain baseline on the baseline manifest, with everything else identical.

Outputs:
- 200 sampled pairs from each manifest, labelled by pipeline.
- 30 seed-picked sentences in the pooled speaker's voice, from our system and the voice-gain baseline.

Report:
- X.1: gap in filtering crowd-sourced low-resource speech, hypothesis.
- X.2: filter stages, Maithili orthography used (published or our own), thresholds and why.
- X.3: baseline manifest, controlled comparison (same TTS recipe on data before and after the filter), error categories (Hindi speech, noise, transcript mismatch).
- X.4: precision on a larger audit than the mid-term's 11 pairs, with CI; hours kept; voice-gain result; remaining failures.

Questions for the owner:
- Which filter stages are final, and are the manifests ready to freeze?
- How many pairs and hours are in the pipeline manifest?
- How many pairs can you audit for dev precision before the freeze?
- Which orthography do the transcripts follow?
- What do you need from Part 2 to run the voice-gain comparison?

## Part 2: My Voice, My Languages, lead part (Sai Krishna, Krish, Param, Yashvardhan)

Code and system:
- Final cloner: maya2-native base with language removed from the speaker embedding, plus any improvement from the mid-term plan (language-adversarial adapter).
- Add Maithili using Part 1 data.
- Freeze the adaptation procedure so it runs automatically for a new speaker.
- Keep the pre-Part-3 checkpoint and hash it for the Part 3 baseline.

Outputs:
- Every reference sentence of every pooled speaker except ours, in hi, ta and en, from our system and the maya2-native baseline.

Report (2.4 pages, carries 14 points of novelty):
- X.1: gap in cross-lingual cloning for Indian languages, hypothesis, why removing language from the speaker embedding should work.
- X.2: the route and why it works; choices (checkpoint, adaptation, decoding).
- X.3: controlled comparison (same base with and without our conditioning), ablations, error categories (wrong accent, speaker drift, unintelligible words).
- X.4: speaker similarity and intelligibility with CIs next to the baseline, dev proxies for naturalness and pronunciation, the similarity cost and what reduced it, remaining failures.

Questions for the owners:
- What is the final method, and what changed since the mid-term?
- Is Maithili fine-tuning on Part 1 data done or planned, and by when?
- Which checkpoint will be frozen?
- Which ablations will you run, and do you have results yet?
- How many GPU-hours have been used so far, including failed runs?

## Part 3: Say It Right (Arpit)

Code and system:
- Learned contribution with trained or fine-tuned weights. The current rules-only frontend does not count on its own.
- Every LLM that generates training data must be open, with its checkpoint, prompt and settings frozen and its size recorded.
- Baseline: `sarvamai/sarvam-m` at the pinned revision, 4-bit or higher, Appendix C prompt unchanged, read by the pre-Part-3 voice checkpoint.

Outputs:
- 25 seed-picked replies per pair (hi-en, ta-en) in the pooled speaker's voice, from our system and the baseline.

Report:
- X.1: gap (normalisation models do not cover code-mixed Indian agent text), hypothesis.
- X.2: model, training data and generation, choices.
- X.3: controlled comparison (same voice system with prompted LLM, rules-only and learned frontend), error categories (amount, date, time, ID, name, wrong script, wrong language).
- X.4: facts and names and mixed-language reading (dev) next to the baseline with CIs, the Tamil-English regression from the mid-term, and optionally model size, inference settings and time to first audio.

Questions for the owner:
- Which model are you training, on what data, and when does training finish?
- Which LLM generated the training data, and what is its size?
- Does the frontend change the voice system's weights?
- Is the Tamil-English drop from the mid-term (0.363 to 0.317) fixed?

## Part 4: Judge Without a Jury (Pratham)

Code and system:
- Command-line evaluator that reads the manifest CSV contract and writes `clip_id`, `criterion`, `score`, plus `predicted_word` for minimal pairs.
- All three criteria: naturalness (ridge on frozen wav2vec2), pronunciation and speaker similarity.
- Baseline evaluator returning the same fields: UTMOS, Whisper CER and string match, WavLM-SV.
- After answers are released, compute agreement with listeners, word identification and pairwise ranking with bootstrap CIs, for `evaluation.zip`.

Outputs:
- Score CSVs on every other team's clips, from our evaluator and the baseline.

Report:
- X.1: gap (MOS predictors trained on non-Indian speech; ASR language models hide contrast errors), hypothesis.
- X.2: method per criterion, choices.
- X.3: controlled comparison (same evaluator with the contribution removed or replaced on the same audio), error categories; TTS systems in our test set, with commercial APIs attributed.
- X.4: agreement, word identification and pairwise ranking per criterion and language with CIs, next to the baseline, and remaining failures.

Questions for the owner:
- Are pronunciation and speaker-similarity scorers ready beyond the baseline?
- Is the CLI tool running end to end on our own test set?
- Which dev data gives listener ratings for pronunciation and speaker similarity?
- Who on Part 2 can supply the TTS outputs you need for checks?
