"""Rocks and resource piles, built in code: every stone is a set of planes (a convex block with bevelled edges). The game mesh
is its hull with a few corners, the bevels, layers, cracks, moss and shade are painted into one shared atlas (colour + normals).
python rocks.py [size]   -> out/rocks.json, out/rocks.bin, out/rocks_color.png, out/rocks_normal.png (then rocks.mjs -> GLB)"""
import json, os, sys, numpy as np
from numba import njit, prange, set_num_threads
from scipy.spatial import ConvexHull, HalfspaceIntersection
from PIL import Image
set_num_threads(2)
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; SS = 2
N = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def rot(yaw=0, tx=0, tz=0):
    """degrees: first tilt about x and z, then turn about the vertical axis"""
    a, b, c = np.radians([yaw, tx, tz]); Y = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    X = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z

class Stone:
    """planes n·p <= d (world), mat = paint, bevel = softness of the edges"""
    def __init__(s, n, d, inside, mat, corners, bevel=.02, far=8, seed=0, weight=1., layer=None, **k):
        s.n = N(n); s.d = np.asarray(d, float); s.mat = mat; s.bevel = bevel; s.far = far; s.seed = seed; s.weight = weight; s.layer = N([0, 1, 0] if layer is None else layer); s.k = k
        P = HalfspaceIntersection(np.c_[s.n, -s.d], inside).intersections
        P = merge(P, (.03 if k.get('exact') else .09) * np.ptp(P, 0).max()); s.v = reduce(P, corners, 1 if mat == 'crag' else 2.5); s.span = np.ptp(s.v, 0)
        lo, hi = s.v.min(0), s.v.max(0); s.c = (lo + hi) / 2
def merge(P, eps):
    out = []
    for p in P:
        for q in out:
            if np.linalg.norm(p - q[0] / q[1]) < eps: q[0] += p; q[1] += 1; break
        else: out.append([p.copy(), 1])
    P = np.array([a / b for a, b in out]); return P[np.unique(ConvexHull(P).simplices)]
def reduce(P, n, foot=2.5):
    """drop the corners whose loss changes the volume least"""
    P = P.copy(); low = P[:, 1].min() + .3 * np.ptp(P[:, 1])  # the foot counts more: a stone must not taper towards the ground
    while len(P) > n:
        full = ConvexHull(P).volume; loss = [(full - ConvexHull(np.delete(P, i, 0)).volume) * (foot if P[i, 1] < low else 1) for i in range(len(P))]; P = np.delete(P, int(np.argmin(loss)), 0); P = P[np.unique(ConvexHull(P).simplices)]
    return P
def hull(P):
    """triangles, outside anticlockwise, without the buried underside"""
    h = ConvexHull(P); T = h.simplices.copy(); e = h.equations[:, :3]; g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (g * e).sum(1) < 0; T[f] = T[f][:, ::-1]; return T, e

