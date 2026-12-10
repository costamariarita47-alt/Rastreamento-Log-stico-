"""Biblioteca de movimentos: ciclos de caminhada/corrida e poses base.
Todas as funções devolvem dicionários de canais (ver personagem.py)."""
import math

TAU = 2 * math.pi
STRIDE_WALK = 2.2     # distância percorrida por ciclo de caminhada (unidades locais)
STRIDE_RUN = 3.6


def walk(phase, amp=1.0, arms=1.0, lean=4.0, heavy=0.0):
    """Caminhada. phase em ciclos (1.0 = dois passos). heavy (0..1) = carregando peso."""
    s = math.sin(TAU * phase)
    c = math.cos(TAU * phase)
    A = 24 * amp
    th_f = A * s
    th_b = -A * s
    sh_f = -(6 + 48 * amp * max(0.0, c) ** 1.4)
    sh_b = -(6 + 48 * amp * max(0.0, -c) ** 1.4)
    P = dict(
        th_f=th_f, th_b=th_b, sh_f=sh_f, sh_b=sh_b,
        ft_f=-(th_f + sh_f) * 0.55, ft_b=-(th_b + sh_b) * 0.55,
        ua_f=-20 * arms * s, ua_b=20 * arms * s,
        fa_f=12 + 14 * arms * max(0.0, -s), fa_b=12 + 14 * arms * max(0.0, s),
        lean=lean + 6 * heavy + 1.5 * abs(c),
        head=-2 + 2 * abs(s) - 6 * heavy,
        z=-0.07 * amp * abs(s) - 0.05 * heavy,
    )
    return P


def run(phase, amp=1.0, lean=18.0):
    s = math.sin(TAU * phase)
    c = math.cos(TAU * phase)
    A = 42 * amp
    th_f = A * s + 8
    th_b = -A * s + 8
    sh_f = -(14 + 80 * max(0.0, c) ** 1.2)
    sh_b = -(14 + 80 * max(0.0, -c) ** 1.2)
    return dict(
        th_f=th_f, th_b=th_b, sh_f=sh_f, sh_b=sh_b,
        ft_f=-(th_f + sh_f) * 0.5, ft_b=-(th_b + sh_b) * 0.5,
        ua_f=-45 * s + 10, ua_b=45 * s + 10, fa_f=80, fa_b=80,
        lean=lean + 3 * abs(c), head=-lean * 0.6,
        z=0.12 * abs(c) - 0.12,
    )


def sit(lean=6.0, head=0.0):
    """Sentado (quadril na altura do assento; ajuste z com seat_z)."""
    return dict(th_f=88, th_b=84, sh_f=-86, sh_b=-82, ft_f=0, ft_b=0,
                ua_f=10, ua_b=6, fa_f=55, fa_b=50, lean=lean, head=head)


def stand(lean=2.0):
    return dict(th_f=2, th_b=-2, sh_f=-2, sh_b=-2, ua_f=-4, ua_b=4, fa_f=8, fa_b=8, lean=lean, head=0)


def kneel(lean=10.0):
    """Ajoelhado em uma perna."""
    return dict(th_f=80, sh_f=-82, th_b=-8, sh_b=-95, ft_b=-40, ft_f=2, lean=lean, head=10,
                ua_f=20, fa_f=40, ua_b=10, fa_b=30, z=-0.82)


def add(a, b, w=1.0):
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, 0.0) + v * w
    return out


def mix(a, b, t):
    ks = set(a) | set(b)
    return {k: a.get(k, 0.0) + (b.get(k, 0.0) - a.get(k, 0.0)) * t for k in ks}


def breathe(f, amp=1.0, period=70, off=0.0):
    s = math.sin(TAU * (f / period + off))
    return dict(lean=1.2 * amp * s, head=-0.8 * amp * s, ua_f=0.8 * amp * s, ua_b=0.8 * amp * s)


def seat_z(seat_h):
    """Deslocamento z (unidades locais) para sentar com o quadril em seat_h acima do chão."""
    from personagem import HIP_H
    return -(HIP_H - seat_h)
