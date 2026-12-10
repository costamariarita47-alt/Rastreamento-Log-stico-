"""Cenas 1 e 6: sala de estar noturna (avô na poltrona, neta na cadeira)."""
import math
from core import Ctx, Painter, grad_mat, smooth, lerp, seq, rr_points, ellipse_points
from cenarios import Cam, vignette, window, bubble, flicker, mask_frame, flame
from personagem import OUT, round_poly, darker
from elenco import AVO, LIA, novo
import movimentos as mv

GROUND = -3.7
WALL = '#4a2620'


def build_room(ctx):
    p = Painter(ctx, 'Cenarios')
    o = Painter(ctx, 'Objetos')
    il = Painter(ctx, 'Iluminacao')
    n = ctx.n
    # fundo escuro geral
    p.rect('escuro', -30, -30, 30, 30, '#0b0706', 95)
    # parede com lambris verticais
    m = grad_mat([(0, '#2a1512'), (0.35, '#4a2822'), (0.7, '#5a3028'), (1, '#2c1714')], 'LINEAR', 'Z', name=ctx.name('parede'))
    p.plane('parede', -7.5, -3.2, 7.5, 5.4, m, 60)
    for i in range(-15, 16):
        x = i * 0.5
        p.rect('ripa', x - 0.012, -3.0, x + 0.012, 5.4, '#2a1410', 59.5, alpha=0.55)
    p.rect('rodatето', -7.5, 4.9, 7.5, 5.15, '#2a1310', 59)
    p.rect('lambri', -7.5, -3.2, 7.5, -1.1, '#3a1d18', 58.5)
    p.rect('lambri_friso', -7.5, -1.2, 7.5, -1.05, '#5d3127', 58.4)
    for i in range(-7, 8):
        p.rect('lambri_painel', i * 1.0 - 0.38, -2.95, i * 1.0 + 0.38, -1.4, '#331914', 58.3, 0.05, alpha=0.9)
    # piso e tapete
    p.rect('piso', -7.5, -6.5, 7.5, -3.2, '#2b1610', 50)
    for i in range(12):
        z = -3.2 - i * 0.28
        p.rect('tabua', -7.5, z - 0.012, 7.5, z + 0.012, '#1c0e0a', 49.9, alpha=0.7)
    p.poly('tapete', [(-6.0, -3.35), (5.8, -3.35), (6.6, -4.6), (-6.6, -4.6)], '#6e1a1c', (0, 0), 49)
    p.poly('tapete_borda', [(-5.7, -3.45), (5.5, -3.45), (6.2, -4.45), (-6.2, -4.45)], '#8a2a27', (0, 0), 48.9)
    p.poly('tapete_centro', [(-5.5, -3.55), (5.3, -3.55), (5.9, -4.35), (-5.9, -4.35)], '#6e1a1c', (0, 0), 48.8)
    # janela com chuva + cortinas
    wx0, wz0, wx1, wz1 = 2.1, 0.6, 4.3, 3.9
    p.rect('janela_fundo', wx0, wz0, wx1, wz1, '#0e1526', 57)
    window(ctx, wx0, wz0, wx1, wz1, 56.6, 1, n, night='#121a30', frame='#2a1410', weather='chuva', seed=11)
    for (cx, sgn) in ((wx0 - 0.15, -1), (wx1 + 0.15, 1)):
        pts = [(cx - 0.45, 4.5), (cx + 0.45, 4.5), (cx + 0.35 + 0.1 * sgn, -0.9), (cx - 0.35 + 0.1 * sgn, -0.9)]
        p.poly('cortina', round_poly(pts, 0.1), '#7a1418', (0, 0), 55.5, outline=OUT, ow=0.03)
        for j in (-0.18, 0.12):
            p.rect('cortina_dobra', cx + j - 0.03, -0.85, cx + j + 0.03, 4.45, '#5a0e12', 55.4)
    p.rect('varao', wx0 - 0.8, 4.45, wx1 + 0.8, 4.6, '#2a1a10', 55.3, 0.06, outline=OUT, ow=0.02)
    # quadros na parede
    o.rect('quadro', -2.05, 2.55, -1.15, 3.75, '#5e4222', 57, 0.04, outline=OUT)
    o.rect('quadro_tela', -1.95, 2.65, -1.25, 3.65, '#d8c49a', 56.9)
    o.poly('quadro_silh', [(-1.75, 2.75), (-1.62, 3.4), (-1.5, 2.75)], '#3a2a1a', (0, 0), 56.8)
    o.ellipse('quadro_cab', -1.62, 3.45, 0.07, 0.07, '#3a2a1a', 56.8, n=12)
    o.rect('medalha_moldura', -0.85, 2.9, -0.35, 3.6, '#3a2418', 57, 0.03, outline=OUT)
    o.rect('medalha_fita', -0.68, 3.1, -0.52, 3.5, '#a33a2a', 56.9)
    o.ellipse('medalha', -0.6, 3.05, 0.1, 0.1, '#d4b05a', 56.8, outline=OUT, ow=0.015, n=14)
    # relógio de pêndulo
    o.rect('relogio_caixa', 0.65, 2.2, 1.25, 3.9, '#3a2014', 57, 0.08, outline=OUT)
    o.ellipse('relogio_mostr', 0.95, 3.45, 0.26, 0.26, '#efe6d2', 56.9, outline=OUT, ow=0.02, n=30)
    hp = o.empty('ponteiro_h', 0.95, 3.45, 56.85)
    o.rect('ph', -0.015, 0, 0.015, 0.15, '#1a1a1a', 0, 0, hp)
    hp.rotation_euler = (0, -math.radians(-60), 0)
    mp = o.empty('ponteiro_m', 0.95, 3.45, 56.84)
    o.rect('pm', -0.012, 0, 0.012, 0.21, '#1a1a1a', 0, 0, mp)
    pend = o.empty('pendulo', 0.95, 3.15, 56.88)
    o.rect('haste', -0.015, -0.75, 0.015, 0, '#c9a24a', 0, 0, pend)
    o.ellipse('disco', 0, -0.8, 0.1, 0.1, '#d6b05a', -0.001, pend, outline=OUT, ow=0.015, n=16)
    for f in range(1, n + 1):
        ctx.keys.rot(pend, f, 14 * math.sin(f / 30.0 * math.pi))
        ctx.keys.rot(mp, f, -f * 0.2)
    # luminária + mesinha
    o.rect('mesinha_tampo', -4.6, -1.1, -3.3, -0.95, '#3a2214', 45, 0.03, outline=OUT)
    o.rect('mesinha_perna', -4.0, -3.4, -3.88, -1.1, '#2d1a10', 45.1, outline=OUT, ow=0.02)
    o.rect('lumin_base', -4.15, -0.95, -3.75, -0.8, '#2a2018', 44.8, 0.04, outline=OUT, ow=0.02)
    o.rect('lumin_haste', -3.99, -0.82, -3.91, 1.4, '#2a2018', 44.9)
    o.poly('cupula', [(-4.5, 1.3), (-3.4, 1.3), (-3.65, 2.1), (-4.25, 2.1)], '#f6e3a0', (0, 0), 44.7, outline=OUT, ow=0.03)
    g = il.glow('luz_lumin', -3.95, 1.65, 4.5, '#ffd28a', 0.42, 44.0, falloff=1.6)
    flicker(ctx, g, 1, n, amp=0.015, speed=0.3)
    il.glow('luz_teto', -3.95, 2.7, 2.2, '#fff0c0', 0.35, 43.9, falloff=2.2, rz=1.6)
    il.glow('luz_chao', -3.0, -3.5, 4.0, '#ffb070', 0.18, 43.8, falloff=1.5, rz=1.2)
    # poltrona do avô (verde-oliva)
    ac = '#5a5a32'
    o.poly('poltrona_encosto', round_poly([(-4.4, -2.2), (-2.2, -2.2), (-2.25, 0.2), (-4.35, 0.3)], 0.4), darker(ac, 0.1), (0, 0), 20, outline=OUT, ow=0.05)
    o.rect('poltrona_assento', -4.5, -3.05, -1.55, -2.4, ac, 12, 0.18, outline=OUT, ow=0.05)
    o.rect('poltrona_base', -4.4, -3.55, -1.7, -2.95, darker(ac, 0.25), 12.1, 0.12, outline=OUT, ow=0.05)
    o.rect('poltrona_braco', -4.7, -2.9, -3.6, -1.55, ac, 5, 0.3, outline=OUT, ow=0.05)
    o.rect('poltrona_braco_frente', -4.75, -1.8, -3.55, -1.4, darker(ac, -0.1), 4.9, 0.2, outline=OUT, ow=0.04)
    for x in (-4.3, -1.9):
        o.rect('poltrona_pe', x - 0.08, -3.75, x + 0.08, -3.5, '#2a1a10', 12.2)
    # cadeira da neta (madeira)
    cc = '#6a3a1e'
    cx = 2.2
    o.rect('cadeira_encosto_a', cx + 0.45, -2.6, cx + 0.6, 0.9, cc, 22, 0.04, outline=OUT, ow=0.03)
    for j in range(4):
        o.rect('cadeira_ripa', cx + 0.0, -0.2 + j * 0.27, cx + 0.55, -0.1 + j * 0.27, cc, 22.1, 0.02, outline=OUT, ow=0.02)
    o.rect('cadeira_assento', cx - 1.35, -2.76, cx + 0.62, -2.56, cc, 21, 0.04, outline=OUT, ow=0.03)
    for x in (cx - 1.25, cx + 0.5):
        o.rect('cadeira_perna', x - 0.06, -3.75, x + 0.06, -2.66, darker(cc, 0.2), 21.2, outline=OUT, ow=0.02)
    o.rect('cadeira_trava', cx - 1.25, -3.35, cx + 0.5, -3.25, darker(cc, 0.2), 21.3)
    # chinelos e livro no chão
    o.rect('livro', 4.0, -3.95, 4.55, -3.82, '#2e4a6a', 30, 0.02, outline=OUT, ow=0.02)
    return dict(seat_avo=-2.4, seat_lia=-2.56)


