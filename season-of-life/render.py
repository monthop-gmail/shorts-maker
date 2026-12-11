import sys, os, json, math, subprocess, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script import CLIPS
import scenes as SC

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))

def _find_font(bold):
    """Thai font: $SHORTS_FONT / $SHORTS_FONT_BOLD, else the first that exists (Linux, macOS, Windows)."""
    import os as _os
    env = _os.environ.get("SHORTS_FONT_BOLD" if bold else "SHORTS_FONT")
    cands = ([env] if env else []) + ([
        "/usr/share/fonts/opentype/tlwg/Loma-Bold.otf", "/System/Library/Fonts/Supplemental/Thonburi.ttc",
        "/System/Library/Fonts/Thonburi.ttc", "/Library/Fonts/Thonburi.ttc", "C:/Windows/Fonts/LeelaUIb.ttf",
        "C:/Windows/Fonts/tahomabd.ttf"] if bold else [
        "/usr/share/fonts/opentype/tlwg/Loma.otf", "/System/Library/Fonts/Supplemental/Thonburi.ttc",
        "/System/Library/Fonts/Thonburi.ttc", "/Library/Fonts/Thonburi.ttc", "C:/Windows/Fonts/LeelawUI.ttf",
        "C:/Windows/Fonts/tahoma.ttf"])
    for p in cands:
        if p and _os.path.exists(p): return p
    raise SystemExit("ไม่พบฟอนต์ไทย: ตั้ง SHORTS_FONT และ SHORTS_FONT_BOLD เป็น path ของไฟล์ฟอนต์")
FB = _find_font(True)
FR = _find_font(False)
XF = 0.6
DURS = json.load(open(f"{HERE}/durs.json")) if os.path.exists(f"{HERE}/durs.json") else {}
VO_AT = 0.5
END = 3.8

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

def plan(clip):
    c = CLIPS[clip]; out = []
    for i, ln in enumerate(c["lines"]):
        out.append(dict(scene=ln["scene"], sub=ln["sub"], dur=max(4.4, DURS[clip][i] * 1.2 + 1.5), vo=i))
    out.append(dict(scene="end", sub="", dur=END, vo=None))
    return out

# ---------- text layers (RGBA numpy, full width) ----------
_fonts = {}
def F(sz, b=True):
    k = (sz, b)
    if k not in _fonts: _fonts[k] = ImageFont.truetype(FB if b else FR, sz)
    return _fonts[k]

