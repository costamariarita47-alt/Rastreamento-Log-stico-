#!/usr/bin/env python3
"""RECLAMÃO vs TRABALHADOR vs CAMPEÃO — pedalando durante 365 dias (ritmo acelerado).

Uso:
    python3 render.py          # 720x1280 (rápido)
    python3 render.py --full   # 1080x1920
Saída: out/short.mp4 (30 fps, sem áudio) + out/preview.jpg (8 frames)
"""
import argparse
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ------------------------------------------------------------------ config
FPS = 30
DW, DH = 1080, 1920
SS = 2
WORDS = ["RECLAMÃO", "TRABALHADOR", "CAMPEÃO"]
RED = (255, 46, 46)
WHITE = (245, 245, 245)
BACK = (165, 165, 165)
BIKE = (128, 118, 108)

SEGMENTS = [
    ("scene", 1, 0.0, 12.0),
    ("card", "30", 12.0, 13.5),
    ("scene", 30, 13.5, 21.5),
    ("card", "100", 21.5, 23.0),
    ("scene", 100, 23.0, 31.0),
    ("card", "365", 31.0, 32.5),
    ("scene", 365, 32.5, 43.0),
]
DUR = SEGMENTS[-1][3]
Q_START = DUR - 3.0

LANE_TOPS = [450, 935, 1420]
ROAD = 400                   # linha da estrada abaixo do topo da pista
BIKE_X = 330                 # centro da roda traseira
WR = 46                      # raio da roda
LIMB = dict(thigh=60, shin=60, uarm=46, farm=44, torso=76, neck=14, head=28)
LINE_W = 14
CRANK = 26
SCROLL = 300.0               # unidades de estrada por volta do pedal
DASH = 220.0

# cadência (voltas do pedal por segundo) e km iniciais
CAD = {1: {1: 1.35, 30: 1.2, 100: 1.05, 365: 0.92},
       2: {1: 1.7, 30: 2.1, 100: 2.5, 365: 3.0}}
KM0 = {0: {1: 0.0}, 1: {1: 0.0, 30: 640.0, 100: 2080.0, 365: 7250.0},
       2: {1: 0.0, 30: 1380.0, 100: 4920.0, 365: 18400.0}}
KM_PER_REV = 0.4
REC_STOP0, REC_STOP1 = 2.3, 3.7          # reclamão desacelera e para
SPRINT0, SPRINT1 = 2.5, 4.6              # arrancada final do campeão
THOUGHTS = {  # dia: (pista, texto, t_in, t_out, cor)
    1: (0, "“Isso é injusto!”", 4.3, 9.6, (215, 215, 215)),
    30: (1, "“Minhas pernas não aguentam...”", 1.5, 6.2, (215, 215, 215)),
    100: (2, "“Mais rápido.”", 1.5, 6.2, (215, 215, 215)),
    365: (2, "NUNCA DESISTIU.", 5.4, 7.35, RED),
}


# ------------------------------------------------------------------ utils
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def fmt_km(v):
    s = f"{v:,.1f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " km"


def find_font(names):
    dirs = ["/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/dejavu",
            "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/truetype/freefont"]
    for n in names:
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return None


FONT_BOLD = find_font(["InterDisplay-ExtraBold.otf", "Inter-ExtraBold.otf", "DejaVuSans-Bold.ttf",
                       "LiberationSans-Bold.ttf", "FreeSansBold.ttf"])
FONT_ITAL = find_font(["Inter-SemiBoldItalic.otf", "DejaVuSans-BoldOblique.ttf", "FreeSansBoldOblique.ttf"]) or FONT_BOLD
_fc = {}


def font(size, italic=False):
    key = (int(size), italic)
    if key not in _fc:
        path = FONT_ITAL if italic else FONT_BOLD
        _fc[key] = ImageFont.truetype(path, key[0]) if path else ImageFont.load_default()
    return _fc[key]