# ---------- kinds of stones ----------
class Kit:
    def __init__(s, seed, name): s.r = np.random.default_rng(seed); s.S = []; s.name = name; s.n = 0
    def u(s, a, b): return s.r.uniform(a, b)
    def add(s, n, d, o, R, **k):
        """local planes around o, turned by R"""
        n = N(n) @ R.T; d = np.asarray(d) + n @ np.asarray(o, float); s.n += 1; s.S.append(Stone(n, d, np.asarray(o, float), seed=s.n * 7.13 + len(s.name) * 3.7, **k)); return s
    def block(s, x, z, w, h, d, yaw=0, tilt=(0, 0), y=0., bury=.26, cut=.3, wob=.12, mat='rock', corners=14, far=8, taper=.12, **k):
        """slab or block: jittered box, sides leaning in, some corners and top edges cut off"""
        R = rot(yaw, *tilt); r = s.r; J = lambda v, a=wob: np.asarray(v, float) + r.normal(0, a, 3) * [1, .7, 1]; n, D = [], []
        ay = (h + bury) / 2; oy = y + h - ay
        for v, e in (((1, taper, 0), w), ((-1, taper, 0), w), ((0, taper, 1), d), ((0, taper, -1), d)): n.append(J(v, wob * .8)); D.append(e / 2)
        n.append(J((0, 1, 0), wob * .55)); D.append(ay); n.append((0, -1, 0)); D.append(ay)
        for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):  # upright corners
            v = N([sx * d, .15, sz * w]); n.append(J(v, .06)); D.append((abs(v[0]) * w + abs(v[2]) * d) / 2 * (1 - cut * s.u(.25, .8)))
        for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # top edges
            e = w if sx else d; v = N([sx * .8, 1.0, sz * .8]); n.append(J(v, .08)); D.append(abs(v[0] + v[2]) * e / 2 + v[1] * ay - min(e, 2 * ay) * cut * s.u(.12, .5))
        return s.add(n, D, (x, oy, z), R, mat=mat, corners=corners, far=far, bevel=k.pop('bevel', .022), layer=R @ [0, 1, 0], **k)
    def crag(s, x, z, w, h, d, yaw=0, tilt=(0, 0), bury=.85, corners=14, far=8, beds=4.2):
        """broken spur of an outcrop: sides leaning in unevenly, shoulders knocked off, a slanting top with its point off the middle"""
        u = s.u; v = N([-.10 * x + tilt[0] / 90, 1, -.16 * z + tilt[1] / 90]); a = N(np.cross(rot(yaw, 0, 0) @ [0, 0, 1], v)); R = np.stack([a, v, np.cross(a, v)], 1)  # the outer spurs lean against the middle
        x *= .84; z *= .72; n, D = [], []; tx, tz = u(-.3, .3) * w, u(-.3, .3) * d; o = np.array([x, 0, z])
        P = lambda v, p: (n.append(N(v)), D.append(float(N(v) @ np.asarray(p, float))))
        for i in range(7): a = (i + u(-.28, .28)) * 2 * np.pi / 7; c = np.array([np.cos(a), 0, np.sin(a)]); r = 1 / np.hypot(c[0] / w * 2, c[2] / d * 2); P(c + [0, u(.16, .40), 0], c * r * u(.94, 1.06))
        for i in range(3): a = u(0, .7) + i * 2.2; P((np.cos(a) * u(.2, .55), 1, np.sin(a) * u(.2, .55)), (tx, h, tz))  # planes through the point
        for i in range(2): a = u(0, 6.28); c = np.array([np.cos(a) * w / 2, 0, np.sin(a) * d / 2]); P((np.cos(a), u(.5, .9), np.sin(a)), c * .62 + [0, h * u(.62, .84), 0])  # knocked-off shoulders
        n.append(np.array([0, -1., 0])); D.append(bury); n = np.array(n) @ R.T; D = np.array(D) + n @ o; s.n += 1
        s.S.append(Stone(n, D, o + R @ [tx * .3, h * .3, tz * .3], seed=s.n * 7.13 + len(s.name) * 3.7, mat='crag', corners=corners, far=far, bevel=.02, layer=R @ N([.10, 1, -.06]), beds=beds)); return s
    def round(s, x, z, w, h, d, yaw=0, y=0., bury=.22, planes=16, mat='rock', corners=16, far=9, wob=.1, bevel=.05, tilt=(0, 0), **k):
        """river boulder or lump: planes from all sides on an ellipsoid"""
        i = np.arange(planes) + .5; ph = np.arccos(1 - 2 * i / planes); th = np.pi * (1 + 5 ** .5) * i; v = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1) + s.r.normal(0, wob, (planes, 3)); v = N(v)
        a = np.array([w / 2, (h + bury) / 2, d / 2]); e = 1 / np.sqrt(((v / a) ** 2).sum(1)); n = N(v / a / a * e[:, None]); D = (n * v * e[:, None]).sum(1) * .97
        return s.add(n, D, (x, y + h - a[1], z), rot(yaw, *tilt), mat=mat, corners=corners, far=far, bevel=bevel, **k)
    def mound(s, w, h, d, mat, rim=9, **k):
        """low heap: uneven rim in the ground, shoulder, blunt top"""
        P = [(0, h, 0)]
        for q, y, m in ((1.12, -.12, rim), (.86, .025, rim), (.48, h * .86, 6)):
            for i in range(m): a = (i + s.u(-.22, .22) + (y > 0) * .5) * 2 * np.pi / m; j = q * s.u(.88, 1.06); P.append((np.cos(a) * w / 2 * j, y, np.sin(a) * d / 2 * j))
        e = np.unique(ConvexHull(np.array(P)).equations.round(5), axis=0); return s.add(e[:, :3], -e[:, 3], (0, 0, 0), np.eye(3), mat=mat, corners=24, far=9, bevel=.05, exact=True, **k)
    def crystal(s, x, z, r, h, lean=0, to=0, mat='sulfur', bury=.1, y=0., sides=5, corners=11, far=6, **k):
        """prism with an uneven point, leaning towards the direction `to`"""
        a = np.arange(sides) * 2 * np.pi / sides + s.u(0, 1); n = [(np.cos(t), -.10, np.sin(t)) for t in a]; D = [r * s.u(.85, 1.1) for _ in a]; L = h + bury
        for t in a[::2] + .4: n.append((np.cos(t), s.u(.6, .95), np.sin(t))); D.append(L / 2 * .72 + r * .1)
        n.append((.1, 1, 0)); D.append(L / 2 * .97); n.append((0, -1, 0)); D.append(L / 2); R = rot(to, 0, -lean); o = np.array([x, y, z]) + R @ [0, L / 2 - bury, 0]
        return s.add(n, D, o, R, mat=mat, corners=corners, far=far, bevel=k.pop('bevel', .008), **k)

