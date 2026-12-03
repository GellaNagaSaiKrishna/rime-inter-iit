"""
Untranscribed Maithili Gold Expansion Pipeline (+7 Hours).

Runs 4 resumable stages:
1. Stage 1 (Acoustic Gold Funnel): Streams untranscribed Vaani Maithili clips,
   excludes all baseline audio_sha256 hashes, and keeps studio-clean 4-10s WAVs.
2. Stage 2 (Audio LID Gate): Runs facebook/mms-lid-4017 and keeps audio_lid_hin_prob <= 0.15.
3. Stage 3 (Orthogonal 2-Model ASR Consensus): Runs facebook/mms-1b-all (mai) +
   ai4bharat/indic-conformer-600m-multilingual (mai).
4. Stage 4 (Gold Selection & Export): Filters CER(A, B) <= 0.40, CTC posterior >= 0.90,
   maithili_distinctive_hits >= 1, zero Hindi/Bhojpuri tokens, caps at 7.5 hours,
   and exports untranscribed_gold_7h.csv + untranscribed_spotcheck_100.csv.
"""

import gc
import hashlib
import io
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
import torch
from datasets import Audio, load_dataset
from transformers import AutoModel

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = REPO_ROOT / "rime_track1_part1_maithili"
for p in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from rime_track1_part1_maithili.src.alignment.ctc_aligner import MMSMaithiliASRWrapper, compute_cer
from rime_track1_part1_maithili.src.language_id.lexical_markers import extract_lexical_markers
from rime_track1_part1_maithili.src.language_id.lid_service import AudioLIDModelWrapper

WORK_DIR = Path(os.environ.get("UNTRANSCRIBED_WORK_DIR", "/mnt/HDD/rime/daksh/untranscribed_gold"))
WAV_DIR = WORK_DIR / "wavs"
HF_TOKEN = os.environ.get("HF_TOKEN")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

MAX_STREAM_SCAN = int(os.environ.get("MAX_STREAM_SCAN", "40000"))
TARGET_ACOUSTIC_GOLD = int(os.environ.get("TARGET_ACOUSTIC_GOLD", "20000"))
TARGET_HOURS = float(os.environ.get("TARGET_HOURS", "7.5"))

HINDI_SURFACE_RE = re.compile(
    r"(?:^|\s)(?:है|हैं|हूँ|हुआ|हुई|हुए|में|था|थी|थे|रहा|रही|रहे|गया|गयी|गई|गए|लगता|लगती|करता|करती|होता|होती|बा|बाटे|भइले|भईल)(?=\s|[।,.?!]|$)"
)


