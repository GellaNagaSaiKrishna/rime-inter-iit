# Step 5 results

## 0. Validity: is p_target higher for native speech?

| target   |   native FLEURS p_target |   n |   our real non-native p_target |   n  | native higher   |
|:---------|-------------------------:|----:|-------------------------------:|-----:|:----------------|
| Hindi    |                    0.98  |  10 |                          0.966 |   20 | True            |
| Tamil    |                    0.684 |  10 |                          0.84  |   20 | False           |
| English  |                    0.98  |  10 |                          0.94  |   20 | True            |

## 1. target_lang − short_enroll (own set: same person, same length, prompt language differs)

| measure            |    diff |   ci_lo |   ci_hi |   n | ci_excludes_0   |
|:-------------------|--------:|--------:|--------:|----:|:----------------|
| p_target           |  0.0108 | -0.0087 |  0.036  |  60 | False           |
| gop                | -0.0335 | -0.0883 |  0.006  |  60 | False           |
| speaker_similarity | -0.0154 | -0.02   | -0.0112 |  60 | True            |
| intelligibility    | -0.0028 | -0.0058 |  0.0005 |  60 | False           |

## 1hi. same, target Hindi only

| measure            |    diff |   ci_lo |   ci_hi |   n | ci_excludes_0   |
|:-------------------|--------:|--------:|--------:|----:|:----------------|
| p_target           | -0.0039 | -0.009  |  0.0013 |  20 | False           |
| gop                | -0.1175 | -0.261  |  0.0005 |  20 | False           |
| speaker_similarity | -0.0214 | -0.0313 | -0.0121 |  20 | True            |
| intelligibility    | -0.0042 | -0.0097 |  0.0007 |  20 | False           |

## 1ta. same, target Tamil only

| measure            |    diff |   ci_lo |   ci_hi |   n | ci_excludes_0   |
|:-------------------|--------:|--------:|--------:|----:|:----------------|
| p_target           | -0.0127 | -0.0422 |  0.0187 |  20 | False           |
| gop                |  0.0138 | -0.0011 |  0.0293 |  20 | False           |
| speaker_similarity | -0.0144 | -0.0213 | -0.0074 |  20 | True            |
| intelligibility    | -0.0041 | -0.0111 |  0.0039 |  20 | False           |

## 1en. same, target English only

| measure            |    diff |   ci_lo |   ci_hi |   n | ci_excludes_0   |
|:-------------------|--------:|--------:|--------:|----:|:----------------|
| p_target           |  0.0489 |  0.0001 |  0.1194 |  20 | True            |
| gop                |  0.0033 | -0.0033 |  0.0104 |  20 | False           |
| speaker_similarity | -0.0105 | -0.0148 | -0.0061 |  20 | True            |
| intelligibility    |  0      |  0      |  0      |  20 | False           |

**Kill rule on check 1:** REJECTED: CI includes 0 for both p_target and GOP

## 2. native − base (FLEURS), per enrollment → target pair

| pair            |   Δp_target | CI                |    ΔGOP | CI                |   Δsimilarity |    ΔCER |
|:----------------|------------:|:------------------|--------:|:------------------|--------------:|--------:|
| English → Hindi |      0.081  | [0.03, 0.1491]    |  0.0684 | [-0.0415, 0.1822] |       -0.1559 |  0.0085 |
| English → Tamil |      0.1514 | [0.0753, 0.2336]  |  0.0599 | [0.0, 0.1187]     |       -0.0739 |  0.1167 |
| Hindi → English |      0.147  | [0.0887, 0.2162]  |  0.1855 | [0.1236, 0.2625]  |       -0.2825 | -0.0158 |
| Hindi → Tamil   |      0.0093 | [-0.0171, 0.0359] |  0.1494 | [0.0979, 0.2043]  |       -0.1093 | -0.0292 |
| Tamil → English |      0.155  | [0.1001, 0.2155]  |  0.0705 | [0.0162, 0.1419]  |       -0.2807 | -0.0005 |
| Tamil → Hindi   |      0.0017 | [0.0001, 0.0035]  | -0.0506 | [-0.1092, 0.0041] |       -0.1045 |  0.0091 |

## 3. base: p_target per enrollment → target pair (FLEURS)

| pair            |   p_target | CI             |   wrong language |   n |
|:----------------|-----------:|:---------------|-----------------:|----:|
| English → Hindi |      0.915 | [0.854, 0.966] |                2 |  40 |
| English → Tamil |      0.76  | [0.670, 0.841] |                4 |  40 |
| Hindi → English |      0.831 | [0.761, 0.891] |                1 |  40 |
| Hindi → Tamil   |      0.922 | [0.904, 0.939] |                0 |  40 |
| Tamil → English |      0.831 | [0.770, 0.888] |                1 |  40 |
| Tamil → Hindi   |      0.995 | [0.993, 0.996] |                0 |  40 |

## Means per condition

| set    | system                    |   p_target |    gop |   speaker_similarity |   intelligibility |   wrong_language |
|:-------|:--------------------------|-----------:|-------:|---------------------:|------------------:|-----------------:|
| fleurs | fleurs_native_ref_k0      |      0.881 | -0.515 |                0.605 |             0.116 |            0.067 |
| fleurs | omnivoice_k0              |      0.875 | -0.485 |                0.922 |             0.054 |            0.033 |
| fleurs | omnivoice_native_k0       |      0.966 | -0.404 |                0.755 |             0.069 |            0     |
| own    | omnivoice_k0              |      0.923 | -0.44  |                0.98  |             0.016 |            0.017 |
| own    | omnivoice_short_enroll_k0 |      0.925 | -0.44  |                0.98  |             0.017 |            0.017 |
| own    | omnivoice_target_lang_k0  |      0.936 | -0.473 |                0.965 |             0.014 |            0     |
| own    | real                      |      0.915 | -0.602 |                0.97  |             0.039 |            0     |
