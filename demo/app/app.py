"""Team 3089, Track 1: one page for all four parts, each next to its baseline.
  Part 1 (data)    our Maithili corpus from Vaani: the numbers, the filter rule, kept/dropped examples (text only), and
                   our held-out Maithili sentences as the text the voice reads
  Part 2 (voice)   the sentence and a Part 3 reply in one speaker's cloned voice: our OmniVoice fine-tune next to stock
                   OmniVoice and the voice-gain baseline (frozen synth2.py @ 43128ae, enrollment-mode prompt)
  Part 3 (frontend) our frontend run live on a reply (rules v3 instantly; model v5 + verifier when Part3/lora_out and
                   Qwen2.5-1.5B are on disk), next to the saved sarvam-m baseline rewrites
  Part 4 (judge)   the frozen Part4/evaluate.py scores the generated Hindi/Tamil reply clips, ours next to the baseline
                   evaluator (when its models are downloaded), plus its frozen dev results
Private tool: it clones real voices, so use only speakers who agreed, bind it to localhost and reach it through an
SSH tunnel. Never post the clips anywhere public. No Part 1 corpus audio is played or linked.

Heavy work runs in worker.py (the p2-omnivoice env); this page needs only streamlit (the server's `viewer` env has
it). data/parts.json (from make_part_data.py) holds the Part 1/3/4 numbers.

On the GPU server:
  cd <this folder>
  /mnt/HDD/rime/venvs/viewer/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8601
On your laptop:
  ssh -L 8601:localhost:8601 rime@<server>      then open http://localhost:8601
Paths default to the server layout; override with DEMO_REPO, DEMO_WORKER_PY, DEMO_V1, DEMO_VOICEGAIN, DEMO_OUT,
DEMO_SPEAKERS (a folder with enrollment.csv: speaker_id,enrollment_file,enrollment_language, e.g. our Part 2
test set's inputs/). UI test without a GPU: DEMO_APP_FAKE=1 streamlit run app.py (tones instead of speech).
Access controls for a shared deployment (all off by default):
  DEMO_APP_PASSWORD   the page asks for this password first
  DEMO_SPEAKER_ALLOW  comma-separated preset speakers to offer, by id or name (ids: A, B, C, part3)
  DEMO_ALLOW_UPLOAD=0 no uploaded voices, presets only
Limits: DEMO_MAX_CHARS (default 600 characters per text), DEMO_WORKER_TIMEOUT (default 900 s per request).
Part 3/4 paths: DEMO_LORA (default <repo>/Part3/lora_out, from bash Part3/fetch_adapter.sh); Part 4 models via
  python prefetch_models.py --part4; DEMO_PART4_PY runs Part 4 in another env (default the worker's Python)."""
import csv
import hashlib
import hmac
import importlib.util
import json
import os
import queue
import re
import subprocess
import sys
import threading
import zlib
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
LOCAL_REPO = HERE.parents[1]
FAKE = os.environ.get("DEMO_APP_FAKE") == "1"
PASSWORD = os.environ.get("DEMO_APP_PASSWORD", "")
ALLOW = {t.strip().lower() for t in os.environ.get("DEMO_SPEAKER_ALLOW", "").split(",") if t.strip()}
ALLOW_UPLOAD = os.environ.get("DEMO_ALLOW_UPLOAD", "1") != "0"
MAX_CHARS = int(os.environ.get("DEMO_MAX_CHARS", "600"))
# seconds per worker request; CPU runs (no server) load and generate much more slowly
TIMEOUT = float(os.environ.get("DEMO_WORKER_TIMEOUT", "900" if Path("/mnt/HDD/rime").exists() else "2400"))


def first_existing(*paths):
    return next((Path(p) for p in paths if p and Path(p).exists()), Path(paths[0]))


# Server layout when /mnt/HDD/rime exists; otherwise local (this repo): demo/.venv for the worker, checkpoints from
# Part-2/finetune/fetch_checkpoints.sh, outputs in demo/app/out, Hugging Face downloads in demo/.hf.
SERVER = Path("/mnt/HDD/rime").exists()
LOCAL_VENV = next((p for p in (HERE.parent / ".venv" / "Scripts" / "python.exe", HERE.parent / ".venv" / "bin" / "python")
                   if p.exists()), None)
