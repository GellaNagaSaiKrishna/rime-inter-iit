"""Naturalness scorers. Each maps a list of wav paths -> np.ndarray of scores.
To add a model: write a class with .score(paths) and register it in SCORERS."""
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torchaudio

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"


class UTMOSv2Scorer:
    def __init__(self):
        import utmosv2
        self.model = utmosv2.create_model(pretrained=True, device=DEVICE)

    def score(self, paths):
        # Batch-predict per folder (one folder per system), then map back to the requested order
        by_dir, out = defaultdict(list), {}
        for p in paths:
            by_dir[str(Path(p).parent)].append(p)
        for d in by_dir:
            for r in self.model.predict(input_dir=d, device=DEVICE, verbose=False):
                out[str(Path(r["file_path"]).resolve())] = r["predicted_mos"]
        return np.array([out[str(Path(p).resolve())] for p in paths])


class UTMOSScorer:
    """UTMOS22 strong learner (VoiceMOS 2022) via SpeechMOS torch.hub wrapper."""
    def __init__(self):
        self.model = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True).to(DEVICE).eval()

    @torch.no_grad()
    def score(self, paths):
        scores = []
        for p in paths:
            wav, sr = torchaudio.load(p)
            wav = torchaudio.functional.resample(wav.mean(0, keepdim=True), sr, 16000)
            scores.append(self.model(wav.to(DEVICE), 16000).item())
        return np.array(scores)


class IndicMOSScorer:
    """IndicMOS (Interspeech 2024, huggingface.co/SYSPIN/IndicMOS): IndicWav2Vec base + linear head,
    trained on Indian TTS-challenge ratings (hi, te, mr, kn, bn, en, chhattisgarhi; not Tamil).
    Uses the base checkpoint (no lang-id / CER inputs) so it applies to any language."""
    def __init__(self):
        from huggingface_hub import hf_hub_download
        torchaudio.set_audio_backend = lambda *a, **k: None  # removed in torchaudio>=2.9, still called by s3prl
        from s3prl.upstream.wav2vec2.hubconf import wav2vec2_custom
        get = lambda f: hf_hub_download("SYSPIN/IndicMOS", f)
        self.ssl = wav2vec2_custom(ckpt=get("indicw2v_base_pretrained.pt")).to(DEVICE).eval()
        head = torch.load(get("joint_indicw2v_base.pt"), map_location=DEVICE)
        self.w, self.b = head["linear.weight"], head["linear.bias"]

    @torch.no_grad()
    def score(self, paths):
        scores = []
        for p in paths:
            wav, sr = torchaudio.load(p)
            wav = torchaudio.functional.resample(wav.mean(0), sr, 16000).to(DEVICE)
            # Mean-pool last layer, as in the official batch inference (its single-file path sums instead)
            feats = self.ssl([wav])["hidden_states"][-1].mean(1)
            scores.append((feats @ self.w.T + self.b).item())
        return np.array(scores)


SCORERS = {"utmosv2": UTMOSv2Scorer, "utmos": UTMOSScorer, "indicmos": IndicMOSScorer}
