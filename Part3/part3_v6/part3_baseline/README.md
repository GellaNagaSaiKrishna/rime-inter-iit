# Rime · Track 1 · Part 3 ("Say it right"): scored baseline

## 1. What the baseline is
The PS fixes it (Part 3 "scored baseline" + Appendix C). We don't choose it.

| Stage | Setting |
|---|---|
| LLM rewrite | `sarvamai/sarvam-m`, rev `01534a53c46f2788e392dbb3d994e0fa8f04d3fd`, 4-bit NF4 (bitsandbytes) |
| Prompt | `prompt_appendix_c.txt` (Appendix C, verbatim; sha256 `cf3434a1…5e089491`), sent as the only user message, chat template unchanged, thinking **off** |
| Decoding | greedy: `do_sample=False, num_beams=1, repetition_penalty=1.0, max_new_tokens=1024`. Only the newly generated text, with special tokens removed, is passed on unchanged |
| Voice system | Part 2 baseline `maya-research/maya2-native`, voice cloned from a 9.7 s Hindi reference clip (`--ref_lang hi`), `normalize=True`, output language = the reply's pair (`hi` / `ta`) |

Note: sarvam-m's own chat template inserts the system prompt `You are a helpful assistant.`. We add no system message and leave the template unchanged, as Appendix C requires. *(Ask a judge to confirm this is acceptable.)*

## 2. Files
| File | What it does |
|---|---|
| `prompt_appendix_c.txt` | Appendix C prompt |
| `rewrite.py` | Stage 1: LLM rewrite → `outputs/baseline_rewrites.jsonl` + `.meta.json` (versions, prompt hash, rendered chat template, per-reply latency) |
| `synthesize.py` | Stage 2: maya2-native reads each rewrite → `outputs/baseline_wavs/*.wav` + `synth_log.jsonl` (TTS time, time to first audio). Needs Python 3.10–3.12 → runs in its own venv |
| `transcribe.py` | Speech recognition on the wavs (`ai4bharat/indic-conformer-600m-multilingual`, gated: accept the terms on HF and log in) → `outputs/baseline_asr.jsonl` |
| `score.py`, `matching.py` | Scoring algorithm (section 4) |
| `make_results.py` | Merges every `*_summary.csv` + latency into `outputs/results_part3.csv` |
| `dev_set/make_dev_set.py` | Dev set + answer key (20 Hindi–English, 20 Tamil–English replies) → `hi_en.jsonl`, `ta_en.jsonl` |

## 3. How to run it (what we actually ran)

### 3a. LLM rewrite (Kaggle, GPU T4 ×2, Internet on, about 3.5 h → run as *Save Version → Save & Run All*)
```python
# cell 1: copy code from the dataset
import os, glob, shutil
src = os.path.dirname(glob.glob('/kaggle/input/**/rewrite.py', recursive=True)[0])
shutil.copytree(src, '/kaggle/working/part3_baseline', dirs_exist_ok=True)
os.chdir('/kaggle/working/part3_baseline'); os.makedirs('outputs', exist_ok=True)
```
```python
# cell 2
!pip -q install -U "transformers>=4.51,<4.60" accelerate bitsandbytes soundfile sentencepiece indic-transliteration==2.3.82 rapidfuzz
```
```python
# cell 3
!python dev_set/make_dev_set.py
!python rewrite.py --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/baseline_rewrites.jsonl
!python score.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/baseline_rewrites.jsonl --field rewrite --tag baseline_text --out outputs
```

