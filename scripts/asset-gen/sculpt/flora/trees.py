import sys, numpy as np
from tree import *
PAL = dict(oak=((28, 45, 19), (62, 90, 29), (130, 148, 50)), beech=((44, 68, 22), (98, 132, 38), (174, 190, 70)), birch=((66, 88, 28), (136, 156, 48), (206, 206, 86)), spruce=((24, 38, 20), (58, 84, 36), (128, 144, 60)), pine=((24, 36, 19), (52, 74, 34), (112, 130, 56)), bush=((44, 64, 20), (102, 130, 36), (178, 186, 66)))
OAKB = bark((134, 98, 64), (70, 46, 30), (182, 142, 98)); SPRB = bark((112, 76, 48), (56, 36, 24), (156, 112, 74), (3.5, 15))
PAW = [[(0, 0), (.50, -.54), (.62, -.24), (.98, .04), (.66, .26), (.40, .56)], [(0, 0), (.46, -.52), (.90, -.30), (.68, .02), (.94, .28), (.50, .54)], [(0, 0), (.56, -.46), (.92, -.20), (.88, .16), (.60, .22), (.44, .56)]]
def oak():
    T = Tree(7); r = T.r; top = A(.05, 1.0, .03); base = A(0, 1.15, 0)
    T.tube([(0, 0, 0), (.0, .22, .0), (.03, .6, .02), top], [.29, .235, .195, .21], sides=(10, 7, 5), steps=(5, 3, 2), flare=.42, lobes=2.5, dens=.8)
    C = [(20, 1.10, 1.62, .50), (66, .95, 1.95, .44), (112, 1.12, 1.55, .52), (165, 1.02, 1.92, .46), (208, 1.12, 1.58, .50), (262, .98, 1.86, .52), (318, 1.12, 1.72, .46), (350, .60, 2.36, .50), (75, .52, 2.52, .46), (150, .58, 2.40, .52), (235, .56, 2.48, .50), (20, .05, 2.86, .50)]
    C = [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(R * 1.05, R * .78, R * 1.05) * r(.94, 1.06)) for a, d, y, R in C]
    for i, (c, R) in enumerate(C):
        if i < 7: T.tube([top - A(0, .12, 0), top + (c - top) * .5 - A(0, .06, 0), c - A(0, .1, 0)], [.14, .09, .05], sides=(5, 4, 3), dens=.55)
        elif i < 10: T.tube([top - A(0, .05, 0), top + (c - top) * .5, c], [.13, .08, .05], sides=(5, 3, 0), dens=.45)
        o = c * [1, 0, 1]; T.core(c, R * .80, A(0, 1, 0) + .6 * o, seg=(7, 6, 5), th=((0, 55, 104), (0, 55, 104), (0, 80)), rough=.22, L=.22, Wd=.32, spread=1., crown=base, tone=r(-.05, .03) - .09, dens=.5)
    for i, (c, R) in enumerate(C): o = c * [1, 0, 1]; T.tuft(c, R, 33, .40, PAW, .23, .36, axis=A(0, 1, 0) + .6 * o, tmin=8, tmax=112, crown=base, tone=(-.03, .03), lift=.42, droop=.34, twist=.9)
    return T, dict(h=3.4, leaf='oak', pal=PAL['oak'], bark={'bark': OAKB})
