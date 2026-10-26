"""Synthesize every (sentence, n_errors) TTS input in texts/{lang}.csv with one TTS system.

  python synth.py --system mms_tts --langs hindi tamil
  python synth.py --system indic_tts      # needs `pip install coqui-tts` + the Indic-TTS checkpoints

Systems take only the text, so this script imports nothing from the scorers' stack.
Multi-speaker systems alternate female/male voice by sentence.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
import torch

HERE = Path(__file__).parent
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"
ISO3 = {"hindi": "hin", "tamil": "tam"}


class MMSTTS:
    """facebook/mms-tts-{hin,tam}: VITS reading native-script characters directly (no G2P),
    so injected spelling errors reach the audio unchanged. One speaker per language."""
    def __init__(self, lang):
        from transformers import AutoTokenizer, VitsModel
        name = f"facebook/mms-tts-{ISO3[lang]}"
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = VitsModel.from_pretrained(name).to(DEVICE).eval()
        self.sr = self.model.config.sampling_rate

    @torch.no_grad()
    def __call__(self, text, gender):
        torch.manual_seed(0)  # VITS duration predictor is stochastic
        return self.model(**self.tok(text, return_tensors="pt").to(DEVICE)).waveform[0].cpu().numpy()


class IndicTTS:
    """AI4Bharat Indic-TTS (IIT Madras TTS data): FastPitch + HiFi-GAN, male and female voices.
    Checkpoints: github.com/AI4Bharat/Indic-TTS/releases (v1-checkpoints-release/{hi,ta}.zip)."""
    ROOT = Path("/root/.cache/indic_tts")

    def __init__(self, lang):
        from TTS.utils.synthesizer import Synthesizer
        d = self.ROOT / {"hindi": "hi", "tamil": "ta"}[lang]
        self.syn = Synthesizer(tts_checkpoint=str(d / "fastpitch/best_model.pth"),
                               tts_config_path=str(d / "fastpitch/config.json"),
                               tts_speakers_file=str(d / "fastpitch/speakers.pth"),
                               vocoder_checkpoint=str(d / "hifigan/best_model.pth"),
                               vocoder_config=str(d / "hifigan/config.json"), use_cuda=DEVICE != "cpu")
        self.sr = self.syn.output_sample_rate

    def __call__(self, text, gender):
        return np.array(self.syn.tts(text, speaker_name=gender))


SYSTEMS = {"mms_tts": MMSTTS, "indic_tts": IndicTTS}
# Planned once the HF account accepts their gates: IndicF5 (ai4bharat/IndicF5, voice prompt from
# IndicVoices-R) and Indic Parler-TTS (ai4bharat/indic-parler-tts, needs transformers 4.46 venv).


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True, choices=list(SYSTEMS))
    ap.add_argument("--langs", nargs="+", default=["hindi", "tamil"])
    args = ap.parse_args()

    for lang in args.langs:
        texts = pd.read_csv(HERE / "texts" / f"{lang}.csv")
        out_dir = HERE / "data" / lang / args.system
        out_dir.mkdir(parents=True, exist_ok=True)
        todo = [r for r in texts.itertuples() if not (out_dir / f"{r.text_id}_e{r.n_errors}.wav").exists()]
        if not todo:
            continue
        tts = SYSTEMS[args.system](lang)
        for k, r in enumerate(todo):
            gender = "female" if int(r.text_id.rsplit("_", 1)[1]) % 2 == 0 else "male"
            sf.write(out_dir / f"{r.text_id}_e{r.n_errors}.wav", tts(r.tts_text, gender), tts.sr)
            if k % 50 == 0:
                print(f"{lang}/{args.system}: {k}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