def models():
    M = {}
    def new(name, seed): M[name] = Kit(seed, name); return M[name]
    # single boulders, about one tile wide
    k = new('boulder_slab', 3); k.block(0, 0, 1.22, .30, .84, 8, (3, -4), cut=.34, corners=16, far=9); k.block(-.10, -.04, .82, .52, .56, 22, (2, 5), cut=.42, corners=15, far=8, bury=-.2); k.block(.62, .34, .32, .17, .26, 50, corners=12, far=0, cut=.4)
    k = new('boulder_split', 5); k.block(-.29, .02, .56, .66, .74, -6, (-3, 9), cut=.42, corners=17, far=9); k.block(.30, -.03, .50, .50, .66, 7, (3, -13), cut=.42, corners=16, far=8); k.block(.04, .42, .24, .13, .20, 30, corners=11, far=0, cut=.4)
    k = new('boulder_lean', 8); k.block(-.22, 0, .50, .84, .58, 14, (4, -19), cut=.46, corners=17, far=9, taper=.2); k.block(.33, .08, .60, .40, .62, -18, (-4, 6), cut=.42, corners=16, far=8); k.block(-.52, .34, .26, .16, .24, 10, corners=11, far=0)
    k = new('boulder_round', 6); k.round(-.08, 0, 1.0, .60, .86, 10, mat='mossy', corners=22, far=10); k.round(.50, .24, .42, .27, .38, 40, mat='mossy', corners=14, far=6)
    k = new('boulder_group', 9); k.block(-.24, -.10, .56, .50, .50, 20, (5, 5), cut=.44, corners=16, far=8); k.block(.30, -.16, .44, .32, .46, -25, (0, -7), cut=.44, corners=14, far=7); k.block(.10, .30, .42, .24, .34, 5, (6, 0), cut=.42, corners=13, far=6); k.block(-.46, .32, .24, .15, .22, 60, corners=11, far=0)
    # peaks on high ridges: a broken outcrop. The foot goes deep (steep ridges fall away below it), every spur has its own height, tilt and top
    k = new('peak_tooth', 21)
    k.crag(-.12, .02, 1.30, 1.36, 1.02, 14, (3, -10), corners=18, far=12); k.crag(.50, -.06, .92, .94, .96, -28, (-4, -17), corners=15, far=9); k.crag(-.74, .16, .80, .58, .84, 38, (4, 9), corners=13, far=8); k.crag(.10, .56, 1.12, .50, .64, 6, (15, -5), corners=13, far=8); k.crag(1.04, .22, .60, .40, .66, 20, (8, -20), corners=11, far=7); k.crag(-.30, -.52, .80, .72, .58, -12, (-12, 3), corners=11, far=7)
    k = new('peak_ridge', 28)
    k.crag(-.46, .02, 1.12, .98, .96, -22, (5, 13), corners=16, far=10); k.crag(.34, -.04, 1.16, 1.26, .98, 16, (-3, 8), corners=18, far=12); k.crag(1.06, .10, .78, .56, .80, 42, (3, -14), corners=13, far=8); k.crag(-.02, .54, 1.18, .46, .66, -8, (14, 6), corners=13, far=8); k.crag(-1.10, .10, .66, .44, .70, 26, (2, 18), corners=11, far=7); k.crag(.60, -.50, .84, .62, .58, 10, (-14, 2), corners=11, far=7)
    k = new('peak_steps', 35)
    k.crag(-.42, -.02, 1.18, 1.16, 1.04, 28, (-4, 9), corners=18, far=12); k.crag(.26, .04, 1.08, .80, 1.06, -10, (4, 10), corners=15, far=9); k.crag(.94, .14, .84, .46, .86, 32, (4, 12), corners=13, far=8); k.crag(-.14, .58, 1.06, .52, .68, 46, (15, 3), corners=12, far=7); k.crag(-1.02, .14, .62, .62, .72, 4, (2, 17), corners=11, far=7)
    # small stones in the meadow and between the boulders
    k = new('rock', 14); k.block(-.10, 0, .60, .42, .50, 15, (3, 6), cut=.46, corners=16, far=8); k.block(.32, .16, .28, .20, .28, -30, corners=11, far=5, cut=.42)
    k = new('rockB', 18); k.round(-.16, -.02, .84, .52, .70, 20, corners=18, far=9, planes=13, bevel=.03); k.block(.44, .10, .42, .30, .44, 30, (0, -8), cut=.45, corners=14, far=7); k.block(.06, .46, .28, .16, .24, 0, corners=11, far=0)
    k = new('pebbles', 2)
    for x, z, w, h in ((-.06, -.03, .17, .085), (.10, .06, .12, .06)): k.round(x, z, w, h, w * .86, k.u(0, 180), bury=.03, corners=10, far=6, planes=18, bevel=.05, wob=.03, mat='pebble', weight=1.5)
    # resource piles: footprint about 1.3 tiles, all on a low mound of their own rubble
    def pile(name, seed, mound, crumbs, m=6, h=.13):
        k = new('pile_' + name, seed); k.mound(1.18, h, 1.08, mound, weight=.75)
        for i in range(m): a = i * 2 * np.pi / m + k.u(-.3, .3); q = k.u(.46, .56); w = k.u(.10, .17); k.round(np.cos(a) * q, np.sin(a) * q, w, w * .55, w * .85, k.u(0, 180), mat=crumbs, corners=7, far=0, planes=9, bevel=.02, bury=.05)
        return k
    k = pile('clay', 41, 'claymound', 'clay', 5, .15)  # fat soft lumps
    for x, z, w, h, yy in ((-.20, -.10, .50, .34, 0), (.22, -.14, .46, .30, 0), (.02, .24, .50, .28, 0), (.36, .20, .28, .20, 0), (-.38, .22, .30, .20, 0), (.02, -.02, .40, .27, .23)): k.round(x, z, w, h + .05, w * k.u(.8, .95), k.u(0, 180), y=yy, mat='clay', corners=18, far=8, planes=17, bevel=.06, bury=.05, wob=.06)
    k = pile('stone', 42, 'stonemound', 'ashlar', 4, .10)  # rough-hewn pale blocks, stacked
    q = dict(mat='ashlar', cut=.16, wob=.05, taper=.03, corners=15, far=8, bevel=.014)
    for x, z, w, h, d, a, yy in ((-.25, -.12, .42, .27, .32, 12, 0), (.22, -.17, .40, .27, .32, -8, 0), (-.08, .24, .44, .26, .30, -14, 0), (.38, .20, .30, .23, .28, 25, 0), (-.46, .22, .24, .19, .22, 40, 0), (.0, -.02, .42, .23, .31, 28, .27)): k.block(x, z, w, h, d, a, (k.u(-4, 4), k.u(-4, 4)), y=yy, bury=.04 if not yy else 0, **q)
    k = pile('iron', 43, 'ironmound', 'iron', 5, .12)  # dark jagged lumps with rust-red ore
    for x, z, w, h, d, t in ((-.20, -.08, .42, .46, .38, (4, 12)), (.20, -.14, .40, .38, .36, (-10, -14)), (.04, .24, .44, .30, .34, (14, 0)), (.40, .16, .28, .24, .28, (6, -12)), (-.44, .20, .28, .22, .26, (8, 14)), (-.02, -.40, .30, .24, .24, (-12, 0))): k.block(x, z, w, h, d, k.u(0, 90), t, mat='iron', cut=.62, wob=.16, taper=.3, corners=15, far=8, bevel=.012)
    k = pile('sulfur', 44, 'sulfurmound', 'sulfur', 4, .12)  # yellow crystals on pale grey rock
    for x, z, r, h, l, t in ((0, -.02, .125, .62, 4, 0), (.19, -.08, .095, .46, 24, 20), (-.18, -.05, .10, .50, 22, 165), (.03, .19, .095, .40, 28, 280), (-.02, -.21, .085, .40, 26, 85), (.32, .15, .07, .28, 38, 330), (-.31, .17, .075, .30, 36, 215), (-.30, -.24, .065, .24, 38, 140), (.27, -.27, .065, .25, 36, 45)): k.crystal(x, z, r, h, l, t, y=.02)
    k = pile('gold', 45, 'goldmound', 'gold', 6, .13)  # treasure of a mission: nuggets in brown rock
    for x, z, w, h, m in ((-.18, -.10, .44, .34, 'goldrock'), (.24, -.06, .36, .28, 'gold'), (.02, .24, .38, .26, 'gold'), (-.40, .20, .24, .19, 'gold'), (.38, .24, .24, .17, 'goldrock'), (-.02, .02, .26, .44, 'gold'), (.04, -.36, .28, .20, 'gold')): k.round(x, z, w, h, w * .85, k.u(0, 180), mat=m, corners=15, far=7, planes=12, bevel=.025)
    return M

