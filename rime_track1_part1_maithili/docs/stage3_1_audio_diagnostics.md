# Stage 3.1: Deterministic Audio Diagnostics & Pipeline Infrastructure

**Project:** Rime Voice AI Challenge — Inter-IIT Tech Meet 15.0 (Track 1 Part 1, Maithili)  
**Stage:** Stage 3.1 — Pipeline Infrastructure & Deterministic Audio Diagnostics  
**Status:** Full-Dataset Safe & Validated on Real Drive Audio  
**Baseline Manifest SHA-256:** `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (Immutable)

---

## 1. Overview & Objective

Stage 3.1 establishes the deterministic, lightweight audio feature extraction engine and batch processing infrastructure for the Maithili baseline dataset (10,031 clips).

This engineering task provides reproducible, numerical acoustic measurements to be cross-referenced against human listener audit annotations in Stage 4. **No candidate manifests are generated and no filtering rules or thresholds are applied in this stage.**

---

## 2. Feature Definitions, Mathematics, and Units

All features are extracted using vectorised NumPy, SciPy, and Soundfile computations with fixed parameters (25ms window, 10ms hop) without downsampling, resampling, or modifying source audio.

### A. Audio Integrity & File Health

| Feature | Type / Units | Mathematical / Operational Definition |
| :--- | :---: | :--- |
| `file_exists` | `bool` | Physical presence of `{audio_sha256}.wav` in audio storage directories. |
| `audio_sha256` | `str` (64 hex) | Expected SHA-256 checksum from baseline manifest. |
| `actual_audio_sha256` | `str` (64 hex) / `null` | Actual computed SHA-256 checksum of physical file on disk. |
| `decoding_success` | `bool` | Successful decompression into PCM audio array via `soundfile` (fallback to `wave`). |
| `status` | `str` | `"ok"`, `"missing_file"`, `"hash_mismatch"`, `"empty_file"`, `"empty_audio"`, `"corrupt_audio"`, `"non_finite_samples"`. |
| `error_message` | `str` / `null` | Exact decoding exception, hash mismatch detail, or missing file path; `null` if valid. |
| `sample_rate` | `int` (Hz) | Header sampling rate (expected 16,000 Hz for Vaani). Audio is never silently resampled. |
| `channels` | `int` | Channel count (expected 1). Multi-channel files are averaged to mono for 1D analysis while retaining original channel count. |
| `sample_count` | `int` | Total number of digital audio samples $N$. |
| `duration_sec` | `float` (s) | $N / f_s$, rounded to 4 decimal places. |
| `has_non_finite` | `bool` | `True` if any sample is `NaN`, `+Inf`, or `-Inf`. |
| `is_empty` | `bool` | `True` if $N = 0$. |
| `is_silent` | `bool` | `True` if peak absolute amplitude $< 10^{-5}$ or RMS energy $< 10^{-5}$ ($\le -100\text{ dBFS}$). |

### B. Signal Level & Energy Distribution

| Feature | Type / Units | Mathematical / Operational Definition |
| :--- | :---: | :--- |
| `peak_amplitude` | `float` [0.0, 1.0] | Maximum absolute sample: $\max_{i=1}^N \|x[i]\|$. |
| `peak_amplitude_dbfs`| `float` (dBFS) | $20 \log_{10}(\text{peak\_amplitude} + 10^{-12})$, clamped to $[-120, 0]\text{ dBFS}$. |
| `rms_energy` | `float` [0.0, 1.0] | Root-mean-square amplitude: $\sqrt{\frac{1}{N}\sum_{i=1}^N x[i]^2}$. |
| `rms_dbfs` | `float` (dBFS) | $20 \log_{10}(\text{rms\_energy} + 10^{-12})$, clamped to $[-120, 0]\text{ dBFS}$. |
| `clipping_sample_count`| `int` | Count of samples where $\|x[i]\| \ge 0.999$. |
| `clipping_fraction` | `float` [0.0, 1.0] | $\frac{\text{clipping\_sample\_count}}{N}$. |
| `energy_p10_dbfs` | `float` (dBFS) | 10th percentile of 25ms frame RMS energies; proxy for background noise floor. |
| `energy_p50_dbfs` | `float` (dBFS) | 50th percentile (median) of frame RMS energies. |
| `energy_p90_dbfs` | `float` (dBFS) | 90th percentile of frame RMS energies; proxy for active speech level. |
| `dynamic_range_db` | `float` (dB) | $\max(0, \text{energy\_p90} - \text{energy\_p10})$. |

### C. Temporal & Silence Structure

| Feature | Type / Units | Mathematical / Operational Definition |
| :--- | :---: | :--- |
| `silence_fraction` | `float` [0.0, 1.0] | Fraction of 25ms frames where frame energy $< -45.0\text{ dBFS}$. |
| `speech_frame_ratio`| `float` [0.0, 1.0] | Fraction of frames exceeding $\max(-45.0\text{ dBFS}, \text{energy\_p10} + 10.0\text{ dB})$. |
| `pause_count` | `int` | Number of continuous silence intervals ($\text{frame\_energy} < -45.0\text{ dBFS}$) lasting $\ge 250\text{ ms}$. |
| `longest_pause_sec` | `float` (s) | Duration in seconds of the single longest pause interval ($\ge 250\text{ ms}$). |
| `total_pause_duration_sec`| `float` (s) | Sum of durations across all pause intervals ($\ge 250\text{ ms}$). |

### D. Exploratory Acoustic Measurements

> [!WARNING]
> **Exploratory Metrics & True SNR Disclaimer:**
> The features in this section are **exploratory descriptive heuristics**, not validated ground-truth measures of speech recording quality.
> Specifically, `energy_spread_proxy_db` measures the dynamic range spread between frame energy quantiles ($p_{90} - p_{10}$ in dBFS).
> **It is NOT a true Signal-to-Noise Ratio (SNR) measurement.** It does not isolate speech phonemes from background noise or acoustic reverberation and must not be used as an uncalibrated hard filtering threshold.

| Feature | Type / Units | Mathematical / Operational Definition |
| :--- | :---: | :--- |
| `energy_spread_proxy_db` | `float` (dB) | Quantile energy spread proxy: $\text{energy\_p90} - \text{energy\_p10}$. (*Not a true SNR*). |
| `frame_rms_mean` | `float` | Mean of frame-level RMS values across the entire clip. |
| `frame_rms_std` | `float` | Standard deviation of frame-level RMS values (energy variability). |
| `zero_crossing_rate_mean` | `float` | Mean frame Zero-Crossing Rate: $\frac{1}{2(W-1)} \sum_{j=1}^{W-1} \|\text{sgn}(x[j]) - \text{sgn}(x[j-1])\|$. |
| `zero_crossing_rate_std` | `float` | Standard deviation of frame Zero-Crossing Rate. |
| `spectral_centroid_hz_mean` | `float` (Hz) | Spectral center of mass $\frac{\sum_k f_k \|X[k]\|}{\sum_k \|X[k]\|}$ averaged across active speech frames. |
| `spectral_centroid_hz_std` | `float` (Hz) | Standard deviation of spectral centroid across active frames. |
| `spectral_rolloff_hz_mean` | `float` (Hz) | Frequency below which 85% of magnitude spectrum energy concentrates. |
| `spectral_flatness_mean` | `float` [0.0, 1.0] | Ratio of geometric mean to arithmetic mean of power spectrum (Wiener entropy; 0 = harmonic, 1 = white noise). |

---

## 3. Safe Resume & Error Handling Architecture

To support full-dataset runs (10,031 clips) in Google Colab without duplication or loss:
1. **Strict Completion Definition:** Only records with `status == "ok"` are treated as completed by `get_completed_pair_ids()`.
2. **Automatic Retry:** Records with `status in ("missing_file", "hash_mismatch", "corrupt_audio", "empty_file", "empty_audio", "non_finite_samples", "error")` are **eligible for retry** on subsequent runs when files become available or are corrected.
3. **Preservation without Overwriting:** Diagnostic logs are preserved in append-only JSONL format (`audio_diagnostics_{batch_name}.jsonl`).
4. **No Duplicate Successful Records:** The CSV exporter (`export_to_csv()`) deduplicates by `pair_id` keeping the latest record (`drop_duplicates(subset=["pair_id"], keep="last")`), guaranteeing exactly one row per `pair_id` in tabular outputs.

---

## 4. Dependencies & Hardware Footprint

- **Runtime:** Pure CPU (no GPU required).
- **Libraries:**
  - `numpy>=1.24.0` (vectorized striding, percentile calculation, FFT)
  - `scipy>=1.10.0`
  - `soundfile>=0.12.1` (safe libsndfile PCM decoding)
  - `pandas>=2.0.0` (tabular CSV generation)
- **Throughput:** ~0.8 to 1.1 ms per clip on Apple Silicon / standard Colab CPU.
- **Estimated Full Dataset Run (10,031 clips):** ~10 to 15 seconds total compute time.

---

## 5. Input & Output Schemas

### Input Schema (from Baseline Pipeline Manifest)
The processor reads [`baseline_pipeline_manifest.csv`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/references/original/baseline_artifacts/baseline_pipeline_manifest.csv):
```csv
pair_id,transcript,audio_path,audio_sha256
```

### Output File Structure
Configured to write directly to persistent Google Drive storage in Colab:
`/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics`
with local repository fallback (`outputs/audio_diagnostics/`).
- **JSON Lines:** `audio_diagnostics_{batch_name}.jsonl` (line-by-line streaming, resumable)
- **Tabular CSV:** `audio_diagnostics_{batch_name}.csv` (ordered with identity columns leading)

### Output Schema (39 Columns)
```csv
pair_id,audio_sha256,actual_audio_sha256,status,file_exists,decoding_success,duration_sec,sample_rate,audio_path,error_message,channels,sample_count,has_non_finite,is_empty,is_silent,peak_amplitude,peak_amplitude_dbfs,rms_energy,rms_dbfs,clipping_sample_count,clipping_fraction,energy_p10_dbfs,energy_p50_dbfs,energy_p90_dbfs,dynamic_range_db,silence_fraction,pause_count,longest_pause_sec,total_pause_duration_sec,speech_frame_ratio,energy_spread_proxy_db,frame_rms_mean,frame_rms_std,zero_crossing_rate_mean,zero_crossing_rate_std,spectral_centroid_hz_mean,spectral_centroid_hz_std,spectral_rolloff_hz_mean,spectral_flatness_mean
```

---

## 6. Execution Instructions

### A. Local Small Pilot Test (Mac)
```bash
python3 rime_track1_part1_maithili/scripts/run_audio_diagnostics.py \
    --sample-size 25 \
    --batch-name pilot_test \
    --overwrite