### 3b. Voice + speech recognition + audio score (new notebook; inputs: this dataset, the 3a notebook's output, the reference-clip dataset)
```python
# cell 1
import os, glob, shutil
src = os.path.dirname(glob.glob('/kaggle/input/**/rewrite.py', recursive=True)[0])
shutil.copytree(src, '/kaggle/working/part3_baseline', dirs_exist_ok=True)
os.chdir('/kaggle/working/part3_baseline'); os.makedirs('outputs', exist_ok=True)
shutil.copy(glob.glob('/kaggle/input/**/baseline_rewrites.jsonl', recursive=True)[0], 'outputs/baseline_rewrites.jsonl')
REF_WAV = glob.glob('/kaggle/input/**/spk.wav', recursive=True)[0]
REF_TEXT = "भारत में अनेक स्मारक हैं और हर एक स्मारक का अपना ऐतिहासिक महत्व है, भारतीय संस्कृति को लंबे समय तक जीवित रखने के लिए"
```
```python
# cell 2: Python 3.12 env for maya
!pip -q install uv
!uv venv --python 3.12 /kaggle/working/maya_env
!uv pip install --python /kaggle/working/maya_env/bin/python "maya3[server] @ git+https://github.com/MayaResearch/maya2-native" soundfile numpy --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
```
```python
# cell 3: synthesize
!/kaggle/working/maya_env/bin/python synthesize.py --rewrites outputs/baseline_rewrites.jsonl --ref_wav "$REF_WAV" --ref_text "$REF_TEXT" --ref_lang hi --out_dir outputs/baseline_wavs --tts maya
```
```python
# cell 4: HF login (secret HF_TOKEN; accept the IndicConformer terms first)
from kaggle_secrets import UserSecretsClient
from huggingface_hub import login
login(UserSecretsClient().get_secret("HF_TOKEN"))
```
```python
# cell 5: speech recognition + scores
!pip -q install -U "transformers>=4.51,<4.60" soundfile indic-transliteration==2.3.82 rapidfuzz onnxruntime
!python transcribe.py --wav_dir outputs/baseline_wavs --out outputs/baseline_asr.jsonl
!python score.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/baseline_asr.jsonl --field asr --tag baseline_audio --out outputs
!python score.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/baseline_rewrites.jsonl --field rewrite --tag baseline_text --out outputs
!python make_results.py outputs
```
```python
# cell 6: download outputs
import os, shutil
os.chdir('/kaggle/working')
shutil.make_archive('part3_baseline_outputs', 'zip', 'part3_baseline/outputs')
from IPython.display import FileLink; FileLink('part3_baseline_outputs.zip')
```

### 3c. Re-score locally (no GPU)
```bash
pip install indic-transliteration==2.3.82 rapidfuzz
# unzip part3_baseline_outputs.zip into part3_baseline/outputs/
python dev_set/make_dev_set.py          # only if the answer key was edited
python score.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/baseline_rewrites.jsonl --field rewrite --tag baseline_text --out outputs
python score.py --dev dev_set/hi_en.jsonl dev_set/ta_en.jsonl --hyp outputs/baseline_asr.jsonl --field asr --tag baseline_audio --out outputs
python make_results.py outputs
```

## 4. How scoring works
The scores are **computed by code** (`score.py` + `matching.py`) by comparing system output against a hand-written answer key. They are automatic dev-set approximations of the official Part 3 measures. The official score comes from native listeners.

### 4.1 Dev set: 40 sentences, 105 checked items
| | Sentences | Items checked | Items per sentence |
|---|---|---|---|
| Hindi–English | 20 | 52 | 1–4 |
| Tamil–English | 20 | 53 | 1–4 |
| **Total** | **40** | **105** | |

| Item type | Hindi–English | Tamil–English |
|---|---|---|
| ID (PNR, UPI, vehicle no., phone, GST, passport…) | 13 | 13 |
| Amount (₹, %) | 11 | 11 |
| Time | 8 | 10 |
| Name | 8 | 8 |
| Date | 6 | 6 |
| Plain number | 6 | 5 |

Separately, 5 Hinglish trap words (the, to, is, main, Bas) are checked for `trap_acc`. They are **not** counted in the 105 items or in the facts & names score.

### 4.2 Audio scoring: speech → text → same scorer
The audio is not scored directly. It is first transcribed back into text, and that transcript is scored exactly like the text rewrite.

1. **Speech recognition:** `transcribe.py` runs **`ai4bharat/indic-conformer-600m-multilingual`** (AI4Bharat IndicConformer, ~600M parameters, RNNT decoding) on each maya wav. Audio is converted to mono and resampled to 16 kHz. Language is `hi` for Hindi–English and `ta` for Tamil–English. Output → `outputs/baseline_asr.jsonl`. The model is gated on Hugging Face (accept its terms, then log in with a token).
   - Why this model: it writes numbers as words (चार हज़ार). Whisper tends to turn spoken numbers back into digits (4000), which the scorer would count as misses even when the speech was right.
