"""
ASR Cross-Check and CTC Posterior Statistics Service.

Provides:
1. Devanagari text normalization and Character Error Rate (CER) computation.
2. Word Error Rate (WER) computation.
3. Model abstraction for Meta MMS-1B-All CTC inference with 'mai' (Maithili) adapter.
4. Exploratory frame-level CTC maximum posterior mean extraction (ctc_frame_max_posterior_mean).

IMPORTANT METHODOLOGICAL GOVERNANCE & LIMITATIONS:
- `ctc_frame_max_posterior_mean` computes the unconditioned average of the maximum
  softmax probability across all acoustic frames:
      (1 / T) * sum_{t=1}^T max_c P(c | x_t)
- CRITICAL LIMITATION: This metric is NOT genuine reference-conditioned forced alignment!
  CTC models routinely emit the blank token (epsilon) with probability > 0.99 during
  silence, pauses, and unvoiced segments, which can inflate this metric even when the
  underlying speech or transcript has serious discrepancies.
- It does NOT verify whether acoustic frames match the phonetic content of the reference
  transcript. Genuine forced alignment (such as Viterbi alignment along the reference-constrained
  trellis or `ctc-segmentation`) is distinct and marked as future work.
- Missing, unloaded, or failed inference stores None/NaN with an explicit status;
  it NEVER copies the reference transcript or fabricates CER, WER, or CTC values.
"""

import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple
import numpy as np


def normalize_for_cer(text: Optional[str]) -> str:
    """
    Normalizes Devanagari text for Character Error Rate (CER) evaluation:
    - Unicode NFC normalization.
    - Strips danda (।), double danda (॥), Latin punctuation, and brackets.
    - Strips zero-width joiners/non-joiners.
    - Collapses internal whitespace and strips outer whitespace.
    """
    if not text or not isinstance(text, str):
        return ""
    # NFC
    text = unicodedata.normalize("NFC", text)
    # Remove ZWJ / ZWNJ
    text = text.replace("\u200c", "").replace("\u200d", "")
    # Remove punctuation, dandas, symbols
    text = re.sub(r"[\u0964\u0965।,!?;:\"\'\(\)\[\]\{\}\-\–\—\.]", " ", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compute_levenshtein_distance(seq1: List[Any], seq2: List[Any]) -> Tuple[int, int, int, int]:
    """
    Computes exact Levenshtein edit distance between two sequences (characters or words).
    Returns (total_distance, substitutions, deletions, insertions).
    """
    n, m = len(seq1), len(seq2)
    dp = [[0] * (m + 1) for _ in range(n + 1)]

    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if seq1[i - 1] == seq2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j - 1],  # substitution
                    dp[i - 1][j],      # deletion
                    dp[i][j - 1],      # insertion
                )

    total_dist = dp[n][m]

    # Backtrace to count substitutions, deletions, insertions
    i, j = n, m
    subs = 0
    dels = 0
    ins = 0

    while i > 0 or j > 0:
        if i > 0 and j > 0 and seq1[i - 1] == seq2[j - 1]:
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            subs += 1
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            dels += 1
            i -= 1
        elif j > 0 and dp[i][j] == dp[i][j - 1] + 1:
            ins += 1
            j -= 1
        else:
            if i > 0:
                dels += 1
                i -= 1
            elif j > 0:
                ins += 1
                j -= 1

    return total_dist, subs, dels, ins


def compute_cer(
    reference: Optional[str],
    hypothesis: Optional[str],
    normalize: bool = True,
) -> Dict[str, Any]:
    """
    Computes Character Error Rate (CER) between reference transcript and ASR hypothesis.
    """
    if reference is None or hypothesis is None:
        return {
            "cer": None,
            "edit_distance": None,
            "ref_length": 0 if reference is None else len(reference),
            "hyp_length": 0 if hypothesis is None else len(hypothesis),
            "substitutions": None,
            "deletions": None,
            "insertions": None,
            "status": "missing_input",
        }

    if normalize:
        ref_clean = normalize_for_cer(reference)
        hyp_clean = normalize_for_cer(hypothesis)
    else:
        ref_clean = reference
        hyp_clean = hypothesis

    ref_chars = list(ref_clean.replace(" ", ""))
    hyp_chars = list(hyp_clean.replace(" ", ""))

    ref_len = len(ref_chars)
    hyp_len = len(hyp_chars)

    if ref_len == 0:
        dist = hyp_len
        subs, dels, ins = 0, 0, hyp_len
        cer = 1.0 if hyp_len > 0 else 0.0
    else:
        dist, subs, dels, ins = compute_levenshtein_distance(ref_chars, hyp_chars)
        cer = float(dist) / float(ref_len)

    return {
        "cer": round(cer, 4),
        "edit_distance": dist,
        "ref_length": ref_len,
        "hyp_length": hyp_len,
        "substitutions": subs,
        "deletions": dels,
        "insertions": ins,
        "status": "ok",
    }


