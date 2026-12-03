# Stage 3.2: Exploratory Audio Diagnostic Analysis Report
**Project:** Rime Voice AI Challenge — Inter-IIT Tech Meet 15.0 (Track 1 Part 1, Maithili)  
**Stage:** Stage 3.2 — Exploratory Audio Diagnostic Analysis  
**Dataset Source:** Baseline Diagnostic Dataset (`baseline_full.csv`)  
**Clips Analyzed:** 10,031  
**Human Annotator Calibration:** Pending  

---

## 1. Methodological Constraints & Governance Boundaries

> [!IMPORTANT]
> **Strict Governance Notice:**
> 1. **No Rejection Thresholds:** This report provides descriptive exploratory analytics only. No numerical cutoffs or filtering gates are established.
> 2. **No Quality Classifications:** Clips exhibiting extreme acoustic measurements are NOT labeled as "bad", "low quality", or "corrupted".
> 3. **No Candidate Manifest:** The full 10,031 baseline corpus remains completely untouched.
> 4. **Energy Spread Proxy != True SNR:** `energy_spread_proxy_db` measures the $p_{90} - p_{10}$ dynamic range spread between frame energy percentiles. It does NOT isolate phonemes from background noise or reverberation.
> 5. **Acoustic Outliers != Transcription Errors:** Extreme acoustic properties do not imply poor transcription accuracy; phonetic accuracy will be evaluated independently.

---

## 2. Dataset Integrity & Health Audit

- **Total Records Analyzed:** `10,031`
- `[PASS]` **Pair ID Uniqueness:** 10,031 unique pair IDs (0 duplicates, 0 missing).
- `[PASS]` **Status Field Distribution:** Observed counts: {'ok': 10031}.
- `[PASS]` **Audio Physical Presence (`file_exists`):** 0 missing files, 10031 present.
- `[PASS]` **Physical SHA-256 Hash Verification:** 0 mismatches, 10031 verified matches against baseline manifest.
- `[PASS]` **PCM Audio Decoding (`decoding_success`):** 0 decode failures, 10031 successful decodes.
- `[PASS]` **Finite Sample Check (`has_non_finite`):** 0 clips containing NaN/Inf samples, 10031 strictly finite.
- `[PASS]` **Zero-Sample Audio (`is_empty`):** 0 empty clips (0 frames), 10031 non-empty clips.
- `[PASS]` **Sample Rate Distribution:** {16000: 10031} Hz.
- `[PASS]` **Channel Count Distribution:** {1: 10031} channels.

---

## 3. Global Distribution Profile

| Diagnostic Dimension | Feature | Mean | Median (p50) | Range [Min, Max] | Distribution Description |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Duration** | `duration_sec` | 6.62s | 6.25s | [1.00s, 19.95s] | Utterance durations range from 1.00s to 19.95s with median 6.25s and IQR [4.09s, 8.72s]. |
| **Signal Levels** | `rms_dbfs` | -19.76 dBFS | -18.06 dBFS | [-48.27 dBFS, -8.20 dBFS] | Measured frame RMS energy distribution centered at median -18.06 dBFS with 5th to 95th percentile range [-32.14 dBFS, -13.10 dBFS]. |
| **Peak Level** | `peak_amplitude_dbfs` | -3.25 dBFS | -0.10 dBFS | [-31.97 dBFS, 0.0 dBFS] | Measured peak absolute amplitude observed with median -0.10 dBFS and 95th percentile 0.0 dBFS. |
| **Digital Clipping** | `clipping_fraction` | 6.75e-06 | 0.0 | [0.0, 0.0002] | Measured sample clipping fraction (\|x\| >= 0.999) has median 0.0 and 99th percentile 4.30e-05. |
| **Silence Fraction** | `silence_fraction` | 0.09 | 0.06 | [0.0, 0.89] | Measured silence fraction (< -45 dBFS frames) has median 0.06 and 95th percentile 0.30. |
| **Speech Frame Ratio** | `speech_frame_ratio` | 0.71 | 0.74 | [0.0, 0.88] | Measured speech frame ratio has median 0.74 with 5th to 95th percentile range [0.50, 0.84]. |
| **Dynamic Range Proxy** | `energy_spread_proxy_db` | 28.63 dB | 25.14 dB | [6.15 dB, 111.05 dB] | Measured frame dynamic range proxy ($p_{90} - p_{10}$ frame dBFS) has median 25.14 dB and mean 28.63 dB. (Descriptive dynamic range proxy, NOT a true SNR). |

---

## 4. Feature Correlation & Redundancy Analysis

