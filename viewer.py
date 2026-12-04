"""Browse the end-term outputs: the voice to clone, inputs, our outputs and the baseline's, side by side.

/mnt/HDD/rime/venvs/viewer/bin/streamlit run viewer.py --server.port 8599 --server.address 0.0.0.0
Not part of outputs.zip.
"""
import csv
import json
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
OUT = HERE / "outputs"
EVID = HERE / "evidence"
REL = Path("/home/rime/vedant/outputs")             # the released inputs
LIVE3 = Path("/mnt/HDD/rime/p3run/eval")            # Part 3 run in progress, until copied into outputs/


def jsonl(*files):
    for f in files:
        if f.exists():
            return {r["id"]: r for r in map(json.loads, f.open(encoding="utf-8")) if r}
    return {}


def first(*files):
    return next((str(f) for f in files if f.exists()), None)


def speaker_card(title, wav, lang, transcript):
    st.subheader(f"Voice to clone: {title}")
    st.caption(f"Enrollment language: {lang}")
    if wav:
        st.audio(wav)
    if transcript:
        st.markdown(f"**Prompt transcript (Whisper):** {transcript}")
    st.divider()


st.set_page_config(page_title="End-term outputs", layout="wide")
section = st.sidebar.radio("Section", ["Part 1: voice test", "Part 1: sampled pairs", "Part 3: replies"])

if section == "Part 1: voice test":
    st.title("Part 1: 30 Maithili sentences in the pooled speaker's voice")
    spk = next(csv.DictReader(open(REL / "part1" / "speaker.csv", encoding="utf-8-sig")))
    prompts = EVID / "part1" / "prompts_omnivoice_v1.json"
    p = json.load(open(prompts, encoding="utf-8")).get(spk["pooled_speaker_id"], {}) if prompts.exists() else {}
    speaker_card(spk["pooled_speaker_id"], str(REL / "part1" / spk["enrollment_audio"]), spk["enrollment_language"],
                 p.get("text", "") + (f"  (window {p['window'][0]}-{p['window'][1]} s)" if p.get("window") else ""))
    rows = list(csv.DictReader(open(REL / "part1" / "sentences.csv", encoding="utf-8-sig")))
    only = st.selectbox("Sentences", ["all", "scored for us", "our own (not scored for us)"])
    rows = [r for r in rows if only == "all" or (r["scored_for_you"] == "yes") == (only == "scored for us")]
    st.caption(f"{len(rows)} sentences")
    for r in rows:
        name = r["pooled_id"] + ".wav"
        st.markdown(f"### {r['pooled_id']}" + ("" if r["scored_for_you"] == "yes" else "  (our own, not scored for us)"))
        st.markdown(f"**Text:** {r['text']}")
        left, right = st.columns(2)
        with left:
            st.markdown("**Ours (OmniVoice fine-tuned on the pipeline manifest)**")
            f = OUT / "part1" / "voice" / "system" / name
            if f.exists():
                st.audio(str(f))
            else:
                st.write("missing")
        with right:
            st.markdown("**Voice-gain baseline (same recipe on the baseline manifest)**")
            f = OUT / "part1" / "voice" / "baseline" / name
            if f.exists():
                st.audio(str(f))
            else:
                st.write("missing")
        st.divider()

elif section == "Part 1: sampled pairs":
    st.title("Part 1: 200 + 200 sampled pairs (seed " + (REL / "SEED.txt").read_text().strip() + ")")
    pairs = list(csv.DictReader(open(OUT / "part1" / "pairs" / "part1_sampled_pairs.csv", encoding="utf-8")))
    c1, c2, c3 = st.columns(3)
    which = c1.selectbox("Pipeline", ["pipeline", "baseline"])
    query = c2.text_input("Search in the transcript")
    per = 20
    rows = [r for r in pairs if r["pipeline"] == which and query in r["transcript"]]
    pages = max(1, (len(rows) + per - 1) // per)
    page = c3.number_input(f"Page (of {pages})", 1, pages, 1)
    st.caption(f"{len(rows)} pairs")
    for r in rows[(page - 1) * per: page * per]:
        st.markdown(f"**{r['pair_id']}**")
        st.write(r["transcript"])
        st.audio(str(OUT / "part1" / "pairs" / r["audio_path"]))
        st.divider()

else:
    st.title("Part 3: replies read in the pooled speaker's voice")
    spk = next(csv.DictReader(open(REL / "part3" / "speaker.csv", encoding="utf-8-sig")))
    ref = json.load(open(first(EVID / "part3" / "ref.json", LIVE3 / "ref.json"), encoding="utf-8"))
    speaker_card(spk["pooled_speaker_id"], str(REL / "part3" / spk["enrollment_audio"]), spk["enrollment_language"],
                 ref.get("ref_text", ""))
    P3 = OUT / "part3"
    system = jsonl(EVID / "part3" / "system_rewrites.jsonl", LIVE3 / "system_rewrites.jsonl")
    baseline = jsonl(EVID / "part3" / "baseline_rewrites.jsonl", LIVE3 / "baseline_rewrites.jsonl")
    c1, c2, c3 = st.columns(3)
    pair = c1.selectbox("Language pair", ["all", "hi-en", "ta-en"])
    verified = c2.selectbox("Our rewrite", ["all", "model output kept", "rules fallback"])
    query = c3.text_input("Search in the input")
    shown = [i for i in system
             if (pair == "all" or system[i]["pair"] == pair)
             and (verified == "all" or system[i]["verified"] == (verified == "model output kept"))
             and query.lower() in system[i]["raw"].lower()]
    st.caption(f"{len(shown)} of {len(system)} replies; baseline rewrites so far: {len(baseline)}")
    for i in shown:
        s = system[i]
        st.markdown(f"### {i.replace('__', '/')}  ·  {s['pair']}")
        st.markdown(f"**Input:** {s['raw']}")
        left, right = st.columns(2)
        with left:
            st.markdown("**Ours**" + ("" if s["verified"] else f"  (rules fallback: {s['why']})"))
            st.write(s["rewrite"])
            w = first(P3 / "system" / (i.replace("__", "/") + ".wav"), LIVE3 / "part3" / "system" / f"{i}.wav")
            if w:
                st.audio(w)
        with right:
            st.markdown("**Baseline (sarvam-m)**")
            b = baseline.get(i)
            st.write(b["rewrite"] if b else "not generated yet")
            w = first(P3 / "baseline" / (i.replace("__", "/") + ".wav"), LIVE3 / "part3" / "baseline" / f"{i}.wav")
            if w:
                st.audio(w)
        st.divider()
