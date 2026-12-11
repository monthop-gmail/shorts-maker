import sys, os, math, subprocess, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30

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
FONT = _find_font(True)
FONT_R = _find_font(False)
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def grad(top, bot):
    t = np.linspace(0, 1, H)[:, None, None]
    g = (np.array(top)[None, None] * (1 - t) + np.array(bot)[None, None] * t)
    return np.repeat(g, W, axis=1).astype(np.uint8)

_fc = {}
def font(sz, bold=True):
    k = (sz, bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONT if bold else FONT_R, sz)
    return _fc[k]

_tc = {}
def text_layer(lines, sz, color=(255, 255, 255), bold=True, gap=1.25, shadow=True):
    """Pre-render centered multi-line text to an RGBA image."""
    k = (tuple(lines), sz, color, bold)
    if k in _tc: return _tc[k]
    f = font(sz, bold)
    lh = int(sz * gap)
    img = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        if isinstance(ln, tuple): ln, c = ln
        else: c = color
        w = d.textlength(ln, font=f)
        x = (W - w) / 2; y = 10 + i * lh
        if shadow:
            d.text((x + 4, y + 5), ln, font=f, fill=(0, 0, 0, 120))
        d.text((x, y), ln, font=f, fill=c + (255,))
    _tc[k] = img
    return img

def paste(base, layer, cy, alpha=1.0, dy=0):
    if alpha <= 0: return
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer = layer.copy(); layer.putalpha(a)
    base.alpha_composite(layer, (0, int(cy - layer.height / 2 + dy)))

def fade_text(base, lines, sz, cy, t, start, **kw):
    a = ease((t - start) / 0.5)
    paste(base, text_layer(lines, sz, **kw), cy, a, dy=(1 - a) * 40)

def glow_sun(d, cx, cy, r, color=(255, 236, 160)):
    for i in range(6, 0, -1):
        rr = r + i * 22
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=color + (int(18 + 4 * (6 - i)),))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color + (255,))

SPEC = [(148, 0, 211), (75, 0, 200), (0, 120, 255), (0, 200, 80), (255, 230, 0), (255, 140, 0), (235, 30, 30)]
STARS = rng.integers(0, [W, H], size=(90, 2))

# ---------------- scenes ----------------
BG_NIGHT = grad((8, 14, 40), (22, 50, 110))
BG_DAY = grad((20, 90, 200), (140, 200, 250))
BG_SUNSET = grad((40, 30, 90), (255, 120, 50))
BG_DARK = grad((12, 16, 32), (30, 40, 70))

