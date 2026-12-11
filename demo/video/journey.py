"""demo_journey.mp4 (Team 3089, Track 1), demo only, narrated: Parts 1+2 (data filter, then the voice speaking
Maithili), then one Part 3 reply (ta-en-018) through Parts 3+2+4, in Part 2 speaker C cloned voice. Narration: Kokoro
(stock voice, not a clone), made by narrate.py, spoken only over text frames and before clips, never over a clip.
Private: cloned voice, keep out of git and off public sites."""
import argparse
import csv
import html
import json
import math
import zlib
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DEMO = REPO / "demo"
CODE = HERE.parent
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
ap.add_argument("--intro", default="", help="optional intro video to put first (none by default)")
ap.add_argument("--dump-narration", action="store_true")
ap.add_argument("--dry", action="store_true")
ap.add_argument("--reuse", default="", help="comma-separated segment names whose out/<name>.mp4 is kept as is")
ap.add_argument("--name", default="demo_journey.mp4", help="output file name in out/")
ap.add_argument("--no-music", action="store_true", help="no background music under the title and stats frames")
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
CL = Path(a.clips)
CHECK = json.load(open(CL / "check.json", encoding="utf-8")) if (CL / "check.json").exists() else None
WORK, OUT = HERE / "build_journey", DEMO / "video" / "out"
for d in (WORK / "frames", OUT):
    d.mkdir(parents=True, exist_ok=True)

ENROLL = TS / "inputs" / "enrollment" / "C_enroll_en.wav"
MAI = {r["sentence_id"]: r["text"] for r in csv.DictReader(open(CODE / "app" / "data" / "maithili_3089.csv", encoding="utf-8"))}
SENT = {r["sentence_id"]: r["text"] for r in csv.DictReader(open(TS / "inputs" / "sentences.csv", encoding="utf-8"))}
REW = {}
for tag, f in (("ours", "system_rewrites.jsonl"), ("base", "baseline_rewrites.jsonl")):   # the bundle the GPU clips were made from
    for line in open(CL / "inputs" / "part3" / f, encoding="utf-8"):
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


NARR_DIR = HERE / "narration"      # wavs made by narrate.py (Kokoro, stock voice af_heart; not a cloned voice)
NARR_BED = 0.35                    # music under narration, relative to the bed under silent text frames
NARR_LINES = {}


