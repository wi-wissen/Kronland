"""Small sculpting kit: shapes as signed distance fields on a grid (Y up, figure looks to +Z).

A Part is one closed piece (head, shirt, hammer ...): a distance grid, a colour function and skin weights.
Marching cubes turns it into a dense mesh; low-poly meshes and textures are derived from the same field (bake.py).
"""
import os
import numpy as np
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes

F = np.float32
Q = float(os.environ.get('Q', 1))  # > 1: coarser cells for quick previews
V = lambda *a: np.array(a, F)


def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * F(0.25)


def smax(a, b, k): return -smin(-a, -b, k)
def mix(a, b, t): return a + (b - a) * t
def step(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def rot(ax=0, ay=0, az=0):
    """Rotation matrix from degrees (X, then Y, then Z)."""
    a, b, c = np.radians([ax, ay, az])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (Z @ Y @ X).astype(F)


def frame(axis, up=(0, 0, 1)):
    """Matrix whose rows are x, y (= axis), z of a local frame."""
    y = np.asarray(axis, float); y = y / np.linalg.norm(y)
    x = np.cross(y, up); x /= np.linalg.norm(x)
    return np.array([x, y, np.cross(x, y)], F)


def loc(p, c, R=None):
    q = p - np.asarray(c, F)
    return q if R is None else q @ np.asarray(R, F).T  # R rows = local axes


# ---- primitives, p = (..., 3) -------------------------------------------------------------------
def ell(p, c, r, R=None):
    q = loc(p, c, R); r = np.asarray(r, F)
    k0 = np.sqrt(((q / r) ** 2).sum(-1)); k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def ball(p, c, r): return np.sqrt(((p - np.asarray(c, F)) ** 2).sum(-1)) - r


def seg(p, a, b):
    """Distance to segment and parameter 0..1."""
    a = np.asarray(a, F); d = np.asarray(b, F) - a
    q = p - a; t = np.clip((q @ d) / max(float(d @ d), 1e-12), 0, 1)
    return np.sqrt(((q - t[..., None] * d) ** 2).sum(-1)), t


def cone(p, a, b, ra, rb):
    d, t = seg(p, a, b)
    return d - (ra + (rb - ra) * t)


def tube(p, pts, rad, k=0.0):
    """Polyline tube with radius per point."""
    out = None
    for i in range(len(pts) - 1):
        d = cone(p, pts[i], pts[i + 1], rad[i], rad[i + 1])
        out = d if out is None else smin(out, d, k)
    return out


def box(p, c, half, r=0.0, R=None):
    q = np.abs(loc(p, c, R)) - (np.asarray(half, F) - r)
    return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r


def cyl(p, a, b, r, rnd=0.0):
    a = np.asarray(a, F); d = np.asarray(b, F) - a; L = float(np.linalg.norm(d)); d = d / L
    q = p - a; y = q @ d; rad = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0))
    dx = rad - (r - rnd); dy = np.abs(y - L / 2) - (L / 2 - rnd)
    return np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) + np.minimum(np.maximum(dx, dy), 0) - rnd


def torus(p, c, R0, r0, R=None, sy=1.0):
    q = loc(p, c, R)
    d = np.sqrt(q[..., 0] ** 2 + q[..., 2] ** 2) - R0
    return np.sqrt(d * d + (q[..., 1] / sy) ** 2) - r0


def bez(ctrl, n):
    """Points on a smooth curve through the control points (Catmull-Rom)."""
    c = np.asarray(ctrl, float); c = np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]])
    out = []
    for u in np.linspace(0, len(c) - 3, n):
        i = min(int(u), len(c) - 4); t = u - i
        p0, p1, p2, p3 = c[i:i + 4]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.array(out, F)


def noise(p, freq, seed=0):
    """Cheap smooth value noise from sines, about -1..1."""
    rng = np.random.RandomState(seed); s = 0
    for _ in range(5):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        e = rng.normal(size=3); e /= np.linalg.norm(e)
        s = s + np.sin((p @ d.astype(F)) * F(freq * rng.uniform(.7, 1.4)) + rng.uniform(0, 6) + F(1.5) * np.sin((p @ e.astype(F)) * F(freq * .6)))
    return s / 5


class Part:
    """sdf(p) on a box lo..hi with cell h. color(p, n) -> rgb 0..1 (sRGB). detail(p) = fine relief, only in the normal map."""
    def __init__(s, name, lo, hi, h, sdf, color, weights, tris=300, game=60, detail=None, uv=1.0, gloss=0.0, fine=None):
        h = h * Q
        s.name, s.h, s.color, s.weights, s.tris, s.game, s.detail, s.uv, s.gloss, s.fine = name, h, color, weights, tris, game, detail, uv, gloss, fine
        s.lo = np.asarray(lo, F); n = np.ceil((np.asarray(hi) - lo) / h).astype(int) + 1
        ax = [s.lo[i] + np.arange(n[i], dtype=F) * F(h) for i in range(3)]
        g = np.empty(n, F)
        for i in range(0, n[0], 24):  # slabs keep memory small
            P = np.stack(np.meshgrid(ax[0][i:i + 24], ax[1], ax[2], indexing='ij'), -1).astype(F)
            g[i:i + 24] = sdf(P)
        s.g = g

    def mesh(s):
        v, f, n, _ = marching_cubes(np.pad(s.g, 1, constant_values=s.h), 0.0, spacing=(s.h,) * 3)
        return (v + s.lo - s.h).astype(F), f[:, ::-1]

    def at(s, p):
        return map_coordinates(s.g, ((p - s.lo) / s.h).T, order=1, mode='nearest')

    def normal(s, p, e=None, detail=False):
        e = e or s.h * 1.2; n = np.empty_like(p)
        f = (lambda q: s.at(q) - s.detail(q)) if detail and s.detail else s.at
        for i in range(3):
            d = np.zeros(3, F); d[i] = e
            n[:, i] = f(p + d) - f(p - d)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def project(s, p, it=4):
        for _ in range(it): p = p - s.normal(p) * s.at(p)[:, None]
        return p
