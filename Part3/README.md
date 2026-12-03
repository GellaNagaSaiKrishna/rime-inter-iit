# Track 1 · Part 3 "Say it right" — final code (team 3089)

Agent replies in Hindi–English and Tamil–English contain amounts, dates, times, IDs and names. Our **frontend**
rewrites each reply into words a voice can read correctly; the Part 3 voice then speaks it unchanged.

```
raw reply ──► frontend (model v5 + verifier, fallback rules v3) ──► voice ──► (eval only) ASR ──► scorer
```

## 1. Final system

**Model v5 + verifier.** Qwen2.5-1.5B-Instruct fine-tuned with LoRA (r=16, 18.5M trainable parameters) on 24,000
synthetic (raw, spoken) pairs. A verifier keeps the model's output only if (1) no digits/₹/%/@ remain, (2) every fact
the rules read reliably has the rules' reading, (3) at least 90% of the reply's own words are kept; otherwise the
reply falls back to **rules v3** (`rules_frontend.py --ta_id_digits ta`).

**Adapter (frozen).** Not in git (≈74 MB). Final checkpoint of the 30 Nov 2026 run: step 1,500, one epoch, r=16,
saved with peft 0.22.0. `lora_out.sha256` lists the SHA-256 of every file; `bash fetch_adapter.sh` downloads it into
`lora_out/` and checks it.

| | SHA-256 |
|---|---|
| `lora_out/adapter_model.safetensors` | `3f2d51df1cdda06129d1c0c958beb8b651a7f928fb0f71b6cf35013ab91a1b90` |
| `lora_out.sha256` (whole adapter folder) | `c110c85e30b30de47135a8ddcdd7f84fe15d59082ed9f9695d36383b7a2f6d82` |

