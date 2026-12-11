"""Illustrated scenes for ฤดูกาลแห่งชีวิต. Each scene draws one large still with cairo
(SW x SH, bigger than the frame so the camera can pan/zoom) plus an optional
per-frame overlay."""
import math, random
import numpy as np, cairocffi as cairo

SW, SH = 1350, 2400

def hexc(h, a=1.0):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

def new():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, SW, SH)
    return surf, cairo.Context(surf)

def sky(c, stops, y0=0, y1=SH):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for p, col in stops: g.add_color_stop_rgba(p, *hexc(col))
    c.set_source(g); c.rectangle(0, 0, SW, SH); c.fill()

def ridge(c, base, amp, col, seed, freq=1.0, a=1.0, sharp=0.0):
    r = random.Random(seed)
    waves = [(r.uniform(0.6, 1.4) * freq * k, r.uniform(0, 6.28), amp / k ** 1.1) for k in (1, 2, 3.3, 5.7, 9.1)]
    c.move_to(-10, SH + 10)
    for x in range(-10, SW + 12, 6):
        y = base
        for f, ph, am in waves:
            s = math.sin(x / SW * 2 * math.pi * f + ph)
            y -= am * (s if sharp == 0 else (1 - abs(s)) * 2 - 1 if sharp else s)
        c.line_to(x, y)
    c.line_to(SW + 10, SH + 10); c.close_path()
    c.set_source_rgba(*hexc(col, a)); c.fill()

def glow(c, x, y, r, col, rings=7, a0=0.10):
    for i in range(rings, 0, -1):
        c.arc(x, y, r * (1 + i * 0.45), 0, 2 * math.pi)
        c.set_source_rgba(*hexc(col, a0 * (rings - i + 1) / rings)); c.fill()

def disc(c, x, y, r, col, a=1.0):
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(*hexc(col, a)); c.fill()

def stars(c, n, ymax, seed=1, a=0.9):
    r = random.Random(seed)
    for _ in range(n):
        disc(c, r.uniform(0, SW), r.uniform(0, ymax), r.uniform(1.2, 3.2), "#ffffff", a * r.uniform(0.4, 1))

def tree(c, x, y, s, col, seed=0, kind="round"):
    r = random.Random(seed)
    c.set_source_rgba(*hexc(col)); c.set_line_width(s * 0.12); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x, y); c.line_to(x, y - s * 0.9); c.stroke()
    if kind == "round":
        for _ in range(9):
            disc(c, x + r.uniform(-0.5, 0.5) * s, y - s * (0.9 + r.uniform(0, 0.7)), s * r.uniform(0.28, 0.45), col)
    elif kind == "bare":
        for k in range(6):
            a = -math.pi / 2 + r.uniform(-1.0, 1.0)
            L = s * r.uniform(0.4, 0.8); bx, by = x, y - s * r.uniform(0.5, 0.9)
            c.move_to(bx, by); c.line_to(bx + L * math.cos(a), by + L * math.sin(a))
            c.set_line_width(s * 0.04); c.stroke()

def bamboo(c, x, y, s, col, seed=0):
    r = random.Random(seed)
    c.set_source_rgba(*hexc(col)); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(11):
        lean = r.uniform(-0.7, 0.7); h = s * r.uniform(1.3, 2.1)
        ex, ey = x + lean * h * 0.55, y - h + abs(lean) * h * 0.25
        cx1, cy1 = x + lean * h * 0.05, y - h * 0.55
        c.set_line_width(s * 0.028)
        c.move_to(x + r.uniform(-10, 10), y); c.curve_to(cx1, cy1, cx1, cy1, ex, ey); c.stroke()
        for j in range(16):  # feathery leaves on the upper part, drooping
            t = r.uniform(0.45, 1.0)
            px = (1 - t) ** 2 * x + 2 * (1 - t) * t * cx1 + t * t * ex
            py = (1 - t) ** 2 * y + 2 * (1 - t) * t * cy1 + t * t * ey
            ang = r.uniform(0.15, 1.2) * (1 if r.random() < 0.5 else -1)
            L = s * r.uniform(0.10, 0.18)
            c.save(); c.translate(px, py); c.rotate(math.pi / 2 - ang); c.scale(L, L * 0.22)
            c.arc(0.5, 0, 0.5, 0, 2 * math.pi); c.restore(); c.fill()