# ------------------------------------------------------------------ cadência integrada
class Pedal:
    def __init__(self, ci, day, T):
        self.ts = np.arange(0, T + 0.5, 1 / 240.0)
        ts = self.ts
        if ci == 0:
            c = 1.35 * (1 - np.clip((ts - REC_STOP0) / (REC_STOP1 - REC_STOP0), 0, 1) ** 1) if day == 1 else 0 * ts
            if day == 1:
                u = np.clip((ts - REC_STOP0) / (REC_STOP1 - REC_STOP0), 0, 1)
                c = 1.35 * (1 - u * u * (3 - 2 * u))
        else:
            c = np.full_like(ts, CAD[ci][day])
            if ci == 2 and day == 365:
                u = np.clip((ts - SPRINT0) / (SPRINT1 - SPRINT0), 0, 1)
                c = c + 1.7 * u * u * (3 - 2 * u)
        if day == 1:
            u = np.clip(ts / 0.5, 0, 1)
            c = c * u * u * (3 - 2 * u)
        self.cad = c
        self.rev = np.concatenate([[0], np.cumsum(c[:-1]) / 240.0])
        self.phase = (0.0, 0.33, 0.66)[ci]

    def revs(self, t):
        return float(np.interp(t, self.ts, self.rev))

    def cadence(self, t):
        return float(np.interp(t, self.ts, self.cad))


PEDALS = {}
for _ci in range(3):
    for _seg in SEGMENTS:
        if _seg[0] == "scene":
            PEDALS[(_ci, _seg[1])] = Pedal(_ci, _seg[1], _seg[3] - _seg[2])
REC_KM = KM0[0][1] + PEDALS[(0, 1)].rev[-1] * KM_PER_REV


# ------------------------------------------------------------------ cinemática
def ik(a, c, l1, l2, prefer):
    dx, dy = c[0] - a[0], c[1] - a[1]
    d0 = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / d0, dy / d0
    d = min(max(d0, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    aa = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - aa * aa))
    px, py = a[0] + ux * aa, a[1] + uy * aa
    nx, ny = -uy, ux
    if nx * prefer[0] + ny * prefer[1] < 0:
        nx, ny = -nx, -ny
    return (px + nx * h, py + ny * h), (a[0] + ux * d, a[1] + uy * d)


# geometria da bicicleta (relativa ao centro da roda traseira, y para baixo)
B_FW = (172, 0)
B_BB = (70, 8)
B_SEAT = (46, -80)
B_BAR = (150, -100)
B_HEAD_TOP = (138, -84)
B_HEAD_BOT = (146, -52)


def bike_points(bx, by, theta):
    P = lambda q: (bx + q[0], by + q[1])
    bb = P(B_BB)
    p1 = (bb[0] + CRANK * math.cos(theta), bb[1] + CRANK * math.sin(theta))
    p2 = (bb[0] - CRANK * math.cos(theta), bb[1] - CRANK * math.sin(theta))
    return P, bb, p1, p2


def rider_pose(bx, by, theta, t, lean, slump, sprint):
    P, bb, p_near, p_far = bike_points(bx, by, theta)
    bob = 1.6 * math.sin(2 * theta) * (1 - slump)
    breath = 1.5 * math.sin(2 * math.pi * t / 3.2)
    hip = P((B_SEAT[0], B_SEAT[1] - 8 + bob + breath * slump))
    ang = math.radians(lerp(lean + 4 * sprint, 72, slump) + 1.0 * math.sin(2 * math.pi * t / 3.2))
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    head_extra = math.radians(lerp(-18, 30, slump))
    bar = P(B_BAR)
    hands = [(bar[0] - 2, bar[1] + 2), (bar[0] + 3, bar[1] - 1)]
    if slump > 0:
        rest = [(bar[0] - 30, bar[1] - 6), (bar[0] - 18, bar[1] - 10)]
        hands = [lerp2(h, r, slump) for h, r in zip(hands, rest)]
    return dict(hip=hip, sh=sh, ang=ang, head=head_extra, feet=[p_far, p_near], hands=[hands[0], hands[1]])