```

### B. Google Colab Full Dataset Execution
In Google Colab (CPU runtime):
1. Mount Google Drive:
   ```python
   from google.colab import drive
   drive.mount('/content/drive')
   ```
2. Open [`notebooks/03_audio_diagnostics.ipynb`](file:///Users/dakshdesai/Codes/rime-inter-iit/rime_track1_part1_maithili/notebooks/03_audio_diagnostics.ipynb) and execute:
   - Output directory automatically resolves to `/content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics`.
   - Set `RUN_FULL_BASELINE = True` to execute across all 10,031 clips.
3. Or Run via CLI:
   ```bash
   python scripts/run_audio_diagnostics.py \
       --manifest-path references/original/baseline_artifacts/baseline_pipeline_manifest.csv \
       --audio-dir /content/drive/MyDrive/Rime_Track1_Part1/Maithili/audio_store \
       --output-dir /content/drive/MyDrive/Rime_Track1_Part1/Maithili/outputs/audio_diagnostics \
       --batch-name baseline_full
   ```

---

## 7. Known Limitations & Unresolved Questions

1. **Quantile Energy Spread vs True SNR:**
   `energy_spread_proxy_db` assumes the 10th percentile of frame energy represents ambient noise and the 90th percentile represents speech. For recordings with steady background music, continuous fan noise, or high reverberation, this estimate can overestimate speech intelligibility. Calibration against the native listener audit is strictly required before using it in filtering.
2. **Clipping Boundary:**
   The threshold is set at $\|x\| \ge 0.999$ on floating-point audio. Sub-clipping distortion (e.g. analog microphone saturation recorded at a lower digital gain) will not trigger digital clipping counts.
3. **Speech-Frame Ratio:**
   The energy-based speech frame ratio is not an acoustic-phonetic VAD (like Silero VAD). It provides a fast, deterministic level check but does not verify that detected energy is speech rather than background noise.
