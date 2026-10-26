"""Pronunciation scorers: ASR proxy, score = 1 + 4 * max(0, 1 - CER(transcript, text)) on the 1-5 scale.
To add a model: write a class with .transcribe(paths, lang) and .score(transcripts, texts), register it in SCORERS."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1]))  # Part4/, for common/

from common.asr import ASRS
from common.text import cer


class ASRCERScorer:
    def __init__(self, asr):
        self.asr = ASRS[asr]()

    def transcribe(self, paths, lang):
        return self.asr.transcribe(list(paths), lang)

    @staticmethod
    def score(transcripts, texts):
        return np.array([1 + 4 * max(0.0, 1 - cer(h, t)) for h, t in zip(transcripts, texts)])


SCORERS = {"whisper_cer": lambda: ASRCERScorer("whisper"),
           "indicconformer_cer": lambda: ASRCERScorer("indicconformer"),
           "mms_cer": lambda: ASRCERScorer("mms")}
