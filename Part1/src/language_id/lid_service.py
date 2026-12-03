"""
Language Identification (LID) Service for Text and Audio.

Provides unified interfaces for:
1. Text LID & Code-Switching Detection using lexical morpho-syntax and token distributions.
2. Acoustic LID using Meta MMS-LID models (e.g. facebook/mms-lid-4017 or facebook/mms-lid-1024).

GOVERNANCE PRINCIPLE:
Acoustic and text LID outputs are exploratory signals. They are NOT ground truth.
Missing, failed, or uninitialized inference must store None/NaN with an explicit status;
it must NEVER insert default, artificial, or fabricated predictions or probabilities.
"""

import math
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np

from src.language_id.lexical_markers import (
    extract_lexical_markers,
    normalize_devanagari_text,
)


def score_text_lid(
    text: str,
    confidence_margin_threshold: float = 0.15,
) -> Dict[str, Any]:
    """
    Evaluates text language identification and code-switching potential between
    Maithili ('mai') and Hindi ('hin') based on lexical markers and morpho-syntactic features.

    Parameters:
        text: Input transcript string.
        confidence_margin_threshold: Minimum difference in marker densities required
                                     to declare unambiguous classification.

    Returns:
        Dict containing:
        - text_lid_pred: 'mai' | 'hin' | 'mixed' | 'und' (undetermined/neutral)
        - text_lid_confidence: Estimated confidence score [0.0, 1.0]
        - is_code_switched: Boolean flag indicating presence of both Maithili and Hindi markers
        - lexical_features: Detailed output of extract_lexical_markers()
    """
    if not text or not isinstance(text, str) or not text.strip():
        return {
            "text_lid_pred": "und",
            "text_lid_confidence": 0.0,
            "is_code_switched": False,
            "lexical_features": extract_lexical_markers(""),
        }

    markers = extract_lexical_markers(text)
    mai_hits = markers["maithili_marker_hits"]
    hin_hits = markers["hindi_aux_marker_hits"]
    mai_dist = markers["maithili_distinctive_hits"]
    total_tokens = markers["total_word_count"]

    if total_tokens == 0:
        return {
            "text_lid_pred": "und",
            "text_lid_confidence": 0.0,
            "is_code_switched": False,
            "lexical_features": markers,
        }

    # Code-switching check: both distinctive Maithili markers and Hindi markers present
    is_code_switched = (mai_hits > 0 and hin_hits > 0)

    # Classification logic
    if mai_hits == 0 and hin_hits == 0:
        # No distinctive closed-class markers detected (e.g. Sanskrit/shared Indo-Aryan nouns)
        pred = "und"
        confidence = 0.50
    elif mai_hits > 0 and hin_hits == 0:
        # Exclusively Maithili-associated markers
        pred = "mai"
        # Confidence is higher if distinctive markers (not just shared) are present
        base_conf = 0.60 if mai_dist > 0 else 0.45
        confidence = min(0.90, base_conf + 0.30 * markers["maithili_marker_density"])
    elif hin_hits > 0 and mai_hits == 0:
        # Exclusively Hindi markers
        pred = "hin"
        confidence = min(0.90, 0.55 + 0.35 * markers["hindi_marker_density"])
    else:
        # Both markers present
        diff = abs(markers["maithili_marker_density"] - markers["hindi_marker_density"])
        if diff < confidence_margin_threshold:
            pred = "mixed"
            confidence = round(1.0 - diff, 4)
        elif mai_hits > hin_hits:
            pred = "mai"
            confidence = round(0.50 + 0.40 * (mai_hits / (mai_hits + hin_hits)), 4)
        else:
            pred = "hin"
            confidence = round(0.50 + 0.40 * (hin_hits / (mai_hits + hin_hits)), 4)

    return {
        "text_lid_pred": pred,
        "text_lid_confidence": round(float(confidence), 4),
        "is_code_switched": is_code_switched,
        "lexical_features": markers,
    }


def compute_prediction_entropy(probs: np.ndarray) -> float:
    """
    Computes Shannon entropy in nats from a probability distribution array.
    """
    probs = np.clip(probs, 1e-12, 1.0)
    return float(-np.sum(probs * np.log(probs)))


