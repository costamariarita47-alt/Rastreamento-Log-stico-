"""Montagem final: junta os quadros renderizados de cada plano na ordem do roteiro e aplica as
transições observadas no original (clarões brancos, fades para preto e desfoque de entrada).
Uso: python3 montar.py <dir_render> <dir_saida> [escala]"""
import math
import os
import sys
import json
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roteiro import SHOTS, TOTAL, white, black, blur

def shot_for(g):
    for sid, a, b, *_ in SHOTS:
        if a <= g <= b:
            return sid
    raise KeyError(g)


_VCACHE = {}


def vignette_mask(sid, rdir, w, h):
    """Mesma vinheta das cenas (3 gradientes presos à tela), como fator de transmissão (linear)."""
    key = (sid, w, h)
    if key in _VCACHE:
        return _VCACHE[key]
    p = os.path.join(rdir, sid, 'vinheta.json')
    strength, top, side = json.load(open(p)) if os.path.exists(p) else (0, 0.3, 0)
    ys = (np.arange(h)[::-1] + 0.5) / h * 16.0 - 8.0          # z da tela, de cima para baixo
    xs = (np.arange(w) + 0.5) / w * 9.0 - 4.5
    t = (ys + 8.5) / 17.0
    a1 = strength * np.clip(1 - t / top, 0, 1)
    a2 = strength * np.clip((t - (1 - top)) / top, 0, 1)
    X, Z = np.meshgrid(xs, ys)
    u, v = (X + 4.7) / 9.4, (Z + 8.2) / 16.4
    d = 2 * np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    a3 = side * np.clip((d - 0.6) / 0.4, 0, 1)
    trans = ((1 - a1) * (1 - a2))[:, None] * (1 - a3)
    _VCACHE[key] = trans[..., None].astype(np.float32)
    return _VCACHE[key]


def to_lin(a):
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055) * 255.0


def main(rdir, odir, scale=1.0):
    os.makedirs(odir, exist_ok=True)
    for g in range(TOTAL):
        sid = shot_for(g)
        im = Image.open(os.path.join(rdir, sid, f'{g:04d}.png')).convert('RGB')
        vm = vignette_mask(sid, rdir, im.width, im.height)
        if vm.min() < 0.999:
            im = Image.fromarray(to_srgb(to_lin(np.asarray(im).astype(np.float32)) * vm).astype(np.uint8))
        if scale != 1.0:
            im = im.resize((int(im.width * scale) // 2 * 2, int(im.height * scale) // 2 * 2), Image.LANCZOS)
        b = blur(g)
        if b > 0.5:
            r = max(1, int(b * im.width / 1080))
            arr = np.asarray(im).astype(np.float32)
            k = np.ones(2 * r + 1, np.float32) / (2 * r + 1)
            arr = np.apply_along_axis(lambda m: np.convolve(np.pad(m, r, mode='edge'), k, 'valid'), 1, arr)
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        arr = np.asarray(im).astype(np.float32)
        w = white(g)
        if w > 0:
            arr = arr * (1 - w) + np.array([255, 248, 232], np.float32) * w
        bk = black(g)
        if bk > 0:
            arr = arr * (1 - bk)
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(odir, f'{g:04d}.png'), compress_level=1)
        if g % 100 == 0:
            print('montado', g, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
