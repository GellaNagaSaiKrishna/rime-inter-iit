# demo.mp4 plan (Team 3089, Track 1)

## What the rules ask

Problem statement (end-term deliverables) and End-Term Submission Guidelines §1.6:

> `demo.mp4`: at most 4 minutes. In Track 1, show one cloned voice of a speaker who agreed to the demo. The voice
> speaks your Part 1 language and reads a mixed-language agent reply, each next to the baseline. Also show one failure
> that remains. Why: judges can hear what the system actually sounds like next to its baseline.

End-Term Instructions for Teams (rules section):

> Consent governs the demo. The demo may show a cloned voice only where that speaker agreed to the demo. Signed
> Appendix D forms remain with your team and are shown to judges on request.

Content (which sentence, which reply) is not restricted. The voice is.

## The voice (one voice for the whole demo)

- Use one of our own consented speakers: Part 2 speaker A, B or C, or the Part 3 reference speaker
  (`Part3/dev_ref/spk.wav`, 9.7 s Hindi). Not the pooled speakers of other teams (`1960/t03`, `5709/spk2`): we do not
  hold their forms.
- The Appendix D form only covers "to evaluate systems for this event", not a demo. Get the chosen speaker to agree to
  the demo in writing (a signed line added to their form) before recording the video. Keep it for the judges.
- Use the same enrollment clip and prompt window for every segment, so the voice stays the same person.

## Segments (about 3.5 minutes)

| # | Part | What to show | Ours | Baseline | Time |
|---|---|---|---|---|---|
| 0 | - | Title, team code, one line per part; play the speaker's real enrollment clip | - | - | 0:20 |
| 1 | 1 + 2 | The voice speaking Maithili (2 sentences) | OmniVoice v1 (`v1/checkpoint-600`, trained on `pipeline_manifest.csv`) | Voice-gain baseline (`baseline/checkpoint-600`, same recipe on `baseline_pipeline_manifest.csv`) | 0:50 |
| 2 | 3 | The voice reading one mixed-language agent reply with an amount, a date and an ID; show the text, our rewrite and the baseline rewrite on screen | Our frontend (Qwen2.5-1.5B + LoRA `lora_out`, verifier, rules v3 fallback) read by v1 | `sarvam-m` Appendix C rewrite read by the same v1 voice | 0:50 |
| 3 | 2 (optional) | Same voice in a language other than its enrollment language (e.g. Hindi speaker in Tamil or English) | v1 | Stock OmniVoice `c5fdb5cc` | 0:30 |
| 4 | 4 (optional) | Our evaluator's scores for the clips above (naturalness, pronunciation, similarity) next to the baseline evaluator's | `Part4/evaluate.py --system ours` | `--system baseline` | 0:20 |
| 5 | any | One failure that remains, with a one-line cause (see below) | - | - | 0:30 |
| 6 | - | Close: where results and code are | - | - | 0:10 |

Segments 1, 2 and 5 are required. Drop 3 or 4 first if the video runs long.

## Which texts to use

- Maithili: sentences our team wrote (e.g. `3089/mai_028`, "काल्हि १५ तारीख केँ गांमक बजार मे पशु मेला लगत।"; it has a date
  and a number). Avoid other teams' held-out sentences.
- Mixed reply: one of our own contributed Part 3 replies (Hindi-English or Tamil-English) with an amount, a date and an
  ID, where the baseline rewrite differs audibly from ours.
- Failure candidates (pick one that is real and audible):
  - a reply where the verifier rejected the model and the rules v3 fallback misread a fact
  - a Maithili word said the Hindi way (e.g. a copula or a Maithili-only word)
  - accent or voice drift when the voice switches language mid-reply
  - our Part 4 evaluator ranking a clip clearly wrong

## How to generate (frozen code, one generation per clip, no picking)

Run from the code repo (`endterm-run`), same environments as the end-term run (`RUN_ENDTERM.md`). Put inputs and
outputs in a private working folder, not in git.

Segment 1, Maithili (layout as `Part-2/convert_voice_test.py` writes it: a CSV with `sentence_id,text` and the
speaker's clip as `<speaker dir>/inputs/<team>_<speaker>.wav`):

```bash
cd "Part-2/midterm phase-2"
python build_dev.py --voice-test <sentences csv> <speaker dir> <speaker id> --out <demo>/mai.csv
python synth2.py --backend omnivoice --checkpoint <ckpt>/v1/checkpoint-600       --manifest <demo>/mai.csv --out <demo>/mai   # ours
python synth2.py --backend omnivoice --checkpoint <ckpt>/baseline/checkpoint-600 --manifest <demo>/mai.csv --out <demo>/mai   # voice-gain baseline
```

Segment 2, mixed reply (steps of `Part3/run_final.sh`; replies CSV with `id,pair,text`):

```bash
cd Part3
python prepare_inputs.py --inputs <demo>/replies.csv --out <demo>/inputs.jsonl
python infer_frontend_guarded.py --adapter lora_out --inputs <demo>/inputs.jsonl --out <demo>/system_rewrites.jsonl
python rewrite.py --inputs <demo>/inputs.jsonl --out <demo>/baseline_rewrites.jsonl          # needs ~15 GB free GPU
python ref_speaker.py --ref_wav <speaker clip> --out <demo>/ref.json
for S in system baseline; do
  <omnivoice env python> synthesize.py --rewrites <demo>/${S}_rewrites.jsonl --ref_json <demo>/ref.json \
      --out_dir <demo>/part3/$S --tts omnivoice --voice_ckpt <ckpt>/v1/checkpoint-600
done
```

Segment 3 (optional): a one-item `eval_manifest.csv` for `synth2.py`, with and without `--checkpoint`, as in Part 2.

Segment 4 (optional): a small `clips.csv` (`clip_id,audio_path,language,text,reference_audio_path,target_word,contrast`)
over the demo clips, then `python Part4/evaluate.py --manifest ... --audio-root ... --out ... --system ours|baseline --seed 0`.

## Video checklist

- [ ] Speaker chosen; written agreement to the demo signed and kept
- [ ] Clips generated once each with the frozen code (seeds are per item, so reruns give the same audio)
- [ ] Each pair labelled on screen ("ours" / "baseline") with the text shown; play baseline and ours back to back
- [ ] Failure segment states what goes wrong and why
- [ ] Total length at most 4:00; file named exactly `demo.mp4`
- [ ] Do not upload the video or the clips anywhere public (cloned voice; repos stay private)
