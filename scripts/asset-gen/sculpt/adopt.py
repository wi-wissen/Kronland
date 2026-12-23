"""Sculptures of built_*.py: export with textures painted from the sheet, and take-over of a finished figure's skin weights."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from sdf import F


def export(parts, wd, name, sheet, dbg=None):
    import bake as bk; from repaint import repaint
    m, col, nor = bk.bake(parts, 2048, 'tris', 1.0); r = lambda a: np.asarray(a, float).round(6).ravel().tolist()
    json.dump(dict(toWorld=np.eye(4).ravel().tolist(), POSITION=r(m['pos']), NORMAL=r(m['nor']), TEXCOORD_0=r(m['uv']), idx=m['idx'].ravel().tolist(), part=m['part']), open(f'{wd}/{name}.near.json', 'w'))
    for k in ('color', 'orig'): Image.fromarray(col).save(f'{wd}/{name}.{k}.png')
    Image.fromarray(nor).save(f'{wd}/{name}.normal.png'); repaint(wd, name, sheet, dbg)


class Sculpture:
    """Mesh in the metres of the skeleton, part name per vertex, weights of the nearest skin of the finished figure."""
    def __init__(s, wd, name, scale, sv, sn, W, names, cx=0.):
        d = json.load(open(f'{wd}/{name}.near.json')); v = np.array(d['POSITION'], F).reshape(-1, 3) * F(scale); n = np.array(d['NORMAL'], F).reshape(-1, 3); s.idx = np.array(d['idx']).reshape(-1, 3); s.uv = np.array(d['TEXCOORD_0'], F).reshape(-1, 2); s.names = names
        s.part = np.empty(len(v), object); s.part[s.idx.ravel()] = np.repeat(d['part'], 3); s.col, s.nrm = [np.asarray(Image.open(f'{wd}/{name}.{k}.png').convert('RGB'), F) / 255 for k in ('color', 'normal')]; off = np.array([cx, 0, 0], F); t = cKDTree(sv)
        for _ in range(12): dist, i = t.query(v + off); ok = dist < np.percentile(dist, 70); off = off + np.array([0, 0, np.median((sv[i] - v - off)[ok, 2])], F)
        s.off, s.v, s.n = off, v + off, n; key = lambda p, m: np.concatenate([p, m * .035], 1); dist, i = cKDTree(key(sv, sn)).query(key(s.v, n), k=6); k = 1 / (dist + .004); k /= k.sum(1, keepdims=True); s.w = (W[i] * k[..., None]).sum(1); print('offset to the skeleton', off.round(3), 'median gap %.3f' % np.median(dist))

    def has(s, *a): return np.isin(s.part, a)
    def one(s, m, bone): s.w[m] = 0; s.w[m, s.names.index(bone)] = 1
    def ban(s, m, bones): s.w[np.ix_(m, [s.names.index(b) for b in bones])] = 0; bad = m & (s.w.sum(1) < .05); s.w[bad] = 0; s.w[bad, s.names.index('Hips')] = 1
