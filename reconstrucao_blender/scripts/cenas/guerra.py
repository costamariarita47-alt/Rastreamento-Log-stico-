"""Cena 2: campo de batalha (q. globais 137–325).
Parte 1 (locais 1–106): pelotão corre para a direita, câmera acompanha (parallax).
Parte 2 (locais 107–189): explosão derruba o soldado principal na cratera; ele fica ferido
em primeiro plano enquanto outros correm ao fundo."""
import math
from core import Ctx, Painter, grad_mat, glow_mat, flat, smooth, lerp, seq, rng, ellipse_points, rr_points
from cenarios import Cam, vignette, rain, smoke, flash, dust
from personagem import OUT, round_poly, darker
from elenco import SOLDADO_ARTUR, soldado, novo
import movimentos as mv

V = 0.085          # velocidade da corrida (unidades/quadro)
T_EXP = 107        # quadro local da explosão
GROUND = -2.6


def _rifle(ctx, parent=None):
    p = Painter(ctx, 'Objetos')
    piv = p.empty('fuzil', 0, 0, -0.02, parent)
    p.poly('fuzil_coronha', round_poly([(-0.95, -0.06), (-0.2, -0.05), (-0.2, 0.06), (-0.9, 0.14)], 0.04), '#5a3a22', (0, 0), 0, piv, outline=OUT, ow=0.025)
    p.rect('fuzil_cano', -0.25, -0.025, 1.05, 0.035, '#2a2a2a', -0.001, 0, piv, outline=OUT, ow=0.02)
    p.rect('fuzil_baioneta', 1.0, -0.01, 1.4, 0.02, '#9a9a9a', -0.001, 0, piv)
    return piv


class Layer:
    """Camada com parallax: x = base + cam_x * fator."""

    def __init__(self, ctx, name, factor, depth):
        self.p = Painter(ctx, 'Cenarios')
        self.e = self.p.empty(name, 0, 0, depth)
        self.factor = factor


