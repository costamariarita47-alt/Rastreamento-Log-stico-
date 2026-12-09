"""Constrói um plano e renderiza seus quadros.

Uso:
  blender -b --factory-startup -P render.py -- <SHOT_ID> [--pct 100] [--frames a,b,c | --step N] [--out DIR] [--samples N]
Os arquivos saem como <DIR>/<SHOT_ID>/<quadro_global>.png
"""
import sys
import os
import time
import importlib
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from roteiro import shot  # noqa: E402
import json  # noqa: E402
import cenarios  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('sid')
ap.add_argument('--pct', type=int, default=100)
ap.add_argument('--frames', default='')
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--part', default='')        # i/n -> divide os quadros entre processos
ap.add_argument('--samples', type=int, default=0)
ap.add_argument('--out', default=os.path.join(HERE, '..', 'saida', 'render'))
ap.add_argument('--save', default='')
ap.add_argument('--vinheta-na-cena', action='store_true')
a = ap.parse_args(argv)

sid, g0, g1, mod, fn = shot(a.sid)
cenarios.POST_VIGNETTE = not a.vinheta_na_cena
n = g1 - g0 + 1
t = time.time()
m = importlib.import_module(mod)
ctx = getattr(m, fn)(sid, n)
ctx.finish()
sc = ctx.scene
print(f'[{sid}] construído em {time.time() - t:.1f}s, {len(sc.objects)} objetos')
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=a.save)
bpy.context.window.scene = sc
sc.render.resolution_percentage = a.pct
if a.samples:
    sc.cycles.samples = a.samples
od = os.path.abspath(os.path.join(a.out, sid))
os.makedirs(od, exist_ok=True)
sc.render.use_persistent_data = True
with open(os.path.join(od, 'vinheta.json'), 'w') as fh:
    json.dump(list(sc.get('vinheta', [0, 0.3, 0])) if cenarios.POST_VIGNETTE else [0, 0.3, 0], fh)
if a.frames:
    frames = [int(x) - g0 + 1 for x in a.frames.split(',')]       # quadros globais -> locais
else:
    frames = list(range(1, n + 1, a.step))
if a.part:
    i, k = map(int, a.part.split('/'))
    frames = frames[i::k]
for f in frames:
    t = time.time()
    sc.frame_set(f)
    sc.render.filepath = os.path.join(od, f'{g0 + f - 1:04d}.png')
    bpy.ops.render.render(write_still=True)
    print(f'[{sid}] quadro {g0 + f - 1} ({time.time() - t:.1f}s)', flush=True)