def run_stage1_acoustic_funnel() -> pd.DataFrame:
    stage1_csv = WORK_DIR / "stage1_acoustic_gold.csv"
    if stage1_csv.exists():
        df = pd.read_csv(stage1_csv)
        print(f"[Stage 1] Loaded cached output: {len(df)} clips ({df['duration_sec'].sum()/3600:.2f}h)")
        return df

    base_manifest = pd.read_csv(
        PROJECT_ROOT / "references" / "original" / "baseline_artifacts" / "baseline_pipeline_manifest.csv"
    )
    excluded_hashes = set(base_manifest["audio_sha256"].astype(str))
    print(f"[Stage 1] Excluding {len(excluded_hashes)} baseline audio hashes. Streaming Vaani Maithili...")

    VAANI_REVISION = "9e6ed4f94f7060e633cbc500480623ae7521522c"
    ds = load_dataset(
        "ARTPARK-IISc/Vaani",
        "Maithili",
        split="train",
        revision=VAANI_REVISION,
        streaming=True,
        token=HF_TOKEN,
    )
    ds = ds.cast_column("audio", Audio(decode=False))
    kept_rows = []
    scanned = 0
    t0 = time.time()

    for item in ds:
        if scanned >= MAX_STREAM_SCAN or len(kept_rows) >= TARGET_ACOUSTIC_GOLD:
            break
        scanned += 1
        txt = item.get("transcript") or item.get("text") or ""
        if str(txt).strip():
            continue

        audio = item.get("audio", {})
        raw_bytes = audio.get("bytes")
        if raw_bytes:
            arr, sr = sf.read(io.BytesIO(raw_bytes), dtype="float32")
        elif audio.get("path") and os.path.exists(audio["path"]):
            arr, sr = sf.read(audio["path"], dtype="float32")
        else:
            continue
        arr = np.asarray(arr, dtype=np.float32)
        sr = int(sr)
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        if sr != 16000 or len(arr) == 0:
            continue

        dur = len(arr) / float(sr)
        if not (4.0 <= dur <= 10.0):
            continue

        wav_bytes = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
        sha = hashlib.sha256(wav_bytes).hexdigest()
        if sha in excluded_hashes:
            continue
        excluded_hashes.add(sha)

        clip_frac = float(np.mean(np.abs(arr) >= 0.999))
        rms = float(np.sqrt(np.mean(arr ** 2)))
        rms_db = 20.0 * np.log10(max(rms, 1e-9))

        frame_len = int(0.025 * sr)
        n_frames = len(arr) // frame_len
        if n_frames == 0:
            continue
        frames = arr[: n_frames * frame_len].reshape(n_frames, frame_len)
        frame_db = 20.0 * np.log10(np.maximum(np.sqrt(np.mean(frames ** 2, axis=1)), 1e-9))
        silence_frac = float(np.mean(frame_db < -40.0))
        speech_ratio = float(np.mean(frame_db > max(-40.0, np.percentile(frame_db, 10) + 6.0)))

        if clip_frac <= 0.001 and rms_db >= -30.0 and silence_frac <= 0.25 and speech_ratio >= 0.65:
            wav_path = WAV_DIR / f"{sha}.wav"
            sf.write(str(wav_path), arr, sr, subtype="PCM_16")
            kept_rows.append(
                {
                    "pair_id": f"vaani_untrans_{sha[:16]}",
                    "audio_sha256": sha,
                    "audio_path": str(wav_path),
                    "duration_sec": round(dur, 4),
                    "rms_dbfs": round(rms_db, 2),
                    "speech_frame_ratio": round(speech_ratio, 4),
                    "silence_fraction": round(silence_frac, 4),
                }
            )

        if scanned % 2000 == 0:
            print(f"[Stage 1] Scanned {scanned} | Kept {len(kept_rows)} | Elapsed {time.time()-t0:.1f}s", flush=True)

    df = pd.DataFrame(kept_rows)
    df.to_csv(stage1_csv, index=False)
    print(f"[Stage 1] Done: scanned {scanned}, kept {len(df)} ({df['duration_sec'].sum()/3600:.2f}h)")
    return df


def run_stage2_lid_gate(s1_df: pd.DataFrame) -> pd.DataFrame:
    stage2_csv = WORK_DIR / "stage2_lid_filtered.csv"
    if stage2_csv.exists():
        df = pd.read_csv(stage2_csv)
        print(f"[Stage 2] Loaded cached output: {len(df)} clips ({df['duration_sec'].sum()/3600:.2f}h)")
        return df

    lid = AudioLIDModelWrapper(model_name="facebook/mms-lid-4017", device=DEVICE)
    assert lid.load_model(), "Failed to load MMS-LID!"
    rows = []
    t0 = time.time()
    for idx, r in s1_df.iterrows():
        data, sr = sf.read(r["audio_path"])
        res = lid.predict_audio(data, sample_rate=sr)
        rows.append({**r.to_dict(), **res})
        if (idx + 1) % 1000 == 0:
            print(f"[Stage 2] MMS-LID {idx+1}/{len(s1_df)} | Elapsed {time.time()-t0:.1f}s", flush=True)

    s2_all = pd.DataFrame(rows)
    s2_all.to_csv(WORK_DIR / "stage2_lid_all.csv", index=False)
    s2_df = s2_all[(s2_all["audio_lid_status"] == "ok") & (s2_all["audio_lid_hin_prob"] <= 0.15)].copy()
    s2_df.to_csv(stage2_csv, index=False)
    del lid
    if DEVICE == "cuda":
        torch.cuda.empty_cache()
    gc.collect()
    print(f"[Stage 2] Done: kept {len(s2_df)}/{len(s2_all)} non-Hindi clips ({s2_df['duration_sec'].sum()/3600:.2f}h)")
    return s2_df


