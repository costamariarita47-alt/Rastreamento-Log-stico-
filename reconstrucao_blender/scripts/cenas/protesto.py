"""Cena 5: manifestação diante da siderúrgica (q. globais 538–745).
Multidão em três fileiras caminha para a direita com cartazes; a polícia entra pela direita
(local ~105), panfletos voam e um manifestante cai ferido (local ~150)."""
import math
from core import Ctx, Painter, grad_mat, smooth, lerp, seq, rng, ellipse_points, rr_points
from cenarios import Cam, vignette, sign, dust, smoke, flame
from personagem import OUT, round_poly, darker
from elenco import ARTUR, POLICIA, civil, novo
import movimentos as mv

V = 0.032
T_POL = 100        # polícia entra
T_HIT = 128        # confronto
T_FALL = 150       # manifestante cai

SIGNS = [
    ['DIREITOS DOS', 'TRABALHADORES'], ['NÃO SOMOS', 'ESCRAVOS'], ['PÃO'], ['SINDICATO'], ['GREVE'],
    ['8 HORAS'], ['SALÁRIO', 'JUSTO'], ['PORTÕES', 'FECHADOS'], ['JUSTIÇA'], ['GREVE'], ['PÃO'], ['SINDICATO'],
    ['8 HORAS'], ['SALÁRIO', 'JUSTO'], ['JUSTIÇA'],
]