def _cast(ctx):
    avo = novo(ctx, 'avo', AVO, x=-2.75, ground=GROUND, scale=1.42, depth=10)
    # manta xadrez sobre os joelhos do avô (presa à coxa)
    o = Painter(ctx, 'Objetos')
    hip = avo.legs['f'][0]
    manta = o.poly('manta', round_poly([(-0.3, 0.2), (0.32, 0.25), (0.36, -1.0), (0.1, -1.12), (-0.34, -1.05)], 0.18), '#9a4a30', (0, 0), -0.05, hip, outline=OUT, ow=0.04)
    for i in range(5):
        o.rect('manta_x', -0.33, -0.98 + i * 0.25, 0.35, -0.955 + i * 0.25, '#e0b060', -0.001, 0, manta, alpha=0.55)
    for i in range(4):
        o.rect('manta_y', -0.22 + i * 0.16, -1.05, -0.2 + i * 0.16, 0.2, '#5a2418', -0.0012, 0, manta, alpha=0.6)
    knee = avo.legs['f'][1]
    o.poly('manta_caida', round_poly([(-0.32, 0.1), (0.34, 0.12), (0.3, -0.55), (-0.3, -0.6)], 0.12), '#8a4028', (0, 0), -0.049, knee, outline=OUT, ow=0.04)
    lia = novo(ctx, 'lia', LIA, x=1.75, ground=GROUND, scale=1.28, depth=8, flip=True)
    return avo, lia


