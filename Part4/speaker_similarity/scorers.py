"""Speaker-similarity scorers: cosine similarity between speaker embeddings of clip and reference.
To add a model: subclass EmbeddingScorer, implement _embed(wav_16k), register it in SCORERS."""
import numpy as np
import torch
import torch.nn.functional as F
import torchaudio

from common.hf import REVISIONS

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"


def load_16k(path):
    # soundfile instead of torchaudio.load (torchcodec's CUDA build does not match this environment)
    import soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    return torchaudio.functional.resample(torch.from_numpy(x.mean(1)), sr, 16000)


class EmbeddingScorer:
    def __init__(self):
        self.cache = {}  # path -> embedding; references are reused across many trials

    def embed(self, path):
        if path not in self.cache:
            with torch.no_grad():
                self.cache[path] = F.normalize(self._embed(load_16k(path).to(DEVICE)).flatten(), dim=0).cpu()
        return self.cache[path]

    def score(self, clips, refs):
        return np.array([float(self.embed(c) @ self.embed(r)) for c, r in zip(clips, refs)])


class WavLMSVScorer(EmbeddingScorer):
    """microsoft/wavlm-base-plus-sv: the model the organizers use for Part 2 speaker similarity."""
    def __init__(self):
        super().__init__()
        from transformers import AutoFeatureExtractor, WavLMForXVector
        self.fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv",
                                                        revision=REVISIONS["microsoft/wavlm-base-plus-sv"])
        self.model = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv",
                                                     revision=REVISIONS["microsoft/wavlm-base-plus-sv"]).to(DEVICE).eval()

    def _embed(self, wav):
        inputs = self.fe(wav.cpu().numpy(), sampling_rate=16000, return_tensors="pt").to(DEVICE)
        return self.model(**inputs).embeddings


class ECAPAScorer(EmbeddingScorer):
    """speechbrain/spkrec-ecapa-voxceleb: VoiceMOS 2026 Track 3 zero-shot baseline (B03-1)."""
    def __init__(self):
        super().__init__()
        from speechbrain.inference.speaker import EncoderClassifier
        from huggingface_hub import snapshot_download
        # speechbrain 1.1 has no revision argument: fetch the pinned snapshot and load it from disk
        repo = "speechbrain/spkrec-ecapa-voxceleb"
        src = snapshot_download(repo, revision=REVISIONS[repo])
        self.model = EncoderClassifier.from_hparams(source=src, savedir=src, run_opts={"device": DEVICE})

    def _embed(self, wav):
        return self.model.encode_batch(wav[None])


class ComboScorer(EmbeddingScorer):
    """ECAPA + WavLM-SV. embed() joins the two unit embeddings (scaled by 1/sqrt 2), so the cosine is the
    average of the two models' cosines and cohort normalisation works unchanged. With zscore=True,
    score() instead standardises each model's scores over the clips being scored and averages them,
    so both models get equal weight although WavLM-SV's cosines span a much narrower range. That uses
    only the inputs being scored, never any answer."""
    def __init__(self, zscore=False):
        super().__init__()
        self.parts = [ECAPAScorer(), WavLMSVScorer()]
        self.zscore = zscore

    def embed(self, path):
        if path not in self.cache:
            self.cache[path] = torch.cat([m.embed(path) for m in self.parts]) / np.sqrt(2)
        return self.cache[path]

    def score(self, clips, refs):
        if not self.zscore:
            return super().score(clips, refs)
        clips, refs = list(clips), list(refs)
        z = []
        for m in self.parts:
            s = m.score(clips, refs)
            z.append((s - s.mean()) / (s.std() + 1e-9))
        return np.mean(z, axis=0)


SCORERS = {"wavlm_sv": WavLMSVScorer, "ecapa": ECAPAScorer, "ecapa_wavlm": ComboScorer,
           "ecapa_wavlm_z": lambda: ComboScorer(zscore=True)}