def text_rgba(lines, sz, col=(255, 255, 255), bold=True, gap=1.3, shadow=6):
    f = F(sz, bold); lh = int(sz * gap)
    im = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        c = col
        if isinstance(ln, tuple): ln, c = ln
        x = (W - d.textlength(ln, font=f)) / 2; y = 14 + i * lh
        if shadow:
            for dx, dy in ((0, shadow), (shadow // 2, shadow), (-shadow // 2, shadow // 2)):
                d.text((x + dx, y + dy), ln, font=f, fill=(0, 0, 0, 110))
        d.text((x, y), ln, font=f, fill=c + (255,))
    return np.asarray(im)

def blend(frame, rgba, cy, alpha=1.0, dy=0):
    if alpha <= 0.01: return
    h = rgba.shape[0]; y0 = int(cy - h / 2 + dy); y1 = y0 + h
    a0, a1 = max(0, -y0), h - max(0, y1 - H)
    y0c, y1c = max(0, y0), min(H, y1)
    src = rgba[a0:a1]
    a = (src[:, :, 3:4].astype(np.float32) / 255) * alpha
    reg = frame[y0c:y1c].astype(np.float32)
    frame[y0c:y1c] = (reg * (1 - a) + src[:, :, :3] * a).astype(np.uint8)

SHADE = None
def bottom_shade():
    global SHADE
    if SHADE is None:
        y = np.arange(H, dtype=np.float32)
        s = np.clip((y - H * 0.62) / (H * 0.25), 0, 1) ** 1.2 * 150
        SHADE = np.repeat(s[:, None, None], W, 1).repeat(3, 2).astype(np.uint8)
    return SHADE

# ---------- one scene ----------
class Scene:
    def __init__(self, clip, idx):
        p = plan(clip); self.p = p[idx]; self.clip = clip; self.idx = idx
        name = self.p["scene"] if self.p["scene"] != "end" else "title"
        self.img, self.c0, self.c1 = SC.SCENES[name]()
        self.dur = self.p["dur"]
        subl = [s for s in self.p["sub"].split("|") if s]
        self.sub = text_rgba(subl, 60) if subl else None
        self.header = text_rgba([CLIPS[clip]["header"]], 38, (255, 240, 215), bold=False, shadow=3)
        self.extra = []
        sc = self.p["scene"]
        if sc == "title":
            self.extra = [(text_rgba(["ฤดูกาลแห่งชีวิต"], 128, (255, 226, 160)), 760, 0.6),
                          (text_rgba(["ภาค 1 · บ้านทุ่งคา"], 56, (240, 230, 220), bold=False), 930, 1.4),
                          (text_rgba(["นวนิยายโดย ใบไผ่เขียว"], 44, (215, 205, 200), bold=False), 1030, 2.0)]
        elif sc == "ch1title":
            self.extra = [(text_rgba(["ตอนที่ 1"], 72, (255, 225, 170)), 620, 0.3),
                          (text_rgba(["ไร่ถั่วลิสง..", "ไร่แห่งชีวิต"], 120), 830, 0.8)]
        elif sc == "end":
            self.extra = [(text_rgba(["ติดตามตอนต่อไป"], 64, (230, 225, 220), bold=False), 700, 0.2),
                          (text_rgba(CLIPS[clip]["next"].split("  "), 92, (255, 226, 160)), 880, 0.6)]
        elif sc == "lizard":
            self.count = [text_rgba([f"แย้ {n} ตัว"], 70, (255, 240, 200)) for n in range(1, 9)]

    def frame(self, t):
        k = ease(t / self.dur)
        cx, cy, z = [a + (b - a) * k for a, b in zip(self.c0, self.c1)]
        s = z * W / SC.SW
        hw, hh = W / 2 / s, H / 2 / s
        cx = min(max(cx, hw), SC.SW - hw); cy = min(max(cy, hh), SC.SH - hh)
        M = np.float32([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]])
        f = cv2.warpAffine(self.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        sc = self.p["scene"]
        if sc in ("title", "end", "ch1title", "dawn"):  # fireflies / twinkles
            rng = np.random.default_rng(self.idx * 7 + 1)
            P = rng.uniform(0, 1, (26, 4))
            for px, py, ph, sp in P:
                x = int((px * W + 40 * math.sin(t * sp * 1.5 + ph * 6)) % W)
                y = int(H * (0.35 + 0.55 * py) - t * 25 * sp)
                a = 0.5 + 0.5 * math.sin(t * 3 * sp + ph * 6)
                cv2.circle(f, (x, y), 4, (255, int(220 + 30 * a), int(140 + 60 * a)), -1, cv2.LINE_AA)
        if self.sub is not None:
            f = cv2.subtract(f, bottom_shade())
            a = ease((t - 0.25) / 0.6)
            blend(f, self.sub, 1580, a, (1 - a) * 30)
        blend(f, self.header, 150, 0.85)
        for rgba, cy_, st in self.extra:
            a = ease((t - st) / 0.7); blend(f, rgba, cy_, a, (1 - a) * 40)
        if sc == "lizard":
            n = int(min(8, max(0, (t - 2.5) / ((self.dur - 3.2) / 8) + 1)))
            if t > 2.5 and n >= 1: blend(f, self.count[n - 1], 330, 1.0)
        return f

def render(clip, idx):
    p = plan(clip); sc = Scene(clip, idx)
    nxt = Scene(clip, idx + 1) if idx + 1 < len(p) else None
    nf = nxt.frame(0) if nxt else None
    n = int(round(sc.dur * FPS))
    tmp = f"{HERE}/out/{clip}_{idx:02d}.tmp.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                           "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS; f = sc.frame(t)
        if idx == 0 and t < 0.6: f = cv2.convertScaleAbs(f, alpha=t / 0.6)
        if nxt is not None and t > sc.dur - XF:
            k = (t - (sc.dur - XF)) / XF; f = cv2.addWeighted(f, 1 - k, nf, k, 0)
        if nxt is None and t > sc.dur - 0.8: f = cv2.convertScaleAbs(f, alpha=max(0, (sc.dur - t) / 0.8))
        pr.stdin.write(f.tobytes())
    pr.stdin.close()
    if pr.wait() != 0: sys.exit(f"{clip} {idx} failed")
    os.replace(tmp, f"{HERE}/out/{clip}_{idx:02d}.mp4")

def audio(clip, with_vo):
    sr = 44100; p = plan(clip); total = sum(x["dur"] for x in p)
    t = np.arange(int(sr * total)) / sr; out = np.zeros_like(t)
    # warm drone + slow pentatonic plucks (C D E G A)
    for fq, a in ((130.81, 0.05), (196.0, 0.035), (261.63, 0.02)):
        out += a * np.sin(2 * np.pi * fq * t) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t))
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33]
    melody = [0, 2, 3, 4, 3, 2, 0, 1, 2, 4, 5, 4, 3, 2, 1, 0]
    beat = 0.75
    for i in range(int(total / beat)):
        if i % 8 in (3, 7): continue
        st = i * beat; fq = scale[melody[i % len(melody)]]
        a, b = int(st * sr), min(len(t), int((st + 2.5) * sr)); tt = t[a:b] - st
        env = np.exp(-tt * 2.2) * np.minimum(1, tt * 200)
        out[a:b] += 0.09 * env * (np.sin(2 * np.pi * fq * tt) + 0.4 * np.sin(4 * np.pi * fq * tt) + 0.15 * np.sin(6 * np.pi * fq * tt))
    if with_vo: out *= 0.5
    if with_vo:
        st = 0.0
        for x in p:
            if x["vo"] is not None:
                with wave.open(f"{HERE}/vo_{clip}_{x['vo']}.wav") as w:
                    vsr = w.getframerate(); v = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32767
                v = np.interp(np.arange(0, len(v) * sr / vsr) * vsr / sr, np.arange(len(v)), v)
                a = int((st + VO_AT) * sr); b = min(len(out), a + len(v)); out[a:b] += v[:b - a] * 0.85
            st += x["dur"]
    out *= np.clip(t / 1.0, 0, 1) * np.clip((total - t) / 1.5, 0, 1)
    out = out / max(1e-6, np.abs(out).max()) * 0.85
    name = f"{HERE}/out/{clip}_{'vo' if with_vo else 'music'}.wav"
    with wave.open(name, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs(f"{HERE}/out", exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "still":   # still clip idx t
        clip, idx, t = sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
        cv2.imwrite(f"{HERE}/out/still_{clip}_{idx}.jpg", cv2.cvtColor(Scene(clip, idx).frame(t), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
    elif cmd == "jobs":
        for clip in CLIPS:
            for i in range(len(plan(clip))): print(clip, i)
    elif cmd == "scene":
        render(sys.argv[2], int(sys.argv[3]))
    elif cmd == "audio":
        for clip in CLIPS: audio(clip, False); audio(clip, True)
