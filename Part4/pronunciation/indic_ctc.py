"""CTC scoring of a given text with AI4Bharat IndicConformer (ai4bharat/indic-conformer-600m-multilingual, MIT).

Same idea as ctc_gop.CTCScorer (MMS): the log-probability of a text given the audio, summed over
all CTC alignments, so two candidate texts can be compared without transcribing. IndicConformer
was trained on Indian speech only (IndicVoices and others), so it may hear Indian contrasts
(Tamil zha, rr/r, nn/n) that MMS, trained on 1,000+ languages, blurs.

Its vocabulary is 256 word pieces per language (SentencePiece, '▁' marks a word start) and the
tokenizer model is not published, so a text is split into the fewest pieces from that list
(dynamic programming over each word). Both candidate texts are split the same way, and they are
compared by total log-likelihood, since their piece counts can differ.

The repo's own from_pretrained ignores `revision`, so the code and weights are loaded from the
pinned snapshot folder directly (common.hf.REVISIONS). The repo is gated: downloading needs a
Hugging Face account that accepted its terms (HF_TOKEN); a cached snapshot needs nothing.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parents[1]))
from common.asr import load_16k
from common.hf import REVISIONS
from common.text import normalize

REPO = "ai4bharat/indic-conformer-600m-multilingual"
ISO1 = {"hindi": "hi", "tamil": "ta"}
BLANK = 256  # index of the blank within each language's 257-entry slice


def snapshot():
    from huggingface_hub import snapshot_download
    return Path(snapshot_download(REPO, revision=REVISIONS[REPO], token=os.environ.get("HF_TOKEN")))


class IndicCTCScorer:
    def __init__(self):
        snap = snapshot()
        spec = importlib.util.spec_from_file_location("indic_model_onnx", snap / "model_onnx.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cfg = json.loads((snap / "config.json").read_text())
        cfg.pop("auto_map", None)
        self.model = mod.IndicASRModel(mod.IndicASRConfig(ts_folder=str(snap), FRAME_DURATION_MS=0.08, **cfg))
        self.cache = {}
        self.pieces = {}

    @torch.no_grad()
    def _log_probs(self, path, lang):
        key = (path, lang)
        if key not in self.cache:
            m, code = self.model, ISO1[lang]
            enc, _ = m.encode(load_16k(path)[None])
            logits = m.models["ctc_decoder"].run(["logprobs"], {"encoder_output": enc})[0]
            self.cache[key] = torch.from_numpy(logits[0][:, m.language_masks[code]]).log_softmax(-1)  # (T, 257)
        return self.cache[key]

    def _vocab(self, lang):
        if lang not in self.pieces:
            voc = self.model.vocab[ISO1[lang]]
            self.pieces[lang] = {t: i for i, t in enumerate(voc) if i != BLANK and t != "<unk>"}
        return self.pieces[lang]

    def targets(self, text, lang):
        """Fewest-pieces split of each word ('▁' + word); characters with no piece are skipped."""
        voc = self._vocab(lang)
        longest = max(map(len, voc))
        ids = []
        for word in normalize(text).split():
            s = "▁" + word
            best = [(0, [])] + [(None, None)] * len(s)  # best[i] = (n pieces, ids) covering s[:i]
            for i in range(1, len(s) + 1):
                for j in range(max(0, i - longest), i):
                    piece = s[j:i]
                    if best[j][0] is not None and piece in voc:
                        cand = (best[j][0] + 1, best[j][1] + [voc[piece]])
                        if best[i][0] is None or cand[0] < best[i][0]:
                            best[i] = cand
                if best[i][0] is None and best[i - 1][0] is not None:  # uncovered char: skip it
                    best[i] = best[i - 1]
            ids += best[len(s)][1] or []
        return ids

    def text_logprob(self, path, text, lang):
        """Total log-probability of `text` given the audio (all CTC alignments); -1e4 if it cannot fit."""
        logp = self._log_probs(path, lang)
        tgt = self.targets(text, lang)
        if not tgt:
            return -1e4
        loss = torch.nn.functional.ctc_loss(logp[:, None, :], torch.tensor([tgt]), torch.tensor([logp.shape[0]]),
                                            torch.tensor([len(tgt)]), blank=BLANK, reduction="sum")
        return -loss.item() if torch.isfinite(loss) else -1e4
