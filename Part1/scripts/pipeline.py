"""
Part 1 pipeline (Maithili): Vaani pool -> pipeline_manifest.csv.

    python Part1/scripts/pipeline.py run        # stages 1-4 on the untranscribed pool (GPU, HF_TOKEN)
    python Part1/scripts/pipeline.py build      # write outputs/manifests/pipeline_manifest.csv (CPU)
    python Part1/scripts/pipeline.py sample --seed N --out DIR   # Appendix A: 200 pairs from each manifest

Pipeline 1 (transcribed pool): the OP2 rule below on outputs/pair_diagnostics.parquet, which holds
the Stage 3/4 signals for every baseline_pipeline_manifest.csv clip (notebooks 03-05).
Pipeline 2 (untranscribed pool), resumable stages cached in UNTRANSCRIBED_WORK_DIR:
1. Acoustic funnel: stream untranscribed Vaani Maithili clips, keep clean 4-10 s WAVs.
2. Audio LID gate: facebook/mms-lid-4017, keep audio_lid_hin_prob <= 0.15.
3. Two-model ASR: facebook/mms-1b-all (mai) + ai4bharat/indic-conformer-600m-multilingual (mai).
4. Selection: consensus CER <= 0.40, CTC posterior mean >= 0.90, >= 4 words, >= 1 distinctive
   Maithili marker, no Hindi auxiliaries or copulas; lowest CER first up to TARGET_HOURS.
   The Conformer hypothesis is the transcript.
5. Build: the frozen manifest is Pipeline 1 alone (the data our final voice was trained on).
   build --with-untranscribed adds the stage 4 rows (8,346 pairs; an experiment, not frozen).
audio_sha256 is always the SHA-256 of the WAV file's bytes.
"""

import argparse
import hashlib
import io
import os
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

PART1 = Path(__file__).resolve().parents[1]
if str(PART1) not in sys.path:
    sys.path.insert(0, str(PART1))

from src.language_id.lexical_markers import extract_lexical_markers

WORK_DIR = Path(os.environ.get("UNTRANSCRIBED_WORK_DIR", "/mnt/HDD/rime/daksh/untranscribed_gold"))
WAV_DIR = WORK_DIR / "wavs"
HF_TOKEN = os.environ.get("HF_TOKEN")
VAANI_REVISION = "9e6ed4f94f7060e633cbc500480623ae7521522c"
CONFORMER_REVISION = "2a77d305038dfc502fd9464e7d028b90381976cb"  # ai4bharat/indic-conformer-600m-multilingual

MAX_STREAM_SCAN = int(os.environ.get("MAX_STREAM_SCAN", "40000"))
TARGET_ACOUSTIC_GOLD = int(os.environ.get("TARGET_ACOUSTIC_GOLD", "20000"))
TARGET_HOURS = float(os.environ.get("TARGET_HOURS", "7.5"))

MANIFESTS = PART1 / "outputs" / "manifests"
BASELINE_MANIFEST = PART1 / "references" / "original" / "baseline_artifacts" / "baseline_pipeline_manifest.csv"
PIPELINE_MANIFEST = MANIFESTS / "pipeline_manifest.csv"
UNTRANSCRIBED_GOLD = MANIFESTS / "untranscribed_gold_7h.csv"
PAIR_DIAGNOSTICS = PART1 / "outputs" / "pair_diagnostics.parquet"
COLUMNS = ["pair_id", "transcript", "audio_path", "audio_sha256"]

# Pipeline 1 operating point (OP2_DistinctiveOrCleanUND), chosen on the batch-1 audit.
OP2_RULE = (
    "(((maithili_distinctive_hits >= 1) & (lexical_marker_ratio >= 0.55) & (hindi_aux_marker_hits == 0)) | "
    "((text_lid_pred == 'und') & (~has_hindi_surface) & (audio_lid_hin_prob <= 0.20) & (asr_cer <= 0.45))) & "
    "(speech_frame_ratio >= 0.50) & (clipping_fraction <= 0.001)"
)

HINDI_SURFACE_RE = re.compile(
    r"(?:^|\s)(?:है|हैं|हूँ|हुआ|हुई|हुए|में|था|थी|थे|रहा|रही|रहे|गया|गयी|गई|गए|लगता|लगती|करता|करती|होता|होती|बा|बाटे|भइले|भईल)(?=\s|[।,.?!]|$)"
)
# Stage 4 drops only copulas/auxiliaries (Hindi, plus Bhojpuri बा/बाटे/भइले): postpositions such as में are
# common in code-mixed Maithili speech.
HINDI_COPULA_RE = re.compile(r"(?:^|\s)(?:है|हैं|हूँ|हुआ|हुई|हुए|बा|बाटे|भइले|भईल)(?=\s|[।,.?!]|$)")
CONSENSUS_CER_MAX = 0.40
CTC_POSTERIOR_MIN = 0.90


