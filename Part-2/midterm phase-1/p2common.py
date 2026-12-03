"""Shared helpers for Part 2: audio loading, Whisper ASR, WavLM speaker similarity and CER.
normalize() and cer() are copied unchanged from Part4/common/text.py (main branch), so Parts 2 and 4 score text the
same way; they are copied because the part-2 branch does not carry Part4/."""
import re
import unicodedata
from pathlib import Path

import editdistance
import numpy as np
import soundfile as sf
import torch
import torchaudio

NUKTA = "\u093c"
_DROP = dict.fromkeys(map(ord, "\u200c\u200d\u0964\u0965"))  # ZWNJ, ZWJ, danda, double danda carry no sound
_PUNCT = re.compile(r"[^\w\s\u0900-\u097f\u0b80-\u0bff]|_")


def normalize(text: str) -> str:
    """NFC, punctuation removed, nukta dropped, lowercase Latin, single spaces."""
    text = unicodedata.normalize("NFD", text).replace(NUKTA, "")
    text = unicodedata.normalize("NFC", text).translate(_DROP).lower()
    return " ".join(_PUNCT.sub(" ", text).split())


def cer(hyp: str, ref: str) -> float:
    """Character error rate on normalised text, spaces included."""
    hyp, ref = normalize(hyp), normalize(ref)
    return editdistance.eval(hyp, ref) / max(len(ref), 1)


DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"
LANGS = ("hi", "ta", "en")
LANG_NAME = {"hi": "hindi", "ta": "tamil", "en": "english"}
# Speaker -> enrollment language, fixed by our recordings (Hindi, Tamil, English enrollment).
ENROLL_LANG = {"A": "hi", "B": "ta", "C": "en"}


def load_16k(path):
    wav, sr = sf.read(str(path), dtype="float32", always_2d=True)
    wav = torch.from_numpy(wav.mean(1))
    return torchaudio.functional.resample(wav, sr, 16000) if sr != 16000 else wav


# Pinned revisions (the same ones frozen in the Part 4 block of freeze.txt)
WHISPER_REV = "06f233fe06e710322aca913c1bc4249a0d71fce1"  # openai/whisper-large-v3
WAVLM_REV = "feb593a6c23c1cc3d9510425c29b0a14d2b07b1e"  # microsoft/wavlm-base-plus-sv


class Whisper:
    """openai/whisper-large-v3, the organizers' intelligibility model (Rime.pdf, Part 2 table).
    Language is forced to the target language, as an evaluator that knows the target would do."""
    def __init__(self, batch_size=8):
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        self.proc = WhisperProcessor.from_pretrained("openai/whisper-large-v3", revision=WHISPER_REV)
        self.model = WhisperForConditionalGeneration.from_pretrained(
            "openai/whisper-large-v3", revision=WHISPER_REV, dtype=torch.float16).to(DEVICE).eval()
        self.bs = batch_size

    @torch.no_grad()
    def __call__(self, paths, lang):
        out = []
        for i in range(0, len(paths), self.bs):
            wavs = [load_16k(p).numpy() for p in paths[i:i + self.bs]]
            feats = self.proc(wavs, sampling_rate=16000, return_tensors="pt").input_features
            ids = self.model.generate(feats.to(DEVICE, torch.float16), language=lang, task="transcribe")
            out += [t.strip() for t in self.proc.batch_decode(ids, skip_special_tokens=True)]
        return out


class WavLMSV:
    """microsoft/wavlm-base-plus-sv x-vector cosine, the organizers' speaker-similarity model."""
    def __init__(self):
        from transformers import AutoFeatureExtractor, WavLMForXVector
        self.fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv", revision=WAVLM_REV)
        self.model = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv", revision=WAVLM_REV).to(DEVICE).eval()

    @torch.no_grad()
    def embed(self, path):
        x = self.fe(load_16k(path).numpy(), sampling_rate=16000, return_tensors="pt", padding=True)
        e = self.model(**{k: v.to(DEVICE) for k, v in x.items()}).embeddings[0]
        return torch.nn.functional.normalize(e, dim=-1).cpu()

    def cos(self, a, b):
        return float((a * b).sum())


def write_wav(path, wav, sr):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(path), np.asarray(wav, dtype=np.float32), sr, subtype="PCM_16")
