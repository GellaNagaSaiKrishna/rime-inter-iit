# Speaker Notes

Script for the 7-minute talk, at about 130 words per minute. Target 6:30 so there is a buffer. Every number matches the report.

| Slide | Topic | Time |
| --- | --- | --- |
| 1 | Title | 0:10 |
| 2 | Overview | 0:30 |
| 3 | Part 1 | 0:45 |
| 4 | Part 2, the problem | 0:35 |
| 5 | Part 2, H1 | 0:30 |
| 6 | Part 2, H2 | 0:30 |
| 7 | Part 2, H3 | 0:35 |
| 8 | Part 2, final voice | 0:35 |
| 9 | Part 3, method | 0:20 |
| 10 | Part 3, results | 0:25 |
| 11 | Part 4 | 0:40 |
| 12 | What carries over, and limits | 0:35 |

## 1. Title

We are Team 3089. We made one voice system for Indian languages.

## 2. Overview

Part 1 cleans Maithili training data. Part 2, our lead part, clones a voice into Hindi, Tamil, English and Maithili. Part 3 makes that voice read amounts, dates and IDs correctly. Part 4 scores the audio without listeners. One frozen voice runs through all four, and each part has a baseline and a controlled comparison.

## 3. Part 1

Of Vaani’s 465 hours, only 21 are transcribed, and baseline precision is just 76.6% due to Hindi bleed-through and noise. 
Since Maithili and Hindi sound alike, grammar markers like achi and chal work best. Our rule, OP2, checks audio quality, then keeps clips via Maithili grammar — no tha — or an audio-LID and ASR rescue.
In the table, just blocking Hindi hits 87.9, tight rescue hits 94.3, and forcing all signals drops to 6.6 hours. OP2 gets 97.8% precision while keeping 7.6 hours. Over to Part 2.

## 4. Part 2, the problem

From 30 seconds of a person speaking one language, the clone must speak four. The system cuts a 5 to 10 second window from that clip. It becomes the audio prompt, and in some cloners a speaker vector too, so voice and language arrive together. In our first base, maya2-native, 38 of 240 outputs come out in the wrong language. We test three hypotheses: where the language sits, whether removing it helps, and what happens when it cannot be removed.

*Point at:* the window, then the arrows into the cloner, then the band.

## 5. Part 2, H1

First, where does the language sit? We train a linear probe on maya2-native's speaker vector. It reads the enrollment language at 99.5%. We then project out the directions the probe uses, two dimensions per round. After 6 of 192 dimensions, language falls to 42.5%, close to chance at 39%, while gender stays at 100%. We fixed the number of rounds before generating any audio.

*Point at:* the dark steps of the diagram, then the language line falling while gender stays flat.

## 6. Part 2, H2

Second, does removing it help? Only the speaker vector changes here: same prompt, text, checkpoint and seed. With best of four seeds, CER halves from 0.119 to 0.059, and wrong-language outputs fall from 38 to 5. The voice costs 0.027 similarity. Dropping the speaker vector entirely costs almost three times that. So the language can be removed while keeping most of the voice.

*Point at:* the bold point, then "No speaker memory" at the far left.

## 7. Part 2, H3

But maya2-native was released after the problem statement, so it is not an eligible baseline. The best eligible cloner, OmniVoice, has only an audio prompt, so there is no vector to project. We tried six training-free fixes. A native speaker's prompt sounds native but loses the voice. Converting the voice back costs intelligibility. No arm is both more native and voice-keeping. In this kind of model, voice, accent and language come from one input.

*Point at:* the shaded corner labelled "none", then "Native or closest native" at the top left.

## 8. Part 2, final voice

So we changed the weights. We fine-tuned the top 8 of 28 layers for 9 minutes, on our Part 1 Maithili data with FLEURS replay. On the organisers' test set it scores 3.446 of 3.5 against 3.474 for stock, a tie within the confidence interval. Both clones are above the speakers' own recordings in similarity, so that part is capped. It adds Maithili. It did not improve the accent, because no training clip pairs an accented voice with native speech.

