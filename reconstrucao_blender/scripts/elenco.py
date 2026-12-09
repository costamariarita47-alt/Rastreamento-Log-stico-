"""Elenco: figurinos fixos por personagem e época (garante consistência entre cenas)."""
from personagem import Personagem
from core import rng

AVO = dict(top='#d8c7a2', sleeve='#d8c7a2', pants='#5b4232', shoe='#3a2a20', hair='branco', hair_color='#cfcfcf',
           glasses=True, mustache='#f4f4f4', extras=('botoes',), hs=1.0)
LIA = dict(top='#ea7f8f', pants='#2e3a57', shoe='#ece6dc', hair='rabo', hair_color='#6b3f26', tie='#ffd35a', hs=1.0, w=0.92)
# Artur jovem (o avô no passado): sempre com boina chumbo e casaco tabaco
ARTUR = dict(top='#6e4a2e', pants='#3a2f2a', shoe='#211915', hair='curto', hair_color='#5a3b25', hat='boina',
             hat_color='#3d3f44', coat=True, extras=('gola',))
HELENA = dict(top='#5e4636', dress=True, hat='lenco', hat_color='#7a2e3a', shoe='#2a1e18', hs=0.96, w=0.92)
SOLDADO_ARTUR = dict(top='#5b5f3f', sleeve='#5b5f3f', pants='#4b4f34', shoe='#2b261c', hat='capacete', hat_color='#55583a',
                     coat=True, extras=('cinto', 'mochila'))
MINEIRO = dict(top='#5f6a78', sleeve='#5f6a78', pants='#56606c', shoe='#221c18', hat='mineiro', hat_color='#8c7a34',
               extras=('listras',), hair_color='#5a3b25')
POLICIA = dict(top='#22283a', pants='#1b2030', shoe='#0f0f12', hat='policia', hat_color='#1c2132', coat=True,
               extras=('botoes', 'cinto'))

COATS = ['#5b3f2c', '#6e4a2e', '#4a3a30', '#3e3530', '#6a5240', '#54423a', '#4f3b2b', '#735a43', '#3b3a3d', '#5d4a3f']
PANTS = ['#2f2824', '#3a2f2a', '#2b2b2e', '#40352c', '#35302e']
HATS = [('boina', '#3d3f44'), ('boina', '#4a3a2e'), ('chapeu', '#2e2a28'), ('boina', '#2f3236'), (None, None),
        ('chapeu', '#3b3027'), ('boina', '#5a4a3a'), ('lenco', '#6a3a32')]
HAIRS = ['#3a2a20', '#2a1f1a', '#5a3b25', '#6b5a48', '#1f1a17', '#8a8580']


def civil(seed, woman=None, poor=True):
    """Figurino civil aleatório (manifestantes, fila, passantes) — cada um diferente."""
    r = rng(seed)
    woman = r.random() < 0.3 if woman is None else woman
    hat, hc = r.choice(HATS)
    s = dict(top=r.choice(COATS), pants=r.choice(PANTS), shoe='#1e1814', hair=r.choice(['curto', 'curto', 'raspado']),
             hair_color=r.choice(HAIRS), hat=hat, hat_color=hc or '#333', coat=r.random() < 0.7,
             w=r.uniform(0.88, 1.12), hs=r.uniform(0.9, 1.1), legs=r.uniform(0.92, 1.08))
    if woman:
        s.update(dress=True, coat=False, hat=r.choice(['lenco', None, 'lenco']), hat_color=r.choice(['#6a3a32', '#4a4038', '#7a5a3a']),
                 hair=r.choice(['coque', 'longo', 'coque']))
    if r.random() < 0.25:
        s['extras'] = ('xale',)
        s['xale_color'] = r.choice(['#7a3a3a', '#5a5a3a', '#6a5a4a'])
    if r.random() < 0.2:
        s['mustache'] = s['hair_color']
    return s


def soldado(seed):
    r = rng(seed)
    olive = r.choice(['#5b5f3f', '#56593a', '#62644a', '#4f5338'])
    return dict(top=olive, sleeve=olive, pants=r.choice(['#4b4f34', '#45472f', '#55573c']), shoe='#2b261c', hat='capacete',
                hat_color=r.choice(['#55583a', '#4d5034', '#5e6042']), coat=r.random() < 0.6,
                extras=('cinto', 'mochila'), w=r.uniform(0.9, 1.1), legs=r.uniform(0.94, 1.06), hs=r.uniform(0.92, 1.06))


def novo(ctx, nome, spec, **kw):
    d = dict(spec)
    d.update(kw)
    return Personagem(ctx, nome, **d)