# ---------- noise and shade ----------
@njit(fastmath=True)
def h3(x, y, z): n = (x * 374761393 + y * 668265263 + z * 1440662683) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
@njit(parallel=True, fastmath=True)
def noise(P, f, seed, octs):
    """value noise -1..1"""
    out = np.zeros(len(P))
    for i in prange(len(P)):
        a, F, t, w = 1., f, 0., 0.
        for o in range(octs):
            x, y, z = P[i, 0] * F + seed, P[i, 1] * F + seed * 1.7 + o * 9, P[i, 2] * F - seed; X, Y, Z = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); x -= X; y -= Y; z -= Z; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z); v = 0.
            for c in range(8): v += h3(X + (c & 1), Y + (c >> 1 & 1), Z + (c >> 2)) * (x if c & 1 else 1 - x) * (y if c & 2 else 1 - y) * (z if c & 4 else 1 - z)
            t += a * (v * 2 - 1); w += a; a *= .5; F *= 2.03
        out[i] = t / w
    return out
@njit(parallel=True, fastmath=True)
def cells(P, f, seed):
    """hewn faces: for each point the tone of its cell, a slanted height within it and how close the next cell is (1 = joint)"""
    out = np.zeros((len(P), 3))
    for i in prange(len(P)):
        x, y, z = P[i, 0] * f + seed, P[i, 1] * f + seed * 1.3, P[i, 2] * f - seed; X, Y, Z = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); a = b = 1e9; t = s = 0.
        for c in range(27):
            u, v, w = X + c % 3 - 1, Y + c // 3 % 3 - 1, Z + c // 9 - 1; p, q, r = x - u - h3(u, v, w), y - v - h3(u + 71, v, w), z - w - h3(u, v + 37, w); d = p * p + q * q + r * r
            if d < a: b = a; a = d; t = h3(u, v, w + 53) * 2 - 1; s = (p * (h3(u + 5, v, w) - .5) + q * (h3(u, v + 5, w) - .5) + r * (h3(u, v, w + 5) - .5)) / f
            elif d < b: b = d
        out[i, 0] = t; out[i, 1] = s; out[i, 2] = max(0., 1 - (np.sqrt(b) - np.sqrt(a)) * 7)
    return out
@njit(parallel=True, fastmath=True)
def shade(P, NN, own, off, pn, pd, rays, reach):
    """open sky seen from a point (0..1): the other stones and the ground close to it take light away"""
    out = np.ones(len(P)); m = len(off) - 1
    for i in prange(len(P)):
        got = 0.; tot = 0.
        for r in range(len(rays)):
            d = NN[i] * 1.02 + rays[r]; d = d / np.sqrt((d * d).sum()); o = P[i] + NN[i] * .004; t = 1e9
            if d[1] < -1e-3: t = max(0., -o[1]) / -d[1]
            for s in range(m):
                if s == own[i]: continue
                a, b, hit = -1e9, 1e9, True
                for q in range(off[s], off[s + 1]):
                    dn = d[0] * pn[q, 0] + d[1] * pn[q, 1] + d[2] * pn[q, 2]; e = pd[q] - (o[0] * pn[q, 0] + o[1] * pn[q, 1] + o[2] * pn[q, 2])
                    if abs(dn) < 1e-9:
                        if e < 0: hit = False; break
                    elif dn > 0: b = min(b, e / dn)
                    else: a = max(a, e / dn)
                    if a > b: hit = False; break
                if hit and a > 0: t = min(t, a)  # a point inside another stone is hidden; where it shows after all it stays bright
            tot += 1; got += 1 - np.exp(-t / reach)
        out[i] = got / tot
    return out
st = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
C = lambda *c: np.array(c, float)
def mix(a, b, t): return a + (b - a) * (t[:, None] if np.ndim(t) else t)

