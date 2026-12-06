"""Synthesis worker for app.py. Runs in the p2-omnivoice env (omnivoice, torch, transformers), keeps models loaded
and answers one JSON request per stdin line with one JSON line on stdout (everything else goes to stderr).

Same synthesis as the frozen Part 2 system (Part-2/midterm phase-2/synth2.py @ 43128ae, --backend omnivoice,
--prompt-mode enroll):
  prompt = first_window() of the enrollment clip + its Whisper-large-v3 transcript (enrollment language forced)
  torch.manual_seed(seed); OmniVoice.generate(text=, language=, ref_audio=prompt, ref_text=transcript)[0] at 24 kHz
Systems: v1        our Part 2 system, OmniVoice fine-tune v1/checkpoint-600
         stock     Part 2 baseline, k2-fsa/OmniVoice @ c5fdb5cc
         voicegain Part 1 voice-gain baseline, baseline/checkpoint-600 (same recipe, baseline Part 1 data)

usage: <p2-omnivoice python> worker.py --frozen <repo> --v1 <ckpt> --voicegain <ckpt> --out <dir> [--fake]
--fake: no models; tones instead of speech, for testing the UI on a machine without a GPU.
requests: {"op": "ping"} | {"op": "prompt", "wav", "lang"} | {"op": "synth", "system", "text", "lang", "prompt_path",
          "prompt_text", "seed", "name"} | {"op": "score", "items": [{"path", "text", "lang"}], "enroll"}
          | {"op": "frontend", "text", "pair", "adapter"}       Part 3: our frontend (model v5 + verifier, Part3/)
          | {"op": "part4", "items": [{"clip_id", "path", "lang", "text"}], "enroll", "systems"}
                                                                Part 4: Part4/evaluate.py, ours and/or baseline
Part 3 frontend: Qwen2.5-1.5B-Instruct@989aa798 + the frozen LoRA adapter, greedy, then Part3/verifier.py (fallback
rules v3), as Part3/infer_frontend.py (which hardcodes one GPU and float16; here CPU float32 without one).
Part 4: the frozen Part4/evaluate.py, run unchanged by part4_runner.py in its own process (DEMO_PART4_PY picks its
Python; default this one), so its models are freed when it exits."""
import argparse
import csv
import gc
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback
from collections import OrderedDict
from pathlib import Path

import numpy as np
import soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("--frozen", required=True, help="frozen code repo (endterm-run), for Part 2's p2common helpers")
ap.add_argument("--v1", required=True)
ap.add_argument("--voicegain", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--max-loaded", type=int, default=2, help="TTS models kept on the GPU at once")
ap.add_argument("--fake", action="store_true")
a = ap.parse_args()

# requests are UTF-8 JSON lines: on Windows a piped stdin otherwise decodes as cp1252 (+surrogateescape), turning
# Devanagari/Tamil into mojibake that the tokenizer rejects
sys.stdin.reconfigure(encoding="utf-8", errors="strict")
# keep stdout for the protocol only: libraries that print go to stderr
PROTO = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
os.dup2(2, 1)
sys.stdout = sys.stderr

OUT = Path(a.out)
(OUT / "prompts").mkdir(parents=True, exist_ok=True)
STOCK = ("k2-fsa/OmniVoice", "c5fdb5ccb189668d56333f77ba2629f4cd7535f4")   # BACKEND_REV["omnivoice"] in synth2.py
SR = 24000
if not a.fake:
    sys.path.insert(0, str(Path(a.frozen) / "Part-2" / "midterm phase-1"))
    try:
        import editdistance  # noqa: F401  (p2common's CER)
    except ImportError:  # no wheel for this Python/OS (e.g. Windows + Python 3.13): same Levenshtein, pure Python
        import types

        def _levenshtein(x, y):
            prev = list(range(len(y) + 1))
            for i, cx in enumerate(x, 1):
                cur = [i]
                for j, cy in enumerate(y, 1):
                    cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (cx != cy)))
                prev = cur
            return prev[-1]
        sys.modules["editdistance"] = types.SimpleNamespace(eval=_levenshtein)
    import torch
    from p2common import WHISPER_REV, WavLMSV, Whisper, cer, load_16k, write_wav
    # The frozen system runs on a GPU in float16. Without one (a laptop, a free CPU Space) the same models run on the
    # CPU in float32: slower, and the audio can differ slightly from the GPU's, so clips are not byte-identical.
    GPU = torch.cuda.is_available()
    DEV, DTYPE = ("cuda:0", torch.float16) if GPU else ("cpu", torch.float32)
    if not GPU:
        a.max_loaded = 1   # one ~3 GB TTS model in RAM at a time
        torch.set_num_threads(max(1, os.cpu_count() or 1))

    class CpuWhisper(Whisper):
        """p2common.Whisper (same model, revision and forced language) in float32 on the CPU: p2common hardcodes
        float16 on the GPU."""
        def __init__(self, batch_size=8):
            from transformers import WhisperForConditionalGeneration, WhisperProcessor
            self.proc = WhisperProcessor.from_pretrained("openai/whisper-large-v3", revision=WHISPER_REV)
            self.model = WhisperForConditionalGeneration.from_pretrained(
                "openai/whisper-large-v3", revision=WHISPER_REV, dtype=torch.float32).eval()
            self.bs = batch_size

        @torch.no_grad()
        def __call__(self, paths, lang):
            out = []
            for i in range(0, len(paths), self.bs):
                wavs = [load_16k(p).numpy() for p in paths[i:i + self.bs]]
                feats = self.proc(wavs, sampling_rate=16000, return_tensors="pt").input_features
                ids = self.model.generate(feats, language=lang, task="transcribe")
                out += [t.strip() for t in self.proc.batch_decode(ids, skip_special_tokens=True)]
            return out
    print(f"device {DEV} ({DTYPE})", file=sys.stderr)