Download: [lora_out.zip](https://drive.google.com/file/d/1tsLUdp1_jTsDNaqy1iA-f3Zut2v5Gjt8/view) (SHA-256 `715bd0d80a437f83f92b951fa46a81334cff2e9a74e885d3a772038057ec6919`), fetched by
`bash fetch_adapter.sh`. Re-checked on 3 Dec 2026 (RTX 5090):
dev and test text facts and the verifier pass rates match section 6 exactly; exact match on 400 val pairs is 0.943
(0.955 with verifier) against 0.968 (0.978) on the T4 run; the gap comes from GPU fp16 numerics and changes no dev or test score.

**Voice.** The frozen Part 2 system: OmniVoice fine-tuned on the Part 1 pipeline manifest (`v1/checkpoint-600`, see
`../Part-2/finetune/README.md`). It is used unchanged for our system and the baseline. The baseline must use the voice
checkpoint from before Part 3 training; our frontend changes no voice weights, so that is the same checkpoint.

## 2. Files

| File | Role |
|---|---|
| `rules_frontend.py` | Rules: Hindi words for hi-en, Tamil words for ta-en (v2), `--ta_id_digits ta` Tamil digits in IDs (v3), `--translit` Devanagari Hindi words (v4, experiment) |
| `translit.py` | Romanised-Hindi → Devanagari lexicon (≈280 words) with context rule for *the/to/is/main…* (experiment) |
| `gen_data.py` | 128 templates, slots filled by code: 40k train / 2k val pairs, template-level split, leakage check vs dev/test (`--translit` = v6 data) |
| `train_lora.py` | LoRA fine-tune of Qwen2.5-1.5B-Instruct on one T4 (fp16) (`--v6` = transliterated labels) |
| `verifier.py` | Accept/fallback checks for model output |
| `fetch_adapter.sh`, `lora_out.sha256` | Download the frozen adapter into `lora_out/` and check its hashes |
| `infer_frontend.py` | Model + verifier on dev/test replies (same output format as the rules), or exact match on val |
| `rewrite.py`, `prompt_appendix_c.txt` | Baseline: `sarvam-m` (pinned revision, NF4) with the Appendix C prompt |
| `synthesize.py` | Voice: the Part 2 system (`--tts omnivoice --voice_ckpt <v1/checkpoint-600>`), cloned from a reference clip, seed crc32(id) per reply; `maya2-native` and stock OmniVoice for earlier results; resumes after interruption |
| `prepare_inputs.py` | Released input CSVs (`reply_id`/`item_id`, `pair`, `text`) → JSONL rows used by every script |
| `ref_speaker.py` | Pooled speaker's enrollment clip → transcript and language (Whisper large-v3), for `synthesize.py --ref_json` |
| `run_final.sh` | Final evaluation run: inputs → our frontend and baseline → same voice → `part3/{system,baseline}/<id>.wav` |
| `dev_ref/spk.wav` | 9.7 s Hindi reference clip used for every dev/test result here |
| `tools/` | Build and check the readings of our contributed test set (`part3/answers/readings.csv`) |
| `transcribe.py` | Eval ASR: IndicConformer 600M (gated on Hugging Face, needs `HF_TOKEN`); resumes after interruption |
| `score.py`, `matching.py` | Facts-and-names score (strict/lenient), trap words, wrong script; IDs matched against generated Appendix B readings |
| `mixed_lang.py` | Mixed-language reading proxy: share of the reply's own words kept (audio via ASR) |
| `dev_set/` | 40 dev replies (20 hi-en, 20 ta-en) with accepted readings |
| `test_set/` | 100 test replies (50 + 50) converted from `part3/answers/readings.csv` by `readings_to_devset.py` |
| `outputs/` | Rewrites (model v5, rules v1–v4, baseline), ASR and score files for dev and test; WAVs are not committed |

Training data is not committed: `gen_data.py` regenerates it byte for byte (seed 0).

| File | sha256 |
|---|---|
| `data/train.jsonl` (v5) | `cab049ee9db24cd0e889c1720dad884169ca2e76ab2f4a340fc727b84ff3984a` |
| `data/val.jsonl` (v5) | `e9e46921d57328da4bb43429a6d2556dae5d063f998fda797a66b29d7e4bd3d1` |
| `data_v6/train.jsonl` | `d9b211ac309ad398aff11fc91eedb6d9817adb57d21843e0bd49defd99bcdfd5` |
| `data_v6/val.jsonl` | `eab62d71637e25a9e4b016ef81af6a811a8b2e4342d19dab1fa4709e27c5229a` |

## 3. Pinned models

| Model | Revision |
|---|---|
| `Qwen/Qwen2.5-1.5B-Instruct` (frontend base) | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` |
| `sarvamai/sarvam-m` (baseline) | `01534a53c46f2788e392dbb3d994e0fa8f04d3fd` |
| `maya-research/maya2-native` (earlier voice) | `87a83efdd6551e038246b6b37836a6264713eec3` |
| OmniVoice fine-tuned, Part 2 system (final voice) | `v1/checkpoint-600`, `model.safetensors` `1ed312202aa572e8e14977fdcec31f98c8c5fae0b46a0ebed978fca76044e399` (from `k2-fsa/OmniVoice@c5fdb5ccb189`) |
| `k2-fsa/OmniVoice` (earlier voice) | `3fc979d1cd72492cd679c5ac2611e0d7ac047ba1` |
| `openai/whisper-large-v3` (reference transcript) | `06f233fe06e710322aca913c1bc4249a0d71fce1` |
| `ai4bharat/indic-conformer-600m-multilingual` (dev ASR) | `2a77d305038dfc502fd9464e7d028b90381976cb` |

Each was the latest revision before our runs. `train_lora.py` now seeds LoRA initialisation and training (`--seed 42`);
the frozen adapter was trained before this seed was added, so its hash, not a retrain, is the reference.

## 4. Final evaluation run

```bash
VOICE_PY=<omnivoice env python> VOICE_CKPT=../Part-2/finetune/checkpoints/v1/checkpoint-600 \
    bash run_final.sh <released_part3_inputs_dir> <pooled_speaker_enrollment.wav> eval
```
Writes `eval/part3/system/<id>.wav` and `eval/part3/baseline/<id>.wav` (`id` = `team_id__item_id`), the rewrites of both,
and `eval/ref.json`, then checks that every reply has a WAV for both systems.

## 5. Reproduce dev and test results

Kaggle (GPU T4 ×2, Internet on, secret `HF_TOKEN` with IndicConformer terms accepted), or any CUDA GPU.
```bash
pip install -r requirements.txt
D="--dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs"
T="--dev test_set/test_hi_en.jsonl test_set/test_ta_en.jsonl --out outputs"

# data (3 s, CPU) and training (1.7 h on one T4)
python gen_data.py --out data --check dev_set/*.jsonl test_set/*.jsonl
python train_lora.py --train data/train.jsonl --val data/val.jsonl --out lora_out --max_train 24000

# final frontend: model + verifier
python infer_frontend.py --adapter lora_out --val data/val.jsonl --n 400
python infer_frontend.py --adapter lora_out --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/model_rewrites.jsonl
python infer_frontend.py --adapter lora_out --inputs test_set/test_hi_en.jsonl test_set/test_ta_en.jsonl --out outputs/test_model_rewrites.jsonl

# rules (CPU, < 1 ms per reply) and baseline (≈5 min per reply on 2×T4)
python rules_frontend.py --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/rules_v3_rewrites.jsonl --ta_id_digits ta
python rewrite.py --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/baseline_rewrites.jsonl

# voice (separate Python 3.12 env) + ASR + scores, for any rewrites file
uv venv --python 3.12 maya_env
uv pip install --python maya_env/bin/python "maya3[server] @ git+https://github.com/MayaResearch/maya2-native@c6b376868e268551d065c4206193e96257bef4a1" soundfile numpy huggingface_hub \
    --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
maya_env/bin/python synthesize.py --rewrites outputs/model_rewrites.jsonl --ref_wav dev_ref/spk.wav --ref_text "<transcript of spk.wav>" \
    --ref_lang hi --out_dir outputs/model_wavs --tts maya
python transcribe.py --wav_dir outputs/model_wavs --out outputs/model_asr.jsonl
python score.py $D --hyp outputs/model_asr.jsonl --field asr --tag model_audio
python mixed_lang.py $D --hyp outputs/model_asr.jsonl --field asr --tag model_audio
```
Every system is compared with the same voice, reference clip, ASR and scorer; only the frontend differs.

## 6. Results (lenient, share of items correct)

**Facts and names, audio.** Dev = 20 + 20 replies, test = 50 + 50.

| System | Dev hi-en | Dev ta-en | Test hi-en | Test ta-en |
|---|---|---|---|---|
| Baseline (`sarvam-m` + Appendix C) | 0.746 | 0.363 | 0.833 | 0.313 |
| Rules v1 (English number words in Tamil) | 0.888 | 0.317 | 0.877 | 0.193 |
| Rules v2 (Tamil number words) | 0.888 | 0.717 | 0.883 | 0.627 |
| Rules v3 (+ Tamil digits in IDs) | 0.888 | 0.758 | 0.883 | 0.710 |
| **Model v5 + verifier (final)** | 0.838 | 0.775 | **0.907** | **0.750** |
| Rules v4 (v3 + Devanagari Hindi words) | 0.867 | 0.758 | 0.870 | 0.710 |
| Model v6 (Devanagari Hindi labels) | 0.867 | 0.792 | 0.853 | 0.713 |

**With the final voice** (the Part 2 system, `v1/checkpoint-600`; reference `dev_ref/spk.wav`; outputs
`outputs/*_v1voice_*`). These are the numbers for the frozen system:

| System | Dev hi-en | Dev ta-en | Test hi-en | Test ta-en |
|---|---|---|---|---|
| Baseline (`sarvam-m` + Appendix C) | 0.721 | 0.358 | 0.857 | 0.313 |
| Rules v3 | 0.763 | 0.808 | – | – |
| **Model v5 + verifier (final)** | **0.813** | **0.808** | **0.857** | **0.740** |

Mixed-language reading with the final voice (hi / ta): dev 0.507 / 0.230 for the baseline against 0.504 / 0.352 for ours;
test 0.485 / 0.216 against 0.452 / 0.322.

**Other measures**

| | Baseline | Model v5 + verifier |
|---|---|---|
| Facts, text, dev (hi / ta) | 0.879 / 0.492 | 1.000 / 0.983 |
| Facts, text, test (hi / ta) | 0.857 / 0.480 | 0.963 / 0.943 (rules v3: 0.933 / 0.923) |
| Tamil replies translated into Hindi (dev) | 8 / 20 | 0 / 20 |
| Mixed-language reading, audio, dev (hi / ta) | 0.499 / 0.197 | 0.500 / 0.288 |
| Exact match on val (unseen templates) | – | 0.968 (+ verifier 0.978; rules 0.463) |
| Model output kept by verifier | – | 70% dev, 79% test |
| Rewrite time per reply | ≈327 s (24B, 2×T4) | ≈0.5 s (1.5B, 1×T4, batched) |
| Training cost | – | 1.67 GPU-hours (1×T4) |

## 7. What we learned

- Tamil numbers must be spoken in Tamil: English number words in Tamil text dropped Tamil audio to 0.19–0.32 although
  the text was correct (rules v1 → v2).
- The trained model matches the rules on facts and handles formats the rules miss (Rs./INR, `25.03.2027`, `18:45`,
  `+91 …`, counts vs IDs): 97% exact match on unseen templates against 46% for the rules.
- Writing romanised Hindi in Devanagari (rules v4, model v6) gave no measurable gain: the voice already reads
  romanised Hindi correctly and the ASR writes everything in Devanagari, so only listeners can judge naturalness.

## 8. Limits

- Dev and test are small (20 and 50 replies per pair): differences below about 0.05 are within noise.
- Audio scores rely on ASR and are pessimistic (ASR spelling variants of names and Hinglish words).
- The answer keys, templates and lexicon were written by the team after seeing the dev and test replies; the
  generator's leakage check finds no shared 4-word sequence, but the data are not fully blind.
- Tamil is spoken by a voice cloned from a Hindi clip; this is the same for every system.
- The first table uses `maya2-native`; the final-voice table above uses the frozen Part 2 system. Rules v3 was not
  re-run on test with the final voice.