def protesto(sid, n):
    ctx = Ctx(sid, n, bg='#140d0a')
    cam = Cam(ctx)
    k = ctx.keys
    p = Painter(ctx, 'Cenarios')
    o = Painter(ctx, 'Objetos')
    il = Painter(ctx, 'Iluminacao')
    tx = Painter(ctx, 'Textos')
    r = rng(51)
    camx = lambda f: V * f * 0.9
    cam.path(1, n, lambda f: (camx(f) + 0.01 * math.sin(f / 9), -0.2, 15.6))
    # céu enfumaçado e fachada de tijolos com arcos
    m = grad_mat([(0, '#2a1a14'), (0.5, '#1c120e'), (1, '#0a0706')], 'LINEAR', 'Z', name=ctx.name('ceu'))
    p.plane('ceu', -12, 2, 20, 10, m, 85)
    smoke(ctx, 1, n, -6, 16, 4.0, 7.0, n=10, depth=84, color='#3a2a22', alpha=0.45, rmin=1.5, rmax=3, seed=2, vx=0.006)
    fac = '#5a2f22'
    p.rect('fachada', -12, -1.0, 22, 4.6, fac, 70)
    for i in range(80):
        x, z = r.uniform(-12, 22), r.uniform(-0.9, 4.5)
        p.rect('tijolo', x, z, x + 0.34, z + 0.13, darker(fac, r.uniform(-0.12, 0.2)), 69.9, alpha=0.6)
    p.rect('cornija', -12, 4.5, 22, 4.85, '#3a1e16', 69.8, outline=OUT, ow=0.03)
    for i in range(9):
        cx = -9 + i * 3.2
        pts = [(cx - 0.9, -0.9), (cx + 0.9, -0.9)] + ellipse_points(cx, 2.3, 0.9, 0.9, 16, 0, 180)
        p.poly('arco', [pts[0], pts[1]] + pts[2:], '#1a0e0a', (0, 0), 69.5, outline='#3a1e16', ow=0.12)
        il.glow('luz_arco', cx, 1.4, 1.4, '#ffb060', 0.18, 69.4, falloff=1.5)
        for b in range(5):
            bx = cx - 0.7 + b * 0.35
            p.rect('grade', bx - 0.02, -0.9, bx + 0.02, 2.6, '#0a0605', 69.3, alpha=0.8)
    # letreiro "SIDERÚRGICA" (IRON WORKS) no alto
    tx.text('letreiro', 'S I D E R Ú R G I C A', 0.42, '#d8c8b0', 6.0, 3.95, 69.0, weight='Bold')
    # portão de ferro à direita
    for i in range(14):
        x = 10.5 + i * 0.28
        o.rect('portao', x - 0.035, -1.0, x + 0.035, 2.4, '#151010', 60)
    o.rect('portao_trave', 10.4, 2.2, 14.4, 2.35, '#151010', 59.9)
    # poste de luz à esquerda
    o.rect('poste', -3.7, -3.0, -3.58, 1.9, '#151010', 40, outline=OUT, ow=0.02)
    o.poly('lampiao', [(-3.85, 1.9), (-3.43, 1.9), (-3.5, 2.45), (-3.78, 2.45)], '#f8e0a0', (0, 0), 39.9, outline=OUT, ow=0.03)
    il.glow('luz_poste', -3.64, 2.15, 3.5, '#ffd28a', 0.45, 39.8, falloff=1.7)
    # calçada
    m2 = grad_mat([(0, '#0e0907'), (1, '#2e1e16')], 'LINEAR', 'Z', name=ctx.name('rua'))
    p.plane('rua', -12, -9, 22, -0.95, m2, 50)
    for i in range(30):
        p.line('pedra', [(-12, -1.2 - i * 0.22), (22, -1.2 - i * 0.22)], 0.015, '#0a0605', 49.9, alpha=0.5)

    # ----------------------------------------------------- multidão
    crowd = []
    rows = [(-0.7, 0.62, 40, 16, -6.5, 0.75), (-1.6, 0.78, 25, 13, -6.0, 1.0), (-2.75, 0.98, 10, 9, -5.5, 1.25)]
    sidx = 0
    idn = 0
    for ri, (gz, sc, dep, count, x0, gap) in enumerate(rows):
        for j in range(count):
            x = x0 + j * gap * r.uniform(0.85, 1.15)
            is_art = ri == 2 and j == 4
            spec = ARTUR if is_art else civil(500 + idn)
            c = novo(ctx, f'manif{idn}', spec, x=x, ground=gz + r.uniform(-0.08, 0.08), scale=sc * r.uniform(0.92, 1.06),
                     depth=dep - j * 0.01 + r.uniform(-0.3, 0.3))
            if not is_art and ri < 2:
                pass
            holds = is_art or (r.random() < (0.55 if ri < 2 else 0.4))
            sg = None
            if holds:
                txt = SIGNS[0] if is_art else SIGNS[1 + sidx % (len(SIGNS) - 1)]
                if not is_art:
                    sidx += 1
                w = 2.5 if max(len(t) for t in txt) > 9 else (1.9 if max(len(t) for t in txt) > 5 else 1.3)
                sg = sign(ctx, txt, w, 1.05 if len(txt) > 1 else 0.7, 0, 0, -0.15, None, stick=1.4, rot=0,
                          board=r.choice(['#ece4d2', '#e4dac4', '#f0eadc', '#dcd2bc']))
                c.hold('f', sg, 0, 0, rot=0, depth=-0.12)
            crowd.append(dict(c=c, x=x, ph=r.uniform(0, 1), spd=r.uniform(0.9, 1.12), sign=sg, art=is_art, row=ri,
                              wob=r.uniform(0, 6.28), fall=False))
            idn += 1
    # quem cai: um manifestante da fileira da frente, à direita do Artur
    front = [d for d in crowd if d['row'] == 2 and not d['art']]
    faller = min(front, key=lambda d: abs(d['x'] - 0.3))
    faller['fall'] = True
    # polícia
    police = []
    for i in range(6):
        sc = 1.0 if i % 2 == 0 else 0.82
        gz = -2.75 if i % 2 == 0 else -1.6
        c = novo(ctx, f'policial{i}', POLICIA, x=8.2 + i * 0.9, ground=gz, scale=sc, depth=(8 if i % 2 == 0 else 23) - i * 0.01, flip=True,
                 hs=r.uniform(0.95, 1.05), legs=r.uniform(0.96, 1.04))
        bat = o.rect('cassetete', -0.05, -0.1, 0.05, 1.0, '#1a1210', -0.02, 0.04, outline=OUT, ow=0.02)
        c.hold('f', bat, 0, 0, rot=180)
        police.append(dict(c=c, x0=8.2 + i * 0.9, ph=r.uniform(0, 1), bat=bat))
    # ----------------------------------------------------- animação
    for f in range(1, n + 1):
        chaos = smooth((f - T_HIT) / 20)
        for d in crowd:
            c = d['c']
            sp = V * d['spd'] * (1 - 0.7 * chaos * (1 if d['row'] == 2 and d['x'] > -2 else 0.4))
            d.setdefault('pos', d['x'])
            d['pos'] += sp
            phase = d['ph'] + (d['pos'] - d['x']) / (mv.STRIDE_WALK * c.scale * 0.75)
            P = mv.walk(phase, 0.85, 0.8, lean=5)
            if d['sign'] is not None:
                ua = 18 + 4 * math.sin(f / 7 + d['wob'])
                fa = 118 + 6 * math.sin(f / 5 + d['wob'])
                P.update(ua_f=ua, fa_f=fa)
                # cabo do cartaz sempre perto da vertical, balançando
                k.rot(d['sign'], f, (P['lean'] - ua - fa) + 6 * math.sin(f / 6 + d['wob']))
            if chaos > 0 and d['row'] == 2:
                P['lean'] = lerp(P['lean'], -10, 0.5 * chaos)
                P['ua_b'] = lerp(P.get('ua_b', 0), 120, 0.6 * chaos)
                P['fa_b'] = lerp(P.get('fa_b', 0), 60, 0.6 * chaos)
            if d['fall'] and f >= T_FALL:
                t = f - T_FALL
                u = smooth(t / 14)
                P = mv.mix(P, dict(th_f=8, th_b=-4, sh_f=-10, sh_b=-6, ua_f=160, fa_f=10, ua_b=140, fa_b=20, lean=0, head=-15), u)
                P['tilt'] = lerp(0, -90, u)
                P['z'] = lerp(0, -1.62, u)
                if t == 0:
                    d['fallpos'] = d['pos']
                d['pos'] = d['fallpos'] + 0.4 * u
            P['ax'] = d['pos']
            c.pose(f, P)
            if d['sign'] is not None and d['fall'] and f >= T_FALL:
                k.rot(d['sign'], f, -90 - 60 * smooth((f - T_FALL) / 10))
        for i, d in enumerate(police):
            c = d['c']
            if f < T_POL:
                pos = d['x0']
            else:
                t = f - T_POL
                pos = d['x0'] - 0.09 * min(t, 30) - 0.02 * max(0, t - 30)
            P = mv.walk(d['ph'] + (d['x0'] - pos) / (mv.STRIDE_WALK * c.scale * 0.8), 1.0, 0.9, lean=8)
            hit = f - T_HIT - i * 3
            if hit > 0:
                sw = 0.5 + 0.5 * math.sin(hit / 3.0)
                P.update(ua_f=lerp(40, 160, sw), fa_f=lerp(20, 50, sw), lean=12)
            P['ax'] = pos + camx(f) * 0 if False else pos
            c.pose(f, P)
    for d in crowd:
        e = 'bravo' if d['row'] == 2 else 'preocupado'
        d['c'].expr([(1, e), (T_HIT, 'surpreso'), (T_HIT + 15, 'dor' if d['fall'] else 'preocupado')])
        d['c'].bake_expr(1, n, blinks=d['row'] == 2)
    for d in police:
        d['c'].expr([(1, 'bravo')]); d['c'].bake_expr(1, n, blinks=False)
    # sangue sob a cabeça de quem caiu
    blood = o.ellipse('sangue', 0, 0, 0.45, 0.1, '#6a0e0e', 9.5, alpha=0.85, n=20)
    for f in range(1, n + 1):
        on = f > T_FALL + 12
        k.vis(blood, f, on)
        if on:
            x = faller['fallpos'] + 0.4 - 1.9 * faller['c'].scale
            k.loc(blood, f, x=x, z=-2.75 - 0.0)
            k.scale(blood, f, min(1.0, (f - T_FALL - 12) / 20))
    # boné de quem caiu
    # panfletos voando
    for i in range(46):
        lf = o.rect('panfleto', -0.11, -0.08, 0.11, 0.08, '#ece6da', r.choice([-2, 5, 15, 30]), 0.01, outline='#2a2420', ow=0.012)
        x0 = r.uniform(-1, 6)
        z0 = r.uniform(0.5, 3.0)
        t0 = T_HIT - 8 + r.randint(0, 40)
        vx, vz = r.uniform(-0.04, 0.06), r.uniform(0.02, 0.06)
        spin = r.uniform(-20, 20)
        for f in range(1, n + 1):
            t = f - t0
            if t < 0:
                k.vis(lf, f, False)
                continue
            k.vis(lf, f, True)
            k.loc(lf, f, x=camx(f) + x0 + vx * t + 0.15 * math.sin(t / 6 + i), z=z0 + vz * t - 0.0016 * t * t)
            k.rot(lf, f, spin * t)
            k.scale(lf, f, 1.0, abs(math.cos(t / 5 + i)) * 0.9 + 0.1)
    dust(ctx, 1, n, -6, 14, -3, 4, n=30, depth=0, color='#d8b890', alpha=0.3, size=0.025, seed=8)
    vignette(ctx, cam, 0.95, top=0.32, bottom=0.3, side=0.35)
    return ctx
