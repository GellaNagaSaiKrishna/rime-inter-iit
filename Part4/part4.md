# Part 4 requirements

## Glossary

- Mean opinion score (MOS): listeners rate speech quality from 1 to 5
- Text-to-speech (TTS): software that reads text aloud
- Automatic speech recognition (ASR): speech to text
- Minimal pair: Two words that differ by one sound and mean different things (पल / फल)
- Transliteration: Writing a word in another script: mera ↔ मेरा
- Spearman correlation: How well two rankings agree (to check the automated ranking vs human ranking), from −1 to 1

## Task

An automatic evaluator for Indian TTS's speech that agrees with native
listeners on all three criteria, in Hindi and Tamil:

1. Naturalness: does it sound human?
2. Pronunciation accuracy: are the sounds right, including contrasts that change meaning, like aspiration (pal/phal), retroflex vs dental (ट/त), double consonants (patā/pattā), vowel length and nasal vowels?
3. Speaker similarity: does it sound like the intended person?

Your metric can be language-specific, speaker-specific or language-agnostic.

Extras (Novelty):

1. Delivery: judge whether speech carries a requested pace or tone, or the prosody a sentence needs, such as a question marked only by pitch.
2. Conversational naturalness: judge whether speech sounds conversational rather than read.
3. Explained scores: point to the word or sound that was mispronounced, not only a number.

## Naturalness

Baselines: UTMOS, UTMOSv2
Languages: Hindi, Tamil
Dev data: MANGO (problem: ratings are from 1-100)

Baselines:

For the Minimal-Pair baseline, a standard open-source ASR (like Whisper) is the most straightforward choice. You simply have the ASR transcribe the audio and write a script to check if its output closer matches the target_word or the contrast word.


## Pronunciation

### ASR Proxy method

Pass the synthesized audio through the ASR. If the ASR correctly transcribes the intended text, the pronunciation is good. You measure the Character Error Rate (CER) or Word Error Rate (WER) against the target text. Your pronunciation score is a function of that error (e.g., $Score = 1 - CER$, scaled to your 1-5 rating range), or you can extract the ASR model's internal confidence score/log-probabilities.

ASR Models:

1. AI4Bharat IndicConformer: Available on GitHub/Hugging Face, these are state-of-the-art for Indian languages.
2. Whisper (Large-v3): OpenAI’s open-source weights perform exceptionally well on Hindi and Tamil.
