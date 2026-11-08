"""Naturalness scorers. Each maps a list of wav paths -> np.ndarray of scores.
To add a model: write a class with .score(paths) and register it in SCORERS."""
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torchaudio

from volume import load_audio, normalize_loudness

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# Exact Hugging Face commits, so a later update to these repos can't change our scores
UTMOSV2_REVISION = "506474f2b33dc77c234d668cc419be1861899cad"
INDICMOS_REVISION = "8270effb5cb59b0fde53d5458df5948b13f406d9"


class UTMOSv2Scorer:
    """UTMOSv2 (VoiceMOS Challenge 2024), run through the official utmosv2 package.

    Predicts a naturalness score (MOS) from audio alone, using the paper's setup:
    the average of 5 random crops of each clip, over all 5 trained models (folds).
    """
    NUM_FOLDS = 5
    NUM_CROPS = 5

    # Added to the cache filename so these scores never mix with single-fold ones
    cache_tag = "_5fold_5crop"

    def __init__(self):
        # Imported here so the other scorers still work if this package is missing
        import utmosv2
        from huggingface_hub import hf_hub_download

        # All folds share one design but were trained on different parts of the data
        self.models = []
        for fold in range(self.NUM_FOLDS):
            # The package's own download always takes the latest weights and has no revision
            # option, so fetch the pinned file ourselves (it lands in the Hugging Face cache)
            checkpoint = hf_hub_download("sarulab-speech/UTMOSv2", f"fold{fold}_s42_best_model.pth",
                                         revision=UTMOSV2_REVISION)
            self.models.append(utmosv2.create_model(pretrained=True, fold=fold, checkpoint_path=checkpoint,
                                                    device=DEVICE))

    def score(self, paths):
        # The random crops use NumPy, so the same list of clips gets the same crops
        np.random.seed(42)

        # predict() takes one folder at a time (one folder per system), so group by folder
        by_dir = defaultdict(list)
        for p in paths:
            by_dir[str(Path(p).parent)].append(Path(p).name)

        scores_by_file = {}
        for folder, filenames in by_dir.items():
            for model in self.models:
                # predict() itself resamples to 16 kHz and switches the model to eval mode
                results = model.predict(
                    input_dir=folder,
                    val_list=filenames,  # score only the requested clips, not the whole folder
                    num_repetitions=self.NUM_CROPS,  # returns the average over the crops
                    remove_silent_section=False,  # the paper did not use this step
                    device=DEVICE,
                    verbose=False,
                )

                for result in results:
                    # Use the clip's own path, not .resolve(): Hugging Face links identical
                    # audio files to one shared file, which would add their scores together
                    clip = result["file_path"]

                    # Each model adds its share, so the total is the average over folds
                    scores_by_file[clip] = scores_by_file.get(clip, 0.0) + result["predicted_mos"] / self.NUM_FOLDS

        # Put the scores back in the same order as `paths`.
        # A plain dict raises KeyError here if a clip was somehow not scored.
        scores = []
        for p in paths:
            scores.append(scores_by_file[Path(p).as_posix()])
        return np.array(scores)


class UTMOSScorer:
    """UTMOS22 strong learner (VoiceMOS 2022) via SpeechMOS torch.hub wrapper.

    Predicts a naturalness score from audio alone, roughly on the 1-5 opinion scale.
    The output is not clipped, so values just outside 1-5 are possible.
    """
    def __init__(self, normalize_db=None):
        # Downloads the wrapper's code at the fixed tag v1.2.0 and its pretrained weights.
        # eval() switches off training-only behaviour, so the same audio gets the same score.
        self.model = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True).to(DEVICE).eval()

        # Speech loudness (dB) to normalize every clip to; None leaves the audio unchanged
        self.normalize_db = normalize_db

    @torch.no_grad()  # We only predict, so skip the bookkeeping that training needs
    def score(self, paths):
        scores = []
        for p in paths:
            # wav has shape (channels, samples); sr is the file's samples per second
            wav, sr = load_audio(p)

            # Average the channels into one, then convert to the 16 kHz the model was trained on
            wav = torchaudio.functional.resample(wav.mean(0, keepdim=True), sr, 16000)

            if self.normalize_db is not None:
                wav = normalize_loudness(wav, self.normalize_db)

            # The model takes (batch, samples) and returns one score per clip.
            # .item() turns that single-value tensor into a plain Python number.
            scores.append(self.model(wav.to(DEVICE), 16000).item())
        return np.array(scores)


class IndicMOSScorer:
    """IndicMOS (Interspeech 2024, huggingface.co/SYSPIN/IndicMOS): IndicWav2Vec base + linear head,
    trained on Indian TTS-challenge ratings (hi, te, mr, kn, bn, en, chhattisgarhi; not Tamil).
    Uses the base checkpoint (no lang-id / CER inputs) so it applies to any language."""
    def __init__(self):
        from huggingface_hub import hf_hub_download

        # s3prl still calls this function, but torchaudio>=2.9 removed it, so give it a do-nothing stand-in
        torchaudio.set_audio_backend = lambda *a, **k: None
        from s3prl.upstream.wav2vec2.hubconf import wav2vec2_custom

        # Fetches a file from the authors' Hugging Face repo, at our pinned commit
        get = lambda f: hf_hub_download("SYSPIN/IndicMOS", f, revision=INDICMOS_REVISION)

        # Part 1, the listener's "ear": IndicWav2Vec turns audio into 768 numbers per 20 ms of sound.
        # It was trained on Indian speech in general and was kept frozen during MOS training.
        self.ssl = wav2vec2_custom(ckpt=get("indicw2v_base_pretrained.pt")).to(DEVICE).eval()

        # Part 2, the only part trained on human ratings: a score = (768 weights) * features + bias
        head = torch.load(get("joint_indicw2v_base.pt"), map_location=DEVICE)
        self.w, self.b = head["linear.weight"], head["linear.bias"]

    @torch.no_grad()  # We only predict, so skip the bookkeeping that training needs
    def score(self, paths):
        scores = []
        for p in paths:
            # wav has shape (channels, samples); sr is the file's samples per second
            wav, sr = load_audio(p)

            # The model expects one channel at 16 kHz. The official script does not convert,
            # it assumes the files are already like this, and MANGO's are 22 kHz stereo.
            wav = torchaudio.functional.resample(wav.mean(0), sr, 16000).to(DEVICE)

            # Run the "ear" and keep its last layer: shape (1, frames, 768)
            frame_features = self.ssl([wav])["hidden_states"][-1]

            # Average over time into one description of the clip: shape (1, 768).
            # The weights were trained on this average. The official single-file path
            # uses a sum instead, but that path is disabled in their script.
            clip_features = frame_features.mean(1)

            # Apply the linear head to get one score
            scores.append((clip_features @ self.w.T + self.b).item())
        return np.array(scores)


SCORERS = {"utmosv2": UTMOSv2Scorer, "utmos": UTMOSScorer, "indicmos": IndicMOSScorer}
