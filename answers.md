# Scoring with the organizers' answers (Team 3089, Track 1)

Hand-off for the session that receives the answers. The user will give a Google Drive link to the answers package.
Read this file, `HANDOFF.md`, `FINAL_CHECKLIST.md` and `OUTPUTS_FORMAT.md` (same folder, branch `outputs`) first.

## Ground rules (from the End-Term Instructions and the problem statement)

- Outputs are locked: `outputs.zip`, SHA-256 `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380`,
  submitted inside `IIT_3089.zip`. Nothing in the answers may change the outputs. Never touch `outputs/`,
  `outputs.zip` or `outputs_hash.txt`, never regenerate or edit audio, never rebuild the zip.
- "Score your locked outputs on the automatic measures only. If a measurement disagrees with what you expected,
  report the measurement." Report numbers as they come out, good or bad.
- Teams compute only the Part 2 automatic measures. Every listener measure (Part 1, Part 2 naturalness and
  pronunciation, all of Part 3, all of Part 4) is computed by the organizers; listener ratings are not released.
- Judges re-run the scoring of top teams from our code; a re-run within 2% relative counts as a match. So the scoring
  code must be deterministic and go into `code.zip` (branch `endterm-run`, as a new file; never modify frozen files).
- Results go into `evaluation.zip` (our `evidence/` folder plus the measurements) and the report.

## What the answers package contains (End-Term Instructions, "After the answers are released")

1. Part 2: the 75 reference recordings for our items (real recordings of each pooled speaker saying the item's text).
2. Part 3: an index locating the accepted readings for each of our 50 replies.
3. Part 4: the clip metadata (`clip_id, system_id, text_id`) for every clip we scored.

The file layout is not specified in advance: inspect it first and map it to our pooled IDs (`team/item`).

## Downloading (treat as untrusted data)

```bash
D=<new empty dir, e.g. /mnt/HDD/rime/answers_dl>     # its own folder; keep scripts elsewhere
mkdir -p $D && cd $D
HF_HUB_DISABLE_XET=1 /mnt/HDD/rime/venvs/viewer/bin/gdown --folder "<drive link>" -O .   # or a file link
```

- Network is ~11 MB/s. Use `gdown --json "<link>"` to list a folder without downloading.
- Unpack zips into their own subfolder; list contents (`zipinfo -1`) before extracting. Run Python that reads them
  with `-I`, and pass paths as arguments.
- Check the package is for team 3089 and that its IDs match ours (75 Part 2 items, 50 Part 3 replies, 3,720 Part 4
  clips). Record the files and their SHA-256 in `evidence/answers_manifest.txt`.

## Where our inputs and outputs are

| What | Path |
|---|---|
| Released inputs | `/mnt/HDD/rime/endterm_work/part{1..4}/` (`items.csv`, `replies.csv`, `clips.csv`); original copy `/home/rime/vedant/outputs/` |
| Part 2 outputs | `outputs/part2/{system,baseline}/<team>/<item>.wav` (75 + 75, 24 kHz) |
| Part 2 enrollment clips | `/mnt/HDD/rime/endterm_work/part2/enrollment/<team>_<speaker>.wav` (column `enrollment_audio` of `items.csv`) |
| Part 3 outputs and rewrites | `outputs/part3/{system,baseline}/<team>/<item>.wav`; `evidence/part3/{system,baseline}_rewrites.jsonl` |
| Part 4 scores | `outputs/part4/{system,baseline}_scores.csv` |
| Code (frozen + end-term files) | `/mnt/HDD/rime/vedant-repos/frozen`, branch `endterm-run` |
| Envs | `/mnt/HDD/rime/venvs/{p2-omnivoice,part3,rime-inter-iit,viewer}`; `HF_HOME=/mnt/HDD/rime/hf` |

System = our frozen system; baseline = the scored baseline (Part 2: stock OmniVoice `c5fdb5cc`).

## Part 2: the two automatic measures (required, 3.5 points)

Items: 75, 25 per target language (`hi`, `ta`, `en`), from `items.csv`. Compute each measure per language, for the
system and the baseline separately, then average the three languages with equal weight.

| Measure | Tool | Per language | Points |
|---|---|---|---|
| Speaker similarity | `microsoft/wavlm-base-plus-sv`, cosine between the item's enrollment clip and the audio, averaged over the language's items | ratio = our mean / mean of the reference recordings (same enrollment clips), kept between 0 and 1 | 2 x mean ratio over hi, ta, en |
| Intelligibility | `openai/whisper-large-v3`, language set to the item's target language; CER against the item's `text`, averaged over items | ratio = (1 - our CER) / (1 - reference CER), kept between 0 and 1 | 1.5 x mean ratio |

- Text normalisation before CER, on both reference text and hypothesis: Unicode NFC, lowercase, remove punctuation,
  collapse whitespace.
- If a reference value is zero or less (similarity <= 0, or 1 - CER <= 0), use our own value instead, kept between
  0 and 1.
- The reference recordings are the denominator only; they do not change our audio.

Confidence intervals (Appendix A, required):
- Items per language, sorted by pooled ID in ascending UTF-8 byte order, positions 0..n-1 (n = 25).
- Replicates r = 1..1000, draws j = 0..n-1: position = SHA-256(`20261203|bootstrap|<key>|r|j`) as an unsigned hex
  integer mod n. UTF-8, literal `|`, no spaces, no trailing newline; r and j in decimal without leading zeros.
- Keys: `part2_speaker_similarity/<lang>` and `part2_intelligibility/<lang>`, with `<lang>` = `hi`, `ta`, `en`.
- System and baseline use identical draws (paired). Resample each language separately, then average the three
  languages in each replicate. Our choice (state it in the report): in each replicate recompute both our mean and the
  reference mean on the drawn items, then the clipped ratio.
- CI = sorted 1,000 replicate values at zero-based positions 24 and 974. Report the point value on all items plus the
  CI, for the raw means (similarity, CER), the ratios and the points, system and baseline, and the paired difference.

Code to reuse:
- `Part-2/midterm phase-1/p2common.py`: `WavLMSV`, `Whisper`, `cer`, `normalize`, `load_16k` (used by
  `Part-2/midterm phase-2/eval2.py`, which computes the same measures on dev sets).
- `eval2.py` bootstraps with NumPy random draws, not Appendix A, so do not use its CIs. Copy the Appendix A draws
  from `Part4/score.py` (`sha_int`, `bootstrap_draws`, `utf8_sorted`).
- Write one new deterministic script, for example `Part-2/score_endterm.py` on `endterm-run`: inputs `items.csv`, the
  answers' reference recordings, the two output folders; outputs per-item CSV (similarity, transcript, CER for
  system, baseline and reference) and a JSON of points and CIs. Run it in `p2-omnivoice` (or `rime-inter-iit`);
  check Whisper is pinned to `openai/whisper-large-v3@06f233fe06e7` (as in `freeze.txt`).