# paint per kind: dark, middle, light; layers = strength of the bands, crack, moss, lichen, speck
ROCK = dict(hewn=1., c=(C(88, 77, 64), C(146, 133, 112), C(190, 178, 154)), layers=1., crack=1., moss=.35, lichen=.5)
PAINT = dict(
    rock=ROCK, mossy={**ROCK, 'layers': .3, 'moss': .9, 'crack': .7, 'hewn': .6}, crag={**ROCK, 'moss': 0, 'lichen': .45, 'layers': 1.3, 'crack': 1.1, 'wide': .034, 'fine': 1.}, pebble=dict(c=(C(96, 86, 72), C(134, 122, 104), C(164, 152, 132)), lichen=0),
    clay=dict(c=(C(128, 52, 24), C(206, 100, 48), C(240, 156, 92)), smear=1.), claymound=dict(c=(C(104, 48, 26), C(164, 82, 44), C(200, 116, 68)), smear=.6),
    ashlar=dict(hewn=.5, c=(C(134, 124, 108), C(206, 198, 180), C(244, 238, 222)), chisel=1., crack=.5), stonemound=dict(c=(C(110, 100, 86), C(166, 156, 138), C(204, 196, 178)), grain=1.),
    iron=dict(hewn=.8, c=(C(36, 35, 42), C(74, 73, 84), C(126, 126, 142)), crack=.5, ore=1.), ironmound=dict(c=(C(46, 38, 36), C(82, 66, 60), C(120, 96, 84)), grain=1., ore=.3),
    sulfur=dict(c=(C(176, 128, 14), C(238, 204, 36), C(255, 246, 138)), crystal=1.), sulfurmound=dict(c=(C(92, 86, 62), C(158, 148, 104), C(206, 194, 130)), grain=1., dust=1.),
    gold=dict(c=(C(150, 92, 16), C(236, 176, 48), C(255, 232, 138)), smear=.4), goldrock=dict(c=(C(66, 48, 32), C(112, 86, 58), C(152, 124, 88)), crack=.6, vein=1.), goldmound=dict(c=(C(70, 50, 30), C(118, 88, 54), C(156, 122, 80)), grain=1.))
MOSS = (C(56, 62, 28), C(100, 106, 48), C(146, 146, 76))

def surface(s, P, g):
    """bevelled normal, edge wear, relief height and colour of stone s at points P (g: flat normal of the mesh)"""
    m = PAINT[s.mat]; sd = s.seed; bump = lambda Q: relief(s, m, Q)[0]
    wob = noise(P, 9, sd + 5, 2); b = s.bevel * (1 + .55 * wob)
    e = (P @ s.n.T - s.d) / b[:, None]; e -= e.max(1, keepdims=True); w = np.exp(e); w /= w.sum(1, keepdims=True); n = N(w @ s.n)
    s.side = 1 - st(.6, .88, np.abs(n @ s.layer))  # joints only show on the sides of the beds
    face = w.argmax(1); edge = 1 - st(.55, .97, w.max(1))
    h, L = relief(s, m, P); eps = .006; G = np.stack([bump(P + np.eye(3)[i] * eps) - bump(P - np.eye(3)[i] * eps) for i in range(3)], 1) / (2 * eps); G -= (G * n).sum(1, keepdims=True) * n; G *= np.minimum(1, 1.1 / (np.linalg.norm(G, axis=1, keepdims=True) + 1e-9)); nn = N(n - G)
    return n, nn, edge, face, L
def relief(s, m, P):
    sd = s.seed; L = {}; size = max(s.span[0], s.span[2]); z = np.zeros(len(P)); h = noise(P, 7, sd, 3) * .010
    if m.get('hewn'):
        q = P + np.stack([noise(P, 5, sd + 50 + i, 2) for i in range(3)], 1) * .035; c = cells(q * [1, 1.5, 1], s.k.get('beds', 5.) * .8, sd); L['cell'] = c[:, 0] * m['hewn']; L['chip'] = c[:, 2] * m['hewn']; h = h + (c[:, 1] * .55 - c[:, 2] * .006) * m['hewn']
    if m.get('layers'):  # bedding: flat steps with dark joints, like the cliff faces
        q = (P @ s.layer + noise(P, 2.2, sd + 1, 2) * .05) * s.k.get('beds', 5.) + sd; f = q - np.floor(q); i = np.floor(q); show = st(-.25, .25, noise(np.stack([i * 3.1, P[:, 0] * 2.3 + sd, P[:, 2] * 2.3], 1), 1., 3, 1)); L['joint'] = (1 - st(.0, m.get('wide', .024) * 1.25 * s.k.get('beds', 5.), np.minimum(f, 1 - f))) * show * s.side * m['layers']; L['band'] = (np.sin(i * 12.9 + sd) * .5) * m['layers']; h = h - L['joint'] * .016 + f * .05 / s.k.get('beds', 5.) * m['layers']
    if m.get('crack'):
        c = z.copy()
        for j in range(3):
            r = np.random.default_rng(int(sd * 100) + j); a = N(r.normal(0, 1, 3) * [1, .35, 1]); d = np.abs((P - s.c) @ a - r.uniform(-.25, .25) * size + noise(P, 6, sd + j * 3, 2) * .045); mask = st(.05, .4, noise(P, 2.4, sd + 20 + j, 1)); c = np.maximum(c, (1 - st(.004, m.get('wide', .020), d)) * mask)
        L['crack'] = c * m['crack']; h = h - L['crack'] * .020
    if m.get('fine'):  # peaks are seen from close by at up to twice their size: thin laminae and hairline cracks between the beds
        q = (P @ s.layer + noise(P, 3.5, sd + 90, 2) * .035) * 26; g = noise(np.stack([np.floor(q) * 5.7, P[:, 0] * 1.6 + sd, P[:, 2] * 1.6], 1), 1., 8, 1); L['lam'] = np.clip(g * 1.5, -1, 1) * s.side * m['fine']; h = h + L['lam'] * .007
        a = cells((P + np.stack([noise(P, 4, sd + 92 + i, 2) for i in range(3)], 1) * .05) * [1, .8, 1], 5.5, sd + 9); L['hair'] = a[:, 2] * st(-.05, .3, noise(P, 2.2, sd + 95, 1)) * m['fine']; h = h - L['hair'] * .010
    if m.get('moss'):
        t = noise(P, 3.2, sd + 40, 3); t = t + noise(P, 26, sd + 41, 2) * .22; L['mossn'] = t; k = st(.10, .26, t); h = h + k * .008 * m['moss'] + noise(P, 34, sd, 2) * .004 * k * m['moss']
    if m.get('smear'): L['smear'] = noise(P * [1, 2.4, 1], 8, sd + 3, 3); h = h + L['smear'] * .014 * m['smear']
    if m.get('chisel'): L['chisel'] = noise(P * [1, 3, 1], 16, sd + 3, 2); h = h + L['chisel'] * .007
    if m.get('grain'): L['grain'] = noise(P, 13, sd + 3, 3); h = h + L['grain'] * .024
    if m.get('ore'): L['ore'] = st(.06, .16, noise(P, 4.6, sd + 60, 2) + (m['ore'] - 1) * .3); h = h + L['ore'] * .012 + noise(P, 26, sd, 1) * .005 * L['ore']
    if m.get('vein'): L['ore'] = 1 - st(.0, .06, np.abs(noise(P, 4, sd + 60, 2)))
    return h, L
