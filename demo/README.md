# Team 3089 demo (Track 1, all four parts)

Everything for `demo.mp4` and the live demo app. **Consent:** the demo shows one cloned voice, Part 2 speaker C,
who must agree to the demo in writing (a signed line on their Appendix D form, kept by the team). Cloned clips,
voices and videos never go into git or anywhere public; `.gitignore` keeps them out.

```
app/      Streamlit app: all four parts, each next to its baseline (live voice cloning, live Part 3 frontend,
          Part 4 scoring, Part 1 numbers)
kaggle/   makes every demo.mp4 clip on a free GPU (Kaggle or Colab) with the frozen code 43128ae
video/    builds demo.mp4: intro/ (30 s summary, brag) + the demo segments from demo.md
samples/  texts for a live demo (Maithili sentences, Part 3 replies, notes) and a suggested order
```

## 1. Set up once (Windows, Python 3.13)

```powershell
cd <repo>
py -3.13 -m venv demo\.venv
demo\.venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
demo\.venv\Scripts\python.exe -m pip install omnivoice==0.2.1 streamlit soundfile imageio-ffmpeg "speechbrain>=1.0" peft
bash Part-2/finetune/fetch_checkpoints.sh            # the two frozen voice checkpoints (3.3 GB each)
bash Part3/fetch_adapter.sh                          # Part 3 LoRA adapter (optional: rules v3 runs without it)
demo\.venv\Scripts\python.exe demo\app\prefetch_models.py --part4    # public models, pinned revisions
```
On Windows, if a `sha256sum -c` check fails with `\r` in the file names, the `.sha256` file has Windows line
endings: run `tr -d '\r' < X.sha256 | sha256sum -c -` instead.

## 2. Run the app

```powershell
$env:DEMO_SPEAKER_ALLOW = "C"            # offer only the consented voice
demo\.venv\Scripts\python.exe -m streamlit run demo\app\app.py --server.port 8501
```
Open http://localhost:8501. On a laptop CPU a clip takes 2–3 minutes; each one plays as soon as it is ready.
Public link for a few days (password, uploads only): `powershell -ExecutionPolicy Bypass -File demo\app\serve_public.ps1 -Password <pw>`
(needs `winget install Cloudflare.cloudflared`; `-Stop` ends it). For a Google Meet demo, share the browser tab
with "Also share tab audio".

## 3. Make the clips on a GPU

See `kaggle/README.md`: `make_bundle.py` builds a private dataset (or a zip for Colab), the job runs the frozen
Part 2, 3 and 4 code (about 30–45 min) and returns `demo_clips.tgz`. Unpack it to `demo\kaggle\out\clips`.

## 4. Build demo.mp4

```powershell
demo\.venv\Scripts\python.exe -I demo\video\build.py --reply ta-en-018 --xl C_hi_02
```
Writes `demo\video\out\demo.mp4` (and a WebM preview). Segments, as `demo.md` asks:

| # | Part | Shows |
|---|---|---|
| intro | all | 30 s summary of the four parts (`video/intro/make_intro.py` re-renders it) |
| 0 | – | C's real voice: the prompt window every clip is cloned from |
| 1 | 1 + 2 | two of our Maithili sentences: voice-gain baseline, then ours (v1) |
| 2 | 3 | a Tamil-English reply with an ID, date and time: sarvam-m's rewrite, then ours, both read by v1 |
| 3 | 2 | C (English) in Hindi: C's real recording, stock OmniVoice, ours |
| 3b | 2 | the same in Tamil (`--xl2 C_ta_01`; `--xl2 ""` skips it) |
| 4 | 4 | our evaluator's scores next to the baseline evaluator's |
| 5 | – | a failure that remains: digits read raw |
| 6 | – | close |

`video/journey.py` builds `out/demo_journey.mp4` (3:37, demo only, narrated): Parts 1 + 2 (the data filter, then the voice speaking Maithili), then one reply (`ta-en-018`) through Parts 3 + 2 + 4. Narration: `journey.py --dump-narration`, then `narrate.py <model dir>` in a venv with `kokoro-onnx` (stock voice af_heart, model files from the kokoro-onnx releases), spoken only over text frames and before clips.

Music plays only under the text frames and fades out before every voice clip (`--no-music` turns it off).
Each clip is generated once with the frozen code (seed per item, no picking) and level-matched to -20 LUFS.
