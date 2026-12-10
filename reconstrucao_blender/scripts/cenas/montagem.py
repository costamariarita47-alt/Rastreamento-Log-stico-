"""Montagem de passagens temporais (q. globais 746–904): 12 planos curtos, cada um com cenário,
iluminação, personagens e ação próprios. O clarão de corte entre eles é aplicado na montagem final."""
import math
from core import Ctx, Painter, grad_mat, smooth, lerp, seq, rng, ellipse_points, rr_points
from cenarios import Cam, vignette, rain, snow, sign, flame, dust, smoke, birds, flicker, window
from personagem import OUT, round_poly, darker
from elenco import ARTUR, HELENA, civil, novo
import movimentos as mv
from cenas.mina import pickaxe
from cenas.mesa import build_kitchen


def _base(sid, n, bg, zoom=15.5, cx=0.0, cz=0.0, drift=0.25):
    ctx = Ctx(sid, n, bg=bg)
    cam = Cam(ctx)
    cam.path(1, n, lambda f: (cx + drift * f / n, cz, zoom - 0.25 * f / n))
    return ctx, cam, Painter(ctx, 'Cenarios'), Painter(ctx, 'Objetos'), Painter(ctx, 'Iluminacao')


def _walker(c, n, v, amp=0.8, heavy=0.0, extra=None, ph=0.0, lean=4):
    for f in range(1, n + 1):
        P = mv.walk(ph + v * f / (mv.STRIDE_WALK * c.scale * 0.7), amp, 0.8 * (1 - heavy), lean=lean, heavy=heavy)
        if extra:
            P.update(extra(f))
        P['x'] = v * f
        c.pose(f, P)


def _ground(p, color, z=-2.6, depth=50, top=None):
    m = grad_mat([(0, darker(color, 0.5)), (1, top or color)], 'LINEAR', 'Z', name=p.ctx.name('chao'))
    p.plane('chao', -20, -12, 20, z, m, depth)


