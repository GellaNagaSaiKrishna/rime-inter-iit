"""
Audio Player Component
Renders the actual audio player or displays a clear error if audio is missing.
"""

import streamlit as st
from typing import Optional
from app.services.audio_service import get_audio_service


def render_audio_player(audio_sha256: str, duration_sec: Optional[float] = None) -> bool:
    """
    Renders audio playback for a given audio hash.
    Returns True if audio is available, False if unavailable.
    """
    audio_service = get_audio_service()
    audio_bytes = audio_service.get_audio(audio_sha256)

    st.markdown("#### 🎧 Audio Playback")

    if audio_bytes:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.audio(audio_bytes, format="audio/wav")
        with col2:
            if duration_sec:
                st.caption(f"**Duration:** {duration_sec:.2f}s")
            st.caption("ℹ️ Use player menu (⋮) to adjust playback speed (`0.8x`, `1.0x`).")
        return True
    else:
        st.error(
            f"❌ **Audio Unavailable:** The actual audio file `{audio_sha256[:12]}...wav` was not found "
            "in the configured local audio directory or Google Drive folder.\n\n"
            "**Policy:** Synthetic audio is prohibited. You cannot submit an annotation without listening to the actual audio."
        )
        return False