def s1(t):  # hook 4s
    k = ease(t / 3.0)
    bg = cv2.addWeighted(BG_NIGHT, 1 - k, BG_DAY, k, 0)
    im = Image.fromarray(bg).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    for (x, y) in STARS:
        a = int(200 * (1 - k)); d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255, a))
    glow_sun(d, W // 2, int(1800 - 500 * ease(t / 3.2)), 130)
    im.alpha_composite(ov)
    fade_text(im, ["ทำไมท้องฟ้า", "เป็นสีฟ้า?"], 150, 560, t, 0.2)
    fade_text(im, ["คำตอบใน 30 วินาที ⏱"], 60, 860, t, 1.2) if False else fade_text(im, ["คำตอบใน 30 วินาที"], 62, 860, t, 1.2)
    return im

def s2(t):  # white light = all colours, 6s
    im = Image.fromarray(BG_DARK).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    glow_sun(d, 200, 1050, 90)
    # white beam into prism
    px, py = 560, 1050
    p = ease((t - 0.4) / 0.8)
    d.line((290, 1050, 290 + (px - 290 - 60) * p, 1050), fill=(255, 255, 255, 255), width=14)
    d.polygon([(px - 110, py + 130), (px + 110, py + 130), (px, py - 150)], fill=(200, 230, 255, 70), outline=(220, 240, 255, 255), width=5)
    q = ease((t - 1.3) / 1.2)
    for i, c in enumerate(SPEC):
        ang = math.radians(-16 + i * 5.3)
        L = 520 * q
        x0, y0 = px + 40, py
        d.line((x0, y0, x0 + L * math.cos(ang), y0 + L * math.sin(ang)), fill=c + (255,), width=16)
    im.alpha_composite(ov)
    fade_text(im, ["แสงแดดดูเป็นสีขาว"], 90, 420, t, 0.2)
    fade_text(im, ["แต่จริงๆ คือ", ("ทุกสีรวมกัน", (255, 220, 90))], 90, 1560, t, 1.6)
    return im

def wave_pts(x0, x1, y, amp, wl, phase):
    xs = np.arange(x0, x1, 4)
    return [(float(x), float(y + amp * math.sin((x / wl) * 2 * math.pi - phase))) for x in xs]

SC_DOTS = None
def s3(t):  # rayleigh, 7s
    global SC_DOTS
    im = Image.fromarray(BG_DARK).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    # air molecule
    mx, my = 540, 1000
    for r, a in ((60, 40), (40, 90)):
        d.ellipse((mx - r, my - r, mx + r, my + r), fill=(180, 200, 230, a))
    d.ellipse((mx - 24, my - 24, mx + 24, my + 24), fill=(200, 215, 240, 255))
    ph = t * 9
    # red wave passes straight through
    d.line(wave_pts(0, W, 1300, 28, 230, ph), fill=(240, 60, 60, 255), width=10)
    # blue wave arrives, then scatters
    reach = min(mx, 60 + t * 500)
    d.line(wave_pts(0, reach, 1000, 26, 110, ph * 1.8), fill=(70, 150, 255, 255), width=10)
    if t > 1.0:
        for i in range(14):
            ang = i * 2 * math.pi / 14 + 0.2
            rr0 = 70
            for j in range(3):
                rr = rr0 + ((t - 1.0) * 260 + j * 120) % 380
                a = int(255 * max(0, 1 - rr / 450))
                x, y = mx + rr * math.cos(ang), my + rr * math.sin(ang)
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(90, 170, 255, a))
    im.alpha_composite(ov)
    fade_text(im, ["แสงกระทบโมเลกุลอากาศ"], 80, 330, t, 0.2)
    fade_text(im, [("แสงสีฟ้า", (110, 180, 255)), "กระเจิงไปทั่วฟ้า"], 80, 560, t, 1.3)
    fade_text(im, [("มากกว่าแสงสีแดง ~5 เท่า", (255, 220, 90))], 66, 1520, t, 2.8)
    fade_text(im, ["เพราะคลื่นสั้นกว่า"], 60, 1640, t, 3.6, color=(200, 210, 230), bold=False)
    return im

