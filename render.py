#!/usr/bin/env python3
"""SEDENTÁRIO vs ATLETA vs MÁQUINA — socando um saco de pancada durante 365 dias (ritmo acelerado).

Uso:
    python3 render.py          # 720x1280 (rápido)
    python3 render.py --full   # 1080x1920
Saída: out/short.mp4 (30 fps, sem áudio) + out/preview.jpg (8 frames)
"""
import argparse
import bisect
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ------------------------------------------------------------------ config
FPS = 30
DW, DH = 1080, 1920
SS = 2
WORDS = ["SEDENTÁRIO", "ATLETA", "MÁQUINA"]
RED = (255, 46, 46)
WHITE = (245, 245, 245)
BACK = (165, 165, 165)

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
FLOOR = 420                  # chão abaixo do topo da pista
BX = 430                     # centro do lutador (entre os pés)
PIVOT = (610, 18)            # ponto de fixação da corrente
CHAIN = 100
BAG_LEN = 220
BAG_R = 50
LIMB = dict(thigh=60, shin=60, uarm=47, farm=45, torso=76, neck=14, head=28)
LINE_W = 14

PERIOD = {1: {1: 0.55, 30: 0.65, 100: 0.75, 365: 0.85},
          2: {1: 0.40, 30: 0.35, 100: 0.30, 365: 0.30}}
BASE = {1: {1: 0, 30: 3900, 100: 12600, 365: 41800},
        2: {1: 0, 30: 15200, 100: 52700, 365: 151300}}
