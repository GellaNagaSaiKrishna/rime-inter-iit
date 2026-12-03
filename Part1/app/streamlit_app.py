"""
Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1 (Maithili)
Streamlit Annotation Lab — Simplified Internal Quality Platform
"""

import sys
import os
from pathlib import Path

# Ensure project root (containing 'app' and 'src') is on sys.path regardless of working directory
_app_dir = Path(__file__).resolve().parent
_project_root = _app_dir.parent
_repo_root = _project_root.parent

for _p in [str(_project_root), str(_repo_root)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
import pandas as pd

from app.database.connection import get_db, DEFAULT_SQLITE_PATH
from app.database.repository import AnnotationRepository
from app.services.assignment_service import AssignmentService
from app.components.audio_player import render_audio_player
from app.components.annotation_form import render_annotation_form
from src.annotation.metrics import compute_annotation_statistics
from src.annotation.rubric import OverallCorrectness
from app.utils.export import reviews_to_csv_bytes, reviews_to_json_bytes

# Page configuration
st.set_page_config(
    page_title="Maithili Annotation Lab",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Canonical active batch for native annotation queue
ACTIVE_BATCH_ID = "batch1"

# Initialize persistence
db = get_db()
repo = AnnotationRepository(db)
assignment_service = AssignmentService(repo)

# Automatically populate initial Baseline Audit sample (200 clips) if not loaded yet
batch1_count = repo.get_total_clip_count(ACTIVE_BATCH_ID)
if batch1_count == 0:
    assignment_service.load_batch_from_csv(sample_group=ACTIVE_BATCH_ID)
    batch1_count = repo.get_total_clip_count(ACTIVE_BATCH_ID)

# Sidebar Navigation (Zero login or password barriers)
st.sidebar.title("🎙️ Maithili Quality Lab")
st.sidebar.caption("Track 1 Part 1 — Internal Baseline Audit")

view = st.sidebar.radio(
    "Select Workspace:",
    ["🎧 Annotation Lab", "📊 Researcher Dashboard", "📖 Orthography Guide"]
)

st.sidebar.markdown("---")
st.sidebar.markdown(f"**Active Queue:** Baseline Audit — 200 clips")

batch_meta = repo.get_batch(ACTIVE_BATCH_ID)
if batch_meta:
    with st.sidebar.expander("ℹ️ Active Batch Details", expanded=False):
        st.caption(f"**Sample Name:** {batch_meta.get('sample_name', 'Baseline Audit — 200 clips')}")
        st.caption(f"**Audit Role:** Internal baseline audit")
        st.caption(f"**Source File:** `{batch_meta.get('source_file')}`")
        st.caption(f"**Sample Size:** {batch_meta.get('sample_size')} clips")
        st.caption(f"**Seed:** `{batch_meta.get('seed')}`")
        st.caption(f"**Method:** {batch_meta.get('sampling_method')}")
        st.caption(f"**Manifest Hash:** `{batch_meta.get('manifest_hash', '')[:12]}...`")

st.sidebar.markdown(
    f"**Database Location:**\n`{db.get_db_path() or 'PostgreSQL'}`"
)


# ==============================================================================
# VIEW 1: ANNOTATION LAB
# ==============================================================================
if view == "🎧 Annotation Lab":
    st.title("🎧 Native Speaker Annotation Lab")
    st.caption("Verbatim transcription, audio cleanliness, and language purity verification.")

    total_clips = repo.get_total_clip_count(ACTIVE_BATCH_ID)
    if total_clips == 0:
        st.warning("No audio clips found in Baseline Audit.")
        if st.button("📥 Load 200 Clips from internal_review_sample_baseline_seed42.csv"):
            assignment_service.load_batch_from_csv(sample_group=ACTIVE_BATCH_ID)
            st.rerun()
        st.stop()

    # Resume from first pending (unannotated) clip upon restart
    if "clip_index" not in st.session_state:
        st.session_state["clip_index"] = repo.get_first_pending_index(ACTIVE_BATCH_ID)

    # Keep clip_index within bounds [1, total_clips]
    st.session_state["clip_index"] = max(1, min(st.session_state["clip_index"], total_clips))
    current_idx = st.session_state["clip_index"]

    # Navigation Controls Bar
    col_nav1, col_nav2, col_nav3 = st.columns([1, 3, 1])
    with col_nav1:
        if st.button("◀ Previous Clip", disabled=(current_idx <= 1), use_container_width=True):
            st.session_state["clip_index"] = current_idx - 1
            st.rerun()

    with col_nav3:
        if st.button("Next Clip ▶", disabled=(current_idx >= total_clips), use_container_width=True):
            st.session_state["clip_index"] = current_idx + 1
            st.rerun()

    with col_nav2:
        jump_idx = st.selectbox(
            "Jump to Clip:",
            options=list(range(1, total_clips + 1)),
            index=current_idx - 1,
            format_func=lambda i: f"Clip #{i} of {total_clips}",
            label_visibility="collapsed"
        )
        if jump_idx != current_idx:
            st.session_state["clip_index"] = jump_idx
            st.rerun()

    # Retrieve current clip data
    clip = repo.get_clip_by_sequence(current_idx, sample_group=ACTIVE_BATCH_ID)
    if not clip:
        st.error(f"Failed to load clip #{current_idx}.")
        st.stop()

    token = clip["blind_clip_token"]
    pair_id = clip["pair_id"]
    transcript = clip["transcript"]
    audio_sha256 = clip["audio_sha256"]
    duration = clip.get("duration_sec")
    status = clip.get("status", "pending")
    current_rev = clip.get("current_review")

    st.markdown("---")

    # Header with simple clip token & status badge
    status_badge = "🟢 Completed" if status == "completed" else "🟡 Pending Evaluation"
    col_hdr1, col_hdr2 = st.columns([3, 1])
    with col_hdr1:
        st.markdown(f"### Clip #{current_idx} of {total_clips} — Identifier: `{token}`")
    with col_hdr2:
        st.markdown(f"**Status:** {status_badge}")

    if current_rev:
        st.info(
            f"ℹ️ **Existing Annotation:** Recorded as **{current_rev['overall_correctness']}** "
            f"(Confidence: {current_rev['confidence_score']}/5). "
            "Modifying and saving will record an updated revision while preserving full audit history."
        )

    # 1. Audio Playback (Gated by real audio availability)
    audio_available = render_audio_player(audio_sha256, duration)

    # 2. Original Transcript Display
    st.markdown("#### 📜 Original Supplied Transcript")
    st.markdown(
        f"""
        <div style="background-color: #f8f9fa; color: #1e1e1e; padding: 18px; border-radius: 8px; border-left: 6px solid #1f77b4; font-size: 1.35rem; font-family: 'Nirmala UI', 'Devanagari MT', sans-serif; line-height: 1.6;">
            {transcript}
        </div>
        """,
        unsafe_allow_html=True
    )
    st.markdown("<br>", unsafe_allow_html=True)

    # 3. Annotation Form Submission Callback
    def handle_submit(form_data):
        try:
            res = repo.submit_annotation(
                pair_id=pair_id,
                blind_clip_token=token,
                transcript_correctness=form_data["transcript_correctness"],
                error_categories=form_data["error_categories"],
                audio_quality=form_data["audio_quality"],
                language_identification=form_data["language_identification"],
                confidence_score=form_data["confidence_score"],
                dialectal_variation=form_data["dialectal_variation"],
                orthography_issue=form_data["orthography_issue"],
                requires_second_review=form_data["requires_second_review"],
                notes=form_data["notes"],
                review_duration_sec=0.0
            )
            st.success(f"✅ Saved annotation for `{token}`! Derived Outcome: **{res['overall_correctness']}**")
            # Advance to next clip automatically if not at the end
            if current_idx < total_clips:
                st.session_state["clip_index"] = current_idx + 1
            st.rerun()
        except Exception as e:
            st.error(f"Failed to record annotation: {e}")

    # Render Evaluation Rubric Form
    render_annotation_form(
        blind_clip_token=token,
        on_submit=handle_submit,
        audio_available=audio_available,
        default_values=current_rev
    )


# ==============================================================================
# VIEW 2: RESEARCHER DASHBOARD
# ==============================================================================
elif view == "📊 Researcher Dashboard":
    col_dash_title, col_dash_filter = st.columns([3, 2])
    with col_dash_title:
        st.title("📊 Researcher Dashboard & Analytics")
        st.caption("Internal review progress, error breakdown, precision bounds, and export.")
    with col_dash_filter:
        dataset_options = ["Baseline Audit — 200 clips", "Pilot (25 clips)", "All Batches Combined"]
        selected_dataset = st.selectbox(
            "Audit Dataset Scope:",
            options=dataset_options,
            index=0,
            help="Select which sample dataset to evaluate and export."
        )

    selected_sample_group = {
        "Baseline Audit — 200 clips": "batch1",
        "Pilot (25 clips)": "pilot",
        "All Batches Combined": None
    }[selected_dataset]

    st.info(
        "ℹ️ **Audit Protocol Clarification:** This is an **Internal Baseline Audit** of 200 clips drawn from the "
        "original baseline manifest. It is **NOT** the official evaluation dataset or official evaluation result. "
        "The competition organisers conduct the official evaluation independently under the Rime Problem Statement protocol. "
        "Any filtered candidate dataset will require its own independently sampled evaluation batch. "
        "Pilot exploration and baseline audit metrics remain strictly isolated."
    )

    metrics = repo.get_summary_metrics(sample_group=selected_sample_group)
    t_clips = metrics["total_clips"]
    c_clips = metrics["completed_clips"]
    p_clips = metrics["pending_clips"]
    r_count = metrics["revision_count"]
    outcomes = metrics.get("outcomes", {})

    # Top KPI Metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Clips", t_clips)
    with col2:
        st.metric("Completed Clips", c_clips)
    with col3:
        st.metric("Pending Clips", p_clips)
    with col4:
        st.metric("Revisions Saved", r_count)

    st.markdown("---")

    # Precision Bounds Calculation
    outcome_enums = []
    for k, v in outcomes.items():
        try:
            outcome_enums.extend([OverallCorrectness(k)] * v)
        except Exception:
            pass

    stats = compute_annotation_statistics(outcome_enums)

    st.subheader("📈 Internal Precision Metrics")
    st.info(
        "ℹ️ **Precision Bounds:** These are internal audit metrics across evaluated clips. "
        "Do not report unweighted values as population precision if drawn via disproportionate stratification."
    )

    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
    with col_s1:
        st.metric("Pessimistic Precision", f"{stats['pessimistic_precision'] * 100:.1f}%", help="Treats Uncertain as failure")
    with col_s2:
        st.metric("Optimistic Precision", f"{stats['optimistic_precision'] * 100:.1f}%", help="Treats Uncertain as passing")
    with col_s3:
        st.metric("Resolved Precision", f"{stats['resolved_precision'] * 100:.1f}%", help="Evaluates resolved clips only")
    with col_s4:
        st.metric("Uncertainty Rate", f"{stats['uncertainty_rate_pct']:.1f}%", help="Uncertain / Total * 100")

    # Outcomes Breakdown
    st.markdown("#### Outcome Breakdown")
    col_o1, col_o2, col_o3, col_o4 = st.columns(4)
    with col_o1:
        st.markdown(f"🟢 **Correct (Pass):** {stats['correct_count']}")
    with col_o2:
        st.markdown(f"🔴 **Incorrect (Fail):** {stats['incorrect_count']}")
    with col_o3:
        st.markdown(f"🟠 **Mixed Language:** {stats['mixed_language_count']}")
    with col_o4:
        st.markdown(f"🔵 **Uncertain:** {stats['uncertain_count']}")

    st.markdown("---")

    # Export Area
    st.subheader(f"💾 Export & Backup Data ({selected_dataset})")
    all_reviews = repo.export_reviews(sample_group=selected_sample_group)

    file_suffix = f"_{selected_sample_group}" if selected_sample_group else "_all"

    col_exp1, col_exp2, col_exp3 = st.columns(3)
    with col_exp1:
        if all_reviews:
            csv_data = reviews_to_csv_bytes(all_reviews)
            st.download_button(
                label=f"⬇️ Download Annotations (CSV)",
                data=csv_data,
                file_name=f"maithili_annotations{file_suffix}.csv",
                mime="text/csv",
                use_container_width=True
            )
        else:
            st.button(f"⬇️ Download Annotations (CSV)", disabled=True, use_container_width=True)

    with col_exp2:
        if all_reviews:
            json_data = reviews_to_json_bytes(all_reviews)
            st.download_button(
                label=f"⬇️ Download Annotations (JSON)",
                data=json_data,
                file_name=f"maithili_annotations{file_suffix}.json",
                mime="application/json",
                use_container_width=True
            )
        else:
            st.button(f"⬇️ Download Annotations (JSON)", disabled=True, use_container_width=True)

    with col_exp3:
        # SQLite Database File Direct Download
        db_path = db.get_db_path()
        if db_path and db_path.exists():
            with open(db_path, "rb") as f:
                db_bytes = f.read()
            st.download_button(
                label="💾 Backup SQLite DB File (.db)",
                data=db_bytes,
                file_name="annotation_lab_backup.db",
                mime="application/x-sqlite3",
                use_container_width=True
            )

    # Audio Storage & Cache Status
    with st.expander("📦 Audio Storage & Local Cache Status", expanded=False):
        from app.services.audio_service import get_audio_service, index_drive_folder
        audio_svc = get_audio_service()
        c_stats = audio_svc.get_cache_stats()
        indexed_files = repo.get_indexed_drive_file_count()

        col_c1, col_c2, col_c3 = st.columns(3)
        with col_c1:
            st.metric("Cached Audio Clips", f"{c_stats['file_count']} files")
        with col_c2:
            st.metric("Disk Cache Size", f"{c_stats['total_size_mb']} / {c_stats['max_size_mb']} MB")
        with col_c3:
            st.metric("Indexed Drive Files", f"{indexed_files} files")

        if st.button("🔄 Index Google Drive Metadata (Metadata Only)", help="Discovers Drive file IDs without downloading audio"):
            with st.spinner("Indexing Google Drive folder metadata..."):
                added = index_drive_folder(repo=repo)
                st.success(f"Indexed {added} Drive file mappings into local database.")
                st.rerun()

    st.markdown("---")

    # Review History & Revisions Table
    st.subheader(f"📜 Review History & Audit Log ({selected_dataset})")
    tab_active, tab_all_revs = st.tabs(["Active Reviews (Current)", "Full Revision History (Audit Trail)"])

    with tab_active:
        if all_reviews:
            df_active = pd.DataFrame(all_reviews)
            st.dataframe(df_active, use_container_width=True)
        else:
            st.caption(f"No annotations submitted yet for {selected_dataset}.")

    with tab_all_revs:
        all_rev_history = repo.get_all_revisions(sample_group=selected_sample_group)
        if all_rev_history:
            df_hist = pd.DataFrame(all_rev_history)
            st.dataframe(df_hist, use_container_width=True)
        else:
            st.caption("No revision history recorded.")


# ==============================================================================
# VIEW 3: ORTHOGRAPHY GUIDE
# ==============================================================================
elif view == "📖 Orthography Guide":
    st.title("📖 Maithili Orthography Standardization Reference")
    st.caption("Candidate guidelines and ratification status.")

    st.warning(
        "⚠️ **Status: All Proposed Rules Pending Native Speaker Review.**\n"
        "These conventions are candidate guidelines. Do NOT reject genuine regional dialect words "
        "merely because they differ from textbook standard spelling."
    )

    st.subheader("1. Nasalisation Conventions (Anusvara vs. Chandrabindu)")
    st.markdown(
        """
        - **Chandrabindu (`ँ`, Anunasika):** Vocalic nasalisation (`सँ`, `कहाँ`, `गाँव`, `हँसी`).
        - **Anusvara (`ं`):** True homorganic nasal consonant (`अंग`, `गंगा`, `सम्बन्ध`).
        - *Guideline:* Typographical Anusvara with top matras (`में`, `सं`) is accepted when pronunciation is unchanged.
        """
    )

    st.subheader("2. Sibilants (श / ष / स)")
    st.markdown(
        """
        - Spoken Maithili predominantly uses dental [s] (`स`).
        - *Guideline:* Accept both Tatsama (`देश`) and Tadbhava (`देस`) spellings if audio articulations match.
        """
    )

    st.subheader("3. Flaps & Liquids (ड़ / ढ़ vs. र / ढ)")
    st.markdown(
        """
        - Dialectal alternation exists (`बड़का` $\leftrightarrow$ `बरका`, `पेड़` $\leftrightarrow$ `पेर`).
        - *Guideline:* The transcript should match the actual phonetic sound articulated by the speaker.
        """
    )

    st.subheader("4. Native Speaker Ratification & Approval Table")
    ratification_data = [
        {"#": 1, "Topic": "Nasalisation", "Proposed Rule": "Typographical Anusvara accepted for Chandrabindu", "Status": "UNRESOLVED"},
        {"#": 2, "Topic": "Sibilants", "Proposed Rule": "Tatsama श/ष accepted alongside dental स", "Status": "UNRESOLVED"},
        {"#": 3, "Topic": "Flaps/Liquids", "Proposed Rule": "Spoken [ɽ] vs [r] must match transcript; dialectal forms tolerated", "Status": "UNRESOLVED"},
        {"#": 4, "Topic": "Verbal Glides", "Proposed Rule": "कएलक <-> कयलक <-> कैलक accepted if matching syllable", "Status": "UNRESOLVED"},
        {"#": 5, "Topic": "Postpositions", "Proposed Rule": "Detached writing preferred; joined accepted without penalty", "Status": "UNRESOLVED"},
        {"#": 6, "Topic": "Emphatic Clitics", "Proposed Rule": "Attached हमहि accepted alongside detached हम हि", "Status": "UNRESOLVED"},
        {"#": 7, "Topic": "Conjunctive Participle", "Proposed Rule": "Detached देखि कऽ preferred; देखि कय accepted", "Status": "UNRESOLVED"},
        {"#": 8, "Topic": "Mixed Utterances", "Proposed Rule": "Maithili grammar with English loan nouns classified as Maithili", "Status": "UNRESOLVED"},
        {"#": 9, "Topic": "Boundary Hindi", "Proposed Rule": "Mixing Hindi copula (है) with Maithili classified as Mixed", "Status": "UNRESOLVED"}
    ]
    st.dataframe(pd.DataFrame(ratification_data), use_container_width=True)
