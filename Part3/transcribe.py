"""ASR over synthesized wavs (IndicConformer, numbers come out as words), so score.py can run with --field asr.
Writes and flushes one line per clip and skips clips already transcribed, so a stopped run keeps its work.

python transcribe.py --wav_dir outputs/rules_v2_wavs --out outputs/rules_v2_asr.jsonl
"""
import argparse, glob, json, os, traceback


def load_asr():
    import torch, soundfile as sf, numpy as np
    from transformers import AutoModel
    m = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True,
                                  revision="2a77d305038dfc502fd9464e7d028b90381976cb")   # pinned

    def run(path, lang):
        import torchaudio
        wav, sr = sf.read(path, dtype="float32")
        wav = torch.from_numpy(wav if wav.ndim == 1 else wav.mean(axis=1)).unsqueeze(0)
        if sr != 16000:
            wav = torchaudio.functional.resample(wav, sr, 16000)
        return m(wav, lang, "rnnt")
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav_dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["id"] for l in open(a.out, encoding="utf-8") if l.strip()}
    run = load_asr()
    n = 0
    with open(a.out, "a", encoding="utf-8") as f:
        for p in sorted(glob.glob(os.path.join(a.wav_dir, "*.wav"))):
            rid = os.path.basename(p)[:-4]
            if rid in done: continue
            lang = "hi" if rid.startswith("hi") else "ta"
            try:
                txt = run(p, lang)
            except Exception:
                print("FAILED", rid); traceback.print_exc(); continue
            f.write(json.dumps({"id": rid, "asr": txt, "asr_model": "indicconformer"}, ensure_ascii=False) + "\n"); f.flush()
            n += 1; print(rid, txt[:60])
    print("done", n, "new;", len(done) + n, "total")


if __name__ == "__main__":
    main()
