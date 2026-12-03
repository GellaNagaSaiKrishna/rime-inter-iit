# Official Constraints — Rime Track 1 Part 1 (Maithili)

## 1. Upstream Data Source
- **Dataset:** ARTPARK-IISc / Vaani (`audio/Maithili`)
- **Required Revision:** `9e6ed4f94f7060e633cbc500480623ae7521522c`
- **License:** CC-BY-4.0
- **Constraint:** For Maithili, this pool is the only source of speech. No external recordings or synthetic speech may be added.

## 2. Baseline Definition & Cleaning Rules
1. Start with every pool clip that has a non-empty transcript.
2. Drop clips whose transcript contains `[unintelligible]`, `[inaudible]`, or `<UNKNOWN_SEGMENT>` (case-insensitive).
3. In the remainder, delete every other tag in angle (`<...>`) or square (`[...]`) brackets, preserving inner words.
4. Delete any text in curly braces (`{...}`) (standard or English spellings).
5. Delete double hyphens (`--`), collapse whitespace, and drop transcripts left empty. Make no other change.
6. Keep each remaining clip once with its original audio.

## 3. Model & Pretrained Checkpoint Rules
- Open models whose license allows research are permitted.
- Pretrained checkpoints must have public code and weights released before the official cutoff date.
- Commercial APIs are permitted only for offline analysis/annotation, never inside the final submitted pipeline or its scored baseline.

## 4. Evaluation Constraints
- **Pipeline Precision:** Evaluated on 200 pairs sampled deterministically via Appendix A SHA-256 selection. Checked blind by $\ge 2$ native listeners.
- **Voice Gain:** Evaluated on 30 held-out sentences read in a pooled speaker's voice, compared head-to-head blind against the baseline model by $\ge 10$ native listeners.