def bough(T, y, a, L, Wd, drop, lv, tone=0., curve=.25, **k):
    """conifer branch: spine with side teeth, roof-shaped"""
    r = T.r; e = A(np.cos(a), 0, np.sin(a)); b = np.cross(e, A(0, 1, 0)); c = T.new('leaf', tone=tone, leaf='needle', **k)
    def X(x, z): return e * (x * L) + b * (z * Wd) + A(0, y - drop * L * x + curve * L * x * x - .30 * Wd * abs(z) * 2, 0)
    S = [(0.06, -.12), (.36, -.50), (.46, -.27), (.70, -.40), (.76, -.17), (1., 0), (.76, .17), (.70, .40), (.46, .27), (.36, .50), (.06, .12)]; J = [(1, 1) if i in (0, 5, 10) else (T.r(.9, 1.12), T.r(.85, 1.15)) for i in range(11)]; S = [(x * j[0], z * j[1]) for (x, z), j in zip(S, J)]
    M = [(.08, 0), (.46, 0), (.76, 0)]
    def tri(l, *q): P = [X(*x) for x in q]; NN = [A(0, .72, 0) + e * (.25 + .5 * x) + b * z * 1.1 for x, z in q]; c.add(l, P, NN, [(x * L, z * Wd) for x, z in q])
    F = {0: [(0, 1, 11), (1, 2, 12), (1, 12, 11), (2, 3, 4), (2, 4, 13), (2, 13, 12), (4, 5, 13), (5, 6, 13), (6, 7, 8), (6, 8, 13), (8, 12, 13), (8, 9, 12), (9, 11, 12), (9, 10, 11)], 2: [(0, 1, 5), (0, 5, 10), (10, 5, 9)], 3: [(0, 1, 5), (0, 5, 9)]}
    F[2] = [(11, 1, 2), (11, 2, 5), (11, 5, 8), (11, 8, 9)]; F[0] = [(11, 1, 12), (1, 2, 12), (2, 3, 13), (12, 2, 13), (3, 4, 13), (4, 5, 13), (5, 6, 13), (6, 7, 13), (7, 8, 13), (8, 12, 13), (8, 9, 12), (9, 11, 12)]
    V = S + M
    for l in lv:
        for t in F[l]: tri(l, *[V[i] for i in t])
    n = max(5, int(L / .062)); o = []
    for i in range(n):
        x = (i + .3) / n
        for sd in (-1, 1): q = sd * (.95 - .5 * x) + T.r(-.12, .12); l = (.30 * (1.15 - x) + .12) * (.62 + .3 * L); o.append((x * L, 0, np.cos(q), np.sin(q), l, .040 * T.r(.85, 1.2), x * .5 + T.r(0, .12)))
    for i in range(3): o.append((L * .7, 0, np.cos((i - 1) * .3), np.sin((i - 1) * .3), L * .33, .036, 1.2))
    c.leaves = np.array(o); return c
def spruce():
    T = Tree(11); r = T.r; T.tube([(0, 0, 0), (0, .25, 0), (0, .8, 0)], [.17, .125, .10], sides=(8, 6, 4), steps=(3, 3, 2), flare=.7, lobes=2.5, dens=1.)
    n = 13; H = 4.4; Y = [.60 + (H - .66) * ((i / n) ** .92) for i in range(n)]; a0 = 0
    for i, y in enumerate(Y):
        f = 1 - i / n; R = 1.24 * f ** .9 + .13; m = [12, 12, 12, 11, 11, 10, 9, 8, 7, 6, 6, 5, 4][i]; a0 += .5 * 6.283 / m + r(-.1, .1); R *= r(.93, 1.05)
        for j in range(m):
            a = a0 + (j + r(-.16, .16)) * 2 * np.pi / m; lv = [0, 2] + ([3] if (j % 2 == i % 2 and i < 12) else [])
            L = R * r(.86, 1.14); bough(T, y + .28 + .20 * f + r(-.06, .06), a, L, min(.60, 2 * np.pi * R / m * .95) * r(.92, 1.1) + .03, .62 - .1 * f + r(-.05, .05), lv, tone=r(-.05, .06) + .05 * (i / n))
    # dark inside, so that no sky shows through the middle
    c = T.new('leaf', dens=.5, leaf='needle', tone=-.30)
    for q, l in enumerate(LV):
        m = (7, 6, 5)[q]; k = 5 if l == 0 else 3; ys = np.linspace(.72, 4.32, k); rr = .30 * (1 - (ys - .72) / 3.66) + .02; an = np.linspace(0, 2 * np.pi, m + 1)
        for i in range(k - 1):
            for j in range(m):
                X = lambda I, J: (A(np.cos(an[J]) * rr[I], ys[I], np.sin(an[J]) * rr[I]), A(np.cos(an[J]), .4, np.sin(an[J])), (an[J] * .3, ys[I]))
                for t in (((i, j), (i, j + 1), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i + 1, j))): v = [X(*x) for x in t]; c.add(l, *[[x[z] for x in v] for z in range(3)])
    c.leaves = T.scatter(np.array([[0, .7], [1.9, 4.4]]), .3, .15, .5, fan=(1, 12))
    for a in range(3): T.paw(A(0, 4.22, 0), A(np.cos(a * 2.1) * .16, 1, np.sin(a * 2.1) * .16), A(np.cos(a * 2.1), .3, np.sin(a * 2.1)), .34, [(0, -.0), (.2, -.2), (1, 0), (.2, .2)], .2, .16, leaf='needle', tone=.12)
    return T, dict(h=4.4, leaf='needle', pal=PAL['spruce'], bark={'bark': SPRB})