def guerra(sid, n):
    ctx = Ctx(sid, n, bg='#140c09')
    cam = Cam(ctx)
    k = ctx.keys
    p = Painter(ctx, 'Cenarios')
    o = Painter(ctx, 'Objetos')
    ef = Painter(ctx, 'Efeitos')
    il = Painter(ctx, 'Iluminacao')
    r = rng(21)

    def cam_x(f):
        return V * min(f, T_EXP) + 0.02 * max(0, f - T_EXP)

    def cam_state(f):
        shake = 0.06 * math.exp(-max(0, f - T_EXP) / 6) * math.sin(f * 2.7) if f >= T_EXP else 0.012 * math.sin(f * 1.3)
        u = smooth((f - 128) / 30)
        return (cam_x(f) + lerp(0, 0.6, u) + shake, lerp(0.0, -1.1, u) + shake * 0.6, lerp(15.5, 17.2, u))
    cam.path(1, n, cam_state)

    layers = {}
    for name, fac, dep in (('ceu', 0.97, 85), ('longe', 0.8, 70), ('meio', 0.5, 50), ('chao', 0.0, 30), ('frente', -0.35, -8)):
        L = Layer(ctx, name, fac, dep)
        layers[name] = L
        for f in range(1, n + 1):
            k.loc(L.e, f, x=cam_x(f) * fac)
    sky = layers['ceu'].p
    m = grad_mat([(0, '#2a140c'), (0.38, '#5a2c16'), (0.46, '#3a1c12'), (0.7, '#1c100c'), (1, '#0e0908')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    sky.plane('ceu', -14, -9, 14, 10, m, 0, layers['ceu'].e)
    il.glow('horizonte', 0, 0.2, 12, '#ff7a30', 0.35, 84, falloff=1.2, rz=1.6)
    smoke(ctx, 1, n, -6, 20, 0.5, 5.5, n=14, depth=78, color='#3a2a24', alpha=0.5, rmin=2, rmax=4.5, seed=3, vx=0.02)
    # sinalizador (luz branca) descendo devagar
    fl = il.empty('sinalizador', 0, 0, 75)
    il.ellipse('flare_nucleo', 0, 0, 0.09, 0.09, '#ffffff', 0, fl, n=12)
    il.glow('flare_halo', 0, 0, 1.2, '#f4f0ff', 0.8, 0.01, fl, falloff=2.4)
    il.glow('flare_luz', 0, 0, 4.5, '#cfd6ff', 0.15, 0.02, fl, falloff=1.4)
    for f in range(1, n + 1):
        k.loc(fl, f, x=cam_x(f) * 0.9 + 2.2, z=5.0 - 0.01 * f)
    # horizonte: silhuetas de árvores secas e arame (camada longe)
    lp = layers['longe'].p
    for i in range(28):
        x = -6 + i * 1.1 + r.uniform(-0.4, 0.4)
        h = r.uniform(0.8, 2.6)
        lp.rect('arvore_longe', x - 0.05, -0.1, x + 0.05, h, '#1d120d', 0, 0, layers['longe'].e)
        for j in range(r.randint(1, 3)):
            zz = r.uniform(0.4, h)
            lp.line('galho', [(x, zz), (x + r.uniform(-0.5, 0.5), zz + r.uniform(0.2, 0.6))], 0.04, '#1d120d', 0, layers['longe'].e)
    lp.rect('terra_longe', -10, -1.2, 40, 0.0, '#24150e', 0.1, 0, layers['longe'].e)
    for i in range(40):
        x = -6 + i * 0.7
        lp.line('arame', [(x, -0.05), (x + 0.35, 0.25), (x + 0.7, -0.05)], 0.02, '#3a2a20', -0.01, layers['longe'].e)
    # soldados ao fundo (silhuetas pequenas correndo)
    bg = []
    for i in range(7):
        s = soldado(100 + i)
        s.update(top='#2a2018', sleeve='#2a2018', pants='#231a14', hat_color='#2a2018')
        c = novo(ctx, f'sold_fundo{i}', s, x=-4 + i * 2.6 + r.uniform(-0.5, 0.5), ground=-0.6, scale=0.32, depth=65)
        bg.append((c, r.uniform(0, 1), r.uniform(0.7, 1.1)))
    # camada meio: árvores maiores, destroços
    mp = layers['meio'].p
    for i in range(14):
        x = -6 + i * 2.2 + r.uniform(-0.6, 0.6)
        h = r.uniform(2.2, 4.5)
        mp.poly('tronco_seco', [(x - 0.12, -1.6), (x + 0.12, -1.6), (x + 0.04, h), (x - 0.04, h)], '#160e0a', (0, 0), 0, layers['meio'].e)
        for j in range(r.randint(1, 3)):
            zz = r.uniform(0.6, h - 0.3)
            mp.line('galho', [(x, zz), (x + r.uniform(-0.9, 0.9), zz + r.uniform(0.3, 0.9))], 0.06, '#160e0a', 0, layers['meio'].e)
    # chão (estático no mundo)
    cp = layers['chao'].p
    m2 = grad_mat([(0, '#0e0806'), (0.6, '#24160f'), (1, '#3a2418')], 'LINEAR', 'Z', name=ctx.name('lama'))
    cp.plane('lama', -10, -12, 40, -0.9, m2, 0, layers['chao'].e)
    for i in range(30):
        x = -6 + i * 1.3 + r.uniform(-0.5, 0.5)
        z = r.uniform(-4.2, -1.4)
        cp.ellipse('poca', x, z, r.uniform(0.4, 1.0), r.uniform(0.04, 0.1), '#6a4a3a', -0.01, layers['chao'].e, alpha=0.35, n=18)
    for i in range(18):
        x = -6 + i * 2.1 + r.uniform(-0.6, 0.6)
        cp.poly('torrao', [(x - 0.3, -2.7), (x + 0.4, -2.7), (x + 0.2, -2.45), (x - 0.15, -2.5)], '#1a100b', (0, 0), -0.02, layers['chao'].e)
    # cratera onde o soldado cai (perto de x da explosão)
    xc = V * T_EXP + 0.6
    cp.poly('cratera', ellipse_points(xc + 0.8, -3.3, 3.2, 1.05, 40, 180, 360) + [(xc + 4.0, -3.3)], '#120a07', (0, 0), -0.05, layers['chao'].e)
    cp.line('cratera_borda', ellipse_points(xc + 0.8, -3.3, 3.25, 0.25, 30, 0, 180), 0.12, '#4a2e1f', -0.06, layers['chao'].e)
    # primeiro plano: estojos e destroços passando (parallax negativo)
    fp = layers['frente'].p
    for i in range(16):
        x = -4 + i * 1.7 + r.uniform(-0.5, 0.5)
        z = r.uniform(-6.2, -4.6)
        fp.rect('estojo', x - 0.18, z - 0.07, x + 0.18, z + 0.07, '#3a2a1c', 0, 0.06, layers['frente'].e, outline=OUT, ow=0.02)
        layers['frente'].e  # noqa
    for i in range(10):
        x = -4 + i * 2.6 + r.uniform(-0.5, 0.5)
        fp.poly('destroco', [(x - 0.7, -7.5), (x + 0.6, -7.5), (x + 0.3, -5.6), (x - 0.4, -5.9)], '#0f0907', (0, 0), 0.01, layers['frente'].e)

    # ----------------------------------------------------- pelotão
    squad = []
    specs = [(-3.0, 0.82, 8, 2), (-1.6, 0.95, 4, 3), (1.6, 0.9, 6, 4), (2.9, 1.0, 2, 5), (-4.3, 0.75, 12, 6)]
    for i, (dx, sc, dep, sd) in enumerate(specs):
        c = novo(ctx, f'soldado{i}', soldado(sd), x=dx, ground=GROUND + (1 - sc) * 1.6, scale=sc, depth=dep)
        rf = _rifle(ctx); c.hold('f', rf, 0, 0, rot=-35)
        squad.append((c, dx, r.uniform(0, 1), r.uniform(0.95, 1.08)))
    art = novo(ctx, 'artur_soldado', SOLDADO_ARTUR, x=0.0, ground=GROUND, scale=0.95, depth=0)
    rifle_a = _rifle(ctx)
    art.hold('f', rifle_a, 0, 0, rot=-35)
    # granada de cabo lançada do lado inimigo: arco girando e cai no ponto da explosão
    gr = o.empty('granada', 0, 0, -2)
    gr.scale = (1.6, 1, 1.6)
    o.rect('granada_cabo', -0.045, -0.55, 0.045, 0.0, '#b8844e', 0, 0.02, gr, outline=OUT, ow=0.02)
    o.rect('granada_cabeca', -0.13, 0.0, 0.13, 0.3, '#6a7052', -0.001, 0.04, gr, outline=OUT, ow=0.025)
    o.rect('granada_aro', -0.135, 0.0, 0.135, 0.05, '#25281e', -0.002, 0, gr)
    o.line('granada_cordao', [(0, -0.55), (0.06, -0.66), (0.02, -0.74)], 0.02, '#d8c8a0', 0.001, gr)
    xe_ = V * T_EXP + 1.4
    T0, T_LAND = T_EXP - 24, T_EXP - 5
    for f in range(1, n + 1):
        if f < T0 or f >= T_EXP:
            k.vis(gr, f, False)
            continue
        k.vis(gr, f, True)
        if f <= T_LAND:
            u = (f - T0) / (T_LAND - T0)
            x0 = cam_x(T0) + 5.0
            k.loc(gr, f, x=lerp(x0, xe_, u), z=lerp(3.4, -1.95, u) + 3.6 * u * (1 - u))
            k.rot(gr, f, 540 * u)                  # gira de ponta a ponta
        else:                                     # quica de leve e rola até parar
            t = f - T_LAND
            k.loc(gr, f, x=xe_ - 0.05 * t, z=-1.95 + 0.12 * math.sin(min(t, 3) / 3 * math.pi))
            k.rot(gr, f, 540 + 70 + 6 * t)

    # clarões de disparo (globais 164 e 196 -> locais 28 e 60) e explosão
    muzzle = []
    for (fl_, who) in ((28, 1), (60, 2), (44, 3), (75, 0)):
        c = squad[who][0]
        g = c.arms['f'][2]
        mz = il.glow('disparo', 1.45, 0.0, 0.9, '#ffe9a0', 0.95, -0.05, g, falloff=1.8)
        for f in range(1, n + 1):
            k.vis(mz, f, fl_ <= f <= fl_ + 2)
    fr = {}
    for f in range(1, n + 1):
        a = 0.0
        for (f0, amp, dec) in ((28, 0.012, 3), (60, 0.012, 3), (T_EXP, 0.07, 7), (160, 0.02, 6), (177, 0.015, 6)):
            if f >= f0:
                a = max(a, amp * math.exp(-(f - f0) / dec))
        fr[f] = a
    flash(ctx, cam, fr, '#ffe2b0')
    # explosão: bola de fogo + fumaça + terra voando
    xe = V * T_EXP + 1.4
    ex = il.empty('explosao', xe, -1.6, -1)
    fb = il.glow('bola_fogo', 0, 0, 3.0, '#ffb04a', 1.0, 0, ex, falloff=1.3)
    core_ = il.glow('nucleo', 0, 0, 1.4, '#fff4d0', 1.0, -0.01, ex, falloff=1.6)
    for f in range(1, n + 1):
        t = f - T_EXP
        if t < 0 or t > 26:
            k.vis(fb, f, False); k.vis(core_, f, False)
        else:
            k.vis(fb, f, True); k.vis(core_, f, t < 10)
            k.scale(fb, f, 0.4 + 1.2 * smooth(t / 6) - 0.9 * smooth((t - 8) / 18))
            k.scale(core_, f, 0.5 + 0.8 * smooth(t / 4))
    for i in range(26):
        ang = math.radians(r.uniform(20, 160))
        sp = r.uniform(0.12, 0.32)
        cl = ef.poly('terra', [(-0.1, -0.08), (0.12, -0.06), (0.08, 0.1), (-0.06, 0.09)], '#1e120c', (0, 0), r.choice([-3, -1.5, 2]))
        for f in range(1, n + 1):
            t = f - T_EXP
            if t < 0 or t > 34:
                k.vis(cl, f, False)
                continue
            k.vis(cl, f, True)
            k.loc(cl, f, x=xe + math.cos(ang) * sp * t, z=-1.6 + math.sin(ang) * sp * t - 0.012 * t * t)
            k.rot(cl, f, t * 20)
    smoke(ctx, T_EXP, n, xe - 1.5, xe + 2.5, -1.5, 2.5, n=7, depth=-0.5, color='#2a201c', alpha=0.28, rmin=1.0, rmax=2.4, seed=33, vx=0.006)

    # ----------------------------------------------------- animação
    for f in range(1, n + 1):
        for (c, dx, ph, spd) in squad:
            x = dx + V * spd * f
            if f > T_EXP:      # depois da explosão os companheiros seguem em frente
                x += 0.02 * (f - T_EXP)
            P = mv.run(ph + V * spd * f / (mv.STRIDE_RUN * c.scale), 0.95)
            P.update(ua_f=30 + 12 * math.sin(6.28 * (ph + f / 18)), fa_f=70, ua_b=48, fa_b=92)
            P['ax'] = x
            c.pose(f, P)
        for (c, ph, spd) in bg:
            P = mv.run(ph + f * 0.045 * spd, 0.9)
            P['x'] = f * 0.05 * spd
            c.pose(f, P)
        # Artur: corre; na explosão é lançado, cai na cratera e fica deitado ferido
        xa = V * f
        if f < T_EXP:
            P = mv.run(V * f / (mv.STRIDE_RUN * art.scale) + 0.3, 1.0)
            P.update(ua_f=30 + 10 * math.sin(f / 3), fa_f=70, ua_b=48, fa_b=92, ax=xa)
            art.pose(f, P)
        else:
            t = f - T_EXP
            u = smooth(t / 22)
            land = smooth((t - 10) / 18)
            x = V * T_EXP + 0.9 * u + 0.6 * land
            hit = dict(th_f=30, th_b=-20, sh_f=-60, sh_b=-40, ua_f=120, fa_f=30, ua_b=-60, fa_b=20, lean=-20, head=-25)
            lying = dict(th_f=10, th_b=-6, sh_f=-28, sh_b=-12, ua_f=150, fa_f=20, ua_b=-20, fa_b=40, lean=0, head=-10)
            P = mv.mix(mv.mix(mv.run(0.3), hit, smooth(t / 6)), lying, land)
            breath = 0.6 * math.sin(f / 9) * land
            P['head'] += -8 * land + 3 * math.sin(f / 23) * land
            P['ua_b'] += breath * 2
            P['ax'] = x
            P['z'] = lerp(0.0, 0.9, smooth(t / 5)) * (1 - land) - land * 1.15
            P['tilt'] = lerp(0, -92, u)
            art.pose(f, P)
    art.expr([(1, 'preocupado'), (60, 'bravo'), (T_EXP, 'surpreso'), (T_EXP + 12, 'dor'), (150, 'cansado'), (189, 'dor')])
    art.bake_expr(1, n, blink_seed=4)
    for (c, *_r) in squad:
        c.expr([(1, r.choice(['preocupado', 'bravo', 'surpreso']))])
        c.bake_expr(1, n)
    for (c, *_r) in bg:
        c.expr([(1, 'neutro')]); c.bake_expr(1, n, blinks=False)
    # ferimento: mancha escura aparece no peito após a queda
    wound = o.ellipse('ferida', 0.12, 0.9, 0.16, 0.13, '#7a1010', -0.006, art.torso, alpha=0.9, n=16)
    for f in range(1, n + 1):
        k.vis(wound, f, f > T_EXP + 14)
    # capacete do Artur cai ao lado
    # (desenho de capacete de verdade: cúpula, aba e jugular; o da cabeça some quando ele é lançado)
    hh = o.empty('capacete_artur', 0, 0, -1.2)
    o.poly('capacete_cupula', ellipse_points(0, 0.02, 0.4, 0.3, 24, 0, 180), '#55583a', (0, 0), 0, hh, outline=OUT, ow=0.03)
    o.rect('capacete_aba', -0.56, -0.04, 0.56, 0.06, '#3e4128', -0.001, 0.04, hh, outline=OUT, ow=0.025)
    o.line('capacete_jugular', [(0.3, 0.0), (0.12, -0.28), (-0.2, -0.22)], 0.025, '#3a3324', 0.001, hh)
    import bpy
    for ob in list(art.head.children_recursive):
        if any(t in ob.name for t in ('_capacete', '_jugular')):
            for f in range(1, n + 1):
                k.vis(ob, f, f < T_EXP + 3)
    for f in range(1, n + 1):
        t = f - T_EXP
        if t < 3:
            k.vis(hh, f, False)
        else:
            k.vis(hh, f, True)
            u = smooth((t - 3) / 20)
            k.loc(hh, f, x=V * T_EXP + 0.5 + 2.6 * u, z=0.8 + 1.2 * math.sin(math.pi * min(1, (t - 3) / 20)) - 3.5 * u)
            k.rot(hh, f, -u * 200)
    # chuva e fumaça frontais
    rain(ctx, 1, n, -6, 6, -9, 9, n=190, depth=-2, color='#d8c8c0', alpha=0.28, speed=0.75, slant=0.18, length=0.55, seed=5, parent=cam.rig)
    smoke(ctx, 1, n, -3, 18, -3, 1, n=8, depth=-3, color='#4a3a32', alpha=0.18, rmin=1.5, rmax=3.0, seed=9, vx=0.03)
    dust(ctx, 1, n, -5, 20, -5, 4, n=40, depth=-4, color='#1a120e', alpha=0.8, size=0.05, seed=8, drift=(0.02, -0.01))
    vignette(ctx, cam, 0.95, top=0.32, bottom=0.26, side=0.4)
    return ctx
