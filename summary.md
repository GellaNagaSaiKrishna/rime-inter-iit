# Summary: one voice for Maithili, Hindi, Tamil and English, and a judge for it

**The problem.** Voice assistants in India need to speak several languages in the same person's voice. They also need to
read numbers, dates and names correctly when a reply mixes Hindi or Tamil with English. Some languages, such as
Maithili, have almost no clean recorded speech to learn from. Checking such voices still needs human listeners.

**What we built.**

1. **Clean Maithili data from a noisy pool (Part 1).** Many clips labelled Maithili are really Hindi, noisy, or wrongly
   transcribed. A filter keeps only clips that look and sound like Maithili: 4,338 of 10,031 transcribed clips
   (7.6 hours).
2. **One voice, four languages (Part 2).** We fine-tuned an open voice-cloning model (OmniVoice) for 8 minutes on that
   Maithili data. A small Hindi, Tamil and English set was mixed in so it would not forget those languages.
3. **Reading facts correctly (Part 3).** A small trained model (1.5B parameters) rewrites each reply into words a voice
   can read. For example, "₹38,450 on 7 December" becomes "अड़तीस हज़ार चार सौ पचास रुपये … सात दिसंबर". A checker
   falls back to hand-written rules whenever the model's output is unsafe.
4. **An automatic judge (Part 4).** Our judge scores naturalness, pronunciation and speaker similarity in Hindi and
   Tamil without listeners.

**What we found** (our own development sets; the official results come from the organisers' listeners).

- **Data.** On 89 audited clips the filter's output was 98% correct, against 77% for the unfiltered transcripts. Those
  are the clips we tuned the filter on, so this is optimistic.
- **Voice.** The fine-tuned voice keeps the speaker's identity and its Hindi, Tamil and English quality: same
  similarity (0.980), and character error of 5.9% against 5.4% on FLEURS sentences.
- **Maithili.** Measured by speech recognition, the voice speaks Maithili about as well as before. Across 80 sentence readings by 8 voices, the character error is 9.3% for our voice, 9.8% for the same recipe on unfiltered data and 9.5% for the original model; none of the differences is significant.
  So far the data mainly avoids harming the voice. Listeners must judge the gain.
- **Facts and names.** With the same final voice, on our 100-reply test set, replies read through our frontend got
  74% of facts and names right in Tamil–English, against 31% for the baseline language model. Both got 86% in
  Hindi–English. The baseline often translated
  Tamil replies into Hindi.
- **Judge.** For naturalness, our judge agrees with listeners far better than the standard model on held-out
  recordings: correlation 0.41 against 0.09 in Hindi, and 0.77 against 0.50 in Tamil.

**One concrete example.** Take the reply "உங்க FD 7.25% interest-ல 3 வருஷத்துக்கு book ஆயிடுச்சு, amount ₹50,000"
(your FD is booked at 7.25% for 3 years, amount ₹50,000).

- The baseline spelled the numbers as English words in Tamil letters ("செவென் பாயிண்ட் டு ஃபைவ்…", "ஃபிஃப்டி தௌசண்ட்"),
  and in the spoken audio both facts were lost.
- Our frontend wrote them as Tamil number words ("ஏழு புள்ளி இரண்டு ஐந்து சதவீதம்", "ஐம்பதாயிரம் ரூபாய்"), and the
  recognizer heard both correctly.

**What remains hard.** Maithili sounds close to Hindi to both people and machines, our audits are small, and every
automatic score here stands in for listeners.
