"""
Generate Hindi and Tamil audio for all 10 speakers using Kokoro-82M.
Destination: d:/GNSK-2/SEM-5/Rime/generated audio/<speaker_id>/
Files per speaker:
  - hindi.wav
  - tamil.wav
(No english.wav, as English is the source reference input from the dataset).
"""

import os
import json
import soundfile as sf
from kokoro_onnx import Kokoro
from huggingface_hub import hf_hub_download

BASE_DIR        = "d:/GNSK-2/SEM-5/Rime"
DATASET_DIR     = os.path.join(BASE_DIR, "dataset")
GEN_AUDIO_DIR   = os.path.join(BASE_DIR, "generated audio")

os.makedirs(GEN_AUDIO_DIR, exist_ok=True)

print("Loading Kokoro-82M ONNX model...")
model_path  = hf_hub_download(repo_id="fastrtc/kokoro-onnx", filename="kokoro-v1.0.onnx")
voices_path = hf_hub_download(repo_id="fastrtc/kokoro-onnx", filename="voices-v1.0.bin")
kokoro = Kokoro(model_path, voices_path)
print("Kokoro loaded.")

# Map female to hf_alpha / hf_beta, male to hm_omega / hm_psi for variety across speakers
VOICE_MAP = {
    "speaker_01": "hf_alpha",  # Female
    "speaker_02": "hm_omega",  # Male
    "speaker_03": "hf_beta",   # Female
    "speaker_04": "hm_psi",    # Male
    "speaker_05": "hf_alpha",  # Female
    "speaker_06": "hm_omega",  # Male
    "speaker_07": "hf_beta",   # Female
    "speaker_08": "hm_psi",    # Male
    "speaker_09": "hf_alpha",  # Female
    "speaker_10": "hm_omega",  # Male
}

speakers = [f"speaker_{i:02d}" for i in range(1, 11)]

for spk_id in speakers:
    spk_gen_dir = os.path.join(GEN_AUDIO_DIR, spk_id)
    os.makedirs(spk_gen_dir, exist_ok=True)

    # Remove any existing english.wav
    stray_en = os.path.join(spk_gen_dir, "english.wav")
    if os.path.exists(stray_en):
        os.remove(stray_en)

    meta_path = os.path.join(DATASET_DIR, spk_id, "metadata.json")
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)

    voice = VOICE_MAP.get(spk_id, "hf_alpha" if meta.get("gender") == "Female" else "hm_omega")

    # Generate Hindi
    hi_text = meta["audio_files"]["hindi"]["text"]
    hi_path = os.path.join(spk_gen_dir, "hindi.wav")
    if not os.path.exists(hi_path) or os.path.getsize(hi_path) < 1000:
        samples_hi, sr_hi = kokoro.create(hi_text, voice=voice, speed=1.0, lang="hi")
        sf.write(hi_path, samples_hi, sr_hi, subtype="PCM_16")
        dur_hi = len(samples_hi) / sr_hi
        print(f"[{spk_id}] Hindi generated: {dur_hi:.1f}s -> {hi_path}", flush=True)
    else:
        print(f"[{spk_id}] Hindi already exists.", flush=True)

    # Generate Tamil
    ta_text = meta["audio_files"]["tamil"]["text"]
    ta_path = os.path.join(spk_gen_dir, "tamil.wav")
    if not os.path.exists(ta_path) or os.path.getsize(ta_path) < 1000:
        samples_ta, sr_ta = kokoro.create(ta_text, voice=voice, speed=1.0, lang="ta")
        sf.write(ta_path, samples_ta, sr_ta, subtype="PCM_16")
        dur_ta = len(samples_ta) / sr_ta
        print(f"[{spk_id}] Tamil generated: {dur_ta:.1f}s -> {ta_path}", flush=True)
    else:
        print(f"[{spk_id}] Tamil already exists.", flush=True)

print("\nALL 10 SPEAKERS GENERATED SUCCESSFULLY IN:", GEN_AUDIO_DIR, flush=True)
