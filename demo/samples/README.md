# Demo samples (Part 2 voice)

Ready-made inputs for showing the voice demo (`demo/app`): voices to clone, texts to read, and the real recordings
to compare against.

**Consent first.** Every clip in `voices/` and `real_recordings/` is a real person's voice. Only clone or play a voice
whose speaker agreed to this demo. Don't upload these clips, or anything generated from them, anywhere public.
That includes the public tunnel link: use it only with a voice you have permission for.

## What's here

| Folder | Contents |
|---|---|
| `voices/` | Enrollment clips to clone from: Part 2 test speakers A (Hindi, 24 s), B (Tamil, 28 s) and C (English, 25 s), plus the Part 3 reference speaker (Hindi, 10 s). |
| `real_recordings/` | Speaker A's real reading of the two cross-language sentences (Tamil `A_ta_01`, English `A_en_01`): play after the clone to compare. |
| `texts/maithili.csv` | 8 of our Part 1 Maithili sentences with English glosses: 2 pure Maithili, 4 code-mixed, 2 failure cases (digits). |
| `texts/part3_replies.csv` | 5 Part 3 dev replies: the raw reply, our frontend's rewrite and the sarvam-m baseline rewrite. Four show where ours is right and the baseline isn't; one shows where both fail. |
| `texts/cross_language.csv` | Speaker A's Tamil and English test sentences (the speaker enrolled in Hindi). |
| `generated/` | Clips made from these inputs (filled in once the checkpoints are on this laptop). |

## How to use them in the app

- **Local app** (`streamlit run demo/app/app.py`): speakers A/B/C appear as presets, and the Maithili sentences and
  Part 3 replies are already in the dropdowns. Use the CSVs as your script.
- **Public link** (uploads only, presets hidden): upload a clip from `voices/`, choose the language spoken in it,
  then paste a text from `texts/`.
- On this laptop's CPU, a short sentence takes about 2 min and a Part 3 reply about 3 min, longer when the laptop
  is busy or low on memory. Start the clip before you begin talking.

## Suggested order (about 5 minutes)

1. **The voice.** Play `voices/speakerA_hindi_enrollment.wav`: this is all the system hears of the speaker.
2. **Maithili, pure.** `mai_073`, "Tomorrow morning, by what time will you leave home for the city?": ours, then the
   stock OmniVoice baseline.
3. **Maithili, code-mixed.** `mai_045`, "Your mobile's battery has gone low, put it on the charger.": English words
   inside a Maithili sentence.
4. **Another language, same voice.** `A_ta_01` in Tamil from speaker A's Hindi clip. Then play
   `real_recordings/speakerA_real_tamil_A_ta_01.wav` (the real speaker) right after.
5. **Part 3 handoff.** `ta-en-005`: read the raw reply, then our frontend's rewrite, then the sarvam-m rewrite (which
   comes back in Hindi instead of Tamil). Skip `hi-en-001` live: its dev-run result did not reproduce in the
   generated clips (see below).
6. **Where it fails.** `mai_028` (the digit १५ is read raw: the voice has no number normaliser) and `hi-en-014`
   (the GST number fails on both systems' clips).

## Generated clips (`generated/`)

Made by `make_generated.py` on this laptop's CPU, in the Part 3 reference voice (`voices/part3_reference_hindi.wav`,
the only voice here with recorded consent), with the app's synthesis and seeds. `generated/manifest.csv` has each
clip's text, seed, Whisper transcript, CER and speaker similarity. The CER of the Part 3 rewrites is high
mostly because Whisper writes the numbers as digits.

| Clip | Worth playing? |
|---|---|
| `ta-en-005_raw__v1` then `ta-en-005_our_rewrite__v1` | **Yes, the best pair.** Raw: the date and time come out garbled. Rewrite: Whisper hears "நவம்பர் 14" and "11.30". |
| `mai_028_failure__v1` | **Yes, as the failure case.** "१५ तारीख" comes out as "कश्टारिख". |
| `mai_073__v1`, `mai_073__stock` | Fine as "same voice, Maithili". Not as "ours beats the baseline": here the stock clip is the cleaner of the two. |
| `mai_045__v1`, `mai_045__stock` | Usable. Code-mixed words come through ("मोबाइल", "बैटरी", "चार्ज"). |
| `hi-en-001_our_rewrite__v1`, `hi-en-001_sarvam_rewrite__v1` | **No.** In this voice the sarvam-m rewrite's clip also says "2.5 लाख", and ours sounds like "4885" for ₹4,850. The dev-run result in `texts/part3_replies.csv` was not reproduced here. |

Known issue: Whisper hears "नहीं है", the last words of the voice prompt, at the start of `mai_073__v1` and
`mai_045__stock`. The prompt (the first 9.7 s of the reference clip) seems to bleed into the output. Listen
before you play these.