BEB = bark((168, 156, 136), (126, 112, 94), (206, 194, 170), (3., 4.), rel=.006); PIB0 = bark((128, 92, 64), (70, 46, 32), (172, 130, 92), (2.6, 13)); PIB1 = bark((204, 130, 72), (146, 86, 48), (228, 166, 104), (3., 8), mk=0)
def PIB(P, U, sd, Nn, hy): x0, h0 = PIB0(P, U, sd, Nn, hy); x1, h1 = PIB1(P, U, sd, Nn, hy); t = ss(1.3, 2.7, P[:, 1] + .5 * (vn(P, 4, 2) - .5)); return mix(x0, x1, t), h0 * (1 - t) + h1 * t
BP = [[(0, 0), (.48, -.40), (.62, -.20), (1.05, .0), (.66, .22), (.42, .42)], [(0, 0), (.42, -.42), (.94, -.22), (.72, .02), (.90, .26), (.46, .42)]]
def beech():
    T = Tree(21); r = T.r; top = A(.02, 1.5, .02); base = A(0, 1.6, 0)
    T.tube([(0, 0, 0), (0, .2, 0), (.02, .8, 0), top, (.0, 3.05, .0)], [.19, .15, .125, .115, .02], sides=(9, 6, 4), steps=(6, 4, 2), flare=.6, lobes=2.5, dens=.8)
    C = [(10, .62, 1.42, .42), (82, .66, 1.34, .44), (155, .64, 1.46, .42), (228, .66, 1.36, .44), (300, .64, 1.50, .42), (40, .72, 2.02, .44), (112, .68, 2.12, .42), (186, .74, 2.00, .45), (258, .70, 2.10, .43), (330, .72, 2.06, .44), (20, .44, 2.68, .42), (140, .46, 2.74, .42), (262, .44, 2.66, .44), (60, .08, 3.24, .40)]
    C = [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(R * 1.1, R * .74, R * 1.1) * r(.93, 1.07)) for a, d, y, R in C]
    for i, (c, R) in enumerate(C):
        s0 = A(.01, max(1.0, c[1] - .62), .01)
        if i < 13: T.tube([s0, s0 + (c - s0) * .5 + A(0, -.03, 0), c], [.065, .045, .025], sides=(4, 3, 0 if i > 4 else 3), dens=.45)
        o = c * [1, 0, 1]; T.core(c, R * .80, A(0, 1, 0) + .7 * o, seg=(6, 6, 4), th=((0, 55, 104), (0, 88), (0, 80)), rough=.18, L=.18, Wd=.34, spread=1., crown=base, tone=r(-.05, .03) - .09, dens=.5)
    for i, (c, R) in enumerate(C): o = c * [1, 0, 1]; T.tuft(c, R, 28, .36, BP, .2, .32, axis=A(0, 1, 0) + .7 * o, tmin=8, tmax=112, crown=base, tone=(-.03, .03), lift=.40, droop=.30, twist=.7)
    return T, dict(h=3.8, leaf='beech', pal=PAL['beech'], bark={'bark': BEB})
