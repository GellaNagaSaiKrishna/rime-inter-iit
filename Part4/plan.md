# Automatic evaluator for Indian TTS

## Naturalness

Baselines: UTMOSv2, UTMOS
Languages: Hindi, Tamil
Dev data: MANGO

### Baseline results (MANGO MUSHRA, split by text 70/15/15, seed 42)

Code: `naturalness/run_baseline.py`. Human target = mean MUSHRA score per clip (0-100).

| Model | Lang | Dev SRCC | Test SRCC | Dev pairwise | Test pairwise | Dev SRCC w/o ANC | Test SRCC w/o ANC |
|---|---|---|---|---|---|---|---|
| UTMOSv2 | Hindi | -0.240 | -0.261 | 0.433 | 0.400 | -0.242 | -0.192 |
| UTMOSv2 | Tamil | 0.455 | 0.364 | 0.720 | 0.627 | 0.505 | 0.468 |
| UTMOS | Hindi | 0.142 | 0.106 | 0.533 | 0.533 | 0.284 | 0.321 |
| UTMOS | Tamil | 0.596 | 0.638 | 0.760 | 0.753 | 0.558 | 0.587 |

Note: Hindi listeners rated the ANC anchor 70.8/100, above all three TTS systems; the Tamil anchor got 20.1.