def colour(s, P, n, nn, edge, face, L, ao, own_y):
    m = PAINT[s.mat]; d, c, l = m['c']; sd = s.seed; up = n[:, 1]; hgt = np.clip((P[:, 1] - own_y[0]) / (own_y[1] - own_y[0]), 0, 1); rf = np.random.default_rng(int(sd * 50)).uniform(-1, 1, len(s.n) + 1)[face]
    brush = noise(P * [1, 1.6, 1], 6, sd + 11, 3); fine = noise(P, 30, sd + 12, 2)
    v = .30 + .40 * st(-.1, .95, up) + .20 * (hgt - .5) + rf * .07 + brush * .16 + fine * .05 + L.get('band', 0) * .16 + L.get('cell', 0) * .09 - L.get('chip', 0) * .07  # light from above, dark foot, each face its own tone
    if 'lam' in L: v += L['lam'] * .17 - L['hair'] * .20 + L.get('band', 0) * .12 + noise(P, 44, sd + 13, 1) * .07
    if m.get('smear'): v += L['smear'] * .16
    if m.get('chisel'): v += L['chisel'] * .10
    if m.get('grain'): v += L['grain'] * .30
    if m.get('crystal'): v = .34 + .30 * rf + .34 * (hgt - .4) + brush * .06 + .12 * up
    v += edge * (.26 if m.get('crystal') else .20) * st(-.3, .5, up + noise(P, 11, sd + 9, 2) * .6)  # worn bright edges
    v = np.clip(v, 0, 1); col = np.where((v < .5)[:, None], mix(d, c, v * 2), mix(c, l, v * 2 - 1))
    if s.mat in ('rock', 'mossy', 'pebble', 'crag'):  # warm and cool patches as in the ground texture
        t = noise(P, 2.6, sd + 30, 2); col = col * (1 + t[:, None] * C(.05, .0, -.07))
        k = st(.24, .34, noise(P, 5.5, sd + 70, 3) - .1 * (1 - up)) * m['lichen']; col = mix(col, C(188, 146, 72) * (.75 + .5 * v[:, None]), k * .75)
    if m.get('ore'): o = L['ore'] * (1 if m['ore'] == 1 else .7); col = mix(col, np.where((v < .5)[:, None], mix(C(96, 28, 14), C(172, 60, 30), v * 2), mix(C(172, 60, 30), C(228, 122, 66), v * 2 - 1)), o)
    if m.get('vein'): col = mix(col, C(250, 200, 80), L['ore'] * .9)
    if m.get('dust'): col = mix(col, C(236, 208, 60) * (.7 + .5 * v[:, None]), st(-.05, .3, noise(P, 5, sd + 80, 2) + .1) * .75)
    if 'joint' in L: col = mix(col, d * .62, L['joint'] * .75)
    if 'crack' in L: col = mix(col, d * .50, L['crack'] * .9)
    if m.get('moss'):
        k = st(.08, .30, L['mossn'] + (m['moss'] - 1) * .32 + (up - .75) * .55 + .12); q = np.clip(.45 + noise(P, 24, sd + 2, 2) * .35 + brush * .3 + (up - .6) * .4, 0, 1); col = mix(col, np.where((q < .5)[:, None], mix(MOSS[0], MOSS[1], q * 2), mix(MOSS[1], MOSS[2], q * 2 - 1)), k * .85)
        foot = 1 - st(.0, .15, P[:, 1] + noise(P, 6, sd + 4, 2) * .07); col = mix(col, MOSS[0] * 1.05 if s.mat == 'mossy' else C(84, 76, 50), foot * .6)
    if m.get('crystal'): return col * (.62 + .38 * ao[:, None]) + (1 - ao[:, None]) * C(26, 8, -6)
    a = np.clip(ao * 1.12, 0, 1)[:, None]; return col * mix(C(.40, .34, .32), C(1, 1, 1), a[:, 0] ** .9)

# ---------- atlas ----------
def chart(V, T):
    """squarest chart in which no face is squashed (three rim corners on one side of the square)"""
    best = (-1, None)
    for p, spread in ((14, 8), (6, 8), (14, 2.5), (6, 2.5), (3, 2.5), (3, 1), (2, 1)):
        U = unfold(V, T, p, spread); a, b = U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]; g = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); k = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / g
        best = max(best, (min(k.min() / np.median(k), .08), U), key=lambda b: b[0])
        if best[0] >= .08: break
    return best[-1]