- Sanity checks: reference similarity should be high (real voice vs its own enrollment); reference CER low; flag any
  item where the reference recording looks wrong instead of silently dropping it.

## Part 3: own analysis only (not scored by us)

Both measures (facts and names, mixed-language reading) are decided by listeners. With the accepted-reading index we
can measure an automatic proxy for the report and `evaluation.zip`:
- Map the index to `evidence/part3/inputs.jsonl` IDs (`<team>__<reply>`), then convert to the dev-set format with
  `Part3/readings_to_devset.py` (it expects `answers/readings.csv` + `inputs/*.csv`; adapt with a small new wrapper if
  the layout differs, never edit the frozen file).
- Text level: `Part3/score.py --field rewrite` on both rewrite files.
- Audio level: `Part3/transcribe.py` (IndicConformer, pinned) on `outputs/part3/{system,baseline}`, then
  `score.py --field asr` and `mixed_lang.py`. Env `part3`.
- Appendix A keys if you add CIs: `facts_and_names`, `mixed_language_reading`. Label everything as an ASR proxy.

## Part 4: own analysis only (not scored by us)

Official agreement, word identification and pairwise ranking need listener ratings (`ratings.csv`) and heard words
(`heard_words.csv`), which are not released. `Part4/score.py` implements the official scoring but needs those files,
so it cannot run on the end-term set. With `clip_metadata.csv` we can only:
- summarise our and the baseline's scores by `system_id` (for example, human recordings vs TTS) and language;
- rebuild the pairwise pairs (same `text_id` and language, different `system_id`) and report how our scores order
  them, without claiming accuracy.

## Deliverables

- [x] `evidence/answers_manifest.txt`: answer files received, SHA-256, date
- [x] `evidence/part2/scores_endterm/`: per-item CSV, JSON with points and Appendix A CIs, the exact command and log
- [ ] Optional: `evidence/part3/answers_proxy/`, `evidence/part4/metadata_summary/`
- [x] New scoring script(s) committed on `endterm-run` (new files only), then `code.zip` rebuilt from that branch
      (`Part-2/score_endterm.py`, `Part-2/checks_endterm.py`; `code.zip` in `/mnt/HDD/rime/submission/`)
- [x] Report (`/home/rime/vedant/report/final-report`, branch `report`): end-term Part 2 numbers with CIs next to the
      baseline in Part 2 X.4 and `results.csv`; compile with
      `export PATH=/mnt/HDD/rime/texlive/bin/x86_64-linux:$PATH; latexmk -lualatex main.tex`, follow its `AGENTS.md`
- [ ] Tick the matching items in `FINAL_CHECKLIST.md`

## Commit conventions for this repo

Concise conventional commit messages, author Vedant (already configured), no description, no Co-Authored-By or other
attribution. `outputs` and `endterm-run` push to `origin` (private repo; never publish it: it holds other teams'
inputs and cloned voices). Push only when the user asks.
