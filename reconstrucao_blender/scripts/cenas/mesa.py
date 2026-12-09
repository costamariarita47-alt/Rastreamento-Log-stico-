"""Cena 3: refeição à mesa (q. globais 326–431). Casal jovem frente a frente, vela, janela com neve.
Também fornece o cenário do plano M-L (homem sozinho à mesa)."""
import math
from core import Ctx, Painter, grad_mat, smooth, lerp, seq, rng, ellipse_points
from cenarios import Cam, vignette, window, flame, dust
from personagem import OUT, round_poly, darker
from elenco import ARTUR, HELENA, novo
import movimentos as mv

GROUND = -3.1


def build_kitchen(ctx, candle_x=-0.05):
    p = Painter(ctx, 'Cenarios')
    o = Painter(ctx, 'Objetos')
    il = Painter(ctx, 'Iluminacao')
    n = ctx.n
    r = rng(31)
    p.rect('escuro', -30, -30, 30, 30, '#0a0807', 95)
    m = grad_mat([(0, '#2a2622'), (0.4, '#4a4540'), (0.75, '#3a3632'), (1, '#1a1816')], 'LINEAR', 'Z', name=ctx.name('reboco'))
    p.plane('parede', -7, -3.2, 7, 5.2, m, 60)
    for i in range(12):   # manchas de reboco descascado
        x, z = r.uniform(-4.2, 4.2), r.uniform(-2.6, 4.0)
        p.ellipse('mancha', x, z, r.uniform(0.3, 0.9), r.uniform(0.15, 0.4), '#2e2a26', 59.8, alpha=0.4, n=16)
    for i in range(5):    # tijolos aparentes
        for j in range(3 - i % 2):
            x = -3.6 + j * 0.42 + (i % 2) * 0.21
            z = 2.6 + i * 0.2
            p.rect('tijolo', x, z, x + 0.38, z + 0.16, '#8a4a32', 59.6, 0.02, outline='#3a201a', ow=0.015)
    window(ctx, 1.85, 0.9, 3.25, 2.75, 59, 1, n, night='#1a2234', frame='#2a2420', weather='neve', seed=13)
    o.poly('casaco_pendurado', round_poly([(3.8, 0.7), (4.4, 0.7), (4.3, 2.4), (3.95, 2.4)], 0.12), '#4a2e28', (0, 0), 58, outline=OUT)
    o.rect('prateleira', -1.4, 2.2, 0.3, 2.3, '#3a2a1e', 58, 0.02, outline=OUT, ow=0.02)
    o.rect('pote', -1.2, 2.3, -0.9, 2.65, '#6a5a4a', 57.9, 0.04, outline=OUT, ow=0.02)
    o.ellipse('prato_parede', -0.3, 2.5, 0.2, 0.2, '#c9c0b0', 57.9, outline=OUT, ow=0.02)
    # fogão a lenha à esquerda
    o.rect('fogao', -4.9, -3.1, -3.7, -1.2, '#1c1a18', 40, 0.06, outline=OUT)
    o.rect('fogao_porta', -4.6, -2.6, -4.0, -1.9, '#2a1a10', 39.9, 0.04)
    o.rect('chamine', -4.45, -1.2, -4.15, 5.0, '#1c1a18', 40.1, outline=OUT, ow=0.03)
    il.glow('brasa', -4.3, -2.25, 1.4, '#ff7a30', 0.35, 39.8, falloff=1.6)
    # piso de tábuas em perspectiva
    p.rect('piso', -8, -7, 8, -3.1, '#2a2018', 50)
    for i in range(-14, 15):
        p.line('tabua', [(i * 0.35, -3.1), (i * 1.1, -7)], 0.025, '#1a130e', 49.9)
    p.line('rodape', [(-8, -3.1), (8, -3.1)], 0.08, '#1a130e', 49.8)
    # mesa
    o.rect('mesa_tampo', -1.45, -1.45, 1.4, -1.25, '#5a3a22', 15, 0.03, outline=OUT)
    for x in (-1.3, 1.25):
        o.rect('mesa_perna', x - 0.07, -3.2, x + 0.07, -1.45, '#3e2816', 15.2, outline=OUT, ow=0.025)
    o.rect('mesa_saia', -1.4, -1.65, 1.35, -1.45, '#4a301a', 15.1)
    # objetos sobre a mesa
    o.ellipse('tigela_a', -0.85, -1.18, 0.26, 0.09, '#cfc6b6', 14.9, outline=OUT, ow=0.02, n=20)
    o.ellipse('tigela_b', 0.8, -1.18, 0.26, 0.09, '#cfc6b6', 14.9, outline=OUT, ow=0.02, n=20)
    o.rect('caneca', 0.25, -1.25, 0.45, -0.95, '#6a7a8a', 14.9, 0.03, outline=OUT, ow=0.02)
    o.rect('pao', -0.55, -1.25, -0.25, -1.1, '#b88a4a', 14.9, 0.06, outline=OUT, ow=0.02)
    o.rect('vela', candle_x - 0.06, -1.25, candle_x + 0.06, -0.85, '#efe6cf', 14.8, 0.02, outline=OUT, ow=0.02)
    o.rect('castical', candle_x - 0.16, -1.27, candle_x + 0.16, -1.2, '#8a7a5a', 14.75, 0.02, outline=OUT, ow=0.02)
    flame(ctx, candle_x, -0.84, 1.3, 14.7, 1, n, seed=3, glow_r=2.6, glow_a=0.5)
    il.glow('luz_vela_ambiente', candle_x, -0.6, 6.0, '#ffb060', 0.2, 13.5, falloff=1.4)
    # banquinhos
    for x in (-2.6, 2.5):
        o.rect('banco', x - 0.55, -2.15, x + 0.55, -2.0, '#4a3220', 18, 0.03, outline=OUT, ow=0.025)
        for dx in (-0.45, 0.45):
            o.rect('banco_perna', x + dx - 0.05, -3.2, x + dx + 0.05, -2.1, '#3a2616', 18.1)
    dust(ctx, 1, n, -3, 3, -2, 3, n=25, depth=10, color='#ffd9a0', alpha=0.35, size=0.02, seed=4)


