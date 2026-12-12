#!/usr/bin/env python3
"""SONHADOR vs ESFORÇADO vs IMPLACÁVEL — empurrar uma pedra gigante por 365 dias.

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
DW, DH = 1080, 1920          # espaço de design
SS = 2                       # supersampling dos desenhos
WORDS = ["SONHADOR", "ESFORÇADO", "IMPLACÁVEL"]
RED = (255, 46, 46)
WHITE = (245, 245, 245)
BACK = (165, 165, 165)

# linha do tempo (segundos)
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
Q_START = DUR - 3.0          # pergunta final nos últimos 3 s

LANE_TOPS = [430, 925, 1420]
R_BOULDER = 85
LIMB = dict(thigh=58, shin=58, uarm=46, farm=44, torso=74, neck=14, head=28)
LINE_W = 14

# movimento por cena: (x0, x1, t_parada ou None, M0, M1, inclinação)
MOTION = {
    0: {1: (60, 150, 6.5, 0, 37, 44)},
    1: {1: (60, 240, None, 0, 85, 41), 30: (290, 360, None, 2140, 2200, 45),
        100: (400, 460, None, 5380, 5420, 47), 365: (490, 545, None, 12950, 12990, 48)},
    2: {1: (60, 280, None, 0, 120, 39), 30: (330, 460, None, 3600, 3710, 39),
        100: (510, 630, None, 12100, 12210, 38), 365: (640, 780, 5.0, 43800, 43950, 37)},
}
THOUGHTS = {  # dia: (personagem, texto, t_in, t_out, lado, cor)
    1: (0, "“Nunca vou conseguir.”", 7.2, 11.2, "right", (215, 215, 215)),
    30: (1, "“Tá pesado demais...”", 1.8, 6.4, "right", (215, 215, 215)),
    100: (2, "“Só mais um passo.”", 1.8, 6.4, "left", (215, 215, 215)),
    365: (2, "NUNCA DESISTIU.", 5.5, 7.4, "left", RED),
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


def fmt(n):
    return f"{int(n):,}".replace(",", ".") + " m"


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


# ------------------------------------------------------------------ terreno
_xs = np.arange(-300.0, 1400.0, 0.5)
_g = np.clip((_xs + 40) / 920.0, 0, 1)
_y = 450 - 240 * _g
_k = np.exp(-0.5 * (np.arange(-210, 211) * 0.5 / 35.0) ** 2)
_k /= _k.sum()
_y = np.convolve(np.pad(_y, 210, mode="edge"), _k, mode="valid")
_dy = np.gradient(_y, _xs)
_s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_xs), np.diff(_y)))])


def ground_y(x):
    return float(np.interp(x, _xs, _y))


def s_of_x(x):
    return float(np.interp(x, _xs, _s))


def G(s):
    x = float(np.interp(s, _s, _xs))
    return (x, ground_y(x))


def normal(s):
    x = float(np.interp(s, _s, _xs))
    d = float(np.interp(x, _xs, _dy))
    n = math.hypot(d, 1)
    return (d / n, -1 / n)


def boulder_center(sb):
    p, n = G(sb), normal(sb)
    return (p[0] + n[0] * R_BOULDER, p[1] + n[1] * R_BOULDER)


# ------------------------------------------------------------------ trilhas de movimento
class Track:
    def __init__(self, x0, x1, tstop, T, ramp_in, phase):
        self.s0, self.s1 = s_of_x(x0), s_of_x(x1)
        self.tstop = tstop
        tend = tstop if tstop is not None else T
        self.dt = 1 / 240.0
        ts = np.arange(0, T + 0.5, self.dt)
        v = 1 + 0.3 * np.cos(2 * np.pi * ts / 1.7 + phase)
        if ramp_in:
            v *= np.clip(ts / 0.9, 0, 1) ** 2 * (3 - 2 * np.clip(ts / 0.9, 0, 1))
        if tstop is not None:
            r = np.clip((tstop - ts) / 1.1, 0, 1)
            v *= r * r * (3 - 2 * r)
        cum = np.concatenate([[0], np.cumsum(v[:-1]) * self.dt])
        scale = (self.s1 - self.s0) / np.interp(tend, ts, cum)
        self.ts, self.cum, self.v = ts, cum * scale + self.s0, v * scale
        self.vmean = (self.s1 - self.s0) / tend
        self.L = clamp(self.vmean * 1.9, 16, 58)

    def s(self, t):
        return float(np.interp(t, self.ts, self.cum))

    def walk(self, t):
        return clamp(float(np.interp(t, self.ts, self.v)) / (0.45 * self.vmean))


TRACKS = {}
for ci in range(3):
    for day in (1, 30, 100, 365):
        seg = [g for g in SEGMENTS if g[0] == "scene" and g[1] == day][0]
        spec = MOTION[ci].get(day)
        if spec:
            TRACKS[(ci, day)] = Track(spec[0], spec[1], spec[2], seg[3] - seg[2], day == 1, ci * 1.9)
C1_STOP_S = TRACKS[(0, 1)].s1


# ------------------------------------------------------------------ esqueleto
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


def feet_cycle(s, L, w, d0):
    out = []
    lift_h = min(20.0, L * 0.5)
    for off in (0.0, 0.5):
        cc = s / L + off
        n = math.floor(cc)
        f = cc - n
        P = (n - off + 0.3) * L + d0
        if f < 0.6:
            fs, lift = P, 0.0
        else:
            q = (f - 0.6) / 0.4
            fs, lift = P + L * ease_io(q), math.sin(math.pi * q) * lift_h
        p = G(fs)
        out.append((p[0], p[1] - lift * w))
    return out


def pose_push(s, t, L, w, lean):
    c = s / L
    bob = 4 * math.cos(4 * math.pi * c) * w
    breath = 1.6 * math.sin(2 * math.pi * t / 3.1)
    g = G(s)
    hip = (g[0], g[1] - 95 + bob + breath * (1 - w))
    ang = math.radians(lean + 3.5 * math.sin(2 * math.pi * c) * w + 1.2 * math.sin(2 * math.pi * t / 3.1))
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    sb = boulder_s(s, lean)
    C = boulder_center(sb)
    vx, vy = sh[0] - C[0], sh[1] - C[1]
    base = math.atan2(vy, vx)
    hands = [(C[0] + math.cos(base + da) * (R_BOULDER + 2), C[1] + math.sin(base + da) * (R_BOULDER + 2))
             for da in (-0.2, 0.08)]
    ft = feet_cycle(s, L, w, -34)
    return dict(hip=hip, ang=ang, head=0.0, feet=ft, hands=hands, kp=(1, -0.25), ep=[(0, 1), (0, 1)])


_bcache = {}


def boulder_s(s, lean):
    key = (round(s, 2), lean)
    if key in _bcache:
        return _bcache[key]
    g = G(s)
    a = math.radians(lean)
    sh = (g[0] + math.sin(a) * LIMB["torso"], g[1] - 95 - math.cos(a) * LIMB["torso"])
    lo, hi = s, s + 500
    for _ in range(30):
        mid = (lo + hi) / 2
        C = boulder_center(mid)
        if math.hypot(C[0] - sh[0], C[1] - sh[1]) < R_BOULDER + 70:
            lo = mid
        else:
            hi = mid
    _bcache[key] = lo
    return lo


def pose_sit(s, t, droop):
    breath = math.sin(2 * math.pi * t / 3.6)
    g = G(s - 75)
    hip = (g[0], g[1] - 20 - breath * 1.2)
    ang = math.radians(24 + droop * 10 + breath * 1.5)
    f1, f2 = G(s - 5), G(s + 17)
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    hands = [(hip[0] + 62, hip[1] - 44 + breath), (hip[0] + 70, hip[1] - 38 + breath)]
    return dict(hip=hip, ang=ang, head=math.radians(28 + droop * 14), feet=[f1, f2], hands=hands,
                kp=(0.3, -1), ep=[(0.2, 1), (0.2, 1)])


def pose_victory(s, t):
    g = G(s)
    bounce = 3 * math.sin(2 * math.pi * t / 1.4)
    hip = (g[0] + 6, ground_y(g[0] + 6) - 108 + bounce)
    ang = math.radians(-4)
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    hands = [(sh[0] - 52, sh[1] - 72 + bounce), (sh[0] + 52, sh[1] - 72 - bounce)]
    f1, f2 = G(s - 20), G(s + 26)
    return dict(hip=hip, ang=ang, head=math.radians(-12), feet=[f1, f2], hands=hands,
                kp=(1, -0.3), ep=[(-1, 0.2), (1, 0.2)])


def blend(a, b, t):
    if t <= 0:
        return a
    if t >= 1:
        return b
    return dict(hip=lerp2(a["hip"], b["hip"], t), ang=lerp(a["ang"], b["ang"], t), head=lerp(a["head"], b["head"], t),
                feet=[lerp2(p, q, t) for p, q in zip(a["feet"], b["feet"])],
                hands=[lerp2(p, q, t) for p, q in zip(a["hands"], b["hands"])],
                kp=lerp2(a["kp"], b["kp"], t), ep=[lerp2(p, q, t) for p, q in zip(a["ep"], b["ep"])])


def skeleton(p):
    hip, ang = p["hip"], p["ang"]
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    ha = ang + p["head"]
    hd = LIMB["neck"] + LIMB["head"]
    head = (sh[0] + math.sin(ha) * hd, sh[1] - math.cos(ha) * hd)
    legs, arms = [], []
    for f in p["feet"]:
        k, e = ik(hip, f, LIMB["thigh"], LIMB["shin"], p["kp"])
        legs.append((hip, k, e))
    for h, ep in zip(p["hands"], p["ep"]):
        el, e = ik(sh, h, LIMB["uarm"], LIMB["farm"], ep)
        arms.append((sh, el, e))
    neck = (sh[0] + math.sin(ha) * LIMB["neck"] * 0.6, sh[1] - math.cos(ha) * LIMB["neck"] * 0.6)
    return dict(hip=hip, sh=sh, head=head, neck=neck, legs=legs, arms=arms)


# ------------------------------------------------------------------ estado por frame
def char_state(ci, day, t):
    """Retorna (pose, boulder (sb, ângulo), metros)."""
    lean = MOTION[ci].get(day, MOTION[ci][1])[5]
    if ci == 0 and day != 1:
        s = C1_STOP_S
        pose = pose_sit(s, t, 1.0 if day >= 100 else 0.5)
        return pose, boulder_s(s, MOTION[0][1][5]), MOTION[0][1][4]
    tr = TRACKS[(ci, day)]
    spec = MOTION[ci][day]
    s = tr.s(t)
    w = tr.walk(t)
    pose = pose_push(s, t, tr.L, w, lean)
    sb = boulder_s(s, lean)
    if ci == 0:
        pose = blend(pose, pose_sit(s, t, 0.0), ease_io((t - 7.0) / 1.4))
    if ci == 2 and day == 365:
        pose = blend(pose, pose_victory(s, t), ease_io((t - 5.2) / 0.9))
    m = spec[3] + (spec[4] - spec[3]) * (s - tr.s0) / (tr.s1 - tr.s0)
    return pose, sb, m


# ------------------------------------------------------------------ fundo estático
def build_background(W, H):
    k = W / DW
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx / k, yy / k
    img = np.zeros((H, W, 3), np.float32)
    img[:] = (9, 8, 10)
    # chão das três pistas (gradiente que some para baixo)
    light = np.zeros((H, W), np.float32)
    for lx, tilt in ((170, 0.16), (540, 0.0), (910, -0.16)):
        ox, oy = lx, DH + 80
        vx, vy = dx - ox, dy - oy
        dist = np.hypot(vx, vy) + 1
        ang = np.arctan2(vx, -vy) - tilt
        cone = np.exp(-(ang / 0.2) ** 2) * np.exp(-dist / 1100.0)
        light += cone
    occl = np.zeros((H, W), np.float32)
    for top in LANE_TOPS:
        cy = np.interp(dx[0], _xs, _y) + top
        d = dy - cy[None, :]
        a = np.clip(d / 6.0, 0, 1) * np.clip((top + 470 - dy) / 70.0, 0, 1)
        occl = np.maximum(occl, a)
        img += (a * np.exp(-np.clip(d, 0, None) / 160.0))[..., None] * np.array([12, 9, 8], np.float32)
    img += (light * (1 - 0.8 * occl))[..., None] * np.array([255, 135, 55], np.float32) * 0.42
    # vinheta
    r = np.sqrt(((dx - DW / 2) / (DW * 0.62)) ** 2 + ((dy - DH / 2) / (DH * 0.6)) ** 2)
    img *= np.clip(1 - 0.6 * r ** 2.2, 0.15, 1)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    xs = np.arange(-60, DW + 60, 6)
    for top in LANE_TOPS:
        pts = [(x * k, (ground_y(x) + top) * k) for x in xs]
        dr.line(pts, fill=(112, 76, 50), width=max(1, int(5 * k)), joint="curve")
    return im


# ------------------------------------------------------------------ desenho
def draw_seg(dr, a, b, col, w, k, ox, oy):
    A = ((a[0] + ox) * k, (a[1] + oy) * k)
    B = ((b[0] + ox) * k, (b[1] + oy) * k)
    dr.line([A, B], fill=col, width=int(w * k))
    r = w * k / 2
    for P in (A, B):
        dr.ellipse([P[0] - r, P[1] - r, P[0] + r, P[1] + r], fill=col)


def draw_stick(dr, sk, k, oy, w=LINE_W, col=WHITE, back=BACK, head_extra=0):
    for chain, c in ((sk["legs"][0], back), (sk["arms"][0], back)):
        draw_seg(dr, chain[0], chain[1], c, w, k, 0, oy)
        draw_seg(dr, chain[1], chain[2], c, w, k, 0, oy)
    draw_seg(dr, sk["hip"], sk["sh"], col, w, k, 0, oy)
    draw_seg(dr, sk["sh"], sk["neck"], col, w, k, 0, oy)
    for chain in (sk["legs"][1], sk["arms"][1]):
        draw_seg(dr, chain[0], chain[1], col, w, k, 0, oy)
        draw_seg(dr, chain[1], chain[2], col, w, k, 0, oy)
    hx, hy = sk["head"]
    r = (LIMB["head"] + head_extra) * k
    dr.ellipse([hx * k - r, (hy + oy) * k - r, hx * k + r, (hy + oy) * k + r], fill=col)


def draw_boulder(dr, sb, k, oy):
    cx, cy = boulder_center(sb)
    cx, cy = cx * k, (cy + oy) * k
    R = R_BOULDER * k
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(50, 43, 40))
    rot = sb / R_BOULDER
    for a0, rr, sz in ((0.0, 0.52, 0.17), (2.2, 0.45, 0.12), (4.1, 0.6, 0.14), (1.1, 0.15, 0.09)):
        px, py = cx + math.cos(rot + a0) * rr * R, cy + math.sin(rot + a0) * rr * R
        dr.ellipse([px - sz * R, py - sz * R, px + sz * R, py + sz * R], fill=(36, 31, 29))
    dr.arc([cx - R, cy - R, cx + R, cy + R], 15, 165, fill=(150, 100, 62), width=max(1, int(6 * k)))
    dr.arc([cx - R, cy - R, cx + R, cy + R], 190, 350, fill=(72, 62, 57), width=max(1, int(3 * k)))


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
            c = (int(bb), int(bb * 0.85), int(bb * 0.7))
            dr.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=c)


def text_center(dr, txt, cx, cy, size, fill, ko, italic=False):
    dr.text((cx * ko, cy * ko), txt, font=font(size * ko, italic), fill=fill, anchor="mm")


def text_parts(dr, parts, cx, cy, size, ko):
    f = font(size * ko)
    total = sum(f.getlength(p) for p, _ in parts)
    x = cx * ko - total / 2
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
        pose, sb, m = char_state(ci, day, t)
        sk = skeleton(pose)
        states.append((sk, m))
        oy = LANE_TOPS[ci]
        draw_boulder(dr, sb, k, oy)
        draw_stick(dr, sk, k, oy)
    img = canvas.reduce(SS)

    # brilho vermelho do 3º personagem (cópia desfocada atrás das linhas brancas)
    sk = states[2][0]
    oy = LANE_TOPS[2]
    pts = [sk["head"], sk["hip"], sk["sh"]] + [p for c in sk["legs"] + sk["arms"] for p in c]
    x0 = int((min(p[0] for p in pts) - 90) * ko); x1 = int((max(p[0] for p in pts) + 90) * ko)
    y0 = int((min(p[1] for p in pts) + oy - 90) * ko); y1 = int((max(p[1] for p in pts) + oy + 90) * ko)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    draw_stick(md, sk, ko, oy, w=LINE_W + 12, col=255, back=255, head_extra=8)
    mask = mask.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(20 * ko))
    inten = (0.35 + 0.95 * (tg / DUR) ** 1.3) * (1 + 0.08 * math.sin(tg * 3.0))
    arr = np.asarray(img).astype(np.float32)
    mk = np.asarray(mask).astype(np.float32)[..., None] / 255.0
    arr[y0:y1, x0:x1] += mk * np.array(RED, np.float32) * inten * 1.5

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    # HUD
    text_center(dr, f"DIA {day}", DW / 2, 128, 132, WHITE, ko)
    for i, cx in enumerate((185, 540, 895)):
        text_center(dr, WORDS[i], cx, 268, 46, RED if i == 2 else (200, 200, 200), ko)
        text_center(dr, fmt(states[i][1]), cx, 336, 66, WHITE, ko)
    # pensamento
    th = THOUGHTS.get(day)
    if th:
        ci, txt, a, b, side, col = th
        al = smooth((t - a) / 0.35) * smooth((b - t) / 0.35)
        if al > 0:
            f = font(52 * ko, italic=txt.startswith("“"))
            ty = (LANE_TOPS[ci] + 58) * ko
            tx = 60 * ko if side == "left" else W - 60 * ko - f.getlength(txt)
            c = tuple(int(v * al) for v in col)
            dr.text((tx, ty), txt, font=f, fill=c, anchor="lm")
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
        al = smooth(t / 0.3) * smooth((b - a - t) / 0.3)
        c = int(245 * al)
        text_center(dr, f"{val} DIAS", DW / 2, DH / 2 - 60, 150, (c, c, c), ko)
        text_center(dr, "DEPOIS", DW / 2, DH / 2 + 80, 96, (c, c, c), ko)
        return img
    img = render_scene(val, t, tg, W, H, bg, dust)
    fade = smooth(t / 0.35)
    nxt = [s for s in SEGMENTS if s[2] == b]
    if nxt:
        fade *= smooth((b - tg) / 0.35)
    dim = 1 - 0.75 * smooth((tg - Q_START) / 0.5)
    m = fade * dim
    if tg >= Q_START:
        yy = np.arange(H, dtype=np.float32) / ko
        band = 1 - 0.75 * smooth((tg - Q_START) / 0.5) * np.exp(-((yy - 1155) / 190.0) ** 2)
        img = Image.fromarray((np.asarray(img).astype(np.float32) * (m * band)[:, None, None]).astype(np.uint8))
    elif m < 0.999:
        img = Image.fromarray((np.asarray(img).astype(np.float32) * m).astype(np.uint8))
    if tg >= Q_START:
        q = smooth((tg - Q_START) / 0.45)
        dr = ImageDraw.Draw(img)
        rise = (1 - q) * 40
        w_ = tuple(int(v * q) for v in WHITE)
        r_ = tuple(int(v * q) for v in RED)
        text_center(dr, "QUAL DELES", DW / 2, 1080 + rise, 128, w_, ko)
        text_parts(dr, [("É ", w_), ("VOCÊ", r_), ("?", w_)], DW / 2, 1230 + rise, 128, ko)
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
