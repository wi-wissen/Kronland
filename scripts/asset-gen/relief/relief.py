"""Relief, light mask and corner shade for finished buildings, measured on the built shapes themselves.

usage: python relief.py <work folder of unpack.mjs> name[:tiles]…        (tiles: size of one model unit in the game)

For every texel of the picture atlas rays feel the surface around its place (a small height picture of the real shape), so edges of
tiles, boards and stones become round and gaps between them become grooves in the normal map. Painted grain and joints join in with
their brightness. Every tile and stone is tilted a little on its own, so that a roof or wall breaks the light into many tones.
Writes <name>_color.png, <name>_normal.png and <name>_mask.png (red: gives light, green: roughness, blue: metal) for pack.mjs.
"""
import json
import os
import sys
import time

import numba as nb
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from PIL import Image

LUM = np.array([.3, .59, .11], np.float32)
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Scene:
    def __init__(self, tris):
        self.s = rtcs.EmbreeScene()
        TriangleMesh(self.s, tris.astype(np.float32))

    def far(self, o, d, reach):
        """distance to the first hit, reach where there is none"""
        r = self.s.run(o.astype(np.float32), d.astype(np.float32), dists=np.full(len(o), reach, np.float32), output=1)
        return np.where(r['primID'] >= 0, r['tfar'], reach), r['primID']


@nb.njit(cache=True)
def raster(uv, w, h, pad):
    """triangle and corner weights of every texel; a rim of pad texels round each island belongs to its nearest triangle"""
    I = np.full((h, w), -1, np.int32)
    W = np.zeros((h, w, 2), np.float32)
    D = np.full((h, w), 1e9, np.float32)
    for f in range(len(uv)):
        a, b, c = uv[f, 0], uv[f, 1], uv[f, 2]
        den = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(den) < 1e-7:
            continue
        l0 = np.sqrt((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) / abs(den)
        l1 = np.sqrt((c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2) / abs(den)
        l2 = np.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) / abs(den)
        for y in range(max(0, int(min(a[1], b[1], c[1]) - pad)), min(h, int(max(a[1], b[1], c[1]) + pad) + 1)):
            for x in range(max(0, int(min(a[0], b[0], c[0]) - pad)), min(w, int(max(a[0], b[0], c[0]) + pad) + 1)):
                px, py = x + .5, y + .5
                w1 = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / den
                w2 = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / den
                w0 = 1 - w1 - w2
                d = max(0., max(-w0 / l0, -w1 / l1, -w2 / l2))
                if d < pad and d < D[y, x]:
                    D[y, x] = d
                    I[y, x] = f
                    W[y, x, 0] = w1
                    W[y, x, 1] = w2
    return I, W


def islands(key):
    """connected triangles; key: n x 3 whole numbers, one per corner. returns the island of every triangle"""
    _, k = np.unique(key.reshape(-1), return_inverse=True)
    k = k.reshape(-1, 3)
    par = np.arange(k.max() + 1)

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, c in k:
        a = find(a)
        par[find(b)] = a
        par[find(c)] = a
    return np.unique([find(a) for a in k[:, 0]], return_inverse=True)[1]


def fill(img, there):
    """spread colours into the gaps between the islands"""
    lv = [(img * there[..., None], there.astype(np.float32))]
    half = lambda x: x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]
    while lv[-1][0].shape[0] > 1:
        lv.append((half(lv[-1][0]), half(lv[-1][1])))
    o = None
    for a, c in lv[::-1]:
        v = a / np.maximum(c, 1e-6)[..., None]
        o = v if o is None else np.where((c > 1e-6)[..., None], v, np.repeat(np.repeat(o, 2, 0), 2, 1))
    return o


def disc(n, seed=0.):
    """n places spread evenly over the unit disc"""
    k = np.arange(n)
    r, a = np.sqrt((k + .5) / n), k * 2.399963 + seed
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