def stilt_house(c, x, y, w, col, win=None):
    h = w * 0.45
    c.set_source_rgba(*hexc(col)); c.set_line_width(w * 0.035)
    for px in (x + w * 0.08, x + w * 0.5, x + w * 0.92):  # stilts
        c.move_to(px, y); c.line_to(px, y - h * 0.8); c.stroke()
    c.rectangle(x, y - h * 1.6, w, h * 0.8); c.fill()                   # body
    c.move_to(x - w * 0.15, y - h * 1.55); c.line_to(x + w * 0.5, y - h * 2.6)  # roof
    c.line_to(x + w * 1.15, y - h * 1.55); c.close_path(); c.fill()
    c.rectangle(x - w * 0.25, y - h * 0.86, w * 0.3, w * 0.03); c.fill()  # porch
    if win:
        c.rectangle(x + w * 0.3, y - h * 1.4, w * 0.22, h * 0.4); c.set_source_rgba(*hexc(win)); c.fill()

def person(c, x, y, h, col, kind="adult", hoe=False, pole=False, walk=0.0, hat=True, net=False):
    """Simple side-view silhouette facing right. y = feet."""
    c.set_source_rgba(*hexc(col)); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    hr = h * (0.085 if kind == "adult" else 0.1)
    hip = y - h * 0.47; sh = y - h * 0.80
    lw = h * 0.07
    # legs
    c.set_line_width(lw)
    for s in (1, -1):
        c.move_to(x, hip); c.line_to(x + s * h * 0.12 * math.sin(walk) + s * h * 0.05, y); c.stroke()
    # torso
    c.move_to(x - h * 0.09, hip + h * 0.04); c.line_to(x - h * 0.07, sh); c.line_to(x + h * 0.08, sh)
    c.line_to(x + h * 0.10, hip + h * 0.04); c.close_path(); c.fill()
    if kind == "adult" or kind == "girl":  # sarong flare
        c.move_to(x - h * 0.1, hip); c.line_to(x - h * 0.13, y - h * 0.12); c.line_to(x + h * 0.15, y - h * 0.12)
        c.line_to(x + h * 0.1, hip); c.close_path(); c.fill()
    disc(c, x + h * 0.01, sh - hr * 1.15, hr, col)
    if hat:  # conical farmer's hat
        c.move_to(x - hr * 2.0, sh - hr * 1.2); c.line_to(x, sh - hr * 2.9); c.line_to(x + hr * 2.0, sh - hr * 1.2)
        c.close_path(); c.fill()
    c.set_line_width(lw * 0.75)
    if hoe:  # hoe over shoulder, blade behind
        c.move_to(x + h * 0.15, sh - h * 0.06); c.line_to(x - h * 0.45, sh + h * 0.12); c.stroke()
        c.move_to(x - h * 0.45, sh + h * 0.12); c.line_to(x - h * 0.43, sh + h * 0.28); c.set_line_width(lw * 1.6); c.stroke()
    if pole:  # carrying pole with two baskets
        c.set_line_width(lw * 0.6)
        c.move_to(x - h * 0.45, sh + h * 0.02); c.line_to(x + h * 0.5, sh - h * 0.02); c.stroke()
        for ex in (x - h * 0.42, x + h * 0.46):
            c.set_line_width(lw * 0.3); c.move_to(ex, sh); c.line_to(ex, sh + h * 0.25); c.stroke()
            c.rectangle(ex - h * 0.08, sh + h * 0.25, h * 0.16, h * 0.13); c.fill()
    if net:  # สวิง: hoop net held forward
        c.set_line_width(lw * 0.5)
        c.move_to(x + h * 0.08, sh + h * 0.05); c.line_to(x + h * 0.38, hip + h * 0.15); c.stroke()
        c.save(); c.translate(x + h * 0.46, hip + h * 0.22); c.scale(1, 0.45)
        c.arc(0, 0, h * 0.12, 0, 2 * math.pi); c.restore(); c.set_line_width(lw * 0.35); c.stroke()