A total of **28 unique off-diagonal feature pairs** satisfy the collinearity threshold ($|r| \ge 0.85$), counting each symmetric pair once (ordered by descending $|r|$):

| Feature 1 | Feature 2 | Pearson $r$ |
| :--- | :--- | :---: |
| `duration_sec` | `sample_count` | +1.0000 |
| `dynamic_range_db` | `energy_spread_proxy_db` | +1.0000 |
| `rms_dbfs` | `energy_p90_dbfs` | +0.9947 |
| `rms_energy` | `frame_rms_mean` | +0.9914 |
| `spectral_centroid_hz_mean` | `spectral_rolloff_hz_mean` | +0.9666 |
| `peak_amplitude` | `peak_amplitude_dbfs` | +0.9609 |
| `pause_count` | `total_pause_duration_sec` | +0.9587 |
| `rms_energy` | `frame_rms_std` | +0.9519 |
| `rms_dbfs` | `energy_p50_dbfs` | +0.9518 |
| `energy_p90_dbfs` | `frame_rms_std` | +0.9251 |
| `energy_p10_dbfs` | `dynamic_range_db` | -0.9246 |
| `energy_p10_dbfs` | `energy_spread_proxy_db` | -0.9246 |
| `rms_energy` | `rms_dbfs` | +0.9244 |
| `energy_p50_dbfs` | `energy_p90_dbfs` | +0.9242 |
| `rms_dbfs` | `frame_rms_std` | +0.9176 |
| `energy_p50_dbfs` | `frame_rms_mean` | +0.9175 |
| `zero_crossing_rate_std` | `spectral_centroid_hz_std` | +0.9146 |
| `rms_energy` | `energy_p50_dbfs` | +0.9111 |
| `rms_energy` | `energy_p90_dbfs` | +0.9094 |
| `peak_amplitude_dbfs` | `energy_p90_dbfs` | +0.9072 |
| `frame_rms_mean` | `frame_rms_std` | +0.9043 |
| `peak_amplitude_dbfs` | `rms_dbfs` | +0.9015 |
| `rms_dbfs` | `frame_rms_mean` | +0.9006 |
| `energy_p90_dbfs` | `frame_rms_mean` | +0.8764 |
| `peak_amplitude` | `energy_p90_dbfs` | +0.8748 |
| `peak_amplitude` | `rms_dbfs` | +0.8726 |
| `longest_pause_sec` | `total_pause_duration_sec` | +0.8530 |
| `zero_crossing_rate_mean` | `spectral_centroid_hz_mean` | +0.8514 |

**Key Findings:**
1. `dynamic_range_db` and `energy_spread_proxy_db` are mathematically identical ($r = 1.000$) as both compute $p_{90} - p_{10}$ frame dBFS. In subsequent stages, one of these can be treated as redundant.
2. `duration_sec` and `sample_count` are perfectly collinear ($r = 1.000$) due to uniform 16 kHz sampling rate.
3. `rms_energy` and `frame_rms_mean` show near-perfect agreement ($r \approx 0.99$), confirming consistent frame-level energy tracking.

---

## 5. Exploratory Anomaly Investigation

A total of **145 unique clips** were identified across 7 directional extreme slices (up to top-25 per slice) spanning 5 core acoustic dimensions:
- **Duration (`duration_sec`):** `longest_duration` (top 25, upper tail) and `shortest_duration` (top 25, lower tail)
- **Dynamic Range Proxy (`energy_spread_proxy_db`):** `high_energy_spread_proxy` (top 25, upper tail) and `low_energy_spread_proxy` (top 25, lower tail)
- **Silence Fraction (`silence_fraction`):** `high_silence_fraction` (top 25, upper tail)
- **Speech Frame Ratio (`speech_frame_ratio`):** `low_speech_frame_ratio` (top 25, lower tail)
- **Digital Clipping (`clipping_fraction`):** `digital_clipping` (top 25, upper tail with clipping > 0)

Across these 7 directional slices (totaling 175 slice memberships), 28 clips appear in two slices and 1 clip appears in three slices (116 clips with single tags). Taking the deduplicated union yields exactly **145 unique clips**, ordered deterministically by `pair_id` ascending with multi-tag annotations and zero composite quality scoring.

A complete review table is saved to:
`outputs/audio_analysis/ranked_exploratory_review.csv`

### Sample Review Entries (Top Multi-Tagged Observational Extremes)

