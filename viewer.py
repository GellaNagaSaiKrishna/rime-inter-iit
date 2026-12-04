"""Browse the Part 3 end-term outputs: input reply, our rewrite, the baseline's rewrite and both audio clips.

/mnt/HDD/rime/venvs/viewer/bin/streamlit run viewer.py --server.port 8599 --server.address 127.0.0.1
Not part of outputs.zip.
"""
import json
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
P3 = HERE / "outputs" / "part3"
LIVE = Path("/mnt/HDD/rime/p3run/eval")          # the running job, until its outputs are copied here


def load(name):
    for f in (P3 / name, LIVE / name):
        if f.exists():
            return {r["id"]: r for r in map(json.loads, f.open(encoding="utf-8")) if r}
    return {}


def wav_of(system, i):
    for d in (P3 / system, LIVE / "part3" / system):
        if (d / f"{i}.wav").exists():
            return str(d / f"{i}.wav")


st.set_page_config(page_title="Part 3 outputs", layout="wide")
system, baseline = load("system_rewrites.jsonl"), load("baseline_rewrites.jsonl")
ids = list(system)

st.title("Part 3 end-term outputs")
c1, c2, c3 = st.columns(3)
pair = c1.selectbox("Language pair", ["all", "hi-en", "ta-en"])
verified = c2.selectbox("Our rewrite", ["all", "model output kept", "rules fallback"])
query = c3.text_input("Search in the input")
shown = [i for i in ids
         if (pair == "all" or system[i]["pair"] == pair)
         and (verified == "all" or system[i]["verified"] == (verified == "model output kept"))
         and query.lower() in system[i]["raw"].lower()]
st.caption(f"{len(shown)} of {len(ids)} replies; baseline rewrites so far: {len(baseline)}")

for i in shown:
    s = system[i]
    st.markdown(f"### {i.replace('__', '/')}  ·  {s['pair']}")
    st.markdown(f"**Input:** {s['raw']}")
    left, right = st.columns(2)
    with left:
        st.markdown("**Ours**" + ("" if s["verified"] else f"  (rules fallback: {s['why']})"))
        st.write(s["rewrite"])
        if wav_of("system", i):
            st.audio(wav_of("system", i))
    with right:
        st.markdown("**Baseline (sarvam-m)**")
        b = baseline.get(i)
        st.write(b["rewrite"] if b else "not generated yet")
        if wav_of("baseline", i):
            st.audio(wav_of("baseline", i))
    st.divider()