def field_rows(c, y0, y1, col1, col2, n=14):
    for i in range(n):
        t0 = (i / n) ** 1.6; t1 = ((i + 1) / n) ** 1.6
        c.rectangle(0, y0 + (y1 - y0) * t0, SW, (y1 - y0) * (t1 - t0) + 1)
        c.set_source_rgba(*hexc(col1 if i % 2 else col2)); c.fill()

def river(c, pts, w0, w1, col, a=1.0):
    # tapered band along a polyline (far -> near)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        t = i / (len(pts) - 1); w = w0 + (w1 - w0) * t
        left.append((x - w / 2, y)); right.append((x + w / 2, y))
    c.move_to(*left[0])
    for p in left[1:]: c.line_to(*p)
    for p in reversed(right): c.line_to(*p)
    c.close_path(); c.set_source_rgba(*hexc(col, a)); c.fill()

def haze(c, y, h, col, a):
    g = cairo.LinearGradient(0, y - h, 0, y + h)
    g.add_color_stop_rgba(0, *hexc(col, 0)); g.add_color_stop_rgba(0.5, *hexc(col, a)); g.add_color_stop_rgba(1, *hexc(col, 0))
    c.set_source(g); c.rectangle(0, y - h, SW, 2 * h); c.fill()

def to_np(surf):
    a = np.ndarray((SH, SW, 4), np.uint8, surf.get_data())
    return a[:, :, [2, 1, 0]].copy()  # BGRA -> RGB

# ------------------------------------------------------------------ scenes
# Each returns (rgb still, cam0, cam1). cam = (cx, cy, zoom) with zoom 1 = full-width fit.

def valley():
    s, c = new()
    sky(c, [(0, "#1d2b53"), (0.35, "#7a5a8c"), (0.55, "#f2a96b"), (0.62, "#ffd9a0")])
    glow(c, 820, 1340, 70, "#fff1c9", a0=0.12); disc(c, 820, 1340, 70, "#fff3d6")
    ridge(c, 1250, 170, "#5c4f7d", 3, 1.2, sharp=1)
    ridge(c, 1360, 120, "#6f5c7f", 5, 1.6)
    haze(c, 1380, 90, "#ffd2a0", 0.45)
    ridge(c, 1480, 60, "#4c4a63", 8, 2.2)
    field_rows(c, 1500, SH, "#6f7b4a", "#7d8a52")
    river(c, [(700, 1500), (640, 1650), (760, 1850), (560, 2100), (720, 2400)], 10, 180, "#f4c38f", 0.85)
    for i, x in enumerate([60, 200, 1150, 1280]):
        tree(c, x, 2250 + (i % 2) * 60, 260, "#26301f", seed=i)
    return to_np(s), (675, 1500, 0.92), (675, 1400, 1.02)

