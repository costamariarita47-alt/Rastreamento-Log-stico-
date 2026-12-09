"""Elementos de cenário e efeitos reutilizáveis: câmera, chuva, neve, brilhos, vinheta,
balões de fala, placas, fumaça e partículas simples (todas animadas por quadro)."""
import math
import bpy
from core import (Painter, flat, clip_mat, grad_mat, glow_mat, rr_points, ellipse_points, smooth, lerp, rng, H, W)
from personagem import OUT, round_poly, darker


class Cam:
    """Câmera ortográfica + um 'rig' que carrega os elementos presos à tela (vinheta, chuva frontal)."""

    def __init__(self, ctx):
        self.ctx = ctx
        p = Painter(ctx, 'Cameras')
        self.rig = p.empty('rig_tela', 0, 0, -60)
        self.p = p

    def key(self, f, x=0.0, z=0.0, zoom=H):
        k = self.ctx.keys
        k.loc(self.ctx.cam, f, x=x, z=z)
        k.set(self.ctx.cam.data, 'ortho_scale', -1, f, zoom)
        k.loc(self.rig, f, x=x, z=z)
        k.scale(self.rig, f, zoom / H)

    def path(self, f0, f1, fn):
        for f in range(f0, f1 + 1):
            x, z, zoom = fn(f)
            self.key(f, x, z, zoom)


POST_VIGNETTE = False   # True: a vinheta é aplicada na montagem (montar.py), muito mais rápido


def vignette(ctx, cam, strength=0.85, top=0.36, bottom=0.30, color='#000000', side=0.25):
    """Escurece topo/base (como no original) e laterais, preso à tela."""
    ctx.scene['vinheta'] = [strength, top, side]
    if POST_VIGNETTE:
        return
    p = Painter(ctx, 'Efeitos')
    hh, ww = H / 2, W / 2
    m1 = grad_mat([(0, color), (1, color)], 'LINEAR', 'Z', [(0, strength), (top, 0.0), (1, 0.0)], ctx.name('vinheta_base'))
    p.plane('vinheta_base', -ww - 1, -hh - 0.5, ww + 1, hh + 0.5, m1, 0.5, cam.rig)
    m2 = grad_mat([(0, color), (1, color)], 'LINEAR', 'Z', [(0, 0.0), (1 - top, 0.0), (1, strength)], ctx.name('vinheta_topo'))
    p.plane('vinheta_topo', -ww - 1, -hh - 0.5, ww + 1, hh + 0.5, m2, 0.4, cam.rig)
    m3 = grad_mat([(0, color), (1, color)], 'RADIAL', alpha_stops=[(0, 0), (0.6, 0.0), (1.0, side)], name=ctx.name('vinheta_rad'))
    p.plane('vinheta_rad', -ww - 0.2, -hh - 0.2, ww + 0.2, hh + 0.2, m3, 0.3, cam.rig)


def sky(ctx, stops, x0=-12, x1=12, z0=-8, z1=9, depth=80):
    p = Painter(ctx, 'Cenarios')
    m = grad_mat(stops, 'LINEAR', 'Z', name=ctx.name('ceu'))
    return p.plane('ceu', x0, z0, x1, z1, m, depth)


def fill(ctx, color, x0=-20, z0=-12, x1=20, z1=12, depth=90):
    return Painter(ctx, 'Cenarios').rect('fundo', x0, z0, x1, z1, color, depth)


def rain(ctx, f0, f1, x0, x1, z0, z1, n=140, depth=-5, color='#c9c2c0', alpha=0.35, speed=0.55,
         slant=0.12, length=0.45, width=0.018, seed=1, parent=None, clip=None):
    """Chuva em traços: malha com duas cópias empilhadas descendo em ciclo."""
    p = Painter(ctx, 'Efeitos')
    r = rng(seed)
    h = z1 - z0
    quads = []
    for tile in (0, 1):
        for _ in range(n):
            x = r.uniform(x0, x1)
            z = r.uniform(z0, z1) + tile * h
            L = length * r.uniform(0.6, 1.3)
            dx, dz = -slant * L, -L
            l = math.hypot(dx, dz)
            nx, nz = -dz / l * width / 2, dx / l * width / 2
            quads.append([(x + nx, z + nz), (x + dx + nx, z + dz + nz), (x + dx - nx, z + dz - nz), (x - nx, z - nz)])
    ob = p.multi('chuva', quads, color, (0, 0), depth, parent, alpha,
                 mat=clip_mat(color, alpha, clip, ctx.name('chuva_rec')) if clip else None)
    for f in range(f0, f1 + 1):
        off = (f * speed) % h
        ctx.keys.loc(ob, f, x=slant * off, z=-off)
    return ob