class Level:
    """one detail level as unpacked"""
    def __init__(self, path):
        self.meta = json.load(open(path + '.json'))
        v = np.fromfile(path + '.bin', '<f4').reshape(-1, 3, 8).astype(np.float64)
        self.P, self.N, self.uv = v[..., :3], unit(v[..., 3:6]), v[..., 6:8]
        self.part = np.repeat(np.arange(len(self.meta['meshes'])), [m['count'] // 3 for m in self.meta['meshes']])
        self.moving = self.part != int(np.argmax([m['count'] for m in self.meta['meshes']]))
        load = lambda s: np.asarray(Image.open(f'{path}_{s}.jpg').convert('RGB')).astype(np.float32)
        self.color = load('color') if self.meta['color'] else None
        self.normal = load('normal') if self.meta['normal'] else None

    def texels(self, w, h, pad):
        """place, normal, triangle of every used texel"""
        uv = self.uv * [w, h]
        I, W = raster(uv, w, h, pad)
        yy, xx = np.where(I >= 0)
        f = I[yy, xx]
        w3 = np.stack([1 - W[yy, xx].sum(1), W[yy, xx, 0], W[yy, xx, 1]], 1).astype(np.float64)
        w3 = np.clip(w3, 0, 1)
        w3 /= w3.sum(1, keepdims=True)
        at = lambda a: np.einsum('ij,ijk->ik', w3, a[f])
        return yy, xx, f, at(self.P), unit(at(self.N))

    def place(self, f, uv):
        """place and normal at a point of the picture on given triangles"""
        a, b, c = self.uv[f].transpose(1, 0, 2)
        cr = lambda p, q: p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
        den = cr(b - a, c - a)
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        w1, w2 = cr(uv - a, c - a) / den, cr(b - a, uv - a) / den
        w = np.clip(np.stack([1 - w1 - w2, w1, w2], 1), 0, 1)
        w /= w.sum(1, keepdims=True)
        return np.einsum('ij,ijk->ik', w, self.P[f]), unit(np.einsum('ij,ijk->ik', w, self.N[f]))

    def axes(self, f, n):
        """directions of growing u and v on the surface, square to the normal (as the shader builds them)"""
        e1, e2 = self.P[:, 1] - self.P[:, 0], self.P[:, 2] - self.P[:, 0]
        d1, d2 = self.uv[:, 1] - self.uv[:, 0], self.uv[:, 2] - self.uv[:, 0]
        g = np.cross(e1, e2)
        q1, q2 = np.cross(e2, g), np.cross(g, e1)            # gradients of the corner weights
        U, V = q1 * d1[:, :1] + q2 * d2[:, :1], q1 * d1[:, 1:] + q2 * d2[:, 1:]
        flat = lambda a: unit(a[f] - n * (a[f] * n).sum(1, keepdims=True))
        return flat(U), flat(V)


def felt(scenes, moving, P, N, R, rays, seed):
    """slope of the shape round every place, smoothed over the radius R: rays from above feel a small height picture"""
    a = np.where(np.abs(N[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]])
    T = unit(np.cross(a, N))
    B = np.cross(N, T)
    turn = np.random.default_rng(seed).random(len(P)) * 2 * np.pi
    co, si = np.cos(turn)[:, None], np.sin(turn)[:, None]
    T, B = T * co + B * si, B * co - T * si
    top, low = .55 * R, .8 * R
    g, hollow, weight = np.zeros((len(P), 3)), np.zeros(len(P)), 0.
    for d in disc(rays):
        w = 1 - .75 * (d @ d)
        q = (T * d[0] + B * d[1]) * R
        h = np.empty(len(P))
        for m in (False, True):
            k = moving == m
            if k.any():
                h[k] = top - scenes[m].far(P[k] + q[k] + N[k] * top, -N[k], top + low)[0]
        g += q * (h * w)[:, None]
        hollow += h * w
        weight += w * (d @ d) * R * R / 2
    return g / weight, hollow / R


def openness(scene, P, N, reach, rays):
    """share of the sky seen from every place (1 open, 0 closed)"""
    k = np.arange(rays)
    y, a = 1 - (k + .5) / rays, k * 2.399963
    r = np.sqrt(1 - y * y)
    total, seen = np.zeros(len(P)), np.zeros(len(P))
    for d in np.stack([r * np.cos(a), y, r * np.sin(a)], 1):
        c = np.clip(N @ d, 0, 1)
        q = c > .02
        total += c
        if q.any():
            hit = scene.far(P[q] + N[q] * .004, np.broadcast_to(d, (q.sum(), 3)), reach)[1] >= 0
            seen[q] += c[q] * ~hit
    return np.where(total > .05 * rays, seen / np.maximum(total, 1e-6), 1.)


def calm(yy, xx, isl, shape, *fields):
    """takes the grain of the few rays out: mean over the 5 x 5 texels around, only those of the same island"""
    at = np.full((shape[0] + 4, shape[1] + 4), -1)
    at[yy + 2, xx + 2] = np.arange(len(yy))
    out = [np.zeros_like(a) for a in fields]
    total = np.zeros(len(yy))
    for y in range(-2, 3):
        for x in range(-2, 3):
            j = at[yy + 2 + y, xx + 2 + x]
            w = np.where((j >= 0) & (isl[j] == isl), np.exp(-(y * y + x * x) / 3.4), 0)
            total += w
            for o, a in zip(out, fields):
                o += a[j] * (w if a.ndim == 1 else w[:, None])
    return [o / (total if o.ndim == 1 else total[:, None]) for o in out]


def copies(L, f, most=9):
    """other triangles with the same place in the picture, as lists of triangles per texel (-1: none)"""
    key = np.unique(np.sort(np.round(L.uv * 65535).astype(np.int64) @ np.array([1 << 17, 1]), 1), axis=0, return_inverse=True)[1].reshape(-1)
    order = np.argsort(key, kind='stable')
    first = np.searchsorted(key[order], key)
    count = np.bincount(key)[key]
    out = []
    for j in range(min(most, count[f].max())):
        o = np.where(j < count, order[np.minimum(first + j, len(order) - 1)], -1)[f]
        o = np.where(o == f, -1, o)
        if (o >= 0).any():
            out.append(o)
    return out


def blur(a, r):
    """small Gauss along both axes"""
    n = int(np.ceil(r * 2.5))
    k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r))
    k /= k.sum()
    for ax in (0, 1):
        a = sum(np.roll(a, i - n, ax) * k[i] for i in range(len(k)))
    return a


