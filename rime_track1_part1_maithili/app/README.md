# Maithili Annotation Lab — Streamlit Application
## Rime Voice AI Challenge | Inter-IIT Tech Meet 15.0 | Track 1 Part 1

A simplified, streamlined internal human evaluation tool for the Rime Voice AI Challenge (Track 1 Part 1 — Maithili). Designed for direct operation by the researcher and native Maithili speaker without login, authentication, or account management overhead.

---

## 1. Quickstart (Local Execution)

From the project root:

```bash
cd rime_track1_part1_maithili
PYTHONPATH=. streamlit run app/streamlit_app.py
```

The application will:
1. Automatically initialize a persistent local SQLite database at `app/data/annotation_lab.db`.
2. Automatically load the initial 25 reproducible pilot clips from the baseline manifest if the database is empty.
3. Automatically resume from the first pending (unannotated) clip upon app launch.

---

## 2. Core Workspaces (Sidebar Navigation)

- 🎧 **Annotation Lab:**
  - Displays one clip at a time with simple identifier (`CLIP_XXXX`).
  - Plays actual audio (streams from local audio directory or configured Google Drive).
  - Displays original transcript exactly as supplied.
  - Evaluation form: Transcript correctness (3-state), Audio quality (3-state), Language ID (5-state), Error categories, Confidence (1-5), and Observations.
  - Live read-only derived overall correctness badge.
  - Previous / Next navigation controls.
  - Allows editing previously annotated clips (saved as an immutable revision with full audit history).
  - Automatically advances to next clip on save.
- 📊 **Researcher Dashboard:**
  - Total clips, completed clips, pending clips, and revision count.
  - Outcome breakdown: Correct (Pass), Incorrect (Fail), Mixed Language, and Uncertain.
  - Internal precision metrics: Pessimistic, Optimistic, Resolved, and Uncertainty rate.
  - One-click exports:
    - `⬇️ Download Annotations (CSV)`
    - `⬇️ Download Annotations (JSON)`
    - `💾 Backup SQLite DB File (.db)` (direct database snapshot download).
  - Complete review history and revision audit trail tables.
- 📖 **Orthography Guide:**
  - Candidate spelling guidelines (nasalisation, sibilants, flaps, Hindi-Maithili boundaries).
  - Formal native-speaker ratification and approval table (all marked `UNRESOLVED` pending native review).

---

## 3. Storage & Persistence

- **Database Engine:** SQLite (local operation).
- **Database Location:** `rime_track1_part1_maithili/app/data/annotation_lab.db`.
- **Durability:** Tables are created idempotently (`IF NOT EXISTS`). Restarting or reloading the application **never** resets or deletes existing annotations.
- **Revision History:** Revisions archive previous judgments (`is_current = 0`) while inserting updated records (`is_revision = 1`) linked via `previous_review_id`.

---

## 4. Audio Storage & Missing Audio Gating

- **Audio Providers:**
  - Searches local audio directories: `app/data/audio_store/`, `audio_store/`, `data/audio_store/`, or `/content/drive/.../audio_store/`.
  - Searches Google Drive if service account secrets are provided.
- **Strict Rule on Missing Audio:**
  - Synthetic audio is **prohibited**.
  - If the actual audio file is missing, the player displays a clear error and **blocks annotation submission** for that clip.

---

## 5. Deployment Preparation (Streamlit Community Cloud)

To run on Streamlit Community Cloud:
1. Set main file path: `rime_track1_part1_maithili/app/streamlit_app.py`.
2. If connecting an external PostgreSQL instance (e.g. Supabase or Neon), set `[postgres] url = "..."` in `.streamlit/secrets.toml`. Otherwise, local SQLite runs out-of-the-box.
3. If connecting Google Drive, configure `[gdrive]` secrets as documented in `.streamlit/secrets.toml.example`.