def snow(ctx, f0, f1, x0, x1, z0, z1, n=90, depth=-5, color='#f2f2f2', alpha=0.85, speed=0.035, size=0.04, seed=2, parent=None, clip=None):
    p = Painter(ctx, 'Efeitos')
    r = rng(seed)
    h = z1 - z0
    polys = []
    for tile in (0, 1):
        for _ in range(n):
            x, z = r.uniform(x0, x1), r.uniform(z0, z1) + tile * h
            s = size * r.uniform(0.5, 1.4)
            polys.append(ellipse_points(x, z, s, s, 8))
    ob = p.multi('neve', polys, color, (0, 0), depth, parent, alpha,
                 mat=clip_mat(color, alpha, clip, ctx.name('neve_rec')) if clip else None)
    for f in range(f0, f1 + 1):
        off = (f * speed) % h
        ctx.keys.loc(ob, f, x=0.15 * math.sin(f / 23.0), z=-off)
    return ob


def dust(ctx, f0, f1, x0, x1, z0, z1, n=40, depth=-4, color='#e8c890', alpha=0.5, size=0.025, seed=3, drift=(0.004, 0.006)):
    """Partículas de poeira flutuando (cada uma animada)."""
    p = Painter(ctx, 'Efeitos')
    r = rng(seed)
    obs = []
    for i in range(n):
        x, z = r.uniform(x0, x1), r.uniform(z0, z1)
        s = size * r.uniform(0.5, 1.5)
        ob = p.ellipse('poeira', x, z, s, s, color, depth, alpha=alpha * r.uniform(0.4, 1.0), n=8)
        ph = r.uniform(0, 6.28)
        vx, vz = r.uniform(-1, 1) * drift[0], r.uniform(-0.3, 1) * drift[1]
        for f in range(f0, f1 + 1, 2):
            ctx.keys.loc(ob, f, x=x + vx * f + 0.05 * math.sin(f / 17 + ph), z=z + vz * f + 0.05 * math.cos(f / 13 + ph))
        obs.append(ob)
    return obs


def smoke(ctx, f0, f1, x0, x1, z0, z1, n=10, depth=20, color='#6a5a50', alpha=0.22, rmin=0.8, rmax=2.2, seed=4, vx=0.01):
    p = Painter(ctx, 'Efeitos')
    r = rng(seed)
    for i in range(n):
        cx, cz = r.uniform(x0, x1), r.uniform(z0, z1)
        rad = r.uniform(rmin, rmax)
        m = glow_mat(color, alpha * r.uniform(0.6, 1.0), 1.4, ctx.name('fumaca'))
        ob = p.plane('fumaca', -rad, -rad * 0.6, rad, rad * 0.6, m, depth + r.uniform(-1, 1))
        ph = r.uniform(0, 6.28)
        sp = vx * r.uniform(0.5, 1.5)
        for f in range(f0, f1 + 1, 2):
            ctx.keys.loc(ob, f, x=cx + sp * f, z=cz + 0.003 * f + 0.1 * math.sin(f / 30 + ph))
            ctx.keys.scale(ob, f, 1 + 0.002 * f)


def flicker(ctx, ob, f0, f1, base=1.0, amp=0.12, speed=1.0, seed=5):
    """Oscila a escala de um brilho (vela, lampião, fogo)."""
    r = rng(seed)
    ph = r.uniform(0, 10)
    for f in range(f0, f1 + 1):
        v = base + amp * (0.6 * math.sin(f * 0.9 * speed + ph) + 0.4 * math.sin(f * 2.3 * speed + ph * 2))
        ctx.keys.scale(ob, f, v)


def flame(ctx, x, z, s=1.0, depth=0.0, f0=1, f1=100, seed=6, parent=None, glow=True, glow_r=1.4, glow_a=0.55):
    """Chama de vela/lampião: gota laranja + miolo amarelo + brilho radial."""
    p = Painter(ctx, 'Iluminacao')
    piv = p.empty('chama', x, z, depth, parent)
    p.poly('chama_ext', ellipse_points(0, 0.02 * s, 0.085 * s, 0.1 * s, 18, 180, 360) + [(0, 0.3 * s)], '#ffb347', (0, 0), 0, piv)
    p.ellipse('chama_int', 0, 0.04 * s, 0.04 * s, 0.07 * s, '#fff2c0', -0.001, piv, n=12)
    if glow:
        g = p.glow('halo', 0, 0.05 * s, glow_r, '#ffcf7a', glow_a, 0.01, piv, falloff=1.8)
        flicker(ctx, g, f0, f1, amp=0.08, seed=seed)
    for f in range(f0, f1 + 1):
        ctx.keys.scale(piv, f, 1 + 0.05 * math.sin(f * 1.7 + seed), 1 + 0.12 * math.sin(f * 2.9 + seed))
    return piv