def unfold(V, T, p, spread):
    """the whole stone as one chart: the open rim lies on a rounded square, the corners inside settle by mean value weights (never folds over)"""
    nxt = {}; E = {(a, b) for t in T for a, b in zip(t, np.roll(t, -1))}
    for a, b in E:
        if (b, a) not in E: assert a not in nxt, 'rim touches itself'; nxt[a] = b
    assert nxt, 'no rim'; loop = [min(nxt)]
    while nxt[loop[-1]] != loop[0]: loop.append(nxt[loop[-1]])
    assert len(loop) == len(nxt), 'more than one rim'
    P = V[loop]; l = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); l = np.maximum(l, l.mean() * .35); t = np.concatenate([[0], np.cumsum(l)[:-1]]) / l.sum() * 2 * np.pi; m = len(t)
    if m > 4:  # four of the rim corners go into the corners of the square, the others spread between them
        off = min(np.linspace(0, np.pi / 2, 24), key=lambda o: sum(np.abs((t + o - k * np.pi / 2 - np.pi / 4 + np.pi) % (2 * np.pi) - np.pi).min() ** 2 for k in range(4))); t = np.sort((t + off) % (2 * np.pi)); sh = int(np.argmin((np.concatenate([[0], np.cumsum(l)[:-1]]) / l.sum() * 2 * np.pi + off) % (2 * np.pi))); loop = loop[sh:] + loop[:sh]
        q = [int(np.abs(t - k * np.pi / 2 - np.pi / 4).argmin()) for k in range(4)]
        if len(set(q)) == 4: c = [np.pi / 4 + k * np.pi / 2 for k in range(4)]; t = np.interp(np.arange(m), [q[3] - m] + q + [q[0] + m], [c[3] - 2 * np.pi] + c + [c[0] + 2 * np.pi])
    x, y = np.cos(t), np.sin(t); r = (np.abs(x) ** p + np.abs(y) ** p) ** (-1 / p)
    n = len(V); A = np.zeros((n, n)); R = np.zeros((n, 2)); rim = np.zeros(n, bool); rim[loop] = True; R[loop] = np.stack([x * r, y * r], 1)
    for t in T:
        for k in range(3):
            i, j, m = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; e, f = V[j] - V[i], V[m] - V[i]; le, lf = np.linalg.norm(e), np.linalg.norm(f); h = np.tan(np.arccos(np.clip(e @ f / le / lf, -1, 1)) / 2); A[i, j] += h / le; A[i, m] += h / lf
    used = np.zeros(n, bool); used[T] = True; A[rim] = 0; i, j = np.nonzero(A); a, b = np.minimum(V[i, 1], V[j, 1]), np.maximum(V[i, 1], V[j, 1]); far = np.linalg.norm(V[i] - V[j], axis=1) * (.4 + .6 * np.where(b <= 0, 0, np.clip(b / np.maximum(b - a, 1e-6), 0, 1)))
    A0 = A.copy()
    for _ in range(40):  # even out the size of the faces, the buried part gets little room
        L = np.diag(A.sum(1) + rim + ~used) - A; U = np.linalg.solve(L, R); q = np.linalg.norm(U[i] - U[j], axis=1) / far; A[i, j] = np.clip(A[i, j] * np.clip(q / np.median(q), .5, 2) ** .6, A0[i, j] / spread, A0[i, j] * spread)
    lo, hi = U[used].min(0), U[used].max(0); return (U - lo) / (hi - lo)
def pack(sides, size, pad):
    o = np.argsort(-sides)
    def fit(f):
        x = y = row = 0; pos = np.zeros((len(sides), 3))
        for i in o:
            w = int(sides[i] * f) + 2 * pad
            if x + w > size: x = 0; y += row; row = 0
            if y + w > size or w > size: return None
            pos[i] = x + pad, y + pad, w - 2 * pad; x += w; row = max(row, w)
        return pos
    lo, hi = 1., 4000.
    for _ in range(40): f = (lo + hi) / 2; lo, hi = (f, hi) if fit(f) is not None else (lo, f)
    return fit(lo), lo