2. **Scoring:** `score.py --field asr` checks each answer-key item against the transcript, with the algorithm below.
3. **Effect:** anything the voice mispronounces, slurs or skips is not heard, so the item fails. Example hi-en-008: the rewrite said `बस दो मिनट`, but the recognizer heard `बस तुम नेटवर्क`, so the item "2" passes in text and fails in audio.
4. **Limitation:** recognition errors and spelling variants (`अयर` for `अय्यर`) can fail items a human would accept, so audio scores are slightly pessimistic.

### 4.3 Matching algorithm

**Answer key** (`dev_set/make_dev_set.py`): for each reply, every amount, date, time, number, ID and name, plus the readings accepted under Appendix B. Example: `₹2.5 lakh` → `ढाई लाख`, `two point five lakh`, `two and a half lakh`, … Each reading is written once, in its natural script.

**Algorithm (per reply):**
1. **Tokenize** the output (LLM rewrite in text mode, speech-recognition transcript in audio mode): Unicode NFC, drop nukta, chandrabindu → anusvara, lowercase, split on spaces, punctuation and symbols, and separate digit runs.
2. **Check each item:**
   - *Amounts / dates / times / numbers:* pass if any accepted reading appears as consecutive tokens. The last token may carry a suffix (`முக்காலுக்கு` matches `முக்கால்`).
   - *IDs:* accepted readings are **generated**, not listed. A dynamic-programming search over the tokens tries, character by character: letters as English letter names (Latin, Devanagari or Tamil spelling), digits one at a time in English/Hindi/Tamil, digit pairs as two-digit numbers (`forty five`, `पैंतालीस`, `double five`), `@` as at / at the rate, `.` as dot, word parts (`rahul`, `gmail`) as words, and fused letters (`एमएच`). The ID passes only if every character is read, in order.
   - *Names:* pass if any listed spelling appears. This is a rough text-level proxy; the official test compares against a reference recording.
3. **Two matching modes:**
   - *strict*: exact token match in the same script.
   - *lenient*: also converts both tokens to a loose Latin key (IAST transliteration, accents stripped, `h` dropped, doubled letters collapsed, final schwa dropped) and accepts equal keys, or ≥ 85 % fuzzy similarity when both keys are ≥ 4 letters and differ in length by ≤ 2. So `टू पॉइंट फाइव` matches `two point five`.
4. **Sentence score** = items passed / items in that sentence. Each item counts equally (e.g. 4 of 5 → 0.80, i.e. 8/10).
   **Pair score** = mean of its 20 sentence scores. **Overall** = mean of all 40 sentence scores. Each sentence counts equally however many items it has, matching how the official "Facts and names" measure averages over replies.