def skeleton(p):
    hip, sh, ang = p["hip"], p["sh"], p["ang"]
    ha = ang + p["head"]
    hd = LIMB["neck"] + LIMB["head"]
    head = (sh[0] + math.sin(ha) * hd, sh[1] - math.cos(ha) * hd)
    neck = (sh[0] + math.sin(ha) * LIMB["neck"] * 0.6, sh[1] - math.cos(ha) * LIMB["neck"] * 0.6)
    legs = []
    for f in p["feet"]:
        k, e = ik(hip, f, LIMB["thigh"], LIMB["shin"], (1, -0.35))
        legs.append((hip, k, e))
    arms = []
    for h in p["hands"]:
        el, e = ik(sh, h, LIMB["uarm"], LIMB["farm"], (-0.25, 1))
        arms.append((sh, el, e))
    return dict(hip=hip, sh=sh, head=head, neck=neck, legs=legs, arms=arms)


def char_state(ci, day, t):
    """-> (esqueleto, bx, ângulo do pedal, ângulo da roda, estrada percorrida, km, sprint)"""
    oy = LANE_TOPS[ci]
    by = oy + ROAD - WR
    pd = PEDALS[(ci, day)]
    rv = pd.revs(t) + pd.phase
    theta = 2 * math.pi * rv
    road = rv * SCROLL
    wheel = road / WR
    sprint = 0.0
    bx = BIKE_X
    slump = 0.0
    if ci == 0:
        slump = 1.0 if day != 1 else ease_io((t - 3.75) / 0.8)
        km = REC_KM if day != 1 else KM0[0][1] + pd.revs(t) * KM_PER_REV
        lean = 50
    else:
        km = KM0[ci][day] + pd.revs(t) * KM_PER_REV
        lean = {1: 50, 30: 56, 100: 60, 365: 63}[day] if ci == 1 else 54
        if ci == 2 and day == 365:
            sprint = smooth((t - SPRINT0) / (SPRINT1 - SPRINT0))
            bx = BIKE_X + 210 * ease_io((t - SPRINT0) / 2.6)
    pose = rider_pose(bx, by, theta, t, lean, slump, sprint)
    return dict(sk=skeleton(pose), bx=bx, by=by, theta=theta, wheel=wheel, road=road, km=km, sprint=sprint)


# ------------------------------------------------------------------ fundo estático
def build_background(W, H):
    k = W / DW
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx / k, yy / k
    img = np.zeros((H, W, 3), np.float32)
    img[:] = (9, 8, 10)
    light = np.zeros((H, W), np.float32)
    for lx, tilt in ((170, 0.16), (540, 0.0), (910, -0.16)):
        vx, vy = dx - lx, dy - (DH + 80)
        dist = np.hypot(vx, vy) + 1
        ang = np.arctan2(vx, -vy) - tilt
        light += np.exp(-(ang / 0.2) ** 2) * np.exp(-dist / 1150.0)
    occl = np.zeros((H, W), np.float32)
    for top in LANE_TOPS:
        d = dy - (top + ROAD)
        a = np.clip(d / 5.0, 0, 1) * np.clip((top + 480 - dy) / 60.0, 0, 1)
        occl = np.maximum(occl, a)
        img += (a * np.exp(-np.clip(d, 0, None) / 120.0))[..., None] * np.array([12, 9, 8], np.float32)
    img += (light * (1 - 0.8 * occl))[..., None] * np.array([255, 135, 55], np.float32) * 0.44
    r = np.sqrt(((dx - DW / 2) / (DW * 0.62)) ** 2 + ((dy - DH / 2) / (DH * 0.6)) ** 2)
    img *= np.clip(1 - 0.6 * r ** 2.2, 0.15, 1)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for top in LANE_TOPS:
        dr.line([(0, (top + ROAD) * k), (W, (top + ROAD) * k)], fill=(112, 76, 50), width=max(1, int(5 * k)))
    return im