def s4(t):  # why not violet, 6s
    im = Image.fromarray(BG_DAY).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    # two bars: violet small, blue big
    base = 1450
    hv = 260 * ease((t - 0.8) / 0.8); hb = 560 * ease((t - 1.0) / 0.8)
    d.rounded_rectangle((250, base - hv, 470, base), 24, fill=(150, 70, 220, 255))
    d.rounded_rectangle((610, base - hb, 830, base), 24, fill=(40, 120, 255, 255))
    im.alpha_composite(ov)
    fade_text(im, ["แล้วทำไมไม่เป็น", ("สีม่วง?", (235, 200, 255))], 96, 420, t, 0.1)
    lab = text_layer(["ม่วง"], 56); im.alpha_composite(lab.crop((W//2-200, 0, W//2+200, lab.height)), (160, base + 10)) if t > 0.8 else None
    lab2 = text_layer(["ฟ้า"], 56); im.alpha_composite(lab2.crop((W//2-200, 0, W//2+200, lab2.height)), (520, base + 10)) if t > 1.0 else None
    fade_text(im, ["แดดมีแสงม่วงน้อยกว่า", "และตาเราไวต่อสีฟ้ามากกว่า"], 64, 1700, t, 2.2)
    return im

def s5(t):  # sunset, 7s
    k = ease((t - 0.3) / 4.5)
    bg = cv2.addWeighted(BG_DAY, 1 - k, BG_SUNSET, k, 0)
    im = Image.fromarray(bg).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    sy = int(900 + 650 * k)
    col = tuple(int(a * (1 - k) + b * k) for a, b in zip((255, 240, 170), (255, 110, 40)))
    glow_sun(d, W // 2, sy, int(110 + 40 * k), col)
    d.rectangle((0, 1640, W, H), fill=(20, 18, 40, 255))  # horizon ground
    im.alpha_composite(ov)
    fade_text(im, ["ตอนเย็น แสงต้องผ่าน", "อากาศไกลกว่าเดิมมาก"], 76, 400, t, 0.2)
    fade_text(im, ["สีฟ้ากระเจิงหายไประหว่างทาง", ("เหลือแต่สีส้ม-แดง", (255, 225, 120))], 72, 1790 - 1790 + 640 + 0 if False else 680, t, 2.6)
    return im

def s6(t):  # outro, 4s
    im = Image.fromarray(BG_NIGHT).convert("RGBA")
    fade_text(im, ["ปรากฏการณ์นี้เรียกว่า"], 66, 640, t, 0.1, color=(200, 210, 230), bold=False)
    fade_text(im, [("การกระเจิงแบบเรย์ลี", (130, 190, 255))], 100, 800, t, 0.5)
    fade_text(im, ["Rayleigh scattering"], 70, 930, t, 0.8, color=(220, 225, 240), bold=False)
    fade_text(im, ["กดติดตาม", "ดูวิทย์สั้นๆ ทุกวัน"], 70, 1350, t, 1.6, color=(255, 220, 90))
    return im

BASE = [(s1, 4.0), (s2, 6.0), (s3, 7.0), (s4, 6.0), (s5, 7.0), (s6, 4.5)]
import wave as _w
def _vlen(i):
    with _w.open(f"{OUT}/vo{i}.wav") as f: return f.getnframes() / f.getframerate()
VO_START = 0.4
NEW = [max(4.0, _vlen(0) + 1.4), _vlen(1) + 1.1, _vlen(2) + 1.1, _vlen(3) + 1.1, _vlen(4) + 1.1, _vlen(5) + 3.0]
def _stretch(fn, k): return lambda t: fn(t * k)
SCENES = [(_stretch(fn, od / nd), nd) for (fn, od), nd in zip(BASE, NEW)]
XF = 0.4  # crossfade into next scene, done inside the outgoing file

def render_scene(i):
    fn, dur = SCENES[i]
    nxt = SCENES[i + 1][0] if i + 1 < len(SCENES) else None
    n = int(round(dur * FPS))
    tmp = f"{OUT}/scene{i}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS
        a = np.asarray(fn(t).convert("RGB"))
        if i == 0 and t < 0.3:
            a = cv2.convertScaleAbs(a, alpha=t / 0.3)
        if nxt and t > dur - XF:
            k = (t - (dur - XF)) / XF
            b = np.asarray(nxt(0.0).convert("RGB"))
            a = cv2.addWeighted(a, 1 - k, b, k, 0)
        if not nxt and t > dur - 0.5:
            a = cv2.convertScaleAbs(a, alpha=(dur - t) / 0.5)
        p.stdin.write(a.tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, f"{OUT}/scene{i}.mp4")
    else:
        sys.exit(f"scene {i} failed")

def music():
    sr = 44100; total = sum(d for _, d in SCENES)
    t = np.arange(int(sr * total)) / sr
    chords = [[220.0, 277.18, 329.63], [196.0, 246.94, 293.66], [174.61, 220.0, 261.63], [196.0, 246.94, 329.63]]
    out = np.zeros_like(t)
    seg = 4.0
    for ci in range(int(total / seg) + 1):
        ch = chords[ci % 4]; s0 = ci * seg
        m = (t >= s0) & (t < s0 + seg + 1.0)
        tt = t[m] - s0
        env = np.minimum(1, tt / 1.0) * np.clip((seg + 1.0 - tt) / 1.5, 0, 1)
        for fq in ch:
            out[m] += env * (np.sin(2 * np.pi * fq * tt) + 0.3 * np.sin(2 * np.pi * fq * 2 * tt)) * 0.06
        # soft pluck on each beat
        for b in range(4):
            bm = (tt >= b) & (tt < b + 0.8)
            tb = tt[bm] - b
            out[np.where(m)[0][bm]] += 0.08 * np.exp(-tb * 5) * np.sin(2 * np.pi * ch[b % 3] * 2 * tb)
    out *= 0.45
    starts = np.cumsum([0] + [d for _, d in SCENES])[:-1]
    for i, st in enumerate(starts):
        with wave.open(f"{OUT}/vo{i}.wav") as f:
            vsr = f.getframerate(); v = np.frombuffer(f.readframes(f.getnframes()), np.int16) / 32767
        v = np.interp(np.arange(0, len(v) * sr / vsr) * vsr / sr, np.arange(len(v)), v)
        a = int((st + VO_START) * sr); b = min(len(out), a + len(v))
        out[a:b] += v[:b - a] * 0.9
    out *= np.clip(t / 0.5, 0, 1) * np.clip((total - t) / 1.0, 0, 1)
    pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    with wave.open(f"{OUT}/music.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "still":
        i, t = int(sys.argv[2]), float(sys.argv[3])
        SCENES[i][0](t).convert("RGB").save(f"{OUT}/still_{i}_{t}.jpg", quality=85)
    elif cmd == "scene":
        render_scene(int(sys.argv[2]))
    elif cmd == "music":
        music()