def mesa(sid, n):
    ctx = Ctx(sid, n, bg='#0a0807')
    cam = Cam(ctx)
    build_kitchen(ctx)
    art = novo(ctx, 'artur', ARTUR, x=-2.55, ground=GROUND, scale=1.05, depth=12)
    hel = novo(ctx, 'helena', HELENA, x=2.45, ground=GROUND, scale=1.0, depth=12, flip=True)
    o = Painter(ctx, 'Objetos')
    spoon = o.rect('colher', -0.03, -0.35, 0.03, 0.05, '#bdbdbd', -0.01, 0.02, outline=OUT, ow=0.015)
    art.hold('f', spoon, 0, 0, rot=0)
    sz = mv.seat_z(1.05)
    for f in range(1, n + 1):
        eat = 1 - smooth((f - 18) / 8)
        reach = smooth((f - 22) / 22)
        hand = smooth((f - 50) / 20)
        spoon_lift = (0.5 + 0.5 * math.sin(f / 4.0)) * eat
        P = mv.add(mv.sit(lean=lerp(10, 22, reach)), mv.breathe(f, 0.8))
        P.update(z=sz, th_f=86, th_b=82, sh_f=-84, sh_b=-82,
                 ua_f=lerp(lerp(25, 55, spoon_lift), 78, reach), fa_f=lerp(lerp(70, 120, spoon_lift), 14, reach),
                 ua_b=22, fa_b=70, head=lerp(14 - 10 * spoon_lift, 0, reach))
        art.pose(f, P)
        Q = mv.add(mv.sit(lean=lerp(14, 24, hand)), mv.breathe(f, 0.8, off=0.3))
        Q.update(z=sz, th_f=86, th_b=82, sh_f=-84, sh_b=-82,
                 ua_f=lerp(30, 74, hand) + 2 * math.sin(f / 7) * hand, fa_f=lerp(80, 18, hand), ua_b=20, fa_b=75,
                 head=lerp(18, 4, hand))
        hel.pose(f, Q)
        ctx.keys.vis(spoon, f, f < 30)
    art.expr([(1, 'cansado'), (25, 'preocupado'), (60, 'alegre'), (106, 'aliviado')])
    hel.expr([(1, 'triste'), (55, 'reflexivo'), (75, 'aliviado')])
    art.bake_expr(1, n, blink_seed=1); hel.bake_expr(1, n, blink_seed=2)
    cam.path(1, n, lambda f: (lerp(-0.15, 0.1, f / n), -0.7, lerp(13.4, 13.0, f / n)))
    vignette(ctx, cam, 0.95, top=0.3, bottom=0.28, side=0.35)
    return ctx