**Extra metrics:**
| Metric | Definition |
|---|---|
| `trap_acc` | Hinglish words that look English (`the`→थे, `to`→तो, `is`→इस, `main`→मैं, `Bas`→बस) rendered in Devanagari |
| `wrong_script_rate` | share of replies with more characters of the *other* pair's script (Tamil reply with more Devanagari than Tamil = translated into Hindi). Text mode only, because speech recognition forces the script |
| `residual_symbol_rate` | share of replies still containing digits, ₹, % or @ |
| latency | median LLM s, TTS s, time to first audio (= LLM + TTS; the pipeline doesn't stream) |

**Sanity checks run on the scorer:** raw unrewritten text → 0 on all facts. Hand-written correct rewrites → 27/27 items pass. A leftover English `the`, unconverted digits and a dropped PNR digit → all fail.

## 5. Baseline results (dev set, 20 replies per pair)
Scores are out of 1 (×10 for a mark out of 10). Audio rows are scored on the IndicConformer transcripts (section 4.2).

| Measure | Hindi–English | Tamil–English | All |
|---|---|---|---|
| **Facts & names, audio, lenient (headline)** | **0.746 (7.5/10)** | **0.363 (3.6/10)** | **0.554 (5.5/10)** |
| Facts & names, audio, strict | 0.692 | 0.283 | 0.488 |
| Facts & names, text, lenient | 0.879 | 0.492 | 0.685 |
| Facts & names, text, strict | 0.771 | 0.408 | 0.590 |
| Trap words correct | 1.00 | — | — |
| Wrong-script rate (text) | 0.00 | **0.40** | — |
| Residual symbols | 0.00 | 0.00 | — |
| Raw text, no rewrite (reference) | 0.121 | 0.121 | 0.121 |

Audio, lenient, by item type:
| | amount | date | ID | name | number | time |
|---|---|---|---|---|---|---|
| Hindi–English | 0.91 | 0.83 | 0.85 | 0.75 | 0.50 | 0.88 |
| Tamil–English | 0.64 | 0.33 | 0.31 | 0.75 | 0.20 | 0.20 |

Latency (median per reply, Kaggle 2×T4): LLM **321 s**, TTS **5.7 s**, time to first audio **327 s**. The LLM accounts for about 98 % of it.

## 6. Error analysis
- **Translation into Hindi (main failure):** 8/20 Tamil–English replies were rewritten into Hindi, against the prompt's own rule 1 (ta-en-003, 005, 014, 015, 016, 018, 019; 009 and 012 are mixed). Read in Tamil, they come out unintelligible (e.g. ta-en-014 transcript `ராஷன் கார்ட் அப்படேடே பந்திர தசர்…`).
- **Wrong numbers:** 6:45 → `ஆறு முப்பத்தைந்து` (6:35, ta-en-002); token 47 → `चवालीस` (44, ta-en-016); 9:05 PM → `nine PM` (hi-en-009).
- **Corrupted / mixed script:** `जायeg` (hi-en-013); Devanagari inside Tamil sentences (ta-en-009).
- **Loss between text and audio:** about 0.13 per pair. Part of it is the speech recognizer, not the voice: name spelling variants (`अयर` for `अय्यर`, `देश पांडे`), so audio scores are somewhat pessimistic. hi-en-008 (`बस दो मिनट रुक जाइए` → `बस तुम नेटवर्क चाहिए`) needs a listen to see whether TTS or recognition is at fault.

## 7. Caveats and to-do
- **Answer key:** drafted with AI help; **must be checked by native Hindi and Tamil speakers**, then re-score (3c). A missing valid reading turns a correct output into a miss.
- **Small sample:** 20 replies per pair, so differences of a few points between our system and the baseline aren't meaningful. Add bootstrap confidence intervals before claiming gains.
- **Unmeasured:** "same person" and "natural" need listeners. Run a small internal blind check, or use speaker similarity from the Part 4 judge.
- **Dev data only:** don't reuse these replies as our mid-term test set. That set must be new, recorded by native bilingual speakers with Appendix D consent.
- **Freeze:** record in `freeze.txt` the sarvam-m revision, the maya2-native snapshot hash, prompt sha256, library versions (`outputs/baseline_rewrites.jsonl.meta.json`) and this repo's commit.

## Final submission: trained frontend (Nov–Dec 2026)

| File | What it does |
|---|---|
| `rules_frontend.py` | rules v3: Tamil number/date/time words in Tamil replies (`--ta_id_digits ta` also for IDs) |
| `gen_data.py` | 40k train / 2k val (raw, spoken) pairs from 128 templates; spoken forms built by the rules code; leakage check |
| `train_lora.py` | LoRA fine-tune of Qwen2.5-1.5B-Instruct on one T4 (fp16) |
| `verifier.py` | accepts a model rewrite only if no digits remain, every reliable fact reading is present and >=90% of the reply's own words are kept; else rules v3 |
| `infer_frontend.py` | model + verifier on dev/test replies (same output format as the rules), or exact match on val |

```
python gen_data.py --out data --check dev_set/*.jsonl test_set/*.jsonl
python train_lora.py --train data/train.jsonl --val data/val.jsonl --out lora_out --max_train 24000
python infer_frontend.py --adapter lora_out --val data/val.jsonl --n 400
python infer_frontend.py --adapter lora_out --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/model_rewrites.jsonl
```
