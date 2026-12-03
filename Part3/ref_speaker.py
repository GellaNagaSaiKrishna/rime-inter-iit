"""Transcribe the pooled speaker's enrollment clip, so the voice can be cloned from audio alone.

python ref_speaker.py --ref_wav pooled/enroll.wav --out eval/ref.json

Whisper large-v3 (pinned) detects the language and transcribes the clip. Writes ref_wav, ref_text and ref_lang
(hi / ta / en; Urdu counts as Hindi) for synthesize.py --ref_json.
"""
import argparse, json, os

WHISPER, WHISPER_REV = "openai/whisper-large-v3", "06f233fe06e710322aca913c1bc4249a0d71fce1"   # pinned
LANG = {"hindi": "hi", "urdu": "hi", "tamil": "ta", "english": "en", "hi": "hi", "ur": "hi", "ta": "ta", "en": "en"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref_wav", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    import torch, soundfile as sf, torchaudio
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = WhisperProcessor.from_pretrained(WHISPER, revision=WHISPER_REV)
    model = WhisperForConditionalGeneration.from_pretrained(WHISPER, revision=WHISPER_REV).to(dev).float().eval()
    wav, sr = sf.read(a.ref_wav, dtype="float32")
    wav = torch.from_numpy(wav if wav.ndim == 1 else wav.mean(axis=1))
    if sr != 16000:
        wav = torchaudio.functional.resample(wav, sr, 16000)
    feats = proc(wav.numpy(), sampling_rate=16000, return_tensors="pt").input_features.to(dev)
    with torch.no_grad():
        lang_ids = model.detect_language(feats)
        code = proc.tokenizer.convert_ids_to_tokens(int(lang_ids[0])).strip("<|>")
        ref_lang = LANG.get(code)
        assert ref_lang, f"enrollment language {code} is not hi, ta or en"
        out = model.generate(feats, language=ref_lang, task="transcribe", max_new_tokens=440)
    text = proc.batch_decode(out, skip_special_tokens=True)[0].strip()
    rec = {"ref_wav": os.path.abspath(a.ref_wav), "ref_text": text, "ref_lang": ref_lang, "whisper_language": code,
           "asr": f"{WHISPER}@{WHISPER_REV}"}
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(rec, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(rec)


if __name__ == "__main__":
    main()