def narr(text):
    """the narration wav for this line, level-matched like the clips; None if no line"""
    if not text:
        return None
    key = f"n{zlib.crc32(text.encode()):08x}"
    NARR_LINES[key] = text
    f = NARR_DIR / f"{key}.wav"
    if not f.exists():
        missing.append(f"narration {key}: {text[:40]}")
        return silence(max(1.0, 0.33 * len(text.split())))     # dry run: estimate about 0.33 s a word
    return load(f)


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

    def still(self, mid, sec, cards=(), foot="", placeholder=False, say=None):
        """a text frame held `sec` s, or longer if its narration line `say` needs it"""
        x = narr(say)
        if x is not None:
            x = np.concatenate([silence(0.5), x, silence(0.7)])
            x = np.concatenate([x, silence(max(0.0, sec - len(x) / SR))])
        else:
            x = silence(sec)
        self.scenes.append({"doc": page(self.tag, mid, cards, None, foot, placeholder), "audio": x,
                            "mg": NARR_BED if say else 1.0})

    def play(self, mid, cards, key, src, guess, lead=0.3, tail=0.5, foot=FOOT_PLAY, say=None, **trim):
        """mid may be a function of the active card key (to highlight the matching text).
        `say`: a narration line spoken before the clip starts (never over it)"""
        ok = src is not None and Path(src).exists()
        x = load(src, **trim) if ok else silence(guess)
        n = narr(say)
        pre = np.concatenate([silence(0.4), n]) if n is not None else np.zeros(0, np.float32)
        lead = len(pre) / SR + (0.6 if n is not None else lead)
        x0 = np.concatenate([pre, silence(lead - len(pre) / SR)])
        i = [k for k, _, _ in cards].index(key)
        doc = page(self.tag, mid(key) if callable(mid) else mid, cards, key, foot, not ok)
        self.scenes.append({"doc": doc, "audio": np.concatenate([x0, x, silence(tail)]),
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
            gain.append(np.full(len(x), 0.0 if "wave" in s else s.get("mg", 1.0), np.float32))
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
                for i in np.flatnonzero(np.diff((g == 0).astype(np.int8)) != 0):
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



# frozen Part 4 result (Part4/naturalness/design_choices.md, MANGO dev split): agreement with listener ratings
AGREE_J = ('<div class="stat" style="font-size:36px">Naturalness, agreement with human listeners (held-out ratings),<br>'
           'baseline evaluator &rarr; ours:<br>'
           'Hindi <span class="n">0.09</span> &rarr; <span class="n" style="color:#2dd4bf">0.41</span> '
           '&nbsp;&middot;&nbsp; Tamil <span class="n">0.50</span> &rarr; <span class="n" style="color:#2dd4bf">0.77</span></div>'
           '<div class="line" style="font-size:26px">Listener ceiling: 0.47 (Hindi), 0.81 (Tamil).</div>')
DESC_J = ('<div class="line" style="font-size:27px"><b>Ours:</b> naturalness = ridge on wav2vec2 + UTMOS features (trained on MANGO), '
          'pronunciation = MMS-1b CTC, similarity = ECAPA-TDNN<br><b>Baseline:</b> UTMOS, Whisper CER, WavLM-SV</div>')


# ================================================================== demo only, narrated: Parts 1+2, then Parts 3+2+4
CSS += """
.flow{display:flex;gap:18px;justify-content:center;margin-bottom:10px}
.flow div{font-size:24px;letter-spacing:.06em;padding:10px 22px;border-radius:30px;border:2px solid #30363d;color:#6e7681}
.flow div.done{border-color:#1f6f66;color:#5fb3a8}
.flow div.on{border-color:#2dd4bf;background:#2dd4bf;color:#0d1117;font-weight:700}
.flow span{align-self:center;color:#4d5560;font-size:26px}
.chains{display:flex;flex-direction:column;gap:34px;align-items:center}
.chains .cap{font-size:28px;color:#b1bac4}
.checks{text-align:left;font-size:38px;line-height:1.9}
.checks i{font-style:normal;color:#2dd4bf;font-weight:700;margin-right:18px}
.ex{display:grid;grid-template-columns:1fr 1fr;gap:34px;width:100%;text-align:left}
.ex h4{font-size:24px;letter-spacing:.08em;margin-bottom:12px}
.ex .r{border-bottom:1px solid #30363d;padding:10px 0}
.ex .t{font-family:'Nirmala UI','Segoe UI',sans-serif;font-size:30px;line-height:1.4}
.ex .w{font-size:21px;color:#8b949e;margin-top:2px}
"""
STEP = {1: "Part 1 · Data", 2: "Part 2 · Voice", 3: "Part 3 · Frontend", 4: "Part 4 · Evaluator"}
A, B = [1, 2], [3, 2, 4]
COL["raw"] = "#d2a8ff"


def flow(chain, active):
    cells = [f'<div class="{"on" if i == active else "done" if i < active else ""}">{esc(STEP[p])}</div>'
             for i, p in enumerate(chain)]
    return '<div class="flow">' + "<span>&rarr;</span>".join(cells) + "</div>"


segs, missing = [], []
rid = a.reply
R = REW[rid]
P1 = json.load(open(CODE / "app" / "data" / "parts.json", encoding="utf-8"))["part1"]

# ---- J0: title and the two chains
s = Seg("j0_overview", "Team 3089 · Track 1")
s.still('<div class="title">Our system, end to end</div><div class="chains">'
        f'<div>{flow(A, -1)}<div class="cap">Parts 1 + 2: clean data builds a voice</div></div>'
        f'<div>{flow(B, -1)}<div class="cap">Parts 3 + 2 + 4: an agent reply is made speakable, spoken, then scored</div></div>'
        '</div>', 6.0,
        say="This is Team thirty eighty-nine's system for Track one, shown end to end. We go through it in two chains. "
            "First, Parts one and two, where clean data builds a voice. "
            "Then Parts three, two and four, where one agent reply is made speakable, spoken, and scored.")
segs.append(s)

# ---- J1: chain A, Parts 1 + 2
s = Seg("j1_data_voice", "Parts 1 + 2 · data, then voice")
s.still(flow(A, 0) + '<div class="title" style="font-size:56px">Part 1: filtering the data</div>'
        '<div class="line">Maithili recordings from the ARTPARK-IISc Vaani dataset. A pair is kept only if all three hold:</div>'
        '<div class="checks"><i>&#10003;</i>The text is verbatim what is spoken<br>'
        '<i>&#10003;</i>The audio is clean: enough speech, no clipping<br>'
        '<i>&#10003;</i>The speech is Maithili, not Hindi</div>', 6.0,
        say="Part one builds the training data. We start from the Maithili recordings in the Vaani dataset. "
            "An audio and text pair is kept only if the text is exactly what is spoken, the audio is clean, "
            "and the speech is Maithili, not Hindi.")
KEPT = [(e["text"], "Maithili markers, no Hindi auxiliaries" if "markers" in e["why"] else "clean text, the audio does not sound Hindi")
        for e in P1["examples_kept"][1:4]]
DROP_WHY = {"Hindi auxiliary": "Hindi word in the text", "sounds Hindi": "the audio sounds Hindi",
            "too little speech": "too little speech", "does not match": "the text does not match the audio"}
DROPPED = [(e["text"], next(v for k, v in DROP_WHY.items() if k in e["why"])) for e in P1["examples_dropped"]]
rows = lambda lst: "".join(f'<div class="r"><div class="t">{esc(t)}</div><div class="w">{esc(w)}</div></div>' for t, w in lst)  # noqa: E731
s.still(flow(A, 0) + '<div class="title" style="font-size:48px">Real pairs, through the filter</div>'
        f'<div class="ex"><div><h4 style="color:#2dd4bf">KEPT</h4>{rows(KEPT)}</div>'
        f'<div><h4 style="color:#f85149">DROPPED</h4>{rows(DROPPED)}</div></div>', 9.0,
        foot="Transcripts from the Vaani corpus, as the filter saw them. Reasons read from the rule's per-clip signals.",
        say="Here are real pairs from the corpus. On the left, pairs the filter kept. On the right, pairs it dropped: "
            "one has a Hindi word in the text, one sounds Hindi, one has too little speech, "
            "and in one the text does not match the audio.")
s.still(flow(A, 1) + '<div class="title">Part 2: those pairs fine-tune the voice</div>'
        '<div class="line">OmniVoice fine-tuned on the Part 1 data is our voice. Give it a few seconds of someone '
        'speaking, and it speaks new text in that voice, in a language they never recorded.</div>', 6.0,
        say="Part two fine-tunes the OmniVoice model on that data. Give it a few seconds of someone speaking, "
            "and it speaks new text in their voice, even in a language they never recorded.")
pr = (CHECK or {}).get("part2_prompts", {})
win = next((v for d in pr.values() for v in d.values()), [[0.0, 8.0], ""])[0] if pr else [0.0, 8.0]
s.play(flow(A, 1) + '<div class="title" style="font-size:52px">Speaker C, who agreed to this demo</div>'
       '<div class="line">C recorded only English. This window is all the system hears of C '
       f'({win[0]:.1f}&ndash;{win[1]:.1f} s of C&rsquo;s clip):</div>',
       [("real", "REAL", "C's own voice (English)")], "real", ENROLL, 8.0, tail=0.8, foot=FOOT_REAL,
       start=win[0], end=win[1],
       say="This is speaker C, who agreed to appear in this demo. C recorded only English. "
           "These few seconds are all the system hears.")
MAI_CARDS = [("base", "BASELINE", "same recipe, unfiltered data"), ("ours", "OURS", "our voice, Part 1 data")]
sid = a.mai.split(",")[0]
mid = flow(A, 1) + f'<div class="text">{esc(MAI[sid])}</div><div class="gloss">{esc(GLOSS[sid])}</div>'
s.still(mid, 2.0, MAI_CARDS, FOOT_PLAY,
        say="Now C's cloned voice reads one of our own Maithili sentences. "
            "First the baseline, trained the same way on the unfiltered data. Then ours.")
for key, d in (("base", "omnivoice_baseline_k0"), ("ours", "omnivoice_v1_k0")):
    s.play(mid, MAI_CARDS, key, clip("mai", d, sid)[0], 5.0, lead=0.5, tail=0.7 if key == "base" else 1.2)
segs.append(s)

# ---- J2: chain B, Parts 3 + 2 + 4, on one reply
s = Seg("j2_reply", "Parts 3 + 2 + 4 · one agent reply")
s.still(flow(B, -1) + '<div class="title">One agent reply, through the second chain</div>'
        f'<div class="raw" style="font-size:44px">Passport file number <mark>MA1067234567890</mark>-க்கு appointment '
        f'<mark>January 8, 9:30 AM</mark>.</div><div class="gloss">{esc(GLOSS[rid])}</div>', 6.0,
        say="Now the second chain. Here is a Tamil and English reply that a customer service agent might send. "
            "It has a passport file number, a date, and a time. A voice cannot read symbols like these as written.")
s.still(flow(B, 0) + '<div class="title">Part 3: making the reply speakable</div>'
        '<div class="line">A text frontend rewrites amounts, dates, IDs and names into words, in the reply&rsquo;s own '
        'language and script, before the voice speaks.</div>'
        '<div class="line"><b>Baseline:</b> sarvam-m with the given prompt<br>'
        '<b>Ours:</b> Qwen2.5-1.5B-Instruct with a LoRA adapter and a verifier</div>', 6.0,
        say="Part three is our text frontend. It rewrites amounts, dates, IDs and names into words, "
            "in the reply's own language and script. The baseline is the sarvam model with the given prompt.")


def rw_mid(active, step):
    box = lambda k, t, txt: (f'<div class="rwbox{" on" if k == active else ""}" style="--c:{COL[k]}"><h4>{t}</h4>'  # noqa: E731
                             f'<p>{esc(txt)}</p></div>')
    rawc = COL["raw"] if active == "raw" else "#8b949e"
    return (flow(B, step) + f'<div class="raw" style="font-size:30px;color:{rawc}">{esc(R["raw"])}</div>'
            f'<div class="rw">{box("base", "BASELINE REWRITE (sarvam-m)", R["base"])}'
            f'{box("ours", "OUR FRONTEND&rsquo;S REWRITE", R["ours"])}</div>')


s.still(rw_mid(None, 0), 8.0,
        say="Here are the two rewrites. The baseline switched the whole reply into Hindi script, "
            "with the digits as English words. Ours keeps Tamil, spells the ID one character at a time, "
            "and says the date and time as Tamil words.")
RW_CARDS = [("raw", "AS WRITTEN", "no frontend"), ("base", "BASELINE", "sarvam-m rewrite"), ("ours", "OURS", "our frontend")]
s.still(rw_mid(None, 1), 2.0, RW_CARDS, FOOT_PLAY,
        say="Back to Part two. C's cloned voice reads the reply three ways: as written, with no frontend, "
            "then the baseline rewrite, then ours.")
for key, d in (("raw", "raw"), ("base", "baseline"), ("ours", "system")):
    s.play(lambda k: rw_mid(k, 1), RW_CARDS, key, clip("part3", d, rid)[0], 10.0, lead=0.5,
           tail=0.8 if key != "ours" else 1.2)
s.still(flow(B, 2) + '<div class="title">Part 4: scoring the clips automatically</div>'
        '<div class="line">Part 4 scores every clip for naturalness, pronunciation and speaker similarity, '
        'so systems can be compared without a new listening test each time.</div>' + DESC_J, 6.0,
        say="Finally, Part four, our automatic evaluator. It scores each clip for naturalness, pronunciation, "
            "and speaker similarity, so systems can be compared without running a new listening test each time.")
P4 = CL / "part4"
man = {r["clip_id"]: r["audio_path"].replace("\\", "/") for r in csv.DictReader(open(P4 / "manifest.csv", encoding="utf-8"))}
sc = {}
for ev in ("ours", "baseline"):
    for r in csv.DictReader(open(P4 / f"part4_{ev}.csv", encoding="utf-8")):
        sc.setdefault(man.get(r["clip_id"]), {})[(ev, r["criterion"])] = float(r["score"])
trs = ""
for what, d in (("Reply as written", "raw"), ("Baseline rewrite (sarvam-m)", "baseline"), ("Our rewrite", "system")):
    v = sc.get(f"part3/{d}/{rid}.wav", {})
    if not v:
        missing.append(f"part4 scores for part3/{d}/{rid}.wav")
    cells = "".join(f'<td class="n">{v[(ev, c)]:.2f}</td>' if (ev, c) in v else "<td>&ndash;</td>"
                    for ev in ("ours", "baseline") for c in ("naturalness", "pronunciation", "speaker_similarity"))
    trs += f'<tr><td class="l" style="color:{COL[{"raw": "raw", "baseline": "base", "system": "ours"}[d]]}">{esc(what)}</td>{cells}</tr>'
s.still(flow(B, 2) + '<div class="title" style="font-size:48px">The three clips you just heard, scored</div>'
        '<table><tr><th></th><th colspan="3">OUR EVALUATOR</th><th colspan="3">BASELINE EVALUATOR</th></tr>'
        '<tr><th>clip</th><th>natural.</th><th>pronun.</th><th>similarity</th>'
        '<th>natural.</th><th>pronun.</th><th>similarity</th></tr>' + trs + '</table>'
        '<div class="line" style="font-size:24px">Scores as each evaluator outputs them, on its own scale. '
        'Scored on the GPU with the frozen Part 4 code (Part4/evaluate.py).</div>', 9.0,
        say="Here are the scores for the three clips you just heard, from our evaluator and from the baseline "
            "evaluator, each on its own scale.")
segs.append(s)

# ---- J3: close
s = Seg("j3_close", "Team 3089 · Track 1")
s.still('<div class="title">One voice, two chains, four parts</div>'
        '<div class="parts"><b>Part 1</b><span>filters the Maithili data</span>'
        '<b>Part 2</b><span>a voice fine-tuned on it, cloned from a few seconds of English</span>'
        '<b>Part 3</b><span>a frontend that makes mixed-language replies speakable</span>'
        '<b>Part 4</b><span>an evaluator that scores the result</span></div>'
        '<div class="line" style="font-size:24px">Frozen code: commit 43128ae &middot; speaker consent forms kept by the team</div>',
        6.0,
        say="That is our system, end to end. Clean Maithili data, a voice cloned from a few seconds of English, "
            "a frontend that makes replies speakable, and an evaluator that scores the result. Thank you.")
segs.append(s)

if a.dump_narration:
    json.dump(NARR_LINES, open(NARR_DIR.parent / "narration.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(NARR_LINES), "lines ->", NARR_DIR.parent / "narration.json")
    sys.exit()
if a.dry:
    tot = 0.0
    for sg in segs:
        t = sum(math.ceil(len(x["audio"]) / SR * FPS) / FPS for x in sg.scenes)
        tot += t
        print(f"{sg.name:14} {t:6.1f} s")
    intro_s = 30.0 if a.intro and Path(a.intro).exists() else 0.0
    print(f"segments {tot:.1f} s + intro {intro_s:.0f} s = {tot + intro_s:.1f} s ({int((tot + intro_s) // 60)}:{(tot + intro_s) % 60:04.1f})")
    print("missing:", [m for m in missing if not m.startswith("narration")], "| narration lines missing:",
          sum(m.startswith("narration") for m in missing))
    sys.exit()

# ------------------------------------------------------------------ build
parts, total = [], 0.0
for s in segs:
    out, t = s.build()
    parts.append(out)
    total += t
    print(f"{out.name:20} {t:6.1f} s")
intro = Path(a.intro)
seq = ([intro] if intro.is_file() else []) + parts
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
      + ("  intro included" if intro.is_file() else "  (no intro yet: demo/video/intro/intro.mp4)"))
if total_all > 240:
    print("WARNING: longer than the 4:00 limit")
# VS Code's preview cannot play AAC: WebM copies (VP9 + Opus) for previewing in the editor; the .mp4 is the deliverable
(OUT / "preview").mkdir(exist_ok=True)
ff(["-i", str(OUT / a.name), "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-deadline", "realtime", "-cpu-used", "8",
    "-row-mt", "1", "-c:a", "libopus", "-b:a", "128k", str(OUT / "preview" / (Path(a.name).stem + ".webm"))])
print(f"preview for VS Code: out/preview/{Path(a.name).stem}.webm")
print("placeholders (not generated yet):" if missing else "all clips present", *missing, sep="\n  ")