# ------------------------------------------------------------------ desenho
def draw_seg(dr, a, b, col, w, k):
    A, B = (a[0] * k, a[1] * k), (b[0] * k, b[1] * k)
    dr.line([A, B], fill=col, width=max(1, int(w * k)))
    r = w * k / 2
    for P in (A, B):
        dr.ellipse([P[0] - r, P[1] - r, P[0] + r, P[1] + r], fill=col)


def draw_stick(dr, sk, k, dx=0, w=LINE_W, col=WHITE, back=BACK, head_extra=0, part="all"):
    sh = lambda p: (p[0] + dx, p[1])
    if part in ("all", "back"):
        for chain in (sk["legs"][0], sk["arms"][0]):
            draw_seg(dr, sh(chain[0]), sh(chain[1]), back, w, k)
            draw_seg(dr, sh(chain[1]), sh(chain[2]), back, w, k)
    if part in ("all", "front"):
        draw_seg(dr, sh(sk["hip"]), sh(sk["sh"]), col, w, k)
        draw_seg(dr, sh(sk["sh"]), sh(sk["neck"]), col, w, k)
        for chain in (sk["legs"][1], sk["arms"][1]):
            draw_seg(dr, sh(chain[0]), sh(chain[1]), col, w, k)
            draw_seg(dr, sh(chain[1]), sh(chain[2]), col, w, k)
        hx, hy = sh(sk["head"])
        r = (LIMB["head"] + head_extra) * k
        dr.ellipse([hx * k - r, hy * k - r, hx * k + r, hy * k + r], fill=col)


def draw_wheel(dr, c, ang, k, speed):
    R = WR * k
    x, y = c[0] * k, c[1] * k
    dr.ellipse([x - R, y - R, x + R, y + R], outline=BIKE, width=max(1, int(7 * k)))
    sp = tuple(int(v * (1 - 0.6 * clamp(speed / 3.5))) for v in BIKE)
    for i in range(2):
        a = ang + i * math.pi / 2
        dr.line([(x - math.cos(a) * R * 0.9, y - math.sin(a) * R * 0.9),
                 (x + math.cos(a) * R * 0.9, y + math.sin(a) * R * 0.9)], fill=sp, width=max(1, int(3 * k)))
    r = 5 * k
    dr.ellipse([x - r, y - r, x + r, y + r], fill=BIKE)


def draw_bike(dr, st, k, cad):
    P, bb, p1, p2 = bike_points(st["bx"], st["by"], st["theta"])
    w = 7
    rw, fw = P((0, 0)), P(B_FW)
    draw_wheel(dr, rw, st["wheel"], k, cad)
    draw_wheel(dr, fw, st["wheel"] + 0.7, k, cad)
    seat, bar, ht, hb = P(B_SEAT), P(B_BAR), P(B_HEAD_TOP), P(B_HEAD_BOT)
    for a, b in ((rw, bb), (rw, seat), (bb, seat), (seat, ht), (bb, hb), (ht, hb), (hb, fw), (ht, bar)):
        draw_seg(dr, a, b, BIKE, w, k)
    draw_seg(dr, (seat[0] - 14, seat[1] - 4), (seat[0] + 12, seat[1] - 4), BIKE, 9, k)
    draw_seg(dr, bb, p1, (150, 140, 130), 6, k)
    draw_seg(dr, bb, p2, (110, 100, 92), 6, k)


def draw_road_marks(dr, top, road, k, speed):
    y = (top + ROAD + 22) * k
    off = road % DASH
    length = 60 + 50 * clamp(speed / 4.0)
    x = -off
    while x < DW + DASH:
        dr.line([(x * k, y), ((x + length) * k, y)], fill=(70, 56, 46), width=max(1, int(4 * k)))
        x += DASH


