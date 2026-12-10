"""Personagem 2D articulado (cabeça redonda, membros com cotovelo/joelho, rosto expressivo).

Hierarquia (personagem olhando para +X; para olhar à esquerda use flip=True):
  raiz (quadril) -> tronco_piv -> tronco, pescoço -> cabeça -> rosto/cabelo/chapéu
                                 ombro_f -> braço -> antebraço -> mão (+ ponto de fixação)
                                 ombro_t -> ...
                 -> quadril_f -> coxa -> canela -> sapato
                 -> quadril_t -> ...
Ângulos dos canais (graus):
  lean  tronco inclinado para frente (+)      head  cabeça para frente (+)
  ua_f/ua_b braço para frente (+)             fa_f/fa_b cotovelo dobrado para frente (+)
  th_f/th_b coxa para frente (+)              sh_f/sh_b joelho (negativo = dobra para trás)
  ft_f/ft_b pé                                tilt  corpo inteiro para frente (+)
"""
import math
from core import Painter, ellipse_points, capsule_points, rr_points, smooth, lerp

OUT = '#1b1411'
SKIN = '#f3eee6'

THIGH, SHIN, UARM, FARM, TORSO = 0.86, 0.80, 0.70, 0.64, 1.42
HIP_H = THIGH + SHIN + 0.11            # altura do quadril em pé (unidades locais)

EXPR = {
    #            olho  olho_z  sobr_f sobr_t sobr_z  boca
    'neutro':     (1.00, 0.00,    0,     0,   0.00, 'reta'),
    'triste':     (0.80, -0.01, -20,    20,   0.02, 'triste'),
    'preocupado': (1.10, 0.00, -14,    14,   0.04, 'reta'),
    'cansado':    (0.40, -0.02,   4,    -4,  -0.03, 'reta'),
    'surpreso':   (1.35, 0.01,    0,     0,   0.08, 'aberta'),
    'reflexivo':  (0.65, -0.03,  -6,     6,   0.00, 'reta'),
    'alegre':     (0.85, 0.00,    6,    -6,   0.04, 'sorriso'),
    'aliviado':   (0.35, -0.01,  -8,     8,   0.02, 'sorriso'),
    'bravo':      (0.90, 0.00,   22,   -22,  -0.03, 'triste'),
    'dor':        (0.18, 0.00,  -22,    22,   0.02, 'aberta'),
    'fechado':    (0.08, -0.01,   0,     0,   0.00, 'reta'),
}
MOUTHS = ['reta', 'triste', 'aberta', 'sorriso']


