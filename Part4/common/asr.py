"""ASR wrappers. Each maps (list of wav paths, language) -> list of transcripts.
To add a model: write a class with .transcribe(paths, lang) and register it in ASRS."""
import numpy as np
import torch
import torchaudio

from common.hf import REVISIONS, hf_token

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"
LANG = {"hindi": {"iso1": "hi", "iso3": "hin"}, "tamil": {"iso1": "ta", "iso3": "tam"}}


def load_16k(path):
    # soundfile instead of torchaudio.load: torchaudio's loader needs torchcodec, whose CUDA build
    # does not match this environment (same workaround as naturalness/volume.py)
    import soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    return torchaudio.functional.resample(torch.from_numpy(x.mean(1)), sr, 16000)


class WhisperASR:
    """openai/whisper-large-v3: the organizers' intelligibility model for Part 2 (Rime.pdf p.13)."""
    def __init__(self, batch_size=8):
        # Model + processor directly: the transformers 5.0 ASR pipeline fails on batched input
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        self.processor = WhisperProcessor.from_pretrained("openai/whisper-large-v3",
                                                           revision=REVISIONS["openai/whisper-large-v3"])
        self.model = WhisperForConditionalGeneration.from_pretrained(
            "openai/whisper-large-v3", revision=REVISIONS["openai/whisper-large-v3"], dtype=torch.float16).to(DEVICE).eval()
        self.batch_size = batch_size

    @torch.no_grad()
    def transcribe(self, paths, lang):
        out = []
        for i in range(0, len(paths), self.batch_size):  # clips are <= 30 s, so no long-form chunking
            wavs = [load_16k(p).numpy() for p in paths[i:i + self.batch_size]]
            feats = self.processor(wavs, sampling_rate=16000, return_tensors="pt").input_features
            ids = self.model.generate(feats.to(DEVICE, torch.float16), language=LANG[lang]["iso1"], task="transcribe")
            out += [t.strip() for t in self.processor.batch_decode(ids, skip_special_tokens=True)]
        return out


class IndicConformerASR:
    """ai4bharat/indic-conformer-600m-multilingual (gated): hybrid CTC/RNNT conformer, 22 Indian languages."""
    def __init__(self, decoder="ctc"):
        from transformers import AutoModel
        self.model = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual",
                                               trust_remote_code=True, token=hf_token())
        self.decoder = decoder

    @torch.no_grad()
    def transcribe(self, paths, lang):
        return [self.model(load_16k(p)[None], LANG[lang]["iso1"], self.decoder) for p in paths]


class MMSASR:
    """facebook/mms-1b-all with the language adapter. Greedy CTC with no language model,
    so it cannot "fix up" a near-miss word the way Whisper's decoder can."""
    def __init__(self):
        from transformers import AutoProcessor, Wav2Vec2ForCTC
        self.processor = AutoProcessor.from_pretrained("facebook/mms-1b-all", revision=REVISIONS["facebook/mms-1b-all"])
        self.model = Wav2Vec2ForCTC.from_pretrained("facebook/mms-1b-all", revision=REVISIONS["facebook/mms-1b-all"]).to(DEVICE).eval()
        self.lang = None

    @torch.no_grad()
    def transcribe(self, paths, lang):
        if lang != self.lang:
            self.processor.tokenizer.set_target_lang(LANG[lang]["iso3"])
            self.model.load_adapter(LANG[lang]["iso3"], revision=REVISIONS["facebook/mms-1b-all"])
            self.lang = lang
        out = []
        for p in paths:
            inputs = self.processor(load_16k(p).numpy(), sampling_rate=16000, return_tensors="pt").to(DEVICE)
            ids = self.model(**inputs).logits.argmax(-1)[0]
            out.append(self.processor.decode(ids))
        return out


ASRS = {"whisper": WhisperASR, "indicconformer": IndicConformerASR, "mms": MMSASR}
