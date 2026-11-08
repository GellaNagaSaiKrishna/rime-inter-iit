# Part 1

## Requirements

### Pipeline precision (2.5 points)

For audio and text pairs generated from our pipeline, it is correct if all of the following things hold:

1. Text is exactly what is said
2. Audio is clean
3. Speech is Maithili, not hindi (or any other language)

Pair score: Share of listeners who marked it correct
Precision: Average pair score across all pairs
Score: Precision * 2.5

### Voice (2.5 points)

The objective is to check whether our Part 1 Maithili training data improves our Part 2 voice-cloning system's ability to speak Maithili while preserving the identity of a given speaker.

For the generated audio to perform well:

1. Speech should be intelligible Maithili.
2. The generated voice should sound like the original enrolled speaker.

Evaluation procedure:

1. The organizers randomly select 30 held-out Maithili sentences and one speaker from the pooled Part 2 submissions. This speaker must belong to a team that does not work on Maithili.
2. Every Maithili team generates all 30 sentences using that same speaker's voice.
3. At least 10 native Maithili listeners first hear the original speaker's enrollment recording (maximum 30 seconds).
4. Listeners then compare your generated audio with another team's generated audio for the same sentence, without knowing which team produced which.
5. They assign a CMOS score from -3 to +3:
   - +3: Your audio is much better.
   - 0: Both are equal, or both fail.
   - -3: Your audio is much worse, unintelligible, or does not sound like the enrolled speaker.

Score calculation:

$$ \boxed{\text{Voice score}=2.5\times\frac{\text{Mean CMOS}+3}{6}} $$

The mean is calculated across listeners, sentences and competing teams. Each comparison counts for both teams.

### Voice-gain baseline (reported, not scored)

Run the same voice-cloning system and training recipe, but use the original Vaani transcripts instead of our pipeline-generated transcripts. Its score is reported for comparison but does not affect our points.

