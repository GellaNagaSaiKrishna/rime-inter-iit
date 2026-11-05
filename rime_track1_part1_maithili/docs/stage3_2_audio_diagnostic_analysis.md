# Stage 3.2: Exploratory Audio Diagnostic Analysis

**Project:** Rime Voice AI Challenge — Inter-IIT Tech Meet 15.0 (Track 1 Part 1, Maithili)  
**Stage:** Stage 3.2 — Exploratory Audio Diagnostic Analysis  
**Status:** Complete & Verified (All Outputs, Visualizations, and Colab Execution Audited)  
**Baseline Manifest SHA-256:** `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (Immutable)  
**Baseline Dataset Size:** 10,031 clips  
**Human Annotator Calibration:** Pending  

---

## 1. Overview & Objective

Stage 3.2 performs comprehensive Exploratory Data Analysis (EDA) across the deterministic audio diagnostics computed during Stage 3.1 for the 10,031 baseline audio recordings.

The objective is to establish an empirical understanding of the baseline dataset's acoustic landscape:
1. Verify global dataset integrity and physical health directly from loaded data (10,031 clips decoded with status `ok` and zero duplicates).
2. Profile parametric distributions across duration, signal levels, silence structure, clipping, and spectral properties using neutral, evidence-based descriptions.
3. Quantify collinearity between acoustic features using Pearson correlation matrices to identify redundant measurements.
4. Rank observational anomaly extremes to produce a prioritized review table for human listener spot-checking without declaring recording defects or creating composite quality scores.

---

## 2. Strict Methodological Restrictions

To preserve project integrity and prevent premature or unjustified dataset filtering, the following governance rules are strictly enforced:

> [!IMPORTANT]
> **Governance & Methodological Rules:**
> 1. **No Rejection Thresholds:** No numerical cutoffs, filtering rules, or quality thresholds may be established in this stage.
> 2. **No Quality Labels:** Extreme acoustic measurements are observational facts, not defect classifications. Clips must NOT be labeled as "bad", "low quality", or "corrupted".
> 3. **No Filtering or Removal:** The baseline corpus (10,031 clips) remains 100% intact. No clips are dropped.
> 4. **No Candidate Manifest Generation:** No candidate manifest is created.
> 5. **Energy Spread Proxy != True SNR:** `energy_spread_proxy_db` measures quantile dynamic range ($p_{90} - p_{10}$ frame dBFS). It does NOT isolate speech phonemes from ambient background noise or room reverberation.
> 6. **Acoustic Outliers != Transcription Errors:** Audio characteristics do not imply transcription errors; phonetic and orthographic accuracy can only be judged through linguistic and transcription auditing.
> 7. **Human Calibration Pending:** Human ground-truth calibration from the Annotation Lab is pending and will be integrated in Stage 4.
> 8. **Evidence-Based Neutral Reporting:** All integrity statements and distribution descriptions are computed directly from the data without subjective claims of model suitability or recording quality.

---

## 3. Input Specification & Precondition Enforcement

### Primary Input File
```
/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics/audio_diagnostics_baseline_full.csv
```

### Precondition Checks (Enforced by `load_and_validate_diagnostics` & `compute_integrity_audit`)
The analysis notebook and CLI script strictly verify:
1. **Physical Existence:** If `audio_diagnostics_baseline_full.csv` is missing, execution halts with `FileNotFoundError`. **Silent substitution of `pilot_test` is strictly forbidden.**
2. **Row Count:** Exactly 10,031 data rows.
3. **Identity Uniqueness:** Exactly 10,031 unique `pair_id` values (zero duplicates).
4. **Execution Status:** 100% of rows must possess `status == "ok"`.
5. **Schema Completeness:** All 37 required diagnostic columns must be present.
6. **Integrity Audit:** Explicitly evaluates and reports counts for:
   - Missing audio via `file_exists`
   - Hash mismatches comparing `audio_sha256` vs `actual_audio_sha256`
   - Decode failures via `decoding_success`
   - Non-finite samples via `has_non_finite`
   - Zero-sample clips via `is_empty`
   - Frequency distribution of `sample_rate` and `channels`
   - Distinguishes `[PASS]`, `[FAIL]`, and `[UNEVALUATED]` for rows with missing data.

---

## 4. Analytical Components

### A. Dataset Overview & Physical Integrity
- Verification that all recordings are 16 kHz mono PCM WAV files computed from data.
- Sample rate, channel count, duration, and finite-sample confirmation.
- Measured sample clipping fraction (`clipping_fraction > 0`).

### B. Statistical Profiling & Percentiles
Computes comprehensive parametric and non-parametric statistics across all 28 continuous numerical features:
- Sample count, missing count, missing percentage (expected: 0.0%).
- Central tendency: mean, median ($p_{50}$).
- Spread: standard deviation, interquartile range ($p_{75} - p_{25}$).
- Percentiles: $p_{01}, p_{05}, p_{25}, p_{50}, p_{75}, p_{95}, p_{99}$.
- Extrema: minimum, maximum.
- Shape: Fisher-Pearson skewness, excess kurtosis.

### C. Collinearity & Redundancy Matrix
- Computes full Pearson correlation matrix $R$ across 26 continuous numerical features (excluding invariant zero-variance features such as `sample_rate`).
- Identifies exactly 28 unique off-diagonal feature pairs satisfying $|r| \ge 0.85$ (counting each symmetric pair once, ordered by descending $|r|$). All 28 qualifying pairs are explicitly tabulated in the markdown report.
- Confirms mathematical equivalence between `dynamic_range_db` and `energy_spread_proxy_db` ($r = 1.000$), perfect duration collinearity with `sample_count` ($r = 1.000$), and near-perfect RMS consistency ($r \approx 0.99$).

### D. Exploratory Anomaly Investigation
Extracts up to top-25 records across 7 directional extreme slices spanning 5 core acoustic dimensions:
1. **High Silence Fraction (`high_silence_fraction`):** Upper tail of `silence_fraction` (top 25).
2. **Low Speech Frame Ratio (`low_speech_frame_ratio`):** Lower tail of `speech_frame_ratio` (top 25).
3. **Digital Clipping (`digital_clipping`):** Upper tail of `clipping_fraction` with clipping $> 0$ (top 25).
4. **Duration Extremes:** Upper tail `longest_duration` (top 25) and lower tail `shortest_duration` (top 25).
5. **Dynamic Range Proxy Extremes:** Upper tail `high_energy_spread_proxy` (top 25) and lower tail `low_energy_spread_proxy` (top 25).

**Robust Ranking & Consolidation Guarantees:**
- Across the 7 directional slices ($7 \times 25 = 175$ total slice memberships), 28 clips belong to two slices and 1 clip belongs to three slices (116 single-tagged clips).
- Deduplicated union yields exactly **145 unique clips** with zero duplicate IDs and zero missing fields.
- Missing values (NaN) are strictly excluded from each slice before sorting.
- Sorting is deterministic with tie-breaking on `pair_id` ascending.
- Consolidated table (`ranked_exploratory_review.csv`) aggregates unique clips across these tails, documenting `pair_id`, key acoustic metrics, and multi-tag `observational_tags`.
- No composite quality score or defect rating column is created.

### E. Diagnostic Visualizations & Lifecycle
1. `distribution_overview.png`: 3x3 multi-panel histograms with KDE curves and mean/median markers.
2. `correlation_heatmap.png`: Diverging colormap correlation heatmap with upper-triangle masking.
3. `feature_scatter_plots.png`: 2x2 bivariate scatter plots highlighting key physical relationships.

**Lifecycle Safety:**
- Functions save the figure to the requested path and return the active `Figure`.
- Notebook displays the figure inline (`plt.show()`) and explicitly releases memory (`plt.close(fig)`).
- CLI runner explicitly closes figures after saving, preventing memory leaks during batch execution.

---

## 5. Output Specification

All outputs are saved to:
```
/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_analysis/
```
(with local repository fallback `outputs/audio_analysis/`).

| Artifact | Format | Description |
| :--- | :---: | :--- |
| `04_audio_diagnostic_analysis.ipynb` | Jupyter Notebook | Complete interactive analysis notebook for Colab execution. |
| `summary_statistics.csv` | CSV | 28 features x 17 statistical metrics table. |
| `feature_correlations.csv` | CSV | Symmetric Pearson correlation matrix across numerical features. |
| `ranked_exploratory_review.csv` | CSV | Deduplicated clips from observational extreme tails with acoustic tags. |
| `distribution_overview.png` | PNG (200 DPI) | 3x3 grid of acoustic diagnostic histograms and KDE curves. |
| `correlation_heatmap.png` | PNG (200 DPI) | Correlation matrix heatmap. |
| `feature_scatter_plots.png` | PNG (200 DPI) | Bivariate scatter plots of key acoustic relationships. |
| `audio_diagnostic_analysis_report.md` | Markdown | Comprehensive synthesis report documenting findings and governance adherence. |

---

## 6. Execution Instructions for Google Colab

### Option A: Interactive Notebook (Recommended)
1. Open Google Colab and connect to a standard CPU runtime.
2. Mount Google Drive:
   ```python
   from google.colab import drive
   drive.mount('/content/drive')
   ```
3. Open [`notebooks/04_audio_diagnostic_analysis.ipynb`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/notebooks/04_audio_diagnostic_analysis.ipynb).
4. Run all cells sequentially. Artifacts will be automatically written to Google Drive.

### Option B: Command Line Script
From the project root in Google Colab:
```bash
python scripts/run_audio_diagnostic_analysis.py \
    --input-csv /content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics/audio_diagnostics_baseline_full.csv \
    --output-dir /content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_analysis
```

---

## 7. Testing & Verification

Static and unit testing is executed locally via:
```bash
MPLCONFIGDIR=/tmp/matplotlib PYTHONPATH=rime_track1_part1_maithili python3 -m unittest discover -s rime_track1_part1_maithili/tests -p "test_*.py" -v
```
- **Total Test Cases:** 59 unit tests passing (100% OK).
- **Dedicated Analysis Tests:** 17 tests in `tests/test_audio_analysis.py` validating strict integrity enforcement, statistical calculations, collinearity identification, anomaly ranking, report governance, figure lifecycle safety, and non-interference with interactive/inline matplotlib backends.
