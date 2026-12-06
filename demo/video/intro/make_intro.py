"""Render the 30 s intro of demo.mp4 (Team 3089, Track 1): intro.html frames + synthesized music -> intro.mp4.

The page is a pure function of time (window.render(t)), captured frame by frame in the system Chrome through
Playwright. The music is synthesized here (A minor, 120 BPM, one chord per 2 s bar, every cut on a beat): no voices.
Output matches demo/video/build.py so the files concatenate: H.264 High, yuv420p, 1920x1080, 30 fps, timescale
15360, AAC-LC 48 kHz stereo (the mono mix on both channels), gain-matched to -21 LUFS (the demo clips sit at -20).

usage: python -I make_intro.py                 full render -> intro.mp4 + poster.jpg (frames in the scratch dir)
       python -I make_intro.py --stills 3.3,6  PNG stills only, for checking layouts
needs: playwright (Python package; uses the installed Chrome, no browser download), numpy, scipy, soundfile, Pillow,
       imageio-ffmpeg"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image
from scipy.signal import butter, fftconvolve, lfilter

HERE = Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
CHROME = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                          "/usr/bin/google-chrome", "/usr/bin/chromium") if Path(p).exists())
FPS, DUR, W, H, SR = 30, 30.0, 1920, 1080, 48000
NF = int(DUR * FPS)
POSTER_T = 3.3
CUTS = [4.0, 10.0, 16.0, 22.0, 27.0]
LUFS, PEAK = -21.0, -1.5

ap = argparse.ArgumentParser()
ap.add_argument("--stills", help="comma-separated times in seconds")
ap.add_argument("--work", default=os.environ.get("INTRO_WORK", str(Path(tempfile.gettempdir()) / "intro_work")))
a = ap.parse_args()
WORK = Path(a.work)
WORK.mkdir(parents=True, exist_ok=True)


def ff(args):
    r = subprocess.run([FF, "-hide_banner", "-nostdin", "-y", *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"ffmpeg failed: {' '.join(map(str, args))}\n{r.stderr[-3000:]}")
    return r.stderr


# ------------------------------------------------------------------ frames
def capture(times, outdir, name):
    from playwright.sync_api import sync_playwright
    outdir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=CHROME, args=["--hide-scrollbars", "--force-device-scale-factor=1"])
        pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto((HERE / "intro.html").as_uri())
        pg.evaluate("document.fonts.ready")
        for i, t in enumerate(times):
            pg.evaluate(f"window.render({t:.6f})")
            pg.screenshot(path=str(outdir / name(i, t)), type="png")
            if i % 150 == 0:
                print(f"  frame {i}/{len(times)}", flush=True)
        br.close()


# ------------------------------------------------------------------ music
def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env_ar(n, att, rel):
    e = np.ones(n)
    na, nr = int(att * SR), int(rel * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def add(buf, start, x):
    i = int(round(start * SR))
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[:j - i]


def lp(x, fc, order=2):
    b, a_ = butter(order, fc / (SR / 2))
    return lfilter(b, a_, x)


def hp(x, fc, order=2):
    b, a_ = butter(order, fc / (SR / 2), "high")
    return lfilter(b, a_, x)


def music():
    n = int(DUR * SR)
    rng = np.random.default_rng(3089)
    pad, keys, bass, drums, fx = (np.zeros(n) for _ in range(5))
    CH = {"Am": ([57, 60, 64], 45), "F": ([53, 57, 60], 41), "C": ([60, 64, 67], 48), "G": ([55, 59, 62], 43)}
    prog = ["Am", "F", "C", "G"]
    sched = [(2.0 * i, 2.0 * i + 2.0, prog[i % 4]) for i in range(13)] + [(26.0, 27.0, "G"), (27.0, DUR, "Am")]

    def chord_at(t):
        return next(c for s, e, c in sched if s <= t < e)

    # pad: detuned soft saws, low-passed, one chord per bar with overlapping release
    for s, e, c in sched:
        last = s >= 27.0
        dur = (e - s) + (0.0 if last else 0.35)
        m = int(dur * SR)
        tt = np.arange(m) / SR
        y = np.zeros(m)
        for note in CH[c][0] + [CH[c][0][0] + 12]:
            for det in (-0.004, 0.004):
                f = midi(note) * (1 + det)
                y += sum(np.sin(2 * np.pi * f * k * tt + k) / k for k in range(1, 7))
        e_ = env_ar(m, 0.25 if s > 0 else 0.6, 0.35 if not last else 0.1)
        if last:
            e_ *= np.exp(-tt / 1.1)
        add(pad, s, 0.012 * y * e_)
    pad = lp(pad, 1800)
    # pluck arpeggio on eighths, chord tones an octave up (0-28 s)
    pat = [0, 1, 2, 1, 0, 2, 1, 2]
    for k in range(int(28.0 / 0.25)):
        t0 = k * 0.25
        notes = CH[chord_at(t0)][0]
        f = midi(notes[pat[k % 8]] + 12)
        m = int(0.6 * SR)
        tt = np.arange(m) / SR
        y = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt) + 0.12 * np.sin(6 * np.pi * f * tt))
        lvl = 0.05 if t0 < 4 else 0.06
        add(keys, t0, lvl * y * np.exp(-tt * 7) * env_ar(m, 0.003, 0.05))
    # bass: eighth-note pulse on the root, 4-27 s
    for k in range(int(4.0 / 0.25), int(27.0 / 0.25)):
        t0 = k * 0.25
        f = midi(CH[chord_at(t0)][1])
        m = int(0.24 * SR)
        tt = np.arange(m) / SR
        y = np.tanh(1.6 * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)))
        add(bass, t0, (0.16 if k % 2 == 0 else 0.11) * y * np.exp(-tt * 9) * env_ar(m, 0.004, 0.04))
    bass = lp(bass, 900)
    # kick on every beat 4-27 s (and one at 27), hats on the off-beats 2-27 s
    def kick(t0, g=1.0):
        m = int(0.4 * SR)
        tt = np.arange(m) / SR
        ph = 2 * np.pi * np.cumsum(46 + 80 * np.exp(-tt * 32)) / SR
        add(drums, t0, g * 0.55 * np.sin(ph) * np.exp(-tt * 8.5))
    for k in range(int(4.0 / 0.5), int(27.0 / 0.5)):
        kick(k * 0.5)
    kick(27.0, 1.15)
    hat_n = hp(rng.standard_normal(int(0.06 * SR)), 7000)
    for k in range(int(2.0 / 0.5), int(27.0 / 0.5)):
        tt = np.arange(len(hat_n)) / SR
        add(drums, k * 0.5 + 0.25, 0.035 * hat_n * np.exp(-tt * 70))
    # cut accents: a soft filtered swell into each cut, a low thump on the chord root at the cut
    for c in CUTS:
        m = int(0.7 * SR)
        sw = lp(rng.standard_normal(m), 2500) * (np.linspace(0, 1, m) ** 3)
        add(fx, c - 0.7, 0.05 * sw)
        f = midi(CH[chord_at(c)][1] - 12)
        mt = int(1.3 * SR)
        tt = np.arange(mt) / SR
        add(fx, c, 0.32 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3.2) * env_ar(mt, 0.005, 0.2))
    # mix, light room reverb on the tonal parts, gentle bus saturation, exact fades
    tonal = pad + keys + 0.6 * fx
    ir_n = int(1.4 * SR)
    ir = lp(rng.standard_normal(ir_n), 3000) * np.exp(-np.arange(ir_n) / SR / 0.35)
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(tonal, ir)[:n] * 0.22
    mix = tonal + wet + bass + drums + 0.4 * fx
    mix = np.tanh(1.2 * mix) / 1.2
    mix[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
    fo = int(0.5 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo) ** 2
    return mix.astype(np.float32)


def loudness_match(x, path):
    raw = WORK / "music_raw.wav"
    sf.write(raw, x, SR, subtype="FLOAT")
    err = ff(["-i", raw, "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    gain = min(LUFS - float(m["input_i"]), PEAK - float(m["input_tp"]))
    sf.write(path, (x * 10 ** (gain / 20)).astype(np.float32), SR, subtype="FLOAT")
    return float(m["input_i"]) + gain


# ------------------------------------------------------------------ main
if a.stills:
    ts = [float(s) for s in a.stills.split(",")]
    capture(ts, WORK / "stills", lambda i, t: f"still_{t:06.2f}.png")
    print("stills in", WORK / "stills")
    sys.exit()

frames = WORK / "frames"
shutil.rmtree(frames, ignore_errors=True)
print(f"rendering {NF} frames ...", flush=True)
capture([i / FPS for i in range(NF)], frames, lambda i, t: f"{i:04d}.png")
# poster: the settled hook frame, baked in as frame 0 (replaces it: duration and sync unchanged)
pidx = int(round(POSTER_T * FPS))
shutil.copyfile(frames / f"{pidx:04d}.png", frames / "0000.png")
Image.open(frames / "0000.png").convert("RGB").save(HERE / "poster.jpg", quality=92)
modes = {Image.open(p).mode for p in frames.glob("*.png")}
if len(modes) > 1:   # one pixel format for the whole sequence, or the encoder may drop frames
    for p in frames.glob("*.png"):
        Image.open(p).convert("RGB").save(p)
print("frame pixel formats:", modes, flush=True)

wav = WORK / "music.wav"
lufs = loudness_match(music(), wav)
out = HERE / "intro.mp4"
ff(["-framerate", FPS, "-i", frames / "%04d.png", "-i", wav, "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", FPS,
    "-video_track_timescale", "15360", "-c:a", "aac", "-b:a", "192k", "-ar", SR, "-ac", "2",
    "-t", f"{DUR:.3f}", "-movflags", "+faststart", out])
info = ff(["-i", out, "-map", "0:v", "-c", "copy", "-f", "null", "-"])
nframes = int(info.rsplit("frame=", 1)[1].split()[0])
print(f"wrote {out}: {nframes} frames (expected {NF}), music at {lufs:.1f} LUFS")