def bubble(ctx, lines, x, z, tail_x, tail_z, f_in, f_out, size=0.26, depth=-75, width=None, pad=0.22):
    """Balão de fala (branco com contorno) com entrada em 'pop' e saída rápida."""
    p = Painter(ctx, 'Textos')
    root = p.empty('balao', x, z, depth)
    n = len(lines)
    lh = size * 1.18
    wmax = width or max(len(l) for l in lines) * size * 0.6 + pad * 2
    hgt = n * lh + pad * 1.6
    x0, x1, z0, z1 = -wmax / 2, wmax / 2, -hgt / 2, hgt / 2
    p.poly('balao_fundo', rr_points(x0, z0, x1, z1, 0.18), '#fbfaf7', (0, 0), 0, root, outline='#111111', ow=0.05)
    tx, tz = tail_x - x, tail_z - z
    tri = [(max(x0 + 0.2, min(x1 - 0.5, tx)) - 0.16, z0 + 0.02), (max(x0 + 0.2, min(x1 - 0.5, tx)) + 0.16, z0 + 0.02), (tx, tz)]
    p.poly('balao_cauda', tri, '#fbfaf7', (0, 0), 0.001, root, outline='#111111', ow=0.05)
    for i, ln in enumerate(lines):
        zz = (n - 1) / 2 * lh - i * lh - size * 0.05
        p.text('balao_txt', ln, size, '#141414', 0, zz, -0.01, root, weight='Bold')
    k = ctx.keys
    for f in range(max(1, f_in - 2), f_out + 6):
        if f < f_in:
            k.vis(root, f, False); [k.vis(c, f, False) for c in _desc(root)]
            continue
        if f > f_out:
            v = max(0.0, 1 - (f - f_out) / 4)
            s = 0.92 + 0.08 * v
            k.scale(root, f, s * v if v > 0 else 0.0)
            continue
        t = f - f_in
        s = 0.6 + 0.5 * smooth(t / 4) - 0.1 * smooth((t - 4) / 3) if t < 8 else 1.0
        k.scale(root, f, s)
        k.vis(root, f, True); [k.vis(c, f, True) for c in _desc(root)]
    return root


def _desc(ob):
    out = []
    for c in ob.children:
        out.append(c)
        out += _desc(c)
    return out


def sign(ctx, text_lines, w, h, x=0, z=0, depth=0, parent=None, board='#ece4d2', ink='#1e1a17', size=None,
         stick=0.0, stick_col='#5a4632', rot=0.0, weight='ExtraBold', col='Textos'):
    """Placa/cartaz com texto. Devolve o pivô (na base do cabo se stick>0)."""
    p = Painter(ctx, col)
    piv = p.empty('placa', x, z, depth, parent)
    piv.rotation_euler = (0, -math.radians(rot), 0)
    top = stick
    if stick > 0:
        p.rect('cabo', -0.045, 0, 0.045, stick + h * 0.5, stick_col, 0.01, 0.02, piv, outline=OUT, ow=0.02)
    p.poly('placa_tabua', rr_points(-w / 2, top, w / 2, top + h, 0.05), board, (0, 0), 0, piv, outline=OUT, ow=0.04)
    n = len(text_lines)
    sz = size or min(h / (n * 1.25), (w - 0.16) / (max(len(t) for t in text_lines) * 0.62))
    for i, t in enumerate(text_lines):
        zz = top + h / 2 + ((n - 1) / 2 - i) * sz * 1.18 - sz * 0.05
        p.text('placa_txt', t, sz, ink, 0, zz, -0.01, piv, weight=weight)
    return piv


