# Teaching the Part 2 voice Maithili (Parts 1 + 2)

Our final voice is OmniVoice (`k2-fsa/OmniVoice@c5fdb5ccb189`) fine-tuned on the Part 1 pipeline manifest. The Part 1
voice-gain baseline uses the same recipe on the baseline manifest. Only the Maithili data differs.

| Checkpoint | Role | Maithili data | `model.safetensors` SHA-256 |
|---|---|---|---|
| `v1/checkpoint-600` | our system (Parts 1, 2 and 3 voice) | `Part1/outputs/manifests/pipeline_manifest.csv`, 4,338 clips, 7.56 h | `1ed31220…e399` |
| `baseline/checkpoint-600` | Part 1 voice-gain baseline | `baseline_pipeline_manifest.csv`, 10,031 clips, 18.06 h | `1c584cae…f248` |

Both runs use:

- the same 950-clip Hindi/Tamil/English replay set (FLEURS dev: hi 225, ta 352, en 373; 2.83 h);
- the top 8 of 28 layers plus the audio layers trained, 600 steps, learning rate 1e-4;
- batch 4,096 tokens × 2, seed 42, bf16, and the last checkpoint (nothing is chosen on Maithili scores).

## Download

The checkpoints are not in git (3.1 GB each, weights plus the copied audio tokenizer, no optimizer state).

```
bash Part-2/finetune/fetch_checkpoints.sh
```

This unzips them into `Part-2/finetune/checkpoints/{v1,baseline}/checkpoint-600` and checks every file against
`omnivoice_{v1,baseline}.sha256`.

| File | SHA-256 | Link |
|---|---|---|
| `omnivoice_v1.zip` | `a4f31459a6d55b417452bde5d7f94363ee8f44095577e7b3b0f356b18cc29851` | [Google Drive](https://drive.google.com/file/d/125aGF63ixQaLyiDzcLnC8csoZ3xVuEbI/view) |
| `omnivoice_baseline.zip` | `65a52e8bcd4e5a19e8cf883a6ff09d9ff13ad2ba28478dc47af24144ffcecf90` | [Google Drive](https://drive.google.com/file/d/1wKguy1fDBIxqCgiLaQeVvoKpQd0ADn0r/view) |

## Reproduce training

The paths are those of our machine (`/mnt/HDD/rime/`); edit them at the top of each script.

```
bash download_vaani.sh && python extract_audio_store.py   # rebuild every manifest clip from Vaani; file name = SHA-256
python build_final_jsonl.py                               # training lists, every clip's hash checked against the manifest
bash tokenize.sh                                          # OmniVoice audio tokens (stage 0)
bash train.sh v1 && bash train.sh baseline                # configs/train_config_final.json + configs/data_config_<run>.json
```

`train_partial.py` is OmniVoice 0.2.1's trainer with every layer frozen except the top 8 and the audio layers.

## Check

```
python maithili_eval.py --speakers all --model stock=<OmniVoice c5fdb5cc snapshot> \
    --model v1=checkpoints/v1/checkpoint-600 --model baseline=checkpoints/baseline/checkpoint-600 \
    --compare v1,baseline --compare v1,stock --out <dir>
```

The script synthesizes 15 speakers × 10 unseen Maithili Wikipedia sentences per model and scores each clip:

- MMS-LID Maithili vs Hindi;
- CER with MMS-1B-all and with IndicConformer (Maithili);
- WavLM-SV similarity;
- a paired bootstrap of the differences.

Results (`results/`; 8 speakers × 10 sentences, because generation was cut short for the deadline; 95% paired
bootstrap CIs):

| | stock | v1 (ours) | baseline | v1 − baseline |
|---|---|---|---|---|
| CER, IndicConformer (mai) | 0.095 | 0.093 | 0.098 | −0.005 [−0.015, 0.004] |
| CER, MMS (mai) | 0.136 | 0.142 | 0.142 | 0.000 [−0.008, 0.009] |
| WavLM-SV similarity | 0.959 | 0.962 | 0.964 | −0.003 [−0.005, 0.000] |
| MMS-LID P(Hindi) | 0.472 | 0.498 | 0.524 | −0.027 [−0.093, 0.037] |

No difference is significant: on these automatic proxies, fine-tuning on either manifest leaves Maithili about where
stock OmniVoice is. MMS-LID hears almost none of the clips as Maithili for any model (P(Maithili) ≈ 0.001), so the
voice-gain result rests on the organisers' listeners.

Part 2 regression (300 dev items, `synth2.py` + `eval2.py`): v1 matches stock OmniVoice on Hindi, Tamil and English.
Points estimate 3.433 vs 3.436 (own set); WavLM similarity 0.980 vs 0.980; FLEURS CER 0.059 vs 0.054.

The Part 2 regression check (Hindi, Tamil, English, 300 dev items) is `synth2.py --checkpoint` plus `eval2.py` in
`../midterm phase-2/`.

GPU time (one RTX 5090): two pilot runs on the untranscribed Pipeline 2 clips (18 and 8 min), then v1 and the
baseline (8 min each), 0.7 GPU-hours of training in all. Tokenizing took another 8 min.
