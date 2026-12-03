"""Browse the FLEURS hi/ta/en test and dev splits downloaded by fetch_fleurs.sh, and our generated outputs.

FLEURS has no speaker ids: each row is one native speaker reading one sentence in one language. The same sentence id
is the same sentence in every language, so the viewer groups recordings by sentence id.
The "Generated" tab shows the 300-item dev set per enrolled speaker: enrollment, prompt window, and every system's
output with its scores from eval2.py (results/rebaseline/per_item.csv).

usage: uv run --with streamlit --with pandas streamlit run fleurs_viewer.py -- --root /mnt/HDD/rime/saikrishna/fleurs"""
import argparse
import json
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent.parent  # midterm phase-2/
ap = argparse.ArgumentParser()
ap.add_argument("--root", default="/mnt/HDD/rime/saikrishna/fleurs")
ap.add_argument("--gen", default="/mnt/HDD/rime/saikrishna/p2/gen", help="synth2.py output dir")
ap.add_argument("--results", default=str(HERE / "results" / "rebaseline"), help="eval2.py output dir")
ap.add_argument("--step3", default=str(HERE.parent / "step3"), help="listen_list.csv from triage.py; labels.csv goes here")
args = ap.parse_args()
ROOT, GEN, RES, STEP3 = Path(args.root), Path(args.gen), Path(args.results), Path(args.step3)
CATEGORIES = ["wrong language", "accent carried over", "specific mispronunciation", "identity drift",
              "content error (skipped / repeated / garbled words)", "prosody / naturalness", "audio artefact", "ok"]
LABEL_COLS = ["listener", "item_id", "system", "target_lang", "same_person", "pronunciation", "naturalness_1to5",
              "categories", "words_or_sounds", "note", "time"]
# systems in display order; "real" = the speaker's own recording (our 3 speakers only)
SYSTEMS = {"real": "Real recording", "omnivoice_k0": "OmniVoice (new baseline)", "inlp3_bo4": "Ours: INLP-3 + best-of-4",
           "baseline_k0": "maya2-native clone (old baseline)", "svara_k0": "svara-beta", "dheef5cl_k0": "dhee (char-length)",
           "dheef5_k0": "dhee (stock)"}
LANG_NAME = {"hi": "Hindi", "ta": "Tamil", "en": "English"}
LANGS = {"hi_in": "Hindi", "ta_in": "Tamil", "en_us": "English"}
COLS = ["sentence_id", "file", "transcript", "normalized", "chars", "samples", "gender"]
# the 10 sentences our dev set clones into (data/README.md)
TARGETS = {1660, 1669, 1676, 1677, 1679, 1687, 1692, 1698, 1700, 1703}


@st.cache_data
def load(split):
    """All rows of <lang>/<split>.tsv for the three languages, with duration and audio path."""
    dfs = []
    for l in LANGS:
        p = ROOT / l / f"{split}.tsv"
        if not p.exists():
            continue
        d = pd.read_csv(p, sep="\t", header=None, usecols=range(7), names=COLS, quoting=3)
        d["lang"] = l
        d["duration_s"] = (d["samples"] / 16000).round(1)
        d["gender"] = d["gender"].str.strip().str.lower()
        d["path"] = [str(ROOT / l / split / f) for f in d["file"]]
        dfs.append(d)
    return pd.concat(dfs, ignore_index=True)


@st.cache_data
def load_gen():
    """Dev manifest, per-item scores and prompt windows (each may be missing)."""
    man = pd.read_csv(HERE / "results" / "dev_manifest.csv", keep_default_na=False)
    sc = pd.read_csv(RES / "per_item.csv", keep_default_na=False) if (RES / "per_item.csv").exists() else pd.DataFrame()
    pr = json.load(open(GEN / "prompts.json", encoding="utf-8")) if (GEN / "prompts.json").exists() else {}
    return man, sc, pr


def show(r):
    """One recording: who, how long, transcript, audio player."""
    st.caption(f"{r.gender} · {r.duration_s} s · `{r.file}`")
    st.write(r.transcript)
    if Path(r.path).exists():
        st.audio(r.path)
    else:
        st.warning("audio file missing")


st.set_page_config(page_title="FLEURS viewer", layout="wide")


def _password():
    """VIEWER_PASSWORD from the environment, else from rime-inter-iit/.env; None means no password."""
    import os
    if os.environ.get("VIEWER_PASSWORD"):
        return os.environ["VIEWER_PASSWORD"]
    env = HERE.parent.parent / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        if line.startswith("VIEWER_PASSWORD="):
            return line.split("=", 1)[1].strip()
    return None