BIP = [[(0, 0), (.36, -.26), (.58, -.13), (1.05, .0), (.70, .15), (.44, .28)], [(0, 0), (.40, -.28), (.90, -.12), (.74, .03), (1.05, .14), (.44, .24)]]
def birch():
    T = Tree(35); r = T.r; ax = [(0, 0, 0), (.02, .3, 0), (.07, 1.0, .03), (.03, 1.8, .02), (-.04, 2.55, -.03)]; at = lambda y: A(np.interp(y, [p[1] for p in ax], [p[0] for p in ax]), y, np.interp(y, [p[1] for p in ax], [p[2] for p in ax])); base = A(0, 1.2, 0)
    T.tube(ax, [.125, .10, .085, .06, .022], sides=(8, 6, 4), steps=(7, 4, 3), flare=.5, lobes=2., dens=1.2)
    C = [(15, .66, 1.36, .28), (95, .62, 1.24, .28), (170, .68, 1.40, .30), (248, .62, 1.22, .28), (318, .66, 1.44, .28), (55, .56, 1.86, .29), (135, .54, 1.94, .28), (215, .58, 1.80, .30), (290, .54, 1.96, .28), (0, .34, 2.34, .28), (120, .32, 2.42, .27), (240, .34, 2.30, .28), (30, .02, 2.72, .26)]
    C = [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(R * 1.12, R * .72, R * 1.12) * r(.9, 1.1)) for a, d, y, R in C]
    for i, (c, R) in enumerate(C):
        if i < 12: s0 = at(max(.85, c[1] - .50)); T.tube([s0, s0 + (c - s0) * .55 + A(0, .07, 0), c], [.042, .03, .016], sides=(3, 3, 3 if i < 5 else 0), dens=.55)
        o = c * [1, 0, 1]; T.core(c, R * .66, A(0, 1, 0) + .8 * o, seg=(5, 5, 4), th=((0, 95), (0, 90), (0, 85)), rough=.2, L=.15, Wd=.34, spread=1., crown=base, tone=r(-.05, .03) - .09, dens=.5)
    for i, (c, R) in enumerate(C):
        o = c * [1, 0, 1]; T.tuft(c, R, 21, .34, BIP, .16, .30, axis=A(0, 1, 0) + .8 * o, tmin=8, tmax=100, crown=base, tone=(-.04, .04), lift=.36, droop=.50, twist=.7)
        if i < 9:                                                                                       # hanging twigs
            for j in range(4): a = np.arctan2(c[2], c[0]) + (j - 1.5) * .8 + r(-.2, .2); e = A(np.cos(a), 0, np.sin(a)); T.paw(c + e * R[0] * .85, A(0, -1, 0) + e * .28, e + A(0, .35, 0), .46 * r(.8, 1.2), BIP[j % 2], .16, .30, droop=.05, tone=r(-.10, -.02), lv=[0, 2] if j % 2 else [0] + [3] * (j == 2))
    return T, dict(h=3., leaf='birch', pal=PAL['birch'], bark={'bark': birchbark})
PIP = [[(0, 0), (.36, -.36), (.56, -.16), (1.08, .0), (.58, .17), (.40, .35)], [(0, 0), (.44, -.36), (.60, -.14), (1.04, .05), (.50, .18), (.32, .33)]]
def pine():
    T = Tree(42); r = T.r; ax = [(0, 0, 0), (.01, .3, 0), (.07, 1.2, .04), (.0, 2.4, .05), (-.05, 3.4, -.03), (.0, 4.3, .0)]; at = lambda y: A(*[np.interp(y, [p[1] for p in ax], [p[k] for p in ax]) for k in range(3)]); base = A(0, 2.7, 0)
    T.tube(ax, [.19, .155, .13, .115, .09, .035], sides=(9, 6, 4), steps=(8, 5, 3), flare=.55, lobes=2.5, dens=.8)
    C = [(30, .92, 2.98, .46), (118, .84, 3.18, .44), (190, .94, 2.86, .46), (262, .82, 3.12, .44), (330, .90, 3.34, .42), (75, .52, 3.72, .44), (160, .58, 3.66, .42), (235, .56, 3.80, .44), (310, .50, 3.96, .40), (20, .06, 4.42, .42), (205, .66, 2.20, .27)]
    C = [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(R * 1.15, R * .56, R * 1.15) * r(.93, 1.07)) for a, d, y, R in C]
    for i, (c, R) in enumerate(C):
        if i != 9: s0 = at(c[1] - .42); T.tube([s0, s0 + (c - s0) * .5 + A(0, -.04, 0), c - A(0, .04, 0)], [.062, .05, .03], sides=(5, 4, 3), dens=.7)
        o = c * [1, 0, 1]; T.core(c, R * .80, A(0, 1, 0) + .25 * o, seg=(6, 6, 4), th=((0, 55, 104), (0, 90), (0, 85)), rough=.2, L=.2, Wd=.14, spread=1., crown=base, tone=r(-.05, .03) - .09, dens=.55)
    for i, (c, R) in enumerate(C): o = c * [1, 0, 1]; T.tuft(c, R, 37 if i < 10 else 14, .41, PIP, .2, .17, axis=A(0, 1, 0) + .25 * o, tmin=4, tmax=98, crown=base, tone=(-.05, .05), lift=.62, droop=.06, twist=.9, needles=True)
    return T, dict(h=4.8, leaf='needle', pal=PAL['pine'], bark={'bark': PIB})
