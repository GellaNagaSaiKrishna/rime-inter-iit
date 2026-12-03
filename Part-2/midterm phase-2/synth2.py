"""Phase-2 synthesis with Maya3 (maya-research/maya2-native) for every system on the dev manifest.

All systems share the checkpoint, sampler, text normaliser, prompt window (first 5-10 s pause-bounded window of the
enrollment, transcribed by Whisper-large-v3) and per-item seeds. Each differs from the baseline in one factor.
  baseline_k{0..3}   Maya3 icl_spk clone; k0 is the baseline, k1..3 are extra seeds for best-of-4.
  inlp{K}_k{0..3}    Architecture route: same, but the ECAPA speaker memory is replaced by its language-neutral
                     projection e' = normalize(P_K (e - mu) + mu) learned by inlp.py.
  inlp{k}_k0         a lighter projection (fewer directions removed), for the Pareto curve.
  icl_k0             no speaker memory at all (the far end of the curve).
  preset_k0          control: built-in voice of the speaker's gender, no cloning.

Eligible-baseline backends (--backend, problem statement Baselines: public code and weights released before
17 Oct 2026, cloning from <= 30 s, hi/ta/en). Each reads the same prompt window, transcript, item text and seed
as maya and writes one sample per item to <backend>_k0/, with the model's documented default sampling:
  omnivoice   k2-fsa/OmniVoice @ c5fdb5cc (omnivoice 0.2.1)
  dheef5      dheeyantra/dhee-indic-f5 @ b169ad1a, loaded into the IndicF5 architecture (ai4bharat/IndicF5 @ fb652a96,
              f5_tts code @ 13f7c4d6); stock settings
  dheef5cl    the same, with F5's output length estimated in characters instead of UTF-8 bytes (via `speed`)
  svara       kenpath/svara-tts-voiceclone-beta @ 5cd3c47b, prompt builder, SNAC codec, sampling and stop token from
              Kenpath/svara-tts-inference @ 4947c203, on its engine (vLLM 0.17.1), batched with a seed per request;
              trailing digital silence (< -80 dB, left when the model runs to max_tokens) trimmed to 0.2 s
Each backend runs in its own venv (see ../plan.md); pass --prompts to reuse the maya run's prompts.json.

usage: python synth2.py --manifest dev_manifest.csv --inlp inlp.npz --kfull 4 --klight 1 --out <dir>
       python synth2.py --backend omnivoice --manifest dev_manifest.csv --prompts prompts.json --out <dir>"""
import argparse
import csv
import json
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "midterm phase-1"))
from p2common import Whisper, write_wav  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--backend", default="maya", choices=["maya", "omnivoice", "dheef5", "dheef5cl", "svara"])
ap.add_argument("--prompts", help="prompts.json of an earlier run: reuse its windows and transcripts")
ap.add_argument("--inlp")
ap.add_argument("--kfull", type=int)
ap.add_argument("--klight", type=int)
ap.add_argument("--out", required=True)
ap.add_argument("--max-seats", type=int, default=16)
ap.add_argument("--limit-per-lang", type=int, default=0, help="smoke test: first N items per target language")
ap.add_argument("--prompt-mode", default="enroll",
                choices=["enroll", "short_enroll", "target_lang", "native", "native_closest", "composed_sn",
                         "composed_ns", "composed_ns_fixlen", "tail"],
                help="step 5 (non-maya backends): enroll = 5-10 s enrollment window (default); target_lang = the same "
                     "speaker's real recording of another sentence in the target language (own set); short_enroll = "
                     "enrollment cut to that length (own set); native = a native FLEURS speaker of the target "
                     "language, same gender (FLEURS set); native_closest = the same pool, but the clip whose voice "
                     "is closest to the enrolled speaker (ECAPA cosine, not the official WavLM scorer); "
                     "composed_sn / composed_ns = one prompt made of the speaker's enrollment window and the native "
                     "clip, joined by 0.3 s of silence (speaker first / native first). Output: <backend>_<mode>_k0/")
