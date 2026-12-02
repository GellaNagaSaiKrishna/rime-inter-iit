"""Build the Part 4 contributed test set in the official format.

  python build_test_set.py --raw /home/rime/vedant/part4_raw --out /home/rime/vedant/test_set/part4

Input (raw):  Human_Recording_Script - Untitled.csv (Filename, Sentence to Record) and
              Part4_{hi,ta}/human_{hi,ta}_mp_NN{a,b}.m4a, one native speaker per language.
              Each pair NNa/NNb differs by exactly one word (a minimal pair).
Output:       inputs/manifest.csv, inputs/clips/*.wav, inputs/refs/*.wav, answers/clip_metadata.csv.

Design:
- One pair per language is held out and used only as the speaker reference (a + b joined):
  Hindi pair 14 (the speaker added a word, so it cannot serve as a test item), Tamil pair 15,
  so the reference is never identical to a clip and its sentences differ from every clip text.
- The other 28 texts per language are rendered by 4 sources: the human speaker, MMS-TTS,
  Google TTS (gTTS) and Microsoft Edge neural TTS. 28 x 4 = 112 clips per language.
- Every clip is a minimal-pair item: target_word is the word in its text, contrast is the
  partner text's word.
- Every clip goes through the same processing (mono, 24 kHz, 16-bit, silence trimmed, loudness
  matched), and clip IDs are random, so nothing in inputs/ reveals the source system.
"""
import argparse
import asyncio
import csv
import random
import shutil
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 24000
LANGS = {"hi": {"name": "Hindi", "mms": "facebook/mms-tts-hin", "gtts": "hi", "edge": "hi-IN-SwaraNeural", "edge_male": "hi-IN-MadhurNeural"},
         "ta": {"name": "Tamil", "mms": "facebook/mms-tts-tam", "gtts": "ta", "edge": "ta-IN-PallaviNeural", "edge_male": "ta-IN-ValluvarNeural"}}
REF_PAIR = {"hi": "14", "ta": "15"}
SYSTEMS = ["human", "mms_tts", "gtts", "edge_tts", "edge_tts_male"]
# Pairs kept for our own dev set (stratified by contrast); every other pair goes to the test set
DEV_PAIRS = {"hi": ["08", "10", "11", "12"], "ta": ["08", "09", "10", "14"]}