def sala_inicio(sid, n):
    ctx = Ctx(sid, n, bg='#0b0706')
    cam = Cam(ctx)
    room = build_room(ctx)
    avo, lia = _cast(ctx)
    sz_avo = mv.seat_z(1.0)    # quadril sobre a almofada (topo z=-2.4)
    sz_lia = mv.seat_z(1.0)    # quadril sobre o assento (topo z=-2.56)
    for f in range(1, n + 1):
        # neta: curvada, cotovelos nos joelhos, gesticula com ênfase ao falar
        talk = smooth((f - 18) / 10) * (1 - smooth((f - 105) / 12))
        g = math.sin(f / 7.0) * talk
        P = mv.sit(lean=34 + 4 * math.sin(f / 16) + 3 * talk, head=18 - 10 * talk)
        P.update(ua_f=38 + 14 * g, fa_f=95 + 22 * talk + 15 * math.sin(f / 5.5) * talk,
                 ua_b=30 + 6 * g, fa_b=100 + 12 * talk, th_f=82, th_b=78, sh_f=-70, sh_b=-74, z=sz_lia,
                 tail=6 * math.sin(f / 9))
        lia.pose(f, P)
        # avô: escuta, vira a cabeça, mexe os braços de leve; reage no fim
        look = seq([(1, 0.0), (30, 8.0), (70, 4.0), (100, 10.0), (137, 6.0)], f)
        Q = mv.add(mv.sit(lean=-4, head=look), mv.breathe(f, 1.0))
        Q.update(z=sz_avo, ua_f=seq([(1, 22), (45, 30), (80, 18), (137, 26)], f), fa_f=seq([(1, 60), (45, 75), (90, 55), (137, 70)], f),
                 ua_b=14, fa_b=50, th_f=86, th_b=84, sh_f=-82, sh_b=-80)
        avo.pose(f, Q)
    lia.expr([(1, 'triste'), (20, 'dor'), (60, 'triste'), (100, 'preocupado')])
    avo.expr([(1, 'neutro'), (35, 'preocupado'), (95, 'reflexivo')])
    lia.bake_expr(1, n); avo.bake_expr(1, n, blink_seed=3)
    # balão (quadros globais 18–111 -> locais +1)
    bubble(ctx, ['VÔ, VOCÊ NUNCA ENTENDERIA', 'ESSA DOR QUE EU SINTO'], 0.9, 3.7, 1.15, 1.6, 19, 112, size=0.36)
    # câmera: leve deriva e aproximação no avô no fim
    cam.path(1, n, lambda f: (lerp(0.1, -0.15, f / n) + lerp(0, -1.2, smooth((f - 100) / 37)),
                              lerp(0, 0.6, smooth((f - 100) / 37)),
                              lerp(16.0, 11.2, smooth((f - 100) / 37))))
    vignette(ctx, cam, 0.95, top=0.3, bottom=0.3)
    return ctx