ap.add_argument("--fleurs", default="/mnt/HDD/rime/saikrishna/fleurs", help="for --prompt-mode native")
ap.add_argument("--tail-sec", type=float, default=2.0, help="--prompt-mode tail: seconds of the speaker after the native "
                "clip (cut at the nearest pause). Output: <backend>_tail<sec>_k0/")
ap.add_argument("--vc", choices=["openvoice", "knnvc"],
                help="post-processing route: convert the clips in --vc-source to the enrolled speaker's voice "
                     "(reference = the full enrollment clip, <= 30 s). Output: <source>+<vc>_k0/. Needs the p2-vc venv.")
ap.add_argument("--vc-source", help="system dir under --out to convert, e.g. omnivoice_native_k0")
ap.add_argument("--checkpoint", help="omnivoice: load this fine-tuned checkpoint dir instead of the pinned Hub "
                "revision (e.g. the Maithili fine-tune); outputs go to <tag>_<checkpoint name>_k0/")
ap.add_argument("--sample", type=int, default=0, help="non-maya backends: sample index k; seed = item seed + k, "
                "output <tag>_k<k>/ (k = 1..3 give the extra samples for best-of-4 with rerank2.py)")
a = ap.parse_args()
if a.backend == "maya" and not a.vc and (a.inlp is None or a.kfull is None or a.klight is None):
    ap.error("--backend maya needs --inlp, --kfull and --klight")
if a.vc and not a.vc_source:
    ap.error("--vc needs --vc-source")
out = Path(a.out)
SR = 24000
items = list(csv.DictReader(open(a.manifest, encoding="utf-8")))
if a.limit_per_lang:
    seen = {}
    items = [it for it in items if seen.setdefault(it["target_lang"], []).append(it) or
             len(seen[it["target_lang"]]) <= a.limit_per_lang]


OPENVOICE_REV = ("myshell-ai/OpenVoiceV2", "f36e7edfe1684461a8343844af60babc2efbb727")  # code: OpenVoice @ 74a1d147
KNNVC_CODE = "/mnt/HDD/rime/src/knn-vc"  # bshall/knn-vc @ c616845c (MIT); weights from its v0.1 release