def to_wav(src, dst):
    """Any audio file -> mono 24 kHz 16-bit WAV (ffmpeg)."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", str(SR),
                    "-sample_fmt", "s16", str(dst)], check=True)


def tidy(path, target_rms_db=-20.0):
    """Trim leading/trailing silence (keep 0.15 s) and match loudness, the same way for every source."""
    x, sr = sf.read(path, dtype="float32")
    frame = int(0.02 * sr)
    energy = np.array([np.sqrt(np.mean(x[i:i + frame] ** 2) + 1e-12) for i in range(0, len(x), frame)])
    voiced = np.where(20 * np.log10(energy) > 20 * np.log10(energy.max()) - 40)[0]
    pad = int(0.15 * sr)
    start = max(0, voiced[0] * frame - pad)
    end = min(len(x), (voiced[-1] + 1) * frame + pad)
    x = x[start:end]
    gain = 10 ** ((target_rms_db - 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)) / 20)
    x = x * gain
    x = x / max(1.0, np.abs(x).max() / 0.98)  # never clip
    sf.write(path, x, sr, subtype="PCM_16")
    return len(x) / sr


def mms_tts(texts, model_id, out_paths):
    import torch
    from transformers import AutoTokenizer, VitsModel
    tok = AutoTokenizer.from_pretrained(model_id)
    model = VitsModel.from_pretrained(model_id).eval()
    torch.manual_seed(0)
    for text, out in zip(texts, out_paths):
        with torch.no_grad():
            wav = model(**tok(text, return_tensors="pt")).waveform[0].numpy()
        tmp = out.with_suffix(".raw.wav")
        sf.write(tmp, wav, model.config.sampling_rate)
        to_wav(tmp, out)
        tmp.unlink()


def g_tts(texts, lang, out_paths):
    from gtts import gTTS
    for text, out in zip(texts, out_paths):
        with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
            gTTS(text, lang=lang).write_to_fp(f)
            f.flush()
            to_wav(f.name, out)


def edge_tts(texts, voice, out_paths):
    import edge_tts as et

    async def run():
        for text, out in zip(texts, out_paths):
            with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
                await et.Communicate(text, voice).save(f.name)
                to_wav(f.name, out)
    asyncio.run(run())


def words(text):
    return re.sub(r"[।.,!?]", "", text).split()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dev-out", type=Path, required=True, help="where the dev pairs go (same format)")
    ap.add_argument("--seed", type=int, default=3089)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    script = {r["Filename"].removesuffix(".wav"): r["Sentence to Record"].strip()
              for r in csv.DictReader(open(args.raw / "Human_Recording_Script - Untitled.csv", encoding="utf-8"))}
    clips_dir, refs_dir = args.out / "inputs" / "clips", args.out / "inputs" / "refs"
    for d in (clips_dir, refs_dir, args.out / "answers"):
        d.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=args.raw))

    used_ids = set()
    def new_id():
        while (i := f"{rng.getrandbits(32):08x}") in used_ids:
            pass
        used_ids.add(i)
        return i

    manifest, metadata, dev_manifest, dev_metadata = [], [], [], []
    for d in (args.dev_out / "inputs" / "clips", args.dev_out / "inputs" / "refs", args.dev_out / "answers"):
        d.mkdir(parents=True, exist_ok=True)
    for lang, cfg in LANGS.items():
        keys = sorted(k for k in script if k.startswith(f"human_{lang}_mp_"))
        text_ids = [k.removeprefix("human_") for k in keys]  # e.g. hi_mp_01a

        # Speaker reference: held-out pair 15, both sentences joined with a short pause
        parts = []
        for side in "ab":
            w = work / f"ref_{lang}_{side}.wav"
            to_wav(args.raw / f"Part4_{lang}" / f"human_{lang}_mp_{REF_PAIR[lang]}{side}.m4a", w)
            tidy(w)
            parts.append(sf.read(w, dtype="float32")[0])
        ref_id = new_id()
        ref_path = refs_dir / f"{ref_id}.wav"
        sf.write(ref_path, np.concatenate([parts[0], np.zeros(int(0.4 * SR), "float32"), parts[1]]), SR, subtype="PCM_16")
        shutil.copy(ref_path, args.dev_out / "inputs" / "refs" / ref_path.name)

        items = [t for t in text_ids if not t[:-1].endswith(f"_{REF_PAIR[lang]}")]
        texts = {t: script[f"human_{t}"] for t in items}
        partner = {t: t[:-1] + ("b" if t.endswith("a") else "a") for t in items}

        # Render every text with every source into the work folder
        rendered = {s: {t: work / f"{s}_{t}.wav" for t in items} for s in SYSTEMS}
        for t in items:
            to_wav(args.raw / f"Part4_{lang}" / f"human_{t}.m4a", rendered["human"][t])
        order = list(items)
        mms_tts([texts[t] for t in order], cfg["mms"], [rendered["mms_tts"][t] for t in order])
        g_tts([texts[t] for t in order], cfg["gtts"], [rendered["gtts"][t] for t in order])
        edge_tts([texts[t] for t in order], cfg["edge"], [rendered["edge_tts"][t] for t in order])
        edge_tts([texts[t] for t in order], cfg["edge_male"], [rendered["edge_tts_male"][t] for t in order])

        for s in SYSTEMS:
            for t in items:
                dur = tidy(rendered[s][t])
                assert dur <= 20.0, (s, t, dur)
                diff = [(x, y) for x, y in zip(words(texts[t]), words(script[f"human_{partner[t]}"])) if x != y]
                assert len(diff) == 1, (t, diff)
                cid = new_id()
                is_dev = t[-3:-1] in DEV_PAIRS[lang]
                root = args.dev_out if is_dev else args.out
                rendered[s][t].rename(root / "inputs" / "clips" / f"{cid}.wav")
                (dev_manifest if is_dev else manifest).append({"clip_id": cid, "audio_path": f"inputs/clips/{cid}.wav", "language": cfg["name"],
                                 "text": texts[t], "reference_audio_path": f"inputs/refs/{ref_id}.wav",
                                 "target_word": diff[0][0], "contrast": diff[0][1]})
                (dev_metadata if is_dev else metadata).append({"clip_id": cid, "system_id": s, "text_id": t})

    for out, man, meta in [(args.out, manifest, metadata), (args.dev_out, dev_manifest, dev_metadata)]:
        rng.shuffle(man)  # row order must not reveal the source either
        order = {r["clip_id"]: i for i, r in enumerate(man)}
        meta.sort(key=lambda r: order[r["clip_id"]])
        with open(out / "inputs" / "manifest.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(man[0]))
            w.writeheader()
            w.writerows(man)
        with open(out / "answers" / "clip_metadata.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["clip_id", "system_id", "text_id"])
            w.writeheader()
            w.writerows(meta)
    for leftover in work.iterdir():
        leftover.unlink()
    work.rmdir()
    print(f"test: {len(manifest)} clips -> {args.out}; dev: {len(dev_manifest)} clips -> {args.dev_out}")


if __name__ == "__main__":
    main()
