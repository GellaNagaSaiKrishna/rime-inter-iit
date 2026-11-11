# Phase-2 data

All data is real recorded speech. No generated or synthetic data is used.

## FLEURS (public)

Source: [google/fleurs](https://huggingface.co/datasets/google/fleurs). Conneau et al., "FLEURS: Few-Shot Learning
Evaluation of Universal Representations of Speech", IEEE SLT 2022. License: **CC-BY-4.0**. The audio here is unchanged
FLEURS audio, redistributed with this attribution.

| Path | What it is |
|---|---|
| `fleurs_dev_set/manifest.csv` | the 240 FLEURS dev items. Columns: `item_id`, `speaker`, `gender`, `enroll_lang`, `enroll_dur`, `target_lang`, `text`, `enroll_file`, `fleurs_source` |
| `fleurs_dev_set/enrollment/` | the 12 enrollment clips (FLEURS **test** split; 4 per language, 2 female and 2 male, 21-25 s) |
| `inlp_train_files.csv` | the 1,010 clips used to learn the INLP language projection: the whole FLEURS **dev** split for hi_in, ta_in and en_us. Too large for git (about 500 MB), so it is listed here and downloaded with `fetch_fleurs.sh` |
| `fetch_fleurs.sh` | downloads the FLEURS hi/ta/en dev and test splits: `bash fetch_fleurs.sh <out dir>` |

Target sentences: FLEURS sentence ids 1660, 1669, 1676, 1677, 1679, 1687, 1692, 1698, 1700 and 1703. These are
parallel in hi, ta and en, have 6-20 words and contain no digits. Each speaker is cloned into these 10 sentences in
each of the two other languages. The dev and test splits do not overlap, so no evaluation clip is used to learn the
projection.

## Our own recordings (not in git)

The 3 team speakers (A, B, C: 60 sentences plus 3 enrollment clips) are personal voice recordings with signed consent.
They are kept on the team machine at `/mnt/HDD/rime/saikrishna/wav` and in `part2_test_set.zip`, not on GitHub. Their
sentence texts are in `../../midterm phase-1/data/transcripts.csv`.
