"""Cena 4: trabalho na mina (q. globais 432–537). Mineiro com lanterna no capacete caminha,
golpeia a frente de lavra com a picareta (dois golpes no alto, dois embaixo); o minério se solta e segue caminhando."""
import math
from core import Ctx, Painter, grad_mat, smooth, lerp, seq, rng, ellipse_points
from cenarios import Cam, vignette, flame, dust, flicker
from personagem import OUT, round_poly, darker
from elenco import MINEIRO, novo
import movimentos as mv

GROUND = -2.4
ROCK_X = 0.95                    # borda da frente de lavra
HZ_HI, HZ_LO = 0.35, -1.55       # alturas dos golpes alto e baixo
HITS = (31, 40, 50, 59)          # quadros locais dos golpes (globais 462, 471, 481, 490)


def pickaxe(ctx, parent=None, col='Objetos'):
    p = Painter(ctx, col)
    piv = p.empty('picareta', 0, 0, -0.03, parent)
    p.rect('picareta_cabo', -0.05, -0.2, 0.05, 1.55, '#7a5432', 0, 0.03, piv, outline=OUT, ow=0.025)
    pts = [(-0.75, 1.3), (-0.4, 1.5), (0, 1.58), (0.4, 1.5), (0.75, 1.3), (0.4, 1.42), (0, 1.47), (-0.4, 1.42)]
    p.poly('picareta_ferro', pts, '#5c5c62', (0, 0), -0.001, piv, outline=OUT, ow=0.025)
    return piv


