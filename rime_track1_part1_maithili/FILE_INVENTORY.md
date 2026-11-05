# File Inventory — Rime Voice AI Challenge (Track 1 | Part 1 | Maithili)

This file tracks all key artifacts, their purpose, nature, and storage location across environments.

---

## 1. Local Repository Files (Environment A — Local Antigravity)

| File / Path | Nature | Purpose | Status |
| :--- | :--- | :--- | :--- |
| `PROJECT_STATE.md` | Core Memory | Tracks current stage, objectives, blockers, and next steps | Active |
| `DECISION_LOG.md` | Core Memory | Immutable record of technical and architectural decisions | Active |
| `EXPERIMENT_LOG.md` | Core Memory | Record of all experiments, benchmarks, and audits | Active |
| `FILE_INVENTORY.md` | Core Memory | Master registry of project files across environments | Active |
| `DATA_PROVENANCE.md`| Core Memory | Dataset lineage, license, transformations, and hashes | Active |
| `OPEN_QUESTIONS.md` | Core Memory | Pending questions, blockers, and required evidence | Active |
| `HANDOFF.md` | Core Memory | Session log and transition handoff notes | Active |
| `Rime.pdf` | Reference | Official problem statement & evaluation specification | Frozen Reference |
| `README.md` | Repository | High-level repo summary | Active |
| `commands.txt` | Configuration| Historical git config commands | Historical |
| `EVALUATION_REPORT.md`| Reference | Evaluation report on preliminary Kokoro-82M tests (Part 2/4) | Historical Reference |
| `report/track1_report.tex`| Documentation | Team technical report LaTeX source (contains reported Part 1 stats) | Active |
| `report/references.bib`| Documentation | Bibliography for team report | Active |
| `Part4/...` | Code / Reference | Implementation and evaluation code for Part 4 | In Branch/Main |
| `part1/__init__.py` | Package Code | Part 1 package initialization | Created |
| `part1/audit/stage0_baseline_audit.py` | Tooling | Read-only Stage 0 verification script for Colab | Created |
| `part1/notebooks/stage0_baseline_audit.ipynb` | Tooling | Interactive Colab notebook for Stage 0 verification | Created |

---

## 2. Google Drive / Colab Workspace Files (Environment B & C)

| File / Directory | Nature | Purpose | Reported SHA-256 / Size |
| :--- | :--- | :--- | :--- |
| `baseline_pipeline_manifest.csv` | Original Baseline | Official baseline manifest (pairs, audio hashes, paths) | `a5cee32e632f4da5517f24758de5b54836c7f6acfa820cc24008eae95533f05d` (10,031 rows) |
| `part1_pair_diagnostics.csv` | Original Baseline | Diagnostics for baseline pairs (durations, tags, etc.) | Reported 10,031 rows |
| `part1_development_summary.json` | Original Baseline | JSON summary of historical pool scan & baseline creation | Historical summary |
| `internal_review_sample_baseline_seed42.csv` | Original Baseline | Historical internal sample for baseline review (seed 42) | Reference sample |
| `records.jsonl` | Original Baseline | Cached records from Vaani streaming | Raw metadata store |
| `progress.json` | Original Baseline | Checkpoint progress tracker from baseline creation | Progress log |
| `audio_store/` | Permanent Audio Storage | Storage of decoded/downloaded audio clips | ~18.44 hours of audio |
| `stage0_audit_report.json` | Generated Audit | Output of Stage 0 verification script | Target output |
| `stage0_audit_report.md` | Generated Audit | Human-readable markdown audit summary | Target output |

---

## 3. Remote Backups

| Target | Nature | Purpose | Access |
| :--- | :--- | :--- | :--- |
| Private Hugging Face Repo | Cloud Backup | Immutable backup of original baseline files and audio_store | Private / Restricted |
| GitHub (`origin/main`) | Code Repository | Version control for Antigravity code and permanent memory | Team access |