LOCAL_CKPT = LOCAL_REPO / "Part-2" / "finetune" / "checkpoints"
CFG = {
    "repo": Path(os.environ.get("DEMO_REPO") or first_existing("/mnt/HDD/rime/vedant-repos/frozen", LOCAL_REPO)),
    "worker_python": os.environ.get("DEMO_WORKER_PY")
    or (sys.executable if FAKE else "/mnt/HDD/rime/venvs/p2-omnivoice/bin/python" if SERVER
        else str(LOCAL_VENV or sys.executable)),
    "v1": os.environ.get("DEMO_V1") or str(first_existing("/mnt/HDD/rime/p1p2/exp/v1/checkpoint-600",
                                                          LOCAL_CKPT / "v1" / "checkpoint-600")),
    "voicegain": os.environ.get("DEMO_VOICEGAIN") or str(first_existing("/mnt/HDD/rime/p1p2/exp/baseline/checkpoint-600",
                                                                        LOCAL_CKPT / "baseline" / "checkpoint-600")),
    "out": Path(os.environ.get("DEMO_OUT") or ("/mnt/HDD/rime/demo_app_out" if SERVER and not FAKE else HERE / "out")),
    "speakers": first_existing(os.environ.get("DEMO_SPEAKERS", ""),
                               LOCAL_REPO / "Part-2" / "part-2 submissions" / "test_set" / "part2" / "inputs"),
    "hf_home": os.environ.get("HF_HOME") or ("/mnt/HDD/rime/hf" if SERVER else str(HERE.parent / ".hf")),
}
SYSTEMS = {
    "v1": ("Ours", "OmniVoice fine-tuned on our Part 1 data (Part 2 system)"),
    "stock": ("Baseline", "stock OmniVoice c5fdb5cc (Part 2 baseline)"),
    "voicegain": ("Voice-gain baseline", "same recipe on the unfiltered Part 1 data (Part 1 baseline)"),
}
LANG_NAME = {"hi": "Hindi", "ta": "Tamil", "en": "English"}
LORA = Path(os.environ.get("DEMO_LORA") or CFG["repo"] / "Part3" / "lora_out")
QWEN = ("Qwen/Qwen2.5-1.5B-Instruct", "989aa7980e4cf806f80c7fef2b1adb7bc71aa306")   # Part3/train_lora.py BASE
PART4_MODELS = {   # what Part4/evaluate.py loads (ours and baseline), at the revisions in freeze.txt
    "facebook/mms-1b-all": ("3d33597edbdaaba14a8e858e2c8caa76e3cec0cd", "model.safetensors"),
    "facebook/wav2vec2-base": ("0b5b8e868dd84f03fd87d01f9c4ff0f080fecfe8", "pytorch_model.bin"),
    "speechbrain/spkrec-ecapa-voxceleb": ("0f99f2d0ebe89ac095bcc5903c4dd8f72b367286", "embedding_model.ckpt"),
    "openai/whisper-large-v3": ("06f233fe06e710322aca913c1bc4249a0d71fce1", "model.safetensors"),
    "microsoft/wavlm-base-plus-sv": ("feb593a6c23c1cc3d9510425c29b0a14d2b07b1e", "pytorch_model.bin"),
}


def hub_has(hub, repo, rev, filename):
    return (Path(hub) / f"models--{repo.replace('/', '--')}" / "snapshots" / rev / filename).exists()


def frontend_ready():
    """(available, why not) for our Part 3 model frontend: the adapter, and on a laptop the base model already on disk
    (the worker would otherwise download 3 GB in the middle of a demo)"""
    if FAKE:
        return True, ""
    if not (LORA / "adapter_model.safetensors").exists():
        return False, "adapter not found: run `bash Part3/fetch_adapter.sh` (or set DEMO_LORA)"
    hubs = [Path(CFG["hf_home"]) / "hub", Path.home() / ".cache" / "huggingface" / "hub"]
    if SERVER or any(hub_has(h, *QWEN, "model.safetensors") for h in hubs):
        return True, ""
    return False, "base model Qwen2.5-1.5B-Instruct is not downloaded"


def part4_ready():
    if FAKE:
        return True, ""
    hub = Path(CFG["hf_home"]) / "hub"
    missing = [repo for repo, (rev, f) in PART4_MODELS.items() if not hub_has(hub, repo, rev, f)]
    torch_home = Path(os.environ.get("TORCH_HOME") or Path(CFG["hf_home"]) / "torch")
    if not list((torch_home / "hub" / "checkpoints").glob("utmos22_strong*")):
        missing.append("UTMOS22")
    if missing:
        return False, f"models not downloaded ({', '.join(missing)}): run `python demo/app/prefetch_models.py --part4`"
    return True, ""


