"""
Annotation Form Component
Renders the 3-state evaluation form, conditional error categories, observations,
real-time derived outcome, and navigation controls.
"""

import streamlit as st
from typing import Callable, Optional
from src.annotation.rubric import (
    TranscriptCorrectness,
    AudioQuality,
    LanguageID,
    OverallCorrectness,
    TranscriptErrorCategory,
    derive_overall_correctness
)


def render_annotation_form(
    blind_clip_token: str,
    on_submit: Callable,
    audio_available: bool = True,
    default_values: Optional[dict] = None
):
    """
    Renders the human annotation form with conditional error multi-select,
    real-time derived overall correctness indicator, and submission gating.
    """
    defaults = default_values or {}

    with st.form(key=f"form_{blind_clip_token}"):
        st.markdown("### 📝 Evaluation Rubric")

        # Criterion A: Transcript Correctness
        st.markdown("##### 1. Transcript Correctness")
        st.caption("Does the text match the spoken audio verbatim?")
        t_options = [TranscriptCorrectness.CORRECT, TranscriptCorrectness.INCORRECT, TranscriptCorrectness.UNCERTAIN]
        t_labels = [opt.label for opt in t_options]
        default_t_idx = 0
        if "transcript_correctness" in defaults:
            try:
                default_t_idx = [opt.value for opt in t_options].index(defaults["transcript_correctness"])
            except ValueError:
                default_t_idx = 0

        selected_t_label = st.radio(
            "Select Transcript Status:",
            options=t_labels,
            index=default_t_idx,
            horizontal=True,
            key=f"tc_{blind_clip_token}"
        )
        selected_t = t_options[t_labels.index(selected_t_label)]

        # Criterion B: Error Categories (Conditional on Incorrect or Uncertain)
        error_cats = []
        if selected_t in (TranscriptCorrectness.INCORRECT, TranscriptCorrectness.UNCERTAIN):
            st.markdown("##### 1.1 Error Categories (Select all that apply)")
            cat_options = [
                TranscriptErrorCategory.MISSING_WORDS,
                TranscriptErrorCategory.EXTRA_WORDS,
                TranscriptErrorCategory.SUBSTITUTED_WORDS,
                TranscriptErrorCategory.WORD_SEGMENTATION,
                TranscriptErrorCategory.ORTHOGRAPHY_SPELLING,
                TranscriptErrorCategory.OTHER
            ]
            cat_labels = [c.label for c in cat_options]
            
            # Map existing error category values to labels for default
            existing_cat_values = defaults.get("error_categories", [])
            default_cat_labels = []
            for c in cat_options:
                if c.value in existing_cat_values or c.name in existing_cat_values:
                    default_cat_labels.append(c.label)

            selected_cat_labels = st.multiselect(
                "Observed Error Types:",
                options=cat_labels,
                default=default_cat_labels,
                key=f"ec_{blind_clip_token}"
            )
            error_cats = [cat_options[cat_labels.index(lbl)].value for lbl in selected_cat_labels]

        st.markdown("---")

        # Criterion C: Audio Quality
        st.markdown("##### 2. Audio Quality")
        st.caption("Is speech clear and free from disruptive noise, harsh clipping, and cut-off speech?")
        a_options = [AudioQuality.CLEAN, AudioQuality.NOT_CLEAN, AudioQuality.UNCERTAIN]
        a_labels = [opt.label for opt in a_options]
        default_a_idx = 0
        if "audio_quality" in defaults:
            try:
                default_a_idx = [opt.value for opt in a_options].index(defaults["audio_quality"])
            except ValueError:
                default_a_idx = 0

        selected_a_label = st.radio(
            "Select Audio Quality:",
            options=a_labels,
            index=default_a_idx,
            horizontal=True,
            key=f"aq_{blind_clip_token}"
        )
        selected_a = a_options[a_labels.index(selected_a_label)]

        st.markdown("---")

        # Criterion D: Language Identification
        st.markdown("##### 3. Language Identification")
        st.caption("Is the spoken utterance Maithili, Hindi, or Mixed?")
        l_options = [
            LanguageID.MAITHILI,
            LanguageID.HINDI,
            LanguageID.MIXED,
            LanguageID.OTHER,
            LanguageID.UNCERTAIN
        ]
        l_labels = [opt.label for opt in l_options]
        default_l_idx = 0
        if "language_identification" in defaults:
            try:
                default_l_idx = [opt.value for opt in l_options].index(defaults["language_identification"])
            except ValueError:
                default_l_idx = 0

        selected_l_label = st.radio(
            "Select Language:",
            options=l_labels,
            index=default_l_idx,
            horizontal=True,
            key=f"li_{blind_clip_token}"
        )
        selected_l = l_options[l_labels.index(selected_l_label)]

        st.markdown("---")

        # Criterion E: Additional Observations
        st.markdown("##### 4. Additional Observations")
        col_obs1, col_obs2, col_obs3 = st.columns(3)
        with col_obs1:
            dialectal = st.checkbox(
                "Dialectal Variation",
                value=bool(defaults.get("dialectal_variation", False)),
                key=f"dv_{blind_clip_token}"
            )
        with col_obs2:
            ortho = st.checkbox(
                "Orthography Issue",
                value=bool(defaults.get("orthography_issue", False)),
                key=f"oi_{blind_clip_token}"
            )
        with col_obs3:
            second_rev = st.checkbox(
                "Requires 2nd Review",
                value=bool(defaults.get("requires_second_review", False)),
                key=f"sr_{blind_clip_token}"
            )

        notes = st.text_area(
            "Optional Notes:",
            value=defaults.get("notes", ""),
            placeholder="Dialectal context, correct transcription, or acoustic observations...",
            key=f"notes_{blind_clip_token}"
        )

        st.markdown("---")

        # Criterion F: Confidence Score
        st.markdown("##### 5. Confidence in Judgment")
        st.caption("Rate your confidence in your annotation judgment (1 = Very uncertain in judgment, 5 = Completely certain in judgment)")
        confidence = st.select_slider(
            "Confidence Level:",
            options=[1, 2, 3, 4, 5],
            value=int(defaults.get("confidence_score", 5)),
            key=f"conf_{blind_clip_token}"
        )

        # Real-time Derived Outcome Preview
        derived_outcome = derive_overall_correctness(selected_t, selected_a, selected_l)
        badge_color = {
            OverallCorrectness.CORRECT: "green",
            OverallCorrectness.INCORRECT: "red",
            OverallCorrectness.MIXED_LANGUAGE: "orange",
            OverallCorrectness.UNCERTAIN: "blue"
        }.get(derived_outcome, "gray")

        st.markdown(
            f"**Derived Overall Outcome (Read-Only):** :{badge_color}[**{derived_outcome.label}**]"
        )

        if not audio_available:
            st.error("⚠️ Submission blocked: Actual audio is required to annotate this clip.")
            submitted = st.form_submit_button("🚫 Submission Disabled (Missing Audio)", disabled=True, use_container_width=True)
        else:
            is_edit = bool(defaults)
            btn_label = "💾 Update Annotation (Save Revision)" if is_edit else "💾 Save Annotation & Proceed"
            submitted = st.form_submit_button(btn_label, use_container_width=True)
            if submitted:
                on_submit({
                    "transcript_correctness": selected_t.value,
                    "error_categories": error_cats,
                    "audio_quality": selected_a.value,
                    "language_identification": selected_l.value,
                    "dialectal_variation": dialectal,
                    "orthography_issue": ortho,
                    "requires_second_review": second_rev,
                    "notes": notes,
                    "confidence_score": confidence
                })
