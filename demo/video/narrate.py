"""Voice every line in narration.json with Kokoro (kokoro-onnx, stock voice af_heart) -> narration/<key>.wav.
usage: <kokoro venv python> -I narrate.py <model dir>"""
import json
import sys
from pathlib import Path

import soundfile as sf
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parent
md = Path(sys.argv[1])
k = Kokoro(str(md / "kokoro-v1.0.onnx"), str(md / "voices-v1.0.bin"))
out = HERE / "narration"
out.mkdir(exist_ok=True)
for key, text in json.load(open(HERE / "narration.json", encoding="utf-8")).items():
    f = out / f"{key}.wav"
    if f.exists():
        continue
    x, sr = k.create(text, voice="af_heart", speed=1.0, lang="en-us")
    sf.write(f, x, sr)
    print(f"{key} {len(x) / sr:5.1f} s  {text[:60]}", flush=True)