```csv
pair_id,audio_sha256,duration_sec,rms_dbfs,peak_amplitude_dbfs,clipping_fraction,silence_fraction,speech_frame_ratio,energy_spread_proxy_db,spectral_centroid_hz_mean,observational_tags
IISc_VaaniProject_M_Bihar_Araria_98814187_1233000000_GENERIC_0868_5013_6069.wav_790525b87cfa,790525b87cfa6191946a3706761fa895f5b4a54e73fc6fd0b8a3fa7a20f5b2a4,1.056,-29.06,-10.67,0.0,0.125,0.7596,23.41,1073.4,shortest_duration
IISc_VaaniProject_M_Bihar_Araria_Gudd71412_0457340000_GENERIC_0482_5938_9059.wav_f020c69c8aea,f020c69c8aea3ee596b16b8ca64225f05bbdcb570575b40b34ddf597b50a18c3,3.1214,-10.81,-0.0,6e-05,0.0645,0.8097,27.42,1294.44,digital_clipping
IISc_VaaniProject_M_Bihar_Araria_Gudd71412_0506460000_Araria-SPECIFIC_00881_9309_14c99ad2de86,14c99ad2de864437a6a32030baa01370867a12becbde44859f1c96632e59e86c,2.6339,-10.4,-0.0,2.4e-05,0.0077,0.0038,8.97,862.31,low_speech_frame_ratio; low_energy_spread_proxy
IISc_VaaniProject_M_Bihar_Begusarai_Anja96999_1055210000_GENERIC_1090_1770_7072._b96cbf697be9,b96cbf697be9b4c07291db7a76dfbc2ac4a74980061d2124f93489ba5a0bd9ae,5.3013,-15.0,-1.81,0.0,0.2462,0.7538,109.8,1018.39,high_energy_spread_proxy
IISc_VaaniProject_M_Bihar_Begusarai_Arvi97329_1555550000_GENERIC_0988_21896_2568_92bf4c38bf99,92bf4c38bf99bc51d3f7128b09ea712830cbfe6601f6668bc12ac36a2c24cab8,3.7831,-24.91,-11.8,0.0,0.016,0.0,6.82,1109.63,low_speech_frame_ratio; low_energy_spread_proxy
IISc_VaaniProject_M_Bihar_Begusarai_Isha63972_0548150000_Begusarai-SPECIFIC_0000_985af231d443,985af231d4438e8e8ff3077d4593a8d389836b15b69788672938270ebc11d607,1.8011,-11.91,-0.0,6.9e-05,0.0,0.809,22.73,983.63,digital_clipping
IISc_VaaniProject_M_Bihar_Begusarai_Mane67558_0744220000_GENERIC_0541_7488_14549_f242c63fc080,f242c63fc080f0defaf703be0aa2ac7f15b65be2a5eccc486bba2f5088a61ed1,7.0613,-17.05,-1.09,0.0,0.2116,0.7884,108.54,1077.54,high_energy_spread_proxy
IISc_VaaniProject_M_Bihar_Begusarai_Mane67558_0750200000_Begusarai-SPECIFIC_0058_8e52d2396523,8e52d2396523c31cfea17adba5d47cc5e0b0f2111336b6223a8bca9db474a77b,7.7547,-17.76,-0.81,0.0,0.2678,0.7322,107.53,1308.71,high_energy_spread_proxy
IISc_VaaniProject_M_Bihar_Begusarai_Raja57060_0759110000_GENERIC_0659_12424_1498_9f99bc984b1e,9f99bc984b1ef576527656cf651da1b30155c01faa29a316e1279cd54761f595,2.5594,-14.28,-0.0,7.3e-05,0.0,0.8268,21.53,1115.31,digital_clipping
IISc_VaaniProject_M_Bihar_Begusarai_Suni22108_1739440000_GENERIC_1204_1764_21153_e6d714d65f22,e6d714d65f223b6f79cf0f01c616ff30af0fc987f64cd70e68b0eb180fc458dc,19.3887,-16.92,-1.32,0.0,0.0867,0.795,29.42,1103.11,longest_duration
```

**Exploratory Audit Notice:**
These clips represent observational extremes across measured acoustic dimensions, compiled strictly to prioritize qualitative human inspection. These acoustic measurements do not imply defectiveness, poor quality, transcription error, or listener difficulty.

---

## 6. Generated Artifacts

- **Summary Statistics:** `outputs/audio_analysis/summary_statistics.csv`
- **Correlation Matrix:** `outputs/audio_analysis/feature_correlations.csv`
- **Ranked Exploratory Review:** `outputs/audio_analysis/ranked_exploratory_review.csv`
- **Visualizations:**
  - `outputs/audio_analysis/distribution_overview.png`
  - `outputs/audio_analysis/correlation_heatmap.png`
  - `outputs/audio_analysis/feature_scatter_plots.png`