*Point at:* "Points of 3.5", then the Maithili row.

## 9. Part 3, method

Templates are filled by code, and rules write the spoken form, so every training label is correct. A 1.5B model learns them, and a verifier falls back to rules.

## 10. Part 3, results

On Tamil-English, facts heard correctly rise from 0.31 to 0.74, because the 24B baseline often translates into Hindi. On other teams' replies, the text-level gain is +0.27. It takes 0.5 seconds per reply against 327. Against the rules alone the model ties in audio, so most of the gain is the correct spoken forms.

## 11. Part 4

- Moving on to Part 4, let's look at how we improved the baseline for each evaluation criterion.
- In each row, the first line shows the baseline, while the second shows our approach, with the changes highlighted in dark.
- For naturalness, we combined a frozen wav2vec2 layer with UTMOS and trained a ridge regression head using native listener ratings. This improved Hindi agreement from 0.087 to 0.391.
- For pronunciation and minimal pairs, we replaced Whisper with MMS CTC, without a language model, to directly score the intended text. This improved Hindi word identification from 0.825 to 0.975.
- For similarity, we replaced WavLM-SV with ECAPA-TDNN.
- However, one limitation remains: on the end-term sets, both evaluators still tend to score Hindi human recordings lower than TTS.

## 12. What carries over, and limits

To conclude, we have four key findings that generalise across our experiments.

First, using a separate speaker vector allows us to control the language independently. Second, when conditioning only on an audio prompt, correcting the accent requires training. Third, for TTS, numbers need to be written in their spoken form. And fourth, a smaller model trained on spoken forms can outperform a much larger 24-billion-parameter model.

However, there are some limitations. Our development datasets are small and partly team-written, we use ASR as a substitute for human listeners, and our precision estimates may be optimistic. Additionally, Maithili cannot yet be evaluated automatically.

Thank you.

## Likely questions

- Why did the lead method not ship? OmniVoice has one conditioning input, so INLP has no vector to act on. maya2-native has one but was released after the problem statement, so it is not an eligible baseline. Slides 7 and A4.
- Did fine-tuning fix the accent? No. p(target) is 0.906 against 0.912 for stock, and each system has 2 wrong-language outputs of 75. No training clip pairs an accented prompt with native speech. Slides 8 and A4.
- Why is the final voice not better than stock? Similarity is capped, CER comes from digits, and the training data never pairs an accented voice with native speech. Slide A4.
- How do you know Maithili improved? Automatic language ID cannot separate Maithili from Hindi (P(mai) about 0.001), so it rests on listeners. CER is on par with stock. Slide A4.
- Is the 0.978 precision optimistic? Yes, it is measured on the pairs the rule was chosen on, with one annotator. Slide A1.
- Does the learned frontend beat the rules? Only in coverage of formats the rules miss (exact match 0.97 vs 0.46 on unseen templates). In audio it ties. Slide A5.
- Why does naturalness fail on the end-term sets? Not measured. The baseline fails the same way (Hindi AUC 0.24, ours 0.26), so it is a domain shift, not our head alone. One candidate is that the teams' human clips were recorded outside a studio, unlike MANGO's real speech. These are label-free checks, and the official Part 4 results come from the organisers. Slide A12.
- What is AUC? The chance that a random human clip scores above a random TTS clip. 0.5 is chance, so 0.26 means TTS scores higher in about three of four pairs.
- How do you know the pronunciation score agrees with listeners? We do not yet. Our dev data has no listener ratings for pronunciation, so error detection stands in: the score must be higher for the text spoken than for its minimal-pair partner. Hindi 0.925 to 0.975, Tamil 0.550 to 0.700. Slide A9.
- Is it reproducible? Rerunning the frozen commands reproduced all Part 1 and Part 2 clips byte for byte and both Part 3 rewrite sets. Every comparison changes one factor, and every CI follows Appendix A with the same draws for both systems.
- Did you change anything after the freeze? One 24-line Part 3 wrapper for a date-parsing crash on one reply. No frozen file changed, and the other 49 replies are identical. Slide A6.
- Compute? Slide A14.