# ------------------------------------------------------------------ worker (p2-omnivoice env)
class Worker:
    """One synthesis process shared by all sessions. A lock serialises requests; if the process dies or hangs, it is
    stopped and started again on the next request, so the page recovers without a restart."""

    def __init__(self):
        CFG["out"].mkdir(parents=True, exist_ok=True)
        self.log_path = CFG["out"] / "worker.log"
        self.lock = threading.Lock()
        self.p, self.q, self.starts = None, None, 0

    def _start(self):
        env = dict(os.environ)
        if not FAKE:
            env.setdefault("HF_HOME", CFG["hf_home"])
            if SERVER and Path("/mnt/HDD/rime/tmp").exists():
                env.setdefault("TMPDIR", "/mnt/HDD/rime/tmp")
        cmd = [CFG["worker_python"], str(HERE / "worker.py"), "--frozen", str(CFG["repo"]), "--v1", CFG["v1"],
               "--voicegain", CFG["voicegain"], "--out", str(CFG["out"])] + (["--fake"] if FAKE else [])
        with open(self.log_path, "a", encoding="utf-8") as log:
            self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True,
                                      encoding="utf-8", bufsize=1, env=env)
        self.q = queue.Queue()
        threading.Thread(target=self._read, args=(self.p, self.q), daemon=True).start()
        self.starts += 1

    @staticmethod
    def _read(p, q):
        for line in p.stdout:
            q.put(line)
        q.put(None)   # end of output: the process stopped

    def _stop(self):
        if self.p is not None and self.p.poll() is None:
            self.p.kill()
            try:
                self.p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                pass

    def log_tail(self, n=25):
        if not self.log_path.exists():
            return ""
        return "\n".join(self.log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])

    def __call__(self, **req):
        with self.lock:
            if self.p is None or self.p.poll() is not None:
                self._start()
            try:
                self.p.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
                self.p.stdin.flush()
                line = self.q.get(timeout=TIMEOUT)
            except queue.Empty:
                self._stop()
                raise RuntimeError(f"The synthesis worker gave no answer in {TIMEOUT:.0f} s and was stopped. "
                                   f"It starts again on the next Generate.\n{self.log_tail(8)}")
            except OSError:
                line = None
            if line is None:
                self._stop()
                raise RuntimeError(f"The synthesis worker stopped. It starts again on the next Generate.\n"
                                   f"{self.log_tail()}")
        r = json.loads(line)
        if not r.pop("ok"):
            raise RuntimeError(r["error"])
        return r


@st.cache_resource
def worker():
    return Worker()


# ------------------------------------------------------------------ data
@st.cache_data
def maithili(repo):
    """our Part 1 held-out Maithili sentences (Part1/test_set): the 8 picked for the demo first, then the rest"""
    rows = list(csv.DictReader(open(HERE / "data" / "maithili_3089.csv", encoding="utf-8")))
    p = Path(repo) / "Part1" / "test_set" / "part1" / "inputs" / "sentences.csv"
    if p.exists():
        seen = {r["sentence_id"] for r in rows}
        rows += [{"sentence_id": f"3089__{r['sentence_id']}", "text": r["text"]}
                 for r in csv.DictReader(open(p, encoding="utf-8")) if f"3089__{r['sentence_id']}" not in seen]
    return rows


@st.cache_data
def replies(repo):
    p3 = Path(repo) / "Part3"
    rows = []
    for f, label in (("test_set/test_hi_en.jsonl", "test"), ("test_set/test_ta_en.jsonl", "test"),
                     ("dev_set/hi_en.jsonl", "dev"), ("dev_set/ta_en.jsonl", "dev")):
        if (p3 / f).exists():
            rows += [dict(json.loads(line), set=label) for line in open(p3 / f, encoding="utf-8") if line.strip()]
    rewrites = {}
    for f, key in (("model_rewrites.jsonl", "ours"), ("baseline_rewrites.jsonl", "baseline"),
                   ("test_model_rewrites.jsonl", "ours"), ("test_baseline_rewrites.jsonl", "baseline")):
        if (p3 / "outputs" / f).exists():
            for line in open(p3 / "outputs" / f, encoding="utf-8"):
                r = json.loads(line)
                rewrites.setdefault(r["id"], {})[key] = r["rewrite"].strip()
    return rows, rewrites


@st.cache_data
def parts():
    p = HERE / "data" / "parts.json"
    return json.load(open(p, encoding="utf-8")) if p.exists() else {}


