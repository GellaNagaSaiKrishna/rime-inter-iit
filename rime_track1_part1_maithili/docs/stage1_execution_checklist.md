# Stage 1 Execution Checklist & Expected Outputs
## Rime Voice AI Challenge | Track 1 Part 1 (Maithili)

---

## 1. Stage 1 Objective
Empirical exploration and error taxonomy analysis of existing baseline artifacts (`baseline_pipeline_manifest.csv`, `part1_pair_diagnostics.csv`, `records.jsonl`, `part1_development_summary.json`).

> [!IMPORTANT]
> **Strict Guardrails & Boundaries:**
> - Strictly read-only analysis; no input files are modified.
> - Do NOT modify the baseline manifest, audio, or any baseline artifacts.
> - Do NOT load ASR, LID, alignment, or enhancement models.
> - Do NOT apply rejection thresholds or build candidate manifests.
> - Descriptive statistical slices are exploratory, NOT rejection gates.
> - Colab CPU runtime is fully sufficient.

---

## 2. Input Artifacts (Required on Google Drive)

Target workspace directory: `/content/drive/MyDrive/Rime_Track1_Part1/Maithili/`

| Artifact Filename | Expected Size / Rows | Purpose |
| :--- | :--- | :--- |
| `baseline_pipeline_manifest.csv` | 10,031 rows (~5.0 MB) | Reference baseline manifest (SHA-256: `a5cee32...`) |
| `part1_pair_diagnostics.csv` | 10,031 rows (~2.3 MB) | Baseline acoustic & lexical diagnostics |
| `part1_development_summary.json` | ~2 KB | Historical pool scan metadata |
| `records.jsonl` | 259,081 rows (~201 MB) | Complete pool metadata records (streamed line-by-line) |
| `progress.json` | ~236 bytes | Checkpoint record (`last_completed_idx: 259080`) |

---

## 3. Execution Steps (in Google Colab)

1. Open [`notebooks/02_dataset_exploration.ipynb`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/notebooks/02_dataset_exploration.ipynb) in Google Colab.
2. Select standard CPU runtime (`Runtime > Change runtime type > CPU`).
3. Run Section 1: Mount Google Drive and confirm `BASE_DIR`.
4. Run Section 2: Verify presence and compute chunked SHA-256 hashes of all input artifacts (including `records.jsonl`). Explicitly verify `baseline_pipeline_manifest.csv` hash matches `a5cee32...`.
5. Run Section 3: Stream `records.jsonl` line-by-line to extract `source_id`, `state`, and `district` without loading the full 201MB file into memory.
6. Run Section 4: Perform safe, auditable left-joins (`validate='one_to_one'`), ensuring 100% of the 10,031 baseline rows are retained.
7. Run Sections 5–9: Generate distribution tables and exploratory descriptive slices:
   - Duration percentiles (min, p10, p25, median, p75, p90, max) and transcript lengths.
   - Acoustic diagnostics: clipping ratio, speech frame ratio, frame energy contrast.
   - Lexical marker hits: Maithili markers vs. Hindi auxiliary markers.
   - District and state distribution from parsed `source_id`.
   - Repeated transcripts vs. exact duplicate audio.
8. Run Section 10: Generate and save 7 publication-quality PNG plots to `plots/`.
9. Run Section 11: Build and save the structured machine-readable JSON report and enriched CSV.

---

## 4. Expected Output Artifacts & Locations

All outputs are written to the dedicated Stage 1 output directory:
`/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/stage1_exploration/`

| Output Filename / Directory | Format | Description |
| :--- | :---: | :--- |
| `stage1_baseline_exploration_report.json` | JSON | Machine-readable report covering input inventory, hash verification, metadata alignment, acoustic/lexical distributions, repeated texts, and exploratory slices |
| `baseline_explored_diagnostics.csv` | CSV | Enriched dataset retaining all 10,031 baseline rows with aligned district, state, char counts, and word counts |
| `plots/duration_distribution.png` | PNG | Histogram of audio duration (seconds) |
| `plots/transcript_length_distribution.png` | PNG | Histograms of transcript word and character counts |
| `plots/clipping_ratio_distribution.png` | PNG | Histogram of clipping ratios (log scale) |
| `plots/speech_frame_ratio_distribution.png` | PNG | Histogram of speech frame ratios (voice activity proxy) |
| `plots/energy_contrast_distribution.png` | PNG | Histogram of frame energy contrast (dB) |
| `plots/lexical_markers_distribution.png` | PNG | Bar chart of Maithili vs. Hindi lexical marker distribution |
| `plots/district_coverage.png` | PNG | Horizontal bar chart of top 12 districts |

---

## 5. Stage 1 Completion Gate
Stage 1 is complete when:
- `stage1_baseline_exploration_report.json`, `baseline_explored_diagnostics.csv`, and all 7 PNG plots exist on Google Drive.
- `baseline_pipeline_manifest.csv` remains 100% unmodified with SHA-256 matching `a5cee32...`.
- All 10,031 baseline rows are retained in the output CSV with 0 lost rows.
- Quantitative baseline error taxonomy is reviewed by the team before proceeding to Stage 2.