# Password gate: the clips include our own speakers' consented recordings, and the app may be reached through a
# public tunnel. Nothing below runs until the password is entered.
_pw = _password()
if _pw and not st.session_state.get("authed"):
    import hmac
    st.title("Part 2 listening viewer")
    entered = st.text_input("Password", type="password")
    if entered and hmac.compare_digest(entered, _pw):
        st.session_state.authed = True
        st.rerun()
    elif entered:
        st.error("Wrong password.")
    st.stop()
split = st.sidebar.radio("Split", ["test", "dev"], help="test: our dev-set speakers and sentences; dev: INLP training")
df = load(split)
if df.empty:
    st.error(f"No FLEURS files under {ROOT}. Run data/fetch_fleurs.sh first.")
    st.stop()
st.sidebar.write({LANGS[l]: int((df.lang == l).sum()) for l in LANGS} | {"sentences": df.sentence_id.nunique()})

# the labelling tab comes first, so the app opens on it
tab_mai, tab_listen, tab_sent, tab_lang, tab_gen = st.tabs(["Maithili A/B (Part 1)", "Listen & label (step 3)",
                                                            "By sentence (all languages)",
                                                    "By language", "Generated (our dev set)"])

with tab_sent:
    langs_per_id = df.groupby("sentence_id")["lang"].nunique()
    c1, c2 = st.columns([1, 2])
    only_all = c1.checkbox("Only sentences recorded in all 3 languages", True)
    only_targets = c1.checkbox("Only our 10 target sentences", False)
    query = c2.text_input("Search transcript (any language)")
    ids = sorted(langs_per_id.index)
    if only_all:
        ids = [i for i in ids if langs_per_id[i] == 3]
    if only_targets:
        ids = [i for i in ids if i in TARGETS]
    if query:
        hit = set(df[df.transcript.str.contains(query, case=False, regex=False)].sentence_id)
        ids = [i for i in ids if i in hit]
    if not ids:
        st.info("No sentence matches.")
    else:
        en = df[df.lang == "en_us"].drop_duplicates("sentence_id").set_index("sentence_id").transcript
        label = lambda i: f"{i}{' ★' if i in TARGETS else ''} · {str(en.get(i, ''))[:80]}"  # noqa: E731
        sid = st.selectbox(f"Sentence ({len(ids)})", ids, format_func=label)
        for col, l in zip(st.columns(3), LANGS):
            rows = df[(df.sentence_id == sid) & (df.lang == l)]
            col.subheader(f"{LANGS[l]} ({len(rows)})")
            with col:
                for r in rows.itertuples():
                    show(r)
                    st.divider()

with tab_lang:
    c1, c2, c3 = st.columns(3)
    l = c1.selectbox("Language", list(LANGS), format_func=LANGS.get)
    g = c2.multiselect("Gender", sorted(df.gender.unique()), default=sorted(df.gender.unique()))
    lo, hi = c3.slider("Duration (s)", 0.0, float(df.duration_s.max()), (0.0, float(df.duration_s.max())))
    sub = df[(df.lang == l) & df.gender.isin(g) & df.duration_s.between(lo, hi)].reset_index(drop=True)
    st.caption(f"{len(sub)} recordings · click a row to play it")
    ev = st.dataframe(sub[["sentence_id", "gender", "duration_s", "transcript"]], width="stretch",
                      hide_index=True, on_select="rerun", selection_mode="single-row", height=350)
    if ev.selection.rows:
        r = sub.iloc[ev.selection.rows[0]]
        show(r)
        others = df[(df.sentence_id == r.sentence_id) & (df.lang != l)]
        if len(others):
            st.markdown("**Same sentence in the other languages**")
            for col, o in zip(st.columns(max(len(others), 1)), others.itertuples()):
                with col:
                    st.markdown(f"*{LANGS[o.lang]}*")
                    show(o)

