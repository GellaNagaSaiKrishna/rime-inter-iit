"""Part 3 scored baseline, stage 2: the Part 2 voice system reads the LLM rewrite UNCHANGED.

The voice system is your team's Part 2 checkpoint from BEFORE any Part 3 training (its hash goes in freeze.txt).
Plug it in by editing `load_tts()` below — it must return a function
    synth(text: str, ref_wav: str, ref_text: str, lang: str) -> (np.ndarray float32 mono, sample_rate)
Nothing else in the pipeline should change between baseline and your system except the text going in.

python synthesize.py --rewrites outputs/baseline_rewrites.jsonl --ref_wav spk.wav --ref_text "..." \
                     --out_dir outputs/baseline_wavs --tts maya
"""
import argparse, json, os, time
import numpy as np
import soundfile as sf

MAYA_CKPT = "maya-research/maya2-native"   # pin a revision / record the snapshot hash in freeze.txt
REF_LANG = ["hi"]
MAYA_NORMALIZE = [True]                    # keep IDENTICAL for baseline and your system


def load_tts(name):
    if name == "indicf5":
        # Placeholder until the Part 2 system is ready. ai4bharat/IndicF5 (Hindi + Tamil among its 11 languages).
        # Check the model card for the current call signature before relying on this.
        from transformers import AutoModel
        model = AutoModel.from_pretrained("ai4bharat/IndicF5", trust_remote_code=True)

        def synth(text, ref_wav, ref_text, lang):
            audio = model(text, ref_audio_path=ref_wav, ref_text=ref_text)
            audio = np.asarray(audio, dtype=np.float32)
            if audio.dtype == np.int16 or np.abs(audio).max() > 1.5:
                audio = audio / 32768.0
            return audio, 24000
        return synth

    if name == "maya":
        # Part 2 voice system: maya-research/maya2-native (Apache-2.0, 24 kHz, hi/ta/en among 12 languages).
        # Needs Python 3.10-3.12 -> run this script with the venv python (see README / notebook).
        from maya3 import Maya3TTS
        model = Maya3TTS.from_pretrained(MAYA_CKPT, max_seats=1)
        registered = {}

        def synth(text, ref_wav, ref_text, lang):
            if ref_wav not in registered:
                registered[ref_wav] = "spk0"
                model.register_voice("spk0", ref_audio=ref_wav, ref_text=ref_text, lang=REF_LANG[0])
            audio = model.generate(text, lang=lang, voice=registered[ref_wav], normalize=MAYA_NORMALIZE[0])
            return np.asarray(audio, dtype=np.float32).reshape(-1), 24000
        return synth

    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rewrites", required=True)
    ap.add_argument("--field", default="rewrite", help="use 'raw' to synthesize the unrewritten text (ablation)")
    ap.add_argument("--ref_wav", required=True)
    ap.add_argument("--ref_text", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--tts", default="maya", choices=["maya", "indicf5"])
    ap.add_argument("--ref_lang", default="hi", help="language of the reference clip")
    ap.add_argument("--no_normalize", action="store_true", help="turn off maya's built-in text normaliser")
    a = ap.parse_args()
    REF_LANG[0] = a.ref_lang
    MAYA_NORMALIZE[0] = not a.no_normalize

    synth = load_tts(a.tts)
    os.makedirs(a.out_dir, exist_ok=True)
    log = open(os.path.join(a.out_dir, "synth_log.jsonl"), "w", encoding="utf-8")
    for l in open(a.rewrites, encoding="utf-8"):
        r = json.loads(l)
        lang = "hi" if (r.get("pair") or r["id"]).startswith("hi") else "ta"
        t0 = time.perf_counter()
        wav, sr = synth(r[a.field], a.ref_wav, a.ref_text, lang)
        dt = time.perf_counter() - t0
        path = os.path.join(a.out_dir, f"{r['id']}.wav")
        sf.write(path, wav, sr)
        rec = {"id": r["id"], "wav": path, "tts_seconds": round(dt, 3), "audio_seconds": round(len(wav) / sr, 3),
               "llm_seconds": r.get("llm_seconds"),
               # non-streaming pipeline: time to first audio = full LLM rewrite + full synthesis
               "time_to_first_audio": round(dt + (r.get("llm_seconds") or 0), 3)}
        rec.update({"tts": a.tts, "field": a.field, "normalize": MAYA_NORMALIZE[0], "lang": lang})
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(rec)


if __name__ == "__main__":
    main()