def village():
    s, c = new()
    sky(c, [(0, "#8fc3e8"), (0.6, "#e8f1f2")])
    ridge(c, 1150, 200, "#7d93a8", 11, 1.1, sharp=1)
    ridge(c, 1280, 90, "#6a8a7a", 12, 1.9)
    haze(c, 1300, 60, "#eef6f6", 0.5)
    field_rows(c, 1300, SH, "#a9c06a", "#b7cd77")
    river(c, [(300, 1300), (420, 1500), (260, 1750), (500, 2050), (360, 2400)], 12, 220, "#cfe8f0")
    for i, (x, y, w) in enumerate([(820, 1500, 170), (1030, 1540, 200), (700, 1640, 230), (980, 1760, 280), (600, 1900, 320)]):
        tree(c, x - 60, y, w * 0.9, "#3e5a35", seed=20 + i)
        stilt_house(c, x, y, w, "#5b3f2c")
    for i in range(5):
        tree(c, 1150 + i * 40, 1480 + i * 30, 160, "#4a6b3c", seed=40 + i)
    bamboo(c, 120, 2330, 380, "#2f4a2a", seed=5)
    return to_np(s), (760, 1650, 1.0), (680, 1550, 1.12)

def family():
    s, c = new()
    sky(c, [(0, "#f6b06a"), (0.55, "#f7d39a"), (1, "#c98a52")])
    glow(c, 300, 900, 120, "#fff0c4", a0=0.14); disc(c, 300, 900, 120, "#fff2d0")
    ridge(c, 1250, 120, "#c57d58", 21, 1.3)
    ridge(c, 1420, 60, "#a8664a", 22, 2.0)
    col = "#3a241c"
    c.set_source_rgba(*hexc(col)); c.rectangle(0, 1900, SW, SH); c.fill()
    stilt_house(c, 760, 1900, 520, col)
    py = 1905
    person(c, 220, py, 330, col, "adult", hat=False)
    person(c, 370, py, 280, col, "girl", hat=False)
    person(c, 500, py, 210, col, "child", hat=False)
    person(c, 600, py, 140, col, "child", hat=False)
    tree(c, 1200, 1900, 420, col, seed=7)
    return to_np(s), (675, 1450, 0.95), (480, 1550, 1.2)

def seasons():
    s, c = new()
    # three vertical bands: dry / rain / green rice
    bands = [("#e9b66f", "#b77c3e", "#8a5a2b"), ("#7f95a8", "#5f7685", "#40574a"), ("#9dd17a", "#5fa04a", "#3f7a34")]
    w = SW / 3
    for i, (sk, hill, grd) in enumerate(bands):
        c.save(); c.rectangle(i * w, 0, w + 1, SH); c.clip()
        sky(c, [(0, sk), (0.6, "#fff6e6")])
        ridge(c, 1250, 120, hill, 30, 1.4)
        field_rows(c, 1350, SH, grd, hill)
        if i == 0: glow(c, i * w + w / 2, 900, 90, "#fff1b0", a0=0.15); disc(c, i * w + w / 2, 900, 90, "#fff4c8")
        if i == 1:
            disc(c, i * w + w / 2, 850, 140, "#5c6b78"); disc(c, i * w + w / 2 - 110, 880, 100, "#5c6b78"); disc(c, i * w + w / 2 + 110, 890, 100, "#5c6b78")
            r = random.Random(2); c.set_source_rgba(*hexc("#d8e6f0", 0.8)); c.set_line_width(5)
            for _ in range(70):
                x = r.uniform(i * w, i * w + w); y = r.uniform(950, 2300)
                c.move_to(x, y); c.line_to(x - 12, y + 50); c.stroke()
        if i == 2:
            r = random.Random(3); c.set_source_rgba(*hexc("#2f6a2a")); c.set_line_width(4)
            for _ in range(160):
                x = r.uniform(i * w, i * w + w); y = r.uniform(1400, 2350); hh = 20 + (y - 1400) * 0.06
                c.move_to(x, y); c.line_to(x - 8, y - hh); c.move_to(x, y); c.line_to(x + 8, y - hh); c.stroke()
        c.restore()
    return to_np(s), (675, 1400, 1.0), (675, 1400, 1.06)