def sala_final(sid, n):
    ctx = Ctx(sid, n, bg='#0b0706')
    cam = Cam(ctx)
    build_room(ctx)
    avo, lia = _cast(ctx)
    sz_avo = mv.seat_z(1.0)    # quadril sobre a almofada (topo z=-2.4)
    sz_lia = mv.seat_z(1.0)    # quadril sobre o assento (topo z=-2.56)
    # chaves da interação (quadros locais; 1 = global 905)
    for f in range(1, n + 1):
        reach = smooth((f - 20) / 45)              # avô se inclina e estende os braços
        hold = smooth((f - 55) / 25)               # mãos dadas
        rise = smooth((f - 70) / 40)               # neta ergue a cabeça
        Q = mv.add(mv.sit(lean=lerp(-4, 26, reach), head=lerp(6, -4, reach)), mv.breathe(f, 0.6))
        Q.update(z=sz_avo, th_f=86, th_b=84, sh_f=-82, sh_b=-80,
                 ua_f=lerp(24, 72, reach) + 3 * math.sin(f / 11) * hold, fa_f=lerp(65, 22, reach),
                 ua_b=lerp(14, 64, reach), fa_b=lerp(50, 26, reach))
        avo.pose(f, Q)
        P = mv.sit(lean=lerp(36, 22, rise), head=lerp(20, -6, rise))
        P.update(z=sz_lia, th_f=82, th_b=78, sh_f=-70, sh_b=-74,
                 ua_f=lerp(40, 64, hold), fa_f=lerp(95, 30, hold), ua_b=lerp(30, 58, hold), fa_b=lerp(100, 36, hold),
                 tail=4 * math.sin(f / 9))
        lia.pose(f, P)
    lia.expr([(1, 'triste'), (60, 'preocupado'), (110, 'surpreso'), (125, 'aliviado'), (179, 'aliviado')])
    avo.expr([(1, 'preocupado'), (55, 'alegre'), (120, 'aliviado')])
    lia.bake_expr(1, n, blink_seed=5); avo.bake_expr(1, n, blink_seed=9)
    bubble(ctx, ['É CLARO, EU NÃO ENTENDO.', 'ME CONTA O QUE ACONTECEU.'], -0.9, 3.95, -1.6, 2.4, 57, 157, size=0.36)
    # câmera: começa próxima e recua ao plano geral (global 905->960)
    cam.path(1, n, lambda f: (lerp(-1.0, -0.1, smooth((f - 4) / 52)), lerp(0.4, 0.0, smooth((f - 4) / 52)),
                              lerp(10.5, 15.6, smooth((f - 4) / 52)) + 0.006 * f))
    vignette(ctx, cam, 0.95, top=0.3, bottom=0.3)
    return ctx