else:
    def write_wav(path, wav, sr):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(path), np.asarray(wav, dtype=np.float32), sr, subtype="PCM_16")


# ---- copied unchanged from Part-2/midterm phase-2/synth2.py @ 43128ae (that file runs argparse on import)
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
# ---- end of copy


TTS, ASR, SV = OrderedDict(), [None], [None]


def tts(system):
    if system in TTS:
        TTS.move_to_end(system)
        return TTS[system]
    while len(TTS) >= a.max_loaded:
        TTS.popitem(last=False)
        gc.collect()
        if GPU:
            torch.cuda.empty_cache()
    from omnivoice import OmniVoice
    t0 = time.time()
    if system == "stock":
        # omnivoice 0.2.1 drops `revision` (it snapshot_downloads the repo's latest commit), so fetch the pinned
        # commit ourselves and load it from its folder. Same weights either way: the commits after c5fdb5cc only
        # change a README.
        from huggingface_hub import snapshot_download
        m = OmniVoice.from_pretrained(snapshot_download(STOCK[0], revision=STOCK[1]), device_map=DEV, dtype=DTYPE)
    else:
        m = OmniVoice.from_pretrained(a.v1 if system == "v1" else a.voicegain, device_map=DEV, dtype=DTYPE)
    print(f"loaded {system} on {DEV} in {time.time() - t0:.1f}s", file=sys.stderr)
    TTS[system] = m
    return m


def whisper():
    if ASR[0] is None:
        ASR[0] = Whisper() if GPU else CpuWhisper()
    return ASR[0]


def release_whisper():
    """on the CPU, free Whisper's ~6 GB once it is done, so a TTS model fits next to it"""
    if not a.fake and not GPU and ASR[0] is not None:
        ASR[0] = None
        gc.collect()