class Dust:
    def __init__(self, n=46, seed=7):
        rng = np.random.default_rng(seed)
        self.p = [(rng.uniform(0, DW), rng.uniform(0, DH), rng.uniform(-7, 7), rng.uniform(-14, -4),
                   rng.uniform(1.6, 3.6), rng.uniform(40, 95), rng.uniform(0, 6.28)) for _ in range(n)]

    def draw(self, dr, t, k):
        for x0, y0, vx, vy, r, b, ph in self.p:
            x = (x0 + vx * t + 10 * math.sin(t * 0.4 + ph)) % DW
            y = (y0 + vy * t) % DH
            bb = b * (0.6 + 0.4 * math.sin(t * 0.9 + ph))
            dr.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k],
                       fill=(int(bb), int(bb * 0.85), int(bb * 0.7)))


def text_center(dr, txt, cx, cy, size, fill, ko, italic=False):
    dr.text((cx * ko, cy * ko), txt, font=font(size * ko, italic), fill=fill, anchor="mm")


def text_parts(dr, parts, cx, cy, size, ko):
    f = font(size * ko)
    x = cx * ko - sum(f.getlength(p) for p, _ in parts) / 2
    for p, col in parts:
        dr.text((x, cy * ko), p, font=f, fill=col, anchor="lm")
        x += f.getlength(p)


# ------------------------------------------------------------------ frames
def render_scene(day, t, tg, W, H, bg, dust):
    k = W * SS / DW
    ko = W / DW
    canvas = bg.copy()
    dr = ImageDraw.Draw(canvas)
    dust.draw(dr, tg, k)
    states = []
    for ci in range(3):
        st = char_state(ci, day, t)
        states.append(st)
        cad = PEDALS[(ci, day)].cadence(t)
        draw_road_marks(dr, LANE_TOPS[ci], st["road"], k, cad)
        if st["sprint"] > 0:   # rastros de luz atrás do campeão
            for yy, ln in ((-150, 260), (-110, 380), (-60, 320), (0, 420), (30, 300)):
                y = st["by"] + yy
                x1 = st["bx"] + 20
                c = tuple(int(v * 0.55 * st["sprint"]) for v in (255, 70, 60))
                dr.line([((x1 - ln * st["sprint"]) * k, y * k), (x1 * k, y * k)], fill=c, width=max(1, int(4 * k)))
        draw_stick(dr, st["sk"], k, part="back")
        draw_bike(dr, st, k, cad)
        draw_stick(dr, st["sk"], k, part="front")
    img = canvas.reduce(SS)

    # brilho vermelho do CAMPEÃO (cópia desfocada; vira borrão de luz na arrancada final)
    st = states[2]
    sk = st["sk"]
    sp = st["sprint"]
    pts = [sk["head"], sk["hip"], sk["sh"]] + [p for c in sk["legs"] + sk["arms"] for p in c]
    x0 = max(0, int((min(p[0] for p in pts) - 90 - 160 * sp) * ko)); x1 = min(W, int((max(p[0] for p in pts) + 90) * ko))
    y0 = max(0, int((min(p[1] for p in pts) - 90) * ko)); y1 = min(H, int((max(p[1] for p in pts) + 90) * ko))
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    if sp > 0:
        for i, a in ((3, 70), (2, 120), (1, 175)):
            draw_stick(md, sk, ko, dx=-45 * i * sp, w=LINE_W + 10, col=int(a * sp), back=int(a * sp), head_extra=6)
    draw_stick(md, sk, ko, w=LINE_W + 12, col=255, back=255, head_extra=8)
    mask = mask.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(20 * ko))
    inten = (0.35 + 0.95 * (tg / DUR) ** 1.3) * (1 + 0.08 * math.sin(tg * 3.0))
    arr = np.asarray(img).astype(np.float32)
    arr[y0:y1, x0:x1] += np.asarray(mask).astype(np.float32)[..., None] / 255.0 * np.array(RED, np.float32) * inten * 1.5
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    dr = ImageDraw.Draw(img)
    text_center(dr, f"DIA {day}", DW / 2, 128, 132, WHITE, ko)
    for i, cx in enumerate((185, 540, 895)):
        text_center(dr, WORDS[i], cx, 268, 42, RED if i == 2 else (200, 200, 200), ko)
        text_center(dr, fmt_km(states[i]["km"]), cx, 334, 54, WHITE, ko)
    th = THOUGHTS.get(day)
    if th:
        ci, txt, a, b, col = th
        al = smooth((t - a) / 0.25) * smooth((b - t) / 0.25)
        if al > 0:
            f = font(50 * ko, italic=txt.startswith("“"))
            dr.text((55 * ko, (LANE_TOPS[ci] + 70) * ko), txt, font=f,
                    fill=tuple(int(v * al) for v in col), anchor="lm")
    return img