# ------------------------------------------------------------------ A
def m_saco(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#0d0b0d', drift=0.3)
    m = grad_mat([(0, '#141216'), (1, '#060508')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 80)
    for x in (-3.2, 2.4, 3.8):
        il.glow('poste_longe', x, 1.6, 0.9, '#ffd8a0', 0.7, 70, falloff=2)
    o.rect('muro', -12, -2.6, 2.0, 0.6, '#1a1618', 60)
    o.rect('carroca', 2.6, -2.6, 5.6, -1.2, '#1c1818', 55, 0.05)
    _ground(p, '#211c1c', -2.6)
    for i, x in enumerate((-3.6, 3.2)):
        c = novo(ctx, f'passante{i}', civil(70 + i), x=x, ground=-1.0, scale=0.55, depth=45)
        c.p.ctx  # noqa
        tint = '#2a2324'
        _walker(c, n, 0.02, 0.6, ph=i * 0.4)
        c.expr([(1, 'neutro')]); c.bake_expr(1, n, blinks=False)
    w = novo(ctx, 'carregador', civil(77, woman=False), x=-0.9, ground=-3.4, scale=1.05, depth=10)
    sack = o.poly('saco', round_poly([(-0.65, -0.35), (0.75, -0.45), (0.85, 0.45), (-0.6, 0.55)], 0.3), '#9a8462', (0, 0), 0.02, w.torso, outline=OUT, ow=0.04)
    sack.location = (-0.45, 0.05, 1.7)
    sack.scale = (1.35, 1, 1.25)
    sack.rotation_euler = (0, math.radians(-12), 0)
    o.line('saco_amarra', [(-0.55, 0.45), (-0.8, 0.7)], 0.05, '#5a4a32', -0.001, sack)
    _walker(w, n, 0.035, 0.7, heavy=1.0, extra=lambda f: dict(ua_f=150, fa_f=70, ua_b=140, fa_b=80, lean=22, head=-10), lean=20)
    w.expr([(1, 'cansado')]); w.bake_expr(1, n, blinks=False)
    rain(ctx, 1, n, -6, 6, -9, 9, n=160, depth=-3, color='#b8b4c0', alpha=0.3, speed=0.7, slant=0.1, seed=11, parent=cam.rig)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ B
def m_fornalha(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#1a0c08', drift=-0.2)
    m = grad_mat([(0, '#2a120a'), (0.5, '#5a2414'), (1, '#1a0a06')], 'LINEAR', 'X', name=ctx.name('parede'))
    p.plane('parede', -8, -3, 8, 6, m, 70)
    o.rect('fornalha', 1.6, -3.0, 5.5, 3.6, '#2a1a14', 60, 0.08, outline=OUT, ow=0.06)
    pts = [(2.6, -1.2), (3.9, -1.2)] + ellipse_points(3.25, 0.4, 0.65, 0.65, 16, 0, 180)
    o.poly('boca', pts, '#ffd27a', (0, 0), 59.9, outline=OUT, ow=0.08)
    o.poly('boca_miolo', [(2.8, -1.05), (3.7, -1.05)] + ellipse_points(3.25, 0.35, 0.45, 0.5, 14, 0, 180), '#fff2c8', (0, 0), 59.8)
    g = il.glow('fogo', 3.25, -0.2, 5.5, '#ff8a30', 0.55, 59.0, falloff=1.4)
    flicker(ctx, g, 1, n, amp=0.08, speed=2.0)
    _ground(p, '#2a160e', -3.0)
    w = novo(ctx, 'foguista', civil(80, woman=False), x=-1.2, ground=-3.4, scale=1.1, depth=10, top='#6a5a4a', coat=False)
    shovel = o.empty('pa', 0, 0, -0.03)
    o.rect('pa_cabo', -0.04, -0.2, 0.04, 1.7, '#6a4a2a', 0, 0.02, shovel, outline=OUT, ow=0.02)
    o.poly('pa_lamina', [(-0.22, 1.6), (0.22, 1.6), (0.18, 2.1), (-0.18, 2.1)], '#4a4a50', (0, 0), -0.001, shovel, outline=OUT, ow=0.02)
    coal = o.poly('pa_carvao', ellipse_points(0, 2.0, 0.2, 0.1, 8), '#121010', (0, 0), -0.002, shovel)
    w.hold('f', shovel, 0, 0, rot=180)
    for f in range(1, n + 1):
        u = smooth(f / 9)
        P = dict(th_f=lerp(8, 30, u), th_b=lerp(-14, -24, u), sh_f=-10, sh_b=-8, lean=lerp(-4, 26, u), head=lerp(-6, 10, u),
                 ua_f=lerp(10, 80, u), fa_f=lerp(60, 4, u), ua_b=lerp(0, 70, u), fa_b=lerp(70, 12, u), x=0.25 * u)
        w.pose(f, P)
        ctx.keys.rot(shovel, f, 180 + lerp(-40, 10, u))
        ctx.keys.vis(coal, f, f < 8)
    # carvão voando para a boca
    r = rng(5)
    for i in range(7):
        c = o.poly('carvao_voa', ellipse_points(0, 0, 0.09, 0.07, 6), '#100c0a', (0, 0), 5)
        for f in range(1, n + 1):
            t = f - 7 - r.uniform(0, 2)
            on = t >= 0
            ctx.keys.vis(c, f, on)
            if on:
                ctx.keys.loc(c, f, x=1.0 + 0.3 * t + r.uniform(-0.2, 0.2), z=0.4 + 0.12 * t - 0.02 * t * t + r.uniform(-0.2, 0.2))
    w.expr([(1, 'cansado'), (8, 'bravo')]); w.bake_expr(1, n, blinks=False)
    dust(ctx, 1, n, -3, 4, -2, 3, n=30, depth=0, color='#ffb060', alpha=0.6, size=0.03, seed=3, drift=(0.01, 0.02))
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ C
def m_cama(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#0c0d0c', drift=0.15)
    m = grad_mat([(0, '#1c1e1a'), (0.6, '#3a3a32'), (1, '#141512')], 'LINEAR', 'Z', name=ctx.name('parede'))
    p.plane('parede', -8, -3, 8, 6, m, 70)
    window(ctx, 1.4, 0.6, 2.9, 2.6, 69, 1, n, night='#18202e', frame='#2a2a24', weather='neve', seed=5)
    o.rect('prateleira', -1.2, 1.7, 0.3, 1.8, '#2a2418', 68, outline=OUT, ow=0.02)
    o.ellipse('pote', -0.6, 1.95, 0.15, 0.15, '#6a6a5a', 67.9, outline=OUT, ow=0.02)
    _ground(p, '#2a2620', -2.6)
    for i in range(-12, 13):
        p.line('tabua', [(i * 0.4, -2.6), (i * 1.3, -8)], 0.02, '#14120e', 49.9)
    # cama
    o.rect('cama_cabeceira', -3.9, -2.6, -3.7, -0.2, '#3a2a1c', 30, outline=OUT, ow=0.03)
    o.rect('cama_colchao', -3.8, -1.7, 3.4, -1.2, '#d8d2c4', 29, 0.08, outline=OUT, ow=0.03)
    o.rect('cama_estrado', -3.8, -2.0, 3.4, -1.7, '#3a2a1c', 29.1, outline=OUT, ow=0.03)
    for x in (-3.6, 3.2):
        o.rect('cama_pe', x - 0.08, -2.6, x + 0.08, -1.9, '#2a1e14', 29.2)
    o.ellipse('travesseiro', -3.1, -0.95, 0.55, 0.28, '#e8e4da', 28, outline=OUT, ow=0.03)
    sick = novo(ctx, 'doente', civil(90, woman=True), x=-1.55, ground=-2.6, scale=0.85, depth=27)
    for f in range(1, n + 1):
        P = dict(tilt=-90, z=0.08 + 0.02 * math.sin(f / 5), th_f=0, th_b=0, sh_f=0, sh_b=0, ua_f=170, fa_f=0, ua_b=175, fa_b=0, lean=0, head=-8)
        P['x'] = 0
        sick.pose(f, P)
    sick.expr([(1, 'fechado')]); sick.bake_expr(1, n, blinks=False)
    o.poly('cobertor', round_poly([(-2.5, -1.35), (3.35, -1.35), (3.35, -0.45), (-2.0, -0.2), (-2.6, -0.5)], 0.25), '#5a6a5a', (0, 0), 26, outline=OUT, ow=0.04)
    o.rect('criado', -5.2, -2.6, -4.2, -1.2, '#2a2014', 31, outline=OUT, ow=0.03)
    o.rect('vela', -4.8, -1.2, -4.68, -0.85, '#efe6cf', 30.9, outline=OUT, ow=0.02)
    flame(ctx, -4.74, -0.84, 1.1, 30.8, 1, n, seed=2, glow_r=2.4, glow_a=0.5)
    k = novo(ctx, 'acompanhante', ARTUR, x=1.2, ground=-2.6, scale=0.95, depth=8, flip=True)
    bowl = o.ellipse('tigela', 0, 0, 0.22, 0.1, '#cfc6b6', -0.02, outline=OUT, ow=0.02)
    k.hold('f', bowl, 0, 0.05)
    for f in range(1, n + 1):
        P = mv.kneel(lean=28)
        P.update(ua_f=50 + 3 * math.sin(f / 4), fa_f=70, ua_b=40, fa_b=80, head=28 + 3 * math.sin(f / 6))
        k.pose(f, P)
    k.expr([(1, 'triste')]); k.bake_expr(1, n, blinks=False)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ D
def m_sopa(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#141214', drift=0.2)
    m = grad_mat([(0, '#2a2628'), (1, '#121014')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 80)
    o.rect('predio', -12, -2.4, 12, 4.0, '#3a3236', 70)
    o.rect('porta', 2.4, -2.4, 3.6, 0.6, '#ffe2a0', 69, 0.04, outline=OUT, ow=0.08)
    il.glow('luz_porta', 3.0, -0.8, 3.2, '#ffd890', 0.45, 68.5, falloff=1.5)
    sign(ctx, ['SOPA COMUNITÁRIA'], 4.2, 0.6, 1.0, 1.35, 68, board='#2a2022', ink='#f2ece0', col='Textos')
    _ground(p, '#b8b8c0', -2.4, top='#d8dae0')
    snow(ctx, 1, n, -6, 6, -9, 9, n=120, depth=-3, speed=0.05, size=0.045, seed=3, parent=cam.rig)
    r = rng(14)
    for i in range(5):
        c = novo(ctx, f'fila{i}', civil(200 + i), x=-3.6 + i * 1.25, ground=-2.6, scale=0.95 + r.uniform(-0.06, 0.06), depth=10 - i * 0.2)
        def ex(f, i=i):
            step = 0.5 + 0.5 * math.sin(f / 3.0 + i)
            return dict(ua_f=40, fa_f=110, ua_b=38, fa_b=115, lean=10, head=12)   # braços cruzados de frio
        _walker(c, n, 0.018, 0.45, extra=ex, ph=i * 0.21, lean=10)
        c.expr([(1, r.choice(['cansado', 'triste', 'preocupado']))]); c.bake_expr(1, n, blinks=False)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ E
def m_campo(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#2a1008', drift=0.15)
    m = grad_mat([(0, '#2a0e06'), (0.35, '#c85a1c'), (0.5, '#e8843a'), (0.7, '#6a2a14'), (1, '#1a0a06')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 80)
    il.ellipse('sol', 1.2, 0.0, 0.9, 0.9, '#ffd08a', 75, n=40)
    il.glow('sol_halo', 1.2, 0.0, 4.0, '#ffb060', 0.5, 74.5, falloff=1.4)
    pts = [(-12, -0.3)] + [(-12 + i * 1.2, -0.3 + 0.35 * math.sin(i * 1.7) + 0.2 * math.sin(i * 0.6)) for i in range(21)] + [(12, -0.3), (12, -2), (-12, -2)]
    p.poly('montanhas', pts, '#3a160c', (0, 0), 70)
    o.rect('arvore_tronco', -2.6, -0.2, -2.5, 1.0, '#1a0a06', 69)
    o.ellipse('arvore_copa', -2.55, 1.3, 0.45, 0.42, '#1a0a06', 68.9)
    birds(ctx, 1, n, -2.0, 3.0, n=4, depth=67, vx=0.02, color='#1a0a06')
    _ground(p, '#3a1a0e', -0.4, top='#5a2a14')
    for i in range(12):
        p.line('sulco', [(-8, -1.0 - i * 0.45), (8, -1.0 - i * 0.45)], 0.03, '#2a120a', 49.9, alpha=0.7)
    w = novo(ctx, 'lavrador', civil(300, woman=False), x=-0.2, ground=-3.4, scale=1.1, depth=10, top='#d2c6a8', coat=False)
    hoe = o.empty('enxada', 0, 0, -0.03)
    o.rect('enxada_cabo', -0.04, -0.2, 0.04, 2.0, '#6a4a2a', 0, 0.02, hoe, outline=OUT, ow=0.02)
    o.poly('enxada_ferro', [(0.0, 1.95), (0.45, 1.75), (0.45, 1.55), (0.0, 1.85)], '#3a3a3a', (0, 0), -0.001, hoe, outline=OUT, ow=0.02)
    w.hold('f', hoe, 0, 0, rot=180)
    for f in range(1, n + 1):
        u = 0.5 - 0.5 * math.cos(f / n * 2 * math.pi)        # levanta e golpeia
        P = dict(th_f=20, th_b=-16, sh_f=-14, sh_b=-6, lean=lerp(30, 6, u), head=lerp(20, -4, u),
                 ua_f=lerp(60, 160, u), fa_f=lerp(10, 40, u), ua_b=lerp(50, 150, u), fa_b=lerp(14, 44, u))
        w.pose(f, P)
        ctx.keys.rot(hoe, f, 180 + lerp(30, -10, u))
    w.expr([(1, 'cansado')]); w.bake_expr(1, n, blinks=False)
    vignette(ctx, cam, 0.9, 0.3, 0.3, side=0.3)
    return ctx


# ------------------------------------------------------------------ F
def m_despejo(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#141212', drift=0.2)
    m = grad_mat([(0, '#2a2624'), (1, '#1a1716')], 'LINEAR', 'Z', name=ctx.name('parede'))
    p.plane('parede', -12, -3, 12, 8, m, 80)
    for i in range(40):
        p.line('tabua_parede', [(-12, -2.6 + i * 0.3), (12, -2.6 + i * 0.3)], 0.02, '#141110', 79.9, alpha=0.6)
    # porta tapada com tábuas em X e aviso
    o.rect('porta', -3.6, -2.6, -1.6, 1.4, '#3a2a20', 60, 0.03, outline=OUT, ow=0.06)
    o.line('tabua_x1', [(-3.7, -1.9), (-1.5, 1.0)], 0.22, '#7a6248', 59.9)
    o.line('tabua_x2', [(-3.7, 1.0), (-1.5, -1.9)], 0.22, '#6e563e', 59.8)
    sign(ctx, ['DESPEJADOS'], 1.5, 0.48, -2.6, -0.65, 59.5, board='#e8e0cc', ink='#7a1a14', col='Textos')
    o.rect('janela_escura', 1.6, -0.2, 2.8, 1.4, '#0e0c0c', 60, outline=OUT, ow=0.06)
    _ground(p, '#24201e', -2.6)
    o.rect('bau', -1.0, -2.6, 0.9, -1.95, '#5a3a22', 20, 0.06, outline=OUT, ow=0.04)
    o.rect('bau_tampa', -1.05, -2.0, 0.95, -1.8, '#4a2e1a', 19.9, 0.04, outline=OUT, ow=0.03)
    o.rect('caixa', -3.9, -2.6, -2.9, -1.9, '#6a4a2a', 21, 0.03, outline=OUT, ow=0.03)
    o.rect('lixeira', 3.0, -2.6, 3.6, -1.6, '#4a4a48', 21, 0.05, outline=OUT, ow=0.03)
    o.ellipse('balde', 2.4, -2.3, 0.3, 0.3, '#5a5a58', 21.1, outline=OUT, ow=0.03)
    man = novo(ctx, 'despejado', ARTUR, x=-0.05, ground=-2.6, scale=1.0, depth=12)
    wife = novo(ctx, 'esposa', HELENA, x=0.85, ground=-2.6, scale=0.96, depth=10, flip=True)
    kid = novo(ctx, 'filho', civil(400, woman=False), x=2.0, ground=-2.6, scale=0.55, depth=11, flip=True, hat=None)
    for f in range(1, n + 1):
        P = mv.sit(lean=30, head=30)
        P.update(z=mv.seat_z(0.92), th_f=84, th_b=78, sh_f=-86, sh_b=-80, ua_f=60, fa_f=110, ua_b=55, fa_b=115)
        man.pose(f, P)
        Q = dict(th_f=40, th_b=-10, sh_f=-70, sh_b=-40, lean=35, head=20 + 2 * math.sin(f / 5), ua_f=95, fa_f=70, ua_b=80, fa_b=80, z=-0.35)
        wife.pose(f, Q)
        kid.pose(f, mv.add(mv.stand(), dict(ua_f=20, fa_f=60, head=8)))
    man.expr([(1, 'triste')]); wife.expr([(1, 'triste')]); kid.expr([(1, 'preocupado')])
    for c in (man, wife, kid):
        c.bake_expr(1, n, blinks=False)
    rain(ctx, 1, n, -6, 6, -9, 9, n=140, depth=-3, color='#b8b4c0', alpha=0.25, speed=0.7, slant=0.08, seed=13, parent=cam.rig)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ G
def m_viga(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#2a1e1a', drift=0.3)
    m = grad_mat([(0, '#3a2a28'), (0.45, '#c89a7a'), (0.6, '#e8c2a0'), (1, '#4a3430')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -9, 12, 9, m, 85)
    il.glow('sol', 1.0, 0.2, 5.0, '#fff0d0', 0.55, 84, falloff=1.3)
    r = rng(17)
    for i in range(24):    # cidade lá embaixo
        x = -8 + i * 0.7
        h = r.uniform(-6, -3.2)
        p.rect('predio', x, -9, x + r.uniform(0.4, 0.7), h, '#5a4642', 80)
        for j in range(4):
            p.rect('janela_p', x + 0.1, h - 0.4 - j * 0.6, x + 0.25, h - 0.25 - j * 0.6, '#e8c890', 79.9, alpha=0.5)
    steel = '#8a2e22'
    for x in (-4.3, 1.7, 4.2):
        o.rect('coluna', x - 0.16, -9, x + 0.16, 9, steel, 40, outline=OUT, ow=0.04)
    for z in (2.5, 5.2):
        o.rect('viga_alta', -9, z - 0.13, 9, z + 0.13, steel, 41, outline=OUT, ow=0.04)
    o.line('diagonal', [(-4.3, 2.5), (1.7, 5.2)], 0.12, darker(steel, 0.2), 41.5)
    o.rect('viga', -9, -2.75, 9, -2.35, steel, 8, outline=OUT, ow=0.05)
    for i in range(30):
        o.ellipse('rebite', -8.5 + i * 0.6, -2.55, 0.04, 0.04, '#5a1a14', 7.9, n=8)
    o.rect('viga_base', -9, -3.4, 9, -2.75, darker(steel, 0.35), 8.1)
    w = novo(ctx, 'operario', civil(600, woman=False), x=-1.4, ground=-2.35, scale=0.95, depth=6, top='#3a3a40', coat=False, hat='boina', hat_color='#2a2a2a')
    bucket = o.empty('balde', 0, 0, -0.04)
    o.line('alca', ellipse_points(0, -0.15, 0.2, 0.2, 10, 0, 180), 0.03, '#2a2a2a', 0, bucket)
    o.poly('balde_corpo', [(-0.2, -0.15), (0.2, -0.15), (0.16, -0.6), (-0.16, -0.6)], '#7a7a7a', (0, 0), 0.001, bucket, outline=OUT, ow=0.02)
    w.hold('t', bucket, 0, 0)
    _walker(w, n, 0.03, 0.6, extra=lambda f: dict(ua_b=-6, fa_b=4, ua_f=-30 + 25 * math.sin(f / 4), fa_f=20), lean=2)
    for f in range(1, n + 1):
        ctx.keys.rot(bucket, f, 0)
    w.expr([(1, 'preocupado')]); w.bake_expr(1, n, blinks=False)
    vignette(ctx, cam, 0.85, 0.28, 0.28, side=0.3)
    return ctx


# ------------------------------------------------------------------ H
def m_trilhos(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#0c0c10', drift=0.15)
    m = grad_mat([(0, '#1a1a22'), (1, '#06060a')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 85)
    r = rng(19)
    for i in range(60):
        p.ellipse('estrela', r.uniform(-6, 6), r.uniform(0, 7), 0.02, 0.02, '#e8e8ff', 84, alpha=r.uniform(0.3, 0.9), n=6)
    pts = [(-12, -1.2)] + [(-12 + i * 1.5, -0.6 + 0.6 * abs(math.sin(i * 1.3))) for i in range(17)] + [(12, -1.2), (12, -3), (-12, -3)]
    p.poly('montanhas', pts, '#16161c', (0, 0), 80)
    _ground(p, '#221e1c', -1.2)
    for i in range(30):
        x = -8 + i * 0.6
        p.poly('dormente', [(x - 0.2, -2.9), (x + 0.2, -2.9), (x + 0.15, -2.4), (x - 0.15, -2.4)], '#3a2a1e', (0, 0), 40)
    p.rect('trilho_a', -12, -2.55, 12, -2.45, '#8a8a8a', 39.9)
    p.rect('trilho_b', -12, -2.85, 12, -2.75, '#9a9a9a', 39.8)
    lant = novo(ctx, 'lanterneiro', civil(700, woman=False), x=-2.6, ground=-1.9, scale=0.7, depth=45)
    lamp = o.empty('lampiao', 0, 0, -0.03)
    o.rect('lampiao_corpo', -0.12, -0.35, 0.12, 0.0, '#2a2420', 0, 0.03, lamp, outline=OUT, ow=0.02)
    lant.hold('f', lamp, 0, 0)
    flame(ctx, 0, -0.25, 1.0, -0.005, 1, n, seed=4, parent=lamp, glow_r=2.2, glow_a=0.6)
    for f in range(1, n + 1):
        lant.pose(f, mv.add(mv.stand(), dict(ua_f=40, fa_f=50, head=6)))
        ctx.keys.rot(lamp, f, -90 + 0 * f)
    lant.expr([(1, 'cansado')]); lant.bake_expr(1, n, blinks=False)
    w = novo(ctx, 'ferroviario', civil(710, woman=False), x=0.6, ground=-2.9, scale=1.05, depth=10, top='#4a3a2e')
    ham = o.empty('marreta', 0, 0, -0.03)
    o.rect('marreta_cabo', -0.04, -0.2, 0.04, 1.6, '#6a4a2a', 0, 0.02, ham, outline=OUT, ow=0.02)
    o.rect('marreta_cabeca', -0.25, 1.5, 0.25, 1.82, '#4a4a50', -0.001, 0.04, ham, outline=OUT, ow=0.02)
    w.hold('f', ham, 0, 0, rot=180)
    for f in range(1, n + 1):
        u = smooth(f / 7) - smooth((f - 9) / 4) * 0.0
        P = dict(th_f=24, th_b=-20, sh_f=-16, sh_b=-8, lean=lerp(-6, 34, u), head=lerp(-14, 14, u),
                 ua_f=lerp(170, 60, u), fa_f=lerp(30, 4, u), ua_b=lerp(160, 55, u), fa_b=lerp(36, 6, u))
        w.pose(f, P)
        ctx.keys.rot(ham, f, 180 + lerp(-10, 20, u))
    w.expr([(1, 'bravo')]); w.bake_expr(1, n, blinks=False)
    # faíscas no impacto
    for i in range(14):
        s = o.line('faisca', [(0, 0), (0.18, 0)], 0.03, '#ffd060', 2)
        a = r.uniform(20, 160)
        sp = r.uniform(0.08, 0.2)
        for f in range(1, n + 1):
            t = f - 7
            on = 0 <= t <= 6
            ctx.keys.vis(s, f, on)
            if on:
                ctx.keys.loc(s, f, x=2.3 + math.cos(math.radians(a)) * sp * t, z=-2.5 + math.sin(math.radians(a)) * sp * t - 0.01 * t * t)
                ctx.keys.rot(s, f, a)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ I
def m_semtrabalho(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#141010', drift=0.2)
    m = grad_mat([(0, '#1a1414'), (1, '#0c0a0a')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 85)
    o.rect('muro', -12, -2.4, 12, 2.8, '#5a3228', 70)
    for x in (-3.2, -0.4, 2.0):
        o.rect('chamine', x, 2.8, x + 0.4, 4.4, '#3a2420', 70.5)
    r = rng(23)
    for i in range(60):
        x, z = r.uniform(-8, 8), r.uniform(-2.3, 2.6)
        p.rect('tijolo', x, z, x + 0.34, z + 0.13, darker('#5a3228', r.uniform(-0.1, 0.25)), 69.9, alpha=0.6)
    o.rect('portao', 2.3, -2.4, 4.2, 1.2, '#140e0c', 69, outline=OUT, ow=0.08)
    for i in range(7):
        o.rect('grade', 2.4 + i * 0.27, -2.4, 2.46 + i * 0.27, 1.2, '#2a2220', 68.9)
    il.glow('lampada', 1.4, 1.6, 2.0, '#ffd08a', 0.5, 68.5)
    sign(ctx, ['SEM TRABALHO'], 2.6, 0.7, -2.4, 1.05, 68, board='#e4dccb', ink='#1e1a17', col='Textos')
    _ground(p, '#2a2220', -2.4)
    art = novo(ctx, 'artur', ARTUR, x=-0.9, ground=-2.8, scale=1.05, depth=10, hat=None)
    cap = o.poly('boina_na_mao', ellipse_points(0, 0, 0.35, 0.16, 16, 0, 180) + [(0.45, 0.0), (-0.35, 0.0)], '#3d3f44', (0, 0), -0.03, outline=OUT, ow=0.03)
    art.hold('f', cap, 0, 0)
    _walker(art, n, 0.028, 0.6, extra=lambda f: dict(ua_f=30, fa_f=60, head=22, lean=10), lean=10)
    art.expr([(1, 'triste')]); art.bake_expr(1, n, blinks=False)
    for i, (x, fl) in enumerate(((-3.6, False), (3.4, True))):
        c = novo(ctx, f'desempregado{i}', civil(800 + i), x=x, ground=-2.4, scale=0.85, depth=30, flip=fl)
        for f in range(1, n + 1):
            c.pose(f, mv.add(mv.stand(), dict(ua_f=30, fa_f=110, ua_b=20, fa_b=110, head=10)))
        c.expr([(1, 'cansado')]); c.bake_expr(1, n, blinks=False)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ J
def m_estacao(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#0e0c0a', drift=0.1)
    m = grad_mat([(0, '#141210'), (1, '#060504')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 85)
    il.glow('lampada', 0.5, 4.0, 2.6, '#ffd08a', 0.5, 84)
    o.rect('vagao', -12, -1.8, 12, 2.6, '#3a4a38', 70, outline=OUT, ow=0.06)
    o.rect('vagao_teto', -12, 2.6, 12, 3.0, '#2a3428', 69.9)
    o.rect('vagao_friso', -12, -1.2, 12, -1.0, '#2a3428', 69.8)
    for i in range(-5, 6):
        x = i * 1.6
        o.rect('janela_trem', x - 0.55, 0.0, x + 0.55, 1.8, '#f2c878', 69.7, 0.05, outline='#1a2018', ow=0.08)
        il.glow('luz_janela', x, 0.9, 1.2, '#ffd890', 0.25, 69.6)
    _ground(p, '#2a2622', -2.4)
    p.rect('plataforma_borda', -12, -2.55, 12, -2.4, '#4a4440', 49.5)
    o.rect('mala', -2.6, -3.2, -1.4, -2.5, '#8a6a42', 12, 0.05, outline=OUT, ow=0.04)
    o.line('mala_alca', [(-2.2, -2.5), (-2.2, -2.35), (-1.8, -2.35), (-1.8, -2.5)], 0.04, '#3a2a1a', 11.9)
    a = novo(ctx, 'artur', ARTUR, x=-0.35, ground=-3.2, scale=1.05, depth=10)
    h = novo(ctx, 'helena', HELENA, x=0.45, ground=-3.2, scale=0.98, depth=11, flip=True)
    for f in range(1, n + 1):
        u = smooth(f / 8)
        P = mv.add(mv.stand(lean=lerp(4, 10, u)), dict(ua_f=lerp(40, 85, u), fa_f=lerp(40, 95, u), ua_b=lerp(30, 80, u), fa_b=lerp(40, 100, u), head=lerp(0, 14, u)))
        a.pose(f, P)
        Q = mv.add(mv.stand(lean=lerp(4, 12, u)), dict(ua_f=lerp(50, 100, u), fa_f=lerp(40, 90, u), ua_b=lerp(40, 95, u), fa_b=lerp(40, 95, u), head=lerp(0, 16, u), z=0.08 * u))
        h.pose(f, Q)
    a.expr([(1, 'alegre'), (8, 'aliviado')]); h.expr([(1, 'surpreso'), (7, 'aliviado')])
    a.bake_expr(1, n, blinks=False); h.bake_expr(1, n, blinks=False)
    smoke(ctx, 1, n, -6, 6, 2.5, 5, n=6, depth=60, color='#6a6460', alpha=0.25, seed=7)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ K
def m_tumulo(sid, n):
    ctx, cam, p, o, il = _base(sid, n, '#0e0d0e', drift=0.1)
    m = grad_mat([(0, '#2a2628'), (1, '#0c0a0c')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, -3, 12, 9, m, 85)
    pts = [(-12, -1.0), (-4, -0.4), (0, 0.1), (5, -0.5), (12, -0.8), (12, -3), (-12, -3)]
    p.poly('colina', round_poly(pts, 1.0), '#1a1618', (0, 0), 80)
    o.rect('igreja', 1.8, 0.0, 3.0, 1.6, '#141214', 79)
    o.poly('igreja_telhado', [(1.7, 1.6), (3.1, 1.6), (2.4, 2.3)], '#141214', (0, 0), 79)
    o.rect('torre', 2.25, 2.0, 2.55, 3.1, '#141214', 79)
    o.line('torre_cruz', [(2.4, 3.1), (2.4, 3.6)], 0.06, '#141214', 79)
    o.line('torre_cruz2', [(2.25, 3.42), (2.55, 3.42)], 0.06, '#141214', 79)
    tree = [(-3.6, -1.2), (-3.4, 2.4)]
    o.line('arvore', tree, 0.2, '#0c0a0a', 60)
    for (a, b) in (((-3.45, 1.2), (-4.6, 2.8)), ((-3.42, 1.8), (-2.3, 3.4)), ((-3.4, 2.4), (-3.1, 3.8)), ((-4.0, 2.2), (-4.8, 2.4))):
        o.line('galho', [a, b], 0.1, '#0c0a0a', 60)
    _ground(p, '#24201e', -1.6)
    o.rect('cruz_v', 2.0, -2.9, 2.2, -0.4, '#6a4e34', 20, outline=OUT, ow=0.03)
    o.rect('cruz_h', 1.55, -1.1, 2.65, -0.9, '#6a4e34', 20, outline=OUT, ow=0.03)
    o.poly('cova', ellipse_points(1.4, -2.9, 1.8, 0.25, 20, 0, 180), '#1a1412', (0, 0), 21)
    for i in range(5):
        o.ellipse('flor', 0.6 + i * 0.25, -2.75, 0.08, 0.08, '#e8e0d8', 19, outline=OUT, ow=0.015, n=10)
    o.rect('vela', 2.7, -2.9, 2.8, -2.6, '#efe6cf', 19, outline=OUT, ow=0.02)
    flame(ctx, 2.75, -2.59, 1.0, 18.9, 1, n, seed=8, glow_r=1.8, glow_a=0.55)
    c = novo(ctx, 'enlutado', ARTUR, x=-0.9, ground=-3.0, scale=1.0, depth=10)
    for f in range(1, n + 1):
        P = mv.kneel(lean=24)
        P.update(ua_f=60, fa_f=110, ua_b=30, fa_b=90, head=30 + 2 * math.sin(f / 4))
        c.pose(f, P)
    c.expr([(1, 'triste')]); c.bake_expr(1, n, blinks=False)
    rain(ctx, 1, n, -6, 6, -9, 9, n=140, depth=-3, color='#b8b4c0', alpha=0.25, speed=0.7, slant=0.08, seed=17, parent=cam.rig)
    vignette(ctx, cam, 0.95, 0.32, 0.3)
    return ctx


# ------------------------------------------------------------------ L
def m_sozinho(sid, n):
    ctx = Ctx(sid, n, bg='#0a0807')
    cam = Cam(ctx)
    build_kitchen(ctx, candle_x=0.5)
    art = novo(ctx, 'artur', ARTUR, x=-2.5, ground=-3.1, scale=1.05, depth=12)
    for f in range(1, n + 1):
        P = mv.sit(lean=26, head=22 + 2 * math.sin(f / 6))
        P.update(z=mv.seat_z(0.85), ua_f=72, fa_f=40, ua_b=50, fa_b=130, th_f=86, th_b=80, sh_f=-86, sh_b=-80)
        art.pose(f, P)
    art.expr([(1, 'reflexivo')]); art.bake_expr(1, n, blinks=False)
    cam.path(1, n, lambda f: (0.3 + 0.01 * f, -0.7, 13.0))
    vignette(ctx, cam, 0.95, 0.3, 0.28, side=0.4)
    return ctx