with tab_gen:
    man, sc, pr = load_gen()
    spk_info = man.drop_duplicates("speaker").set_index("speaker")
    lab = lambda s: (f"{s} · {spk_info.gender[s]} · enrolls in {LANG_NAME[spk_info.enroll_lang[s]]} · "  # noqa: E731
                     f"{'FLEURS' if spk_info.set[s] == 'fleurs' else 'our speaker'}")
    spk = st.selectbox("Enrolled speaker", list(spk_info.index), format_func=lab)

    # enrollment: the full clip, and the 5-10 s window every system was given as the voice prompt
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Full enrollment clip**")
        st.audio(spk_info.enroll_path[spk])
    with c2:
        p = pr.get(spk)
        if p:
            st.markdown(f"**Voice prompt given to every system** ({p['window'][0]}–{p['window'][1]} s)")
            st.audio(p["path"])
            st.caption(f"Whisper transcript used as the prompt text: {p['text']}")

    items = man[man.speaker == spk]
    tl = st.radio("Target language", sorted(items.target_lang.unique()), format_func=LANG_NAME.get, horizontal=True)
    items = items[items.target_lang == tl]
    iid = st.selectbox(f"Sentence ({len(items)})", list(items.item_id),
                       format_func=lambda i: f"{i} · {items.set_index('item_id').text[i][:90]}")
    it = items.set_index("item_id").loc[iid]
    st.markdown(f"**Text to say ({LANG_NAME[tl]}):** {it.text}")

    have = [s for s in SYSTEMS if (s == "real" and it.ref_path) or (s != "real" and (GEN / s / f"{iid}.wav").exists())]
    shown = st.multiselect("Systems", have, default=have, format_func=SYSTEMS.get)
    cols = st.columns(3)
    for k, s in enumerate(shown):
        with cols[k % 3]:
            st.markdown(f"**{SYSTEMS[s]}**")
            st.audio(it.ref_path if s == "real" else str(GEN / s / f"{iid}.wav"))
            row = sc[(sc.system == s) & (sc.item_id == iid)] if len(sc) else sc
            if len(row):
                r = row.iloc[0]
                wrong = r.detected_lang != tl
                st.caption(f"similarity {float(r.speaker_similarity):.3f} · CER {float(r.intelligibility):.3f} · "
                           f"heard as {'⚠️ ' if wrong else ''}{LANG_NAME.get(r.detected_lang, r.detected_lang)}"
                           f"{'' if r.errors == 'ok' else ' · ' + r.errors}")
                with st.expander("What Whisper heard"):
                    st.write(r.hyp)
            st.divider()

    # this speaker's averages over all their items, per system (same scores as above)
    if len(sc):
        st.markdown(f"**{spk}: average over all {int((man.speaker == spk).sum())} items**")
        sub = sc[(sc.speaker == spk) & sc.system.isin(list(SYSTEMS))].copy()
        sub["wrong_language"] = sub.detected_lang != sub.target_lang
        t = sub.groupby("system").agg(similarity=("speaker_similarity", "mean"), CER=("intelligibility", "mean"),
                                      wrong_language=("wrong_language", "sum"), items=("item_id", "count"))
        t = t.reindex([s for s in SYSTEMS if s in t.index]).rename(index=SYSTEMS).round(3)
        st.dataframe(t, width="stretch")