def title():
    s, c = new()
    sky(c, [(0, "#20304a"), (0.6, "#5d4a5e"), (1, "#b5785a")])
    stars(c, 120, 1300, seed=4, a=0.7)
    ridge(c, 1700, 140, "#2a2738", 41, 1.2, sharp=1)
    field_rows(c, 1780, SH, "#1d1c28", "#23212f")
    r = random.Random(9)  # drifting leaves drawn per-frame instead
    return to_np(s), (675, 1200, 1.0), (675, 1150, 1.08)

def ch1title():
    s, c = new()
    sky(c, [(0, "#3a2d24"), (0.5, "#8a5a36"), (1, "#d39a5c")])
    ridge(c, 1650, 100, "#5a3c25", 51, 1.4)
    field_rows(c, 1700, SH, "#7a4f2c", "#6d4627", 12)
    # rows of peanut mounds
    c.set_source_rgba(*hexc("#4b301b"))
    for j in range(8):
        y = 1760 + (j ** 1.5) * 45
        for i in range(14):
            c.save(); c.translate(i * 100 + (j % 2) * 50, y); c.scale(1, 0.4); c.arc(0, 0, 18 + j * 4, math.pi, 2 * math.pi); c.restore(); c.fill()
    return to_np(s), (675, 1300, 1.0), (675, 1250, 1.07)

def dawn():
    s, c = new()
    sky(c, [(0, "#0f1530"), (0.55, "#2e3a66"), (0.72, "#7f6a8e"), (0.8, "#d99c7a")])
    stars(c, 160, 1500, seed=6)
    glow(c, 1050, 520, 10, "#fff6d0", a0=0.2); disc(c, 1050, 520, 11, "#ffffff")  # Venus
    ridge(c, 1650, 110, "#1b1d33", 61, 1.3)
    col = "#141526"
    c.set_source_rgba(*hexc(col)); c.rectangle(0, 2000, SW, SH); c.fill()
    stilt_house(c, 380, 2000, 680, col, win="#ffb45c")
    glow(c, 380 + 680 * 0.41, 2000 - 680 * 0.45 * 1.2, 60, "#ffb45c", a0=0.07)
    bamboo(c, 1200, 2050, 420, col, seed=8)
    return to_np(s), (700, 1350, 1.0), (760, 1450, 1.12)

def hoe():
    s, c = new()
    sky(c, [(0, "#3d4a7a"), (0.5, "#c88a8a"), (0.7, "#ffcf8a")])
    glow(c, 980, 1500, 90, "#fff0c0", a0=0.12); disc(c, 980, 1500, 90, "#fff4d0")
    ridge(c, 1580, 70, "#7a5a70", 71, 1.5)
    col = "#24192a"
    c.set_source_rgba(*hexc(col)); c.rectangle(0, 1800, SW, SH); c.fill()
    # fence posts
    c.set_line_width(14)
    for x in range(40, SW, 120):
        c.move_to(x, 1810); c.line_to(x, 1650); c.stroke()
    c.move_to(0, 1700); c.line_to(SW, 1690); c.stroke()
    person(c, 600, 1800, 520, col, "child", hoe=True, hat=False)
    return to_np(s), (640, 1400, 1.05), (620, 1500, 1.22)