BUC = [(0, .02, .50, .46), (25, .44, .34, .38), (100, .46, .30, .36), (172, .48, .36, .36), (245, .44, .28, .38), (318, .48, .32, .34)]
def bush():
    T = Tree(51); r = T.r; base = A(0, -.1, 0)
    C = [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(R * 1.05, R * .90, R * 1.05) * r(.93, 1.07)) for a, d, y, R in BUC]
    for i, (c, R) in enumerate(C): o = c * [1, 0, 1]; T.core(c, R * .82, A(0, 1, 0) + .7 * o, seg=(7, 6, 6), th=((0, 45, 85, 125), (0, 55, 115), (0, 95)), rough=.18, L=.16, Wd=.34, spread=1., low=False, crown=base, tone=r(-.05, .03) - .14, dens=.7)
    for i, (c, R) in enumerate(C): o = c * [1, 0, 1]; T.tuft(c, R, 46, .24, BP, .16, .34, axis=A(0, 1, 0) + .7 * o, tmin=6, tmax=118, crown=base, tone=(-.04, .04), lift=.42, droop=.3, twist=.8)
    for c in T.ch:
        for l in LV: c.tri[l] = [(np.maximum(t[0], [-9, 0, -9]), t[1], t[2]) for t in c.tri[l] if t[0][:, 1].max() > .01]
    return T, dict(h=.95, leaf='beech', pal=PAL['bush'], bark={})
def snow_on(T, p, q, r0, r1, h=.6, lv=(0, 2)):
    """cushion of snow along the upper side of a branch"""
    p, q = np.asarray(p, float), np.asarray(q, float); d = N(q - p); L = np.linalg.norm(q - p)
    if abs(d[1]) > .88 or L < .05: return
    b = N(np.cross(A(0, 1, 0), d)); n = N(np.cross(d, b)); c = T.new('snow', dens=.6); S = lambda x, r, k: p + d * x * L + b * r * 1.25 * k + n * (r * .35 if k else r * (1 + h) + .012)
    V = {}; pts = [(0., 0, r0 * .8), (.35, -1, r0 * .65 + r1 * .35), (.35, 0, r0 * .65 + r1 * .35), (.35, 1, r0 * .65 + r1 * .35), (1., 0, r1)]
    for l in lv:
        for t in ((0, 1, 2), (0, 2, 3), (4, 2, 1), (4, 3, 2)) if l == 0 else ((0, 1, 4), (0, 4, 3)): X = [pts[i] for i in t]; c.add(l, [S(x, r, k) for x, k, r in X], [n + b * k * .8 for x, k, r in X], [(x * L, k * r) for x, k, r in X])
