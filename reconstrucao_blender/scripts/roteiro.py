import math
"""Roteiro de montagem: cada plano com seu intervalo global de quadros (0-based, inclusivo)
e o módulo/função que o constrói. As transições (clarões e fades) são aplicadas na montagem."""

SHOTS = [
    # id         ini   fim   módulo           função
    ('S01_sala',     0,  136, 'cenas.sala',      'sala_inicio'),
    ('S02_guerra', 137,  325, 'cenas.guerra',    'guerra'),
    ('S03_mesa',   326,  431, 'cenas.mesa',      'mesa'),
    ('S04_mina',   432,  537, 'cenas.mina',      'mina'),
    ('S05_protesto', 538, 745, 'cenas.protesto', 'protesto'),
    ('M_A_saco',   746,  759, 'cenas.montagem',  'm_saco'),
    ('M_B_fornalha', 760, 772, 'cenas.montagem', 'm_fornalha'),
    ('M_C_cama',   773,  786, 'cenas.montagem',  'm_cama'),
    ('M_D_sopa',   787,  799, 'cenas.montagem',  'm_sopa'),
    ('M_E_campo',  800,  812, 'cenas.montagem',  'm_campo'),
    ('M_F_despejo', 813, 825, 'cenas.montagem',  'm_despejo'),
    ('M_G_viga',   826,  839, 'cenas.montagem',  'm_viga'),
    ('M_H_trilhos', 840, 852, 'cenas.montagem',  'm_trilhos'),
    ('M_I_semtrabalho', 853, 865, 'cenas.montagem', 'm_semtrabalho'),
    ('M_J_estacao', 866, 878, 'cenas.montagem',  'm_estacao'),
    ('M_K_tumulo', 879,  892, 'cenas.montagem',  'm_tumulo'),
    ('M_L_sozinho', 893, 904, 'cenas.montagem',  'm_sozinho'),
    ('S06_sala',   905, 1083, 'cenas.sala',      'sala_final'),
    ('S07_fim',   1084, 1208, 'cenas.encerramento', 'encerramento'),
]
TOTAL = 1209


def shot(sid):
    for s in SHOTS:
        if s[0] == sid:
            return s
    raise KeyError(sid)


# ----------------------------------------------------- transições (curvas por quadro global)
MONT_CUTS = [746, 760, 773, 787, 800, 813, 826, 840, 853, 866, 879, 893]


def clamp(x):
    return max(0.0, min(1.0, x))


def white(g):
    a = 0.0
    a = max(a, {134: 0.15, 135: 0.45, 136: 0.85}.get(g, 0.0))
    if 137 <= g <= 152:
        a = max(a, 0.95 * math.exp(-(g - 137) / 4.0))
    for s in MONT_CUTS:
        a = max(a, {s: 0.55, s + 1: 0.28, s + 2: 0.1}.get(g, 0.0))
    a = max(a, {904: 0.25, 905: 0.75}.get(g, 0.0))
    if 906 <= g <= 925:
        a = max(a, 0.95 * math.exp(-(g - 906) / 5.0))
    return a


def black(g):
    if 315 <= g <= 325: return clamp((g - 315) / 4)
    if 326 <= g <= 331: return clamp(1 - (g - 325) / 6)
    if 421 <= g <= 431: return clamp((g - 421) / 5)
    if 432 <= g <= 439: return clamp(1 - (g - 431) / 8)
    if 528 <= g <= 537: return clamp((g - 528) / 6)
    if 538 <= g <= 542: return clamp(1 - (g - 537) / 5)
    if 1066 <= g <= 1083: return clamp((g - 1066) / 17)
    return 0.0


def blur(g):
    if 538 <= g <= 546: return 60 * (1 - (g - 538) / 9)
    if 312 <= g <= 320: return 30 * (g - 312) / 8
    return 0.0
