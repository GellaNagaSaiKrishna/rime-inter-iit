# Intro (first 30 s of demo.mp4): brag plan

**What it is.** Team 3089's Track 1 system: clean Maithili data, one cloned voice that speaks Maithili, Hindi, Tamil and
English, a frontend that makes the voice read numbers and dates right, and an automatic judge.
**For whom.** The judges, right before the demo segments. **Angle:** "One voice. Four languages." Each part gets one
beat with one real number. **Tone:** polished, close to app-store style. It uses the same dark palette and fonts as
the main video (build.py: #0d1117, teal = ours, grey = baseline), so the cut into the demo is seamless.
**No voices** (consent rule): synthesized music only, no speech and no cloned audio.

## Storyboard (30.0 s, 120 BPM, one bar = 2 s, every cut on a beat)

| Time | Scene | On screen | Source of every number |
|---|---|---|---|
| 0.0-4.0 | Hook | "मैथिली · हिंदी · தமிழ் · English" pop in one per beat, then "One voice. Four languages." and "Team 3089 · Track 1" | - |
| 4.0-10.0 | Part 1 · Data | "Clean Maithili speech from a noisy pool"; three checks tick (text is verbatim, audio is clean, Maithili not Hindi); counters run to **8,346 clips** and **14.95 hours**; "filtered from the ARTPARK-IISc Vaani dataset" | rime_track1_part1_maithili/README.md (8,346 clips, 14.95h, the 3 criteria, Vaani); 8,346 rows checked in outputs/manifests/pipeline_manifest.csv |
| 10.0-16.0 | Part 2 · Voice | "One cloned voice, now speaking Maithili"; a 5-10 s voice pill feeds "OmniVoice, fine-tuned on our Part 1 data", which lights four language chips; stats **wrong language 1 of 75 vs 4 of 75** and **speaker similarity 0.970** | Part-2/final_results.md (end-term run, 75 items, v1 vs stock OmniVoice; our automatic scores) |
| 16.0-22.0 | Part 3 · Frontend | "Numbers and dates, read right"; a real Tamil-English test reply types in, ₹38,450 and "December 7" light up and become Tamil words (the frozen model rewrite); bars **74% vs 31%** facts heard right | Part3/outputs/test_model_rewrites.jsonl (raw + rewrite); Part3/README.md §6, with the final voice, test ta-en 0.740 vs 0.313 |
| 22.0-27.0 | Part 4 · Evaluator | "A judge that agrees with listeners"; chips naturalness / pronunciation / speaker similarity; bars of agreement with listeners: **Hindi 0.41 vs 0.09**, **Tamil 0.77 vs 0.50** (UTMOS), listener ceiling 0.47 / 0.81 | Part4/naturalness/design_choices.md, results on the MANGO dev split |
| 27.0-30.0 | Outro | "Now, the demo." | - |

Transitions dip through the background (old content out over 0.25 s, new content in), so no busy crossfades. Poster
= the settled hook frame (t = 3.3 s), baked in as frame 0.

## Music cue guidance

Synthesized in A minor at 120 BPM, Am-F-C-G with one chord per bar. Pad and pluck play from 0 s, hats from 2 s, and
kick and bass from 4 s. Each scene cut (4, 10, 16, 22, 27) gets a soft swell into the cut and a low thump on the
chord root. The kick stops at 27 s, and the last chord rings out to silence by 30 s. The mix is mono, written to both
stereo channels at 48 kHz, gain-matched to -21 LUFS (the demo clips sit at -20), with true peak at or below -1.5 dBTP.