def bare(fn, twigs=5, len_=1.05, up=.45, sag=0., thick=1., drop=0):
    """winter version of a broadleaf tree: the same trunk and limbs, twigs instead of the leaf masses, snow cushions"""
    S, o = fn(); T = Tree(77); r = T.r; T.ch = [c for c in S.ch if c.kind == 'bark']; T.limbs = S.limbs; cores = [c for c in S.cores]
    for n, (pts, rad, k) in enumerate(S.limbs[1:]):
        for i in range(len(pts) - 1): snow_on(T, pts[i], pts[i + 1], rad[i], rad[i + 1])
    ends = [np.asarray(p[-1]) for p, _, _ in S.limbs]; wood = [c for c in S.ch if c.kind == 'bark']; gid = 0
    for n, (c, R) in enumerate(cores):
        k = int(np.argmin([np.sum((e - c) ** 2) for e in ends])); lp, lr, _ = S.limbs[k]; near_ = np.sum((ends[k] - c) ** 2) < .06; R = R / .86 / .8; o_ = N(c * [1, 0, 1] + 1e-6) if np.hypot(c[0], c[2]) > .12 else A(0, 0, 0); a0 = r(0, 6.3)
        for j in range(twigs):
            a = a0 + j * 6.283 / twigs + r(-.3, .3); e = N(A(np.cos(a), 0, np.sin(a)) * .8 + o_ * .55 + A(0, up + r(-.15, .55), 0)); L = float(np.mean(R)) * len_ * r(.85, 1.25); p0 = ends[k] if near_ else c - A(0, .2, 0); rt = (.034 if j else .045) * thick
            if near_ and j >= 3: p0 = lp[1] + (lp[-1] - lp[1]) * r(.15, .75); L *= .9                          # some twigs leave the limb before its end
            if j == 0: e = N(e * .4 + N(lp[-1] - lp[-2]) + A(0, .1, 0)); L *= 1.1
            b = N(np.cross(e, A(0, 1, 0))); m = p0 + e * L * .5 + b * r(-.07, .07); q = p0 + e * L + A(0, .06 - sag, 0) + b * r(-.06, .06); gid += 1; start = len(T.ch); w1 = .4 + .6 * (j == 0)
            T.tube([p0, m, q], [rt, rt * .68, .004], sides=(3, 3, 3), steps=(None, 2, 2), dens=.6, lim=False)
            if j > 1: T.ch[-1].tri[3] = []
            snow_on(T, p0, m, rt, rt * .7, 1., lv=(0, 2)); snow_on(T, m, q, rt * .75, .010, 1.1, lv=(0,))
            if near_ and not wood[k].tri[3]:                                                             # farthest level: one long branch from the trunk
                T.ch[start].tri[3] = []
                if j == 0: T.tube([lp[0], q], [lr[0] * .9, .004], sides=(0, 0, 3), steps=(None, None, 2), dens=.6, lim=False)
            for x in T.ch[start:]: x.opt = gid; x.prio = w1 + .2 * (j < 3) + r(0, .4)
            for i, (s_, sd) in enumerate(((.45, 1), (.68, -1), (.30, -1))[:3 if twigs < 6 else 2]):
                w = m + (q - m) * (s_ - .5) * 2 if s_ > .5 else p0 + (m - p0) * s_ * 2; f = N(e * .7 + b * sd * .75 + A(0, .30 - sag * 2, 0)); l = L * r(.38, .55); t = T.new('bark', dens=.6, snow=.9); u = N(np.cross(f, A(0, 1, 0))); v = np.cross(u, f); h = .018 * thick
                for lv in (0, 2) if i == 0 else (0,): t.add(lv, [w - u * h, w + u * h, w + f * l], [v - u * .3, v + u * .3, v], [(0, -h), (0, h), (l, 0)]); t.add(lv, [w - v * h * 1.4, w + v * h * 1.4, w + f * l], [u, u, u], [(0, -h), (0, h), (l, 0)])
                t.opt = gid * 100 + i; t.prio = r(-.2, .3); t.parent = gid
            for i in range(drop):                                                                       # birch: fine hanging twigs
                w = m + (q - m) * (.1 + .8 * i / max(1, drop - 1)); l = r(.22, .42); f = N(A(0, -1, 0) + e * .25); t = T.new('bark', dens=.5, snow=.2); h = .012
                for lv in (0, 2) if i == 0 else (0,): t.add(lv, [w - b * h, w + b * h, w + f * l], [e + A(0, .4, 0)] * 3, [(0, -h), (0, h), (l, 0)])
                t.opt = gid * 100 + 50 + i; t.prio = r(-.2, .5); t.parent = gid
    T.cores = []; o['winter'] = .5; return T, o