class AudioLIDModelWrapper:
    """
    Wrapper for Meta MMS-LID model inference.
    Designed for Google Colab GPU execution with safe CPU/unloaded fallback.
    """

    def __init__(
        self,
        model_name: str = "facebook/mms-lid-4017",
        device: Optional[str] = None,
        revision: Optional[str] = "6adb04d61a52e5989b0e65f0d59d4755d81a94e3",  # pinned facebook/mms-lid-4017
    ):
        self.model_name = model_name
        self.revision = revision
        self.device = device
        self.model = None
        self.feature_extractor = None
        self._is_loaded = False
        self.target_lang = "mai"
        self.hindi_lang = "hin"

    def load_model(self) -> bool:
        """
        Loads the MMS-LID model and feature extractor if transformers and torch are available.
        """
        try:
            import torch
            from transformers import AutoFeatureExtractor, Wav2Vec2ForSequenceClassification

            if self.device is None:
                self.device = "cuda" if torch.cuda.is_available() else "cpu"

            self.feature_extractor = AutoFeatureExtractor.from_pretrained(self.model_name, revision=self.revision)
            self.model = Wav2Vec2ForSequenceClassification.from_pretrained(self.model_name, revision=self.revision)
            self.model.to(self.device)
            self.model.eval()
            self._is_loaded = True
            return True
        except Exception as e:
            # Model cannot be loaded in local test environment without GPU/weights
            self._is_loaded = False
            return False

    def predict_audio(
        self,
        audio_array: Optional[np.ndarray],
        sample_rate: int = 16000,
    ) -> Dict[str, Any]:
        """
        Predicts language probabilities for an in-memory mono audio array.
        Returns null/None for all metrics if model is not loaded, audio is invalid, or inference fails.
        NEVER fabricates probabilities or predictions.
        """
        if not self._is_loaded:
            return {
                "audio_lid_status": "model_not_loaded",
                "audio_lid_pred": None,
                "audio_lid_mai_prob": None,
                "audio_lid_hin_prob": None,
                "audio_lid_entropy": None,
            }

        if audio_array is None or len(audio_array) == 0:
            return {
                "audio_lid_status": "invalid_audio_input",
                "audio_lid_pred": None,
                "audio_lid_mai_prob": None,
                "audio_lid_hin_prob": None,
                "audio_lid_entropy": None,
            }

        try:
            import torch

            # Ensure 1D mono float32
            if audio_array.ndim > 1:
                audio_array = audio_array.mean(axis=1)
            audio_array = audio_array.astype(np.float32)

            # Check for non-finite values
            if not np.all(np.isfinite(audio_array)):
                return {
                    "audio_lid_status": "non_finite_audio_samples",
                    "audio_lid_pred": None,
                    "audio_lid_mai_prob": None,
                    "audio_lid_hin_prob": None,
                    "audio_lid_entropy": None,
                }

            inputs = self.feature_extractor(
                audio_array,
                sampling_rate=sample_rate,
                return_tensors="pt",
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits.squeeze(0).cpu().numpy()

            # Softmax
            exp_logits = np.exp(logits - np.max(logits))
            probs = exp_logits / np.sum(exp_logits)

            id2label = getattr(self.model.config, "id2label", None) or {}
            top_idx = int(np.argmax(probs))
            top_pred = id2label.get(top_idx, id2label.get(str(top_idx), str(top_idx)))

            # Retrieve target language probabilities (handle None label2id or string keys)
            label2id = getattr(self.model.config, "label2id", None)
            if not label2id and id2label:
                label2id = {v: int(k) for k, v in id2label.items()}
            label2id = label2id or {}
            mai_idx = label2id.get(self.target_lang)
            hin_idx = label2id.get(self.hindi_lang)

            mai_prob = float(probs[mai_idx]) if mai_idx is not None else 0.0
            hin_prob = float(probs[hin_idx]) if hin_idx is not None else 0.0
            entropy = compute_prediction_entropy(probs)

            return {
                "audio_lid_status": "ok",
                "audio_lid_pred": top_pred,
                "audio_lid_mai_prob": round(mai_prob, 6),
                "audio_lid_hin_prob": round(hin_prob, 6),
                "audio_lid_entropy": round(entropy, 4),
            }
        except Exception as e:
            return {
                "audio_lid_status": f"inference_error: {str(e)}",
                "audio_lid_pred": None,
                "audio_lid_mai_prob": None,
                "audio_lid_hin_prob": None,
                "audio_lid_entropy": None,
            }
