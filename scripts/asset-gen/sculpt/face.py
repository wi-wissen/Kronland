"""Eyes with real lids (they can blink), shared by all faces."""
import numpy as np
from sdf import *


class Eyes:
    def __init__(s, x, y, z, r, open, iris=.0262, turn=9, col=('8a4a1e', 'd98a3c', '3b1c0c'), lash=(.0030, .0026, .0006), lashcol='3a2013', lid='cf8a68', tilt=.003, look=.0035):
        s.c = (x, y, z); s.r, s.open, s.iris, s.turn, s.col, s.lash, s.lashcol, s.lid, s.tilt, s.look = r, open, iris, turn, col, lash, lashcol, lid, tilt, look

    def local(s, p):
        q = np.stack([np.abs(p[..., 0]) - s.c[0], p[..., 1] - s.c[1], p[..., 2] - s.c[2]], -1); a = np.radians(s.turn); c, n = F(np.cos(a)), F(np.sin(a))
        return np.stack([q[..., 0] * c - q[..., 2] * n, q[..., 1], q[..., 0] * n + q[..., 2] * c], -1)

    def opening(s, q):
        """< 0 inside the visible eye; rounder on top, outer corner slightly raised."""
        x = q[..., 0] / s.open[0]; y = (q[..., 1] - s.tilt * x - .001) / np.where(q[..., 1] > 0, s.open[1] * .98, s.open[1] * .84)
        return (np.sqrt(np.abs(x) ** 2.15 + np.abs(y) ** 2.0 + 1e-9) - 1) * s.open[0] * .9

    def lids(s, d, p, thick=(.0062, .0042)):
        q = s.local(p); r = np.sqrt((q ** 2).sum(-1)); o = s.opening(q); t = np.where(q[..., 1] > 0, thick[0], thick[1])
        lid = smax(np.abs(r - s.r - t * .4) - t * .7, -o, .003); lid = np.maximum(lid, -q[..., 2] - .004)
        lid = smax(lid, np.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2) - s.r, .004); d = smin(d, lid, .014)
        return np.where(q[..., 2] > -.01, smax(d, -np.maximum(r - s.r - .0005, o - .0002), .002), d)

    def paint_lids(s, c, p):
        q = s.local(p); o = s.opening(q); front = q[:, 2] > 0
        c = mix(c, hexc(s.lid), (.55 * step(.014, .004, o) * front * step(-.01, .01, q[:, 1]))[:, None])
        l = np.where(q[:, 1] > -.004, s.lash[0] + s.lash[1] * np.clip(q[:, 0] / s.open[0], 0, 1), s.lash[2])
        return mix(c, hexc(s.lashcol), (.95 * step(l + .0012, l - .0006, o) * front * (o > -.006))[:, None])

    def ball(s, p): return np.maximum(ball(np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1), s.c, s.r), s.c[2] - .008 - p[..., 2])

    def paint(s, p, n):
        sg = np.sign(p[:, 0]); q = s.local(p); k = s.iris / .0262; ix, iy = (q[:, 0] + s.look) / k, (q[:, 1] - .0005) / k
        r = np.hypot(ix, iy); a = np.arctan2(iy, ix); c = np.repeat(hexc('fbf6ee')[None], len(p), 0)
        def tint(col, t): nonlocal c; c = mix(c, col, np.clip(t, 0, 1)[:, None])
        i = hexc(s.col[0])[None] * (1 + .10 * np.sin(a * 17) + .06 * np.sin(a * 31 + 1))[:, None]
        i = mix(i, hexc(s.col[1]), (step(.006, -.018, iy) * step(.010, .018, r) * .8)[:, None])
        tint(i, step(.0262, .0250, r)); tint(hexc(s.col[2]), step(.0205, .0255, r) * step(.0262, .0255, r)); tint(hexc('140a06'), step(.0142, .0130, r))
        tint(hexc('ffffff'), step(.0064, .0052, np.hypot(ix * sg - .0085, iy - .0098))); tint(hexc('ffffff'), .7 * step(.003, .002, np.hypot(ix * sg + .0095, iy + .0105)))
        tint(hexc('9a7a78'), .6 * step(.010, .030, q[:, 1] * .0300 / s.open[1])); return c