def run_stage1_acoustic_funnel() -> pd.DataFrame:
    stage1_csv = WORK_DIR / "stage1_acoustic_gold.csv"
    if stage1_csv.exists():
        df = pd.read_csv(stage1_csv)
        print(f"[Stage 1] Loaded cached output: {len(df)} clips ({df['duration_sec'].sum()/3600:.2f}h)")
        return df

    # Transcribed clips are skipped, so no clip can also be in the baseline (or Pipeline 1);
    # stage 5 asserts this. seen_pcm drops repeated audio within the untranscribed stream.
    seen_pcm = set()
    print("[Stage 1] Streaming untranscribed Vaani Maithili...")

    from datasets import Audio, load_dataset

    ds = load_dataset(
        "ARTPARK-IISc/Vaani", "Maithili", split="train", streaming=True, token=HF_TOKEN, revision=VAANI_REVISION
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
        sha = hashlib.sha256(wav_bytes).hexdigest()  # PCM hash: names the WAV and the pair_id
        if sha in seen_pcm:
            continue
        seen_pcm.add(sha)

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

    import torch
    from src.language_id.lid_service import AudioLIDModelWrapper

    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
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

    import torch
    from transformers import AutoModel
    from src.alignment.ctc_aligner import MMSMaithiliASRWrapper, compute_cer

    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
    mms_asr = MMSMaithiliASRWrapper(model_name="facebook/mms-1b-all", target_lang="mai", device=DEVICE)
    assert mms_asr.load_model(), "Failed to load MMS-1B-All!"
    assert HF_TOKEN, "HF_TOKEN required for ai4bharat/indic-conformer-600m-multilingual!"

    conformer = AutoModel.from_pretrained(
        "ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True, token=HF_TOKEN, revision=CONFORMER_REVISION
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
        if not hyp or float(r["asr_consensus_cer"]) > CONSENSUS_CER_MAX:
            continue
        if float(r.get("ctc_frame_max_posterior_mean") or 0.0) < CTC_POSTERIOR_MIN:
            continue
        lex = extract_lexical_markers(hyp)
        if lex["total_word_count"] < 4 or lex["maithili_distinctive_hits"] < 1 or lex["hindi_aux_marker_hits"] > 0:
            continue
        if HINDI_COPULA_RE.search(hyp):
            continue
        gold_rows.append({**r.to_dict(), "transcript": hyp, "audio_sha256": file_sha256(r["audio_path"])})

    gold_df = pd.DataFrame(gold_rows)
    if gold_df.empty:
        print("[Stage 4] WARNING: 0 clips passed strict consensus! Inspect stage3_asr_consensus_all.csv.")
        return

    gold_df = gold_df.sort_values(["asr_consensus_cer", "audio_lid_hin_prob"]).reset_index(drop=True)
    gold_df["cum_hours"] = gold_df["duration_sec"].cumsum() / 3600.0
    gold_7h = gold_df[gold_df["cum_hours"] <= TARGET_HOURS].copy()

    gold_7h[COLUMNS].to_csv(WORK_DIR / "untranscribed_gold_7h.csv", index=False, lineterminator="\n")
    gold_7h.sample(n=min(100, len(gold_7h)), random_state=42)[
        ["pair_id", "transcript", "audio_path", "audio_sha256", "asr_consensus_cer"]
    ].to_csv(WORK_DIR / "untranscribed_spotcheck_100.csv", index=False, lineterminator="\n")
    print(f"[Stage 4] Exported Gold {TARGET_HOURS}h set: {len(gold_7h)} clips ({gold_7h['duration_sec'].sum()/3600:.2f}h)")


def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(df: pd.DataFrame, path: Path) -> str:
    df[COLUMNS].to_csv(path, index=False, lineterminator="\n")
    return file_sha256(path)


def check_manifest(df: pd.DataFrame, name: str) -> None:
    ids = df["pair_id"].tolist()
    assert ids == sorted(ids), f"{name}: rows not sorted by pair_id"
    assert df["pair_id"].is_unique, f"{name}: duplicate pair_id"
    assert df["audio_sha256"].is_unique, f"{name}: repeated audio"
    assert df["transcript"].str.strip().ne("").all(), f"{name}: empty transcript"
    assert df["pair_id"].str.fullmatch(r"[A-Za-z0-9._-]+").all(), f"{name}: pair_id outside Appendix A charset"


def pipeline1_rows(baseline: pd.DataFrame) -> pd.DataFrame:
    d = pd.read_parquet(PAIR_DIAGNOSTICS)
    d["has_hindi_surface"] = d["transcript"].fillna("").str.contains(HINDI_SURFACE_RE)
    keep = set(d.query(OP2_RULE, engine="python")["pair_id"])
    return baseline[baseline["pair_id"].isin(keep)]


def run_stage5_build(verify_audio: bool, with_untranscribed: bool) -> None:
    baseline = pd.read_csv(BASELINE_MANIFEST, dtype=str, keep_default_na=False)
    p1 = pipeline1_rows(baseline)
    p2 = pd.read_csv(UNTRANSCRIBED_GOLD, dtype=str, keep_default_na=False)
    if not with_untranscribed:
        p2 = p2.iloc[0:0]
    assert not set(p1["audio_sha256"]) & set(p2["audio_sha256"]), "audio in both pipelines"
    out = pd.concat([p1, p2])[COLUMNS].sort_values("pair_id", kind="stable").reset_index(drop=True)
    check_manifest(baseline, "baseline")
    check_manifest(out, "pipeline")
    if verify_audio:
        for name, df in (("baseline", baseline), ("pipeline", out)):
            bad = [r.pair_id for r in df.itertuples() if file_sha256(resolve_audio(r.audio_path)) != r.audio_sha256]
            assert not bad, f"{name}: {len(bad)} audio hash mismatches, e.g. {bad[:3]}"
            print(f"[Stage 5] {name}: all {len(df)} audio hashes match")
    sha = write_manifest(out, PIPELINE_MANIFEST if not with_untranscribed else MANIFESTS / "pipeline_manifest_with_untranscribed.csv")
    print(f"[Stage 5] Pipeline 1: {len(p1)} | Pipeline 2: {len(p2)} | total {len(out)}")
    print(f"pipeline manifest              {sha}")
    print(f"baseline_pipeline_manifest.csv {file_sha256(BASELINE_MANIFEST)}")


def resolve_audio(path: str) -> Path:
    """Manifest paths are where the audio was written (Colab Drive or WORK_DIR); look in AUDIO_DIRS too."""
    p = Path(path)
    if p.exists():
        return p
    dirs = os.environ.get("AUDIO_DIRS", f"/mnt/HDD/rime/daksh/audio_store:{WAV_DIR}").split(":")
    for d in dirs:
        if (Path(d) / p.name).exists():
            return Path(d) / p.name
    raise FileNotFoundError(f"{p.name} not in {path} or AUDIO_DIRS={dirs}")


def appendix_a(ids, seed: int, selection: str, m: int):
    keyed = sorted((int(hashlib.sha256(f"{seed}|{selection}|{i}".encode("utf-8")).hexdigest(), 16), i.encode("utf-8"), i) for i in ids)
    return [k[2] for k in keyed[:m]]


def run_sample(seed: int, out_dir: Path) -> None:
    """Appendix A: 200 pairs from each frozen manifest, with audio, labelled by pipeline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for pipeline, path, selection in (
        ("pipeline", PIPELINE_MANIFEST, "part1_pipeline_pairs"),
        ("baseline", BASELINE_MANIFEST, "part1_baseline_pairs"),
    ):
        df = pd.read_csv(path, dtype=str, keep_default_na=False).set_index("pair_id")
        for pid in appendix_a(df.index, seed, selection, 200):
            r = df.loc[pid]
            src = resolve_audio(r["audio_path"])
            assert file_sha256(src) == r["audio_sha256"], f"{pipeline}/{pid}: audio hash mismatch"
            rel = Path("audio") / pipeline / f"{pid}.wav"
            (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out_dir / rel)
            rows.append({"pipeline": pipeline, "pair_id": pid, "transcript": r["transcript"],
                         "audio_path": str(rel), "audio_sha256": r["audio_sha256"]})
    pd.DataFrame(rows).to_csv(out_dir / "part1_sampled_pairs.csv", index=False, lineterminator="\n")
    print(f"Wrote {len(rows)} pairs to {out_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="stages 1-4 on the untranscribed pool (GPU)")
    b = sub.add_parser("build", help="stage 5: write pipeline_manifest.csv")
    b.add_argument("--verify-audio", action="store_true", help="hash every audio file of both manifests")
    b.add_argument("--with-untranscribed", action="store_true",
                   help="also add Pipeline 2 (writes pipeline_manifest_with_untranscribed.csv; not frozen)")
    sm = sub.add_parser("sample", help="Appendix A sample of 200 pairs per manifest")
    sm.add_argument("--seed", type=int, required=True)
    sm.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    if args.cmd == "run":
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        WAV_DIR.mkdir(parents=True, exist_ok=True)
        print(f"=== Untranscribed pipeline | WORK_DIR={WORK_DIR} ===")
        s1_df = run_stage1_acoustic_funnel()
        s2_df = run_stage2_lid_gate(s1_df)
        s3_df = run_stage3_asr_consensus(s2_df)
        run_stage4_select_and_export(s3_df)
        print(f"Copy {WORK_DIR}/untranscribed_gold_7h.csv to {UNTRANSCRIBED_GOLD}, then run `build`.")
    elif args.cmd == "build":
        run_stage5_build(args.verify_audio, args.with_untranscribed)
    else:
        run_sample(args.seed, args.out)


if __name__ == "__main__":
    main()
