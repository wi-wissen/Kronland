import os, sys, numpy as np
from tree import *
PAL = dict(oak=((23, 39, 17), (56, 79, 27), (103, 120, 44)), beech=((40, 66, 24), (90, 130, 42), (150, 178, 70)), birch=((76, 100, 30), (142, 164, 54), (202, 208, 96)), spruce=((15, 30, 18), (40, 70, 37), (100, 130, 62)), pine=((24, 32, 18), (58, 74, 40), (116, 130, 74)), bush=((40, 64, 22), (88, 122, 38), (146, 168, 62)))
OAKB = bark((134, 98, 64), (70, 46, 30), (182, 142, 98)); SPRB = bark((112, 76, 48), (56, 36, 24), (156, 112, 74), (3.5, 15))
PAW = [[(0, 0), (.50, -.54), (.62, -.24), (.98, .04), (.66, .26), (.40, .56)], [(0, 0), (.46, -.52), (.90, -.30), (.68, .02), (.94, .28), (.50, .54)], [(0, 0), (.56, -.46), (.92, -.20), (.88, .16), (.60, .22), (.44, .56)]]
RND = [[(0, 0), (.48, -.50), (.90, -.32), (1.02, .06), (.80, .38), (.42, .50)], [(0, 0), (.40, -.46), (.78, -.44), (.98, -.02), (.90, .32), (.46, .52)]]
SEG, TH = (10, 8, 6), ((0, 36, 66, 94, 120), (0, 48, 86, 118), (0, 72, 116))
def masses(T, C, base, tilt, L, Wd, n, size, shape=RND, scal=.09, rough=.13, seg=SEG, th=TH, tmin=62, tmax=116, lift=.30, droop=.30, dens=1., var=.03, needles=False, twist=.6, out=.97, **k):
    """rounded leaf masses with small painted leaves; a few modelled sprays break the edge"""
    r = T.r; tn = [r(-var, var) for _ in C]
    for (c, R), t in zip(C, tn): T.core(c, R, A(0, 1, 0) + tilt * c * [1, 0, 1], seg=seg, th=th, rough=rough, L=L, Wd=Wd, spread=.8, crown=base, mixn=.25, tone=t, dens=dens, scal=scal, needles=needles)
    for (c, R), t in zip(C, tn): T.tuft(c, R, n, size, shape, L, Wd, axis=A(0, 1, 0) + tilt * c * [1, 0, 1], tmin=tmin, tmax=tmax, crown=base, tone=t, lift=lift, droop=droop, twist=twist, fine='needle' if needles else True, out=out, dens=dens, half=2, third=6, **k)
def ring(T, L, k=(1.06, .80, 1.06), v=.05): return [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(*k) * R * T.r(1 - v, 1 + v)) for a, d, y, R in L]
def leaves(T, C, base, rows, size, L, Wd, tilt=.5, every=(2, 5), var=.05):
    """leafy outline: rows of small single leaves (kite, two triangles) standing off a leaf mass; one patch per mass"""
    r = T.r
    for c, R in C:
        ax = N(A(0, 1, 0) + tilt * np.asarray(c) * [1, 0, 1]); u = N(np.cross(ax, A(.3, .1, 1))); v = np.cross(ax, u); ch = T.new('leaf', tone=r(-var, var)); ch.soft = .5; ch.along = 0; ch.calm = 1; ch.fr = 1; o = []; i = 0
        for th, n in rows:
            for j in range(n):
                t = np.radians(th + r(-9, 9)); a = (j + r(-.4, .4)) * 2 * np.pi / n; e = u * np.cos(a) + v * np.sin(a); d = ax * np.cos(t) + e * np.sin(t); g = N(e * np.cos(t) - ax * np.sin(t) + d * r(.35, .75)); b = N(np.cross(d, g)); g = N(g + b * r(-.5, .5)); b = N(np.cross(d, g)); l = size * r(.75, 1.3); w = l * r(.25, .32); p = c + d * R * .97 - g * l * .30
                if any((((p + g * l * .8 - k) / z) ** 2).sum() < .9 for k, z in T.cores): continue
                i += 1; n_ = N(N(d / R) * .7 + .3 * N(p - base) + A(0, .15, 0)); kx, ky = (i - 1) % 8 * size * 1.45, (i - 1) // 8 * size * 1.05; U = lambda x, y: (kx + x, ky + y); o += [(kx + r(-.3, .8) * l, ky + r(-.35, .35) * l, np.cos(z), np.sin(z), L * r(.8, 1.2), L * Wd, r(0, 1)) for z in np.asarray([r(-.7, .7) for _ in range(12)])]
                q = [p, p + g * l * .42 - b * w, p + g * l, p + g * l * .5 + b * w]; f = [U(0, 0), U(l * .42, -w), U(l, 0), U(l * .5, w)]
                ch.add(0, [q[k] for k in (0, 1, 2)], [n_] * 3, [f[k] for k in (0, 1, 2)]); ch.add(0, [q[k] for k in (0, 2, 3)], [n_] * 3, [f[k] for k in (0, 2, 3)])
                if i % every[0] == 0: ch.add(2, [q[k] for k in (0, 1, 2)], [n_] * 3, [f[k] for k in (0, 1, 2)])
        ch.leaves = np.array(o)