# buildings with pale lamps or molten metal, painted like the gold and straw of others; buildings with stained glass
PALE, STAINED = ('house', 'iron_mine', 'foundry', 'smithy'), ('chapel',)
EMBERS = ('smithy', 'foundry', 'barracks2', 'bandit_camp')   # beds of coals: like fire, but with relief


def shining(name, isl, warm, order, cuts, col, xx, yy):
    """which of the plain warm islands are light: panes (bright heart, orange rim), fire (red to yellow), pale lamps, stained glass"""
    lit = np.zeros(len(warm), bool)
    for a, b in cuts:
        k = order[a:b]
        n = isl[k[0]]
        if len(k) < 12:
            continue
        if not warm[n]:
            c = col[k]
            red = (c[:, 0] > 170) & (c[:, 1] < .5 * c[:, 0]) & (c[:, 2] < .25 * c[:, 0])
            hot = (c[:, 0] > 225) & (c[:, 1] > .5 * c[:, 0]) & (c[:, 2] < .5 * c[:, 0])
            lit[n] = name.startswith(EMBERS) and red.mean() > .08 and hot.mean() > .2
            continue
        c, x, y = col[k], xx[k], yy[k]
        x, y = (x - (x.min() + x.max()) / 2) / (np.ptp(x) / 2 + 1), (y - (y.min() + y.max()) / 2) / (np.ptp(y) / 2 + 1)
        r = np.maximum(np.abs(x), np.abs(y))
        sides = [c[s > .75, 1] for s in (x, -x, y, -y)]                  # darker on all four sides, unlike stripes
        heart, rim = c[r < .45], c[r > .8]
        if len(heart) and min(map(len, [rim, *sides])):
            h, e = heart.mean(0), rim.mean(0)
            lit[n] |= h[1] - max(s.mean() for s in sides) >= 5 and h[1] - e[1] >= 14 and h[0] > 200 and .58 < h[1] / h[0] < .86 and h[2] < .5 * h[0] and .45 < e[1] / e[0] < .68 and e[2] < .36 * e[0]
        red = (c[:, 0] > 190) & (c[:, 1] < .5 * c[:, 0]) & (c[:, 2] < .25 * c[:, 0])
        hot = (c[:, 0] > 225) & (c[:, 1] > .5 * c[:, 0]) & (c[:, 2] < .5 * c[:, 0])
        lit[n] |= red.mean() > .12 and hot.mean() > .12
        q = np.median(c, 0)
        lit[n] |= name.startswith(PALE) and q[0] > 228 and .6 < q[1] / q[0] < .95 and q[2] < .62 * q[0] and np.percentile(c[:, 1], 85) > 165
        lit[n] |= name.startswith(STAINED) and ((c[:, 1] > 1.15 * c[:, 0]) & (c[:, 1] > 70)).mean() > .06 and (c[:, 0] > 200).mean() > .1
    return lit


