# Summary: one voice for Maithili, Hindi, Tamil and English, and a judge for it

**The problem.** Voice assistants in India need to speak several languages in the same person's voice. They also need
to read numbers, dates and names correctly when a reply mixes Hindi or Tamil with English. Some languages, such as
Maithili, have almost no clean recorded speech to learn from. Checking such voices still needs human listeners.

**What we built.**

1. **Clean Maithili data from a noisy pool (Part 1).** Many clips labelled Maithili are really Hindi, noisy, or wrongly
   transcribed. A filter that looks for Maithili grammar words keeps 4,338 of 10,031 transcribed clips (7.6 hours).
2. **One voice, four languages (Part 2).** We fine-tuned an open voice-cloning model (OmniVoice) for 9 minutes on that
   Maithili data, with some Hindi, Tamil and English mixed in so it would not forget those languages.
3. **Reading facts correctly (Part 3).** A small model (1.5B parameters) rewrites each reply into words a voice can
   read. For example, "₹38,450 on 7 December" becomes "अड़तीस हज़ार चार सौ पचास रुपये … सात दिसंबर". If its output
   looks unsafe, hand-written rules are used instead.
4. **An automatic judge (Part 4).** It scores naturalness, pronunciation and speaker similarity in Hindi and Tamil
   without listeners.

**What we found.** Brackets give 95% confidence ranges. The final listener results come from the organisers.

- **Data.** In a check of 196 clips by a native speaker, 98% of the clips our filter kept were correct Maithili pairs,
  against 77% before filtering.
- **Voice, on the organisers' test (75 sentences by other teams' speakers).** Our voice scores 3.446 of 3.5 automatic
  points, stock OmniVoice 3.474. The difference is within the noise, so the two are on par. Both sound as much like
  the speaker as the speaker's own recordings do. Most of our errors are numbers and symbols ("11:15", "0.5 L"). Putting our
  Part 3 rewriter in front of the voice halves the gap.
- **Maithili.** Speech recognition hears no difference between our voice and one trained on unfiltered data,
  so listeners must judge that gain.
- **Facts and names.** On our own 100-reply test, our rewriter got 74% of facts right in Tamil–English against 31% for
  the baseline language model, which often translated Tamil replies into Hindi. Both got 86% in Hindi–English. On the
  organisers' 49 replies written by other teams, our rewrites contained the expected reading of 57% of facts against
  29% for the baseline (+0.27 [0.19, 0.36]).
- **Judge.** On held-out recordings our naturalness score agrees with listeners far better than the standard model
  (0.41 against 0.09 in Hindi, 0.77 against 0.50 in Tamil). On the organisers' clips it picked the right word in
  75% of Hindi and 67% of Tamil minimal pairs (baseline 72% and 59%), and it never answered "unclear". But it did not
  score Hindi human recordings above synthetic ones, so its naturalness gain may not carry over to new speakers.

**One concrete example.** Take the reply "உங்க FD 7.25% interest-ல 3 வருஷத்துக்கு book ஆயிடுச்சு, amount ₹50,000"
(your FD is booked at 7.25% for 3 years, amount ₹50,000).

- The baseline spelled the numbers as English words in Tamil letters ("செவென் பாயிண்ட் டு ஃபைவ்…", "ஃபிஃப்டி தௌசண்ட்"),
  and in the spoken audio both facts were lost.
- Our rewriter wrote them as Tamil number words ("ஏழு புள்ளி இரண்டு ஐந்து சதவீதம்", "ஐம்பதாயிரம் ரூபாய்"), and the
  speech recognizer heard both correctly.

**What remains hard.** Maithili sounds close to Hindi to both people and machines. Our voice still stumbles on digits
and symbols. Our checks are small, and every automatic score here stands in for listeners.
