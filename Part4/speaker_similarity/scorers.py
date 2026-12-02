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


SCORERS = {"wavlm_sv": WavLMSVScorer, "ecapa": ECAPAScorer}