def oak():
    T = Tree(7); r = T.r; top = A(.05, 1.0, .03); base = A(0, 1.15, 0)
    T.tube([(0, 0, 0), (.0, .22, .0), (.03, .6, .02), top], [.29, .235, .195, .21], sides=(10, 7, 5), steps=(5, 3, 2), flare=.42, lobes=2.5, dens=.8)
    C = ring(T, [(18, .98, 1.66, .57), (92, 1.00, 1.52, .60), (160, .96, 1.74, .56), (232, 1.00, 1.56, .60), (300, .98, 1.70, .56), (52, .50, 2.32, .56), (172, .52, 2.42, .54), (285, .50, 2.28, .58), (20, .06, 2.80, .50)])
    for i, (c, R) in enumerate(C):
        if i < 5: T.tube([top - A(0, .12, 0), top + (c - top) * .5 - A(0, .06, 0), c - A(0, .1, 0)], [.14, .09, .05], sides=(5, 4, 3), dens=.55)
        elif i < 8: T.tube([top - A(0, .05, 0), top + (c - top) * .5, c], [.13, .08, .05], sides=(5, 3, 0), dens=.45)
    masses(T, C, base, .55, .125, .34, 0, .27); leaves(T, C, base, ((52, 9), (78, 15), (95, 16)), .19, .125, .34, .55, every=(2, 12))
    return T, dict(h=3.4, leaf='oak', pal=PAL['oak'], bark={'bark': OAKB}, rim=.20)
def bough(T, y, a, L, Wd, drop, lv, tone=0., up_=.16, short=False, **k):
    """spruce branch: narrow tapering bough, bent down with a slightly rising tip; comb of fine needle strokes painted along it"""
    r = T.r; e = A(np.cos(a), 0, np.sin(a)); b = np.cross(e, A(0, 1, 0)); c = T.new('leaf', tone=tone, leaf='needle', **k); c.soft = .35; c.along = 0
    o0 = np.zeros(3) if np.ndim(y) == 0 else np.array([y[0], 0, y[2]]); y = y if np.ndim(y) == 0 else y[1]
    X = lambda x, z: o0 + e * (x * L * .97) + b * (z * Wd) + A(0, y - drop * L * x + up_ * L * x ** 3 - .55 * Wd * abs(z), 0)
    Z = [(.10, .14), (.33, .52), (.38, .28), (.57, .42), (.62, .21), (.80, .28), (.85, .10)]; J = [r(.88, 1.14) for _ in range(14)]
    V = [(.0, 0)] + [(x, -z * J[i]) for i, (x, z) in enumerate(Z)] + [(1., 0)] + [(x, z * J[7 + i]) for i, (x, z) in enumerate(Z)][::-1] + [(.38, 0), (.63, 0), (.84, 0)]   # 0, 1-7, 8, 9-15, spine 16-18
    H_ = [(0, 1, 16), (1, 2, 16), (2, 3, 16), (3, 4, 17), (16, 3, 17), (4, 5, 17), (5, 6, 18), (17, 5, 18), (6, 8, 18)]; mir = lambda i: 16 - i if 0 < i < 16 else i
    F = {0: H_ + [tuple(mir(i) for i in q) for q in H_], 2: (lambda q: q + [tuple(mir(i) for i in t) for t in q])([(0, 2, 16), (2, 3, 16), (16, 3, 4), (16, 4, 8)]), 3: [(0, 2, 8), (0, 8, 14)]}
    if short: F[0], F[2] = F[2], F[3]; c.opt = len(T.ch) + 5000; c.prio = r(0, 1)
    for l in lv:
        for t in F[l]: q = [V[i] for i in t]; c.add(l, [X(*x) for x in q], [A(0, .85, 0) + e * (.15 + .5 * x) + b * z * .8 for x, z in q], [(x * L, z * Wd) for x, z in q])
    o = []; st = .024; n = int(L / st)
    for i in range(n):                                                                                  # comb: pairs of fine strokes, shorter towards the tip
        x = i / n; hw_ = Wd * np.interp(x + .12, [0, .34, .70, 1.], [.12, .50, .36, .06])
        for sd in (-1, 1): q = sd * r(.38, .80); o.append((x * L, 0, np.cos(q), np.sin(q), hw_ / np.sin(abs(q)) * r(.92, 1.16) * r(.7, 1.05) + .02, .0085, x + r(0, .10)))
    for q in (-.16, 0, .16): o.append((L * .84, 0, np.cos(q), np.sin(q), L * .16, .012, 2.))
    c.leaves = np.array(o); return c