@st.cache_resource
def rules_v3(repo):
    """our Part 3 rules frontend (Part3/rules_frontend.py, v3 = Tamil digit words in Tamil IDs). Pure regex and the
    standard library, so it runs here, in milliseconds; loaded by path, nothing else from Part3/ is imported."""
    p = Path(repo) / "Part3" / "rules_frontend.py"
    if not p.exists():
        return None
    spec = importlib.util.spec_from_file_location("p3_rules_frontend", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.ID_DIGIT_LANG["ta"] = "ta"
    return mod


def speaker_presets():
    """name -> (clip path, enrollment language, id), filtered by DEMO_SPEAKER_ALLOW"""
    P = {}
    d = CFG["speakers"]
    if (d / "enrollment.csv").exists():
        for r in csv.DictReader(open(d / "enrollment.csv", encoding="utf-8")):
            lang = r["enrollment_language"]
            P[f"Part 2 speaker {r['speaker_id']} ({LANG_NAME.get(lang, lang)} enrollment)"] = (
                str(d / r["enrollment_file"]), lang, r["speaker_id"])
    spk = CFG["repo"] / "Part3" / "dev_ref" / "spk.wav"
    if spk.exists():
        P["Part 3 reference speaker (Hindi, 9.7 s)"] = (str(spk), "hi", "part3")
    if ALLOW:
        P = {n: v for n, v in P.items() if v[2].lower() in ALLOW or n.lower() in ALLOW}
    return P


def seed_of(key):
    return zlib.crc32(key.encode()) % 2 ** 31   # the Part 2 seed rule (synth2.py), Part 3 uses it per reply id


def sha8(s):
    return hashlib.sha1(s.encode() if isinstance(s, str) else s).hexdigest()[:8]


def quote(text):
    """text as a markdown block quote, with markdown characters escaped"""
    esc = re.sub(r"([\\`*_{}\[\]<>#|~$])", r"\\\1", text)
    return "\n".join("> " + line for line in (esc.splitlines() or [""]))


# ------------------------------------------------------------------ page
st.set_page_config(page_title="Team 3089: Track 1 demo", layout="wide")
if PASSWORD and not st.session_state.get("authed"):
    st.title("Team 3089: Track 1 demo")
    pw = st.text_input("Password", type="password")
    if pw:
        if hmac.compare_digest(pw.encode(), PASSWORD.encode()):
            st.session_state["authed"] = True
            st.rerun()
        st.error("Wrong password.")
    st.stop()

P = parts()
p1 = P.get("part1", {})
fz = p1.get("frozen", {})
st.title("Team 3089 · Track 1: all four parts, each next to its baseline")
st.markdown(
    f"**Part 1 · Data.** Our pipeline filtered the Maithili part of Vaani down to "
    f"{fz.get('pairs', 4338):,} clean text-audio pairs ({fz.get('hours', 7.56)} h); the voice below was trained on them.  \n"
    "**Part 2 · Voice.** That OmniVoice fine-tune clones a consented speaker and reads Maithili, Hindi, Tamil or "
    "English, next to stock OmniVoice and the voice-gain baseline.  \n"
    "**Part 3 · Say it right.** Our frontend rewrites amounts, dates and IDs in mixed-language agent replies into words "
    "before the voice reads them, next to the sarvam-m baseline.  \n"
    "**Part 4 · Judge.** Our evaluator scores naturalness, pronunciation and speaker similarity, next to the baseline "
    "evaluator.")
st.caption("Only use speakers who agreed to have their voice cloned for this. Clips stay private.")
if FAKE:
    st.warning("Fake mode (DEMO_APP_FAKE=1): tones instead of speech and placeholder scores, for testing the page "
               "without models.")

presets = speaker_presets()
sources = (["Preset"] if presets else []) + (["Upload a clip"] if ALLOW_UPLOAD else [])
if not sources:
    st.error("No voice is available: DEMO_SPEAKER_ALLOW matches no preset speaker and uploads are off.")
    st.stop()

with st.sidebar:
    st.header("Part 2 · Speaker")
    src = st.radio("Voice source", sources, horizontal=True)
    enroll_path = None
    if src == "Preset":
        name = st.selectbox("Speaker", list(presets))
        enroll_path, enroll_lang, _ = presets[name]
    else:
        up = st.file_uploader("Enrollment clip (wav or flac, 5-30 s)", type=["wav", "flac"])
        enroll_lang = st.selectbox("Language spoken in the clip", list(LANG_NAME), format_func=LANG_NAME.get)
        if up is not None:
            data = up.getvalue()
            p = CFG["out"] / "uploads" / f"{sha8(data)}{Path(up.name).suffix.lower()}"
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.write_bytes(data)
            enroll_path = str(p)
    if enroll_path:
        st.audio(enroll_path)
    consent = st.checkbox("This speaker agreed to have their voice cloned for this use")
    st.header("Part 2 · Voices")
    # a fine-tune counts as present once its weights are on disk (stock OmniVoice downloads from the Hub on first use)
    have = {k: FAKE or k == "stock" or (Path(CFG[k]) / "model.safetensors").exists() for k in SYSTEMS}
    systems = [k for k in SYSTEMS
               if st.checkbox(f"{SYSTEMS[k][0]}: {SYSTEMS[k][1]}" + ("" if have[k] else " (checkpoint not found)"),
                              value=have[k] and k != "voicegain", disabled=not have[k])]
    if not all(have.values()):
        st.caption("Missing checkpoints: run `bash Part-2/finetune/fetch_checkpoints.sh` (or set DEMO_V1 / DEMO_VOICEGAIN).")
    st.header("Scores")
    score = st.checkbox("Part 2 check: Whisper-large-v3 CER and WavLM-SV similarity", value=False)
    p4_ok, p4_why = part4_ready()
    score4 = st.checkbox("Part 4: our evaluator vs the baseline evaluator (Hindi/Tamil reply clips)"
                         + ("" if p4_ok else " (models not found)"), value=False, disabled=not p4_ok)
    if not p4_ok:
        st.caption(f"Part 4 {p4_why}.")
    with st.expander("Paths"):
        st.code("\n".join(f"{k}: {v}" for k, v in CFG.items()) + f"\nlora: {LORA}")
speaker_sig = [enroll_path, enroll_lang]

RAW = "Raw reply"
tab_demo, tab1, tab3, tab4 = st.tabs(["Live demo", "Part 1 · Data", "Part 3 · Frontend", "Part 4 · Evaluator"])


def frontend_variants(row, raw, pair):
    """the texts the voice can read for one reply: raw, our frontend live (rules v3, and model v5 + verifier once
    run), and the saved rewrites of the frozen runs"""
    v = {RAW: raw} if raw else {}
    R = rules_v3(str(CFG["repo"]))
    if R is not None and raw:
        v["Ours, live: rules v3"] = R.rewrite(raw, pair[:2])
    fr = st.session_state.setdefault("front", {}).get((raw, pair))
    if fr:
        v["Ours, live: model v5 + verifier"] = fr["rewrite"]
    if row:
        saved = rewrites.get(row["id"], {})
        if "ours" in saved:
            v[f"Ours, saved {row['set']} run (model v5 + verifier)"] = saved["ours"]
        if "baseline" in saved:
            v[f"Baseline: sarvam-m, saved {row['set']} run"] = saved["baseline"]
    return v, fr


with tab_demo:
    st.caption("Part 1 gives the Maithili sentence, Part 3 the reply's spoken form, Part 2 the voice for both, "
               "Part 4 the scores. Pick a speaker in the sidebar, then press Generate.")
    left, right = st.columns(2)
    with left:
        st.subheader("Part 1 → Maithili sentence")
        mrows = maithili(str(CFG["repo"]))
        mtext_of = {r["sentence_id"]: r["text"] for r in mrows}
        opts = ["(type your own)"] + list(mtext_of)
        msel = st.selectbox("Our held-out Maithili sentences (Part1/test_set; not in the training data)", opts,
                            index=1 if mrows else 0,
                            format_func=lambda k: k if k == opts[0] else f"{k.split('__')[-1]}: {mtext_of[k]}")
        mpreset = mtext_of.get(msel, "")
        mtext = st.text_area("Text read aloud", mpreset, key=f"mtext_{msel}", height=110).strip()
        # the same item ID the end-term voice test used, so an unedited sentence gets the same seed
        mkey = f"voice/{msel}" if msel != opts[0] and mtext == mpreset else mtext
    with right:
        st.subheader("Part 3 → agent reply")
        rrows, rewrites = replies(str(CFG["repo"]))
        ids = ["(type your own)"] + [r["id"] for r in rrows]
        byid = {r["id"]: r for r in rrows}
        rsel = st.selectbox("Our Part 3 replies (test and dev sets)", ids, index=1 if rrows else 0,
                            format_func=lambda k: k if k == ids[0] else f"{k} [{byid[k]['set']}]: {byid[k]['text']}")
        row = byid.get(rsel)
        if row:
            pair, raw = row["pair"], row["text"]
        else:
            pair = st.selectbox("Language pair", ["hi-en", "ta-en"])
            raw = st.text_area("Raw reply (type or paste; amounts, dates and IDs as digits)", key="raw_own",
                               height=90).strip()
        rlang = "hi" if pair.startswith("hi") else "ta"
        variants, fr = frontend_variants(row, raw, pair)
        f_ok, f_why = frontend_ready()
        run_front = st.button("Run our frontend live: model v5 + verifier", disabled=not (f_ok and raw)
                              or len(raw) > MAX_CHARS, help="Qwen2.5-1.5B + our LoRA adapter, greedy; the verifier "
                              "keeps its output only if every fact is right, else rules v3 is used")
        if not f_ok:
            st.caption(f"Model frontend not available here: {f_why}. Rules v3 runs live below.")
        if run_front:
            try:
                with st.spinner("Our Part 3 frontend (about 45 s on a CPU, a second on a GPU)"):
                    st.session_state.setdefault("front", {})[(raw, pair)] = worker()(
                        op="frontend", text=raw, pair=pair, adapter=str(LORA))
                st.rerun()
            except Exception as ex:
                st.error(str(ex))
        if fr:
            st.caption(f"Model v5 output {'kept by the verifier' if fr['verified'] else 'rejected by the verifier (' + fr['why'] + '): rules v3 used'}"
                       f" · {fr['seconds']} s")
        vsel = st.radio("Text the voice reads", list(variants), horizontal=False) if variants else None
        rpreset = variants.get(vsel, "")
        rtext = st.text_area("Text read aloud", rpreset, key=f"rtext_{rsel}_{vsel}_{sha8(rpreset)}",
                             height=110).strip()
        rkey = rsel if row and vsel == RAW and rtext == rpreset else rtext
        if vsel == RAW:
            st.caption("The Part 2 voice has no text normaliser: digits, ₹ and IDs are read as written. "
                       "Pick one of our frontend's rewrites to hear what Part 3 gives the voice.")

    too_long = [n for n, t in (("Maithili sentence", mtext), ("Part 3 reply", rtext)) if len(t) > MAX_CHARS]
    ready = bool(consent and enroll_path and systems and (mtext or rtext) and not too_long)
    go = st.button("Generate", type="primary", disabled=not ready)
    if too_long:
        st.error(f"Too long for one clip: {', '.join(too_long)} (limit {MAX_CHARS} characters). Shorten the text.")
    if not consent:
        st.info("Tick the consent box in the sidebar to generate.")
    elif not enroll_path:
        st.info("Choose a speaker or upload a clip in the sidebar.")
    elif not systems:
        st.info("Choose at least one voice in the sidebar.")
    elif not (mtext or rtext):
        st.info("Type a sentence or a reply.")

    jobs = [(k, t, lang, key) for k, t, lang, key in (("mai", mtext, "mai", mkey), ("reply", rtext, rlang, rkey)) if t]
    if go:
        try:
            W = worker()
            with st.status("Generating", expanded=True) as status:
                if not SERVER and not FAKE:
                    st.caption("On a laptop CPU each clip takes 2-3 minutes; each one plays here as soon as it is "
                               "ready. Changing a setting stops the run (finished clips are kept).")
                st.write("Voice prompt: pause-bounded 5-10 s window of the clip + Whisper transcript")
                prompt = W(op="prompt", wav=enroll_path, lang=enroll_lang)
                res = {"prompt": prompt, "speaker": speaker_sig, "rows": {}}
                pkey = Path(prompt["path"]).stem    # clip hash + enrollment language
                for sysk in systems:   # grouped by system, so each model loads once
                    for kind, text, lang, key in jobs:
                        st.write(f"{SYSTEMS[sysk][0]}: {'Maithili sentence' if kind == 'mai' else 'Part 3 reply'}")
                        seed = seed_of(key)
                        r = W(op="synth", system=sysk, text=text, lang=lang, prompt_path=prompt["path"],
                              prompt_text=prompt["text"], seed=seed, name=f"{kind}_{pkey}_{sha8(text)}_{lang}_{seed}")
                        res["rows"].setdefault(kind, {"text": text, "lang": lang, "seed": seed, "clips": {}})["clips"][sysk] = r
                        st.session_state["res"] = res   # keep finished clips if the run is interrupted
                        st.audio(r["path"])
                        st.caption(f"{r['seconds']} s audio · generated in {r['gen_seconds']} s")
                if score:
                    st.write("Part 2 check: Whisper-large-v3 and WavLM-SV")
                    items = [(kind, s, c) for kind, row_ in res["rows"].items() for s, c in row_["clips"].items()]
                    sc = W(op="score", enroll=enroll_path,
                           items=[{"path": c["path"], "text": res["rows"][kind]["text"], "lang": res["rows"][kind]["lang"]}
                                  for kind, s, c in items])["items"]
                    for (kind, s, c), m in zip(items, sc):
                        c.update(m)
                    st.session_state["res"] = res
                reply = res["rows"].get("reply")
                if score4 and reply and reply["lang"] in ("hi", "ta"):
                    st.write("Part 4: our evaluator and the baseline evaluator (about 1 min per evaluator on a CPU)")
                    res["part4"] = W(op="part4", enroll=enroll_path, systems=["ours", "baseline"],
                                     items=[{"clip_id": f"reply_{s}", "path": c["path"], "lang": reply["lang"],
                                             "text": reply["text"]} for s, c in reply["clips"].items()])
                    st.session_state["res"] = res
                status.update(label="Done", state="complete", expanded=False)
            st.session_state["res"] = res
        except Exception as ex:
            st.error(str(ex))

    res = st.session_state.get("res")
    if res and res["speaker"] != speaker_sig:
        st.info("The speaker changed since the last run. Press Generate to hear this speaker.")
    elif res:
        p = res["prompt"]
        with st.expander(f"Voice prompt used: {p['window'][0]:.2f}-{p['window'][1]:.2f} s of a {p['enroll_seconds']} s clip",
                         expanded=False):
            st.audio(p["path"])
            st.write(p["text"])
        if p["enroll_seconds"] < 5:
            st.warning(f"The clip is {p['enroll_seconds']} s, shorter than the 5-10 s prompt window, so all of it is "
                       "used. Clones from short clips sound less like the speaker.")
        elif p["enroll_seconds"] > 30:
            st.caption(f"The clip is {p['enroll_seconds']} s; only the window above is used.")
        for kind, title in (("mai", "Part 1 → Maithili sentence, Part 2 voices"),
                            ("reply", "Part 3 → agent reply, Part 2 voices")):
            row_ = res["rows"].get(kind)
            if not row_:
                continue
            st.subheader(title)
            st.markdown(quote(row_["text"]))
            st.caption(f"language `{row_['lang']}` · seed {row_['seed']} · one generation per system, nothing picked")
            cols = st.columns(len(row_["clips"]))
            for col, (sysk, c) in zip(cols, row_["clips"].items()):
                with col:
                    st.markdown(f"**{SYSTEMS[sysk][0]}**  \n{SYSTEMS[sysk][1]}")
                    st.audio(c["path"])
                    st.caption(f"{c['seconds']} s audio · generated in {c['gen_seconds']} s")
                    if "asr" in c:
                        st.caption(f"Whisper heard: {c['asr']}")
                        if c.get("cer") is not None:
                            st.caption(f"CER {c['cer']:.3f} · similarity to enrollment {c['sim_enroll']:.3f}")
            if kind == "reply" and res.get("part4"):
                sc4 = res["part4"]["scores"]
                st.markdown("**Part 4 · scores for these clips**")
                table = []
                for crit in ("naturalness", "pronunciation", "speaker_similarity"):
                    for ev, label in (("ours", "our evaluator"), ("baseline", "baseline evaluator")):
                        if ev in sc4:
                            table.append({"criterion": crit.replace("_", " "), "evaluator": label,
                                          **{SYSTEMS[s][0]: sc4[ev].get(f"reply_{s}", {}).get(crit)
                                             for s in row_["clips"]}})
                st.dataframe(table, hide_index=True, width="stretch")
                st.caption("Compare the voices within a row: the two evaluators use different scales (naturalness: "
                           "ours predicts a 0-100 listener score, the baseline UTMOS 1-5; pronunciation 1-5, of which "
                           "only the order counts for ours; similarity: cosine to the enrollment clip). "
                           + " · ".join(f"{k}: {v} s" for k, v in res["part4"]["seconds"].items()))

with tab1:
    st.subheader("Part 1 · Data from almost nothing (Maithili)")
    if not p1:
        st.info("data/parts.json is missing: run `python demo/app/make_part_data.py`.")
    else:
        b = p1["baseline"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Clean pairs (ours)", f"{fz['pairs']:,}", f"of {b['pairs']:,} in the baseline", delta_color="off")
        c2.metric("Hours", f"{fz['hours']}", f"of {b['hours']}", delta_color="off")
        c3.metric("Speakers / districts", f"{fz['speakers']:,} / {fz['districts']}",
                  f"of {b['speakers']:,} / {b['districts']}", delta_color="off")
        au = p1["audit"]
        c4.metric("Listener-audited precision", f"{au['pipeline_precision']:.3f}",
                  f"baseline {au['baseline_precision']:.3f}", delta_color="off")
        st.markdown(
            f"Source: {p1['source']}. Our filter keeps a transcribed clip when its text has distinctive Maithili markers "
            "and no Hindi auxiliaries, or when the text is undetermined but clean, the audio does not sound Hindi and a "
            "speech recognizer agrees with the transcript; every kept clip must also have enough speech and no clipping. "
            f"It kept {p1['yield']:.0%} of the baseline's clips. Audit: {au['reviewed']} baseline pairs reviewed by "
            f"listeners; on the {au['retained']} that the filter keeps, precision is {au['pipeline_precision']:.3f} "
            f"(95% CI {au['pipeline_ci95'][0]:.3f}-{au['pipeline_ci95'][1]:.3f}) against {au['baseline_precision']:.3f} "
            "for the unfiltered baseline. The rule was tuned on these pairs, so this is optimistic.")
        with st.expander("The exact rule (OP2)"):
            st.code(p1["rule"], language="python")
        k, d = st.columns(2)
        with k:
            st.markdown("**Kept** (transcript · why)")
            st.dataframe([{"transcript": e["text"], "why kept": e["why"]} for e in p1["examples_kept"]],
                         hide_index=True, width="stretch")
        with d:
            st.markdown("**Dropped** (transcript · main reason)")
            st.dataframe([{"transcript": e["text"], "why dropped": e["why"]} for e in p1["examples_dropped"]],
                         hide_index=True, width="stretch")
        st.caption("Text only: the corpus recordings were collected for the event's dataset and are not played here. "
                   "The reasons are read from the rule's per-clip signals (Part1/outputs/pair_diagnostics.parquet).")
        wu = p1.get("with_untranscribed")
        st.markdown(
            f"**Manifests.** Frozen `{fz['file']}`: {fz['pairs']:,} pairs, {fz['hours']} h (sha256 `{fz['sha256'][:12]}…`), "
            "the data the Part 2 voice was fine-tuned on. The voice-gain baseline is the same recipe on the "
            f"{b['pairs']:,}-pair baseline manifest."
            + (f" With the untranscribed pool (Pipeline 2) added: `{wu['file']}`, {wu['pairs']:,} pairs, {wu['hours']} h."
               if wu else ""))
        st.markdown(f"**Sentences in the live demo.** Our {p1['held_out_sentences']} held-out Maithili sentences "
                    "(`Part1/test_set`), written by our team for the voice test; they are not in the training data. "
                    "Pick one in the Live demo tab to hear our voice next to the voice-gain baseline (Part 1's "
                    "baseline: the same training recipe on the unfiltered data).")

with tab3:
    st.subheader("Part 3 · Say it right: amounts, dates, IDs and names in mixed-language replies")
    st.markdown("`raw reply → our frontend → the Part 2 voice`. Our frontend is Qwen2.5-1.5B-Instruct with a LoRA "
                "adapter trained on 24,000 synthetic pairs; a verifier keeps its output only if no digits or symbols "
                "remain, every fact the rules read reliably matches, and 90% of the reply's own words are kept; "
                "otherwise rules v3 is used. The baseline is sarvam-m (24B, 4-bit) with the Appendix C prompt. "
                "Both are read by the same voice.")
    p3 = P.get("part3")
    if p3:
        st.dataframe([dict(zip(p3["cols"], r)) for r in p3["rows"]], hide_index=True, width="stretch")
        st.caption(f"{p3['note']} Source: {p3['source']}.")
    st.markdown("Try it in the **Live demo** tab: pick a reply (or type one), compare the raw reply, our frontend "
                "live (rules v3, and the model with the verifier) and the saved sarvam-m rewrite, then hear any of them "
                "in the cloned voice.")
    rrows_, rewrites_ = replies(str(CFG["repo"]))
    R = rules_v3(str(CFG["repo"]))
    if R is not None:
        with st.expander("All test and dev replies: raw, rules v3 (live), ours (saved), sarvam-m (saved)"):
            st.dataframe([{"id": r["id"], "raw": r["text"], "rules v3 (live)": R.rewrite(r["text"], r["pair"][:2]),
                           "ours (saved run)": rewrites_.get(r["id"], {}).get("ours", ""),
                           "sarvam-m (saved run)": rewrites_.get(r["id"], {}).get("baseline", "")} for r in rrows_],
                         hide_index=True, width="stretch")

with tab4:
    st.subheader("Part 4 · An automatic judge for Hindi and Tamil speech")
    p4 = P.get("part4")
    if p4:
        st.markdown(f"**Ours:** {p4['systems']['ours']}.  \n**Baseline:** {p4['systems']['baseline']}.")
        st.dataframe([dict(zip(p4["cols"], r)) for r in p4["rows"]], hide_index=True, width="stretch")
        st.caption(f"Precomputed development results of the frozen evaluator (higher is better). Source: {p4['source']}.")
    st.markdown("Live: tick **Part 4** under Scores in the sidebar, and the Hindi or Tamil reply clips you generate are "
                "scored by both evaluators (`Part4/evaluate.py --system ours` and `--system baseline`, unchanged). "
                "Part 4 covers Hindi and Tamil only, so the Maithili clips are not scored."
                + ("" if p4_ok else f"  \nNot available here: {p4_why}."))