def run_stage3_asr_consensus(s2_df: pd.DataFrame) -> pd.DataFrame:
    stage3_csv = WORK_DIR / "stage3_asr_consensus_all.csv"
    if stage3_csv.exists():
        df = pd.read_csv(stage3_csv)
        print(f"[Stage 3] Loaded cached output: {len(df)} rows.")
        return df

    mms_asr = MMSMaithiliASRWrapper(model_name="facebook/mms-1b-all", target_lang="mai", device=DEVICE)
    assert mms_asr.load_model(), "Failed to load MMS-1B-All!"
    assert HF_TOKEN, "HF_TOKEN required for ai4bharat/indic-conformer-600m-multilingual!"

    conformer = AutoModel.from_pretrained(
        "ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True, token=HF_TOKEN
    ).to(DEVICE)
    conformer.eval()

    rows = []
    t0 = time.time()
    for idx, r in s2_df.iterrows():
        data, sr = sf.read(r["audio_path"])
        res_a = mms_asr.transcribe_audio(data, sample_rate=sr)
        hyp_a = res_a.get("hypothesis") or ""
        hyp_b = ""
        try:
            with torch.no_grad():
                wav_t = torch.tensor(data, dtype=torch.float32).unsqueeze(0).to(DEVICE)
                out_b = conformer(wav_t, "mai", "rnnt")
                hyp_b = out_b[0] if isinstance(out_b, (list, tuple)) else str(out_b)
        except Exception as e:
            hyp_b = ""
        cer_ab = compute_cer(hyp_a, str(hyp_b))["cer"] if (hyp_a and hyp_b) else 1.0
        rows.append(
            {
                **r.to_dict(),
                "hyp_mms": hyp_a,
                "hyp_conformer": str(hyp_b),
                "asr_consensus_cer": cer_ab,
                "ctc_frame_max_posterior_mean": res_a.get("ctc_frame_max_posterior_mean"),
            }
        )
        if (idx + 1) % 500 == 0:
            print(f"[Stage 3] 2-Model ASR {idx+1}/{len(s2_df)} | Elapsed {time.time()-t0:.1f}s", flush=True)

    s3_df = pd.DataFrame(rows)
    s3_df.to_csv(stage3_csv, index=False)
    print(f"[Stage 3] Done: {len(s3_df)} rows saved.")
    return s3_df


def run_stage4_select_and_export(s3_df: pd.DataFrame) -> None:
    gold_rows = []
    for _, r in s3_df.iterrows():
        hyp = str(r.get("hyp_conformer", "")).strip()
        if not hyp or float(r["asr_consensus_cer"]) > 0.40:
            continue
        if float(r.get("ctc_frame_max_posterior_mean") or 0.0) < 0.90:
            continue
        lex = extract_lexical_markers(hyp)
        if lex["total_word_count"] < 4 or lex["maithili_distinctive_hits"] < 1 or lex["hindi_aux_marker_hits"] > 0:
            continue
        if HINDI_SURFACE_RE.search(hyp):
            continue
        gold_rows.append({**r.to_dict(), "transcript": hyp})

    gold_df = pd.DataFrame(gold_rows)
    if gold_df.empty:
        print("[Stage 4] WARNING: 0 clips passed strict consensus! Inspect stage3_asr_consensus_all.csv.")
        return

    gold_df = gold_df.sort_values(["asr_consensus_cer", "audio_lid_hin_prob"]).reset_index(drop=True)
    gold_df["cum_hours"] = gold_df["duration_sec"].cumsum() / 3600.0
    gold_7h = gold_df[gold_df["cum_hours"] <= TARGET_HOURS].copy()

    gold_7h = gold_7h.copy()
    gold_7h["audio_path"] = "audio_store/" + gold_7h["audio_sha256"].astype(str).str.strip() + ".wav"
    gold_7h[["pair_id", "transcript", "audio_path", "audio_sha256"]].sort_values("pair_id").to_csv(
        WORK_DIR / "untranscribed_gold_7h.csv", index=False, lineterminator="\n"
    )
    gold_7h.sample(n=min(100, len(gold_7h)), random_state=42)[
        ["pair_id", "transcript", "audio_path", "audio_sha256", "asr_consensus_cer"]
    ].to_csv(WORK_DIR / "untranscribed_spotcheck_100.csv", index=False)
    print(f"[Stage 4] Exported Gold {TARGET_HOURS}h set: {len(gold_7h)} clips ({gold_7h['duration_sec'].sum()/3600:.2f}h)")


def main():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    WAV_DIR.mkdir(parents=True, exist_ok=True)
    print(f"=== Starting Untranscribed Gold Expansion on {DEVICE} | WORK_DIR={WORK_DIR} ===")
    s1_df = run_stage1_acoustic_funnel()
    s2_df = run_stage2_lid_gate(s1_df)
    s3_df = run_stage3_asr_consensus(s2_df)
    run_stage4_select_and_export(s3_df)
    print("=== Pipeline Complete ===")


if __name__ == "__main__":
    main()
