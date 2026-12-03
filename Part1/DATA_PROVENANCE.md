# Data Provenance & Compliance — Rime Voice AI Challenge (Track 1 | Part 1 | Maithili)

## 1. Upstream Dataset
- **Repository:** `ARTPARK-IISc/Vaani` (Hugging Face)
- **Configuration:** `audio/Maithili`
- **Required Revision:** `9e6ed4f94f7060e633cbc500480623ae7521522c`
- **License:** Creative Commons Attribution 4.0 International (CC-BY-4.0)
- **Raw Pool Characteristics:**
  - Total scanned clips: 259,081 clips (~465.51 hours)
  - Transcribed portion: ~21 hours
  - Audio Format: 16 kHz Mono WAV
  - Style: Spontaneous, image-prompted speech across multiple districts of Bihar/Jharkhand.

## 2. Competition Constraints & Rules
- **Prohibited Data:** No external audio recordings or synthetic speech may be added to the Part 1 dataset.
- **Model Checkpoint Rules:** Only open models whose license allows research are eligible. Any pretrained checkpoints must have public code and weights released before the official cutoff date.
- **Controlled Comparisons:** The voice gain baseline must use the exact same TTS training recipe trained on `baseline_pipeline_manifest.csv` vs `pipeline_manifest.csv`.

## 3. Baseline Manifest Derivation Rules (Problem Statement Page 9)
The official baseline manifest must strictly adhere to the following sequence:
1. Start with every pool clip that has a non-empty transcript.
2. Drop clips whose transcript contains `[unintelligible]`, `[inaudible]`, or `<UNKNOWN_SEGMENT>` (case-insensitive).
3. In the remainder, delete every other tag in angle (`<...>`) or square (`[...]`) brackets, preserving words between paired tags.
4. Delete any text in curly braces (`{...}`) representing standard or English spellings.
5. Delete double hyphens (`--`), collapse whitespace, and drop transcripts left empty. Make no other change.
6. Keep each remaining clip once with its original audio.

## 4. Manifest Integrity Specifications
- Columns must include: `pair_id`, transcripts, audio paths, and audio SHA-256 hashes.
- Rows must be sorted deterministically by `pair_id`.
- Audio hashes must be unique across rows (no repeated audio under different IDs).
- Complete manifest SHA-256 hash must be recorded in `freeze.txt` and preserved without silent changes.

## 5. Sampling Protocol (Appendix A)
- **Selection Name:** `part1_baseline_pairs` (and `part1_pipeline_pairs`)
- **Sample Size ($m$):** 200 pairs
- **Deterministic Hash Function:** For each candidate item with `item_id`, compute:
  $$\text{SHA-256}(\text{UTF-8}(\text{seed} \parallel "|" \parallel \text{selection} \parallel "|" \parallel \text{item\_id}))$$
- **Sorting:** Ascending hexadecimal integer order. Hash ties broken by `item_id` in ascending UTF-8 byte order.
- **Selection:** First $m$ items.