def op_prompt(r):
    """the enrollment-mode prompt of synth2.py: first_window cut + Whisper transcript in the enrollment language"""
    data = Path(r["wav"]).read_bytes()
    key = hashlib.sha1(data).hexdigest()[:12] + "_" + r["lang"]
    p = OUT / "prompts" / f"{key}.wav"
    meta = OUT / "prompts" / f"{key}.json"
    if meta.exists():
        return json.load(open(meta, encoding="utf-8"))
    try:
        w, sr = sf.read(r["wav"], dtype="float32")
    except Exception as ex:
        print(f"unreadable clip {r['wav']}: {ex}", file=sys.stderr)
        raise ValueError("Could not read the clip as audio. Upload a wav or flac file with speech.") from None
    if w.ndim > 1:
        w = w.mean(1)
    dur = len(w) / sr
    if dur < 1.0:
        raise ValueError(f"The clip is {dur:.2f} s long. Give at least 1 s of speech (5-30 s is best).")
    if dur > 600:
        raise ValueError(f"The clip is {dur / 60:.1f} min long. Give at most 10 min (5-30 s is best).")
    if not np.isfinite(w).all() or np.abs(w).max() < 1e-4:
        raise ValueError("The clip is silent or damaged.")
    b, e = first_window(w, sr)
    write_wav(p, w[int(b * sr):int(e * sr)], sr)
    text = "(fake transcript: --fake mode)" if a.fake else whisper()([str(p)], r["lang"])[0]
    release_whisper()
    if not text.strip():
        raise ValueError(f"Whisper heard no speech in the prompt window ({b:.1f}-{e:.1f} s) of the clip.")
    res = {"path": str(p), "window": [round(b, 2), round(e, 2)], "text": text, "lang": r["lang"],
           "enroll_seconds": round(len(w) / sr, 2)}
    json.dump(res, open(meta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


def op_synth(r):
    if not r["text"].strip() or len(r["text"]) > 2000:
        raise ValueError("The text must be 1-2000 characters.")
    if r["system"] not in ("v1", "stock", "voicegain"):
        raise ValueError(f"Unknown system {r['system']!r}.")
    if not r["name"].replace("_", "").replace("-", "").isalnum():
        raise ValueError("Bad clip name.")
    out = OUT / "clips" / r["system"] / f"{r['name']}.wav"
    t0 = time.time()
    if a.fake:
        n = int(SR * (1.0 + 0.06 * len(r["text"]) ** 0.8))
        f = {"v1": 330.0, "stock": 220.0, "voicegain": 262.0}[r["system"]]
        t = np.arange(n) / SR
        wav = 0.2 * np.sin(2 * np.pi * f * t) * np.minimum(1, np.minimum(t, t[::-1]) * 20)
    else:
        torch.manual_seed(int(r["seed"]))
        wav = tts(r["system"]).generate(text=r["text"], language=r["lang"], ref_audio=r["prompt_path"],
                                        ref_text=r["prompt_text"])[0]
        wav = np.asarray(wav, np.float32).reshape(-1)
    write_wav(out, wav, SR)
    return {"path": str(out), "seconds": round(len(wav) / SR, 2), "gen_seconds": round(time.time() - t0, 2)}


def op_score(r):
    if a.fake:
        return {"items": [{"asr": "(fake)", "cer": None, "sim_enroll": None} for _ in r["items"]]}
    if SV[0] is None:
        SV[0] = WavLMSV()
    e_ref = SV[0].embed(r["enroll"])
    res = []
    for it in r["items"]:
        hyp = whisper()([it["path"]], "hi" if it["lang"] in ("mai", "hi") else it["lang"])[0]
        res.append({"asr": hyp, "cer": round(cer(hyp, it["text"]), 3),
                    "sim_enroll": round(SV[0].cos(SV[0].embed(it["path"]), e_ref), 4)})
    release_whisper()
    return {"items": res}


# ------------------------------------------------------------------ Part 3: our frontend (model v5 + verifier)
P3 = Path(a.frozen) / "Part3"
FRONT = [None]   # (tokenizer, model, adapter path)


def free_tts():
    """on the CPU, drop the TTS models (about 3 GB each, 5 s to reload) before loading another big model"""
    if not a.fake and not GPU and TTS:
        TTS.clear()
        gc.collect()


def p3_rules():
    if str(P3) not in sys.path:
        sys.path.append(str(P3))   # after Part 2's folder, so no Part 3 module shadows p2common
    import rules_frontend as R
    R.ID_DIGIT_LANG["ta"] = "ta"   # rules v3: Tamil digit words inside Tamil IDs (verifier.py sets the same)
    return R


def qwen_snapshot(repo, rev):
    """the pinned base model's folder from a local Hugging Face cache (HF_HOME, else the user's default cache), so
    nothing is downloaded when it is already on disk; otherwise download it"""
    name = "models--" + repo.replace("/", "--")
    for hub in (Path(os.environ["HF_HOME"]) / "hub" if os.environ.get("HF_HOME") else None,
                Path.home() / ".cache" / "huggingface" / "hub"):
        if hub and (hub / name / "snapshots" / rev / "model.safetensors").exists():
            return str(hub / name / "snapshots" / rev)
    from huggingface_hub import snapshot_download
    return snapshot_download(repo, revision=rev)


def op_frontend(r):
    raw, pair = r["text"], r["pair"]
    if not raw.strip() or len(raw) > 2000:
        raise ValueError("The reply must be 1-2000 characters.")
    if pair not in ("hi-en", "ta-en"):
        raise ValueError(f"Unknown language pair {pair!r}.")
    L = "hi" if pair.startswith("hi") else "ta"
    R = p3_rules()
    if a.fake:
        return {"rewrite": R.rewrite(raw, L), "model_rewrite": "(fake mode: no model, rules v3 shown)",
                "verified": False, "why": "fake mode", "seconds": 0.0}
    t0 = time.time()
    import verifier as V
    from train_lora import ACTIVE, BASE, BASE_REVISION, prompt_ids
    if FRONT[0] is None or FRONT[0][2] != r["adapter"]:
        FRONT[0] = None
        free_tts()
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(r["adapter"])
        tok.padding_side = "left"
        tok.pad_token = tok.pad_token or tok.eos_token
        m = AutoModelForCausalLM.from_pretrained(qwen_snapshot(BASE, BASE_REVISION), dtype=DTYPE,
                                                 device_map={"": 0} if GPU else None)
        m = PeftModel.from_pretrained(m, r["adapter"]).merge_and_unload().eval()
        sp = Path(r["adapter"]) / "system_prompt.txt"   # as infer_frontend.py: the prompt the adapter was trained with
        if sp.exists():
            ACTIVE[0] = sp.read_text(encoding="utf-8")
        V.TRANSLIT[0] = "romanised Hindi" in ACTIVE[0]
        FRONT[0] = (tok, m, r["adapter"])
        print(f"loaded the Part 3 frontend on {DEV} in {time.time() - t0:.1f}s", file=sys.stderr)
    tok, m, _ = FRONT[0]
    ids = prompt_ids(tok, raw, pair)
    if not isinstance(ids, list):   # transformers 5 returns a BatchEncoding from apply_chat_template(tokenize=True)
        ids = ids["input_ids"]
    max_new = min(1024, 4 * len(tok(raw)["input_ids"]) + 64)   # infer_frontend.py's limit
    with torch.no_grad():
        gen = m.generate(input_ids=torch.tensor([ids]).to(m.device),
                         attention_mask=torch.ones(1, len(ids), dtype=torch.long).to(m.device),
                         max_new_tokens=max_new, do_sample=False, pad_token_id=tok.pad_token_id,
                         eos_token_id=tok.eos_token_id)
    out = tok.decode(gen[0, len(ids):], skip_special_tokens=True).strip()
    final, ok, why = V.verified(raw, out, L)
    if not GPU:   # free ~6 GB; reloading takes about 20 s
        FRONT[0] = None
        gc.collect()
    return {"rewrite": final, "model_rewrite": out, "verified": bool(ok), "why": why,
            "seconds": round(time.time() - t0, 1)}


# ------------------------------------------------------------------ Part 4: our evaluator vs the baseline evaluator
def op_part4(r):
    items, systems = r["items"], r["systems"]
    if not items or any(it["lang"] not in ("hi", "ta") for it in items):
        raise ValueError("Part 4 scores Hindi and Tamil clips only.")
    if not set(systems) <= {"ours", "baseline"}:
        raise ValueError(f"Unknown Part 4 system in {systems}.")
    if a.fake:
        return {"scores": {s: {it["clip_id"]: {"naturalness": 3.0, "pronunciation": 3.0, "speaker_similarity": 0.5}
                               for it in items} for s in systems}, "seconds": {s: 0.0 for s in systems}}
    free_tts()
    FRONT[0] = None
    release_whisper()
    key = hashlib.sha1(json.dumps([items, r["enroll"]], sort_keys=True).encode()).hexdigest()[:12]
    d = OUT / "part4" / key
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "audio_path", "language", "text", "reference_audio_path", "target_word", "contrast"])
        for it in items:
            w.writerow([it["clip_id"], it["path"], {"hi": "Hindi", "ta": "Tamil"}[it["lang"]], it["text"],
                        r["enroll"], "", ""])
    env = dict(os.environ)
    env.setdefault("TORCH_HOME", str(Path(env.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "torch"))
    py = os.environ.get("DEMO_PART4_PY") or sys.executable
    scores, secs = {}, {}
    for s in systems:
        t0 = time.time()
        out = d / f"{s}.csv"
        p = subprocess.run([py, "-I", str(Path(__file__).with_name("part4_runner.py")), a.frozen, "--manifest",
                            str(d / "manifest.csv"), "--out", str(out), "--system", s, "--seed", "0"],
                           stdout=sys.stderr, stderr=sys.stderr, env=env)
        if p.returncode != 0 or not out.exists():
            raise RuntimeError(f"Part 4 evaluator ({s}) failed with exit code {p.returncode}; see the worker log.")
        scores[s] = {}
        for row in csv.DictReader(open(out, encoding="utf-8")):
            scores[s].setdefault(row["clip_id"], {})[row["criterion"]] = round(float(row["score"]), 4)
        secs[s] = round(time.time() - t0, 1)
    return {"scores": scores, "seconds": secs}


OPS = {"ping": lambda r: {"fake": a.fake, "loaded": list(TTS)}, "prompt": op_prompt, "synth": op_synth,
       "score": op_score, "frontend": op_frontend, "part4": op_part4}
print("worker ready" + (" (fake)" if a.fake else ""), file=sys.stderr)
for line in sys.stdin:
    if not line.strip():
        continue
    try:
        req = json.loads(line)
        res = {"ok": True, **OPS[req["op"]](req)}
    except Exception as ex:  # report and keep serving
        traceback.print_exc()
        res = {"ok": False, "error": str(ex) if isinstance(ex, ValueError) else f"{type(ex).__name__}: {ex}"}
    PROTO.write(json.dumps(res, ensure_ascii=False) + "\n")
