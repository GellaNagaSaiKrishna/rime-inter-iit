# Rime · Track 1 · Part 3 ("Say it right") — scored baseline kit

## What the baseline is (fixed by the PS, nothing to choose)
Your Part 2 voice system **without** any Part 3 contribution, reading text that `sarvamai/sarvam-m`
(rev `01534a53c46f2788e392dbb3d994e0fa8f04d3fd`, ≥4-bit) has rewritten with the Appendix C prompt:
only user message, no system message, chat template unchanged, thinking **off**, greedy, ≤1024 new tokens,
output passed to TTS unchanged. Since it's defined by the PS, the Discord approval is just a confirmation.

## Files
| file | what |
|---|---|
| `prompt_appendix_c.txt` | Appendix C prompt, verbatim. **Diff it against the PDF once** (line wraps there are layout, not newlines) |
| `rewrite.py` | stage 1: frozen LLM rewrite + per-reply latency + `.meta.json` (versions, prompt hash, rendered chat template) |
| `synthesize.py` | stage 2: Part 2 voice system (`--tts maya` = maya-research/maya2-native, cloned from a 3–10 s reference clip) reads the rewrite unchanged. Needs Python 3.10–3.12, so it runs in its own venv |
| `transcribe.py` | ASR on the wavs (IndicConformer default; Whisper turns numbers back into digits, so avoid it for scoring) |
| `score.py` / `matching.py` | automatic proxies for the two Part 3 measures (below) |
| `dev_set/` | 20 Hindi–English + 20 Tamil–English draft dev replies with accepted readings (Appendix B) |
| `run_baseline.sh`, `part3_baseline_kaggle.ipynb` | end-to-end run (Kaggle 2×T4 is enough for sarvam-m in NF4) |

## Metrics (dev proxies; the official score is human listeners)
- **facts_names** (strict / lenient) ≈ "Facts and names": the share of each reply's amounts, dates, times, IDs and names that come out in an accepted reading, averaged over replies.
  ID readings are *generated* per Appendix B (letters as names, digits singly or in pairs, `@` as at / at the rate, `.` as dot, word parts as words), so you never list them by hand.
  *strict* = same-script exact tokens. *lenient* = also accepts cross-script and spelling variants.
- **trap_acc**: Latin-script Hindi words that look English (`the`→थे, `to`→तो, `is`→इस, `main`→मैं) come out in Devanagari. This covers part of "Right language".
- **wrong_script_rate**: the share of replies written mostly in the other pair's script, for example a Tamil reply rewritten into Hindi. This only applies at the text level.
- **residual_symbol_rate**: the share of replies where digits, ₹, % or @ survive into the TTS input.
- **latency**: LLM seconds, TTS seconds and time to first audio. This is needed if you claim efficiency.

Run it at two levels:
1. **Text** (`--field rewrite`): scores the LLM output alone. This is cheap and gives an upper bound.
2. **Audio** (`--field asr`): scores the ASR transcript of the synthesized speech. This is what goes in `results.csv`. Also report the text-level number so the drop caused by TTS is visible.

Names are only a rough proxy at the text level. The real test compares the audio with a reference recording.
"Same person" and "Natural" need listeners, so run a small internal blind check (or a speaker-similarity score with the Part 4 judge).

## Sanity checks already run (no GPU, mock outputs)
- raw text, no rewrite → facts 0.00 (names pass only because they're already written correctly), residual 100%
- hand-written correct rewrites → 27/27 items matched (IDs read in letters, digits, pairs, at-the-rate, dot; Tamil suffixes)
- a leftover English `the`, digits left unconverted and a dropped PNR digit → all scored as misses

## Before results.csv / mid-term
- Have a native speaker check the dev set's accepted readings, Tamil especially.
- Don't use these dev replies as your contributed test set. That set has to be new and recorded by native bilingual speakers with Appendix D consent.
- Put the outputs' `*.meta.json` contents and checkpoint hashes in `freeze.txt`.
