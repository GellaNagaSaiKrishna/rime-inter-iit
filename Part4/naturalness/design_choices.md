# Naturalness: design choices

Our method is `ridge.py`, run with `python run_baseline.py --model ssl_ridge`. This file explains why it is built this way and how it works.

## Why ridge regression

### The goal
For each clip we have numbers that describe how it sounds. We want to turn them into "what would Indian listeners rate this?". The simplest learnable way is a weighted sum:

```
score = w1·feature1 + w2·feature2 + … + w769·feature769 + bias
```

Learning means finding the weights that make these scores match the listener ratings on the training clips. That is linear regression.

### Why plain linear regression fails here
- There are 769 weights to learn: 768 wav2vec2 numbers plus 1 UTMOS score.
- There are only about 350 training clips (70 sentences × 5 systems).
- With more unknowns than examples, infinitely many weight settings fit the training clips perfectly. Most of them are nonsense: huge positive and negative weights that cancel out on exactly these clips. They memorise the training clips and fail on new ones. This is overfitting.

Small example: predicting a student's grade from 3 things with only 2 students. Some set of weights always fits both students exactly, even when the weights mean nothing.

### What ridge adds: a penalty for large weights
Ridge minimises:

```
(prediction errors)²  +  α × (w1² + w2² + … + w769²)
```

- The first part says "fit the ratings". The second says "keep the weights small".
- Among all the fits, ridge picks the gentlest one. It spreads small weights over many features instead of betting heavily on a few, and that generalises better to new clips.
- α (alpha) is the knob. α = 0 is plain regression, which overfits. A huge α pushes every weight to almost zero, so the model predicts nearly the same score for every clip. We choose α from the data (step 4).

### Why not something bigger
- Fine-tuning wav2vec2 (95M weights) on 350 clips would overfit badly, and it is slow.
- A small neural network head has more knobs and needs more data and tuning. With 350 clips it is unlikely to beat ridge.
- Ridge is solved in one step of linear algebra (milliseconds), gives the same answer on every run, and has a single knob. On a tiny dataset it is the safest choice that can still learn.

## How it works, step by step (`ridge.py`)

### Step 1: turn each clip into numbers (`ssl_features`)
- Each clip is converted to one channel at 16 kHz and passed once through frozen `facebook/wav2vec2-base`, pinned to a fixed revision.
- wav2vec2 has 13 layers, and each gives 768 numbers per 20 ms of audio.
- Each layer is averaged over time, so every clip becomes a fixed 13 × 768 table, whatever its length.
- Early layers describe raw sound: pitch, buzz, noise. Later layers describe more abstract things, closer to words.
- The features are cached in `results/feats_w2v2base_{lang}.npz`, so later runs skip this step.

### Step 2: build the input for one layer (`features`)
One layer's 768 numbers plus the UTMOS score as number 769. The model can lean on UTMOS where it helps and ignore it where it does not. The UTMOS scores come from the baseline's cache (`results/preds_utmos_{lang}.csv`).

### Step 3: put all features on the same scale (`make_model`)
`StandardScaler` shifts and stretches each feature to mean 0 and spread 1. Without it, the penalty would be unfair: a feature measured in large units needs only a tiny weight, so it would escape the penalty.

### Step 4: choose the layer and α fairly (cross-validation inside train)
- Which layer and which α are best is not known in advance: 13 layers × 5 α values (1, 10, 100, 1000, 10000) gives 65 combinations.
- To compare them without touching dev or test, we cross-validate inside train:
  - Split the 70 training sentences into 5 groups of 14.
  - Fit on 4 groups (56 sentences) and predict the 5th. Repeat 5 times, so each group is held out once.
  - Average the Spearman correlation over the 5 held-out groups.
- The groups are by sentence (`GroupKFold`). All 5 versions of a sentence stay together, so the check is "can it judge a sentence it has never heard?", not "can it recognise the same sentence again?".
- Chosen: Hindi layer 3, Tamil layer 4, both α = 100. Low layers make sense, because naturalness is mostly about sound quality and artefacts, not word meaning.

### Step 5: refit and predict
Fit once on all 70 training sentences with the chosen settings, then score every clip. Only the dev and test scores are used in the results.

The model predicts on MUSHRA's 0–100 scale directly. That is fine, because both official measures depend only on order, never on the exact numbers.

## Other choices
- Split by sentence, 70/15/15, seed 42 (`splits/`), so no sentence is both trained on and evaluated.
- MANGO's 0–100 ratings are kept. For the two-listener filter, one point on the official 1–5 scale is taken as 25 MUSHRA points.
- MANGO has about 100 raters per clip, so the official two-listener measures are averaged over all pairs of raters (`metrics.py`).
- The baseline is UTMOS, the best of UTMOS, UTMOSv2 and IndicMOS on dev.

## Results (MANGO dev split, all five systems, 75 clips)

| Measure | Language | UTMOS (baseline) | Ridge (current) | Listener ceiling |
|---|---|---|---|---|
| agreement_with_listeners | hi | 0.087 | 0.414 | 0.467 |
| agreement_with_listeners | ta | 0.495 | 0.770 | 0.805 |
| pairwise_ranking | hi | 0.558 | 0.742 | – |
| pairwise_ranking | ta | 0.734 | 0.895 | – |

Known failure: TTS-only agreement does not improve (Hindi 0.199 → 0.102, Tamil 0.301 → 0.369), because the model mostly learns human against synthetic. See `../future_plans.md`.