def run_vc(kind, source):
    """Post-processing route: convert every clip of <out>/<source>/ to its enrolled speaker. Reference audio is the
    full enrollment clip (<= 30 s). Writes <out>/<source minus _k0>+<kind>_k0/ and a log; resumes if interrupted."""
    import time
    import torch
    src_dir = out / source
    tag = f"{source.removesuffix('_k0')}+{kind}"
    d = out / f"{tag}_k0"
    d.mkdir(parents=True, exist_ok=True)
    todo = [it for it in items if (src_dir / f"{it['item_id']}.wav").exists() and not (d / f"{it['item_id']}.wav").exists()]
    t0, n, fails = time.time(), 0, []
    if kind == "openvoice":
        from huggingface_hub import snapshot_download
        from openvoice.api import OpenVoiceBaseClass, ToneColorConverter

        class NoWatermarkConverter(ToneColorConverter):
            # OpenVoice @ 74a1d147 passes enable_watermark on to a base class that rejects it; build the model
            # directly and skip the audio watermark (research outputs need none)
            def __init__(self, config_path, device):
                OpenVoiceBaseClass.__init__(self, config_path, device=device)
                self.watermark_model = None
                self.version = getattr(self.hps, "_version_", "v1")

        ck = Path(snapshot_download(OPENVOICE_REV[0], revision=OPENVOICE_REV[1], allow_patterns=["converter/*"])) / "converter"
        tcc = NoWatermarkConverter(str(ck / "config.json"), device="cuda:0")
        tcc.load_ckpt(str(ck / "checkpoint.pth"))
        tgt = {}
        for it in todo:
            try:
                if it["enroll_path"] not in tgt:
                    tgt[it["enroll_path"]] = tcc.extract_se([it["enroll_path"]])
                src = str(src_dir / f"{it['item_id']}.wav")
                # tau = OpenVoice's default; the source embedding comes from the clip being converted
                wav = tcc.convert(audio_src_path=src, src_se=tcc.extract_se([src]), tgt_se=tgt[it["enroll_path"]],
                                  tau=0.3)
                write_wav(d / f"{it['item_id']}.wav", wav, tcc.hps.data.sampling_rate)
                n += 1
            except Exception as e:
                fails.append((it["item_id"], repr(e)[:200]))
    else:
        sys.path.insert(0, KNNVC_CODE)
        import hubconf
        knn = hubconf.knn_vc(pretrained=True, prematched=True, device="cuda")
        match = {}
        for it in todo:
            try:
                if it["enroll_path"] not in match:
                    # no VAD trimming: at kNN-VC's default level (7) it removes all of some quieter FLEURS
                    # enrollment clips (empty matching set); the same setting is used for every speaker
                    match[it["enroll_path"]] = knn.get_matching_set([it["enroll_path"]], vad_trigger_level=0)
                q = knn.get_features(str(src_dir / f"{it['item_id']}.wav"))
                wav = knn.match(q, match[it["enroll_path"]], topk=4)  # kNN-VC default k
                write_wav(d / f"{it['item_id']}.wav", wav.cpu().numpy(), 16000)
                n += 1
            except Exception as e:
                fails.append((it["item_id"], repr(e)[:200]))
    log = {"vc": kind, "source": source, "tag": tag, "clips": n, "gpu_seconds": round(time.time() - t0, 1),
           "failures": fails}
    json.dump(log, open(out / f"{tag}_k0_log.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "failures"}), "failures:", len(fails))


if a.vc:
    run_vc(a.vc, a.vc_source)
    sys.exit(0)


def pause_cuts(w, sr, floor_db=-35.0, min_pause=0.2, hop=0.02):
    n = int(hop * sr)
    fr = w[: len(w) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    q = db < db.max() + floor_db
    cuts, st = [0.0], None
    for i, x in enumerate(np.append(q, False)):
        if x and st is None:
            st = i
        elif not x and st is not None:
            if (i - st) * hop >= min_pause:
                cuts.append((st + i) / 2 * hop)
            st = None
    cuts.append(len(w) / sr)
    return sorted(set(cuts))


def first_window(w, sr):
    """Earliest-starting, then longest, pause-bounded span of 5-10 s; else the first 10 s (short FLEURS clips)."""
    c = pause_cuts(w, sr)
    wins = [(s, e) for i, s in enumerate(c) for e in c[i + 1:] if 5 <= e - s <= 10]
    if wins:
        return min(wins, key=lambda x: (x[0], -x[1]))
    return 0.0, min(len(w) / sr, 10.0)


BACKEND_REV = {
    "omnivoice": ("k2-fsa/OmniVoice", "c5fdb5ccb189668d56333f77ba2629f4cd7535f4"),
    "dheef5": ("dheeyantra/dhee-indic-f5", "b169ad1af92d659f9b85ac393510f8960e4a0690"),
    "dheef5cl": ("dheeyantra/dhee-indic-f5", "b169ad1af92d659f9b85ac393510f8960e4a0690"),
    "svara": ("kenpath/svara-tts-voiceclone-beta", "5cd3c47bb8705466b4920b161c24a4e6161d43cf"),
}
INDICF5_REV = "fb652a96e508091045890dae5bb99fe511facbcf"  # ai4bharat/IndicF5 code+config for dheef5 (6 Oct 2026)
SVARA_CODE ="/mnt/HDD/rime/src/svara-tts-inference"  # Kenpath/svara-tts-inference @ 4947c203


def load_backend(name):
    """Return synth(text, lang, prompt, seed) -> (wav float32, sr) for an eligible-baseline backend."""
    import torch
    repo, rev = BACKEND_REV[name]
    if name == "omnivoice":
        from omnivoice import OmniVoice
        m = (OmniVoice.from_pretrained(a.checkpoint, device_map="cuda:0", dtype=torch.float16) if a.checkpoint else
             OmniVoice.from_pretrained(repo, revision=rev, device_map="cuda:0", dtype=torch.float16))

        ref_tokens = {}

        def synth(text, lang, p, seed):
            torch.manual_seed(seed)
            kw = {}
            if "length_from" in p:
                # Output length as OmniVoice would choose it from this part of the prompt alone (its own
                # estimator on that part's audio-token count), instead of from the whole composed prompt
                r = p["length_from"]
                if r["path"] not in ref_tokens:
                    ref_tokens[r["path"]] = m.create_voice_clone_prompt(r["path"], r["text"]).ref_audio_tokens.shape[-1]
                toks = m._estimate_target_tokens(text, r["text"], ref_tokens[r["path"]])
                kw["duration"] = toks / m.audio_tokenizer.config.frame_rate
            wav = m.generate(text=text, language=lang, ref_audio=p["path"], ref_text=p["text"], **kw)[0]
            return np.asarray(wav, np.float32), 24000
        return synth
    if name in ("dheef5", "dheef5cl"):
        char_len = name == "dheef5cl"
        # dhee ships only weights; its card says "uses the IndicF5 interface". Build IndicF5 from its own code, then
        # replace all 447 tensors with dhee's (same names, minus torch.compile's "_orig_mod." prefix).
        from huggingface_hub import hf_hub_download
        from safetensors.torch import load_file
        from transformers import AutoModel
        m = AutoModel.from_pretrained("ai4bharat/IndicF5", revision=INDICF5_REV, trust_remote_code=True)
        sd = load_file(hf_hub_download(repo, "model.safetensors", revision=rev))
        own = m.state_dict()
        mapped = {k.replace("ema_model.", "ema_model._orig_mod.", 1).replace("vocoder.", "vocoder._orig_mod.", 1): v
                  for k, v in sd.items()}
        if set(mapped) != set(own) or any(own[k].shape != v.shape for k, v in mapped.items()):
            raise RuntimeError("dhee-indic-f5 weights do not match the IndicF5 architecture")
        changed = sum(not torch.equal(own[k].cpu(), v.to(own[k].dtype)) for k, v in mapped.items())
        m.load_state_dict(mapped, strict=True)
        m = m.to("cuda:0")
        print(f"dheef5: loaded {len(mapped)} tensors into IndicF5, {changed} differ from IndicF5's own")

        def synth(text, lang, p, seed):
            if char_len:
                # F5 sizes the output as ref_len * bytes(text) / bytes(ref_text) / speed. Devanagari and Tamil take 3
                # UTF-8 bytes per character, English 1, so cross-script items get the wrong length. This speed makes
                # the same estimate in characters; nothing else changes.
                m.config.speed = (len(text.encode()) / len(text)) / (len(p["text"].encode()) / len(p["text"]))
            torch.manual_seed(seed)
            w = np.asarray(m(text, ref_audio_path=p["path"], ref_text=p["text"]))
            return (w.astype(np.float32) / 32768.0 if w.dtype == np.int16 else w.astype(np.float32)), 24000
        return synth
    # svara: the official inference repo's prompt builder, SNAC codec, vLLM engine, sampling and stop token
    # (tts_engine/transports.py). All items are submitted at once; vLLM keeps a separate seed per request.
    sys.path.insert(0, SVARA_CODE)
    import os
    os.environ.setdefault("VLLM_ENABLE_V1_MULTIPROCESSING", "0")  # in-process engine: CUDA is already initialised
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams
    from tts_engine.codec import SNACCodec
    from tts_engine.constants import END_OF_SPEECH
    from tts_engine.encoder import svara_text_to_tokens
    tok = AutoTokenizer.from_pretrained(repo, revision=rev)
    llm = LLM(model=repo, revision=rev, tokenizer_revision=rev, dtype="bfloat16", max_model_len=4096,
              gpu_memory_utilization=0.35, seed=0)
    codec = SNACCodec(device="cuda:0")
    ref_tokens = {}

    def decode(g):
        # audio tokens -> raw SNAC codes: id - 128266 - (position % 7) * 4096 (mapper.raw_to_code_id on custom tokens)
        codes = [t - 128266 - (i % 7) * 4096 for i, t in enumerate(t for t in g if t >= 128266)]
        F = len(codes) // 7
        if F == 0:
            raise RuntimeError("no audio tokens generated")
        f = torch.tensor(codes[:F * 7], device="cuda:0").view(F, 7).clamp(0, 4095)
        with torch.inference_mode():
            wav = codec.model.decode([f[:, 0].reshape(1, -1), f[:, [1, 4]].reshape(1, -1),
                                      f[:, [2, 3, 5, 6]].reshape(1, -1)])
        wav = wav.float().cpu().numpy().reshape(-1)
        # Often the model never emits END_OF_SPEECH and fills the rest of the 2048 tokens with digital silence
        # (-90 dB) after the sentence. Drop that tail (< -80 dB), keeping 0.2 s; no speech is removed.
        loud = np.flatnonzero(np.abs(wav) > 1e-4)
        return wav[: (loud[-1] + 1 + int(0.2 * 24000)) if len(loud) else len(wav)]

    def synth_batch(jobs):
        """jobs: [(text, lang, prompt, seed)] -> [(wav, sr) or Exception]"""
        prompts, params = [], []
        for text, lang, p, seed in jobs:
            if p["path"] not in ref_tokens:
                w, sr = sf.read(p["path"], dtype="float32")
                ref_tokens[p["path"]] = codec.encode_audio(torch.from_numpy(w.mean(1) if w.ndim > 1 else w),
                                                           input_sample_rate=sr, add_token_offsets=True)
            prompts.append({"prompt_token_ids": svara_text_to_tokens(
                text, None, audio_tokens=ref_tokens[p["path"]], transcript=p["text"], tokenizer=tok)})
            params.append(SamplingParams(max_tokens=2048, temperature=0.75, top_p=0.9, top_k=40,
                                         repetition_penalty=1.1, stop_token_ids=[END_OF_SPEECH], seed=seed))
        res = []
        for o in llm.generate(prompts, params):
            try:
                res.append((decode(list(o.outputs[0].token_ids)), 24000))
            except Exception as e:
                res.append(e)
        return res
    synth_batch.batch = True
    return synth_batch


def run_baseline_backend(name, items, PI, out, tag=None):
    """One sample per item with the backend's defaults; same seed per item. PI maps item_id -> prompt.
    Writes <tag>_k0/ (tag defaults to the backend name) and a log."""
    import time
    tag = tag or name
    synth = load_backend(name)
    d = out / f"{tag}_k{a.sample}"
    t0, n, fails = time.time(), 0, []
    todo = [it for it in items if not (d / f"{it['item_id']}.wav").exists()]
    seed = lambda it: zlib.crc32(it["item_id"].encode()) % 2 ** 31 + a.sample  # noqa: E731  (same rule as maya k0..k3)
    def save(it, r):
        nonlocal n
        if isinstance(r, Exception):  # keep going; a missing clip is scored as a missing output
            fails.append((it["item_id"], repr(r)[:200]))
        else:
            write_wav(d / f"{it['item_id']}.wav", *r)
            n += 1

    if getattr(synth, "batch", False):
        for it, r in zip(todo, synth([(it["text"], it["target_lang"], PI[it["item_id"]], seed(it)) for it in todo])):
            save(it, r)
    else:
        for it in todo:  # written one by one, so an interrupted run resumes where it stopped
            try:
                r = synth(it["text"], it["target_lang"], PI[it["item_id"]], seed(it))
            except Exception as e:
                r = e
            save(it, r)
    log = {"backend": name, "tag": tag, "repo": BACKEND_REV[name][0], "revision": BACKEND_REV[name][1], "clips": n,
           "gpu_seconds": round(time.time() - t0, 1), "failures": fails}
    json.dump(log, open(out / f"{tag}_k{a.sample}_log.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "failures"}), "failures:", len(fails))


# ---------------------------------------------------------------- prompts (one per speaker)
spk = {}
for it in items:
    spk.setdefault(it["speaker"], it)
pdir = out / "prompts"
pdir.mkdir(parents=True, exist_ok=True)
if a.prompts:
    P = {s: p for s, p in json.load(open(a.prompts, encoding="utf-8")).items() if s in spk}
else:
    P = {}
    for s, it in spk.items():
        w, sr = sf.read(it["enroll_path"], dtype="float32")
        if w.ndim > 1:
            w = w.mean(1)
        b, e = first_window(w, sr)
        p = pdir / f"{s}.wav"
        write_wav(p, w[int(b * sr):int(e * sr)], sr)
        P[s] = {"path": str(p), "lang": it["enroll_lang"], "gender": it["gender"], "window": [round(b, 2), round(e, 2)]}
    asr = Whisper()
    for s in P:
        P[s]["text"] = asr([P[s]["path"]], P[s]["lang"])[0]
    del asr
import torch  # noqa: E402
torch.cuda.empty_cache()

def item_prompts(mode):
    """item_id -> prompt for the step-5 prompt modes; items outside a mode's set are left out."""
    if mode == "enroll":
        return {it["item_id"]: P[it["speaker"]] for it in items}
    res = {}
    if mode in ("target_lang", "short_enroll"):
        # Same speaker's real recording in the target language, of a different sentence: the next item (cyclic) of
        # the same speaker and target language, so no prompt contains the sentence being synthesised.
        grp = {}
        for it in items:
            if it["set"] == "own":
                grp.setdefault((it["speaker"], it["target_lang"]), []).append(it)
        cut_dir = pdir / "short_enroll"
        cut_dir.mkdir(parents=True, exist_ok=True)
        for g in grp.values():
            g = sorted(g, key=lambda x: x["item_id"])
            for k, it in enumerate(g):
                src = g[(k + 1) % len(g)]
                tl = {"path": src["ref_path"], "text": src["text"], "lang": src["target_lang"], "source": src["item_id"]}
                if mode == "target_lang":
                    res[it["item_id"]] = tl
                    continue
                # short_enroll: the enrollment clip from the same start as the base window, ending at the pause
                # closest to target_lang's prompt length; transcribed by Whisper below
                w, sr = sf.read(it["enroll_path"], dtype="float32")
                w = w.mean(1) if w.ndim > 1 else w
                b = P[it["speaker"]]["window"][0]
                want = sf.info(src["ref_path"]).duration
                e = min((c for c in pause_cuts(w, sr) if c > b + 1.0), key=lambda c: abs(c - b - want))
                p = cut_dir / f"{it['item_id']}.wav"
                write_wav(p, w[int(b * sr):int(e * sr)], sr)
                res[it["item_id"]] = {"path": str(p), "lang": it["enroll_lang"], "window": [round(b, 2), round(e, 2)],
                                      "matched_to": src["item_id"], "matched_dur": round(want, 2)}
        if mode == "short_enroll":
            asr = Whisper()
            for i, p in res.items():
                p["text"] = asr([p["path"]], p["lang"])[0]
            del asr
            torch.cuda.empty_cache()
        return res
    # native: a native FLEURS test recording in the target language, same gender as the enrolled speaker, 5-10 s
    # (used whole, so its FLEURS transcript is exact), not one of the target sentences; chosen per speaker by hash
    import csv as _csv
    L2F = {"hi": "hi_in", "ta": "ta_in", "en": "en_us"}
    targets = {it["item_id"].rsplit("_", 1)[1] for it in items if it["set"] == "fleurs"}
    pool = {}
    for tl, d in L2F.items():
        for r in _csv.reader(open(Path(a.fleurs) / d / "test.tsv", encoding="utf-8"), delimiter="\t",
                             quoting=_csv.QUOTE_NONE):
            p = Path(a.fleurs) / d / "test" / r[1]
            g = "female" if r[6].strip().upper().startswith("F") else "male"
            if r[0] not in targets and 5 <= int(r[5]) / 16000 <= 10 and p.exists():
                pool.setdefault((tl, g), []).append({"path": str(p), "text": r[2].strip(), "lang": tl,
                                                     "source": f"fleurs:{d}/{r[1]}"})
    if mode in ("native", "composed_sn", "composed_ns", "composed_ns_fixlen", "tail"):
        for it in items:
            if it["set"] == "fleurs":
                c = sorted(pool[(it["target_lang"], it["gender"])], key=lambda x: x["path"])
                res[it["item_id"]] = c[zlib.crc32(it["speaker"].encode()) % len(c)]
        if mode == "native":
            return res
        if mode == "tail":
            # native clip (same as `native`) + 0.3 s silence + a short tail of the speaker: the enrollment clip from
            # the base window's start, cut at exactly --tail-sec (most FLEURS clips have no clear pauses, so a
            # pause-aligned cut gave 0.7-24.6 s instead of 1 s), transcribed by Whisper
            cdir = pdir / f"tail{a.tail_sec:g}"
            cdir.mkdir(parents=True, exist_ok=True)
            cut = {}
            for it in items:
                if it["set"] != "fleurs" or it["speaker"] in cut:
                    continue
                w, sr = sf.read(it["enroll_path"], dtype="float32")
                w = w.mean(1) if w.ndim > 1 else w
                b = P[it["speaker"]]["window"][0]
                e = min(b + a.tail_sec, len(w) / sr)
                p = cdir / f"{it['speaker']}_tail.wav"
                write_wav(p, w[int(b * sr):int(e * sr)], sr)
                cut[it["speaker"]] = {"path": str(p), "lang": it["enroll_lang"], "dur": round(e - b, 2)}
            asr = Whisper()
            for c in cut.values():
                c["text"] = asr([c["path"]], c["lang"])[0]
            del asr
            torch.cuda.empty_cache()
            comp = {}
            for it in items:
                if it["set"] != "fleurs":
                    continue
                nat, tl = res[it["item_id"]], cut[it["speaker"]]
                parts = []
                for path in (nat["path"], tl["path"]):
                    w, sr = sf.read(path, dtype="float32")
                    parts.append(librosa_resample(w.mean(1) if w.ndim > 1 else w, sr))
                p = cdir / f"{it['item_id']}.wav"
                write_wav(p, np.concatenate([parts[0], np.zeros(int(0.3 * 16000), np.float32), parts[1]]), 16000)
                comp[it["item_id"]] = {"path": str(p), "text": f"{nat['text']} {tl['text']}", "lang": it["target_lang"],
                                       "native_part": nat["source"], "tail_sec": tl["dur"]}
            return comp
        # composed: the speaker's enrollment window and the same native clip as `native`, in one prompt
        cdir = pdir / mode
        cdir.mkdir(parents=True, exist_ok=True)
        comp = {}
        for it in items:
            if it["set"] != "fleurs":
                continue
            spk_p, nat = P[it["speaker"]], res[it["item_id"]]
            parts = []
            for path in (spk_p["path"], nat["path"]):
                w, sr = sf.read(path, dtype="float32")
                w = w.mean(1) if w.ndim > 1 else w
                parts.append(librosa_resample(w, sr))
            if mode.startswith("composed_ns"):
                parts, texts = parts[::-1], [nat["text"], spk_p["text"]]
            else:
                texts = [spk_p["text"], nat["text"]]
            p = cdir / f"{it['item_id']}.wav"
            write_wav(p, np.concatenate([parts[0], np.zeros(int(0.3 * 16000), np.float32), parts[1]]), 16000)
            comp[it["item_id"]] = {"path": str(p), "text": " ".join(texts), "lang": it["target_lang"],
                                   "speaker_part": spk_p["path"], "native_part": nat["source"]}
            if mode.endswith("_fixlen"):  # length as the base clone would choose it (speaker part only)
                comp[it["item_id"]]["length_from"] = {"path": spk_p["path"], "text": spk_p["text"]}
        return comp
    # native_closest: same pool; the clip with the highest ECAPA cosine to the speaker's full enrollment clip.
    # ECAPA (speechbrain VoxCeleb), not WavLM-SV, so the choice cannot fit the official similarity scorer.
    from huggingface_hub import snapshot_download
    from speechbrain.inference.speaker import EncoderClassifier
    # speechbrain's loader takes no revision, so download the pinned revision first and load it from disk
    ecapa_dir = snapshot_download("speechbrain/spkrec-ecapa-voxceleb", revision=ECAPA_REV)
    enc = EncoderClassifier.from_hparams(source=ecapa_dir, savedir=str(Path(a.out) / ".ecapa"),
                                         run_opts={"device": "cuda:0"})

    def emb(p):
        w, sr = sf.read(p, dtype="float32")
        w = w.mean(1) if w.ndim > 1 else w
        x = torch.from_numpy(librosa_resample(w, sr))[None]
        with torch.no_grad():
            e = enc.encode_batch(x.to("cuda:0"))[0, 0]
        return (e / e.norm()).cpu()
    cache = {}
    for it in items:
        if it["set"] != "fleurs":
            continue
        key = (it["target_lang"], it["gender"])
        if key not in cache:
            c = sorted(pool[key], key=lambda x: x["path"])
            cache[key] = (c, torch.stack([emb(x["path"]) for x in c]))
        c, E = cache[key]
        cos = E @ emb(it["enroll_path"])
        k = int(cos.argmax())
        res[it["item_id"]] = dict(c[k], ecapa_cos=round(float(cos[k]), 4), pool_size=len(c))
    return res


ECAPA_REV = "0f99f2d0ebe89ac095bcc5903c4dd8f72b367286"  # speechbrain/spkrec-ecapa-voxceleb (Apache-2.0)


def librosa_resample(w, sr, to=16000):
    """resample a mono float array to 16 kHz for ECAPA"""
    import torchaudio
    return w if sr == to else torchaudio.functional.resample(torch.from_numpy(w), sr, to).numpy()


if a.backend != "maya":
    PI = item_prompts(a.prompt_mode)
    run_items = [it for it in items if it["item_id"] in PI]
    tag = a.backend if a.prompt_mode == "enroll" else f"{a.backend}_{a.prompt_mode}"
    if a.prompt_mode == "tail":
        tag = f"{a.backend}_tail{a.tail_sec:g}"
    if a.checkpoint:
        tag = f"{tag}_{Path(a.checkpoint).parent.name}"  # e.g. omnivoice_v1 for exp/v1/checkpoint-600
    json.dump(PI if a.prompt_mode != "enroll" else P, open(out / f"prompts_{tag}.json", "w"), ensure_ascii=False,
              indent=1)
    run_baseline_backend(a.backend, run_items, PI, out, tag)
    sys.exit(0)

Z = np.load(a.inlp)
mu = Z["mu"]

from maya3 import Maya3TTS  # noqa: E402
from maya3.api import load_audio  # noqa: E402

tts = Maya3TTS.from_pretrained("maya-research/maya2-native", max_seats=a.max_seats)


def project(e, k):
    v = Z[f"P_{k}"] @ (e - mu) + mu
    return (v / np.linalg.norm(v)).astype(np.float32)


for s, p in P.items():
    e = tts._embed(load_audio(p["path"]))
    np.save(pdir / f"{s}_ecapa.npy", e)
    tts.register_voice(f"{s}-baseline", p["path"], p["text"], p["lang"], mode="icl_spk")
    tts.register_voice(f"{s}-icl", p["path"], p["text"], p["lang"], mode="icl")
    for k in (a.kfull, a.klight):
        tts.register_voice(f"{s}-inlp{k}", p["path"], p["text"], p["lang"], mode="icl_spk", ecapa=project(e, k))
    p["preset"] = "Vaidehi" if p["gender"] == "female" else "Anirban"
json.dump(P, open(out / "prompts.json", "w"), ensure_ascii=False, indent=1)

systems = [("baseline", 4), (f"inlp{a.kfull}", 4), (f"inlp{a.klight}", 1), ("icl", 1), ("preset", 1)]
jobs = []
for it in items:
    seed0 = zlib.crc32(it["item_id"].encode()) % (2 ** 31)
    for name, n in systems:
        for k in range(n):
            voice = P[it["speaker"]]["preset"] if name == "preset" else f"{it['speaker']}-{name}"
            jobs.append((f"{name}_k{k}", voice, it, seed0 + k))


def run(j):
    d, voice, it, seed = j
    p = out / d / f"{it['item_id']}.wav"
    if p.exists():
        return d, None
    wav, info = tts.generate(it["text"], lang=it["target_lang"], voice=voice, seed=seed, normalize=True,
                             return_info=True)
    write_wav(p, wav, SR)
    return d, info.get("reason")


reasons = {}
with ThreadPoolExecutor(a.max_seats) as ex:
    for d, r in ex.map(run, jobs):
        reasons[r] = reasons.get(r, 0) + 1
print("done", len(jobs), "clips; stop reasons:", reasons)
tts.close()