SED_STOP = 2.9               # sedentário para de socar
SED_SIT0 = 4.1
MQ_END = 4.9                 # máquina: última sequência antes de rasgar o saco
THOUGHTS = {  # dia: (pista, texto, t_in, t_out, cor)
    1: (0, "“Cansei. Chega.”", 4.6, 9.6, (215, 215, 215)),
    30: (1, "“Meus braços pesam...”", 1.5, 6.2, (215, 215, 215)),
    100: (2, "“Mais forte.”", 1.5, 6.2, (215, 215, 215)),
    365: (2, "NUNCA DESISTIU.", 5.6, 7.35, RED),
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


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def fmt(n):
    return f"{int(n):,}".replace(",", ".")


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


# ------------------------------------------------------------------ socos + física do saco
class Fight:
    """Agenda de socos (início, duração) e balanço do saco para um personagem num dia."""

    def __init__(self, ci, day, T):
        self.starts, self.periods = [], []
        t = 0.2 if day == 1 else 0.05 + 0.1 * ci
        while True:
            if ci == 0:
                if day != 1 or t > SED_STOP:
                    break
                p = 0.85
            elif ci == 2 and day == 365:
                if t > MQ_END:
                    break
                p = lerp(0.30, 0.17, smooth((t - 1.0) / 2.2))
            else:
                if t > T:
                    break
                p = PERIOD[ci][day]
            self.starts.append(t)
            self.periods.append(p)
            t += p
        self.contacts = [s + 0.35 * p for s, p in zip(self.starts, self.periods)]
        # pêndulo amortecido com impulsos a cada contato
        dt = 1 / 240.0
        self.ts = np.arange(0, T + 0.5, dt)
        ang = np.zeros_like(self.ts)
        a, v = 0.0, 0.0
        power = 1.45 if ci == 2 else 1.0
        ci_idx = 0
        for i, tt in enumerate(self.ts):
            while ci_idx < len(self.contacts) and self.contacts[ci_idx] <= tt:
                v += (0.32 if ci_idx % 2 == 0 else 0.46) * power
                ci_idx += 1
            v += (-46.0 * a - 2.4 * v) * dt
            a += v * dt
            ang[i] = a
        self.ang = ang

    def bag_angle(self, t):
        return float(np.interp(t, self.ts, self.ang))

    def punch(self, t):
        """-> (braço 0/1, extensão 0..1) do soco atual."""
        i = bisect.bisect_right(self.starts, t) - 1
        if i < 0:
            return 0, 0.0
        u = (t - self.starts[i]) / self.periods[i]
        if u >= 1:
            return i % 2, 0.0
        if u < 0.35:
            e = ease_out(u / 0.35)
        elif u < 0.45:
            e = 1.0
        elif u < 0.9:
            e = 1 - ease_io((u - 0.45) / 0.45)
        else:
            e = 0.0
        return i % 2, e

    def count(self, t):
        return bisect.bisect_right(self.contacts, t)


FIGHTS = {}
for _ci in range(3):
    for _seg in SEGMENTS:
        if _seg[0] == "scene":
            FIGHTS[(_ci, _seg[1])] = Fight(_ci, _seg[1], _seg[3] - _seg[2])
T_TEAR = FIGHTS[(2, 365)].contacts[-1]


def bag_geom(oy, ang, shrink=0.0):
    px, py = PIVOT[0], PIVOT[1] + oy
    d = (math.sin(-ang), math.cos(ang))      # ângulo + => fundo vai para a direita
    d = (-d[0], d[1])
    top = (px + d[0] * CHAIN, py + d[1] * CHAIN)
    blen = BAG_LEN * (1 - shrink)
    bot = (px + d[0] * (CHAIN + blen), py + d[1] * (CHAIN + blen))
    return (px, py), top, bot, d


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


def pose_box(oy, t, arm, ext, bag, bounce_rate, tired=0.0):
    F = oy + FLOOR
    bounce = abs(math.sin(math.pi * t * bounce_rate)) * 6 * (1 - tired)
    breath = 1.5 * math.sin(2 * math.pi * t / 2.6)
    lunge = ext * (14 if arm == 1 else 8)
    hip = (BX + lunge * 0.4, F - 108 - bounce + breath * tired + 10 * tired)
    ang = math.radians(9 + ext * (14 if arm == 1 else 7) + 16 * tired)
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    guard = [(sh[0] + 44, sh[1] - 28), (sh[0] + 26, sh[1] - 20)]
    low = [(sh[0] + 30, sh[1] + 70), (sh[0] + 14, sh[1] + 74)]
    guard = [lerp2(g, l_, tired) for g, l_ in zip(guard, low)]
    _, top, bot, d = bag_geom(oy, bag)
    # ponto do saco na altura do ombro (lado voltado ao lutador)
    s = clamp((sh[1] - 12 - top[1]) / max(1e-3, bot[1] - top[1]))
    c = lerp2(top, bot, s)
    target = (c[0] - BAG_R * d[1], c[1] + BAG_R * d[0] * 0.0)
    hands = list(guard)
    hands[arm] = lerp2(guard[arm], target, ext)
    feet = [(BX - 50, F), (BX + 44, F)]
    return dict(hip=hip, ang=ang, head=math.radians(-6 + 22 * tired), feet=feet, hands=hands,
                kp=(1, -0.2), ep=[(0, 1), (0, 1)])


def pose_sit(oy, t):
    F = oy + FLOOR
    br = math.sin(2 * math.pi * t / 3.4)
    hip = (BX - 40, F - 20)
    ang = math.radians(28 + br * 1.5)
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    return dict(hip=hip, ang=ang, head=math.radians(40), feet=[(BX + 58, F), (BX + 74, F)],
                hands=[(BX + 22, F - 78 + br), (BX + 34, F - 74 + br)], kp=(0.4, -1), ep=[(0, 1), (0, 1)])


def pose_victory(oy, t):
    F = oy + FLOOR
    b = 4 * abs(math.sin(math.pi * t * 1.6))
    hip = (BX, F - 114 - b)
    ang = math.radians(-3)
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    return dict(hip=hip, ang=ang, head=math.radians(-14), feet=[(BX - 44, F), (BX + 40, F)],
                hands=[(sh[0] + 62, sh[1] - 72 - b), (sh[0] - 52, sh[1] - 74 + b)],
                kp=(1, -0.2), ep=[(1, 0.2), (-1, 0.2)])


def blend(a, b, t):
    if t <= 0:
        return a
    if t >= 1:
        return b
    out = {}
    for k_ in a:
        if isinstance(a[k_], list):
            out[k_] = [lerp2(p, q, t) for p, q in zip(a[k_], b[k_])]
        elif isinstance(a[k_], tuple):
            out[k_] = lerp2(a[k_], b[k_], t)
        else:
            out[k_] = lerp(a[k_], b[k_], t)
    return out


def skeleton(p):
    hip, ang = p["hip"], p["ang"]
    sh = (hip[0] + math.sin(ang) * LIMB["torso"], hip[1] - math.cos(ang) * LIMB["torso"])
    ha = ang + p["head"]
    hd = LIMB["neck"] + LIMB["head"]
    head = (sh[0] + math.sin(ha) * hd, sh[1] - math.cos(ha) * hd)
    neck = (sh[0] + math.sin(ha) * LIMB["neck"] * 0.6, sh[1] - math.cos(ha) * LIMB["neck"] * 0.6)
    legs = [(hip,) + ik(hip, f, LIMB["thigh"], LIMB["shin"], p["kp"]) for f in p["feet"]]
    arms = [(sh,) + ik(sh, h, LIMB["uarm"], LIMB["farm"], ep) for h, ep in zip(p["hands"], p["ep"])]
    # ordem: [traseiro, dianteiro]
    return dict(hip=hip, sh=sh, head=head, neck=neck, legs=[legs[0], legs[1]], arms=[arms[1], arms[0]])


def char_state(ci, day, t):
    oy = LANE_TOPS[ci]
    fg = FIGHTS[(ci, day)]
    bag = fg.bag_angle(t)
    arm, ext = fg.punch(t)
    shrink = 0.0
    if ci == 0:
        if day != 1:
            pose = pose_sit(oy, t)
        else:
            tired = smooth((t - SED_STOP - 0.4) / 0.6)
            pose = pose_box(oy, t, arm, ext, bag, 1.4, tired)
            pose = blend(pose, pose_sit(oy, t), ease_io((t - SED_SIT0) / 0.8))
        return skeleton(pose), bag, BASE.get(0, {}).get(day, 0) + FIGHTS[(0, 1)].count(t if day == 1 else 99), 0.0
    rate = {1: 2.2, 2: 2.8}[ci]
    pose = pose_box(oy, t, arm, ext, bag, rate)
    if ci == 2 and day == 365:
        pose = blend(pose, pose_victory(oy, t), ease_io((t - (T_TEAR + 0.4)) / 0.6))
        shrink = 0.28 * smooth((t - T_TEAR) / 2.2)
    return skeleton(pose), bag, BASE[ci][day] + fg.count(t), shrink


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
        d = dy - (top + FLOOR)
        a = np.clip(d / 5.0, 0, 1) * np.clip((top + 480 - dy) / 60.0, 0, 1)
        occl = np.maximum(occl, a)
        img += (a * np.exp(-np.clip(d, 0, None) / 120.0))[..., None] * np.array([12, 9, 8], np.float32)
    img += (light * (1 - 0.8 * occl))[..., None] * np.array([255, 135, 55], np.float32) * 0.44
    r = np.sqrt(((dx - DW / 2) / (DW * 0.62)) ** 2 + ((dy - DH / 2) / (DH * 0.6)) ** 2)
    img *= np.clip(1 - 0.6 * r ** 2.2, 0.15, 1)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for top in LANE_TOPS:
        dr.line([(0, (top + FLOOR) * k), (W, (top + FLOOR) * k)], fill=(112, 76, 50), width=max(1, int(5 * k)))
        px, py = PIVOT[0] * k, (PIVOT[1] + top) * k
        dr.line([(px - 40 * k, py), (px + 40 * k, py)], fill=(90, 78, 70), width=max(1, int(8 * k)))
    return im


# ------------------------------------------------------------------ desenho
def draw_seg(dr, a, b, col, w, k):
    A, B = (a[0] * k, a[1] * k), (b[0] * k, b[1] * k)
    dr.line([A, B], fill=col, width=max(1, int(w * k)))
    r = w * k / 2
    for P in (A, B):
        dr.ellipse([P[0] - r, P[1] - r, P[0] + r, P[1] + r], fill=col)


def draw_stick(dr, sk, k, w=LINE_W, col=WHITE, back=BACK, head_extra=0, fist=True):
    for chain, c in ((sk["legs"][0], back), (sk["arms"][0], back)):
        draw_seg(dr, chain[0], chain[1], c, w, k)
        draw_seg(dr, chain[1], chain[2], c, w, k)
        if fist and chain is sk["arms"][0]:
            r = w * 0.95 * k
            dr.ellipse([chain[2][0] * k - r, chain[2][1] * k - r, chain[2][0] * k + r, chain[2][1] * k + r], fill=c)
    draw_seg(dr, sk["hip"], sk["sh"], col, w, k)
    draw_seg(dr, sk["sh"], sk["neck"], col, w, k)
    for chain in (sk["legs"][1], sk["arms"][1]):
        draw_seg(dr, chain[0], chain[1], col, w, k)
        draw_seg(dr, chain[1], chain[2], col, w, k)
    f = sk["arms"][1][2]
    if fist:
        r = w * 0.95 * k
        dr.ellipse([f[0] * k - r, f[1] * k - r, f[0] * k + r, f[1] * k + r], fill=col)
    hx, hy = sk["head"]
    r = (LIMB["head"] + head_extra) * k
    dr.ellipse([hx * k - r, hy * k - r, hx * k + r, hy * k + r], fill=col)


def draw_bag(dr, oy, ang, k, shrink, torn, t_since):
    piv, top, bot, d = bag_geom(oy, ang, shrink)
    dr.line([(piv[0] * k, piv[1] * k), (top[0] * k, top[1] * k)], fill=(110, 100, 92), width=max(1, int(5 * k)))
    draw_seg(dr, top, bot, (66, 38, 33), BAG_R * 2, k)
    # faixas e luz quente vinda de baixo
    for s in (0.12, 0.88):
        c = lerp2(top, bot, s)
        n = (d[1], -d[0])
        draw_seg(dr, (c[0] - n[0] * (BAG_R - 6), c[1] - n[1] * (BAG_R - 6)),
                 (c[0] + n[0] * (BAG_R - 6), c[1] + n[1] * (BAG_R - 6)), (44, 26, 23), 7, k)
    R = BAG_R * k
    dr.arc([bot[0] * k - R, bot[1] * k - R, bot[0] * k + R, bot[1] * k + R], 20, 160,
           fill=(150, 92, 60), width=max(1, int(5 * k)))
    if torn:
        g = min(1.0, t_since / 0.25)
        c = lerp2(top, bot, 0.93)
        w = BAG_R * 1.3 * g
        dr.ellipse([(c[0] - w / 2) * k, (c[1] - 14) * k, (c[0] + w / 2) * k, (c[1] + 14 + 10 * g) * k], fill=(14, 10, 9))


def draw_sand(dr, oy, ang, k, t_since):
    _, top, bot, d = bag_geom(oy, ang, 0.28 * smooth(t_since / 2.2))
    F = oy + FLOOR
    src = (bot[0], bot[1] + BAG_R * 0.6)
    rng = np.random.default_rng(3)
    n = 320
    spawn = rng.uniform(0, 2.6, n)
    jx = rng.normal(0, 10, n)
    vx0 = rng.normal(0, 25, n)
    sz = rng.uniform(3.0, 6.0, n)
    flow = clamp(1 - (t_since - 2.0) / 1.0)
    for i in range(n):
        age = t_since - spawn[i]
        if age < 0:
            continue
        y = src[1] + 0.5 * 2600 * age * age
        if y > F - 4:
            continue
        x = src[0] + jx[i] + vx0[i] * age
        c = (196, 156, 100)
        r = sz[i] * k
        dr.ellipse([x * k - r, y * k - r, x * k + r, y * k + r], fill=c)
    # monte de areia crescendo no chão
    h = 46 * smooth((t_since - 0.15) / 2.6)
    if h > 1:
        w = 60 + h * 2.6
        cx = src[0]
        dr.chord([(cx - w) * k, (F - h) * k, (cx + w) * k, (F + h) * k], 180, 360, fill=(172, 134, 84))
    if flow > 0 and t_since > 0.05:
        dr.line([(src[0] * k, src[1] * k), (src[0] * k, (F - h) * k)], fill=(196, 156, 100),
                width=max(1, int(16 * flow * k)))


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
        sk, bag, cnt, shrink = char_state(ci, day, t)
        states.append((sk, cnt))
        oy = LANE_TOPS[ci]
        torn = ci == 2 and day == 365 and t >= T_TEAR
        draw_bag(dr, oy, bag, k, shrink, torn, t - T_TEAR)
        if torn:
            draw_sand(dr, oy, bag, k, t - T_TEAR)
        draw_stick(dr, sk, k)
    img = canvas.reduce(SS)

    sk = states[2][0]
    pts = [sk["head"], sk["hip"], sk["sh"]] + [p for c in sk["legs"] + sk["arms"] for p in c]
    x0 = max(0, int((min(p[0] for p in pts) - 90) * ko)); x1 = min(W, int((max(p[0] for p in pts) + 90) * ko))
    y0 = max(0, int((min(p[1] for p in pts) - 90) * ko)); y1 = min(H, int((max(p[1] for p in pts) + 90) * ko))
    mask = Image.new("L", (W, H), 0)
    draw_stick(ImageDraw.Draw(mask), sk, ko, w=LINE_W + 12, col=255, back=255, head_extra=8)
    mask = mask.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(20 * ko))
    inten = (0.35 + 0.95 * (tg / DUR) ** 1.3) * (1 + 0.08 * math.sin(tg * 3.0))
    arr = np.asarray(img).astype(np.float32)
    arr[y0:y1, x0:x1] += np.asarray(mask).astype(np.float32)[..., None] / 255.0 * np.array(RED, np.float32) * inten * 1.5
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    dr = ImageDraw.Draw(img)
    text_center(dr, f"DIA {day}", DW / 2, 128, 132, WHITE, ko)
    for i, cx in enumerate((185, 540, 895)):
        text_center(dr, WORDS[i], cx, 268, 44, RED if i == 2 else (200, 200, 200), ko)
        text_center(dr, fmt(states[i][1]), cx, 336, 66, WHITE, ko)
    th = THOUGHTS.get(day)
    if th:
        ci, txt, a, b, col = th
        al = smooth((t - a) / 0.25) * smooth((b - t) / 0.25)
        if al > 0:
            f = font(50 * ko, italic=txt.startswith("“"))
            dr.text((55 * ko, (LANE_TOPS[ci] + 62) * ko), txt, font=f,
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
