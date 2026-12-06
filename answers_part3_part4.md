# Answers package: Part 3 and Part 4 (Team 3089)

The organizers released the answers on 6 Dec 2026. This note says what they contain for Parts 3 and 4 and what we can
add to the report from them. Part 2 is scored separately (see `answers.md`).

**Neither part is scored by us.** Every Part 3 and Part 4 measure is decided by listeners, and the organizers do not
release listener ratings. Anything below is our own analysis. Label it as such in the report ("automatic proxy" or
"descriptive"), and never call it a score or an accuracy.

## Where the files are

Downloaded on 6 Dec 2026. Read-only; do not edit them.

| What | Path |
|---|---|
| Our team's package | `/mnt/HDD/rime/answers_dl/team/` (`part3/index.csv`, `part4/clip_metadata.csv`) |
| Shared Part 3 release (all teams) | `/mnt/HDD/rime/answers_dl/shared/part3_answers_SHARED.zip`, unpacked in `shared/unz/part3_answers/<team>/` |
| Our locked outputs | `/mnt/HDD/rime/vedant-repos/outputs/outputs/part3/`, `.../part4/{system,baseline}_scores.csv` |
| Released inputs | `/mnt/HDD/rime/endterm_work/part3/replies.csv`, `/mnt/HDD/rime/endterm_work/part4/clips.csv` |

Checked: both files are for team 3089. All 50 Part 3 reply IDs and all 3,720 Part 4 clip IDs match our released inputs
exactly, and the clip languages agree.

Do not touch `outputs/`, `outputs.zip` or `outputs_hash.txt`. Any new code goes on branch `endterm-run` as a new file,
never as an edit to a frozen file. Do not publish the files: they contain other teams' data and recordings.

---

## Part 3

### What we received

- **`part3/index.csv`**: 50 rows, one per reply we read. Columns: `pooled_id, source_team, reply_id, language_pair,
  answers_folder_in_shared_release`. The last column points to a folder in the shared zip, for example
  `part3_answers/8511/`.
- **The shared zip**: each source team's own answer folder (1,112 files in total). A folder holds that team's
  **accepted readings** for every fact (amount, date, time, number, ID) and **name recordings** (950 WAVs across all
  teams). Two teams also include human recordings of whole replies: 3962 and 7114, 100 each.

Our 50 replies come from 14 teams. Our own folder (`3089/`) is in the zip too, but it is not relevant: we never read our
own replies.

Each team used its own format:

| Team | Our replies | Readings file and format | Names |
|---|---|---|---|
| 1960 | 5 | `rime_part3_{hinglish,tanglish}_50_reviewed.csv`, readings as a JSON list in a column | `names/*.wav` |
| 2152 | 4 | `accepted_readings.csv`, JSON list per fact | `name_pronuciations.csv` + wavs |
| 2259 | 2 | `accepted_readings.csv`, readings separated by `\|` | `<reply>_name.wav` |
| 3962 | 2 | `accepted_readings.csv`, readings separated by `\|` | `name_recordings/`; also `reply_recordings/` |
| 4860 | 4 | **`answers.docx`** only (tables: item, fact, type, one reading per line) | `names/*.wav` |
| 5624 | 5 | `facts_{hi-en,ta-en}.jsonl` | `names/*.wav` |
| 5709 | 4 | one JSON per reply (`hi-en-003.json`, ...) | `audio/*.wav` |
| 6522 | 4 | `accepted_readings.csv` (`\|`) | `names.csv` + wavs |
| 7114 | 1 | `readings/accepted_readings.jsonl` | manifest + wavs; also reply recordings |
| 7669 | 6 | `readings.csv`, JSON list | `names/*.wav` |
| 8511 | 5 | `{hi-en,ta-en}.jsonl`; its IDs are `hi-en:14`, while our index says `hi-en-14` | `names/*.wav` |
| 8914 | 1 | `accepted_readings.csv`, one row per reading | `names.csv` + wavs |
| 9309 | 3 | `accepted_readings.csv` (`\|`) | wavs named by name |
| 9984 | 4 | `accepted_readings_{hi,ta}.jsonl`; names are entities with a recording path | `name_recordings/` |

Reply IDs match the team's own IDs directly, except for 8511 (`:` instead of `-`) and 4860 (stored in a docx). Many
accepted readings are written in Latin script, for example "dhai lakh rupaye", even for Hindi and Tamil.

