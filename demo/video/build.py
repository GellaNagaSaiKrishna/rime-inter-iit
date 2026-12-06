"""Build demo.mp4 (Team 3089, Track 1) as demo.md lays it out, in Part 2 speaker C's cloned voice:
  intro        30 s summary of the 4 parts (demo/video/intro/intro.mp4, made with the brag skill), if present
  0_voice      C's real voice: the prompt window every clip is cloned from
  1_maithili   segment 1 (Parts 1+2): two of our Maithili sentences, voice-gain baseline then ours (v1)
  2_reply      segment 2 (Part 3): a mixed-language agent reply; sarvam-m's rewrite then ours, both read by the v1 voice
  3_language   segment 3 (Part 2): C (English) in Hindi or Tamil; C's real recording, stock OmniVoice, ours
  4_evaluator  segment 4 (Part 4): our evaluator's scores for those clips next to the baseline evaluator's
  5_failure    a failure that remains, with its cause
  6_close      where the results and code are
Frames are HTML rendered by headless Chrome; ffmpeg adds the audio and a live waveform under the clip that plays.
Every clip is level-matched to -20 LUFS (gain only). A missing clip becomes silence and the frame says PLACEHOLDER.

usage: <demo venv python> -I demo/video/build.py [--clips demo/kaggle/out/clips] [--mai 3089__mai_073,3089__mai_045]
         [--reply ta-en-018] [--xl C_hi_01] [--failure 3089__mai_028]
--clips is the unpacked demo_clips.tgz from the Kaggle run (demo/kaggle). Writes out/demo.mp4 (+ the segments and
WebM previews). Private: cloned voice. Keep it out of git and off public sites."""
import argparse
import csv
import html
import json
import math
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
DEMO = HERE.parent
REPO = DEMO.parent
TS = REPO / "Part-2" / "part-2 submissions" / "test_set" / "part2"
FF = imageio_ffmpeg.get_ffmpeg_exe()
CHROME = next(p for p in (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                          Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")) if p.exists())
SR, FPS, WIDTH, HEIGHT = 48000, 30, 1920, 1080
TARGET_LUFS, PEAK_DBTP = -20.0, -1.5

ap = argparse.ArgumentParser()
ap.add_argument("--clips", default=str(DEMO / "kaggle" / "out" / "clips"))
ap.add_argument("--mai", default="3089__mai_073,3089__mai_045")
ap.add_argument("--reply", default="ta-en-018")
ap.add_argument("--xl", default="C_hi_02")
ap.add_argument("--xl2", default="C_ta_01", help="a second cross-language sentence (segment 3b); '' to skip")
ap.add_argument("--failure", default="3089__mai_028")
ap.add_argument("--intro", default=str(HERE / "intro" / "intro.mp4"))
ap.add_argument("--reuse", default="", help="comma-separated segment names whose out/<name>.mp4 is kept as is")
ap.add_argument("--name", default="demo.mp4", help="output file name in out/")
ap.add_argument("--no-music", action="store_true", help="no background music under the title and stats frames")
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
CL = Path(a.clips)
CHECK = json.load(open(CL / "check.json", encoding="utf-8")) if (CL / "check.json").exists() else None
WORK, OUT = HERE / "build", HERE / "out"
for d in (WORK / "frames", OUT):
    d.mkdir(parents=True, exist_ok=True)

ENROLL = TS / "inputs" / "enrollment" / "C_enroll_en.wav"
MAI = {r["sentence_id"]: r["text"] for r in csv.DictReader(open(DEMO / "app" / "data" / "maithili_3089.csv", encoding="utf-8"))}
SENT = {r["sentence_id"]: r["text"] for r in csv.DictReader(open(TS / "inputs" / "sentences.csv", encoding="utf-8"))}
REW = {}
for tag, f in (("ours", "model_rewrites.jsonl"), ("base", "baseline_rewrites.jsonl")):
    for line in open(REPO / "Part3" / "outputs" / f, encoding="utf-8"):
        r = json.loads(line)
        REW.setdefault(r["id"], {"raw": r["raw"]})[tag] = r["rewrite"].strip()
GLOSS = {
    "3089__mai_073": "Tomorrow morning, by what time will you leave home for the city?",
    "3089__mai_059": "Bring in the clothes drying in the courtyard, it is going to rain.",
    "3089__mai_045": "Your mobile's battery has gone low, put it on the charger.",
    "3089__mai_090": "I phoned my friend and asked how he was doing.",
    "3089__mai_052": "Because the car ran out of petrol, I had to go by auto.",
    "3089__mai_078": "Is the train ticket confirmed, or is it still on the waiting list?",
    "3089__mai_028": "Tomorrow, on the 15th, there will be a cattle fair in the village market.",
    "3089__mai_031": "Sunita brought 3 kilos of flour and half a kilo of sugar from the grocery shop.",
    "C_hi_01": "I don't like waking up early at all, but I have to get up every day because of college.",
    "C_hi_02": "He bought a new book, two pens and a diary from the shop near the station.",
    "C_ta_01": "On the way home from the office I forgot to buy milk, so I went back to the shop.",
    "ta-en-007": "Rs 15,75,000 has been credited to your account, transaction ID TXN4471.",
    "ta-en-013": "Your bill is Rs 1.2 crore; we have sent the invoice with GST number 33AAPFU0939F1ZV.",
    "ta-en-018": "Appointment for passport file number MA1067234567890: January 8, 9:30 AM.",
    "hi-en-001": "Hello Priya ji, your loan of Rs 2.5 lakh is approved. The EMI of Rs 4,850 is debited on the 5th of every month.",
    "hi-en-014": "Your bill is Rs 1.2 crore; the invoice has been sent with GST number 27AAPFU0939F1ZV.",
}
FAIL = {"3089__mai_028": ("१५ तारीख", "पन्द्रह तारीख", "the 15th"), "3089__mai_031": ("३ किलो", "तीन किलो", "three kilos")}
LANG = {"hi": "Hindi", "ta": "Tamil"}


def clip(seg, d, item):
    """path of a generated clip: from check.json when present, else the layout the Kaggle run writes"""
    for c in (CHECK or {}).get("clips", []):
        if c["segment"] == seg and c["dir"] == d and c["item_id"].split("/")[-1] == item:
            return CL / c["path"], c
    guess = {"mai": f"mai/{d}/voice/{item}.wav", "xl": f"xl/{d}/demoC/{item}.wav", "part3": f"part3/{d}/{item}.wav"}
    return CL / guess[seg], {}


# ------------------------------------------------------------------ audio
def ff(args):
    r = subprocess.run([FF, "-hide_banner", "-nostdin", "-y", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"ffmpeg failed: {' '.join(map(str, args))}\n{r.stderr[-3000:]}")
    return r.stderr


def load(src, start=None, end=None):
    """-> 48 kHz mono float32, level-matched to TARGET_LUFS with gain only (capped so true peak <= PEAK_DBTP)"""
    tmp = WORK / "decode.wav"
    ff(["-i", str(src), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_f32le", str(tmp)])
    x, _ = sf.read(tmp, dtype="float32")
    x = x[int((start or 0) * SR):int(end * SR) if end else None]
    sf.write(tmp, x, SR, subtype="FLOAT")
    err = ff(["-i", str(tmp), "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    i, tp = float(m["input_i"]), float(m["input_tp"])
    gain = min(TARGET_LUFS - i, PEAK_DBTP - tp) if math.isfinite(i) else 0.0
    return (x * 10 ** (gain / 20)).astype(np.float32)


MUSIC_T = [0.0]          # running position in the music, so the chords continue across segments
MUSIC_RMS = 0.028        # about -31 dBFS: a quiet bed under text frames (voice clips play at -20 LUFS)


def music(n):
    """n samples of a soft synthesized pad, Am-F-C-G at 4 s per chord with 2 s crossfades (same key as the intro).
    Generated here, so there is no licensed music in the video."""
    t = MUSIC_T[0] + np.arange(n) / SR
    MUSIC_T[0] += n / SR
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)  # noqa: E731
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    phase = (t / 4.0) % 4
    out = np.zeros(n)
    for k, ch in enumerate(chords):
        d = np.abs(((phase - (k + 0.5)) + 2) % 4 - 2)            # circular distance to this chord's centre
        w = np.clip((0.625 - d) / 0.25, 0, 1)
        w = 0.5 - 0.5 * np.cos(np.pi * w)                          # weights of neighbouring chords sum to 1
        if not w.any():
            continue
        sig = sum(np.sin(2 * np.pi * hz(m) * t) + np.sin(2 * np.pi * hz(m) * 1.003 * t) for m in ch) / 2
        sig += 0.8 * np.sin(2 * np.pi * hz(ch[0] - 12) * t) + 0.25 * np.sin(2 * np.pi * hz(ch[2] + 12) * t)
        out += w * sig
    out *= 1 + 0.15 * np.sin(2 * np.pi * 0.25 * t)                 # slow swell
    return (out / (np.sqrt(np.mean(out ** 2)) + 1e-9) * MUSIC_RMS).astype(np.float32)


def bed(gain):
    """music under the scenes where gain is 1, faded (0.6 s) around the scenes that play a voice"""
    k = int(0.6 * SR)
    g = np.convolve(np.pad(gain, (k // 2, k - k // 2 - 1), mode="edge"), np.ones(k) / k, mode="valid")
    return music(len(gain)) * g.astype(np.float32)


def silence(sec):
    return np.zeros(int(sec * SR), np.float32)


# ------------------------------------------------------------------ frames
CSS = """*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;overflow:hidden;background:#0d1117;color:#e6edf3;
 font-family:'Segoe UI','Nirmala UI',sans-serif;position:relative}
.hdr{position:absolute;top:46px;left:80px;right:80px;display:flex;justify-content:space-between;font-size:25px;
 letter-spacing:.12em;text-transform:uppercase;color:#8b949e}
.hdr b{color:#e6edf3;font-weight:600}
.mid{position:absolute;top:120px;height:620px;left:100px;right:100px;display:flex;flex-direction:column;
 justify-content:center;align-items:center;gap:26px;text-align:center}
.mid.full{top:110px;height:860px}
.title{font-size:64px;font-weight:600;line-height:1.2}
.line{font-size:32px;color:#b1bac4;line-height:1.45;max-width:1560px}
.line b{color:#e6edf3}
.text{font-family:'Nirmala UI','Segoe UI',sans-serif;font-size:60px;line-height:1.55}
.gloss{font-size:30px;color:#8b949e;font-style:italic}
.raw{font-family:'Nirmala UI','Segoe UI',sans-serif;font-size:40px;line-height:1.45}
.rw{display:grid;grid-template-columns:1fr 1fr;gap:28px;width:100%}
.rwbox{border:2px solid #30363d;border-radius:16px;padding:16px 22px;text-align:left;background:#161b22;opacity:.65}
.rwbox h4{font-size:21px;letter-spacing:.08em;color:var(--c);margin-bottom:8px}
.rwbox p{font-family:'Nirmala UI','Segoe UI',sans-serif;font-size:27px;line-height:1.5}
.rwbox.on{opacity:1;border:3px solid var(--c);background:#1b2230}
mark{background:rgba(248,81,73,.22);color:inherit;border-bottom:4px solid #f85149;border-radius:6px;padding:0 6px}
.card{position:absolute;top:780px;height:190px;width:540px;border:2px solid #30363d;border-radius:18px;
 background:#161b22;padding:20px 26px;opacity:.6}
.card .lab{font-size:29px;font-weight:700;letter-spacing:.08em;color:var(--c)}
.card .sub{font-size:21px;color:#8b949e;margin-top:6px}
.card .wv{position:absolute;left:26px;right:26px;bottom:20px;height:66px;border-radius:8px;
 background:linear-gradient(transparent 32px,#30363d 32px,#30363d 34px,transparent 34px)}
.card.on{opacity:1;border:3px solid var(--c);background:#1b2230}
.card.on .lab::before{content:'\\25B6\\00A0'}
.stat{font-size:36px;line-height:1.5}
.stat .n,td.n{font-weight:700;font-variant-numeric:tabular-nums}
table{border-collapse:collapse;font-size:27px;margin-top:6px}
th,td{padding:9px 20px;border-bottom:1px solid #30363d;text-align:center}
th{color:#8b949e;font-weight:600;font-size:22px;letter-spacing:.04em}
td.l{text-align:left}
.parts{display:grid;grid-template-columns:200px 1fr;gap:14px 28px;text-align:left;font-size:31px;max-width:1500px}
.parts b{color:#2dd4bf}
.foot{position:absolute;bottom:28px;left:80px;right:80px;font-size:20px;color:#6e7681;text-align:center}
.ph{position:absolute;top:92px;right:80px;background:#9e6a03;color:#fff;font-size:22px;padding:6px 14px;
 border-radius:8px;letter-spacing:.04em}"""
COL = {"base": "#9da7b3", "ours": "#2dd4bf", "real": "#f2cc60", "stock": "#9da7b3"}
CW, CG, CY, CH = 540, 40, 780, 190
FOOT_PLAY = ("Each clip generated once on a laptop CPU with the same system and seeds as the frozen GPU code (no picking). "
             "Playback level-matched to -20 LUFS." if "CPU" in (CHECK or {}).get("generated_on", "") else
             "Each clip generated once with the frozen code on a GPU (seed per item, no picking). Playback level-matched to -20 LUFS.")
FOOT_REAL = "Real recording, not generated. Playback level-matched to -20 LUFS."


def card_x(i, n):
    return (WIDTH - (n * CW + (n - 1) * CG)) // 2 + i * (CW + CG)


def wave_box(i, n):
    return card_x(i, n) + 26, CY + CH - 20 - 66, CW - 52, 66   # x, y, w, h of the waveform area


def page(tag, mid, cards=(), active=None, foot="", placeholder=False):
    cs = "".join(f'<div class="card{" on" if k == active else ""}" style="left:{card_x(i, len(cards))}px;'
                 f'--c:{COL[k]}"><div class="lab">{html.escape(lab)}</div><div class="sub">{html.escape(sub)}</div>'
                 f'<div class="wv"></div></div>' for i, (k, lab, sub) in enumerate(cards))
    ph = '<div class="ph">PLACEHOLDER: clip or result not generated yet</div>' if placeholder else ""
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<div class="hdr"><span><b>{html.escape(tag)}</b></span><span>Team 3089 &middot; Track 1</span></div>'
            f'{ph}<div class="mid{"" if cards else " full"}">{mid}</div>{cs}<div class="foot">{html.escape(foot)}</div></body></html>')


def render(name, doc):
    h, png = WORK / "frames" / f"{name}.html", WORK / "frames" / f"{name}.png"
    h.write_text(doc, encoding="utf-8")
    subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--user-data-dir={WORK / 'chrome'}", f"--window-size={WIDTH},{HEIGHT}", f"--screenshot={png}",
                    h.as_uri()], capture_output=True, check=True)
    return png


# ------------------------------------------------------------------ segments
class Seg:
    def __init__(self, name, tag):
        self.name, self.tag, self.scenes = name, tag, []

    def still(self, mid, sec, cards=(), foot="", placeholder=False):
        self.scenes.append({"doc": page(self.tag, mid, cards, None, foot, placeholder), "audio": silence(sec)})

    def play(self, mid, cards, key, src, guess, lead=0.3, tail=0.5, foot=FOOT_PLAY, **trim):
        """mid may be a function of the active card key (to highlight the matching text)"""
        ok = src is not None and Path(src).exists()
        x = load(src, **trim) if ok else silence(guess)
        i = [k for k, _, _ in cards].index(key)
        doc = page(self.tag, mid(key) if callable(mid) else mid, cards, key, foot, not ok)
        self.scenes.append({"doc": doc, "audio": np.concatenate([silence(lead), x, silence(tail)]),
                            "wave": (key, wave_box(i, len(cards)), lead, len(x) / SR)})
        if not ok:
            missing.append(src)
        return ok

    def build(self):
        if self.name in a.reuse.split(",") and (OUT / f"{self.name}.mp4").exists():   # unchanged segment
            return OUT / f"{self.name}.mp4", sum(math.ceil(len(x["audio"]) / SR * FPS) / FPS for x in self.scenes)
        audio, gain, lst, waves, t = [], [], ["ffconcat version 1.0"], {}, 0.0
        for j, s in enumerate(self.scenes):
            n = math.ceil(len(s["audio"]) / SR * FPS)
            x = np.zeros(n * SR // FPS, np.float32)
            x[:len(s["audio"])] = s["audio"]
            audio.append(x)
            gain.append(np.full(len(x), 0.0 if "wave" in s else 1.0, np.float32))
            png = render(f"{self.name}_{j:02d}", s["doc"])
            lst += [f"file '{png.as_posix()}'", f"duration {n / FPS:.6f}"]
            if "wave" in s:
                key, box, lead, dur = s["wave"]
                waves.setdefault((key, box), []).append((t + lead, t + lead + dur))
            t += n / FPS
        lst.append(f"file '{png.as_posix()}'")   # concat demuxer needs the last file twice to honour its duration
        (WORK / f"{self.name}.ffconcat").write_text("\n".join(lst) + "\n", encoding="utf-8")
        wav = WORK / f"{self.name}.wav"
        voice = np.concatenate(audio)
        if not a.no_music:   # never under a voice clip: the bed fades out before each one and back in after
            g = np.concatenate(gain)
            on = np.flatnonzero(g == 0)
            if len(on):      # keep the fade entirely inside the still scenes, so no music overlaps a clip's audio
                k = int(0.6 * SR)
                g2 = g.copy()
                for i in np.flatnonzero(np.diff(g) != 0):
                    g2[max(0, i - k):i + k + 1] = np.minimum(g2[max(0, i - k):i + k + 1], 0)
                g = g2
            voice = voice + bed(g)
        sf.write(wav, np.clip(voice, -1, 1), SR, subtype="PCM_16")
        fc, k = [f"[1:a]asplit={len(waves) + 1}[aout]" + "".join(f"[w{i}]" for i in range(len(waves))),
                 "[0:v]fps=30,format=rgba[v0]"], 0
        for i, ((key, (x, y, w, h)), spans) in enumerate(waves.items()):
            on = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in spans)
            fc.append(f"[w{i}]volume=3,showwaves=s={w // 2}x{h // 2}:mode=cline:rate={FPS}:scale=cbrt:draw=full:"
                      f"colors=0x{COL[key][1:]},scale={w}:{h}:flags=neighbor[sw{i}]")
            fc.append(f"[v{k}][sw{i}]overlay=x={x}:y={y}:enable='{on}'[v{k + 1}]")
            k += 1
        fc.append(f"[v{k}]format=yuv420p[vout]")
        out = OUT / f"{self.name}.mp4"
        ff(["-f", "concat", "-safe", "0", "-i", str(WORK / f"{self.name}.ffconcat"), "-i", str(wav),
            "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{t:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", str(out)])
        return out, t


def esc(s):
    return html.escape(s)


def heard(info):
    return esc(info.get("asr", "")) if info.get("asr") else "[transcript from check.json]"


segs, missing = [], []

# 0: the voice: C's real enrollment window (the only part of C the system hears)
pr = (CHECK or {}).get("part2_prompts", {})
win = next((v for d in pr.values() for v in d.values()), [[0.0, 8.0], ""])[0] if pr else [0.0, 8.0]
s = Seg("0_voice", "The voice \u00b7 Part 2 speaker C")
s.play(f'<div class="title">One voice for the whole demo</div>'
       f'<div class="line">Speaker C from our own Part 2 test set, who agreed to this demo. C recorded only English.<br>'
       f'Every clip that follows is cloned from this window of C&rsquo;s clip ({win[0]:.1f}&ndash;{win[1]:.1f} s):</div>',
       [("real", "REAL", "C's own voice (English)")], "real", ENROLL, 8.0, lead=0.5, tail=0.7, foot=FOOT_REAL,
       start=win[0], end=win[1])
segs.append(s)

# 1: Parts 1+2, Maithili: voice-gain baseline vs ours
s = Seg("1_maithili", "Parts 1 + 2 \u00b7 Maithili")
s.still('<div class="title">C&rsquo;s cloned voice, speaking Maithili</div>'
        '<div class="line">C never spoke Maithili. Two of our own Part 1 sentences.</div>'
        '<div class="line"><b>Baseline:</b> voice-gain model, the same recipe on the baseline Part 1 manifest (10,031 clips, 18.06 h)<br>'
        '<b>Ours:</b> OmniVoice v1, fine-tuned on our Part 1 pipeline manifest (4,338 clips, 7.56 h)</div>', 5.0)
MAI_CARDS = [("base", "BASELINE", "voice-gain model, baseline data"), ("ours", "OURS", "OmniVoice v1, our Part 1 data")]
for sid in a.mai.split(","):
    mid = f'<div class="text">{esc(MAI[sid])}</div><div class="gloss">{esc(GLOSS[sid])}</div>'
    s.still(mid, 1.6, MAI_CARDS, FOOT_PLAY)
    for key, d in (("base", "omnivoice_baseline_k0"), ("ours", "omnivoice_v1_k0")):
        s.play(mid, MAI_CARDS, key, clip("mai", d, sid)[0], 5.0, tail=0.5 if key == "base" else 0.9)
segs.append(s)

# 2: Part 3, a mixed-language reply: the same v1 voice reads sarvam-m's rewrite, then our frontend's
rid = a.reply
R = REW[rid]
lang = LANG["hi" if rid.startswith("hi") else "ta"]
s = Seg("2_reply", f"Part 3 \u00b7 mixed-language agent reply ({lang}-English)")
s.still(f'<div class="title">An agent reply with an ID, a date and a time</div>'
        f'<div class="raw">{esc(R["raw"])}</div><div class="gloss">{esc(GLOSS.get(rid, ""))}</div>'
        f'<div class="line">The voice cannot read digits or IDs as written. A text frontend rewrites the reply into '
        f'speakable words first; the same Part 2 voice (v1) then reads each rewrite.</div>', 6.5)
RW_CARDS = [("base", "BASELINE", "sarvam-m + Appendix C prompt"), ("ours", "OURS", "Qwen2.5-1.5B + LoRA, verifier")]


def rw_mid(active):
    box = lambda k, t, txt: (f'<div class="rwbox{" on" if k == active else ""}" style="--c:{COL[k]}"><h4>{t}</h4>'  # noqa: E731
                             f'<p>{esc(txt)}</p></div>')
    return (f'<div class="raw" style="font-size:32px;color:#8b949e">{esc(R["raw"])}</div>'
            f'<div class="rw">{box("base", "BASELINE REWRITE (sarvam-m)", R["base"])}'
            f'{box("ours", "OUR FRONTEND&rsquo;S REWRITE", R["ours"])}</div>')


s.still(rw_mid(None), 3.0, RW_CARDS, FOOT_PLAY)
info = {}
for key, d in (("base", "baseline"), ("ours", "system")):
    p, info[key] = clip("part3", d, rid)
    s.play(rw_mid, RW_CARDS, key, p, 10.0, tail=0.6 if key == "base" else 1.0)
s.still(f'<div class="title" style="font-size:52px">What the listener hears</div>'
        f'<div class="line">Whisper-large-v3 transcript of each clip:</div>'
        f'<div class="line" style="font-size:28px"><b style="color:{COL["base"]}">Baseline:</b> {heard(info["base"])}<br>'
        f'<b style="color:{COL["ours"]}">Ours:</b> {heard(info["ours"])}</div>'
        f'<div class="stat">Facts and names correct in the audio, Part 3 test set (lenient), Tamil-English:<br>'
        f'baseline <span class="n">0.313</span> &rarr; ours <span class="n" style="color:{COL["ours"]}">0.740</span>'
        f' &nbsp;&middot;&nbsp; Hindi-English: <span class="n">0.857</span> &rarr; <span class="n">0.857</span></div>',
        8.0, placeholder=not info["ours"])
segs.append(s)

# 3: Part 2, cross-language: C (English) in Hindi, then (3b) in Tamil
fmt = lambda v: f"{v:.3f}" if v is not None else "&ndash;"  # noqa: E731


def xl_segment(xl, name, again=False):
    xlang = LANG[xl.split("_")[1]]
    s = Seg(name, "Part 2 \u00b7 cross-language cloning")
    s.still(f'<div class="title">{"Same voice, and in " + xlang if again else "Same voice, another language: " + xlang}</div>'
            f'<div class="line">C was cloned from English only.<br>'
            f'<b>Real</b> {xlang} recording by C &rarr; <b>stock OmniVoice</b> (baseline) &rarr; <b>ours</b> (v1 fine-tune)</div>',
            3.0 if again else 4.0)
    cards = [("real", "REAL", f"C's own {xlang} recording"), ("stock", "BASELINE", "stock OmniVoice (c5fdb5cc)"),
             ("ours", "OURS", "OmniVoice v1 fine-tune")]
    mid = f'<div class="text" style="font-size:52px">{esc(SENT[xl])}</div><div class="gloss">{esc(GLOSS[xl])}</div>'
    s.still(mid, 1.6, cards, FOOT_PLAY)
    s.play(mid, cards, "real", TS / "answers" / f"{xl}.wav", 7.0, foot=FOOT_REAL)
    info = {}
    for key, d in (("stock", "omnivoice_k0"), ("ours", "omnivoice_v1_k0")):
        p, info[key] = clip("xl", d, xl)
        s.play(mid, cards, key, p, 7.0)
    pooled = {"Hindi": ("0.922", "0.955"), "Tamil": ("0.855", "0.904")}[xlang]
    s.still(f'<div class="title" style="font-size:52px">How close to C&rsquo;s real voice?</div>'
            f'<div class="stat">This sentence, WavLM-SV similarity to C&rsquo;s real recording:<br>'
            f'baseline <span class="n">{fmt(info["stock"].get("sim_real_recording"))}</span> &nbsp;&middot;&nbsp; '
            f'ours <span class="n" style="color:{COL["ours"]}">{fmt(info["ours"].get("sim_real_recording"))}</span></div>'
            f'<div class="line">Pooled Part 2 test (75 items, 34 speakers), {xlang} targets, baseline &rarr; ours:<br>'
            f'probability the output is in the target language <b>{pooled[0]} &rarr; {pooled[1]}</b></div>',
            6.0, placeholder=not info["ours"])
    segs.append(s)
    return xlang, info


xl = a.xl
xlang, xinfo = xl_segment(xl, "3_language")
if a.xl2:
    xl_segment(a.xl2, "3b_language", again=True)

# 4: Part 4, our evaluator vs the baseline evaluator, on the clips above
s = Seg("4_evaluator", "Part 4 \u00b7 automatic evaluator")
P4 = CL / "part4"
rows_html, have4 = "", False
if CHECK and (P4 / "part4_ours.csv").exists() and (P4 / "part4_baseline.csv").exists():
    man = {r["clip_id"]: r["audio_path"].replace("\\", "/") for r in csv.DictReader(open(P4 / "manifest.csv", encoding="utf-8"))}
    sc = {}
    for ev in ("ours", "baseline"):
        for r in csv.DictReader(open(P4 / f"part4_{ev}.csv", encoding="utf-8")):
            sc.setdefault(man.get(r["clip_id"]), {})[(ev, r["criterion"])] = float(r["score"])
    shown = [("Maithili", "BASELINE", "mai", "omnivoice_baseline_k0", a.mai.split(",")[0]),
             ("Maithili", "OURS", "mai", "omnivoice_v1_k0", a.mai.split(",")[0]),
             (f"Reply ({lang})", "BASELINE", "part3", "baseline", rid), (f"Reply ({lang})", "OURS", "part3", "system", rid),
             (xlang, "BASELINE", "xl", "omnivoice_k0", xl), (xlang, "OURS", "xl", "omnivoice_v1_k0", xl)]
    for what, who, seg, d, item in shown:
        p, _ = clip(seg, d, item)
        v = sc.get(str(p.relative_to(CL)).replace("\\", "/"), {})
        cells = "".join(f'<td class="n">{v[(ev, c)]:.2f}</td>' if (ev, c) in v else "<td>&ndash;</td>"
                        for ev in ("ours", "baseline") for c in ("naturalness", "pronunciation", "speaker_similarity"))
        have4 |= bool(v)
        rows_html += (f'<tr><td class="l">{esc(what)}</td><td class="l" style="color:{COL["ours" if who == "OURS" else "base"]}">'
                      f'{who}</td>{cells}</tr>')
# frozen Part 4 result (Part4/naturalness/design_choices.md, MANGO dev split): agreement with listener ratings
AGREE = ('<div class="stat" style="font-size:30px">Naturalness, agreement with human listeners (held-out ratings): '
         'Hindi <span class="n">0.09</span> &rarr; <span class="n" style="color:#2dd4bf">0.41</span> '
         '&nbsp;&middot;&nbsp; Tamil <span class="n">0.50</span> &rarr; <span class="n" style="color:#2dd4bf">0.77</span>'
         '<br><span style="font-size:24px;color:#8b949e">baseline evaluator &rarr; ours; listener ceiling 0.47 / 0.81</span></div>')
DESC = ('<div class="line" style="font-size:27px"><b>Our evaluator:</b> naturalness = ridge on wav2vec2 + UTMOS (trained on MANGO), '
        'pronunciation = MMS-1b CTC, similarity = ECAPA-TDNN<br><b>Baseline evaluator:</b> UTMOS, Whisper CER, WavLM-SV</div>')
if have4:
    s.still('<div class="title" style="font-size:52px">Part 4: scoring the clips automatically</div>' + DESC +
            '<table><tr><th></th><th></th><th colspan="3">OUR EVALUATOR</th><th colspan="3">BASELINE EVALUATOR</th></tr>'
            '<tr><th>clip</th><th>system</th><th>natural.</th><th>pronun.</th><th>similarity</th>'
            '<th>natural.</th><th>pronun.</th><th>similarity</th></tr>' + rows_html + '</table>'
            '<div class="line" style="font-size:22px">Maithili clips are scored with the Hindi models (Part 4 covers Hindi and Tamil).</div>',
            11.0)
    s.still('<div class="title" style="font-size:52px">Is our evaluator better?</div>' + AGREE, 5.0)
else:   # no scores from the GPU run: show the frozen Part 4 result instead of an empty table
    s.still('<div class="title" style="font-size:52px">Part 4: an automatic evaluator</div>' + DESC + AGREE, 9.0)
segs.append(s)

# 5: a failure that remains: digits read raw by the Part 2 voice
fid = a.failure
span, should, en = FAIL[fid]
s = Seg("5_failure", "A failure that remains \u00b7 Part 2")
s.still('<div class="title">Numbers written as digits</div>'
        '<div class="line">Without the Part 3 frontend, the Part 2 voice reads raw text. A Maithili sentence with a numeral:</div>', 3.0)
FCARDS = [("ours", "OURS", "OmniVoice v1")]
mid = (f'<div class="text">{esc(MAI[fid]).replace(esc(span), f"<mark>{esc(span)}</mark>")}</div>'
       f'<div class="gloss">{esc(GLOSS[fid])}</div>')
s.still(mid, 1.6, FCARDS, FOOT_PLAY)
p, finfo = clip("mai", "omnivoice_v1_k0", fid)
s.play(mid, FCARDS, "ours", p, 5.0, tail=0.9)
s.still(f'<div class="title" style="font-size:52px">What goes wrong, and why</div>'
        f'<div class="line">Should say <b>{esc(should)}</b> ({esc(en)}). Whisper-large-v3 heard:<br>'
        f'<span class="text" style="font-size:40px">{heard(finfo)}</span></div>'
        f'<div class="line">Why: the Part 2 voice has no number normaliser, so digits are read as raw symbols. '
        f'On the Part 2 test, CER is <b>0.06</b> on plain sentences but <b>0.40</b> on the 13 with digits or symbols. '
        f'In the full pipeline the Part 3 frontend rewrites numbers before the voice reads them.</div>',
        8.0, placeholder=not finfo)
segs.append(s)

# 6: close
s = Seg("6_close", "Team 3089 \u00b7 Track 1")
s.still('<div class="title">Thank you</div>'
        '<div class="parts"><b>Part 1</b><span>Maithili data pipeline: 4,338 pairs, 7.56 h</span>'
        '<b>Part 2</b><span>OmniVoice fine-tuned on that data: Part-2/final_results.md</span>'
        '<b>Part 3</b><span>Text frontend for mixed-language replies: Part3/README.md</span>'
        '<b>Part 4</b><span>Automatic evaluator: Part4/evaluate.py</span></div>'
        '<div class="line">Frozen code: commit 43128ae (repo rime-inter-iit) &middot; clips: demo/kaggle &middot; '
        'speaker consent forms kept by the team</div>', 7.0)
segs.append(s)

# ------------------------------------------------------------------ build
parts, total = [], 0.0
for s in segs:
    out, t = s.build()
    parts.append(out)
    total += t
    print(f"{out.name:20} {t:6.1f} s")
intro = Path(a.intro)
seq = ([intro] if intro.exists() else []) + parts
# join with a re-encode, so the intro may differ in audio rate/layout or timebase
inputs = sum((["-i", str(p)] for p in seq), [])
norm = "".join(f"[{i}:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,"
               f"fps={FPS},format=yuv420p,setsar=1[v{i}];[{i}:a]aresample={SR},aformat=channel_layouts=stereo[a{i}];"
               for i in range(len(seq)))
ff([*inputs, "-filter_complex", norm + "".join(f"[v{i}][a{i}]" for i in range(len(seq))) +
    f"concat=n={len(seq)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
    "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", str(OUT / a.name)])
info = ff(["-i", str(OUT / a.name), "-f", "null", "-"])
d = info[info.rindex("time=") + 5:].split()[0]
h, m_, sec = d.split(":")
total_all = int(h) * 3600 + int(m_) * 60 + float(sec)
print(f"{a.name}  {total_all:6.1f} s  ({int(total_all // 60)}:{total_all % 60:04.1f})"
      + ("  intro included" if intro.exists() else "  (no intro yet: demo/video/intro/intro.mp4)"))
if total_all > 240:
    print("WARNING: longer than the 4:00 limit")
# VS Code's preview cannot play AAC: WebM copies (VP9 + Opus) for previewing in the editor; the .mp4 is the deliverable
(OUT / "preview").mkdir(exist_ok=True)
ff(["-i", str(OUT / a.name), "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-deadline", "realtime", "-cpu-used", "8",
    "-row-mt", "1", "-c:a", "libopus", "-b:a", "128k", str(OUT / "preview" / (Path(a.name).stem + ".webm"))])
print(f"preview for VS Code: out/preview/{Path(a.name).stem}.webm")
print("placeholders (not generated yet):" if missing else "all clips present", *missing, sep="\n  ")
