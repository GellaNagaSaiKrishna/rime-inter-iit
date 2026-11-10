"""ASR over synthesized wavs, so score.py can run in audio mode (--field asr).

Default backend: ai4bharat/indic-conformer-600m-multilingual. It writes numbers as words in native script,
which is what we need. Whisper tends to turn spoken numbers back into digits ("4:30"), and those would wrongly
count as misses, so use it only as a sanity check.
Check the model card for the current call signature.

python transcribe.py --wav_dir outputs/baseline_wavs --out outputs/baseline_asr.jsonl
"""
import argparse, glob, json, os


def load_asr(name):
    import torch, torchaudio
    if name == "indicconformer":
        from transformers import AutoModel
        m = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True)

        def run(path, lang):
            import soundfile as sf
            data, sr = sf.read(path, dtype="float32", always_2d=True)   # (frames, channels)
            wav = torch.from_numpy(data.T).mean(dim=0, keepdim=True)     # mono, shape (1, n)
            if sr != 16000:
                wav = torchaudio.functional.resample(wav, sr, 16000)
            return m(wav, lang, "rnnt")
        return run
    if name == "whisper":
        from transformers import pipeline
        p = pipeline("automatic-speech-recognition", model="openai/whisper-large-v3",
                     device=0 if torch.cuda.is_available() else -1)
        return lambda path, lang: p(path, generate_kwargs={"language": lang, "task": "transcribe"})["text"]
    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav_dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--asr", default="indicconformer", choices=["indicconformer", "whisper"])
    a = ap.parse_args()
    run = load_asr(a.asr)
    with open(a.out, "w", encoding="utf-8") as f:
        for p in sorted(glob.glob(os.path.join(a.wav_dir, "*.wav"))):
            rid = os.path.basename(p)[:-4]
            lang = "hi" if rid.startswith("hi") else "ta"
            txt = run(p, lang)
            f.write(json.dumps({"id": rid, "asr": txt, "asr_model": a.asr}, ensure_ascii=False) + "\n")
            print(rid, txt[:100])


if __name__ == "__main__":
    main()
