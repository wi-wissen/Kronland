"""Tree kit: parts are charts (one flat texture patch each) with triangles per detail level (0, 2, 3).
Everything is in tiles, y up, trunk at the origin. bake() packs the charts, paints every texel and writes raw files for save.mjs."""
import numpy as np, numba as nb, json, time
from PIL import Image
from scipy.ndimage import gaussian_filter
from blib.geo import N
from blib.bake import Scene, ground, dirs, basis, pack, raster, fill
from blib.mats import vn, fbm, ss, mix
A = lambda *c: np.array(c, float)
LV = (0, 2, 3)
class Chart:
    def __init__(s, kind, **k): s.kind = kind; s.tri = {l: [] for l in LV}; s.dens = 1.; s.leaves = None; s.tone = 0.; s.seed = 0; s.snow = 1.; s.__dict__.update(k)
    def add(s, lv, P, Nn, U): s.tri[lv].append((np.asarray(P, float), N(np.asarray(Nn, float)), np.asarray(U, float)))
class Tree:
    def __init__(s, seed=1): s.ch = []; s.rng = np.random.default_rng(seed); s.cores = []; s.limbs = []
    def r(s, a=0., b=1.): return s.rng.uniform(a, b)
    def new(s, kind, **k): c = Chart(kind, seed=len(s.ch) + 1, **k); s.ch.append(c); return c
    # --- wood ------------------------------------------------------------------------------------------------------
    def tube(s, pts, rad, kind='bark', sides=(8, 6, 4), steps=(None, None, None), flare=0., lobes=5, dens=1., phase=0., cap=False, lim=True, **k):
        """tube along a smooth line; steps: rings per level (None = one per point); flare: root lobes at the first ring"""
        pts = np.asarray(pts, float); rad = np.asarray(rad, float); n = len(pts); t = np.linspace(0, 1, n)
        if lim: s.limbs.append((pts, rad, kind))
        def at(x):
            i = min(int(x * (n - 1)), n - 2); f = x * (n - 1) - i; p0, p1 = pts[max(i - 1, 0)], pts[i]; p2, p3 = pts[i + 1], pts[min(i + 2, n - 1)]
            p = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3); return p, rad[i] + (rad[i + 1] - rad[i]) * f
        ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; c = s.new(kind, dens=dens, axis=pts, **k); rm = rad.mean()
        for q, lv in enumerate(LV):
            m = sides[q]
            if not m: continue
            xs = np.linspace(0, 1, steps[q]) if steps[q] else t; R = []; NN = []
            for x in xs:
                p, r = at(x); d = N(at(min(1, x + .02))[0] - at(max(0, x - .02))[0]); u = N(np.cross(d, A(.13, 0, 1) if abs(d[2]) < .9 else A(1., 0, 0))); v = np.cross(d, u); a = phase + np.linspace(0, 2 * np.pi, m + 1); f = 1 + flare * np.exp(-x * ln[-1] / .16) * (.45 + .75 * np.cos(lobes * a) ** 2 * (.7 + .3 * np.sin(2 * a + phase)))
                e = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v; pp = p + e * (r * f)[:, None]
                if flare: pp[:, 1] = np.where(x == 0, 0, pp[:, 1])
                R.append(pp); NN.append(e)
            for i in range(len(xs) - 1):
                for j in range(m):
                    U = lambda I, J: (xs[I] * ln[-1], J / m * 2 * np.pi * rm)
                    for a in (((i, j), (i, j + 1), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i + 1, j))):
                        P = [R[I][J] for I, J in a]
                        if i == len(xs) - 2 and rad[-1] < .004 and a[2] == (i + 1, j) : continue
                        c.add(lv, P, [NN[I][J] for I, J in a], [U(*x) for x in a])
        return c
    # --- foliage ---------------------------------------------------------------------------------------------------
    def scatter(s, U0, L, Wd, spread=.5, fan=None, cover=1.35):
        """leaves over a chart area: x, y, direction, length, width, order. fan: point the leaves fan out from"""
        lo, hi = U0.min(0) - L * .3, U0.max(0) + L * .1; st = L * .52 / cover ** .5; g = np.stack(np.meshgrid(np.arange(lo[0], hi[0] + st, st), np.arange(lo[1], hi[1] + st, st)), -1).reshape(-1, 2); g = g + s.rng.uniform(-.42, .42, g.shape) * st
        f = np.zeros(2) if fan is None else np.asarray(fan, float); d = g - f; a = np.arctan2(d[:, 1], d[:, 0]) + s.rng.normal(0, spread, len(g)); q = np.hypot(*d.T); l = L * s.rng.uniform(.78, 1.2, len(g))
        return np.stack([g[:, 0], g[:, 1], np.cos(a), np.sin(a), l, l * Wd * s.rng.uniform(.85, 1.15, len(g)), -q + s.rng.uniform(0, L * .8, len(g))], 1)
    def core(s, c, R, axis=(0, 1, 0), seg=(7, 6, 5), th=((0, 42, 78, 112), (0, 55, 105), (0, 80)), L=.2, Wd=.3, kind='leaf', rough=.12, crown=None, mixn=.35, low=True, dens=.8, open_=.3, spread=.45, scal=.09, needles=False, **k):
        """lumpy leaf mass: dome over an axis plus a dark underside"""
        c = np.asarray(c, float); R = np.asarray(R, float); w = N(axis); u, v = basis(w[None]); u, v = u[0], v[0]; sd = int(s.rng.integers(1e6)); cr = c if crown is None else np.asarray(crown, float); ph = s.r(0, 6.3)
        big_ = 1.
        def pt(t, a):
            d = np.cos(t) * w + np.sin(t) * (np.cos(a) * u + np.sin(a) * v); f = 1 + rough * 2 * (vn((d * 1.7)[None] + 9, 1., sd)[0] - .5); return c + d * R * f * big_, N(N(d / R) * (1 - mixn) + mixn * N(c + d * R - cr))
        s.cores.append((c, R * .86)); s.pt = pt; top = s.new(kind, dens=dens, **k); rm = R.mean(); allU = []
        bot = s.new(kind, dens=dens * .45, **k) if low else None
        for q, lv in enumerate(LV):
            big_ = 1.06 if lv == 3 else 1.; m = seg[q]; T = np.radians(th[q]); an = lambda i, j: ph + (j + .5 * (i % 2)) * 2 * np.pi / m
            uv = lambda i, j: (T[i] * rm * np.cos(an(i, j)), T[i] * rm * np.sin(an(i, j)))
            def f3(i, j):                                                                                # rim in rounded scallops
                x, y = pt(T[i], an(i, j)); g_ = (scal if i == len(T) - 1 else scal * .45 if i == len(T) - 2 else 0) * (1 if j % 2 else -1); return x + (x - c) * [1, .4, 1] * g_ - w * abs(R[1]) * max(g_, 0) * .9, y
            for i in range(len(T) - 1):
                for j in range(m):
                    if i == 0: tr = [((0, 0), (1, j), (1, j + 1))]
                    elif i % 2: tr = [((i, j), (i + 1, j), (i, j + 1)), ((i, j + 1), (i + 1, j), (i + 1, j + 1))]
                    else: tr = [((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))]
                    if i % 2: tr = [((i, j), (i + 1, j + 1), (i, j + 1)), ((i, j), (i + 1, j), (i + 1, j + 1))]
                    for t in tr: X = [f3(*x) for x in t]; top.add(lv, [x[0] for x in X], [x[1] for x in X], [uv(*x) for x in t]); allU += [uv(*x) for x in t] if lv == 0 else []
            if low:
                i = len(T) - 1; e, en = pt(np.pi, 0)
                e = c + (e - c) * .55
                for j in range(m): x, y = f3(i, j), f3(i, j + 1); a0, a1 = an(i, j), an(i, j + 1); rr = R.mean() * .9; bot.add(lv, [x[0], e, y[0]], [x[1] * .4 - w * .6, -w, y[1] * .4 - w * .6], [(rr * np.cos(a0), rr * np.sin(a0)), (0, 0), (rr * np.cos(a1), rr * np.sin(a1))])
        top.leaves = s.tufts(np.array(allU), L) if needles else s.scatter(np.array(allU), L, Wd, spread)
        top.calm = 1; top.along = 0
        if low: bot.leaves = s.scatter(np.array([[-rm, -rm], [rm, rm]]), L, Wd, .8)
        return top
    def tufts(s, U0, L, fan=(0, 0)):
        """pine needles: small bursts of fine strokes, pointing away from the middle of the cushion"""
        lo, hi = U0.min(0) - .1, U0.max(0) + .1; o = []; st = .085; g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], st), np.arange(lo[1], hi[1], st)), -1).reshape(-1, 2); g = g + s.rng.uniform(-.45, .45, g.shape) * st
        for x, y in g:                                                                                  # many small bursts of fine needles, leaning outwards
            h = np.hypot(x - fan[0], y - fan[1]); a = np.arctan2(y - fan[1], x - fan[0]); p = -h * .6 + s.r(0, .10)
            for q in np.linspace(-2.2, 2.2, 13): w = a + q + s.r(-.12, .12); o.append((x, y, np.cos(w), np.sin(w), L * s.r(.7, 1.1) * (1.1 - .2 * abs(q)), .0085, p + s.r(0, .03)))
        return np.array(o)
    def paw(s, p, d, nrm, size, shape, L, Wd, kind='leaf', lift=.0, droop=.2, lv=(0, 2, 3), grow=(1, 1.45, 1.5), nk=.75, dens=1., spread=.3, tips=None, simple=False, **k):
        """leaf spray: lobed flat piece, base at p, along d. shape: outline (x along 0..1, y across) of base, tips and notches in order"""
        d = N(d); nrm = N(np.asarray(nrm, float) - d * (np.asarray(nrm) @ d)); b = np.cross(nrm, d); fine_ = k.pop('fine', False); c = s.new(kind, dens=dens, **k); sh = np.asarray(shape, float) * [1, s.r(.88, 1.12)]
        sh = np.r_[sh[:1], sh[1:] * s.rng.uniform(.88, 1.12, (len(sh) - 1, 1))]
        def X(q, g): x, y = q * size * g; return p + d * x + b * y + nrm * (lift * size * q[0] - droop * size * g * q[0] ** 2 - .16 * size * g * abs(q[1]) * 1.2)
        for l, g in zip(LV, grow):
            if l not in lv: continue
            I = [0] + ([1, (len(sh)) // 2, len(sh) - 1] if l == 3 or simple else list(range(1, len(sh))))
            for i in range(1, len(I) - 1):
                t = (I[0], I[i + 1], I[i]); P = [X(sh[j], g) for j in t]; NN = [nrm + (d * (sh[j][0] - .35) * .3 + b * sh[j][1] * .3) * (.6 if fine_ else 1.6) for j in t]; c.add(l, P, NN, sh[list(t)] * size)
        if fine_: c.leaves = s.tufts(sh * size, L, (-.6 * size, 0)) if fine_ == 'needle' else s.scatter(sh * size, L, Wd, .5, fan=(-.6 * size, 0), cover=1.35); c.soft = .5; c.along = size; c.calm = 1; return c
        q = sh * size; rm = np.hypot(*q.T); tp = [i for i in range(1, len(q)) if rm[i] > rm[i - 1] and (i == len(q) - 1 or rm[i] >= rm[i + 1])] if not tips else tips; tp = sorted({*tp, int(np.argmax(rm))}); o = []
        # leaves of the spray grow towards the tips of the outline: long ones below, short ones on top
        def leaf(x, y, p, o0=0., w=1.):
            a = np.arctan2(y, x - o0); l = np.hypot(x - o0, y); o.append((o0, 0, np.cos(a), np.sin(a), l, l * Wd * w * s.r(.88, 1.12), p + s.r(0, .3)))
        for i in range(len(tp) - 1): m = (q[tp[i]] + q[tp[i + 1]]) * .46; leaf(*m, 0)
        for i in tp: leaf(*(q[i] * 1.02), 1)
        T_ = q[int(np.argmax(rm))]; leaf(T_[0] * .66, T_[1] + .12 * size, 2, .06 * size, 1.25); leaf(T_[0] * .55, -.20 * size, 1.6, .02 * size, 1.25)
        c.soft = .6; c.along = size
        c.leaves = np.array(o); return c
    def needles(s, sz):
        o = []                                                                                          # pine twig: needles in pairs along the spine
        for i in range(8):
            x = (i - .2) / 8.5
            for d in (-1, 1): q = d * (.80 - .45 * x) + s.r(-.1, .1); o.append((x * sz, 0, np.cos(q), np.sin(q), sz * (.46 - .12 * x) * s.r(.85, 1.15), .040 * sz, x * .6 + s.r(0, .12)))
        for q in (-.2, 0, .2): o.append((.68 * sz, 0, np.cos(q), np.sin(q), .38 * sz, .036 * sz, 1.4))
        return np.array(o)
    def tuft(s, c, R, n, size, shape, L, Wd, axis=(0, 1, 0), tmin=18, tmax=112, lift=.25, droop=.3, twist=.5, half=2, third=4, crown=None, out=.92, needles=False, flat=0., **k):
        """sprays over a leaf mass, tips outwards and down"""
        c = np.asarray(c, float); R = np.asarray(R, float); w = N(axis); u, v = basis(w[None]); u, v = u[0], v[0]; ph = s.r(0, 6.3)
        for i in range(n):
            ct = np.cos(np.radians(tmin)) + (np.cos(np.radians(tmax)) - np.cos(np.radians(tmin))) * (i + .5) / n; t = np.arccos(np.clip(ct + s.r(-.06, .06), -1, 1)); a = ph + i * 2.39996 + s.r(-.25, .25)
            e = np.cos(a) * u + np.sin(a) * v; d = np.cos(t) * w + np.sin(t) * e; p = c + d * R * out; tg = N(-np.sin(t) * w + np.cos(t) * e); sd = np.cross(d, tg); tw = s.r(-twist, twist); tg = N(tg * (1 - flat) + e * flat + A(0, .12, 0) * flat); g = N(tg * np.cos(tw) + sd * np.sin(tw) + d * lift); nn = N(d / R); sz = size * s.r(.82, 1.2)
            if any(((p + g * sz * .55 - q) / r @ ((p + g * sz * .55 - q) / r)) < .8 for q, r in s.cores): continue
            nn = nn * .7 + .3 * N(p - (c if crown is None else np.asarray(crown)))
            kk = dict(k); kk['tone'] = s.r(*k['tone']) if isinstance(k.get('tone'), tuple) else k.get('tone', 0.)
            if isinstance(shape[0][0], (tuple, list)): sh_ = shape[int(s.rng.integers(len(shape)))]
            else: sh_ = shape
            sh = [(x, -y) for x, y in sh_[:1] + sh_[:0:-1]] if s.r() < .5 else sh_
            pw = s.paw(p - g * sz * .25, g, nn, sz, sh, L, Wd, lv=[0] + ([2] if i % half == 0 else []) + ([3] if i % third == 0 else []), droop=droop, **kk)
            if needles: pw.leaves = s.needles(sz)
    def cull(s):
        """drop triangles inside leaf masses"""
        for c in s.ch:
            for l in LV:
                o = []
                for t in c.tri[l]:
                    q = np.r_[t[0], t[0].mean(0)[None]]
                    if not any(((((q - a) / (r * .97)) ** 2).sum(1) < 1).all() for a, r in s.cores): o.append(t)
                c.tri[l] = o
        s.ch = [c for c in s.ch if any(c.tri[l] for l in LV)]
    def fit(s, h):
        """exact height, trunk exactly in the middle of the bounding box (the game centres the box)"""
        P = np.concatenate([t[0] for c in s.ch for t in c.tri[0]]); y0, y1 = min(0, P[:, 1].min()), P[:, 1].max(); k = h / (y1 - y0); f = np.ones((2, 3)) * k
        for a in (0, 2): lo, hi = -P[:, a].min(), P[:, a].max(); m = (lo + hi) / 2; f[0, a], f[1, a] = k * m / lo, k * m / hi
        g = lambda X: (X - [0, y0, 0]) * np.where(X < 0, f[0], f[1])
        for c in s.ch:
            for l in LV: c.tri[l] = [(g(t[0]), t[1], t[2]) for t in c.tri[l]]
        return k
    def verts(s, l):
        return sum(len({tuple(np.round(np.r_[t[0][j], t[1][j], t[2][j]], 5)) for t in c.tri[l] for j in range(3)}) for c in s.ch)
    def trim(s, lim):
        """hard ceiling per level (triangles, vertices): sprays that show least go first, spread evenly"""
        cost = lambda c, l: (len(c.tri[l]), len({tuple(np.round(np.r_[t[0][j], t[1][j], t[2][j]], 5)) for t in c.tri[l] for j in range(3)}))
        for l in LV:
            mt, mv = lim[l]; n, v = s.count()[LV.index(l)], s.verts(l); G = {}
            for i, c in enumerate(s.ch):
                if not c.tri[l]: continue
                if getattr(c, 'along', 0): G[('s', i)] = ([c], s.rng.random() + .35 * np.mean([t[1][:, 1].mean() for t in c.tri[l]]) + 1.5 * (l == 0 and len(c.tri[2]) > 0))
                elif getattr(c, 'opt', 0): g = G.setdefault(c.opt, ([], c.prio)); g[0].append(c)
            o, k = G, 0
            for q in sorted(G, key=lambda q: G[q][1]):
                if n <= mt and v <= mv: break
                X = G[q][0] + [c for c in s.ch if getattr(c, 'parent', -1) == q]                          # a twig takes its side twigs along
                for c in X: dn, dv = cost(c, l); n -= dn; v -= dv; c.tri[l] = []
                k += 1
            print('  level', l, n, '/', mt, 'tris', v, '/', mv, 'verts', f'- {k} of {len(o)} sprays' if k else '', '' if n <= mt and v <= mv else '  !!! OVER')
        s.ch = [c for c in s.ch if any(c.tri[l] for l in LV)]
    def count(s): return [sum(len(c.tri[l]) for c in s.ch) for l in LV]
@nb.njit(cache=True)
def hw(t, w, ty):
    """half width of a leaf at t (0 base, 1 tip)"""
    if t <= 0 or t >= 1: return -1.
    if ty == 0: return w * np.sin(np.pi * t ** .72) ** .7 * (.86 + .17 * np.cos(6.283 * 2.6 * t))         # oak: lobes
    if ty == 1: return w * np.sin(np.pi * t ** .85) ** .8                                                 # beech: oval
    if ty == 2: return w * min(1., t * 4.) * (1 - t) ** .8 * 1.25                                         # birch: pointed
    return w * min(1., .55 + t) * (1 - t ** 4)                                                            # needles
@nb.njit(cache=True)
def leaves(U, ci, st, Lf, ty, sx, sy):
    n = len(U); I = np.full(n, -1, np.int32); aa = np.zeros(n); bb = np.zeros(n); sh = np.zeros(n)
    for i in range(n):
        bp = -1e9; sp = -1e9
        for j in range(st[ci[i]], st[ci[i] + 1]):
            x = U[i, 0] - Lf[j, 0]; y = U[i, 1] - Lf[j, 1]; l = Lf[j, 4]
            if abs(x) > l * 1.2 or abs(y) > l * 1.2: continue
            a = (x * Lf[j, 2] + y * Lf[j, 3]) / l; b = -x * Lf[j, 3] + y * Lf[j, 2]; w = hw(a, Lf[j, 5], ty[ci[i]]); p = Lf[j, 6]
            if w > 0 and abs(b) < w and p > bp: bp = p; I[i] = j; aa[i] = a; bb[i] = b / w
            a2 = ((x + sx * l * Lf[j, 2]) * Lf[j, 2] + (y + sx * l * Lf[j, 3]) * Lf[j, 3]) / l; a2 = a - sx; b2 = b; w2 = hw(a2, Lf[j, 5] * (1 + sy), ty[ci[i]])
            if w2 > 0 and abs(b2) < w2 and p > sp: sp = p
        if sp > bp + 1e-6: sh[i] = 1.
    return I, aa, bb, sh
LEAF = dict(oak=0, beech=1, birch=2, needle=3)
def bake(T, lv, TX, SS, pal, bark, y1, winter=0., out='out', name='x', normal=True, leaf='oak', q=84, qn=70, nr=None, relief=1., share=(), lightk=1., node=None, rim=.14, leafk=.75):
    t0 = time.time(); ch = [c for c in T.ch if c.tri[lv]]; tr = [(i, t) for i, c in enumerate(ch) for t in c.tri[lv]]; ci = np.array([i for i, _ in tr]); P = np.array([t[0] for _, t in tr]); Nn = np.array([t[1] for _, t in tr]); U = np.array([t[2] for _, t in tr])
    # winding follows the normal (double sided material turns the normal of back faces)
    fl = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * Nn.sum(1)).sum(1) < 0; P[fl], Nn[fl], U[fl] = P[fl][:, ::-1], Nn[fl][:, ::-1], U[fl][:, ::-1]
    n = len(ch); lo = np.full((n, 2), 1e9); hi = -lo; np.minimum.at(lo, np.repeat(ci, 3), U.reshape(-1, 2)); np.maximum.at(hi, np.repeat(ci, 3), U.reshape(-1, 2))
    ds = np.array([c.dens for c in ch]); pad = 1 if TX < 200 else 3; k, pos, turn = pack((hi - lo) * ds[:, None], TX, pad)
    def place(U, ci):
        q = (U - lo[ci][:, None]) * (k * ds[ci])[:, None, None]; hx = ((hi - lo)[:, 0] * ds * k)[ci]; return np.where(turn[ci][:, None, None], np.stack([q[..., 1], hx[:, None] - q[..., 0]], -1), q) + pos[ci][:, None]
    uv = place(U, ci); X = TX * SS; I, W, D = raster(uv * SS, X, pad * SS + .5); yy, xx = np.where(I >= 0); f = I[yy, xx]; w = W[yy, xx].astype(float); w = np.stack([1 - w.sum(1), w[:, 0], w[:, 1]], 1); cl = np.clip(w, 0, 1); cl /= cl.sum(1, keepdims=True)
    ip = lambda a, w=cl, f=f: np.einsum('ij,ijk->ik', w, a[f]); p = ip(P); nn = N(ip(Nn)); u = np.einsum('ij,ijk->ik', w, U[f]); c = ci[f]
    # sky light and closeness on a coarser grid of texels
    st = max(1, SS); key = (yy // st) * X + xx // st; _, s0, inv = np.unique(key * 4096 + c % 4096, return_index=True, return_inverse=True); sc = Scene(np.concatenate([P, ground(-.002)])); g = N(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[f[s0]]; ns = nn[s0]; o = p[s0] + g * .012
    sky = np.zeros(len(s0)); wt = 0
    rot = np.random.default_rng(3).random(len(s0)) * 6.283; cr, sr = np.cos(rot), np.sin(rot)
    for d in dirs(20): d = np.stack([d[0] * cr - d[1] * sr, np.full(len(s0), d[2]), d[0] * sr + d[1] * cr], 1); sky += ~sc.hit(o, d, 3.); wt += 1
    sky /= wt; near = np.zeros(len(s0)); t, b = basis(ns); t, b = t * cr[:, None] + b * sr[:, None], b * cr[:, None] - t * sr[:, None]
    for d in dirs(14): near += ~sc.hit(o, t * d[0] + b * d[1] + ns * d[2], .3)
    near /= 14; sky, near = sky[inv.ravel()], near[inv.ravel()]
    # sprays take most of their light as a whole: calmer, painted look
    so_ = np.array([getattr(x, 'soft', .15) for x in ch])[c]; nn_ = np.maximum(np.bincount(c, minlength=n), 1); sky, near = [v * (1 - so_) + so_ * (np.bincount(c, v, minlength=n) / nn_)[c] for v in (sky, near)]
    kd = np.array([x.kind for x in ch])[c]; seed = np.array([x.seed for x in ch])[c]; tone = np.array([x.tone for x in ch])[c]; snk = np.array([x.snow for x in ch])[c]; col = np.zeros((len(f), 3)); hgt = np.zeros(len(f)); nl = 1 + 0 * sky
    hy = np.clip(p[:, 1] / y1, 0, 1); big = fbm(p, 1.6, 5) - .5; fine = vn(p, 26, 3) - .5
    # --- leaves
    L = [x.leaves if x.leaves is not None else np.zeros((0, 7)) for x in ch]; Ls = np.concatenate(L); so = np.r_[0, np.cumsum([len(x) for x in L])]; ty = np.array([LEAF[getattr(x, 'leaf', leaf)] for x in ch])
    m = np.isin(kd, ['leaf']); li, la, lb, lsh = leaves(u[m], c[m], so, Ls, ty, .16, .12); rnd = np.random.default_rng(9).random((len(Ls) + 1, 3)); R = rnd[li]
    wide = np.hypot(p[:, 0], p[:, 2]).max(); dk, md, lt = [A(*x) for x in pal]; up = nn[m][:, 1]; base = .40 * sky[m] + .50 * (up * .5 + .5) - .10 - rim * ss(.62, 1.02, np.hypot(p[m][:, 0], p[m][:, 2]) / wide) + .16 * near[m] + .34 * ss(.25, 1, hy[m]) + .30 * big[m] + tone[m] - .22
    al = np.array([getattr(x, 'along', 0.) for x in ch])[c[m]]; calm = np.array([getattr(x, 'calm', 0) for x in ch])[c[m]]; base = base + np.where(al > 0, np.where(calm, .10, .38) * (np.hypot(*u[m].T) / np.maximum(al, 1e-6) - .62), 0)
    got = li >= 0; e = np.where(got, .26 * (la - .40) + .22 * (R[:, 0] - .5) + .08 * np.sign(lb) * (ty[c[m]] < 3) - .20 * lsh - .06 * ss(.7, 1, np.abs(lb)), -.30); t = np.clip(base * lightk + e * leafk, 0, 1)
    x = mix(np.tile(dk, (len(t), 1)), md, ss(0, .5, t)); x = mix(x, lt, ss(.45, 1., t)); hue = (R[:, 1:2] - .5) * got[:, None]; x = x * (1 + hue * A(.20, .03, -.10)); x = x + (np.exp(-(lb / .13) ** 2) * got * (ty[c[m]] < 3) * ss(1, .5, la))[:, None] * A(16, 15, 6) * (.4 + t[:, None])
    if winter:
        pad = np.array([getattr(x, 'pad', 0) for x in ch])[c[m]]; sn = snk[m] * (sky[m] * .75 + .45 * up + .25 * (vn(p[m], 5., 7) - .5) + np.where(al > 0, .30 * (np.hypot(*u[m].T) / np.maximum(al, 1e-6) - .4) + .12 * (R[:, 0] - .5) - .10 * ~got, np.where(got, .42 * (la - .5) + .35 * (R[:, 0] - .5), -.5))); a = np.where(pad, ss(.0, .16, snk[m] * (.75 * sky[m] + .62 * up - .72 + .55 * (vn(p[m], 4., 7) - .5) + .30 * (la - .5) * got)), ss(winter, winter + .12, sn)); x = mix(x, snowcol(sky[m], near[m], up, fine[m]) - (lsh * 26)[:, None] * A(1.1, .9, .6) - (~got * ~pad.astype(bool) * 20)[:, None], a)
    col[m] = x; hgt[m] = np.where(got, (.35 + .5 * la - .35 * lb ** 2 + .25 * R[:, 0]) * .016, 0) * relief
    # --- wood
    for kk, fn in bark.items():
        m = kd == kk
        if not m.any(): continue
        x, h = fn(p[m], u[m], seed[m], nn[m], hy[m]); s_ = (.42 + .60 * (.45 * sky[m] + .55 * near[m])) * (.90 + .16 * nn[m][:, 1]); x = x * s_[:, None] ** A(.85, .95, 1.05)
        if winter: a = ss(.34, .46, nn[m][:, 1] * .8 + .25 * sky[m] + .35 * (vn(p[m], 9, 4) - .5) + .2 * ss(.12, 0, p[m][:, 1])) * snk[m]; x = mix(x, snowcol(sky[m], near[m], nn[m][:, 1], fine[m]), a); h = h * (1 - a)
        col[m] = x; hgt[m] = h
    m = kd == 'snow'
    if m.any(): col[m] = snowcol(sky[m], near[m], nn[m][:, 1], fine[m])
    m = np.isin(kd, ['berry'])
    if m.any(): col[m] = A(206, 60, 36) * (.55 + .5 * nn[m][:, 1:2])
    col[:, 2] = np.where(np.isin(kd, ['leaf']) & ~(winter > 0), np.minimum(col[:, 2], col[:, 1] * .62), col[:, 2])
    im = np.zeros((X, X, 3), np.float32); cv = np.zeros((X, X), np.float32); im[yy, xx] = np.clip(col, 0, 255); cv[yy, xx] = 1; dn = lambda a, s: a.reshape((len(a) // s, s, len(a) // s, s) + a.shape[2:]).mean((1, 3)); c1 = dn(cv, SS); im = fill(dn(im, SS) / np.maximum(c1, 1e-6)[..., None], c1 > 0); sv = lambda a, s: Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)).save(f'{out}/{name}_{s}.png'); sv(im, 'color')
    if normal:
        H = np.zeros((X, X), np.float32); H[yy, xx] = hgt; C = np.full((X, X), -1, np.int32); C[yy, xx] = c; dd = np.zeros((X, X), np.float32); dd[yy, xx] = (k * ds * SS)[c]; G = []
        for ax in (1, 0): h1, h0 = np.roll(H, -1, ax), np.roll(H, 1, ax); ok = (np.roll(C, -1, ax) == C) & (np.roll(C, 1, ax) == C); G.append(np.clip((h1 - h0) / 2 * dd * ok, -.8, .8))
        nm = np.stack([-G[0], G[1], np.ones_like(G[0])], -1); s2 = X // (nr or TX); c2 = dn(cv, s2); nm = fill(np.where((c2 > 0)[..., None], dn(nm * cv[..., None], s2) / np.maximum(c2, 1e-6)[..., None], 0), c2 > 0); nm = N(nm); sv(nm * 127.5 + 127.5, 'normal')
    wr(out, name, P, Nn, uv / TX, color=True, normal=normal, q=q, qn=qn, node=node or name)
    for l2, nm2 in share:                                                                                 # coarser level on the same texture
        id_ = {id(x): i for i, x in enumerate(ch)}; tr = [(id_[id(x)], t) for x in T.ch if id(x) in id_ for t in x.tri[l2]]; c2 = np.array([i for i, _ in tr]); P2, N2, U2 = [np.array([t[j] for _, t in tr]) for j in range(3)]; fl = (np.cross(P2[:, 1] - P2[:, 0], P2[:, 2] - P2[:, 0]) * N2.sum(1)).sum(1) < 0; P2[fl], N2[fl], U2[fl] = P2[fl][:, ::-1], N2[fl][:, ::-1], U2[fl][:, ::-1]
        U2 = np.clip(U2, lo[c2][:, None], hi[c2][:, None]); wr(out, nm2, P2, N2, place(U2, c2) / TX, color=False, normal=False, node=nm2)
    print(name, 'tris', T.count(), 'charts', n, 'px/tile', round(k), round(time.time() - t0, 1), 's', flush=True)
def snowcol(sky, near, up, fine): t = np.clip(.45 * sky + .35 * near + .25 * up + .12 * fine, 0, 1); return mix(np.tile(A(150, 164, 182), (len(t), 1)), A(246, 247, 246), ss(.15, .85, t))
def wr(out, name, P, Nn, uv, **meta):
    open(f'{out}/{name}.bin', 'wb').write(np.concatenate([a.reshape(-1).astype('<f4') for a in (P, Nn, uv)]).tobytes()); json.dump(dict(n=len(P) * 3, material=name.split('.')[0], **meta), open(f'{out}/{name}.json', 'w'))
# --- bark: (P, U, seed, N, height) -> colour, relief ------------------------------------------------------------------
def bark(base, dark, light, f=(2.2, 17), moss=(104, 112, 44), mk=.8, rel=.02):
    base, dark, light, moss = [A(*x) for x in (base, dark, light, moss)]
    def g(P, U, sd, Nn, hy):
        q = np.stack([U[:, 0] * f[0] + sd, U[:, 1] * f[1] + 1.3 * vn(P, 5, 2), sd * 1.], 1); a = fbm(q, 1., 3); r = np.abs(a - .5) * 2; r = ss(.02, .30, r); b = fbm(P, 7, 6); x = mix(np.tile(dark, (len(P), 1)), base, r); x = mix(x, light, ss(.5, 1, r) * ss(.42, .72, b) * .7); x = mix(x, moss, ss(.34, .0, P[:, 1] + .35 * (b - .5)) * mk * (.4 + .6 * r)); return x, r * rel
    return g
def birchbark(P, U, sd, Nn, hy):
    """white with short dark cross marks, black cracked foot, brown twigs"""
    x = np.tile(A(240, 234, 216), (len(P), 1)); x = mix(x, A(206, 190, 162), ss(.5, .85, vn(P, 9, 8)) * .6); cy, cx = .125, .16; m = np.zeros(len(P))
    for k in range(3):                                                                                  # marks on a jittered grid (u along the trunk, v around)
        g = np.stack([U[:, 0] / cy + k * .37, U[:, 1] / cx + k * .41 + .5 * (np.floor(U[:, 0] / cy) % 2)], 1); i = np.floor(g); h = lambda s: np.modf(np.abs(np.sin(i[:, 0] * 12.99 + i[:, 1] * 78.23 + s + k * 3.1 + sd * 7) * 43758.5))[0]
        d = np.abs(g - i - np.stack([.3 + .4 * h(1), .35 + .3 * h(2)], 1)); w = .12 + .30 * h(3); m = np.maximum(m, ss(1., .7, (d[:, 0] / (.10 + .10 * h(5))) ** 2 + (d[:, 1] / w) ** 2) * (h(4) < .50))
    b = vn(P, 14, 5); foot = ss(.30, .10, P[:, 1] + .22 * (b - .5)); x = mix(x, A(58, 46, 38), np.clip(m * .92 + foot * .85, 0, 1)); thin = ss(2.1, 2.8, P[:, 1]) * .8; twig = ss(.26, .40, np.hypot(P[:, 0], P[:, 2])) * .75; return mix(x, A(112, 82, 56), np.maximum(thin, twig)), (1 - m) * .006