### What we can add to the report (optional)

An **automatic proxy for "facts and names"**, for our system against the prompted baseline, on the 50 replies:

1. **Adapter (new file, e.g. `Part3/answers_to_devset_endterm.py`)**: turn the 14 formats into one list of facts per
   reply, keyed by our ID `<team>__<reply>` (the IDs in `evidence/part3/inputs.jsonl`). Write it in the dev-set
   format that the frozen `Part3/score.py` reads. `Part3/readings_to_devset.py` shows the target format; do not edit
   it.
2. **Text level**: `Part3/score.py --field rewrite` on `evidence/part3/{system,baseline}_rewrites.jsonl`. This
   measures whether each fact is read out in words in the rewrite.
3. **Audio level**: `Part3/transcribe.py` (IndicConformer, pinned) on `outputs/part3/{system,baseline}`, then
   `score.py --field asr` and `Part3/mixed_lang.py`. Use env `part3`.
4. **Optional confidence intervals**: Appendix A bootstrap with keys `facts_and_names` and `mixed_language_reading`,
   using the same draws for system and baseline. See `sha_int` and `bootstrap_draws` in `Part4/score.py`.

Caveats to state in the report:
- The ASR writes Hindi and Tamil in native script, while many accepted readings are in Latin script. Exact string
  matching therefore under-counts correct readings unless both sides are transliterated or normalised the same way.
  Report the matching rule you used.
- **Names cannot be scored automatically**: the answers give a recording of each name, not a written reading. A
  listener has to compare them. At most, list how many names each system says at all.
- With 50 replies, the confidence intervals will be wide.

Suggested report text: a small table of system versus baseline on the text proxy and the ASR proxy, with CIs, labelled
"automatic proxy; the official measure is decided by listeners".

---

## Part 4

### What we received

**`part4/clip_metadata.csv`**: 3,720 rows, one per clip we scored. Columns: `pooled_id, source_team, clip_id,
language, system_id, text_id`. That is 1,863 Hindi and 1,857 Tamil clips from 14 source teams.

- **`system_id`** says which system made each clip. The labels are **not consistent across teams**:
  - human speech appears as `human` (765) and `human_recording` (132);
  - OmniVoice appears as `omnivoice`, `k2-fsa/OmniVoice` and `k2-fsa/OmniVoice@c5fdb5cc...`;
  - also `mms`/`mms_tts`/`meta_mms`, `indicf5`/`IndicF5`, the Bulbul variants, and so on.

  45 labels in total; group them by hand before any summary.
- **`text_id`** says which sentence a clip reads. It is only unique within a source team, because `hi_P12` exists in
  several teams. Group by `(source_team, language, text_id)`.

**Not released**: listener ratings (`ratings.csv`) and heard words (`heard_words.csv`). Our `Part4/score.py` computes
the official agreement, word identification and pairwise ranking, but it needs those files. **It cannot run on the
end-term set, so we cannot report any Part 4 score.**

Our locked scores (`outputs/part4/{system,baseline}_scores.csv`) hold 3 criteria x 3,720 clips: `naturalness`,
`pronunciation` and `speaker_similarity`. Of the clips, 1,902 are minimal-pair items with a `predicted_word`.

### What we can add to the report (optional, descriptive only)

1. **Scores by system type and language**: the mean (and spread) of our score and the baseline's score per criterion,
   for human recordings against TTS, and against the main TTS families once labels are grouped. Expected sanity
   result: human clips get higher naturalness than TTS. If they do not, report that as it is.
2. **Rebuilt pairs**: 4,322 pairs share `(source_team, language, text_id)` and have different `system_id`. Of these,
   1,700 are human against TTS. For each criterion, report how often our evaluator scores the human clip higher, for
   our system and the baseline.
   - This is **agreement with an assumption** (that human speech is better), not pairwise accuracy.
   - The official measure keeps only pairs on which both listeners agree, and we do not know which those are.
3. **Optional confidence intervals** over clips using the Appendix A draws. Use our own clearly named keys, because no
   official key exists for these numbers.

Suggested output folder: `evidence/part4/metadata_summary/`, holding the label grouping table, the summary CSV, the
script command and the log. Any script is a new file on `endterm-run` (for example `Part4/metadata_summary.py`) and
must be deterministic.
