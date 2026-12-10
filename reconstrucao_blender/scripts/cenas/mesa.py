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
    ctx.pao_mesa = o.poly('pao', round_poly([(-0.62, -1.25), (-0.18, -1.25), (-0.22, -1.08), (-0.4, -1.03), (-0.58, -1.08)], 0.05), '#b88a4a', (0, 0), 14.9, outline=OUT, ow=0.02)
    o.rect('vela', candle_x - 0.06, -1.25, candle_x + 0.06, -0.85, '#efe6cf', 14.8, 0.02, outline=OUT, ow=0.02)
    o.rect('castical', candle_x - 0.16, -1.27, candle_x + 0.16, -1.2, '#8a7a5a', 14.75, 0.02, outline=OUT, ow=0.02)
    flame(ctx, candle_x, -0.84, 1.3, 14.7, 1, n, seed=3, glow_r=2.6, glow_a=0.5)
    il.glow('luz_vela_ambiente', candle_x, -0.6, 6.0, '#ffb060', 0.2, 13.5, falloff=1.4)
    # banquinhos
    for x in (-2.6, 2.5):
        o.rect('banco', x - 0.55, -2.5, x + 0.55, -2.35, '#4a3220', 18, 0.03, outline=OUT, ow=0.025)
        for dx in (-0.45, 0.45):
            o.rect('banco_perna', x + dx - 0.05, -3.2, x + dx + 0.05, -2.45, '#3a2616', 18.1)
    dust(ctx, 1, n, -3, 3, -2, 3, n=25, depth=10, color='#ffd9a0', alpha=0.35, size=0.02, seed=4)


def seqt(keys, f):
    """seq() para tuplas de valores."""
    return tuple(seq([(k, v[i]) for k, v in keys], f) for i in range(len(keys[0][1])))


def _meio_pao(o, nome, lado):
    """Metade de um pão: casca arredondada e miolo claro na face partida (lado=+1 face à direita)."""
    piv = o.empty(nome, 0, 0, -0.02)
    piv.scale = (1.35, 1, 1.35)
    sx = lado
    casca = [(-0.2 * sx, -0.09), (0.0, -0.11), (0.02 * sx, -0.06), (-0.01 * sx, 0.0), (0.03 * sx, 0.05), (0.0, 0.1), (-0.18 * sx, 0.09), (-0.24 * sx, 0.0)]
    o.poly(nome + '_casca', round_poly(casca, 0.04), '#b88a4a', (0, 0), 0, piv, outline=OUT, ow=0.02)
    o.poly(nome + '_miolo', [(0.0, -0.09), (0.02 * sx, -0.05), (-0.01 * sx, 0.0), (0.03 * sx, 0.04), (0.0, 0.08), (-0.04 * sx, 0.0)], '#f1dcae', (0, 0), -0.001, piv)
    return piv


