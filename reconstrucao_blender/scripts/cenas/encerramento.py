"""Cena 7: encerramento (q. globais 1084–1208). Fundo preto, ícone social original (ampulheta
em quadrado arredondado) entra com fade/pop, alterna para um gradiente quente e volta ao branco.
Sem nomes de perfil ou marcas do criador original."""
import math
from core import Ctx, Painter, flat, grad_mat, smooth, lerp, rr_points, ellipse_points
from cenarios import Cam


def _icon(ctx, p, mat_or_color, depth, parent):
    m = mat_or_color if not isinstance(mat_or_color, str) else flat(mat_or_color)
    outer = rr_points(-0.9, -0.9, 0.9, 0.9, 0.42, 8)
    # anel desenhado como traço fechado
    p.line('icone_anel', outer + [outer[0]], 0.16, '#ffffff', depth, parent, mat=m)
    # ampulheta
    hg = [(-0.36, 0.5), (0.36, 0.5), (0.06, 0.02), (0.36, -0.5), (-0.36, -0.5), (-0.06, 0.02), (-0.36, 0.5)]
    p.line('icone_ampulheta', hg, 0.11, '#ffffff', depth, parent, mat=m)
    p.poly('icone_areia', [(-0.22, -0.42), (0.22, -0.42), (0.0, -0.16)], '#ffffff', (0, 0), depth, parent, mat=m)


def encerramento(sid, n):
    ctx = Ctx(sid, n, bg='#000000')
    cam = Cam(ctx)
    cam.path(1, n, lambda f: (0, 0, 16))
    p = Painter(ctx, 'Graficos')
    k = ctx.keys
    root = p.empty('icone', 0, 0.9, 0)
    root.scale = (1.25, 1, 1.25)
    mw = flat('#ffffff', 0.0, unique=True)
    _icon(ctx, p, mw, 0.0, root)
    mg = grad_mat([(0, '#c8742c'), (0.5, '#f2b45a'), (1, '#ffe7b0')], 'LINEAR', 'Z', alpha_stops=[(0, 1.0), (1, 1.0)], name=ctx.name('icone_grad'))
    cg = p.empty('icone_cor', 0, 0, -0.01, root)
    _icon(ctx, p, mg, 0.0, cg)
    txt = p.text('chamada', 'SIGA PARA MAIS HISTÓRIAS', 0.3, '#e8e8e8', 0, -0.55, -0.02, weight='SemiBold', spacing=1.15)
    mt = flat('#e8e8e8', 0.0, unique=True)
    txt.data.materials[0] = mt
    alpha_node = mg.node_tree.nodes['AlphaMult']
    for f in range(1, n + 1):
        a = smooth((f - 6) / 10)                      # fade in (global ~1090)
        s = 0.85 + 0.15 * smooth((f - 6) / 12) + 0.03 * math.sin(max(0, f - 18) / 10) * (f > 18)
        k.scale(root, f, 1.25 * s)
        k.alpha(mw, f, a)
        col = smooth((f - 22) / 8) * (1 - smooth((f - 92) / 10))   # fase colorida (globais ~1110–1180)
        k.set(mg.node_tree, 'nodes["AlphaMult"].inputs[1].default_value', -1, f, col * a)
        k.alpha(mt, f, smooth((f - 14) / 12) * 0.9)
        k.loc(txt, f, z=-0.55 - 0.15 * (1 - smooth((f - 14) / 12)))
    return ctx
