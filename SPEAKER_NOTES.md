# Speaker Notes

Script for the 7-minute talk, at about 130 words per minute. Target 6:30 so there is a buffer. Every number matches the report.

| Slide | Topic | Time |
| --- | --- | --- |
| 1 | Title | 0:10 |
| 2 | Overview | 0:30 |
| 3 | Part 1 | 0:45 |
| 4 | Part 2, problem and H1 | 0:40 |
| 5 | Part 2, H2 | 0:35 |
| 6 | Part 2, H3 | 0:35 |
| 7 | Part 2, final voice | 0:45 |
| 8 | Part 3 | 0:45 |
| 9 | Part 4 | 0:40 |
| 10 | Rigour and reproducibility | 0:30 |
| 11 | What carries over | 0:25 |

## 1. Title

We are Team 3089. We built one voice system for Indian languages, in four parts.

## 2. Overview

Part 1 cleans Maithili training data. Part 2, our lead part, clones a voice into Hindi, Tamil, English and Maithili. Part 3 makes that voice read amounts, dates and IDs correctly. Part 4 scores the audio without listeners. One frozen voice runs through all four, and each part has a baseline and a controlled comparison.

## 3. Part 1

Of Vaani’s 465 hours, only 21 are transcribed, and baseline precision is just 76.6% due to Hindi bleed-through and noise. 
Since Maithili and Hindi sound alike, grammar markers like achi and chal work best. Our rule, OP2, checks audio quality, then keeps clips via Maithili grammar — no tha — or an audio-LID and ASR rescue.
In the table, just blocking Hindi hits 87.9, tight rescue hits 94.3, and forcing all signals drops to 6.6 hours. OP2 gets 97.8% precision while keeping 7.6 hours. Over to Part 2.

## 4. Part 2, problem and H1

The enrollment is 30 seconds in one language, so voice and language arrive in the same audio. Our hypothesis: the speaker vector carries the language, and we can remove it. A linear probe reads the enrollment language at 99.5%. Projecting out 6 of 192 dimensions brings it to 42.5%, near chance, while gender stays at 100%.

## 5. Part 2, H2

With only the speaker memory changed, this projection with best-of-4 halves CER from 0.119 to 0.059 and cuts wrong-language outputs from 38 to 5. It costs 0.027 similarity, far less than dropping the speaker memory.

## 6. Part 2, H3

The eligible base, OmniVoice, has no separate speaker vector. We tried six training-free fixes: native prompts make speech native but lose the voice, and converting the voice back costs intelligibility. No arm is both native and voice-keeping, so the fix has to be in the weights.

## 7. Part 2, final voice

So we fine-tuned the top 8 of 28 layers for 9 minutes on our Part 1 data with FLEURS replay. On the organisers' test set it scores 3.446 of 3.5 against 3.474 for stock, a tie within the confidence interval. Similarity is capped for both. The gap is Hindi CER, mostly on items with digits. With our Part 3 frontend in front, the gap halves. Our lead method did not transfer to this base, and the report explains why.

## 8. Part 3

Templates are filled by code, and rules write the spoken form, so every training label is correct. A 1.5B model learns them, and a verifier falls back to rules. On Tamil-English, facts heard correctly rise from 0.31 to 0.74, because the 24B baseline often translates into Hindi. On other teams' replies, the text-level gain is +0.27. It takes 0.5 seconds per reply against 327. Against the rules alone the model ties in audio, so most of the gain is the correct spoken forms.

## 9. Part 4

- Moving on to Part 4, let's look at how we improved the baseline for each evaluation criterion.
- In each row, the first line shows the baseline, while the second shows our approach, with the changes highlighted in dark.
- For naturalness, we combined a frozen wav2vec2 layer with UTMOS and trained a ridge regression head using native listener ratings. This improved Hindi agreement from 0.087 to 0.391.
- For pronunciation and minimal pairs, we replaced Whisper with MMS CTC, without a language model, to directly score the intended text. This improved Hindi word identification from 0.825 to 0.975.
- For similarity, we replaced WavLM-SV with ECAPA-TDNN.
- However, one limitation remains: on the end-term sets, both evaluators still tend to score Hindi human recordings lower than TTS.

## 10. Rigour and reproducibility

Every comparison changes one factor, and every CI follows Appendix A with the same draws for both systems. Rerunning the frozen commands reproduced all Part 1 and Part 2 clips byte for byte and both Part 3 rewrite sets. We disclose one 24-line wrapper for a date-parsing crash on one reply.

## 11. What carries over

Three findings carry over. In an audio-prompt cloner, voice, accent and language come from one input. A voice reads numbers only in the language it speaks. And small models trained on code-generated spoken forms beat a prompted 24B model. Thank you.

## Likely questions

- Why did the lead method not ship? OmniVoice has one conditioning input, so INLP has no vector to act on. maya2-native has one but was released after the problem statement, so it is not an eligible baseline. Slides 6 and A4.
- Why is the final voice not better than stock? Similarity is capped, CER comes from digits, and the training data never pairs an accented voice with native speech. Slide A4.
- How do you know Maithili improved? Automatic language ID cannot separate Maithili from Hindi (P(mai) about 0.001), so it rests on listeners. CER is on par with stock. Slide A4.
- Is the 0.978 precision optimistic? Yes, it is measured on the pairs the rule was chosen on, with one annotator. Slide A1.
- Does the learned frontend beat the rules? Only in coverage of formats the rules miss (exact match 0.97 vs 0.46 on unseen templates). In audio it ties. Slide A5.
- Why does naturalness fail on the end-term sets? Not measured. The baseline fails the same way (Hindi AUC 0.24, ours 0.26), so it is a domain shift, not our head alone. One candidate is that the teams' human clips were recorded outside a studio, unlike MANGO's real speech. These are label-free checks, and the official Part 4 results come from the organisers. Slide A11.
- What is AUC? The chance that a random human clip scores above a random TTS clip. 0.5 is chance, so 0.26 means TTS scores higher in about three of four pairs.
- How do you know the pronunciation score agrees with listeners? We do not yet. Our dev data has no listener ratings for pronunciation, so error detection stands in: the score must be higher for the text spoken than for its minimal-pair partner. Hindi 0.925 to 0.975, Tamil 0.550 to 0.700. Slide A8.
- Compute? Slide A13.
