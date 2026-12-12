#!/usr/bin/env python3
"""INICIANTE vs DEDICADO vs MONSTRO — barra fixa durante 365 dias (ritmo acelerado).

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
WORDS = ["INICIANTE", "DEDICADO", "MONSTRO"]
RED = (255, 46, 46)
WHITE = (245, 245, 245)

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

BAR_Y = 900
FLOOR_Y = 1700
COLS = [190, 540, 890]
GRIP = 78
L = dict(uarm=64, farm=62, torso=104, neck=16, head=34, thigh=80, shin=78)
LINE_W = 15
HANG = 98                    # ombro abaixo da barra (braços esticados)
TOP = 6                      # ombro abaixo da barra no topo da barra fixa

# ritmo: período de cada repetição (s) e contador inicial por dia
PERIOD = {1: {1: 0.95, 30: 1.25, 100: 1.55, 365: 1.85},
          2: {1: 0.70, 30: 0.62, 100: 0.56, 365: 0.50}}
BASE = {1: {1: 0, 30: 1480, 100: 4150, 365: 11900},
        2: {1: 0, 30: 9150, 100: 31400, 365: 117800}}
INI_FAIL, INI_RELEASE = 2.85, 4.0
INI_REPS = 3
MU_START, MU_DUR = 5.0, 0.7  # muscle-up final do MONSTRO no dia 365
THOUGHTS = {  # dia: (coluna, texto, t_in, t_out, alinhamento, cor)
    1: (0, "“Nunca vou conseguir.”", 4.8, 9.6, "left", (215, 215, 215)),
    30: (1, "“Meus braços tão queimando...”", 1.5, 6.2, "center", (215, 215, 215)),
    100: (2, "“Só mais uma.”", 1.5, 6.2, "right", (215, 215, 215)),
    365: (2, "NUNCA DESISTIU.", 5.6, 7.35, "right", RED),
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


def rep_height(p):
    """Altura (0 = pendurado, 1 = queixo acima da barra) dentro de uma repetição."""
    p = p % 1.0
    if p < 0.38:
        return ease_io(p / 0.38)
    if p < 0.48:
        return 1.0
    if p < 0.9:
        return 1 - ease_io((p - 0.48) / 0.42)
    return 0.0


def legs_front(hip, a, b, spread=1.0):
    """Pernas vistas de frente: a = elevação da coxa, b = dobra do joelho (rad)."""
    out = []
    for sgn in (-1, 1):
        k = (hip[0] + sgn * 17 * spread, hip[1] + L["thigh"] * math.cos(a))
        f = (k[0] - sgn * 3, k[1] + L["shin"] * math.cos(a - b))
        out.append((k, f))
    return out


def pose_hang(cx, h, t, sway):
    S = (cx + sway, BAR_Y + HANG - h * (HANG - TOP))
    hip = (cx + sway * 1.8, S[1] + L["torso"])
    a = 0.12 + 0.6 * h + 0.05 * math.sin(t * 2.1)
    b = 0.45 + 0.75 * h
    lg = legs_front(hip, a, b)
    head = (S[0], S[1] - L["neck"] - L["head"] - 2 * h)
    return dict(S=S, hip=hip, head=head, hands=[(cx - GRIP, BAR_Y), (cx + GRIP, BAR_Y)],
                knees=[lg[0][0], lg[1][0]], feet=[lg[0][1], lg[1][1]])


def pose_sit(cx, t, droop):
    """Sentado de pernas cruzadas no chão, cabeça baixa."""
    br = math.sin(2 * math.pi * t / 3.4)
    hip = (cx, FLOOR_Y - 34)
    S = (cx, hip[1] - 92 + 1.5 * br)
    head = (cx, S[1] - L["neck"] - L["head"] + 10 + droop * 10)
    knees = [(cx - 74, FLOOR_Y - 26), (cx + 74, FLOOR_Y - 26)]
    feet = [(cx + 20, FLOOR_Y - 12), (cx - 20, FLOOR_Y - 12)]
    hands = [(cx - 64, FLOOR_Y - 40 + br), (cx + 64, FLOOR_Y - 40 + br)]
    return dict(S=S, hip=hip, head=head, hands=hands, knees=knees, feet=feet)


def pose_support(cx, t):
    """Topo do muscle-up: corpo acima da barra, braços esticados."""
    bob = 2 * math.sin(t * 5.0)
    S = (cx, BAR_Y - 96 + bob)
    hip = (cx, S[1] + L["torso"])
    lg = legs_front(hip, 0.05, 0.2, 0.8)
    head = (cx, S[1] - L["neck"] - L["head"] - 4)
    return dict(S=S, hip=hip, head=head, hands=[(cx - GRIP, BAR_Y), (cx + GRIP, BAR_Y)],
                knees=[lg[0][0], lg[1][0]], feet=[lg[0][1], lg[1][1]])


def offset(p, dy):
    sh = lambda q: (q[0], q[1] + dy)
    return dict(S=sh(p["S"]), hip=sh(p["hip"]), head=sh(p["head"]), hands=[sh(q) for q in p["hands"]],
                knees=[sh(q) for q in p["knees"]], feet=[sh(q) for q in p["feet"]])


def blend(a, b, t):
    if t <= 0:
        return a
    if t >= 1:
        return b
    return {k: ([lerp2(p, q, t) for p, q in zip(a[k], b[k])] if isinstance(a[k], list) else lerp2(a[k], b[k], t))
            for k in a}


def skeleton(p):
    arms = []
    for sgn, hnd in zip((-1, 1), p["hands"]):
        el, e = ik(p["S"], hnd, L["uarm"], L["farm"], (sgn, 0.15))
        arms.append((p["S"], el, e))
    legs = [(p["hip"], k, f) for k, f in zip(p["knees"], p["feet"])]
    return dict(S=p["S"], hip=p["hip"], head=p["head"], arms=arms, legs=legs)


# ------------------------------------------------------------------ estado por frame
def state_iniciante(day, t):
    cx = COLS[0]
    if day != 1:
        return pose_sit(cx, t, 1.0 if day >= 100 else 0.5), INI_REPS
    if t < INI_FAIL:
        ph = t / 0.95
        h = rep_height(ph)
        reps = min(INI_REPS, int(math.floor(ph + 0.57)))
        return pose_hang(cx, h, t, 3 * math.sin(2 * math.pi * ph)), reps
    if t < INI_RELEASE:   # tenta mais uma, não consegue
        u = (t - INI_FAIL) / (INI_RELEASE - INI_FAIL)
        h = 0.32 * math.sin(math.pi * u)
        return pose_hang(cx, h, t, 2 * math.sin(t * 3)), INI_REPS
    # solta a barra e cai
    hang = pose_hang(cx, 0, INI_RELEASE, 0)
    fall_max = FLOOR_Y - hang["feet"][0][1] - 4
    tf = t - INI_RELEASE
    g = 4400.0
    dy = min(fall_max, 0.5 * g * tf * tf)
    p = offset(hang, dy)
    arms_up = smooth(tf / 0.15)
    p["hands"] = [lerp2(hh, (p["S"][0] + sg * 62, p["S"][1] - 104), arms_up) for hh, sg in zip(p["hands"], (-1, 1))]
    t_land = math.sqrt(2 * fall_max / g)
    if tf > t_land:
        p = blend(p, pose_sit(cx, t, 0.0), ease_io((tf - t_land) / 0.75))
    return p, INI_REPS


def state_rep(ci, day, t):
    cx = COLS[ci]
    per = PERIOD[ci][day]
    ph0 = 0.0 if day == 1 else (0.25 if ci == 1 else 0.7)
    ph = ph0 + t / per
    base = BASE[ci][day]
    cnt = lambda q: math.floor(q + 0.57)
    if ci == 2 and day == 365 and t >= MU_START:
        ph_s = ph0 + MU_START / per
        p0 = pose_hang(cx, rep_height(ph_s), MU_START, 0)
        u = (t - MU_START) / MU_DUR
        mid = pose_hang(cx, 1.0, t, 0)
        if u < 0.45:
            p = blend(p0, mid, ease_io(u / 0.45))
        else:
            p = blend(mid, pose_support(cx, t), ease_io((u - 0.45) / 0.55))
        reps = base + cnt(ph_s) - cnt(ph0) + (1 if u > 0.8 else 0)
        return p, reps
    sway = (3 if ci == 2 else 4) * math.sin(2 * math.pi * ph)
    return pose_hang(cx, rep_height(ph), t, sway), base + cnt(ph) - cnt(ph0)


def char_state(ci, day, t):
    if ci == 0:
        p, r = state_iniciante(day, t)
    else:
        p, r = state_rep(ci, day, t)
    return skeleton(p), r


# ------------------------------------------------------------------ fundo estático
def build_background(W, H):
    k = W / DW
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx / k, yy / k
    img = np.zeros((H, W, 3), np.float32)
    img[:] = (9, 8, 10)
    light = np.zeros((H, W), np.float32)
    for lx, tilt in ((190, 0.12), (540, 0.0), (890, -0.12)):
        vx, vy = dx - lx, dy - (DH + 60)
        dist = np.hypot(vx, vy) + 1
        ang = np.arctan2(vx, -vy) - tilt
        light += np.exp(-(ang / 0.21) ** 2) * np.exp(-dist / 1250.0)
    floor = np.clip((dy - FLOOR_Y) / 5.0, 0, 1)
    img += (light * (1 - 0.75 * floor))[..., None] * np.array([255, 135, 55], np.float32) * 0.46
    img += (floor * np.exp(-np.clip(dy - FLOOR_Y, 0, None) / 120.0))[..., None] * np.array([14, 10, 8], np.float32)
    r = np.sqrt(((dx - DW / 2) / (DW * 0.62)) ** 2 + ((dy - DH / 2) / (DH * 0.6)) ** 2)
    img *= np.clip(1 - 0.6 * r ** 2.2, 0.15, 1)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    w = lambda v: max(1, int(v * k))
    dr.line([(0, FLOOR_Y * k), (W, FLOOR_Y * k)], fill=(112, 76, 50), width=w(5))
    for px in (40, 1040):    # postes
        dr.line([(px * k, (BAR_Y - 6) * k), (px * k, FLOOR_Y * k)], fill=(70, 60, 54), width=w(14))
        dr.line([((px + 5) * k, (BAR_Y + 10) * k), ((px + 5) * k, FLOOR_Y * k)], fill=(120, 82, 54), width=w(3))
    dr.line([(28 * k, BAR_Y * k), (1052 * k, BAR_Y * k)], fill=(120, 108, 98), width=w(13))
    dr.line([(28 * k, (BAR_Y + 5) * k), (1052 * k, (BAR_Y + 5) * k)], fill=(205, 140, 85), width=w(3))
    return im


# ------------------------------------------------------------------ desenho
def draw_seg(dr, a, b, col, w, k):
    A, B = (a[0] * k, a[1] * k), (b[0] * k, b[1] * k)
    dr.line([A, B], fill=col, width=int(w * k))
    r = w * k / 2
    for P in (A, B):
        dr.ellipse([P[0] - r, P[1] - r, P[0] + r, P[1] + r], fill=col)


def draw_stick(dr, sk, k, w=LINE_W, col=WHITE, head_extra=0):
    for ch in sk["legs"] + sk["arms"]:
        draw_seg(dr, ch[0], ch[1], col, w, k)
        draw_seg(dr, ch[1], ch[2], col, w, k)
    draw_seg(dr, sk["hip"], sk["S"], col, w, k)
    hx, hy = sk["head"]
    draw_seg(dr, sk["S"], (hx, hy + L["head"] * 0.5), col, w, k)
    r = (L["head"] + head_extra) * k
    dr.ellipse([hx * k - r, hy * k - r, hx * k + r, hy * k + r], fill=col)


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
    states = [char_state(ci, day, t) for ci in range(3)]
    for sk, _ in states:
        draw_stick(dr, sk, k)
    img = canvas.reduce(SS)

    # brilho vermelho do MONSTRO (cópia desfocada atrás das linhas brancas)
    sk = states[2][0]
    pts = [sk["head"], sk["hip"], sk["S"]] + [p for c in sk["legs"] + sk["arms"] for p in c]
    x0 = max(0, int((min(p[0] for p in pts) - 90) * ko)); x1 = min(W, int((max(p[0] for p in pts) + 90) * ko))
    y0 = max(0, int((min(p[1] for p in pts) - 90) * ko)); y1 = min(H, int((max(p[1] for p in pts) + 90) * ko))
    mask = Image.new("L", (W, H), 0)
    draw_stick(ImageDraw.Draw(mask), sk, ko, w=LINE_W + 12, col=255, head_extra=8)
    mask = mask.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(20 * ko))
    inten = (0.35 + 0.95 * (tg / DUR) ** 1.3) * (1 + 0.08 * math.sin(tg * 3.0))
    arr = np.asarray(img).astype(np.float32)
    arr[y0:y1, x0:x1] += np.asarray(mask).astype(np.float32)[..., None] / 255.0 * np.array(RED, np.float32) * inten * 1.5
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    dr = ImageDraw.Draw(img)
    text_center(dr, f"DIA {day}", DW / 2, 128, 132, WHITE, ko)
    for i, cx in enumerate((185, 540, 895)):
        text_center(dr, WORDS[i], cx, 268, 46, RED if i == 2 else (200, 200, 200), ko)
        text_center(dr, fmt(states[i][1]), cx, 336, 66, WHITE, ko)
    th = THOUGHTS.get(day)
    if th:
        ci, txt, a, b, align, col = th
        al = smooth((t - a) / 0.25) * smooth((b - t) / 0.25)
        if al > 0:
            f = font(52 * ko, italic=txt.startswith("“"))
            tw = f.getlength(txt)
            tx = {"left": 50 * ko, "right": W - 50 * ko - tw, "center": (W - tw) / 2}[align]
            dr.text((tx, 600 * ko), txt, font=f, fill=tuple(int(v * al) for v in col), anchor="lm")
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
        band = (1 - 0.3 * q) * (1 - 0.6 * q * np.exp(-((yy - 550) / 190.0) ** 2))
        img = Image.fromarray((np.asarray(img).astype(np.float32) * (m * band)[:, None, None]).astype(np.uint8))
        dr = ImageDraw.Draw(img)
        rise = (1 - q) * 40
        w_ = tuple(int(v * q) for v in WHITE)
        r_ = tuple(int(v * q) for v in RED)
        text_center(dr, "QUAL DELES", DW / 2, 480 + rise, 128, w_, ko)
        text_parts(dr, [("É ", w_), ("VOCÊ", r_), ("?", w_)], DW / 2, 630 + rise, 128, ko)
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