def render_frame(tg, W, H, bg, dust):
    ko = W / DW
    for kind, val, a, b in SEGMENTS:
        if a <= tg < b or (kind == "scene" and b == DUR and tg >= a):
            break
    t = tg - a
    if kind == "card":
        img = Image.new("RGB", (W, H), (0, 0, 0))
        dr = ImageDraw.Draw(img)
        c = int(245 * smooth(t / 0.25) * smooth((b - a - t) / 0.25))
        text_center(dr, f"{val} DIAS", DW / 2, DH / 2 - 60, 150, (c, c, c), ko)
        text_center(dr, "DEPOIS", DW / 2, DH / 2 + 80, 96, (c, c, c), ko)
        return img
    img = render_scene(val, t, tg, W, H, bg, dust)
    m = smooth(t / 0.3)
    if b != DUR:
        m *= smooth((b - tg) / 0.3)
    if tg >= Q_START:
        q = smooth((tg - Q_START) / 0.3)
        yy = np.arange(H, dtype=np.float32) / ko
        band = (1 - 0.3 * q) * (1 - 0.7 * q * np.exp(-((yy - 1155) / 180.0) ** 2))
        img = Image.fromarray((np.asarray(img).astype(np.float32) * (m * band)[:, None, None]).astype(np.uint8))
        dr = ImageDraw.Draw(img)
        rise = (1 - q) * 40
        w_ = tuple(int(v * q) for v in WHITE)
        r_ = tuple(int(v * q) for v in RED)
        text_center(dr, "QUAL DELES", DW / 2, 1085 + rise, 128, w_, ko)
        text_parts(dr, [("É ", w_), ("VOCÊ", r_), ("?", w_)], DW / 2, 1235 + rise, 128, ko)
    elif m < 0.999:
        img = Image.fromarray((np.asarray(img).astype(np.float32) * m).astype(np.uint8))
    return img


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="renderiza em 1080x1920")
    args = ap.parse_args()
    W, H = (1080, 1920) if args.full else (720, 1280)
    os.makedirs("out", exist_ok=True)
    bg = build_background(W * SS, H * SS)
    dust = Dust()
    n = int(round(DUR * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", "out/short.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    picks = {int(((i + 0.5) * DUR / 8) * FPS): i for i in range(8)}
    thumbs = [None] * 8
    for fi in range(n):
        img = render_frame(fi / FPS, W, H, bg, dust)
        proc.stdin.write(img.tobytes())
        if fi in picks:
            thumbs[picks[fi]] = img.resize((270, 480), Image.LANCZOS)
        if fi % 150 == 0:
            print(f"frame {fi}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    sheet = Image.new("RGB", (270 * 4 + 50, 480 * 2 + 30), (40, 40, 40))
    for i, th in enumerate(thumbs):
        sheet.paste(th, (10 + (i % 4) * 280, 10 + (i // 4) * 490))
    sheet.save("out/preview.jpg", quality=90)
    print("out/short.mp4")


if __name__ == "__main__":
    main()
