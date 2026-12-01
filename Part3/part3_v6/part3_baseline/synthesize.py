"""Part 3 stage 2: a TTS voice (maya2-native or OmniVoice) reads the frontend output UNCHANGED.

python synthesize.py --rewrites outputs/rules_v2_rewrites.jsonl --ref_wav spk.wav --ref_text "..." \
                     --ref_lang hi --out_dir outputs/rules_v2_wavs --tts maya      # or --tts omnivoice
"""
import argparse, json, os, time
import numpy as np
import soundfile as sf

MAYA_CKPT = "maya-research/maya2-native"
OMNIVOICE_CKPT = "k2-fsa/OmniVoice"
REF_LANG = ["hi"]
MAYA_NORMALIZE = [True]          # keep IDENTICAL for every system


def load_tts(name):
    if name == "maya":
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
    if name == "omnivoice":
        import torch
        from omnivoice import OmniVoice
        model = OmniVoice.from_pretrained(OMNIVOICE_CKPT, device_map="cuda:0", dtype=torch.float16)
        prompts = {}

        def synth(text, ref_wav, ref_text, lang):
            if ref_wav not in prompts:
                prompts[ref_wav] = model.create_voice_clone_prompt(ref_audio=ref_wav, ref_text=ref_text)
            audio = model.generate(text=text, language=lang, voice_clone_prompt=prompts[ref_wav],
                                   normalize_text=MAYA_NORMALIZE[0])
            return np.asarray(audio[0], dtype=np.float32).reshape(-1), 24000
        return synth
    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rewrites", required=True)
    ap.add_argument("--field", default="rewrite")
    ap.add_argument("--ref_wav", required=True)
    ap.add_argument("--ref_text", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--tts", default="maya", choices=["maya", "omnivoice"])
    ap.add_argument("--ref_lang", default="hi")
    ap.add_argument("--no_normalize", action="store_true")
    a = ap.parse_args()
    REF_LANG[0] = a.ref_lang
    MAYA_NORMALIZE[0] = not a.no_normalize
    synth = load_tts(a.tts)
    os.makedirs(a.out_dir, exist_ok=True)
    done = {os.path.basename(p)[:-4] for p in os.listdir(a.out_dir) if p.endswith(".wav")}
    log = open(os.path.join(a.out_dir, "synth_log.jsonl"), "a", encoding="utf-8")
    for l in open(a.rewrites, encoding="utf-8"):
        r = json.loads(l)
        if r["id"] in done: continue                     # resume after a session reset
        lang = "hi" if (r.get("pair") or r["id"]).startswith("hi") else "ta"
        t0 = time.perf_counter()
        wav, sr = synth(r[a.field], a.ref_wav, a.ref_text, lang)
        dt = time.perf_counter() - t0
        path = os.path.join(a.out_dir, f"{r['id']}.wav")
        sf.write(path, wav, sr)
        rec = {"id": r["id"], "wav": path, "tts_seconds": round(dt, 3), "audio_seconds": round(len(wav) / sr, 3),
               "llm_seconds": r.get("llm_seconds"), "time_to_first_audio": round(dt + (r.get("llm_seconds") or 0), 3),
               "tts": a.tts, "normalize": MAYA_NORMALIZE[0], "lang": lang}
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(rec["id"], rec["tts_seconds"])


if __name__ == "__main__":
    main()