class Personagem:
    def __init__(self, ctx, nome, x=0.0, ground=-4.0, depth=0.0, scale=1.0, flip=False, **spec):
        self.ctx = ctx
        self.k = ctx.keys
        self.p = Painter(ctx, 'Personagens')
        self.nome = nome
        self.scale = scale
        self.ground = ground
        self.flip = flip
        s = dict(top='#6b4a36', sleeve=None, pants='#3b2e28', shoe='#221a16', coat=False, dress=False,
                 hair='curto', hair_color='#3a2a20', hat=None, hat_color='#3c3c40', glasses=False,
                 mustache=None, beard=None, w=1.0, hs=1.0, legs=1.0, skin=SKIN, limb_skin=False,
                 extras=())
        s.update(spec)
        self.s = s
        p = self.p
        self.root = p.empty(nome + '_raiz', x, ground + HIP_H * scale * s['legs'], depth)
        self.root.scale = (-scale if flip else scale, 1, scale)
        self._build()
        self.base_x = x
        self.base_z = self.root.location.z
        self._expr_keys = []

    # ---------------------------------------------------------- construção
    def _part(self, base, pts, color, parent, loc=(0, 0), depth=0.0, outline=True, ow=0.04):
        return self.p.poly(f"{self.nome}_{base}", pts, color, loc, depth, parent, outline=OUT if outline else None, ow=ow)

    def _build(self):
        s, p = self.s, self.p
        w = s['w']
        legs = s['legs']
        sleeve = s['sleeve'] or s['top']
        limb_leg = s['skin'] if s['limb_skin'] else s['pants']
        # ---- pernas (atrás do tronco)
        self.legs = {}
        for side, dep in (('t', 0.06), ('f', 0.025)):
            hip = p.empty(f'{self.nome}_quadril_{side}', 0.02, 0, dep, self.root)
            thigh = self._part(f'coxa_{side}', capsule_points(THIGH * legs, 0.27 * w, 0.23 * w), limb_leg, hip)
            knee = p.empty(f'{self.nome}_joelho_{side}', 0, -THIGH * legs, -0.002, thigh)
            shin = self._part(f'canela_{side}', capsule_points(SHIN * legs, 0.22 * w, 0.19 * w), limb_leg, knee)
            ankle = p.empty(f'{self.nome}_tornoz_{side}', 0, -SHIN * legs, -0.003, shin)
            self._part(f'sapato_{side}', rr_points(-0.11, -0.12, 0.27, 0.07, 0.07), s['shoe'], ankle)
            self.legs[side] = (hip, knee, ankle)
        # ---- tronco
        self.torso = p.empty(self.nome + '_tronco_piv', 0, 0, 0.0, self.root)
        bot = -0.62 if s['coat'] else (-1.05 if s['dress'] else -0.16)
        wb = 0.36 if s['coat'] else (0.5 if s['dress'] else 0.29)
        tpts = [(-wb * w, bot), (wb * w, bot), (0.33 * w, TORSO - 0.22), (0.24 * w, TORSO),
                (-0.24 * w, TORSO), (-0.33 * w, TORSO - 0.22)]
        tpts = _round_poly(tpts, 0.09)
        self._part('tronco', tpts, s['top'], self.torso)
        if 'cinto' in s['extras']:
            p.rect(self.nome + '_cinto', -0.31 * w, 0.05, 0.31 * w, 0.17, '#3a2c1c', -0.004, 0.02, self.torso)
            p.rect(self.nome + '_fivela', 0.12, 0.04, 0.24, 0.18, '#9a8456', -0.006, 0.02, self.torso)
        if 'botoes' in s['extras']:
            for i in range(4):
                p.ellipse(self.nome + '_botao', 0.17 * w, 0.95 - i * 0.3, 0.035, 0.035, '#c9b27a', -0.005, self.torso, n=12)
        if 'gola' in s['extras']:
            p.poly(self.nome + '_gola', [(-0.2, TORSO - 0.02), (0.22, TORSO - 0.02), (0.05, TORSO - 0.32)],
                   _darker(s['top']), (0, 0), -0.004, self.torso)
        if 'mochila' in s['extras']:
            self._part('mochila', rr_points(-0.75 * w, 0.25, -0.22 * w, 1.25, 0.12), '#4a4630', self.torso, depth=0.03)
            p.rect(self.nome + '_rolo', -0.78 * w, 1.15, -0.2 * w, 1.42, '#6b6448', 0.025, 0.12, self.torso, outline=OUT)
        if 'avental' in s['extras']:
            self._part('avental', rr_points(-0.05, -0.55, 0.34 * w, 0.95, 0.06), '#5a4a3a', self.torso, depth=-0.005)
        if 'listras' in s['extras']:
            for i in range(6):
                p.rect(self.nome + '_listra', -0.28 * w, 0.0 + i * 0.22, 0.3 * w, 0.03 + i * 0.22, _darker(s['top'], 0.25), -0.004, 0, self.torso)
        if 'xale' in s['extras']:
            p.poly(self.nome + '_xale', _round_poly([(-0.36 * w, 0.55), (0.36 * w, 0.55), (0.3 * w, TORSO), (-0.3 * w, TORSO)], 0.08),
                   s.get('xale_color', '#7a3a3a'), (0, 0), -0.005, self.torso, outline=OUT, ow=0.03)
        # ---- braços
        self.arms = {}
        for side, dep in (('t', 0.08), ('f', -0.06)):
            sh = p.empty(f'{self.nome}_ombro_{side}', 0.02 * w, TORSO - 0.16, dep, self.torso)
            ua = self._part(f'braco_{side}', capsule_points(UARM, 0.22 * w, 0.2 * w), sleeve, sh)
            el = p.empty(f'{self.nome}_cotovelo_{side}', 0, -UARM, -0.002, ua)
            fa = self._part(f'antebraco_{side}', capsule_points(FARM, 0.19 * w, 0.17 * w), sleeve, el)
            hand = self._part(f'mao_{side}', ellipse_points(0, 0, 0.12, 0.12, 20), s['skin'], fa, (0, -FARM), -0.003)
            grip = p.empty(f'{self.nome}_pega_{side}', 0, -FARM, -0.004, fa)
            self.arms[side] = (sh, el, grip)
        # ---- cabeça
        hs = s['hs']
        self.neck = p.empty(self.nome + '_pescoco', 0.04 * w, TORSO - 0.04, -0.012, self.torso)
        self.head = p.empty(self.nome + '_cabeca', 0.0, 0.48 * hs, 0, self.neck)
        R = 0.46 * hs
        self.R = R
        self._part('cabeca', ellipse_points(0, 0, R, R * 1.02, 48), s['skin'], self.head, ow=0.045)
        self._build_face(R)
        self._build_hair_hat(R)

    def _build_face(self, R):
        s, p, n = self.s, self.p, self.nome
        self.face = p.empty(n + '_rosto', 0, 0, -0.003, self.head)
        self.eyes = []
        for ex, rx in ((0.27, 0.052), (0.05, 0.048)):
            e = p.empty(n + '_olho_piv', ex * R / 0.46, 0.04, 0, self.face)
            p.ellipse(n + '_olho', 0, 0, rx, 0.078, OUT, 0, e, n=20)
            p.ellipse(n + '_brilho', 0.016, 0.03, 0.016, 0.016, '#ffffff', -0.001, e, n=10)
            self.eyes.append(e)
        self.brows = []
        for ex in (0.27, 0.05):
            b = p.empty(n + '_sobr_piv', ex * R / 0.46, 0.2, -0.001, self.face)
            p.rect(n + '_sobr', -0.075, -0.018, 0.075, 0.018, OUT, 0, 0.018, b)
            self.brows.append(b)
        mz, mx = -0.2, 0.2 * R / 0.46
        self.mouths = {}
        self.mouths['reta'] = p.line(n + '_boca_reta', [(-0.07, 0), (0.07, 0)], 0.032, OUT, 0, p.empty(n + '_bp', mx, mz, -0.001, self.face))
        self.mouths['triste'] = p.line(n + '_boca_triste', [(x / 10 * 0.16 - 0.08, 0.035 * math.sin(math.pi * x / 10) - 0.01) for x in range(11)],
                                       0.032, OUT, 0, p.empty(n + '_bp', mx, mz, -0.001, self.face))
        self.mouths['sorriso'] = p.line(n + '_boca_sorr', [(x / 10 * 0.18 - 0.09, -0.04 * math.sin(math.pi * x / 10) + 0.01) for x in range(11)],
                                        0.032, OUT, 0, p.empty(n + '_bp', mx, mz, -0.001, self.face))
        self.mouths['aberta'] = p.ellipse(n + '_boca_aberta', 0, 0, 0.05, 0.065, OUT, 0, p.empty(n + '_bp', mx, mz - 0.02, -0.001, self.face), n=16)
        for k, ob in self.mouths.items():
            ob.parent.scale = (1, 1, 1) if k == 'reta' else (0, 1, 0)
        if s['glasses']:
            for (ex, rx) in ((0.27, 0.11), (0.05, 0.1)):
                pts = ellipse_points(ex * R / 0.46, 0.04, rx, 0.1, 24)
                p.line(n + '_oculos', pts + [pts[0]], 0.028, '#2a2a2a', -0.004, self.face)
            p.line(n + '_ponte', [(0.15 * R / 0.46, 0.06), (0.17 * R / 0.46, 0.06)], 0.025, '#2a2a2a', -0.004, self.face)
            p.line(n + '_haste', [(-0.05 * R / 0.46, 0.06), (-0.3, 0.08)], 0.025, '#2a2a2a', -0.004, self.face)
        if s['mustache']:
            p.poly(n + '_bigode', _round_poly([(0.08, -0.12), (0.38, -0.12), (0.4, -0.18), (0.24, -0.2), (0.06, -0.17)], 0.03),
                   s['mustache'], (0, 0), -0.004, self.face, outline=OUT, ow=0.02)
        if s['beard']:
            pts = ellipse_points(0.04, -0.06, R * 0.98, R * 0.94, 30, 200, 340)
            p.poly(n + '_barba', pts + [(0.36, -0.22), (0.0, -0.3)], s['beard'], (0, 0), -0.002, self.face, outline=OUT, ow=0.02)

    def _build_hair_hat(self, R):
        s, p, n = self.s, self.p, self.nome
        hc = s['hair_color']
        hair = s['hair']
        if hair in ('curto', 'rabo', 'coque', 'branco', 'longo', 'raspado'):
            a0, a1 = (40, 230) if hair != 'raspado' else (60, 200)
            pts = ellipse_points(0, 0, R * 1.07, R * 1.08, 32, a0, a1)
            pts += [(-R * 0.55, -R * 0.2), (-R * 0.1, R * 0.55), (R * 0.45, R * 0.72)]
            p.poly(n + '_cabelo', pts, hc, (0, 0), -0.002, self.head, outline=OUT, ow=0.03)
        if hair == 'branco':           # topete e costeletas
            p.poly(n + '_costeleta', ellipse_points(-0.05, -0.05, 0.13, 0.2, 16), hc, (0, 0), -0.0025, self.head, outline=OUT, ow=0.02)
        if hair == 'rabo':
            self.tail = p.empty(n + '_rabo_piv', -R * 0.85, R * 0.15, 0.01, self.head)
            p.poly(n + '_rabo', _round_poly([(0, 0.08), (-0.28, -0.05), (-0.36, -0.55), (-0.12, -0.7), (0.05, -0.1)], 0.07),
                   hc, (0, 0), 0, self.tail, outline=OUT, ow=0.03)
            p.ellipse(n + '_elastico', -0.02, 0.0, 0.07, 0.09, s.get('tie', '#e05a7a'), -0.002, self.tail, outline=OUT, ow=0.02)
        if hair == 'coque':
            p.ellipse(n + '_coque', -R * 0.75, R * 0.55, R * 0.32, R * 0.3, hc, 0.01, self.head, outline=OUT, ow=0.03)
        if hair == 'longo':
            p.poly(n + '_longo', _round_poly([(-R * 1.0, 0.2), (-R * 0.2, 0.3), (-R * 0.3, -R * 1.5), (-R * 1.05, -R * 1.4)], 0.1),
                   hc, (0, 0), 0.012, self.head, outline=OUT, ow=0.03)
        hat = s['hat']
        hcol = s['hat_color']
        if hat == 'boina':        # boina de pano com aba curta
            pts = ellipse_points(-0.02, R * 0.25, R * 1.12, R * 0.72, 30, 0, 180)
            p.poly(n + '_boina', pts, hcol, (0, 0), -0.006, self.head, outline=OUT, ow=0.035)
            p.poly(n + '_aba', _round_poly([(R * 0.3, R * 0.22), (R * 1.25, R * 0.12), (R * 1.2, R * 0.3), (R * 0.4, R * 0.42)], 0.04),
                   _darker(hcol), (0, 0), -0.007, self.head, outline=OUT, ow=0.03)
            p.line(n + '_costura', [(-R * 0.6, R * 0.5), (R * 0.2, R * 0.88)], 0.02, _darker(hcol, 0.3), -0.0075, self.head)
        elif hat in ('capacete', 'mineiro'):
            pts = ellipse_points(0, R * 0.12, R * 1.08, R * 0.95, 30, 0, 180)
            p.poly(n + '_capacete', pts, hcol, (0, 0), -0.006, self.head, outline=OUT, ow=0.035)
            p.rect(n + '_capacete_aba', -R * 1.3, R * 0.05, R * 1.3, R * 0.22, _darker(hcol), -0.007, 0.05, self.head, outline=OUT, ow=0.03)
            if hat == 'capacete':
                p.line(n + '_jugular', [(R * 0.75, R * 0.1), (R * 0.55, -R * 0.75)], 0.03, '#3a3324', -0.006, self.head)
            else:
                p.ellipse(n + '_lanterna', R * 0.85, R * 0.45, 0.12, 0.12, '#ffe7a0', -0.009, self.head, outline=OUT, ow=0.03)
                self.lamp = p.glow(n + '_feixe', R * 0.95, R * 0.45, 0.9, '#ffd98a', 0.55, -0.01, self.head)
        elif hat == 'policia':    # quepe alto com viseira
            p.poly(n + '_quepe', _round_poly([(-R * 0.95, R * 0.2), (R * 0.95, R * 0.2), (R * 0.75, R * 1.5), (-R * 0.7, R * 1.45)], 0.12),
                   hcol, (0, 0), -0.006, self.head, outline=OUT, ow=0.035)
            p.rect(n + '_viseira', R * 0.2, R * 0.08, R * 1.3, R * 0.24, '#111114', -0.007, 0.06, self.head)
            p.ellipse(n + '_insignia', R * 0.15, R * 0.95, 0.09, 0.11, '#b8a46a', -0.008, self.head, n=14)
        elif hat == 'lenco':
            pts = ellipse_points(-0.03, 0.02, R * 1.14, R * 1.14, 34, 60, 300)
            pts += [(R * 0.4, -R * 0.9), (R * 0.15, -R * 0.25), (R * 0.2, R * 0.6)]
            p.poly(n + '_lenco', pts, hcol, (0, 0), -0.006, self.head, outline=OUT, ow=0.035)
            p.ellipse(n + '_no', -R * 0.95, -R * 0.55, 0.12, 0.09, _darker(hcol), 0.004, self.head, outline=OUT, ow=0.02)
        elif hat == 'chapeu':     # chapéu de feltro
            p.poly(n + '_copa', _round_poly([(-R * 0.75, R * 0.45), (R * 0.75, R * 0.45), (R * 0.62, R * 1.25), (-R * 0.62, R * 1.25)], 0.1),
                   hcol, (0, 0), -0.006, self.head, outline=OUT, ow=0.035)
            p.rect(n + '_aba_ch', -R * 1.25, R * 0.36, R * 1.25, R * 0.52, _darker(hcol), -0.007, 0.06, self.head, outline=OUT, ow=0.03)
            p.rect(n + '_fita', -R * 0.74, R * 0.52, R * 0.74, R * 0.68, '#2a1f1a', -0.0065, 0, self.head)

    # ------------------------------------------------------------- props
    def hold(self, side, ob, x=0, z=0, rot=0.0, depth=-0.01):
        """Prende um objeto na mão (ponto de pega)."""
        g = self.arms[side][2]
        ob.parent = g
        ob.location = (x, depth, z)
        ob.rotation_euler = (0, -math.radians(rot), 0)
        return ob

    # ------------------------------------------------------------- animação
    def pose(self, f, P):
        """Grava a pose P (dict de canais) no quadro f."""
        k = self.k
        g = lambda key, d=0.0: P.get(key, d)
        k.rot(self.torso, f, -g('lean'))
        k.rot(self.neck, f, -g('head'))
        for side, ch in (('f', 'f'), ('t', 'b')):      # canais: _f = membro da frente, _b = membro de trás
            sh, el, _ = self.arms[side]
            k.rot(sh, f, g('ua_' + ch, -4))
            k.rot(el, f, g('fa_' + ch, 8))
            hip, knee, ankle = self.legs[side]
            k.rot(hip, f, g('th_' + ch))
            k.rot(knee, f, g('sh_' + ch))
            k.rot(ankle, f, g('ft_' + ch))
        sgn = -1 if self.flip else 1
        k.loc(self.root, f, x=self.base_x + sgn * g('x') * 1.0 if 'ax' not in P else P['ax'],
              z=self.base_z + g('z') * self.scale)
        k.rot(self.root, f, -g('tilt') * sgn)
        if hasattr(self, 'tail'):
            k.rot(self.tail, f, g('tail', 0))

    def expr(self, track):
        """track = [(quadro, 'expressão'), ...]; interpola olhos/sobrancelhas, troca a boca no meio."""
        self._expr_track = track

    def bake_expr(self, f0, f1, blink_seed=0, blinks=True):
        tr = getattr(self, '_expr_track', [(f0, 'neutro')])
        import random
        r = random.Random(hash(self.nome) + blink_seed)
        blink_frames = set()
        if blinks:
            t = f0 + r.randint(10, 50)
            while t < f1:
                for d in range(4):
                    blink_frames.add(t + d)
                t += r.randint(55, 110)
        for f in range(f0, f1 + 1):
            # encontra par de chaves
            a = tr[0]; b = tr[0]
            for i in range(len(tr)):
                if tr[i][0] <= f:
                    a = tr[i]; b = tr[min(i + 1, len(tr) - 1)]
            span = 6
            t = 0.0 if b is a or f < b[0] - span else smooth((f - (b[0] - span)) / span)
            ea, eb = EXPR[a[1]], EXPR[b[1]]
            vals = [lerp(x, y, t) for x, y in zip(ea[:5], eb[:5])]
            mouth = ea[5] if t < 0.5 else eb[5]
            eye = vals[0]
            if f in blink_frames:
                eye = min(eye, 0.1)
            for e in self.eyes:
                self.k.scale(e, f, 1.0, eye)
                self.k.loc(e, f, z=0.04 + vals[1])
            self.k.rot(self.brows[0], f, vals[2])
            self.k.rot(self.brows[1], f, vals[3])
            for b_ in self.brows:
                self.k.loc(b_, f, z=0.2 + vals[4])
            for mk, ob in self.mouths.items():
                v = 1.0 if mk == mouth else 0.0
                self.k.scale(ob.parent, f, v, v)


# ------------------------------------------------------------------ helpers
def _round_poly(pts, r, seg=4):
    """Arredonda cantos de um polígono."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        v1 = (p0[0] - p1[0], p0[1] - p1[1]); l1 = math.hypot(*v1) or 1
        v2 = (p2[0] - p1[0], p2[1] - p1[1]); l2 = math.hypot(*v2) or 1
        rr = min(r, l1 / 2.2, l2 / 2.2)
        a = (p1[0] + v1[0] / l1 * rr, p1[1] + v1[1] / l1 * rr)
        b = (p1[0] + v2[0] / l2 * rr, p1[1] + v2[1] / l2 * rr)
        for j in range(seg + 1):
            t = j / seg
            # Bézier quadrática a -> p1 -> b
            x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * p1[0] + t * t * b[0]
            z = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * p1[1] + t * t * b[1]
            out.append((x, z))
    return out


def _darker(h, amt=0.18):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join('%02x' % max(0, int(v * (1 - amt))) for v in c)


round_poly = _round_poly
darker = _darker