def skirt(T, y, R, drop, m, lv, tone=-.12, jag=.18, ph=0., inner=.10):
    """whorl as a closed skirt with a finely toothed edge, needles painted down the slope"""
    r = T.r; c = T.new('leaf', tone=tone, leaf='needle'); c.soft = .35
    for l in lv:
        k = m if l == 0 else max(5, m * 2 // 3); a = ph + np.arange(k + 1) * 2 * np.pi / k; rr = R * (1 + jag * np.where(np.arange(k + 1) % 2, 1, -1)); rr[-1] = rr[0]; P = lambda f, j: A(np.cos(a[j]) * (inner + (rr[j] - inner) * f), y - drop * R * f + .10 * R * f ** 3 - (.05 * R if j % 2 == 0 else 0) * f, np.sin(a[j]) * (inner + (rr[j] - inner) * f)); NN = lambda j: A(np.cos(a[j]) * .7, .75, np.sin(a[j]) * .7); U = lambda f, j: (np.cos(a[j]) * R * f * 1.1, np.sin(a[j]) * R * f * 1.1)
        for j in range(k): c.add(l, [P(0, j), P(1, j), P(1, j + 1)], [NN(j), NN(j), NN(j + 1)], [U(.06, j), U(1, j), U(1, j + 1)]); c.add(l, [P(0, j), P(1, j + 1), P(0, j + 1)], [NN(j), NN(j + 1), NN(j + 1)], [U(.06, j), U(1, j + 1), U(.06, j + 1)])
    o = []
    for q in np.arange(.05, 1.1, .085 / max(R, .3)):
        for i in range(int(2 * np.pi * q * R / .034) + 3): w = r(0, 6.283); d = w + r(-.25, .25); o.append((np.cos(w) * R * q, np.sin(w) * R * q, np.cos(d), np.sin(d), .13, .0125, -q * R + r(0, .06)))
    c.leaves = np.array(o); return c
def spruce(V=os.environ.get('SV', 'C')):
    T = Tree(11); r = T.r; T.tube([(0, 0, 0), (0, .25, 0), (0, .8, 0), (0, 4.0, 0)], [.16, .12, .10, .03], sides=(8, 5, 4), steps=(4, 3, 2), flare=.7, lobes=2.5, dens=.6)
    H = 4.4; n = {'A': 11, 'B': 12, 'C': 11}[V]; a0 = 0
    for i in range(n):
        q = i / (n - 1); y = .78 + (H - 1.06) * q ** .82; R = 1.0 * (1 - q) ** .95 + .15; lv = (0, 2, 3); a0 += 2.4
        if V != 'B': skirt(T, y + .16 + .1 * (1 - q), R * (1. if V == 'A' else .74), .62, max(8, int(20 * (1 - q)) // 2 * 2 + 4) if V == 'A' else (8 if q < .7 else 6), (0, 2, 3), ph=a0, tone=0 if V == 'A' else -.16, jag=.12 if V == 'A' else .10)
        if V != 'A':
            m = int(round((11 if V == 'B' else 8) * (1 - q) ** .7 + 4.4))
            for j in range(m): a = a0 + (j + r(-.12, .12)) * 2 * np.pi / m; L = R * r(.90, 1.10); bough(T, y + .24 + .10 * (1 - q), a, L, min(.27, .13 + .15 * L) * r(.95, 1.08), .60 + r(-.04, .04), (0, 2, 3) if j % 2 == 0 else (0, 2), tone=r(-.03, .03))
    T.tube([(0, 4.0, 0), (0, 4.4, 0)], [.045, .003], kind='bark', sides=(4, 3, 3), dens=.6, lim=False); T.ch[-1].kind = 'leaf'; T.ch[-1].leaf = 'needle'; T.ch[-1].tone = .15; T.ch[-1].leaves = T.scatter(np.array([[0, 0], [.4, .2]]), .12, .1, .3)
    return T, dict(h=4.4, leaf='needle', pal=PAL['spruce'], bark={'bark': SPRB}, rim=0., leafk=1.15)
BEB = bark((168, 156, 136), (126, 112, 94), (206, 194, 170), (3., 4.), rel=.006); PIB0 = bark((128, 92, 64), (70, 46, 32), (172, 130, 92), (2.6, 13)); PIB1 = bark((204, 130, 72), (146, 86, 48), (228, 166, 104), (3., 8), mk=0)
def PIB(P, U, sd, Nn, hy): x0, h0 = PIB0(P, U, sd, Nn, hy); x1, h1 = PIB1(P, U, sd, Nn, hy); t = ss(1.0, 2.1, P[:, 1] + .5 * (vn(P, 4, 2) - .5)); return mix(x0, x1, t), h0 * (1 - t) + h1 * t
BP = [[(0, 0), (.48, -.40), (.62, -.20), (1.05, .0), (.66, .22), (.42, .42)], [(0, 0), (.42, -.42), (.94, -.22), (.72, .02), (.90, .26), (.46, .42)]]
def beech():
    T = Tree(21); r = T.r; top = A(.02, 1.5, .02); base = A(0, 1.6, 0)
    T.tube([(0, 0, 0), (0, .2, 0), (.02, .8, 0), top, (.0, 3.0, .0)], [.17, .135, .115, .105, .02], sides=(9, 6, 4), steps=(6, 4, 2), flare=.6, lobes=2.5, dens=.8)
    C = ring(T, [(10, .42, 1.50, .43), (130, .43, 1.42, .44), (250, .42, 1.54, .43), (70, .42, 2.10, .44), (190, .43, 2.18, .43), (310, .42, 2.06, .45), (20, .27, 2.70, .41), (200, .26, 2.78, .40), (60, .03, 3.22, .34)], (1.05, .90, 1.05))
    for i, (c, R) in enumerate(C[:8]):
        s0 = A(.01, max(1.0, c[1] - .62), .01); T.tube([s0, s0 + (c - s0) * .5 + A(0, -.03, 0), c], [.065, .045, .025], sides=(4, 3, 3 if i < 5 else 0), dens=.45)
    masses(T, C, base, .5, .10, .36, 0, .22, scal=.10); leaves(T, C, base, ((50, 7), (78, 11), (96, 12)), .165, .10, .36, .5, every=(4, 3))
    return T, dict(h=3.8, leaf='beech', pal=PAL['beech'], bark={'bark': BEB})
BIP = [[(0, 0), (.36, -.26), (.58, -.13), (1.05, .0), (.70, .15), (.44, .28)], [(0, 0), (.40, -.28), (.90, -.12), (.74, .03), (1.05, .14), (.44, .24)]]
def birch():
    T = Tree(35); r = T.r; ax = [(0, 0, 0), (.02, .3, 0), (.07, 1.0, .03), (.03, 1.8, .02), (-.04, 2.55, -.03)]; at = lambda y: A(np.interp(y, [p[1] for p in ax], [p[0] for p in ax]), y, np.interp(y, [p[1] for p in ax], [p[2] for p in ax])); base = A(0, 1.2, 0)
    T.tube(ax, [.125, .10, .085, .06, .022], sides=(8, 6, 4), steps=(7, 4, 3), flare=.5, lobes=2., dens=1.2)
    C = ring(T, [(15, .46, 1.38, .25), (105, .44, 1.24, .25), (195, .47, 1.42, .26), (285, .45, 1.22, .25), (60, .40, 1.86, .25), (180, .42, 1.92, .25), (300, .40, 1.82, .26), (20, .22, 2.30, .24), (200, .21, 2.40, .24), (30, .02, 2.74, .22)], (1.08, .86, 1.08))
    for i, (c, R) in enumerate(C[:9]): s0 = at(max(.85, c[1] - .50)); T.tube([s0, s0 + (c - s0) * .55 + A(0, .07, 0), c], [.042, .03, .016], sides=(3, 3, 3 if i < 5 else 0), dens=.55)
    masses(T, C, base, .6, .09, .34, 0, .20, seg=(8, 6, 6), th=((0, 48, 88, 118), (0, 58, 112), (0, 72, 116)), scal=.12, dens=.8); leaves(T, C, base, ((56, 6), (88, 8)), .15, .09, .34, .6, every=(5, 6))
    for i, (c, R) in enumerate(C[:9]):                                                                 # hanging twigs
        for j in range(4): a = np.arctan2(c[2], c[0]) + (j - 1.5) * .8 + r(-.2, .2); e = A(np.cos(a), 0, np.sin(a)); T.paw(c + e * R[0] * .84 - A(0, .06, 0), A(0, -1, 0) + e * .16, e + A(0, .35, 0), .38 * r(.8, 1.2), BIP[j % 2], .09, .34, droop=.05, tone=r(-.06, 0), lv=[0, 2] if j % 2 else [0] + [3] * (j == 2), fine=True, dens=.8)
    return T, dict(h=3., leaf='birch', pal=PAL['birch'], bark={'bark': birchbark})
BRI = [[(0, 0), (.86, -.56), (.62, -.20), (1.04, -.06), (.62, .16), (.90, .50)], [(0, 0), (.78, -.62), (.60, -.22), (1., .08), (.60, .24), (.82, .60)]]
def fringe(T, c, R, V):
    """bristly outline of a cushion: rings of thin needle tufts, one triangle each, all in one patch"""
    r = T.r; ch = T.new('leaf', leaf='needle', tone=0.); ch.soft = .5; ch.along = 0; ch.calm = 1; ch.fr = 1; o = []
    for th, n, L in ((84, 30, .15), (70, 22, .13), (52, 14, .11)) if V == 'C' else ((84, 26, .17), (66, 16, .14)):
        t = np.radians(th)
        for j in range(n):
            a = (j + r(-.35, .35)) * 2 * np.pi / n; e = A(np.cos(a), 0, np.sin(a)); b = A(-e[2], 0, e[0]); l = L * r(.65, 1.3); w = .036 * r(.8, 1.2); n_ = N(A(e[0] * np.sin(t), np.cos(t) * 2 + .25, e[2] * np.sin(t)))
            p = c + A(e[0] * R[0] * np.sin(t), R[1] * np.cos(t), e[2] * R[2] * np.sin(t)) * .97; d = e + A(0, .10 + .35 * np.cos(t) + r(-.15, .15), 0) + b * r(-.35, .35); q = [p - b * w, p + d * l, p + b * w]
            if any((((q[1] - k) / z) ** 2).sum() < .85 for k, z in T.cores): continue
            i = len(o) // 4; kx, ky = i % 11 * .10, i // 11 * .24; uv = [(kx - w, ky), (kx, ky + l), (kx + w, ky)]
            for lv in [0] + [2] * (j % 5 < 3 and th == 84): ch.add(lv, q, [n_] * 3, uv)
            for z in (-.6, -.2, .2, .6): o.append((uv[0][0] * (.5 - z / 2) + uv[2][0] * (.5 + z / 2), uv[0][1] * (.5 - z / 2) + uv[2][1] * (.5 + z / 2), -z * w / l, 1, l, .009, r(0, 1)))
    ch.leaves = np.array(o)
def pine(V=os.environ.get('PV', 'C')):
    T = Tree(42); r = T.r; ax = [(0, 0, 0), (.01, .3, 0), (.07, 1.2, .04), (.0, 2.4, .05), (-.06, 3.4, -.03), (.0, 4.6, .0)]; at = lambda y: A(*[np.interp(y, [p[1] for p in ax], [p[k] for p in ax]) for k in range(3)]); base = A(0, 2.4, 0)
    T.tube(ax, [.18, .145, .125, .11, .085, .035], sides=(9, 6, 4), steps=(8, 5, 3), flare=.5, lobes=2.5, dens=.9)
    C = ring(T, [(40, .86, 2.86, .40), (75, .52, 3.02, .30), (165, .84, 3.14, .40), (200, .48, 3.24, .30), (285, .80, 2.74, .36), (110, .60, 3.70, .38), (245, .62, 3.62, .36), (350, .52, 3.88, .34), (300, .28, 4.16, .28), (20, .06, 4.56, .36)], (1.12, .42, 1.12), .08)
    for i in (0, 2, 4, 5, 6, 7): c = C[i][0]; s0 = at(c[1] - .46); T.tube([s0, s0 + (c - s0) * .5 + A(0, -.05, 0), c - A(0, .04, 0)], [.062, .05, .03], sides=(5, 4, 3), dens=.7)
    masses(T, C, base, .10, .075, .15, 0, .2, seg=(16, 10, 6), th=((0, 42, 80, 104), (0, 60, 100), (0, 86)), scal=.13, rough=.24, needles=True)
    for c, R in C: fringe(T, c, R, V)
    return T, dict(h=4.8, leaf='needle', pal=PAL['pine'], bark={'bark': PIB}, rim=.04, leafk=1.1)
BUC = [(0, .02, .50, .46), (25, .44, .34, .38), (100, .46, .30, .36), (172, .48, .36, .36), (245, .44, .28, .38), (318, .48, .32, .34)]
def bush():
    T = Tree(51); r = T.r; base = A(0, -.1, 0)
    C = [(A(np.cos(np.radians(a)) * d, y, np.sin(np.radians(a)) * d), A(R * 1.05, R * .90, R * 1.05) * r(.93, 1.07)) for a, d, y, R in BUC]
    masses(T, C, base, .6, .085, .36, 0, .19, scal=.10); leaves(T, C, base, ((28, 8), (52, 14), (76, 18), (94, 20)), .15, .085, .36, .6, every=(2, 8))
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
        k = int(np.argmin([np.sum((e - c) ** 2) for e in ends])); lp, lr, _ = S.limbs[k]; near_ = np.sum((ends[k] - c) ** 2) < .06; R = R / .86; o_ = N(c * [1, 0, 1] + 1e-6) if np.hypot(c[0], c[2]) > .12 else A(0, 0, 0); a0 = r(0, 6.3)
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
    T = Tree(52); r = T.r; base = A(0, -.1, 0); C = [(A(np.cos(np.radians(a)) * d, y - .02, np.sin(np.radians(a)) * d), A(R, R * .84, R) * .96) for a, d, y, R in BUC]
    masses(T, C, base, .6, .085, .36, 0, .19, scal=.10)
    leaves(T, C, base, ((36, 8), (60, 14), (80, 18), (96, 18)), .15, .085, .36, .6, every=(2, 8))               # a few dry leaves, snow on top, twigs
    for c, R in C:
        for j in range(6): b = r(0, 6.3); e = N(A(np.cos(b), r(.7, 1.8), np.sin(b))); T.tube([c + e * R * .6, c + e * R * r(1.1, 1.3)], [.016, .004], sides=(3, 3 if j % 2 else 0, 0), dens=.8, lim=False)
    pads(T, .95)
    T.cores = T.cores[:0]
    for c in T.ch:
        for l in LV: c.tri[l] = [(np.maximum(t[0], [-9, 0, -9]), t[1], t[2]) for t in c.tri[l] if t[0][:, 1].max() > .01]
    return T, dict(h=.95, leaf='beech', pal=((48, 36, 22), (112, 84, 44), (168, 132, 74)), bark={'bark': bark((112, 80, 52), (64, 44, 30), (150, 112, 76), mk=0)}, winter=.40)
def pads(T, k=.88):
    for c in T.ch:
        if getattr(c, 'fr', 0): c.snow = k
        elif getattr(c, 'calm', 0): c.pad = 1
def snowy(fn, w):
    def f(): T, o = fn(); pads(T); o['winter'] = w; o['pal'] = [tuple(np.array(c) * A(.80, .84, .90)) for c in o['pal']]; return T, o
    return f
SP = dict(tree_oak=oak, tree_beech=beech, tree_birch=birch, tree_spruce=spruce, tree_pine=pine, bush=bush, tree_oak_winter=lambda: bare(oak, 6, 1.3), tree_beech_winter=lambda: bare(beech, 5, 1.3, up=.7), tree_birch_winter=lambda: bare(birch, 4, 1.5, up=.35, sag=.05, thick=.75, drop=3), tree_spruce_winter=snowy(spruce, .62), tree_pine_winter=snowy(pine, .62), bush_winter=bushw)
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