def materials(name, L, f, isl, col, nrm, area, xx, yy):
    """what each island of the atlas is made of, told by its painted colour: arrays per island"""
    n = isl.max() + 1
    i = isl[f]
    order = np.argsort(i, kind='stable')
    cut = np.r_[np.flatnonzero(np.r_[True, np.diff(i[order]) > 0]), len(i)]
    med, plain = np.zeros((n, 3)), np.zeros(n)
    cuts = list(zip(cut[:-1], cut[1:]))
    for a, b in cuts:
        k = order[a:b]
        med[i[k[0]]] = np.median(col[k], 0)
        plain[i[k[0]]] = np.abs(nrm[k][:, :2] - 128).mean() if nrm is not None else 9
    hi, lo = med.max(1), med.min(1)
    sat = (hi - lo) / np.maximum(hi, 1)
    r, g, b = med.T
    team = (r > 1.6 * g) & (b > 1.4 * g) & (r > 90)
    warm = (plain < 1.6) & (hi > 90) & (r >= g * .8) & ~team
    lit = shining(name, i, warm, order, cuts, col, xx, yy)
    metal = (sat < .2) & (hi < 125) & (b >= r * .95) & ~team & (area < .03)  # larger grey pieces are slate
    stone = (sat < .34) & ~metal & ~team & (hi > 70)
    tile = (r > 1.9 * g) & (r > 110) & ~team & ~lit
    straw = ~lit & ~team & (sat > .45) & (g > .62 * r) & (g < .86 * r) & (hi > 110)
    leaf = (g > 1.08 * r) & (g > 1.25 * b)
    return dict(grey=(sat < .34) & ~team & ~metal, leaf=leaf, straw=straw, med=med, plain=plain, team=team, lit=lit, metal=metal, stone=stone, tile=tile, area=area)


# strengths, in one place
R_EDGE, R_FORM = .032, .10         # radii of the felt height pictures, tiles
EDGE, FORM = .85, .75              # how much of each slope is taken over
GRAIN, PAINT = 1.5, 1.2            # old fine relief, slope from the painted brightness
TILT, TONE = .24, .26              # slope of the own tilt of tiles and stones, spread of their brightness
SHADE, GROOVE = .52, .42           # darkening of closed corners and under eaves, of gaps and steps
CREST = .12                        # light on edges that stick out
ROOF = .77                         # share of all shade on red tiles, which also stays a warm red brown
SLATE = .55                        # the same for slanting stone: slates and shingles
STRAW = .45                        # share of the groove shade on thatch: its layers are thick and painted dark already

# models that already read well: share of every change (their shingles are thick and painted with much contrast)
GENTLE = {'storehouse': .3, 'storehouse2': .3, 'weather_tower': .5}
# islands that look like light but are none (place in the picture): sunflower, gold bars, book spines, cat
DARK = {'farm': [(847, 965)], 'bank1': [(152, 910)], 'university': [(789, 934)], 'house2': [(53, 923)]}


