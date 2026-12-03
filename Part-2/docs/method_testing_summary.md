# Part 2: what we tested and what we learned

*Status on 3 Dec 2026. Part 2 is our lead part.*

## The task in one line

Take a ≤30 s clip of a person speaking one language (Hindi, Tamil or English), and make that **same person** speak
the other languages **with a native accent**.

## Short answer

- **We have not beaten the baseline yet** on the official automatic scores.
- We found **why it is hard**: the baseline model takes the voice, the accent and the language from one place
  (the voice clip), so they come as one package.
- That finding points to the next method: give the model a **separate input for the voice**.

## How we measure

- **Similarity:** does it sound like the person? (higher is better, max 1)
- **CER:** how many characters a speech recogniser gets wrong (lower is better)
- **Native-sounding:** how sure a language detector is that the speech is the target language (higher is better;
  this measure does not work for Tamil)
- **Points:** official formula, `2 × similarity + 1.5 × (1 − CER)`, maximum 3.5

Test set: 240 cross-language clips from 12 public FLEURS speakers, plus 60 from our 3 team speakers.

## Step by step

### 1. A new baseline

Our old baseline, maya2-native, was released after the problem statement, so it is not allowed. We tested three
allowed models. **OmniVoice won clearly** and is our new baseline. It also beats our mid-term system.

| Model | Points | Similarity | CER |
|---|---|---|---|
| **OmniVoice** | **3.26** | 0.92 | 0.05 |
| Our mid-term system (on maya) | 3.19 | 0.89 | 0.06 |
| maya2-native (not allowed) | 3.15 | 0.92 | 0.12 |
| svara-beta | 2.87 | 0.83 | 0.20 |
| dhee-indic-f5 | 2.83 | 0.82 | 0.21 |

### 2. Listening: where does OmniVoice fail?

We listened to 55 of its worst and random clips: Hindi 18, English 16 (+8 by a second listener), Tamil 21
(native listener Kavin).

- The **voice is fine**: "same person" in 58 of 63 labels.
- The **accent is the problem**: an English speaker's Hindi sounds English, and a Hindi speaker's English sounds
  Hindi. The accent comes from the language of the voice clip.

| | Hindi | Tamil | English |
|---|---|---|---|
| Pronunciation "native" | 10 / 18 | 14 / 21 | 16 / 24 |
| Naturalness (1–5) | 3.94 | **4.33** | 3.79 |
| Where accents come from | English-enrolled speakers only | English-enrolled speakers (5 of 10 accented; Hindi-enrolled 2 of 11) | Hindi-enrolled speakers |

**Tamil in detail**
- Tamil sounds the most natural of the three. Hindi → Tamil sounds native almost every time: the two languages share
  many sounds (like retroflex consonants) that English does not.
- Accents come from **English-enrolled speakers**, mostly one voice: speaker `Fen1` has 4 of 5 clips accented.
- Identity drift appears for one speaker only (`Fen3`, 3 of 4 clips), so it looks speaker-specific.
- Prosody (unnatural rhythm) shows up mostly for Hindi-enrolled speakers.
- Whisper's Tamil CER is not reliable: clips rated native and fine have CER up to 0.32.

**The rule across all three languages:** the further the enrolled language's sounds are from the target's
(English → Hindi or Tamil, Hindi → English), the more accent leaks into the clone.

### 3. Experiments to fix the accent (none needs training)

| # | What we tried | Idea | Result |
|---|---|---|---|
| 1 | Same person's clip in the target language | maybe the clip's language causes the accent | ❌ no change: our speakers are accented in that language too |
| 2 | A native speaker's clip | take the accent from a native | ✅ sounds native, ❌ sounds like a different person |
| 3 | Native clip + voice conversion (OpenVoice, kNN-VC) | convert the voice back afterwards | ❌ the voice comes back only a little, and more mistakes |
| 4 | The native voice that sounds most like our speaker | start closer to the right voice | ❌ even the closest native voice is a different person |
| 5 | Native clip + our speaker's clip, joined into one | voice from one part, accent from the other | ❌ the **last** part decides voice, accent *and* language together |

### 4. All results in one table (240 FLEURS clips)

| Method | Points | Similarity | CER | Native-sounding |
|---|---|---|---|---|
| **OmniVoice baseline** | **3.26** | **0.92** | 0.05 | 0.89 |
| Baseline + OpenVoice | 3.12 | 0.90 | 0.12 | 0.88 |
| Native + speaker clip joined | 3.07 | 0.90 | 0.15 | 0.79 |
| Native clip + OpenVoice | 2.96 | 0.80 | 0.09 | 0.95 |
| Closest native voice | 2.91 | 0.74 | **0.05** | **0.99** |
| Native clip only | 2.91 | 0.76 | 0.07 | 0.99 |
| Native clip + kNN-VC | 2.57 | 0.83 | 0.39 | 0.72 |

The pattern: **the more native it sounds, the less it sounds like the person.** Nothing gets both.

## What worked and what didn't

**Worked**
- A native clip makes OmniVoice sound native, especially into English.
- Our mid-term method still helps on maya (errors halved): it stays in the report as our "with vs without our
  method" comparison.
- We showed, in several controlled tests, *why* the problem exists.

**Didn't work**
- Every way of getting the native accent while keeping the person's voice.

## Why it doesn't work

OmniVoice has **one** input for the speaker: the voice clip. It learns the voice, the accent and the language from
it all at once, mostly from its end. maya had a **second** input (a speaker vector), which is why our mid-term trick
worked there.

## Be careful with

- Our "native-sounding" measure is weak (it fails for Tamil). Before claiming accent gains, we need a **blind
  listening test**.
- Listening labels so far come from one listener per language (two for 8 English clips, who often disagreed), on
  clips mostly picked for being bad. They show *what kind* of failures exist, not how often.
- The official score cannot hear accent. Pronunciation is judged by listeners (0.75 points, plus the Part 1 and
  Part 3 voice tests), so a method could still win overall without winning these numbers.

## Next

1. **Best-of-N selection** on OmniVoice: generate a few versions and keep the best automatically. Cheap, and the one
   method that could beat the baseline right away, because it keeps the voice.
2. **Give OmniVoice a separate voice input** (a small trained add-on): voice from our speaker, accent from a native
   clip. This is our main research direction for the lead part.
3. **Teach the system Maithili** with Daksh's Part 1 data: see `../integration_plan.md`.

## Where things are

| What | Where |
|---|---|
| Detailed plan, hypotheses and compute log | `../research_plan.md` |
| Baseline change | `../plan.md` |
| Code | `../midterm phase-2/synth2.py` (generation), `eval2.py` (scoring), `../step5/analyze.py` (comparisons) |
| Scores | `../midterm phase-2/results/` and `/mnt/HDD/rime/saikrishna/p2/results/vc/` |
| Generated audio | `/mnt/HDD/rime/saikrishna/p2/gen/` |
