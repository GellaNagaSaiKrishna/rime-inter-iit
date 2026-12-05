# outputs.zip: structure and formats (Team 3089, Track 1)

`outputs.zip` (SHA-256 `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380`, in `outputs_hash.txt`)
holds 713 files. This note lists what the rules specify, and the format we chose where they do not.

## Specified by the rules, and followed

| Rule | Where | Ours |
|---|---|---|
| Name every output after its pooled ID `team/item`, exactly as in the inputs | Instructions, "Naming every output" | Parts 1 (voice), 2, 3: `<team>/<item>.wav`; Part 4: `clip_id` = pooled ID |
| Part 1: 400 sampled pairs with pipeline identities kept | Instructions, Part 1 | `pipeline` column = `pipeline` or `baseline` |
| Part 1: 30 held-out sentences, system and voice-gain baseline | Instructions, Part 1 | 30 + 30 WAVs |
| Parts 2, 3: audio for every item, system and baseline | Instructions, Parts 2, 3 | 75 + 75, 50 + 50 WAVs |
| Part 4: one row per clip and criterion; columns `clip_id, criterion, score, predicted_word`; criterion `naturalness`, `pronunciation` or `speaker_similarity`; `predicted_word` = target, contrast or `unclear` | Instructions, Part 4; problem statement, output contract | 3,720 x 3 = 11,160 rows per CSV, exactly these columns |
| One output per input; no editing; no choosing between generations | Instructions, "The outputs lock" | One generation per input, files as written by the frozen code |

## Not specified by the rules: what we used

| Item | Our format |
|---|---|
| Folder layout | `part1/pairs/`, `part1/voice/{system,baseline}/`, `part2/{system,baseline}/`, `part3/{system,baseline}/`, `part4/` |
| Pooled ID as a file name | `team/item` becomes folder `team/` and file `item.wav` (`/` cannot be in a file name) |
| Part 1 pairs file | `part1/pairs/part1_sampled_pairs.csv`, columns `pipeline, pair_id, transcript, audio_path, audio_sha256`, 200 pipeline rows then 200 baseline rows, each in Appendix A order (written by frozen `Part1/scripts/pipeline.py sample`) |
| Part 1 pairs audio | `part1/pairs/audio/{pipeline,baseline}/<pair_id>.wav`, the manifest audio copied byte for byte (WAV, 16 kHz, mono, PCM 16-bit, as in the source data); named by our manifests' `pair_id` (not pooled items) |
| Generated audio (Part 1 voice, Parts 2, 3) | WAV, 24 kHz, mono, PCM 16-bit (OmniVoice output rate) |
| Part 4 file names | `part4/system_scores.csv` (our evaluator), `part4/baseline_scores.csv` (baseline evaluator) |
| Part 4 score scale | Each criterion on its scorer's own scale; the measures use ranks or order only. Ours: naturalness predicted MUSHRA (about 0-100), pronunciation about 1-5, speaker similarity cosine (-1 to 1). Baseline: UTMOS 1-5, Whisper match 1-5, WavLM-SV cosine |
| Part 4 `predicted_word` on clips that are not minimal pairs | Empty, as the frozen evaluator writes it (the output contract asks for it only on minimal-pair items); on minimal-pair clips it is on all three criterion rows |
| CSV encoding | UTF-8, header row, `\n` line endings |