def build(work, name, tiles):
    t0 = time.time()
    L = Level(f'{work}/{name}')
    H, W = L.color.shape[:2]
    k = 1 / tiles                                              # model units per tile
    yy, xx, f, P, N = L.texels(W, H, 4.5)
    uvs = np.stack([(xx + .5) / W, (yy + .5) / H], 1)
    mv = L.moving[f]
    isl = islands(np.round(L.uv * 65535).astype(np.int64) @ np.array([1 << 20, 1]))
    size = np.linalg.norm(np.cross(L.P[:, 1] - L.P[:, 0], L.P[:, 2] - L.P[:, 0]), axis=1) / 2 * tiles * tiles
    area = np.bincount(isl, size)
    col, old = L.color[yy, xx], L.normal[yy, xx]
    M = materials(name, L, f, isl, col, old, area, xx, yy)
    for x, y in DARK.get(name, []):
        M['lit'][isl[f[np.argmin((xx - x) ** 2 + (yy - y) ** 2)]]] = False
    much = GENTLE.get(name, 1.)
    solid = ~M['leaf'][isl]                                    # leaves throw no painted shade on the wall behind them
    scenes = [Scene(L.P[~L.moving & solid]), Scene(L.P[L.moving]) if L.moving.any() else None]
    i = isl[f]

    # slope of the surface: felt shape + painted grain + own tilt, all as a vector on the surface
    g1, h1 = felt(scenes, mv, P, N, R_EDGE * k, 24, 1)
    g2, h2 = felt(scenes, mv, P, N, R_FORM * k, 32, 2)
    g1, h1, g2 = calm(yy, xx, i, (H, W), g1, h1, g2)
    soft = lambda g, m: g / np.sqrt(1 + (g * g).sum(1, keepdims=True) / m ** 2)
    U, V = L.axes(f, N)
    s = (soft(g1 * EDGE, .9) + soft(g2 * FORM, .6)) * much
    o = old / 127.5 - 1
    o = o / np.maximum(o[:, 2:], .3)
    lum = fill((L.color @ LUM)[..., None] * 1., np.isin(np.arange(H * W).reshape(H, W), yy * W + xx))[..., 0]
    lum = blur(lum, .8)
    lum = lum / (blur(lum, 9) + 12)
    dens = np.sqrt(np.median(np.linalg.det(np.stack([L.uv[:, 1] - L.uv[:, 0], L.uv[:, 2] - L.uv[:, 0]], 1)).__abs__() / 2 * W * H / np.maximum(size, 1e-9)))  # texels per tile
    dx, dy = (np.roll(lum, -1, 1) - np.roll(lum, 1, 1)) / 2, (np.roll(lum, -1, 0) - np.roll(lum, 1, 0)) / 2
    px, py = dx[yy, xx, None] * PAINT, dy[yy, xx, None] * PAINT  # a joint of half the brightness over three texels leans by about 13 degrees
    flat = M['lit'] | M['team']
    paint = soft(np.concatenate([px, py], 1), .45) * ~flat[i][:, None]
    n_ = N - s
    rng = np.random.default_rng(3)
    a = rng.random(len(area)) * 2 * np.pi
    own = (M['tile'] | M['stone']) & (area < .35) & (area > .004)
    t = np.where(own, much * TILT * np.sqrt(rng.random(len(area))), 0)
    tu = -o[:, 0] * (1 + (GRAIN - 1) * much) + much * paint[:, 0] + (t * np.cos(a))[i]     # height growing with u
    tv = o[:, 1] * (1 + (GRAIN - 1) * much) + much * paint[:, 1] + (t * np.sin(a))[i]
    n_ = unit(n_ - U * tu[:, None] - V * tv[:, None])
    z = np.maximum((n_ * N).sum(1), .25)
    out = unit(np.stack([(n_ * U).sum(1), -(n_ * V).sum(1), z], 1))
    out[flat[i] & M['team'][i]] = [0, 0, 1]

    # light from the sky in corners and under eaves; dark brown, never grey
    sky = openness(scenes[0], P, N, 1.3 * k, 40)
    for other in copies(L, f):                                 # several towers share one picture: the most open one counts
        q = np.where(other >= 0)[0]
        P2, N2 = L.place(other[q], uvs[q])
        sky[q] = np.maximum(sky[q], openness(scenes[0], P2, N2, 1.3 * k, 24))
        h2[q] = np.minimum(h2[q], felt(scenes, L.moving[other[q]], P2, N2, R_FORM * k, 16, 2)[1])
    # cloth is one sheet seen from both sides: its lighter side counts (inside of a solid part everything is closed)
    q = np.where(sky < .7)[0]
    back = openness(scenes[0], P[q], -N[q], 1.3 * k, 24)
    h2[q] = np.where(back > .3, 0, h2[q])
    sky[q] = np.where(back > .3, 1, sky[q])
    h2, sky = calm(yy, xx, i, (H, W), h2, sky)
    groove = ss(.02, .30, h2)
    # a stone has its gaps at the rim; what covers its middle is a hidden neighbour
    lo, hi = np.full((2, len(area), 2), [[[1e9]], [[-1e9]]])
    at = np.stack([xx, yy], 1).astype(float)
    np.minimum.at(lo, i, at)
    np.maximum.at(hi, i, at)
    rim = np.abs((at - (lo + hi)[i] / 2) / ((hi - lo)[i] / 2 + 1)).max(1)
    groove = np.where(M['stone'][i] & own[i], groove * ss(.4, .75, rim), groove)
    dark = np.clip(1 - (1 - (1 - ss(.0, .75, sky)) * SHADE) * (1 - groove * GROOVE * np.where(M['straw'][i], STRAW, 1)), 0, .55)
    dark = np.where(M['lit'][i] | mv | M['team'][i], 0, dark)
    red = M['tile'][i]
    lean = np.bincount(i, N[:, 1], len(area)) / np.maximum(np.bincount(i, minlength=len(area)), 1)
    slate = (M['grey'] & (lean > .25) & (lean < .93))[i]
    dark *= much * np.where(red, ROOF, np.where(slate, SLATE, 1))
    warm = np.where(red[:, None], [.80, 1.05, 1.05], [.88, 1., 1.06])  # blue goes first, red stays longest on tiles
    c = col * (1 - dark[:, None] * warm)
    tone = np.where(own, 1 + much * TONE * (rng.random(len(area)) - .5), 1)
    c *= tone[i][:, None]
    ridge = ss(.04, .30, -h1)
    c = np.where(flat[i][:, None], c, c * (1 + much * CREST * ridge * (1 - dark))[:, None])
    # every material keeps its mean brightness
    open_ = sky > .3
    for kind in (red, M['stone'][i], M['straw'][i], ~(red | M['stone'][i] | M['straw'][i] | flat[i])):
        q = kind & open_
        if q.any():
            c[kind] *= np.clip((col[q] @ LUM).mean() / max((c[q] @ LUM).mean(), 1), 1, 1.35)
    c[:, 2] = np.where(M['team'][i], c[:, 2], np.minimum(c[:, 2], c[:, 1] * 1.03 + 2))

    # mask
    l = col @ LUM
    glow = np.where(M['lit'][i], .8 * ss(70, 190, l), 0)
    rough = np.full(len(i), .86)
    rough = np.where(M['tile'][i], .62, rough)
    rough = np.where(M['stone'][i], .8, rough)
    rough = np.where(M['metal'][i], .42, rough)
    rough = np.where(M['lit'][i], .22, rough)
    rough = np.clip(rough + .25 * (1 - lum[yy, xx]) * ~M['lit'][i], .2, .97)
    mask = np.stack([glow, rough, np.where(M['metal'][i], .55, 0)], 1)

    def save(v, what, scale=1):
        a = np.zeros((H, W, 3), np.float32)
        a[yy, xx] = v
        a = fill(a, np.isin(np.arange(H * W).reshape(H, W), yy * W + xx))
        im = Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8))
        (im.resize((W // scale, H // scale), Image.BOX) if scale > 1 else im).save(f'{work}/{name}_{what}.png')
    save(c, 'color')
    save(out * 127.5 + 127.5, 'normal')
    save(mask * 255, 'mask', 2)
    levels(work, name, L, scenes, k, c, col, mask, yy, xx)
    print(name, 'islands', len(area), 'texels per tile', round(dens), 'lit', M['lit'].sum(), 'metal', M['metal'].sum(), 'stone', M['stone'].sum(), 'tile', M['tile'].sum(), 'straw', M['straw'].sum(),
          'slope', round(float(np.sqrt((out[:, :2] ** 2).sum(1).mean())), 3), 'old', round(float(np.sqrt((o[:, :2] ** 2).sum(1).mean())), 3), round(time.time() - t0, 1), 's', flush=True)


def levels(work, name, L, scenes, k, new, old, mask, yy, xx):
    """coarser levels with a picture of their own: the same change of colour, lod1 also relief and mask"""
    H, W = L.color.shape[:2]
    there = np.isin(np.arange(H * W).reshape(H, W), yy * W + xx)

    def sheet(v):
        a = np.zeros((H, W, 3), np.float32)
        a[yy, xx] = v
        return blur(fill(a, there), 1.2)
    change, light = sheet((new + 6) / (old + 6)), sheet(mask)
    both = Scene(L.P)
    for lv in ('.lod1', '.lod2'):
        if not os.path.exists(f'{work}/{name}{lv}.json'):
            continue
        D = Level(f'{work}/{name}{lv}')
        if D.color is None:
            continue
        h, w = D.color.shape[:2]
        y, x, f, P, N = D.texels(w, h, 3.5)
        up = .12 * k
        t, tri = both.far(P + N * up, -N, 3 * up)
        ok = tri >= 0
        uv = np.zeros((len(P), 2))
        Q = P + N * (up - t)[:, None]
        T = L.P[np.maximum(tri, 0)]
        e1, e2, e = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], Q - T[:, 0]
        a, b, c = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
        p, q = (e * e1).sum(1), (e * e2).sum(1)
        den = np.maximum(a * c - b * b, 1e-18)
        w1, w2 = (c * p - b * q) / den, (a * q - b * p) / den
        U = L.uv[np.maximum(tri, 0)]
        uv = U[:, 0] * (1 - w1 - w2)[:, None] + U[:, 1] * w1[:, None] + U[:, 2] * w2[:, None]
        iy, ix = np.clip((uv[:, 1] * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1)

        def save(v, what, size=None):
            m = np.zeros((h, w, 3), np.float32)
            m[y, x] = v
            m = fill(m, np.isin(np.arange(h * w).reshape(h, w), y * w + x))
            im = Image.fromarray(np.clip(m + .5, 0, 255).astype(np.uint8))
            (im.resize(size, Image.BOX) if size else im).save(f'{work}/{name}{lv}_{what}.png')
        own = D.color[y, x]
        magenta = (own[:, 0] > 1.6 * own[:, 1]) & (own[:, 2] > 1.4 * own[:, 1])
        by = np.where(ok[:, None], change[iy, ix], np.median(change[iy, ix][ok], 0))  # no original close by: the usual change
        save(np.where(~magenta[:, None], (own + 6) * by - 6, own), 'color')
        if lv == '.lod1':
            Q = np.where(ok[:, None], Q, P)
            mv = np.where(ok, L.moving[np.maximum(tri, 0)], False)
            soft = lambda g, m: g / np.sqrt(1 + (g * g).sum(1, keepdims=True) / m ** 2)
            s = soft(felt(scenes, mv, Q, N, R_EDGE * k, 16, 1)[0] * EDGE, .9) + soft(felt(scenes, mv, Q, N, R_FORM * k, 24, 2)[0] * FORM, .6)
            n = unit(N - s)
            A, B = D.axes(f, N)
            o = unit(np.stack([(n * A).sum(1), -(n * B).sum(1), np.maximum((n * N).sum(1), .25)], 1))
            save(np.where(magenta[:, None], [0, 0, 1], o) * 127.5 + 127.5, 'normal', (w // 2, h // 2))
            save(np.where(ok[:, None], light[iy, ix], [0, .85, 0]) * 255, 'mask', (w // 2, h // 2))
        print(' ', name + lv, 'missed', round(float((~ok).mean()), 3))


if __name__ == '__main__':
    for a in sys.argv[2:]:
        n, _, t = a.partition(':')
        build(sys.argv[1], n, float(t or 1))