def mesa(sid, n):
    """Ele come, pega o pão, parte ao meio e entrega a metade para ela; os dois ficam aliviados."""
    ctx = Ctx(sid, n, bg='#0a0807')
    cam = Cam(ctx)
    build_kitchen(ctx)
    k = ctx.keys
    art = novo(ctx, 'artur', ARTUR, x=-2.55, ground=GROUND, scale=1.05, depth=12)
    hel = novo(ctx, 'helena', HELENA, x=2.45, ground=GROUND, scale=1.0, depth=12, flip=True)
    o = Painter(ctx, 'Objetos')
    spoon = o.rect('colher', -0.03, -0.35, 0.03, 0.05, '#bdbdbd', -0.01, 0.02, outline=OUT, ow=0.015)
    art.hold('f', spoon, 0, 0, rot=0)
    # metades do pão: A fica com ele (mão de trás), B vai para ela (mão da frente dele -> mão dela)
    half_a = _meio_pao(o, 'pao_a', -1); art.hold('t', half_a, 0.1, -0.02, rot=0, depth=-0.02)
    half_b = _meio_pao(o, 'pao_b', 1); art.hold('f', half_b, -0.1, -0.02, rot=0, depth=-0.03)
    half_h = _meio_pao(o, 'pao_h', 1); hel.hold('f', half_h, -0.1, -0.02, rot=0, depth=-0.03)
    crumbs = []
    r = rng(77)
    for i in range(10):
        c = o.ellipse('farelo', 0, 0, 0.025, 0.02, '#e8cf9a', 11.5, n=8)
        crumbs.append((c, r.uniform(-0.6, 0.6), r.uniform(0.0, 0.06)))
    SEAT_H = 0.85                 # quadril logo acima do assento (topo em z=-2.35)
    sz = mv.seat_z(SEAT_H)
    T_EAT, T_GRAB, T_BREAK, T_GIVE, T_TAKE = 22, 34, 44, 62, 74
    seated = dict(z=sz, th_f=86, th_b=80, sh_f=-86, sh_b=-80, ft_f=2, ft_b=0)
    for f in range(1, n + 1):
        eat = 1 - smooth((f - 16) / 6)
        spoon_lift = (0.5 + 0.5 * math.sin(f / 4.0)) * eat
        P = mv.add(mv.sit(), mv.breathe(f, 0.8))
        P.update(seated)
        # chaves dos braços: (quadro, ua_f, fa_f, ua_b, fa_b, lean, head)
        arm = seqt([(T_EAT, (lerp(25, 55, 0.5), lerp(70, 120, 0.5), 22, 70, 12, 10)),
                   (T_GRAB, (70, 30, 40, 70, 20, 14)),          # mão da frente pega o pão
                   (T_GRAB + 6, (52, 70, 52, 70, 10, 8)),       # traz o pão ao peito, as duas mãos juntas
                   (T_BREAK, (56, 70, 56, 70, 10, 8)),
                   (T_BREAK + 6, (66, 58, 40, 86, 8, 6)),       # parte: mãos se afastam
                   (T_GIVE, (64, 56, 40, 86, 12, 4)),
                   (T_GIVE + 10, (80, 12, 40, 86, 22, 0)),      # estende a metade para ela
                   (T_TAKE + 4, (80, 12, 40, 86, 22, 0)),
                   (T_TAKE + 16, (48, 70, 42, 84, 10, -2)),     # recolhe o braço
                   (n, (46, 72, 42, 84, 10, -2))], f)
        if f <= T_EAT:
            arm = (lerp(25, 55, spoon_lift), lerp(70, 120, spoon_lift), 22, 70, 12, 14 - 10 * spoon_lift)
        P.update(ua_f=arm[0], fa_f=arm[1], ua_b=arm[2], fa_b=arm[3], lean=arm[4] + P['lean'], head=arm[5])
        art.pose(f, P)
        # ela: triste, depois estende a mão para receber e leva o pão junto ao peito
        reach = smooth((f - (T_GIVE + 2)) / 10) - smooth((f - (T_TAKE + 4)) / 14)
        Q = mv.add(mv.sit(), mv.breathe(f, 0.8, off=0.3))
        Q.update(seated)
        hold_b = smooth((f - (T_TAKE + 4)) / 14)
        Q.update(ua_f=lerp(lerp(30, 76, reach), 52, hold_b) + 2 * math.sin(f / 7) * reach,
                 fa_f=lerp(lerp(80, 16, reach), 74, hold_b), ua_b=20, fa_b=75,
                 lean=lerp(14, 24, reach) + Q['lean'], head=lerp(18, 4, max(reach, hold_b)))
        hel.pose(f, Q)
        k.vis(spoon, f, f < T_EAT)
        k.vis(ctx.pao_mesa, f, f < T_GRAB)
        whole = T_GRAB <= f < T_BREAK + 1
        k.vis(half_a, f, f >= T_GRAB)
        k.vis(half_b, f, T_GRAB <= f < T_TAKE)
        k.vis(half_h, f, f >= T_TAKE)
        # enquanto inteiro, as metades encostam (face com face); ao partir giram um pouco
        brk = smooth((f - T_BREAK) / 5)
        k.rot(half_a, f, 25 * brk)
        k.rot(half_b, f, -25 * brk)
        for (c, dx, dz) in crumbs:
            t = f - T_BREAK
            if 0 <= t <= 14:
                k.vis(c, f, True)
                k.loc(c, f, x=-1.55 + dx * 0.4 + dx * 0.03 * t, z=-0.15 + dz - 0.006 * t * t)
            else:
                k.vis(c, f, False)
    art.expr([(1, 'cansado'), (T_GRAB, 'reflexivo'), (T_GIVE, 'alegre'), (T_TAKE + 12, 'aliviado')])
    hel.expr([(1, 'triste'), (T_GIVE + 4, 'surpreso'), (T_TAKE, 'alegre'), (T_TAKE + 14, 'aliviado')])
    art.bake_expr(1, n, blink_seed=1); hel.bake_expr(1, n, blink_seed=2)
    cam.path(1, n, lambda f: (lerp(-0.15, 0.1, f / n), -0.7, lerp(13.4, 13.0, f / n)))
    vignette(ctx, cam, 0.95, top=0.3, bottom=0.28, side=0.35)
    return ctx