def mina(sid, n):
    ctx = Ctx(sid, n, bg='#070504')
    cam = Cam(ctx)
    k = ctx.keys
    p = Painter(ctx, 'Cenarios')
    o = Painter(ctx, 'Objetos')
    il = Painter(ctx, 'Iluminacao')
    r = rng(41)
    p.rect('escuro', -30, -30, 30, 30, '#070504', 95)
    m = grad_mat([(0, '#1a120c'), (0.4, '#3a2618'), (0.6, '#33221a'), (1, '#0c0806')], 'LINEAR', 'Z', name=ctx.name('rocha'))
    p.plane('parede_rocha', -9, -2.6, 12, 4.4, m, 60)
    for i in range(70):   # veios de carvão/minério
        x, z = r.uniform(-8, 11), r.uniform(-1.8, 3.6)
        p.poly('veio', [(x, z), (x + r.uniform(0.15, 0.4), z + r.uniform(-0.05, 0.12)), (x + r.uniform(0.05, 0.2), z - r.uniform(0.08, 0.2))],
               r.choice(['#120c08', '#4a3424', '#1a120c']), (0, 0), 59.9, alpha=0.9)
    p.poly('teto', [(-9, 4.4), (12, 4.4), (12, 6), (-9, 6)], '#0a0705', (0, 0), 59.5)
    # escoramento de madeira (molduras trapezoidais)
    for cx in (-3.0, 2.4, 7.8):
        wood = '#4a3020'
        o.poly('esteio_e', [(cx - 1.55, -2.5), (cx - 1.3, -2.5), (cx - 0.95, 3.1), (cx - 1.2, 3.1)], wood, (0, 0), 40, outline=OUT, ow=0.04)
        o.poly('esteio_d', [(cx + 1.3, -2.5), (cx + 1.55, -2.5), (cx + 1.2, 3.1), (cx + 0.95, 3.1)], wood, (0, 0), 40, outline=OUT, ow=0.04)
        o.rect('viga', cx - 1.5, 3.0, cx + 1.5, 3.35, darker(wood, -0.1), 39.9, 0.03, outline=OUT, ow=0.04)
        for j in range(3):
            o.line('veio_madeira', [(cx - 1.4, 3.1 + j * 0.08), (cx + 1.4, 3.12 + j * 0.08)], 0.015, '#2a1a10', 39.8)
    # lampião pendurado e gaiola com canário
    for lx in (-0.3, 5.1):
        o.line('lamp_fio', [(lx, 3.0), (lx, 2.3)], 0.02, '#1a1a1a', 39)
        o.rect('lamp_corpo', lx - 0.13, 1.85, lx + 0.13, 2.3, '#2a2420', 38.9, 0.04, outline=OUT, ow=0.02)
        flame(ctx, lx, 1.98, 1.0, 38.8, 1, n, seed=int(lx * 10), glow_r=3.4, glow_a=0.55)
    cg = o.empty('gaiola', -1.9, 1.9, 39)
    o.line('gaiola_fio', [(0, 1.1), (0, 0.55)], 0.02, '#1a1a1a', 0, cg)
    pts = ellipse_points(0, 0.2, 0.25, 0.35, 16, 0, 180) + [(0.25, -0.15), (-0.25, -0.15)]
    o.line('gaiola_arco', pts + [pts[0]], 0.025, '#8a7a4a', -0.001, cg)
    for dx in (-0.12, 0, 0.12):
        o.line('gaiola_barra', [(dx, -0.15), (dx, 0.5)], 0.015, '#8a7a4a', -0.001, cg)
    o.ellipse('canario', 0.0, 0.05, 0.09, 0.07, '#f2c230', 0.001, cg, outline=OUT, ow=0.015, n=14)
    for f in range(1, n + 1):
        k.rot(cg, f, 4 * math.sin(f / 18))
    # chão, trilhos, carvão, vagão
    p.rect('chao', -9, -7, 12, -2.4, '#140d09', 50)
    for z, w in ((-2.75, 0.07), (-3.25, 0.08)):
        p.rect('trilho', -9, z - w / 2, 12, z + w / 2, '#5a5a5a', 30, 0)
    for i in range(40):
        x = -8.5 + i * 0.5
        p.rect('dormente', x - 0.12, -3.4, x + 0.12, -2.65, '#2a1a10', 30.1)
    for i in range(40):
        x, z = r.uniform(-6, 10), r.uniform(-3.6, -2.35)
        rr_ = r.uniform(0.06, 0.16)
        o.poly('carvao', ellipse_points(x, z, rr_, rr_ * 0.7, 6), '#0c0a09', (0, 0), r.choice([5, 25]), outline='#2a2420', ow=0.015)
    vg = o.empty('vagao', -5.3, -2.1, 20)
    o.poly('vagao_caixa', [(-1.0, 0.0), (1.0, 0.0), (1.2, 1.1), (-1.2, 1.1)], '#4a3a30', (0, 0), 0, vg, outline=OUT, ow=0.04)
    o.poly('vagao_carga', ellipse_points(0, 1.1, 1.1, 0.35, 16, 0, 180), '#0e0c0b', (0, 0), 0.01, vg)
    for wx in (-0.6, 0.6):
        o.ellipse('roda', wx, -0.05, 0.25, 0.25, '#2a2a2a', -0.01, vg, outline=OUT, ow=0.03)
    # mineiro
    mn = novo(ctx, 'mineiro', MINEIRO, x=-1.4, ground=GROUND, scale=1.05, depth=10)
    pk = pickaxe(ctx)
    mn.hold('f', pk, 0, 0, rot=180)
    # frente de lavra: bloco de rocha com veio de minério brilhante onde ele golpeia
    HX = ROCK_X
    rock = round_poly([(HX - 0.15, -2.45), (HX + 0.25, -1.2), (HX - 0.05, -0.2), (HX + 0.2, 0.9), (HX + 0.0, 1.9),
                       (HX + 0.6, 2.9), (HX + 3.6, 3.0), (HX + 3.6, -2.45)], 0.25)
    o.poly('frente_rocha', rock, '#3a2a20', (0, 0), 36, outline=OUT, ow=0.05)
    for i in range(14):   # facetas de rocha
        x, z = HX + r.uniform(0.4, 3.2), r.uniform(-2.2, 2.6)
        o.poly('faceta', [(x, z), (x + r.uniform(0.3, 0.7), z + r.uniform(-0.1, 0.2)), (x + r.uniform(0.1, 0.4), z - r.uniform(0.2, 0.4))],
               r.choice(['#2a1e16', '#4a362a', '#33251c']), (0, 0), 35.9)
    ore = []
    for (zc, n_) in ((HZ_HI, 9), (HZ_LO, 9)):    # veios de minério nos pontos de golpe
        for i in range(n_):
            x, z = HX + r.uniform(0.0, 1.4), zc + r.uniform(-0.55, 0.55)
            rr_ = r.uniform(0.07, 0.16)
            ob = o.poly('minerio', ellipse_points(x, z, rr_, rr_ * 0.75, 6), r.choice(['#c9a040', '#e0b850', '#b8803a']), (0, 0), 35.8, outline='#5a3a18', ow=0.015)
            ore.append(ob)
        il.glow('brilho_minerio', HX + 0.5, zc, 0.9, '#ffd070', 0.25, 35.7, falloff=1.8)
    # rachaduras que aparecem a cada golpe
    cracks = []
    for (f0, zc) in zip(HITS, (HZ_HI, HZ_HI, HZ_LO, HZ_LO)):
        pts = [(HX + 0.05, zc)]
        for j in range(4):
            pts.append((pts[-1][0] + r.uniform(0.15, 0.3), pts[-1][1] + r.uniform(-0.25, 0.25)))
        cr = o.line('rachadura', pts, 0.035, '#0e0806', 35.6)
        cracks.append((cr, f0))
    # pedaços de minério que se soltam e caem, ficando no chão
    chips = []
    for f0, zc in zip(HITS, (HZ_HI, HZ_HI, HZ_LO, HZ_LO)):
        for i in range(7):
            big = i < 3
            rr_ = r.uniform(0.09, 0.15) if big else r.uniform(0.04, 0.07)
            col_ = r.choice(['#c9a040', '#e0b850', '#3a2a1e', '#4a3424'])
            c = o.poly('pedaco', ellipse_points(0, 0, rr_, rr_ * 0.75, 6), col_, (0, 0), 4, outline=OUT if big else None, ow=0.015)
            vx = -r.uniform(0.04, 0.12)
            vz = r.uniform(0.02, 0.12)
            chips.append((c, f0, HX + 0.1, zc, vx, vz, -2.4 + rr_ * 0.6 + r.uniform(-0.05, 0.05), big))
    # keys: (quadro, pose)
    walk_v = 0.03
    for f in range(1, n + 1):
        # deslocamento: anda até 22, parado trabalhando 22–68, volta a andar depois de 70
        x = walk_v * min(f, 22) + walk_v * max(0, f - 70)
        walking = 1 - smooth((f - 16) / 6) + smooth((f - 66) / 6)
        W = mv.walk(x / (mv.STRIDE_WALK * 1.05 * 0.6), 0.7, 0.4, lean=10, heavy=0.4)
        W.update(ua_f=35 + 8 * math.sin(f / 5), fa_f=55)          # leva a picareta apoiada
        hi_up = dict(ua_f=172, fa_f=30, lean=-12, th_f=12, th_b=-12, sh_f=-6, sh_b=-10, head=-12, z=0)
        hi_hit = dict(ua_f=58, fa_f=8, lean=26, th_f=18, th_b=-14, sh_f=-14, sh_b=-10, head=10, z=-0.05)
        lo_up = dict(ua_f=140, fa_f=40, lean=18, th_f=60, th_b=-20, sh_f=-80, sh_b=-60, head=0, z=-0.45)
        lo_hit = dict(ua_f=40, fa_f=6, lean=40, th_f=64, th_b=-22, sh_f=-88, sh_b=-64, head=14, z=-0.5)
        work = seq([(20, dict(ua_f=40, fa_f=50, lean=8, th_f=6, th_b=-6, sh_f=-4, sh_b=-6, head=0, z=0)),
                    (27, hi_up), (31, hi_hit), (36, hi_up), (40, hi_hit),
                    (45, lo_up), (50, lo_hit), (55, lo_up), (59, lo_hit), (64, lo_hit),
                    (70, dict(ua_f=38, fa_f=50, lean=10, th_f=6, th_b=-6, sh_f=-6, sh_b=-6, head=0, z=0))], f)
        u = 1 - walking
        P = mv.mix(W, mv.add(W, {}, 0), 0) if u <= 0 else mv.mix(W, dict(W, **work), u)
        P.update(ua_b=P.get('ua_f', 0) - 6, fa_b=P.get('fa_f', 0) + 8)
        P['x'] = x
        mn.pose(f, P)
        k.rot(pk, f, 180 + (seq([(20, 10), (27, -20), (31, 30), (36, -20), (40, 30), (45, -10), (50, 40), (55, -10), (59, 40), (64, 40), (70, 10)], f) if 18 < f < 72 else 10))
        for (c, f0, x0, z0, vx, vz, zfloor, big) in chips:
            t = f - f0
            if t < 0:
                k.vis(c, f, False)
                continue
            k.vis(c, f, True)
            tl = min(t, 40)
            x = x0 + vx * tl * (1 if big else 1.6)
            z = z0 + vz * tl - 0.014 * tl * tl
            if z <= zfloor:                                  # chegou ao chão: fica parado
                tt = (vz + math.sqrt(vz * vz + 4 * 0.014 * (z0 - zfloor))) / (2 * 0.014)
                x = x0 + vx * tt * (1 if big else 1.6)
                z = zfloor
                k.rot(c, f, tt * 18)
            else:
                k.rot(c, f, t * 18)
            k.loc(c, f, x=x, z=z)
        for (cr, f0) in cracks:
            k.vis(cr, f, f >= f0)
    mn.expr([(1, 'cansado'), (28, 'bravo'), (40, 'cansado'), (50, 'bravo'), (64, 'cansado')])
    mn.bake_expr(1, n, blink_seed=7)
    dust(ctx, 1, n, -4, 5, -2.5, 3, n=50, depth=8, color='#e8c890', alpha=0.45, size=0.025, seed=6)
    cam.path(1, n, lambda f: (lerp(-0.2, 0.9, f / n), 0.2, 15.0))
    vignette(ctx, cam, 1.0, top=0.34, bottom=0.3, side=0.5)
    return ctx