def bushw():
    T = Tree(52); r = T.r
    for a, d, y, R in BUC:                                                                              # twigs with snow, a few dry leaves
        c = A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d); T.core(c - A(0, .03, 0), A(R, R * .80, R), A(0, 1, 0) + .5 * c * [1, 0, 1], seg=(7, 6, 6), th=((0, 45, 85, 125), (0, 55, 115), (0, 95)), rough=.22, L=.12, Wd=.2, spread=1., low=False, crown=A(0, -.1, 0), tone=-.08, dens=.8); C = c
        T.tuft(c, A(R, R * .84, R), 34, .24, BP, .16, .30, axis=A(0, 1, 0) + .7 * c * [1, 0, 1], tmin=20, tmax=118, crown=A(0, -.1, 0), tone=(-.05, .05), lift=.40, droop=.3, twist=.8)
        for j in range(8): b = r(0, 6.3); e = N(A(np.cos(b), r(.5, 1.6), np.sin(b))); T.tube([c + e * R * .55, c + e * R * r(1.15, 1.4)], [.017, .004], sides=(3, 3 if j % 2 else 0, 0), dens=.8, lim=False)
    T.cores = T.cores[:0]
    for c in T.ch:
        for l in LV: c.tri[l] = [(np.maximum(t[0], [-9, 0, -9]), t[1], t[2]) for t in c.tri[l] if t[0][:, 1].max() > .01]
    return T, dict(h=.95, leaf='beech', pal=((48, 36, 22), (112, 84, 44), (168, 132, 74)), bark={'bark': bark((112, 80, 52), (64, 44, 30), (150, 112, 76), mk=0)}, winter=.40)
def snowy(fn, w):
    def f(): T, o = fn(); o['winter'] = w; o['pal'] = [tuple(np.array(c) * A(.80, .84, .90)) for c in o['pal']]; return T, o
    return f
SP = dict(tree_oak=oak, tree_beech=beech, tree_birch=birch, tree_spruce=spruce, tree_pine=pine, bush=bush, tree_oak_winter=lambda: bare(oak, 5, 1.3), tree_beech_winter=lambda: bare(beech, 5, 1.3, up=.7), tree_birch_winter=lambda: bare(birch, 4, 1.5, up=.35, sag=.05, thick=.75, drop=3), tree_spruce_winter=snowy(spruce, .62), tree_pine_winter=snowy(pine, .62), bush_winter=bushw)
# ceilings: triangles, vertices of the files in the game today (bush_winter: those of bush)
LIM = dict(tree_oak=((1888, 3813), (1395, 3010), (250, 603)), tree_beech=((1658, 2848), (672, 1097), (438, 630)), tree_birch=((1034, 2661), (560, 1434), (473, 1297)), tree_spruce=((2087, 4496), (1154, 2507), (248, 423)), tree_pine=((2076, 4312), (818, 1656), (247, 345)), bush=((2078, 3380), (948, 1812), (220, 244)),
    tree_oak_winter=((1857, 3824), (838, 1751), (227, 502)), tree_beech_winter=((1797, 3815), (513, 977), (232, 531)), tree_birch_winter=((1808, 3789), (491, 933), (232, 551)), tree_spruce_winter=((2085, 4354), (1176, 2542), (250, 464)), tree_pine_winter=((2066, 4397), (843, 1733), (243, 320)), bush_winter=((2078, 3380), (948, 1812), (220, 244)))
if __name__ == '__main__':
    for nm in sys.argv[1:]:
        T, o = SP[nm]()
        if 'winter' not in nm:                                                                          # farthest summer level: no limbs, the bigger leaf masses hide them
            for c in [c for c in T.ch if c.kind == 'bark'][1:]: c.tri[3] = []
        T.cull(); T.trim(dict(zip(LV, LIM[nm]))); h = o.pop('h'); T.fit(h); bake(T, 0, 1024, 2, name=nm, y1=h, nr=512, share=[(2, nm + '.lod2')], node=nm, **o)
        bake(T, 3, 128, 4, name=nm + '.lod3', y1=h, normal=False, q=82, node=nm + '.lod3', **o)
