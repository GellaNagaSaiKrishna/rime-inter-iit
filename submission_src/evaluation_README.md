# evaluation.zip (team 3089, Track 1)

Our measurements on the locked outputs (`outputs.zip`, SHA-256 `9aa66254acb52abd87a13be2cdd46f7be893d3fa1ae95246df4534a555320380`).
Every confidence interval follows Appendix A: SHA-256 of `seed|selection|item_id`, official seed 20261203,
1,000 replicates, endpoints at zero-based positions 24 and 974. Scoring code is in `code.zip`
(`Part-2/score_endterm.py`, `Part-2/checks_endterm.py`). The commands
below were run from the `code.zip` source, and the absolute paths in them are those of our machine.

| Folder | What it holds | Where in the report |
|---|---|---|
| `part2_automatic_measures/` | Official Part 2 automatic measures: speaker similarity (`microsoft/wavlm-base-plus-sv`) and CER (`openai/whisper-large-v3`, language set to the target, NFC, lowercase, no punctuation, collapsed whitespace) for our system, the baseline (stock OmniVoice) and the reference recordings, per language, with CIs. `points.json`: points formula and CIs. `per_item.csv`: every item's transcript, CER and similarity. `command.sh`, `run.log`: how it was run | Part 2, end-term test table and the 3.446 vs 3.474 result |
| `part2_language_id_checks/` | Extra checks on the same audio (not official measures): Whisper's probability of the target language, wrong-language outputs, CER on items with and without digits. `make_figure.py` draws the end-term figure | Part 2, end-term test table (p(target), wrong language), end-term figure, errors by category |
| `part2_posthoc_frontend/` | Additional comparison, not part of the locked outputs: the frozen Part 3 frontend placed in front of the frozen Part 2 voice, scored with the same scorer against our locked v1 (`scores_vs_v1/`) and against stock OmniVoice (`scores_vs_stock/`). `digit_split.csv`: CER on the 13 digit items and 62 plain items. `README.md` describes the run (its intermediate text and audio files are not included) | Part 2, "Post-hoc: the Part 3 frontend in front of v1" |
| `part4_label_free_checks/` | Label-free checks of our Part 4 scores and the baseline's, using the released clip metadata (not official measures, since listener ratings are not released): human vs TTS AUC, same-text pairs, minimal-pair word identification, with Appendix A CIs in `summary_ci.csv`. `analyze.py` computes them, `run.log` is its output | Part 4, end-term label-free checks table |

The official Part 1 and Part 3 measures are decided by listeners, so they have no measurements here. No commercial API was used.