with tab_listen:
    # Blind labelling of the triage list: the reason a clip was picked and its scores stay hidden until this
    # listener has labelled it. Labels are appended to step3/labels.csv, one row per listener and clip.
    import csv as _csv
    import datetime as _dt
    LL, LAB = STEP3 / "listen_list.csv", STEP3 / "labels.csv"
    if not LL.exists():  # no st.stop() here: it would also blank the other tabs
        st.info(f"No listening list yet. Run Part-2/step3/triage.py first ({LL}).")
    ll = pd.read_csv(LL, keep_default_na=False) if LL.exists() else pd.DataFrame(columns=["target_lang", "item_id"])
    labels = pd.read_csv(LAB, keep_default_na=False) if LAB.exists() else pd.DataFrame(columns=LABEL_COLS)

    c1, c2 = st.columns(2)
    who = c1.text_input("Your name (labels are saved under it)").strip()
    lang_f = c2.radio("Language you will judge", ["hi", "ta", "en"], format_func=LANG_NAME.get, horizontal=True,
                      help="Judge only a language you speak natively")
    if not who:
        st.info("Enter your name to start.")
    else:
        todo = ll[ll.target_lang == lang_f].reset_index(drop=True)
        mine = labels[(labels.listener == who) & labels.item_id.isin(todo.item_id)]
        done = set(mine.item_id)
        st.progress(len(done) / max(len(todo), 1), text=f"{len(done)} of {len(todo)} {LANG_NAME[lang_f]} clips labelled")
        pos = [i for i, x in enumerate(todo.item_id) if x not in done]
        pick = st.selectbox("Clip", range(len(todo)), index=pos[0] if pos else 0,
                            format_func=lambda k: f"#{k + 1} {'✓' if todo.item_id[k] in done else '·'}")
        r = todo.iloc[pick]

        st.markdown(f"**Text to say ({LANG_NAME[r.target_lang]}):** {r.text}")
        a1, a2 = st.columns(2)
        with a1:
            st.markdown(f"**1. The speaker** (enrolled in {LANG_NAME[r.enroll_lang]})")
            st.audio(r.prompt_path)
            with st.expander("Full enrollment clip"):
                st.audio(r.enroll_path)
        with a2:
            st.markdown("**2. The clone speaking the text**")
            st.audio(r.wav_path)

        prev = mine[mine.item_id == r.item_id]
        with st.form(f"f_{who}_{r.item_id}", clear_on_submit=False):
            same = st.radio("Is it the same person?", ["yes", "somewhat", "no"], horizontal=True)
            pron = st.radio(f"Pronunciation, compared with a native {LANG_NAME[r.target_lang]} speaker",
                            ["native", "slightly accented", "strongly accented", "wrong sounds / words"], horizontal=True)
            nat = st.slider("Naturalness (1 = robotic, 5 = sounds like a real person)", 1, 5, 3)
            cats = st.multiselect("What goes wrong? (all that apply)", CATEGORIES)
            words = st.text_input("Which word or sound? (e.g. ழ said as ல in 'தமிழ்'; 'ख' said as 'क')")
            note = st.text_input("Note (optional)")
            if st.form_submit_button("Save and next" if prev.empty else "Save again (adds a new row)"):
                new = not LAB.exists()
                with open(LAB, "a", newline="", encoding="utf-8") as f:
                    w = _csv.writer(f)
                    if new:
                        w.writerow(LABEL_COLS)
                    w.writerow([who, r.item_id, r.system, r.target_lang, same, pron, nat, ";".join(cats) or "ok",
                                words, note, _dt.datetime.now().isoformat(timespec="seconds")])
                st.rerun()

        if not prev.empty:  # only after labelling: why it was picked, and what the automatic checks saw
            with st.expander("Automatic hints (shown after you labelled this clip)"):
                st.write({"picked because": r.reasons, "similarity": round(float(r.speaker_similarity), 3),
                          "Whisper CER": round(float(r.intelligibility), 3), "Whisper language": r.detected_lang,
                          "pronunciation vs same sentence (Part 4 GOP)": round(float(r.rel_gop), 2),
                          "UTMOS": round(float(r.utmos), 2)})
                st.markdown(f"**Whisper heard:** {r.hyp}  \n**MMS heard (no language model):** {r.mms_hyp}  \n"
                            f"**Words MMS missed:** {r.suspect_words or '—'}")
                if r.ref_path:
                    st.markdown("**Real recording of this speaker:**")
                    st.audio(r.ref_path)

    # step 3c: counts over all listeners
    if len(labels):
        st.divider()
        st.markdown("**Counts so far (all listeners)**")
        lb = labels.assign(categories=labels.categories.str.split(";")).explode("categories")
        lb = lb.merge(ll[["item_id", "enroll_lang"]], on="item_id", how="left")
        lb["pair"] = lb.enroll_lang.map(LANG_NAME) + " → " + lb.target_lang.map(LANG_NAME)
        st.dataframe(pd.crosstab(lb.categories, lb.pair, margins=True), width="stretch")

    # guide for listeners, always at the bottom of the labelling tab
    st.divider()
    st.markdown("### Guide")
    st.markdown("""
Compare with a **native speaker** of the target language. For English, an **Indian accent is fine**.

| Category | Means | Example |
|---|---|---|
| **Wrong language** | Spoken in another language's sounds | Tamil text read like English |
| **Accent carried over** | Right words, enrolled speaker's accent | ख → क (*khana* → *kana*); *school* → *iskool* |
| **Specific mispronunciation** | One sound wrong in a word | पल/फल; ड → ट; ழ → ல (*தமிழ்*); *பட்டம்* vs *படம்* |
| **Identity drift** | Stops sounding like the speaker | Voice or gender changes mid-clip |
| **Content error** | Words skipped, repeated, added or garbled | *"Everything in"* missing |
| **Prosody / naturalness** | Right words, unnatural delivery | Robotic, odd pauses, question sounds flat |
| **Audio artefact** | Problem in the sound itself | Clicks, buzz, cut-off ending |
| **ok** | Nothing wrong | Choose it alone |

In **"Which word or sound?"** write the word and what you heard, e.g. *"தமிழ்: ழ → ல"*.
""")