def main():
    M = models(); S = [(n, s) for n, k in M.items() for s in k.S]; geo = []; SW = 24  # strip for plain colours at the bottom
    for name, s in S:
        T, e = hull(s.v)
        for lim in (-.6, -.75, -.9, -.45, -.3, -.15):
            try: K = T[e[:, 1] > lim]; s.uv = chart(s.v, K); break
            except AssertionError: continue
        else: raise SystemExit(f'{name}: no single rim')
        T = K
        g = np.cross(s.v[T[:, 1]] - s.v[T[:, 0]], s.v[T[:, 2]] - s.v[T[:, 0]]); vis = s.v[T][:, :, 1].max(1) > 0; vn = np.zeros_like(s.v)
        for j in range(3): np.add.at(vn, T[:, j], g)
        s.vn = N(vn); s.T = T; s.area = np.linalg.norm(g, axis=1)[vis].sum() / 2
        a = s.uv[T]; flip = ((a[:, 1] - a[:, 0])[:, 0] * (a[:, 2] - a[:, 0])[:, 1] - (a[:, 1] - a[:, 0])[:, 1] * (a[:, 2] - a[:, 0])[:, 0]); s.flips = min((flip > 1e-6).sum(), (flip < -1e-6).sum())
        if s.flips: print('  flipped in the atlas:', name, s.flips, 'of', len(T))
    A = SIZE * SS; pos, f = pack(np.array([np.sqrt(s.area) * s.weight * (1.05 if n.startswith('peak') else .9 if n.startswith('pile') else .95) for n, s in S]), A - SW * SS, 3 * SS); print('texels per tile', round(f / SS))
    col = np.zeros((A, A, 3)); nor = np.full((A, A, 3), [.5, .5, 1.]); mask = np.zeros((A, A), bool); rays = N(np.random.default_rng(1).normal(0, 1, (40, 3)))
    for name in M:
        ids = [i for i, (n, _) in enumerate(S) if n == name]; st_ = [S[i][1] for i in ids]; eq = [ConvexHull(s.v).equations for s in st_]; off = np.cumsum([0] + [len(e) for e in eq]); pn = np.concatenate(eq)[:, :3].copy(); pd = -np.concatenate(eq)[:, 3]  # the meshes as drawn cast the shade
        for j, i in enumerate(ids):
            s = st_[j]; x0, y0, w = pos[i]; s.px = s.uv * w + [x0, y0]; F = s.v; PP, GG, NN_, XY, TB = [], [], [], [], []
            for t in s.T:
                a, b, c = s.px[t]; lo = np.floor(np.minimum(np.minimum(a, b), c) - 1).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c) + 1).astype(int); X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); q = np.stack([X.ravel(), Y.ravel()], 1) + .5
                D = np.linalg.det([b - a, c - a]);
                assert abs(D) > .5, f'{name}: squashed face in the atlas'
                v = ((q - a)[:, 0] * (c - a)[1] - (q - a)[:, 1] * (c - a)[0]) / D; u = ((b - a)[0] * (q - a)[:, 1] - (b - a)[1] * (q - a)[:, 0]) / D; ok = (v >= -.002) & (u >= -.002) & (u + v <= 1.002); B = np.stack([1 - u - v, v, u], 1)[ok]
                P = B @ F[t]; n = N(B @ s.vn[t]); e0, e1 = F[t[1]] - F[t[0]], F[t[2]] - F[t[0]]; g = N(np.cross(e0, e1)); u0, u1 = (b - a), (c - a); q1 = np.cross(e1, n); q0 = np.cross(n, e0)
                PP.append(P); GG.append(np.repeat(g[None], len(P), 0)); NN_.append(n); XY.append(q[ok] - .5); TB.append(np.stack([q1 * u0[0] + q0 * u1[0], q1 * u0[1] + q0 * u1[1], np.zeros_like(n)], 1))
            P, g, n, XY, TB = map(np.concatenate, (PP, GG, NN_, XY, TB)); XY = XY.astype(int); k = np.sqrt(np.maximum((TB[:, 0] ** 2).sum(1), (TB[:, 1] ** 2).sum(1)))[:, None]; TB[:, 0] /= k; TB[:, 1] /= k; TB[:, 2] = n
            fn, nn, edge, face, L = surface(s, P, g); ao = shade(P, fn, np.full(len(P), j), off, pn, pd, rays, .16 if name.startswith('pile') else .30 if name.startswith('boulder') else .5 if name.startswith('peak') else .15)
            col[XY[:, 1], XY[:, 0]] = np.clip(colour(s, P, fn, nn, edge, face, L, ao, (max(0, s.v[:, 1].min()), s.v[:, 1].max())), 0, 255)
            q = np.linalg.solve(np.transpose(TB, (0, 2, 1)), nn[:, :, None])[:, :, 0]; q[:, 1] *= -1; q[:, 2] = np.maximum(q[:, 2], .05); nor[XY[:, 1], XY[:, 0]] = N(q) * .5 + .5; mask[XY[:, 1], XY[:, 0]] = True
    sw = [C(196, 96, 46), C(93, 107, 128), C(47, 59, 85), C(226, 194, 28), C(232, 177, 58)]; y = A - SW * SS
    for i, c in enumerate(sw): col[y:, i * SW * SS:(i + 1) * SW * SS] = c; mask[y:, i * SW * SS:(i + 1) * SW * SS] = True
    # grow the charts into the gaps, then halve
    from scipy.ndimage import distance_transform_edt as edt
    ix = edt(~mask, return_distances=False, return_indices=True); col = col[ix[0], ix[1]]; nor = nor[ix[0], ix[1]]; half = lambda a: a.reshape(SIZE, SS, SIZE, SS, 3).mean((1, 3)); nh = N(half(nor) * 2 - 1) * .5 + .5
    os.makedirs(OUT, exist_ok=True); Image.fromarray((half(col) + .5).astype(np.uint8)).save(f'{OUT}/rocks_color.png'); Image.fromarray((nh * 255 + .5).astype(np.uint8)).save(f'{OUT}/rocks_normal.png'); print('atlas used', round(mask.mean(), 2))
    # meshes: near and far share corners, normals and atlas
    J, buf, at = [], [], 0
    for name in M:
        for lod in (0,) if name.startswith(('pile', 'pebbles')) else (0, 1):
            V, NO, U, I, base = [], [], [], [], 0
            for n, s in S:
                if n != name: continue
                if lod == 0: T = s.T; use = np.unique(T)
                else:
                    if not s.far: continue
                    v = reduce(s.v, s.far, 1 if s.mat == 'crag' else 2.5); idx = np.array([np.abs(s.v - p).sum(1).argmin() for p in v]); h, e = hull(s.v[idx]); keep = e[:, 1] > -.6; T = idx[h[keep]]; use = np.unique(T)
                re = np.full(len(s.v), -1); re[use] = np.arange(len(use)) + base; V.append(s.v[use]); NO.append(s.vn[use]); U.append(s.px[use] / A); I.append(re[T]); base += len(use)
            V, NO, U, I = map(np.concatenate, (V, NO, U, I)); b = [np.float32(V).tobytes(), np.float32(NO).tobytes(), np.float32(U).tobytes(), np.uint32(I).tobytes()]; J.append(dict(name=name + ('_far' if lod else ''), at=at, n=len(V), tris=len(I))); buf += b; at += sum(map(len, b))
            print(f'{J[-1]["name"]:20s} {len(I):4d} tris {len(V):4d} corners  {np.ptp(V[:, 0]):.2f} x {V[:, 1].max():.2f} x {np.ptp(V[:, 2]):.2f}')
    open(f'{OUT}/rocks.bin', 'wb').write(b''.join(buf)); json.dump(J, open(f'{OUT}/rocks.json', 'w'))
main()
