"""Trilha de efeitos sonoros sintetizados (100% procedurais, sem amostras de terceiros).
Cada som é posicionado no quadro global (30 FPS) em que a ação acontece na imagem.
Sem vozes, diálogos, narração ou música — apenas efeitos e ambiências.

Uso: python3 sons.py <saida.wav>
"""
import sys
import wave
import numpy as np

SR = 48000
FPS = 30
TOTAL = 1209
DUR = TOTAL / FPS
N = int(DUR * SR) + 1
rng = np.random.default_rng(7)

L = np.zeros(N, np.float32)
R = np.zeros(N, np.float32)


def t2s(t):
    return int(round(t * SR))


def fr(g):
    """quadro global -> segundos"""
    return g / FPS


# ------------------------------------------------------------- primitivas
def noise(d):
    return rng.standard_normal(max(1, int(d * SR))).astype(np.float32)


def band(x, lo=None, hi=None, soft=0.15):
    """Passa-faixa por FFT com bordas suaves (lo/hi em Hz)."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.ones_like(f)
    if lo:
        m *= 1 / (1 + (lo / np.maximum(f, 1)) ** (2 / soft * 0.15 * 4))
    if hi:
        m *= 1 / (1 + (f / hi) ** (2 / soft * 0.15 * 4))
    return np.fft.irfft(X * m, n).astype(np.float32)


def env_exp(n, attack=0.005, decay=0.2):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return (a * np.exp(-np.maximum(t - attack, 0) / decay)).astype(np.float32)


def env_ar(n, attack, release):
    t = np.arange(n) / SR
    d = n / SR
    return (np.clip(t / max(attack, 1e-4), 0, 1) * np.clip((d - t) / max(release, 1e-4), 0, 1)).astype(np.float32)


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) or 1
    return (x / m * peak).astype(np.float32)


def sweep_noise(d, f0, f1, width=0.6):
    """Ruído com faixa que desliza de f0 a f1 (whoosh)."""
    n = int(d * SR)
    out = np.zeros(n, np.float32)
    seg = 24
    hop = n // seg
    win = np.hanning(hop * 2).astype(np.float32)
    src = noise(d + 0.2 + 4 * hop / SR)
    for i in range(seg):
        c = f0 * (f1 / f0) ** (i / (seg - 1))
        a = i * hop
        chunk = src[a:a + hop * 2]
        if a + hop * 2 > n:
            break
        out[a:a + hop * 2] += band(chunk, c * (1 - width), c * (1 + width)) * win
    return out


def place(sig, t, gain=1.0, pan=0.0):
    """Coloca o som no tempo t (s). pan -1 (esq.) .. +1 (dir.)."""
    a = t2s(t)
    if a >= N or a + len(sig) <= 0:
        return
    s = sig
    if a < 0:
        s = s[-a:]
        a = 0
    s = s[:N - a]
    gl = gain * np.sqrt(0.5 * (1 - pan))
    gr = gain * np.sqrt(0.5 * (1 + pan))
    L[a:a + len(s)] += s * gl
    R[a:a + len(s)] += s * gr


def bed(sig_fn, g0, g1, gain, fade=0.03, pan=0.0, stereo=True):
    """Ambiência contínua entre dois quadros globais (corte seco com micro-fade)."""
    d = fr(g1 + 1) - fr(g0)
    n = int(d * SR)
    for side, pn in ((0, -1), (1, 1)) if stereo else ((0, pan),):
        s = sig_fn(d)[:n]
        s = s * env_ar(len(s), fade, fade)
        if stereo:
            a = t2s(fr(g0))
            s = s[:N - a]
            (L if side == 0 else R)[a:a + len(s)] += s * gain * 0.75
        else:
            place(s, fr(g0), gain, pan)


# ---------------------------------------------------------------- sons
def rain(d, bright=1.0):
    x = band(noise(d), 900, 9000 * bright) * 0.6
    drops = np.zeros_like(x)
    k = int(d * 260)
    idx = rng.integers(0, len(x) - 400, k)
    click = band(noise(0.006), 2000, 10000) * env_exp(int(0.006 * SR), 0.0005, 0.0015)
    for i in idx:
        drops[i:i + len(click)] += click * rng.uniform(0.2, 1.0)
    lfo = 1 + 0.15 * np.sin(np.arange(len(x)) / SR * 2 * np.pi * 0.3)
    return norm(x * lfo + drops * 0.8, 0.5)


def window_rain(d):
    return band(rain(d), 150, 2500)


def wind(d, lo=80, hi=900, speed=0.25):
    x = band(noise(d), lo, hi)
    t = np.arange(len(x)) / SR
    m = 0.6 + 0.4 * np.sin(2 * np.pi * speed * t + rng.uniform(0, 6)) * np.sin(2 * np.pi * speed * 0.37 * t + 1)
    return norm(x * m, 0.5)


def room_tone(d):
    return norm(band(noise(d), 40, 220), 0.18)


def rumble(d):
    x = band(noise(d), 20, 120)
    return norm(x, 0.6)


def tick(hi=True):
    f = 3200 if hi else 2400
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * env_exp(n, 0.0003, 0.006) + band(noise(0.05), 1500, 6000) * env_exp(n, 0.0002, 0.003)
    return norm(s, 0.5)


def gunshot(dist=1.0):
    n = int(1.4 * SR)
    crack = band(noise(1.4), 700, 9000) * env_exp(n, 0.0005, 0.03 * dist)
    body = band(noise(1.4), 60, 600) * env_exp(n, 0.001, 0.12 * dist)
    tail = band(noise(1.4), 100, 1500) * env_exp(n, 0.02, 0.45)
    return norm(crack * 1.0 + body * 1.4 + tail * 0.25, 1.0)


def explosion(big=1.0, d=3.0):
    n = int(d * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (55 * np.exp(-t * 3) + 28) * t) * env_exp(n, 0.002, 0.5 * big)
    roar = band(noise(d), 30, 900) * env_exp(n, 0.004, 0.7 * big)
    crack = band(noise(d), 1000, 8000) * env_exp(n, 0.001, 0.06)
    return norm(thump * 1.4 + roar * 1.2 + crack * 0.6, 1.0)


def debris(d=1.2, count=40):
    out = np.zeros(int(d * SR), np.float32)
    for _ in range(count):
        tt = rng.uniform(0.05, d - 0.1) ** 1.3 / d ** 0.3
        g = band(noise(0.04), 300, 3500) * env_exp(int(0.04 * SR), 0.0005, 0.008)
        a = int(min(tt, d - 0.06) * SR)
        out[a:a + len(g)] += g * rng.uniform(0.2, 1.0) * (1 - tt / d)
    return norm(out, 0.7)


def metal(freqs, d=1.2, decay=0.35, click=0.6):
    n = int(d * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / (decay * (1.2 - i * 0.12))) / (1 + i * 0.4)
            for i, f in enumerate(freqs))
    s = s + band(noise(d), 2000, 9000) * env_exp(n, 0.0002, 0.004) * click * 3
    return norm(s * env_exp(n, 0.0008, 10), 1.0)


def thud(d=0.4, lo=40, hi=300, decay=0.08):
    n = int(d * SR)
    return norm(band(noise(d), lo, hi) * env_exp(n, 0.002, decay), 1.0)


def step(kind='lama'):
    if kind == 'lama':
        a = band(noise(0.22), 80, 700) * env_exp(int(0.22 * SR), 0.004, 0.05)
        b = band(noise(0.22), 900, 3000) * env_exp(int(0.22 * SR), 0.03, 0.04) * 0.5   # 'squish'
        return norm(a + np.roll(b, int(0.02 * SR)), 0.8)
    if kind == 'cascalho':
        out = np.zeros(int(0.2 * SR), np.float32)
        for _ in range(14):
            g = band(noise(0.015), 1200, 6000) * env_exp(int(0.015 * SR), 0.0003, 0.003)
            a = rng.integers(0, int(0.08 * SR))
            out[a:a + len(g)] += g * rng.uniform(0.3, 1)
        return norm(out + thud(0.2, 60, 300, 0.03) * 0.6, 0.7)
    if kind == 'neve':
        out = np.zeros(int(0.25 * SR), np.float32)
        for _ in range(22):
            g = band(noise(0.01), 2500, 9000) * env_exp(int(0.01 * SR), 0.0003, 0.002)
            a = rng.integers(0, int(0.12 * SR))
            out[a:a + len(g)] += g * rng.uniform(0.2, 1)
        return norm(out, 0.6)
    if kind == 'madeira':
        return norm(band(noise(0.15), 120, 900) * env_exp(int(0.15 * SR), 0.002, 0.03), 0.6)
    return norm(band(noise(0.18), 150, 2500) * env_exp(int(0.18 * SR), 0.002, 0.035), 0.6)   # pedra


def whoosh(d=0.45, up=True):
    s = sweep_noise(d, 300 if up else 4000, 4000 if up else 300)
    n = len(s)
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return norm(s * e, 0.8)


def riser(d=0.5):
    s = sweep_noise(d, 400, 7000, 0.5)
    e = np.linspace(0, 1, len(s)) ** 2.5
    return norm(s * e, 0.8)


def whistle(d=0.7):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 2900 + 120 * np.sign(np.sin(2 * np.pi * 26 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * 0.8 + band(noise(d), 2500, 4000) * 0.25
    return norm(s * env_ar(n, 0.02, 0.08), 0.8)


def crowd(d, chant=True):
    """Multidão sem palavras: murmúrio com formantes + pulsação de marcha/palavra de ordem."""
    x = np.zeros(int(d * SR), np.float32)
    for c, w in ((350, 0.5), (800, 0.4), (1300, 0.3), (2400, 0.15)):
        x += band(noise(d), c * 0.7, c * 1.3) * w
    t = np.arange(len(x)) / SR
    if chant:
        x *= 0.7 + 0.3 * np.clip(np.sin(2 * np.pi * 0.9 * t), 0, 1) ** 2
    return norm(x, 0.6)


def paper(d):
    out = np.zeros(int(d * SR), np.float32)
    for _ in range(int(d * 30)):
        g = band(noise(0.05), 2000, 8000) * env_ar(int(0.05 * SR), 0.01, 0.03)
        a = rng.integers(0, len(out) - len(g))
        out[a:a + len(g)] += g * rng.uniform(0.2, 1)
    return norm(out, 0.5)


def fire(d):
    x = band(noise(d), 40, 500) * 0.8
    t = np.arange(len(x)) / SR
    x *= 0.8 + 0.2 * np.sin(2 * np.pi * 3.1 * t) * np.sin(2 * np.pi * 1.3 * t)
    cr = np.zeros_like(x)
    for _ in range(int(d * 40)):
        g = band(noise(0.004), 1500, 7000) * env_exp(int(0.004 * SR), 0.0002, 0.001)
        a = rng.integers(0, len(x) - len(g))
        cr[a:a + len(g)] += g * rng.uniform(0.2, 1)
    return norm(x + cr, 0.7)


def candle(d):
    x = band(noise(d), 60, 400) * 0.25
    cr = np.zeros_like(x)
    for _ in range(int(d * 3)):
        g = band(noise(0.004), 1500, 5000) * env_exp(int(0.004 * SR), 0.0002, 0.001)
        a = rng.integers(0, len(x) - len(g))
        cr[a:a + len(g)] += g * rng.uniform(0.1, 0.5)
    return norm(x + cr, 0.25)


def chirp(f0=3800, f1=5200, d=0.09):
    n = int(d * SR)
    f = np.linspace(f0, f1, n)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, np.pi, n)), 0.5)


def bell(f0=220, d=4.0, decay=1.6):
    parts = [0.5, 1.0, 1.19, 1.5, 2.0, 2.52, 3.0, 4.07]
    return metal([f0 * p for p in parts], d, decay, click=0.1)


def drip():
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f = 1400 + 1800 * t / t[-1]
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.0005, 0.02), 0.4)


def creak(d=0.4, f=180):
    n = int(d * SR)
    t = np.arange(n) / SR
    pulses = (np.sin(2 * np.pi * (f + 40 * np.sin(2 * np.pi * 3 * t)) * t) > 0.95).astype(np.float32)
    return norm(band(pulses + noise(d) * 0.05, 200, 3000) * env_ar(n, 0.05, 0.1), 0.5)


def hiss(d=1.0):
    return norm(band(noise(d), 3000, 12000) * env_ar(int(d * SR), 0.05, 0.4), 0.6)


def chime():
    return norm(metal([880, 1320, 1760, 2640], 2.5, 0.9, click=0.0) + metal([660, 990], 2.5, 1.1, click=0.0) * 0.6, 0.7)


def tinnitus(d=2.2, f=3700):
    n = int(d * SR)
    t = np.arange(n) / SR
    return norm(np.sin(2 * np.pi * f * t) * np.clip(t / 0.05, 0, 1) * np.exp(-t / 0.9), 0.3)


# ============================================================ partitura
def compose():
    # --- S01 sala (0–136): chuva abafada na janela, tique-taque, tom de sala
    bed(window_rain, 0, 136, 0.28)
    bed(room_tone, 0, 136, 0.5)
    for i, g in enumerate((29, 59, 89, 119)):
        place(tick(i % 2 == 0), fr(g), 0.35, 0.15)
    place(riser(0.45), fr(124), 0.55)                       # transição para a guerra
    # --- S02 guerra (137–325)
    bed(lambda d: rain(d, 1.0), 137, 318, 0.55)
    bed(rumble, 137, 318, 0.7)
    bed(lambda d: wind(d, 100, 1200, 0.4), 137, 318, 0.35)
    place(thud(0.6, 30, 200, 0.2), fr(137), 0.9)               # impacto do corte
    for k in range(30):                                       # artilharia distante
        place(explosion(0.6, 2.0) * 0.4, fr(137 + rng.uniform(0, 170)), 0.22, rng.uniform(-0.8, 0.8))
    for g, pan in ((164, -0.2), (180, 0.4), (196, 0.1), (211, -0.4)):
        place(gunshot(), fr(g), 0.85, pan)
    for k in range(18):
        place(gunshot(2.0) * 0.5, fr(140 + rng.uniform(0, 170)), 0.25, rng.uniform(-1, 1))   # tiros ao longe
    for runner in range(6):                                     # passos na lama (corrida)
        off = rng.uniform(0, 20)
        g = 137 + off
        while g < 243 or (runner > 0 and g < 318):
            place(step('lama'), fr(g), 0.35 if runner == 0 else 0.2, rng.uniform(-0.6, 0.6))
            g += 10 + rng.uniform(-1, 1)
    place(whoosh(0.6, up=False), fr(219), 0.3, 0.6)                          # granada girando no ar
    place(thud(0.3, 60, 600, 0.04), fr(238), 0.55, 0.2)                       # granada cai na lama
    place(metal([1800, 2900], 0.25, 0.03, 0.4), fr(238), 0.15, 0.2)
    place(explosion(1.4, 4.0), fr(243), 1.0, 0.1)                           # explosão principal
    place(debris(1.5, 60), fr(245), 0.55, 0.0)
    place(tinnitus(), fr(246), 0.6)
    place(thud(0.5, 40, 250, 0.1), fr(259), 0.8, -0.1)                       # corpo cai na cratera
    place(explosion(0.8, 2.5), fr(296), 0.55, 0.5)
    place(explosion(0.7, 2.5), fr(313), 0.45, -0.5)
    # --- S03 mesa (326–426)
    bed(room_tone, 326, 426, 0.5)
    bed(lambda d: wind(d, 150, 700, 0.15), 326, 426, 0.18)
    bed(candle, 326, 426, 0.4)
    place(metal([2400, 3900, 5300], 0.5, 0.08, 0.3), fr(334), 0.18, -0.2)      # colher na tigela
    place(metal([2400, 3900, 5300], 0.5, 0.08, 0.3), fr(343), 0.2, -0.2)
    place(creak(0.5, 150), fr(350), 0.3, -0.3)                                  # banco range ao se inclinar
    place(band(noise(0.25), 300, 3000) * env_ar(int(0.25 * SR), 0.01, 0.15), fr(359), 0.2, -0.2)   # pega o pão
    for i in range(6):                                                          # pão partindo (casca estala)
        place(band(noise(0.03), 1500, 7000) * env_exp(int(0.03 * SR), 0.0005, 0.008), fr(369) + i * 0.025, 0.35, -0.1)
    place(band(noise(0.35), 500, 4000) * env_ar(int(0.35 * SR), 0.02, 0.25), fr(369), 0.25, -0.1)
    place(creak(0.4, 200), fr(392), 0.2, 0.3)                                   # ela se inclina para pegar
    # --- S04 mina (432–537)
    bed(rumble, 432, 534, 0.45)
    bed(lambda d: wind(d, 60, 300, 0.1), 432, 534, 0.3)
    for k in range(7):
        place(drip(), fr(434 + rng.uniform(0, 95)), 0.35, rng.uniform(-0.8, 0.8))
    for g in (436, 449, 503, 516, 529):
        place(step('cascalho'), fr(g), 0.45, -0.1)
    for g in (462, 471, 481, 490):                                               # golpes da picareta
        place(metal([1100, 1730, 2650, 3900], 0.9, 0.12), fr(g), 0.8, 0.25)
        place(debris(0.7, 25), fr(g + 1), 0.5, 0.3)
    for g in (441, 513):
        place(chirp(4200, 5600, 0.07), fr(g), 0.18, -0.6); place(chirp(4600, 5200, 0.06), fr(g) + 0.1, 0.15, -0.6)
    # --- S05 protesto (538–745)
    bed(lambda d: crowd(d, True), 538, 745, 0.55)
    bed(lambda d: wind(d, 120, 800, 0.2), 538, 745, 0.15)
    place(whoosh(0.35), fr(534), 0.5)
    g = 538
    while g < 745:                                                              # marcha densa
        place(step('pedra'), fr(g), rng.uniform(0.08, 0.2), rng.uniform(-0.9, 0.9))
        g += rng.uniform(1.0, 2.6)
    place(whistle(0.8), fr(637), 0.55, 0.7)
    place(whistle(0.5), fr(648), 0.45, 0.8)
    place(crowd(2.8, False) * np.linspace(0, 1, int(2.8 * SR)) ** 0.5, fr(660), 0.6)   # tumulto cresce
    for k in range(26):                                                         # golpes de cassetete
        place(thud(0.25, 80, 900, 0.035), fr(665 + rng.uniform(0, 78)), 0.45, rng.uniform(0.0, 0.9))
    place(paper(3.0), fr(657), 0.35)
    place(thud(0.6, 35, 300, 0.12), fr(687), 0.8, 0.1)                           # manifestante cai
    place(thud(0.3, 200, 1500, 0.05), fr(692), 0.4, 0.0)                         # cartaz bate no chão
    # --- Montagem (746–904): um 'whoosh' de corte em cada clarão + ambiência de cada plano
    cuts = [746, 760, 773, 787, 800, 813, 826, 840, 853, 866, 879, 893, 905]
    for c in cuts[:-1]:
        place(whoosh(0.22, up=False), fr(c) - 0.04, 0.35)
    A, B, C, D, E, F, G, Hh, I, J, K, Ll = zip(cuts[:-1], [c - 1 for c in cuts[1:]])
    bed(rain, *A, 0.5); place(step('lama'), fr(752), 0.5)
    bed(fire, *B, 0.7); place(band(noise(0.25), 800, 5000) * env_ar(int(0.25 * SR), 0.03, 0.1), fr(761), 0.25, -0.2)
    place(debris(0.4, 14), fr(768), 0.4, 0.4)
    bed(lambda d: wind(d, 100, 600, 0.1), *C, 0.25); bed(candle, *C, 0.4)
    place(metal([2600, 4100], 0.4, 0.07, 0.2), fr(778), 0.15)
    bed(lambda d: wind(d, 200, 2500, 0.3), *D, 0.4)
    for g in (789, 794, 798):
        place(step('neve'), fr(g), 0.35, rng.uniform(-0.4, 0.4))
    bed(lambda d: wind(d, 100, 700, 0.1), *E, 0.25)
    for g in (801, 805, 808):
        place(chirp(rng.uniform(3500, 4500), rng.uniform(4800, 6000), 0.06), fr(g), 0.18, rng.uniform(-0.7, 0.7))
    place(thud(0.3, 60, 500, 0.05), fr(811), 0.6)
    bed(rain, *F, 0.45); place(explosion(0.5, 2.0) * 0.5, fr(814), 0.25)          # trovão distante
    bed(lambda d: wind(d, 300, 3000, 0.5), *G, 0.5); place(creak(0.5, 120), fr(830), 0.35, 0.3)
    bed(lambda d: band(noise(d), 3500, 6000) * (0.5 + 0.5 * np.sign(np.sin(np.arange(int(d * SR)) / SR * 2 * np.pi * 28))) * 0.08, *Hh, 1.0)   # grilos
    place(metal([1300, 2050, 3150, 4400], 1.0, 0.2), fr(846), 0.85, 0.2)
    place(band(noise(0.4), 4000, 12000) * env_exp(int(0.4 * SR), 0.001, 0.1), fr(846), 0.3, 0.3)
    bed(lambda d: rumble(d) * 0.5, *I, 0.4)
    for g in (856, 863):
        place(step('pedra'), fr(g), 0.4)
    bed(lambda d: hiss(d), *J, 0.35); place(metal([1650, 2480, 3300], 1.0, 0.25, 0.1), fr(868), 0.3, -0.5)
    bed(rain, *K, 0.4); place(bell(196, 3.0, 1.4), fr(880), 0.35, 0.4)
    bed(room_tone, *Ll, 0.5); bed(candle, *Ll, 0.4)
    place(tick(True), fr(896), 0.3); place(tick(False), fr(902), 0.3)
    place(riser(0.35), fr(894), 0.45)
    # --- S06 sala (905–1083)
    place(thud(0.6, 30, 180, 0.25) * 0.6 + whoosh(0.6, up=False)[:int(0.6 * SR)] * 0.4, fr(904), 0.6)
    bed(window_rain, 905, 1083, 0.28)
    bed(room_tone, 905, 1083, 0.5)
    for i, g in enumerate(range(934, 1080, 30)):
        place(tick(i % 2 == 0), fr(g), 0.35 * (1 - max(0, g - 1066) / 17), 0.15)
    place(creak(0.7, 140), fr(930), 0.3, -0.4)              # poltrona range quando o avô se inclina
    place(band(noise(0.5), 400, 4000) * env_ar(int(0.5 * SR), 0.1, 0.3), fr(960), 0.08, 0.0)   # tecido/mãos
    # --- S07 encerramento
    place(chime(), fr(1090), 0.45)


def finish(path):
    # fades globais iguais aos da imagem (pretos) — som acompanha
    import math
    sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
    from roteiro import black
    gain = np.ones(N, np.float32)
    for g in range(TOTAL):
        b = black(g)
        if b > 0 and g not in range(1066, 1084):
            a, z = t2s(fr(g)), t2s(fr(g + 1))
            gain[a:z] = 1 - 0.85 * b
    fo_a, fo_b = t2s(fr(1066)), t2s(fr(1084))
    gain[fo_a:fo_b] *= np.linspace(1, 0.05, fo_b - fo_a)
    # silêncio sob o encerramento, exceto o sino
    global L, R
    # reverb curta (sala) leve
    ir = (rng.standard_normal(int(0.6 * SR)) * np.exp(-np.arange(int(0.6 * SR)) / SR / 0.18)).astype(np.float32) * 0.02
    def conv(x):
        n = len(x) + len(ir)
        return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[:len(x)].astype(np.float32)
    L2 = (L + conv(L) * 0.6) * gain
    R2 = (R + conv(R) * 0.6) * gain
    # limitador suave
    pk = max(np.max(np.abs(L2)), np.max(np.abs(R2)))
    L2 = np.tanh(L2 / pk * 1.4) / np.tanh(1.4) * 0.89
    R2 = np.tanh(R2 / pk * 1.4) / np.tanh(1.4) * 0.89
    st = np.empty(N * 2, np.int16)
    st[0::2] = (L2 * 32767).astype(np.int16)
    st[1::2] = (R2 * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(st.tobytes())
    print('trilha salva', path, f'{N / SR:.2f}s')


if __name__ == '__main__':
    compose()
    finish(sys.argv[1] if len(sys.argv) > 1 else 'efeitos.wav')