def window(ctx, x0, z0, x1, z1, depth, f0, f1, night='#101a2c', frame='#3a2418', weather='chuva', seed=7, bars=True, moon=False):
    """Janela com céu noturno e chuva ou neve visível através do vidro."""
    p = Painter(ctx, 'Cenarios')
    p.rect('janela_moldura', x0 - 0.14, z0 - 0.14, x1 + 0.14, z1 + 0.14, frame, depth + 0.02, 0.03, outline=OUT)
    m = grad_mat([(0, night), (1, darker(night, -0.0))], 'LINEAR', 'Z', name=ctx.name('vidro'))
    p.rect('janela_vidro', x0, z0, x1, z1, night, depth + 0.01)
    # estrelas/luzes distantes
    r = rng(seed)
    for _ in range(int((x1 - x0) * (z1 - z0) * 4)):
        xx, zz = r.uniform(x0 + 0.05, x1 - 0.05), r.uniform(z0 + 0.05, z1 - 0.05)
        p.ellipse('estrela', xx, zz, 0.018, 0.018, '#d8e0ff', depth + 0.005, alpha=r.uniform(0.3, 0.9), n=6)
    if weather == 'chuva':
        rain(ctx, f0, f1, x0, x1, z0, z1, n=int((x1 - x0) * (z1 - z0) * 9), depth=depth + 0.004, color='#9fb0d0', alpha=0.45,
             speed=0.09, slant=0.15, length=0.22, width=0.012, seed=seed, clip=(x0, z0, x1, z1))
    elif weather == 'neve':
        snow(ctx, f0, f1, x0, x1, z0, z1, n=int((x1 - x0) * (z1 - z0) * 6), depth=depth + 0.004, speed=0.012, size=0.025, seed=seed, clip=(x0, z0, x1, z1))
        p.poly('neve_peitoril', [(x0, z0), (x1, z0), (x1, z0 + 0.12), (x0 + (x1 - x0) * 0.6, z0 + 0.2), (x0, z0 + 0.1)], '#e8ecf0', (0, 0), depth + 0.003)
    # máscara: cobre o que excede a janela com a moldura (chuva/neve fora do vidro)
    if bars:
        cx = (x0 + x1) / 2
        p.rect('janela_trave_v', cx - 0.05, z0, cx + 0.05, z1, frame, depth + 0.001, 0, outline=OUT, ow=0.02)
        cz = (z0 + z1) / 2
        p.rect('janela_trave_h', x0, cz - 0.05, x1, cz + 0.05, frame, depth + 0.001, 0, outline=OUT, ow=0.02)
    return (x0, z0, x1, z1)


def mask_frame(ctx, x0, z0, x1, z1, depth, color, big=30):
    """Quatro retângulos em volta de uma abertura (para 'recortar' chuva/neve em janelas)."""
    p = Painter(ctx, 'Cenarios')
    p.rect('mascara', x0 - big, z1, x1 + big, z1 + big, color, depth)
    p.rect('mascara', x0 - big, z0 - big, x1 + big, z0, color, depth)
    p.rect('mascara', x0 - big, z0, x0, z1, color, depth)
    p.rect('mascara', x1, z0, x1 + big, z1, color, depth)


def flash(ctx, cam, frames, color='#fff6e0'):
    """Clarão de tela (explosões). frames = {quadro: alfa}."""
    p = Painter(ctx, 'Efeitos')
    m = flat(color, 0.0, unique=True)
    ob = p.rect('clarao', -W, -H, W, H, color, -1.0, 0, cam.rig, mat=m)
    fs = sorted(frames)
    allf = range(1, ctx.n + 1)
    for f in allf:
        a = frames.get(f, 0.0)
        ctx.keys.alpha(m, f, a)
        ctx.keys.vis(ob, f, a > 0.001)
    return ob


def birds(ctx, f0, f1, x, z, n=4, depth=40, seed=8, vx=0.01, color='#2a1a14', size=0.12):
    p = Painter(ctx, 'Objetos')
    r = rng(seed)
    for i in range(n):
        bx, bz = x + r.uniform(-1.2, 1.2), z + r.uniform(-0.4, 0.4)
        b = p.empty('ave', bx, bz, depth)
        wl = p.line('asa', [(-size, 0.04), (0, 0)], 0.03, color, 0, b)
        wr = p.line('asa', [(0, 0), (size, 0.04)], 0.03, color, 0, b)
        ph = r.uniform(0, 6)
        for f in range(f0, f1 + 1):
            ctx.keys.loc(b, f, x=bx + vx * f, z=bz + 0.03 * math.sin(f / 8 + ph))
            ctx.keys.scale(b, f, 1.0, 1.0 + 0.9 * math.sin(f * 0.8 + ph))
