# Demo clips on a Kaggle GPU

Generates every clip in `demo.mp4` with the frozen code (commit `43128ae`) and the frozen checkpoints on a free
Kaggle T4, in Part 2 speaker C's voice. One generation per clip (seed per item), nothing picked. It takes about 30–45
minutes, mostly downloads.

**Private only.** The dataset holds C's voice clip and real recordings. Keep the dataset and the kernel private,
and the clips out of git. Before anyone outside the team sees the result, C must have agreed to the demo in writing.

```powershell
# from the repo root; needs the Kaggle CLI logged in (kaggle.com > Settings > API)
python -I demo\kaggle\make_bundle.py                                       # -> demo\kaggle\build\
kaggle datasets create  -p demo\kaggle\build\dataset -r zip                # first time
kaggle datasets version -p demo\kaggle\build\dataset -r zip -m "update"    # later runs
kaggle kernels push     -p demo\kaggle\build\kernel
kaggle kernels status   gellanagasaikrishna/rime-3089-demo-gpu             # until COMPLETE
kaggle kernels output   gellanagasaikrishna/rime-3089-demo-gpu -p demo\kaggle\out
tar -xzf demo\kaggle\out\demo_clips.tgz -C demo\kaggle\out\clips           # mkdir demo\kaggle\out\clips first
```

| File | What it does |
|---|---|
| `make_bundle.py` | Builds the dataset (frozen code from the commit, C's clip, inputs) and the kernel folder |
| `run_demo_gpu.py` | The Kaggle job: checkpoints (SHA-256 checked) → Part 2 `synth2.py` → Part 3 `ref_speaker.py` + `synthesize.py` → `check_demo.py` → Part 4 `evaluate.py` (ours and baseline) |
| `check_demo.py` | Whisper transcript, CER and speaker similarity for every clip, and a check that every run used the same prompt window |

Output (`demo_clips.tgz`): `mai/` (segment 1 and the failure), `part3/` (segment 2), `xl/` (segment 3),
`part4/` (segment 4), `check.json`, `steps.json`. Then build the video: see `../README.md`.