with tab_mai:
    # Blind A/B for the Part 1 voice-gain test: our system (OmniVoice fine-tuned on pipeline v1) vs the voice-gain
    # baseline (same recipe on the baseline manifest), plus a few vs stock OmniVoice. Which model is on which side is
    # random per pair and hidden; answers go to step3/maithili_ab.csv.
    import csv as _csv2
    import datetime as _dt2
    import zlib as _zlib
    MAI = Path("/mnt/HDD/rime/p1p2/eval_final")
    AB = STEP3 / "maithili_ab.csv"
    AB_COLS = ["listener", "pair_id", "a_model", "b_model", "native", "speaker", "note", "time"]
    sents = {r["sentence_id"]: r["text"] for r in _csv2.DictReader(open("/mnt/HDD/rime/p1p2/data/maithili_dev_sentences.csv",
                                                                         encoding="utf-8"))}
    pr = json.load(open(GEN / "prompts.json", encoding="utf-8")) if (GEN / "prompts.json").exists() else {}
    pairs = []
    for spk in ("A", "B", "C"):
        for k, sid in enumerate(sorted(sents)):
            for x, y in [("v1", "baseline")] + ([("v1", "stock")] if k < 4 else []):
                pid = f"{spk}_{sid}_{x}-{y}"
                if (MAI / x / f"{spk}_{sid}.wav").exists() and (MAI / y / f"{spk}_{sid}.wav").exists():
                    a_m, b_m = (x, y) if _zlib.crc32(pid.encode()) % 2 else (y, x)  # random, fixed side
                    pairs.append({"pair_id": pid, "spk": spk, "sid": sid, "a": a_m, "b": b_m})
    pairs.sort(key=lambda p: _zlib.crc32(p["pair_id"].encode()))  # shuffled order
    if not pairs:
        st.info("The Maithili clips are still being generated. Refresh in a few minutes.")
    else:
        ans = pd.read_csv(AB, keep_default_na=False) if AB.exists() else pd.DataFrame(columns=AB_COLS)
        who2 = st.text_input("Your name", key="mai_name").strip()
        if not who2:
            st.info("Enter your name to start. Please judge only if you speak Maithili natively.")
        else:
            done2 = set(ans[ans.listener == who2].pair_id)
            st.progress(len(done2) / len(pairs), text=f"{len(done2)} of {len(pairs)} pairs")
            left = [i for i, p in enumerate(pairs) if p["pair_id"] not in done2]
            k = st.selectbox("Pair", range(len(pairs)), index=left[0] if left else 0,
                             format_func=lambda i: f"#{i + 1} {'✓' if pairs[i]['pair_id'] in done2 else '·'}")
            p = pairs[k]
            st.markdown(f"**Sentence (Maithili):** {sents[p['sid']]}")
            if p["spk"] in pr:
                st.markdown("**The speaker** (their own voice):")
                st.audio(pr[p["spk"]]["path"])
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**A**")
                st.audio(str(MAI / p["a"] / f"{p['spk']}_{p['sid']}.wav"))
            with c2:
                st.markdown("**B**")
                st.audio(str(MAI / p["b"] / f"{p['spk']}_{p['sid']}.wav"))
            with st.form(f"mai_{who2}_{p['pair_id']}"):
                nat = st.radio("Which sounds more like a native Maithili speaker (not Hindi)?",
                               ["A much better", "A slightly better", "same", "B slightly better", "B much better"],
                               index=2, horizontal=True)
                spk_q = st.radio("Which sounds more like the speaker above?", ["A", "same", "B"], index=1, horizontal=True)
                note2 = st.text_input("Note (optional): e.g. a word that sounds Hindi")
                if st.form_submit_button("Save and next"):
                    new2 = not AB.exists()
                    with open(AB, "a", newline="", encoding="utf-8") as f:
                        w2 = _csv2.writer(f)
                        if new2:
                            w2.writerow(AB_COLS)
                        w2.writerow([who2, p["pair_id"], p["a"], p["b"], nat, spk_q, note2,
                                     _dt2.datetime.now().isoformat(timespec="seconds")])
                    st.rerun()
        if len(ans):  # summary, revealed only as counts per comparison
            st.divider()
            sc = {"A much better": 2, "A slightly better": 1, "same": 0, "B slightly better": -1, "B much better": -2}
            ans = ans.assign(score=ans.native.map(sc))
            ans["cmp"] = ans.pair_id.str.split("_").str[-1]
            ans["v1_native"] = [s if a == "v1" else -s for s, a in zip(ans.score, ans.a_model)]
            st.markdown("**Results so far** (native Maithili, from our system's side: +2 = much better)")
            st.dataframe(ans.groupby("cmp").v1_native.agg(["mean", "count"]).round(2), width="stretch")