def compute_wer(
    reference: Optional[str],
    hypothesis: Optional[str],
    normalize: bool = True,
) -> Dict[str, Any]:
    """
    Computes Word Error Rate (WER) between reference transcript and ASR hypothesis.
    """
    if reference is None or hypothesis is None:
        return {
            "wer": None,
            "word_edit_distance": None,
            "ref_word_count": 0,
            "hyp_word_count": 0,
            "substitutions": None,
            "deletions": None,
            "insertions": None,
            "status": "missing_input",
        }

    if normalize:
        ref_clean = normalize_for_cer(reference)
        hyp_clean = normalize_for_cer(hypothesis)
    else:
        ref_clean = reference
        hyp_clean = hypothesis

    ref_words = ref_clean.split()
    hyp_words = hyp_clean.split()

    ref_len = len(ref_words)
    hyp_len = len(hyp_words)

    if ref_len == 0:
        dist = hyp_len
        wer = 1.0 if hyp_len > 0 else 0.0
        subs, dels, ins = 0, 0, hyp_len
    else:
        dist, subs, dels, ins = compute_levenshtein_distance(ref_words, hyp_words)
        wer = float(dist) / float(ref_len)

    return {
        "wer": round(wer, 4),
        "word_edit_distance": dist,
        "ref_word_count": ref_len,
        "hyp_word_count": hyp_len,
        "substitutions": subs,
        "deletions": dels,
        "insertions": ins,
        "status": "ok",
    }


class MMSMaithiliASRWrapper:
    """
    Wrapper for Meta MMS-1B-All CTC ASR model with Maithili adapter ('mai').
    Designed for Colab GPU execution with safe unloaded/CPU fallback.
    """

    def __init__(
        self,
        model_name: str = "facebook/mms-1b-all",
        target_lang: str = "mai",
        device: Optional[str] = None,
        revision: Optional[str] = "3d33597edbdaaba14a8e858e2c8caa76e3cec0cd",  # pinned facebook/mms-1b-all
    ):
        self.model_name = model_name
        self.revision = revision
        self.target_lang = target_lang
        self.device = device
        self.processor = None
        self.model = None
        self._is_loaded = False

    def load_model(self) -> bool:
        """
        Loads MMS-1B-All with target language adapter.
        """
        try:
            import torch
            from transformers import AutoProcessor, Wav2Vec2ForCTC

            if self.device is None:
                self.device = "cuda" if torch.cuda.is_available() else "cpu"

            self.processor = AutoProcessor.from_pretrained(
                self.model_name,
                target_lang=self.target_lang,
                revision=self.revision,
            )
            self.model = Wav2Vec2ForCTC.from_pretrained(
                self.model_name,
                target_lang=self.target_lang,
                revision=self.revision,
                ignore_mismatched_sizes=True,
            )
            self.model.to(self.device)
            self.model.eval()
            self._is_loaded = True
            return True
        except Exception as e:
            self._is_loaded = False
            return False

    def transcribe_audio(
        self,
        audio_array: Optional[np.ndarray],
        sample_rate: int = 16000,
    ) -> Dict[str, Any]:
        """
        Transcribes audio array and calculates the exploratory CTC maximum posterior mean.
        Returns null/None if model is not loaded, audio is invalid, or inference fails.
        NEVER fabricates hypotheses, CER, or CTC metrics.
        """
        if not self._is_loaded:
            return {
                "asr_status": "model_not_loaded",
                "hypothesis": None,
                "ctc_frame_max_posterior_mean": None,
            }

        if audio_array is None or len(audio_array) == 0:
            return {
                "asr_status": "invalid_audio_input",
                "hypothesis": None,
                "ctc_frame_max_posterior_mean": None,
            }

        try:
            import torch

            if audio_array.ndim > 1:
                audio_array = audio_array.mean(axis=1)
            audio_array = audio_array.astype(np.float32)

            if not np.all(np.isfinite(audio_array)):
                return {
                    "asr_status": "non_finite_audio_samples",
                    "hypothesis": None,
                    "ctc_frame_max_posterior_mean": None,
                }

            inputs = self.processor(
                audio_array,
                sampling_rate=sample_rate,
                return_tensors="pt",
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                logits = self.model(**inputs).logits

            # Predicted token IDs
            pred_ids = torch.argmax(logits, dim=-1)
            transcription = self.processor.batch_decode(pred_ids)[0]

            # Calculate exploratory CTC maximum posterior mean across frames
            # Note: NOT genuine reference forced alignment (heavily blank-token influenced)
            probs = torch.softmax(logits, dim=-1)
            max_probs, _ = torch.max(probs, dim=-1)
            mean_max_posterior = float(max_probs.mean().cpu().numpy())

            return {
                "asr_status": "ok",
                "hypothesis": transcription,
                "ctc_frame_max_posterior_mean": round(mean_max_posterior, 4),
            }
        except Exception as e:
            return {
                "asr_status": f"inference_error: {str(e)}",
                "hypothesis": None,
                "ctc_frame_max_posterior_mean": None,
            }
