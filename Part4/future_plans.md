# Part 4 future plans

## Naturalness

Current method (mid-term): frozen wav2vec2-base features + UTMOS score, ridge regression fitted on the MANGO train split (`naturalness/ridge.py`, `run_baseline.py --model ssl_ridge`). It separates human from synthetic speech well but does not rank TTS systems against each other better than UTMOS (dev TTS-only agreement: Hindi 0.199 → 0.102, Tamil 0.301 → 0.369).

### 1. Text-aware content feature
- UTMOS's paper had a phoneme encoder that compared the phonemes it heard with a "reference sequence". The challenge did not give out the texts, so that reference was guessed by clustering ASR outputs. The released model we use (SpeechMOS `utmos22_strong`) has no phoneme encoder at all.
- Part 4's manifest gives us the intended `text`, so we can compare what the clip says with what it should say, which is better information than UTMOS had.
- Plan: add one feature to the ridge model, content mismatch = CER(Whisper transcript of the clip, intended text). Reuse `common/asr.py` and the pronunciation CER code. Expose it as a `run_baseline.py` flag.
- MANGO ships no texts. Use Whisper transcripts of each sentence's REF clip (a human reading) as the intended text for all five clips of that sentence, or recover the original corpus texts from the file names.
- Controlled comparison: ridge with and without the feature, same split and metric code. Main target: TTS-only agreement and TTS-vs-TTS pairwise errors.
- Expected gain is modest (small gain from the phoneme encoder in the UTMOS ablation). No gain is also a finding: MANGO's TTS differences would then be about prosody and audio quality, not content.

### 2. Fix TTS-vs-TTS ranking
- Train with a ranking loss on pairs of same-sentence TTS clips, so the model learns the small differences listeners hear between systems, not only human vs synthetic.
- Add TTS systems beyond MANGO's three to the training data.
- Pool Hindi and Tamil training data.

### 3. Fine-tune on competition-format ratings
- After the mid-term, fine-tune on the organizers' two-listener ratings of our contributed Part 4 test set.