def walk():
    s, c = new()
    sky(c, [(0, "#f2c46b"), (0.5, "#f8e1a8"), (1, "#f3d28f")])
    glow(c, 1080, 520, 120, "#fffbe8", a0=0.2); disc(c, 1080, 520, 120, "#fffdf2")
    ridge(c, 1250, 110, "#d4a26a", 81, 1.2, a=0.6)
    haze(c, 1300, 120, "#fbe7b8", 0.7)
    # hillside slope rising to the right
    c.move_to(-10, SH); c.line_to(-10, 2150)
    c.curve_to(400, 2000, 800, 1700, SW + 10, 1500); c.line_to(SW + 10, SH); c.close_path()
    c.set_source_rgba(*hexc("#b98a4e")); c.fill()
    c.move_to(-10, 2250); c.curve_to(400, 2120, 800, 1820, SW + 10, 1620); c.line_to(SW + 10, 1680)
    c.curve_to(800, 1890, 420, 2190, -10, 2320); c.close_path(); c.set_source_rgba(*hexc("#e2bd84")); c.fill()  # dirt road
    # big กระบก tree on the ridge
    tree(c, 1180, 1560, 420, "#4f5a2c", seed=12)
    for i, x in enumerate([80, 260, 420]):
        tree(c, x, 2120 - i * 40, 200, "#8b6a3c", seed=60 + i, kind="bare")
    col = "#3d2a18"
    # path y at x: approx along road centre
    def ry(x): return 2285 - (x + 10) / (SW + 20) * 640 - 40 * math.sin(x / SW * math.pi)
    person(c, 820, ry(820), 300, col, "adult", hoe=True, pole=True, walk=0.5)
    person(c, 640, ry(640), 270, col, "girl", pole=True, walk=-0.4)
    person(c, 480, ry(480), 200, col, "child", hoe=True, walk=0.3)
    return to_np(s), (700, 1700, 1.0), (760, 1600, 1.15)

def lizard():
    s, c = new()
    sky(c, [(0, "#e8b86a"), (0.6, "#f6d9a0")])
    ridge(c, 1350, 90, "#b98d5a", 91, 1.3)
    field_rows(c, 1420, SH, "#c59a5e", "#b98f55", 10)
    bamboo(c, 150, 1600, 360, "#6c5a2e", seed=11)
    tree(c, 1150, 1560, 330, "#5f6b30", seed=13)
    col = "#3b2614"
    # burrow mounds
    for x, y in [(560, 1830), (880, 1900), (250, 1900)]:
        c.save(); c.translate(x, y); c.scale(1, 0.35); c.arc(0, 0, 70, math.pi, 2 * math.pi); c.restore()
        c.set_source_rgba(*hexc("#8a6034")); c.fill()
        c.save(); c.translate(x, y); c.scale(1, 0.4); c.arc(0, 0, 22, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*hexc("#2a1a0c")); c.fill()
    person(c, 980, 1840, 360, col, "girl", hoe=True, hat=False)   # พี่มวล digging
    person(c, 430, 1880, 270, col, "child", net=True, hat=False)  # หนุ่ย with net
    return to_np(s), (675, 1650, 1.0), (680, 1650, 1.14)

def dusk():
    s, c = new()
    sky(c, [(0, "#2b2350"), (0.45, "#b3506a"), (0.62, "#f08a4b"), (0.68, "#ffc070")])
    glow(c, 380, 1560, 110, "#ffb060", a0=0.12); disc(c, 380, 1560, 110, "#ffd090")
    ridge(c, 1600, 130, "#3c2245", 101, 1.2, sharp=1)
    col = "#1d1424"
    c.move_to(-10, SH); c.line_to(-10, 1820); c.curve_to(400, 1760, 900, 1900, SW + 10, 1840); c.line_to(SW + 10, SH)
    c.close_path(); c.set_source_rgba(*hexc(col)); c.fill()
    bamboo(c, 1220, 1880, 380, col, seed=14)
    # walking left, toward home: mirror figures
    c.save(); c.translate(SW, 0); c.scale(-1, 1)
    person(c, SW - 450, 1830, 300, col, "adult", hoe=True, pole=True, walk=0.4)
    person(c, SW - 630, 1840, 270, col, "girl", pole=True, walk=-0.5)
    person(c, SW - 790, 1850, 200, col, "child", hoe=True, walk=0.2)
    c.restore()
    return to_np(s), (675, 1550, 1.0), (640, 1600, 1.12)

SCENES = dict(valley=valley, village=village, family=family, seasons=seasons, title=title,
              ch1title=ch1title, dawn=dawn, hoe=hoe, walk=walk, lizard=lizard, dusk=dusk)
