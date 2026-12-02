"""Our pronunciation method: CTC likelihood of the intended text, with no language model.

Plain-terms idea: MMS-1b-all (a CTC model) outputs, for every 20 ms of audio, a probability for
each character. From those we compute how likely the audio is to contain exactly a given text.
A mispronounced word (फल said instead of पल) makes the intended text unlikely at that word, and
because there is no language model, nothing "repairs" the near-miss the way Whisper's decoder does.

- text_logprob(path, text, lang): mean log-probability per character of `text` (higher = closer).
- The per-clip CTC output is cached, so scoring one clip against several texts costs one pass.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio

sys.path.insert(0, str(Path(__file__).parents[1]))  # Part4/, for common/

from common.hf import REVISIONS
from common.text import normalize

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"
ISO3 = {"hindi": "hin", "tamil": "tam"}
MMS = "facebook/mms-1b-all"


class CTCScorer:
    def __init__(self):
        from transformers import AutoProcessor, Wav2Vec2ForCTC
        self.processor = AutoProcessor.from_pretrained(MMS, revision=REVISIONS[MMS])
        self.model = Wav2Vec2ForCTC.from_pretrained(MMS, revision=REVISIONS[MMS]).to(DEVICE).eval()
        self.lang = None
        self._logp = {}
        self.dropped_chars = 0

    def _set_lang(self, lang):
        if lang != self.lang:
            self.processor.tokenizer.set_target_lang(ISO3[lang])
            self.model.load_adapter(ISO3[lang], revision=REVISIONS[MMS])
            self.lang = lang
            self._logp = {}

    @torch.no_grad()
    def _log_probs(self, path):
        """Frame-by-character log-probabilities for one clip, shape (frames, vocab)."""
        if path not in self._logp:
            x, sr = sf.read(path, dtype="float32", always_2d=True)
            x = torchaudio.functional.resample(torch.from_numpy(x.mean(1)), sr, 16000).numpy()
            inputs = self.processor(x, sampling_rate=16000, return_tensors="pt").to(DEVICE)
            self._logp[path] = self.model(**inputs).logits[0].float().log_softmax(-1).cpu()
        return self._logp[path]

    def _targets(self, text):
        """Character ids of the normalised text; characters outside the vocabulary are dropped."""
        tok = self.processor.tokenizer
        ids = tok(normalize(text)).input_ids
        kept = [i for i in ids if i != tok.unk_token_id]
        self.dropped_chars += len(ids) - len(kept)
        return kept

    def text_logprob(self, path, text, lang):
        """Mean log-probability per character of `text` given the audio (CTC, all alignments)."""
        self._set_lang(lang)
        logp = self._log_probs(path)
        tgt = self._targets(text)
        loss = torch.nn.functional.ctc_loss(
            logp[:, None, :], torch.tensor([tgt]), torch.tensor([logp.shape[0]]), torch.tensor([len(tgt)]),
            blank=self.processor.tokenizer.pad_token_id, reduction="sum")
        # Infinite loss = the text cannot fit the audio at all (too many characters for its frames).
        # zero_infinity=True would turn that into a perfect score, so give it the lowest one instead.
        if not torch.isfinite(loss):
            return -50.0
        return -loss.item() / max(len(tgt), 1)


def to_score(logprob):
    """Monotone map of the mean log-probability to the 1-5 output scale (only order is measured)."""
    return 1 + 4 * float(np.exp(np.clip(logprob, -50, 0)))
