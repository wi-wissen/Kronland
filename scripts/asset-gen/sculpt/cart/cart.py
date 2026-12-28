"""Cart of the pedlar Orrin (ribbons and buttons), built and painted in code like the houses: parts and painting come from
../buildings/new (_base/blib, storehouse_text/blib/store.py), its own paints from paints.py. Lengths in tiles, +x = shafts, y = 0 ground.
Two models: `cart` with two sound wheels (chapter 5, repaired) and `cart_broken` with a broken wheel on the +z side, next to
barrel and sacks (chapter 1); everything else is the same in both.

usage: python cart.py [broken] [draft|quick]    -> out/cart.* or out/cart_broken.* (raw), build.sh packs them"""
import os
import sys
import numpy as np
from scipy.interpolate import CubicSpline
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, HERE + '/../buildings/new/_base']
import blib
blib.__path__.append(HERE + '/../buildings/new/storehouse_text/blib')
from blib import mats as M, store
store.S = 1.                                                                # parts in tiles
from blib.geo import N, frame, loft, ngon
from blib.store import TB, Y, rollcloth
import paints as P

A = np.array
V = lambda *p: A(p, float)
R, BED = .31, .425                                                          # wheel radius, height of the floor
HW, HL = .30, .60                                                           # half width and length of the bed
WZ, AX = .432, -.04                                                         # wheels: distance from the middle, axle along the cart
RAIL = .275                                                                 # top rail above the floor
flare = lambda h: HW + .012 + .055 * h / .25                                # the sides lean outwards
Y0, X0, X1 = BED + RAIL - .012, -.565, .515                                 # foot and ends of the cover
BOWS, TIES = (-.545, -.185, .165, .495), (-.47, -.30, -.10, .08, .26, .43)
LEAN = np.radians(3.5)                                                      # the broken cart leans towards +z (also in src/render/cart.js)
GAP = np.radians((-37, 66))                                                 # missing piece of the rim: angles from the lowest point towards the back
ARC = 1.36                                                                  # way round the cover (about)


class Cart(TB):
    def __init__(s, seed=4, broken=False):
        super().__init__(seed)
        s.lean = LEAN if broken else 0.
        W, O = M.wood, dict(k=.40, lo=.55)
        dark = M.worn(W((106, 62, 32), (62, 34, 17), (184, 124, 72)), **O)
        mid = M.worn(W((142, 90, 48), (92, 54, 26), (214, 156, 98)), **O)
        pale = M.worn(W((186, 132, 74), (134, 86, 42), (238, 194, 130), wear=.8), k=.30, lo=.58)
        grey = M.worn(W((152, 118, 82), (102, 74, 48), (210, 176, 134), wear=.8), (198, 180, 150), .5, lo=.5)
        s.m.update(dark=dark, mid=mid, pale=pale, grey=grey, red=P.paintwork(mid, worn=.46), felloe=P.felloe(dark, R - .03), tyre=P.tyre(R),
                   stave=P.staves(mid), strip=P.tyre(R, strip=True), raw=M.worn(W((236, 190, 118), (196, 142, 78), (255, 232, 178), wear=.9), k=.2, lo=.7), iron=M.forged((98, 86, 76), (176, 168, 160), (50, 45, 45), .35), rope=P.rope(),
                   canvas=P.Canvas(X0, X1, ARC, BOWS, TIES, (-.01, .275), .118, ((.33, .47, .13, .15, .2), (-.36, 1.02, .15, .12, -.25), (.32, .98, .10, .10, .1))).mat(),
                   inner=M.flat((116, 84, 52), .10, (.5, .4, .3)), blanket=P.striped(((176, 74, 40), (176, 74, 40), (232, 200, 142), (62, 104, 94), (232, 200, 142), (214, 150, 56))),
                   heap1=P.button_heap((0, 5, 2)), heap2=P.button_heap((1, 7)), heap3=P.button_heap((3, 6)), heap4=P.button_heap((4, 2, 7)), heap5=P.button_heap((1, 0, 3, 2)),
                   lamp=M.glass((255, 226, 130), (236, 150, 44)), roll1=rollcloth((180, 62, 36), (112, 32, 20), (228, 122, 80)), roll2=rollcloth((232, 208, 156), (176, 138, 88), (252, 240, 208)),
                   roll3=rollcloth((70, 118, 106), (36, 70, 64), (138, 180, 160)), roll4=rollcloth((222, 150, 50), (156, 92, 26), (248, 200, 110)))
        for k in ('dark', 'mid', 'pale', 'grey'):
            s.m[k].st, s.m[k].cav = .9, A([.56, .42, .33])
        r = dict(rust=((186, 60, 34), (112, 26, 18), (240, 130, 84), (246, 214, 150)), gold=((230, 168, 48), (160, 98, 22), (255, 222, 120), None), teal=((58, 122, 112), (24, 66, 64), (132, 196, 176), (240, 222, 170)),
                 green=((122, 140, 56), (70, 86, 28), (188, 204, 110), None), cream=((240, 224, 188), (184, 152, 108), (255, 250, 232), (190, 66, 40)), wine=((136, 34, 36), (76, 14, 20), (206, 92, 80), None))
        for k, (a, b, c, d) in r.items():
            s.m['rib_' + k], s.m['spool_' + k] = P.ribbon(a, b, c, d), P.spool(a, b, c)

    def plank(s, a, b, w, t, mat='mid', up=Y, **k):
        """sawn board from a to b, t thick, w wide along 'up'"""
        return s.beam(V(*a), V(*b), t, w, up=up, mat=mat, **{'ch': .006, 'wob': 2.2, 'group': 'board', **k})

    def nail(s, c, n, r=.0085):
        n = N(n)
        s.add(loft(s.m['iron'], V(*c) - n * .003, frame(n), [(0, ngon(4, r)), (.007, ngon(4, r * .65))], round=True, cap=(False, True), group='nail', lod1=False, lod2=False))

    def ring(s, c, ax, r, h, t=.006, n=10, mat='iron', **k):
        """iron band: radius r, h wide, t proud"""
        return s.lathe(V(*c) - N(ax) * h / 2, ax, [(0, r + t), (h, r + t), (h, r + t), (h, r - t)], n, mat, group='band', **k)

    # ---- wheels
    def cartwheel(s, side, turn):
        ax = V(0, 0, side)
        c = V(AX, R - .008, side * WZ)
        w, ro, ri, F = .054, R - .016, R - .074, frame(ax)
        with s.share('wheel'):
            z = np.repeat([-w / 2, -w / 2, w / 2 - .007, w / 2, w / 2, w / 2 - .007, -w / 2], [1, 1, 2, 2, 2, 2, 1])
            q = np.repeat([ri, ro, ro, ro - .008, ri + .009, ri, ri], [1, 1, 2, 2, 2, 2, 1])
            s.lathe(c, ax, list(zip(z, q)), 24, 'felloe', ph=turn, group='rim', dens=1.15)
            t = .064
            s.lathe(c, ax, [(-t / 2, ro - .002), (-t / 2, R), (-t / 2, R), (t / 2, R), (t / 2, R), (t / 2, ro - .002)], 24, 'tyre', ph=turn, group='tyre', dens=.8)
            for i in range(8):
                a = turn + (i + .5) * np.pi / 4
                d = F[1] * np.cos(a) + F[2] * np.sin(a)
                j = s.r(.004)
                s.beam(c + d * .040, c + d * (ri + .006) + F[0] * j, .040, .030, up=F[0], mat='pale', taper=.70, mid=False, ch=.0075, wob=2, group='spoke', dens=.9)
            s.lathe(c, ax, [(-.060, .034), (-.060, .050), (-.030, .061), (.030, .061), (.062, .048), (.062, .048), (.070, .040), (.070, .040), (.070, .002)], 10, 'mid', ph=turn, group='hub')
            s.ring(c + ax * .034, ax, .0600, .015, .005, 10)
            s.ring(c + ax * .060, ax, .0475, .012, .005, 10)
            s.lathe(c + ax * .066, ax, [(0, .021), (.036, .021), (.036, .021), (.041, .016), (.041, .002)], 8, 'iron', ph=turn, group='axle')
            # lynch pin in its place, with a ring: nothing is missing on this wheel
            d = F[1] * np.cos(turn + .35) + F[2] * np.sin(turn + .35)
            s.beam(c + ax * .092 - d * .036, c + ax * .092 + d * .040, .010, .010, up=ax, mat='iron', ch=0., mid=False, wob=0, group='pin', lod2=False)

    # ---- the broken wheel
    def tilt(s, p, back=False):
        """leaning of the broken cart: it pivots on the foot of the sound wheel. back = from the world to the upright cart"""
        a = -s.lean if back else s.lean
        p = np.asarray(p, float)
        y, z = p[..., 1] + .008, p[..., 2] + WZ
        return np.stack([p[..., 0], y * np.cos(a) - z * np.sin(a) - .008, y * np.sin(a) + z * np.cos(a) - WZ], -1)

    def band(s, pts, wide, sect, mat, **k):
        """bar of the cross-section sect (thickness, width) that follows a curve; wide = direction of its width, one or one per point"""
        Q = A(pts, float)
        w = np.broadcast_to(A(wide, float), Q.shape)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        T = N(np.gradient(Q, L, axis=0))
        w = N(w - T * (w * T).sum(1, keepdims=True))
        n = np.cross(w, T)
        ip = lambda x, a: np.stack([np.interp(x, L, a[:, j]) for j in range(3)], -1)
        warp = lambda v: ip(v[..., 0], Q) + ip(v[..., 0], n) * v[..., 1:2] + ip(v[..., 0], w) * v[..., 2:3]
        h, b = sect[0] / 2, sect[1] / 2
        q = A([(-h, -b), (h, -b), (h, b), (-h, b)])
        return s.add(loft(s.m[mat], (0, 0, 0), np.eye(3), [(x, q) for x in L], warp=warp, **k))

    def splinters(s, p, d, up, w, h, n=5, long=.055, **k):
        """torn end of a piece of wood: pale slivers of uneven length. p = middle of the end, d = direction, w across, h along up"""
        f = frame(d, up)
        for i in range(n):
            t = (i + .5) / n - .5
            o = V(*p) + f[1] * t * w * .92 + f[2] * s.r(h * .16) - f[0] * .012
            l = long * (.45 + .75 * s.rng.random()) + .012
            e = A([(-1, -1), (1, -1), (0, 1)][::1]) * A([w / n * .75, h * (.40 + .12 * s.rng.random())]) * (1 if i % 2 else -1)
            lean = A([s.r(w * .16), s.r(h * .22)])
            s.add(loft(s.m['raw'], o, f, [(0, e), (l, e * .12 + lean)], cap=(False, False), group='splinter', dens=1.3, **k))

    def stump(s, a, b, w, h, up, ends=(False, True), long=.055, **k):
        """piece of a spoke from a to b, torn off at the marked ends"""
        a, b = V(*a), V(*b)
        s.beam(a, b, w, h, up=up, mat='pale', mid=False, ch=.006, wob=2, group='spoke', dens=.9, **k)
        for e, p, d in ((ends[0], a, a - b), (ends[1], b, b - a)):
            if e:
                s.splinters(p, N(d), up, w, h, 4, long)

    def brokenwheel(s):
        """+z wheel: a third of the rim has broken out, two spokes are torn off, a third one is cracked, the tyre has sprung open"""
        rng, s.rng = s.rng, np.random.default_rng(21)
        ax = V(0, 0, 1)
        c = V(AX, R - .008, WZ)
        u = lambda t: V(-np.sin(t), -np.cos(t), 0)                          # t: angle from the lowest point towards the back
        ro, ri, w = R - .016, R - .074, .054
        rm = (ro + ri) / 2
        g0, g1 = GAP
        # what is left of the rim: four felloes, the open ends torn
        t = np.linspace(g1, g0 + 2 * np.pi, 5)
        for i in range(4):
            q = [c + u(x) * rm for x in np.linspace(t[i] + (.012 if i else 0), t[i + 1] - (.012 if i < 3 else 0), 7)]
            s.band(q, ax, (ro - ri, w), 'dark', ch=.008, capch=(.004 if i else 0, .004 if i < 3 else 0), group='rim', dens=1.15, thin=(1, 3, 5))
        for x, d in ((g1, -1), (g0, 1)):
            s.splinters(c + u(x) * rm, d * V(-np.cos(x), np.sin(x), 0), ax, ro - ri, w, 6, .075)
        # the tyre still sits on the front and top, then it has sprung off and lies bent on the ground
        on = np.linspace(g0 + 2 * np.pi + .05, np.radians(122), 15)
        q = [c + u(x) * (R - .006) for x in on]
        way = A([s.tilt(q[-3]), s.tilt(q[-1]), (-.405, .215, .458), (-.465, .112, .486), (-.545, .042, .530), (-.655, .036, .580), (-.735, .100, .612)])
        k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        free = s.tilt(CubicSpline(k, way)(np.linspace(k[1], k[-1], 12)[1:]), back=True)
        s.band(np.r_[q, free], np.r_[[ax] * len(q), [N(V(-.055 * i, .028 * i, 1)) for i in range(len(free))]], (.013, .064), 'strip', group='tyre', dens=.8, thin=tuple(range(1, 25, 2)))
        # spokes: five whole ones, one cracked, two torn off
        for i in range(8):
            a = np.radians(-12 + 45 * i)
            d = u(a)
            if i == 0:
                s.stump(c + d * .040, c + d * .135, .038, .030, ax)
            elif i == 1:
                s.stump(c + d * .040, c + d * .165, .037, .029, ax, long=.075)
            elif i == 2:
                k = c + d * .150 + ax * .030 + V(0, -.012, 0)
                s.stump(c + d * .040, k, .038, .030, ax, long=.045)
                s.stump(c + d * (ri + .006), k + d * .022 - ax * .006 + V(0, .022, 0), .029, .024, ax, long=.045)
            else:
                s.beam(c + d * .040, c + d * (ri + .006) + ax * s.r(.004), .040, .030, up=ax, mat='pale', taper=.70, mid=False, ch=.0075, wob=2, group='spoke', dens=.9)
        s.lathe(c, ax, [(-.060, .034), (-.060, .050), (-.030, .061), (.030, .061), (.062, .048), (.062, .048), (.070, .040), (.070, .040), (.070, .002)], 10, 'mid', ph=.12, group='hub')
        s.ring(c + ax * .034, ax, .0600, .015, .005, 10)
        s.ring(c + ax * .060, ax, .0475, .012, .005, 10)
        s.lathe(c + ax * .066, ax, [(0, .021), (.036, .021), (.036, .021), (.041, .016), (.041, .002)], 8, 'iron', ph=.12, group='axle')
        s.beam(c + V(-.036, 0, .092), c + V(.040, .006, .092), .010, .010, up=ax, mat='iron', ch=0., mid=False, wob=0, group='pin', lod2=False)
        s.rng = rng

    def wreckage(s):
        """on the ground beside the broken wheel: the broken-out piece of the rim with the end of a spoke, and a torn-off spoke"""
        rng, s.rng = s.rng, np.random.default_rng(8)
        ro, ri, w = R - .016, R - .074, .054
        rm = (ro + ri) / 2
        up = N(V(.10, 1, -.16))                                             # it lies a little askew
        e0, e1 = N(np.cross(up, V(0, 0, 1))), None
        e1 = N(np.cross(e0, up))
        m = V(-.215, .040, .520)
        at = lambda a, r: m + (e0 * np.sin(a) + e1 * np.cos(a)) * r
        t = np.linspace(-.62, .74, 8)
        s.band([at(a, rm) for a in t], up, (ro - ri, w), 'dark', ch=.008, group='rim', dens=1.15, thin=(1, 3, 5))
        for a, b in ((t[0], t[1]), (t[-1], t[-2])):
            s.splinters(at(a, rm), N(at(a, rm) - at(b, rm)), up, ro - ri, w, 6, .070)
        s.stump(at(.16, ri + .006), at(.22, ri - .105), .030, .026, up)
        s.stump(V(.135, .022, .640), V(.040, .030, .850), .030, .034, Y, long=.075)
        s.stump(V(-.500, .030, .770), V(-.405, .030, .830), .028, .026, Y, ends=(True, True), long=.05)
        s.rng = rng

    # ---- frame and body
    def body(s):
        for sd in (-1, 1):
            s.beam(V(-.63, BED - .052, sd * .205), V(.62, BED - .048, sd * .205), .058, .072, mat='dark', wob=1.6, group='frame')
        for x in (-.50, .47):
            s.beam(V(x, BED - .050, -HW - .045), V(x + s.r(.01), BED - .050, HW + .045), .056, .050, mat='dark', ch=0., mid=False, wob=1.6, group='frame')
        s.beam(V(AX, R + .012, -.365), V(AX, R + .012, .365), .080, .092, mat='dark', ch=0., mid=False, group='frame')
        for sd in (-1, 1):
            s.strap(V(AX, R + .010, sd * .205), V(0, 0, 1), .080, .094, .026)
        # floor: seven boards with uneven ends
        zs = np.linspace(-HW, HW, 6)
        for a, b in zip(zs[:-1], zs[1:]):
            s.beam(V(-HL - .012 + s.r(.010), BED - .002, (a + b) / 2), V(HL + s.r(.010), BED - .002, (a + b) / 2), b - a - .006, .030, mat='grey', ch=0., mid=False, wob=.8, group='floor')
        for sd in (-1, 1):
            e = N(V(0, .25, sd * .055))
            out = N(V(0, -.055, sd * .25))
            at = lambda x, h, o=0.: V(x, BED + h, sd * flare(h)) + out * o
            for i, (h, m) in enumerate(((.063, 'mid'), (.172, 'grey' if sd > 0 else 'mid'))):
                k = s.r(.005)
                s.plank(at(-HL + s.r(.012), h + k), at(HL + s.r(.012), h - k), .100, .024, m, up=e)
            s.plank(at(-HL - .045, RAIL, .004), at(HL + .055, RAIL + .004, .004), .046, .050, 'red', up=e, ch=.010, capch=.012, group='rail')
            for i, x in enumerate((-.555, -.335, .275, .545)):
                s.beam(at(x, -.105, .030), at(x + s.r(.006), RAIL + .010, .034), .046, .032, up=out, mat='dark', ch=.005, mid=False, wob=1.6, group='stake')
                for h in (.063, .172):
                    s.nail(at(x, h, .047), out)
            for x in (-.555, .545):
                s.beam(at(x - .029, RAIL, .004), at(x + .029, RAIL, .004), .064, .060, up=e, mat='iron', ch=0., mid=False, wob=0, group='strap', lod2=False)
        # the mended board: two short pieces nailed across a crack
        for x, a in ((-.17, .5), (.13, -.35)):
            o = V(x, BED + .118, flare(.118) + .020)
            d = V(np.sin(a) * .066, np.cos(a) * .085, np.cos(a) * .019)
            s.beam(o - d, o + d, .050, .012, up=V(0, -.05, .25), mat='pale', ch=.003, capch=.004, mid=False, wob=2, group='mend', lod2=False)
            for t in (-.68, .68):
                s.nail(o + d * t + V(0, 0, .006), V(0, -.05, .25), .007)
        # front: boards, seat with a folded blanket
        for i, h in enumerate((.063, .172)):
            f = flare(h) - .015
            s.plank((HL - .004, BED + h, -f), (HL - .004, BED + h + s.r(.004), f), .102, .024, 'mid' if i else 'grey')
        s.plank((HL + .005, BED + RAIL + .002, -flare(RAIL) - .02), (HL + .005, BED + RAIL + .002, flare(RAIL) + .02), .044, .044, 'red', ch=.009, capch=.010, group='rail')
        s.beam(V(HL + .090, BED + .165, -.275), V(HL + .090, BED + .170, .270), .165, .030, mat='pale', ch=.007, capch=.007, wob=1.4, group='seat')
        for z in (-.19, .19):
            s.beam(V(HL + .005, BED + .035, z), V(HL + .145, BED + .150, z), .034, .040, mat='dark', ch=.005, mid=False, group='seat')
        for i, (h, k) in enumerate(((.022, 1.), (.044, .93))):
            s.box(V(HL + .092 + s.r(.006), BED + .175 + h, .095 + s.r(.006)), (.150 * k, .022, .185 * k), 'blanket', ch=.008, puff=.3, jit=.005, group='blanket')
        # shafts: bent ash poles, let down to the ground, with a pull bar
        for sd in (-1, 1):
            z = sd * .205
            pts = [V(.40, BED - .100, z), V(.70, BED - .104, z * 1.02), V(1.00, .235, z * 1.10), s.tilt(V(1.44, .020, z * 1.14), back=True)]
            s.pipe(pts, .0255, 7, 'mid', bend=.16, k=2, cap=(True, True), taper=.72, group='shaft')
            s.strap(V(.545, BED - .102, z * 1.01), V(1, 0, 0), .050, .056, .030)
            s.strap(V(.445, BED - .101, z * 1.005), V(1, 0, 0), .050, .056, .024)
            s.lathe(s.tilt(V(1.385, .047, z * 1.137), back=True), N(V(.44, -.215, z * .04)), [(0, .0205), (.050, .0195), (.066, .012), (.066, .002)], 7, 'iron', group='band')
        s.beam(V(1.13, .188, -.262), V(1.13, .188, .262), .030, .032, mat='pale', ch=.007, capch=.007, group='bar')
        for sd in (-1, 1):
            s.beam(V(1.13, .186, sd * .229 - .022), V(1.13, .186, sd * .229 + .022), .042, .046, mat='rope', ch=.008, mid=False, wob=0, group='rope', lod2=False)
        # legs that keep it level while it stands
        for sd in (-1, 1):
            s.beam(V(-.555, BED - .03, sd * .165), s.tilt(V(-.60, -.03, sd * .205), back=True), .040, .040, up=V(1, 0, 0), mat='dark', ch=.006, taper=.85, group='leg')
        s.beam(V(.555, BED - .03, 0), s.tilt(V(.60, -.03, .01), back=True), .044, .044, up=V(1, 0, 0), mat='dark', ch=.006, taper=.85, group='leg')
        s.beam(V(.545, BED - .056, -.25), V(.545, BED - .056, .25), .050, .044, mat='dark', ch=.006, group='frame')

    # ---- cover
    def cover(s, u, w, k=1.):
        """point of the cover: u 0..1 back to front, w 0..1 from the +z edge over the top to the -z edge"""
        x = X0 + (X1 - X0) * u
        a = w * np.pi
        b = A(BOWS)
        i = np.clip(np.searchsorted(b, x) - 1, 0, len(b) - 2)
        t = np.clip((x - b[i]) / (b[i + 1] - b[i]), 0, 1)
        slack = np.sin(t * np.pi) ** 1.2 * (.85, 1.15, .9)[i]
        edge = min(w, 1 - w)
        hw = flare(RAIL) + .026 + .006 * np.sin(x * 9)
        top = .468 + .022 * np.interp(x, b, (1., -.2, .4, -1.1)) + .008 * np.sin(x * 23)
        c, d = np.cos(a), np.sin(a)
        z = np.sign(c) * abs(c) ** .82 * hw * (1 - .030 * slack * d)
        y = Y0 + d ** .86 * top * (1 - .062 * slack * d)
        # hem: pulled down at the lacing, slack between
        hang = np.abs(np.sin((np.interp(x, TIES, np.arange(len(TIES)), -.6, len(TIES) - .4)) * np.pi))
        y += max(0, 1 - edge / .10) * .020 * hang
        z += np.sign(c) * max(0, 1 - edge / .13) * .010 * hang
        x += (-.040 * max(0, 1 - u / .22) + .020 * max(0, 1 - (1 - u) / .2)) * d ** 2                      # the hood leans out over the back
        return V(x, Y0 + (y - Y0) * k, z * k)

    def canvas(s):
        Lf = lambda u, w: V(X0 + (X1 - X0) * u, w * ARC, 0)
        s.sheet('canvas', lambda u, w: s.cover(u, w), 16, 14, Lf, flip=False, size=(X1 - X0, ARC), lod=(2, 1), group='cover', dens=1.0)
        s.sheet('inner', lambda u, w: s.cover(u * .990 + .008, w, .945), 7, 8, flip=True, size=(X1 - X0, ARC), group='inner', dens=.32)
        # front closing: gathered with a cord round a small opening
        def loop(t):
            if t < .8:
                return s.cover(1, t / .8, .994) + V(-.004, 0, 0)
            k = (t - .8) / .2
            a, b = s.cover(1, 1, .994), s.cover(1, 0, .994)
            return a + (b - a) * k + V(-.004, -.012 * np.sin(k * np.pi), 0)
        mid = V(X1 + .060, Y0 + .225, .0)
        n = 26

        def front(t, v, folds=1.):
            p = loop(min(max(t, 0), 1))
            g = .045 * N(V(0, *(p - mid)[1:]))
            q = p + (mid + g - p) * v
            fold = np.sin(t * n * np.pi) * np.sin(min(v * 1.15, 1) * np.pi * .62)
            q[0] += .052 * np.sin(v * np.pi * .5) * (1 - v * .35) + .012 * folds * fold
            return q
        s.sheet('canvas', front, n, 4, lambda t, v: V(X1 - .24 * v, .20 + t * 1.0 + 0 * v, 1), flip=True, size=(1.2, .22), lod=(1, 2), group='front', dens=.8)
        s.sheet('inner', lambda t, v: front(t, v * .96, 0.) - V(.034, 0, 0), 13, 2, flip=False, size=(1.2, .22), group='inner', dens=.3)
        c = mid + V(.026, 0, 0)
        s.lathe(c - V(.045, 0, 0), V(1, 0, 0), [(0, .052), (.002, .001)], 8, 'inner', group='inner', dens=.3)
        s.pipe([c + .049 * V(0, np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)], .009, 5, 'rope', bend=.001, k=1, group='rope', lod2=False)
        for sd in (-1, 1):
            s.pipe([c + V(.002, -.049, 0), c + V(.012, -.085, sd * .014), c + V(-.012, -.150 - .02 * sd, sd * .026)], .0065, 4, 'rope', bend=.02, k=1, group='rope', lod1=False, lod2=False)
        # rolled hem at the mouth
        s.pipe([s.cover(0, t) + V(-.002, 0, 0) for t in np.linspace(0, 1, 14)], .0135, 5, 'red', bend=.001, k=1, cap=(True, True), group='hem', dens=.8)
        # bows, seen at the mouth
        for x, k in ((BOWS[0] + .004, .945), (BOWS[1], .955)):
            u = (x - X0) / (X1 - X0)
            pts = [V(x, BED + .06, sd * (flare(.06) - .03)) if e else s.cover(u, t, k) * V(0, 1, 1) + V(x, 0, 0) for sd, e, t in [(1, 1, 0)] + [(0, 0, t) for t in np.linspace(.03, .97, 11)] + [(-1, 1, 0)]]
            s.pipe(pts, .0150, 4, 'pale', bend=.001, k=1, group='bow', lod2=False)
        # lacing over the rail
        for sd in (0, 1):
            for i, t in enumerate(TIES):
                if t == TIES[0]:
                    continue
                u = (t - X0) / (X1 - X0)
                a = s.cover(u, abs(sd - .035))
                z = 1 - 2 * sd
                f = z * (flare(RAIL) + .036)
                for k in (-1, 1):                                           # a loop: two strands from the eyelet round the rail
                    s.pipe([a + V(0, .010, z * -.002), V(t + k * .010, BED + RAIL + .022, f), V(t + k * .017 + s.r(.004), BED + RAIL - .034, f - z * .004)], .0062, 3, 'rope', bend=.001, k=1, group='tie', lod1=k > 0, lod2=False)

    # ---- counter, buttons, ribbons
    def counter(s):
        x0, y, sl = -HL - .022, BED - .004, -.035
        s.cy = lambda x: y + .015 + (x0 - x) * sl
        for i in range(2):
            a, b = x0 - .004 - i * .131, x0 - .127 - i * .131
            x = (a + b) / 2
            s.beam(V(x, s.cy(x) - .015, -.305 + s.r(.008)), V(x, s.cy(x) - .015, .305 + s.r(.008)), a - b, .030, mat='pale' if i else 'mid', ch=.006, capch=.005, wob=.9, group='counter')
        for z in (-.205, .205):
            s.beam(V(x0 + .03, y - .024, z), V(x0 - .245, s.cy(x0 - .245) - .048, z), .042, .034, mat='dark', ch=.005, capch=.006, mid=False, group='counter')
            s.beam(V(x0 + .010, s.cy(x0) + .0035, z), V(x0 - .150, s.cy(x0 - .15) + .0035, z), .024, .007, mat='iron', ch=0., capch=0., mid=False, wob=0, group='hinge', lod2=False)
        for sd in (-1, 1):                                                  # ropes that hold it
            a, b = V(-HL + .004, BED + RAIL - .02, sd * (flare(RAIL) + .030)), V(x0 - .235, s.cy(x0 - .235) + .004, sd * .283)
            s.pipe([a, (a + b) / 2 - Y * .020, b], .0085, 5, 'rope', bend=.05, k=2, group='rope')
            s.ball(b + Y * .004, .017, 5, 'rope', lod1=False, lod2=False)

    def tray(s, x, z, a=.185, d=.265):
        """shallow box with compartments full of buttons, tilted towards the customer"""
        y, t, h = s.cy(x), .014, .034
        i0 = len(s.parts)
        s.box(V(x, y + .006, z), (a, .010, d), 'mid', ch=0., group='tray')
        for sg in (-1, 1):
            s.box(V(x + sg * (a / 2 - t / 2), y + h / 2, z), (t, h, d), 'red', ch=.0035, puff=0, jit=.0015, group='tray')
            s.box(V(x, y + h / 2, z + sg * (d / 2 - t / 2)), (a - 2 * t, h, t), 'red', ch=.0035, puff=0, jit=.0015, group='tray')
        s.box(V(x, y + h * .44, z), (.010, h * .86, d - 2 * t), 'pale', ch=0., puff=0, group='tray')
        for k in (-1, 1):
            s.box(V(x, y + h * .44, z + k * d / 6), (a - 2 * t, h * .86, .010), 'pale', ch=0., puff=0, group='tray')
        m = ['heap1', 'heap2', 'heap3', 'heap4', 'heap5', 'heap1']
        for i in range(2):
            for j in range(3):
                cx, cz = x + (i - .5) * (a / 2 - .004), z + (j - 1) * d / 3
                q = ngon(8, 1.) * [.037, .037]
                s.add(loft(s.m[m[i * 3 + j]], V(cx, y + .012, cz), frame(Y, V(1, 0, 0)), [(0, q), (.011, q * .97), (.021 + s.r(.003), q * .55)], round=True, cap=(False, True), puff=.2, group='buttons', dens=1.9))
        s.settle(lambda W: np.stack([W[..., 0], W[..., 1] + np.clip(W[..., 0] - (x - a / 2), 0, 1) * .13, W[..., 2]], -1), s.parts[i0:])

    def button(s, c, rgb, r=.021, n=Y, h=.008):
        n = N(n)
        m = P.one_button(rgb)
        p = s.lathe(V(*c), n, [(0, r), (h * .8, r), (h * .8, r), (h, r * .90), (h, .002)], 7, m, group='button', dens=1.8, lod2=False)
        p.info.update(ax=n, r=r)

    def spool(s, c, kind, r=.031, h=.052, ax=Y, tail=None):
        ax = N(V(*ax))
        c = V(*c)
        s.lathe(c, ax, [(0, .002), (0, r), (0, r), (.009, r)], 8, 'pale', group='spool')
        s.lathe(c + ax * .009, ax, [(0, r * .80), (h - .018, r * .80)], 8, 'spool_' + kind, group='spool', dens=1.2)
        s.lathe(c + ax * (h - .009), ax, [(0, r * .5), (0, r), (0, r), (.009, r), (.009, r), (.009, .010), (.009, .010), (.004, .002)], 8, 'pale', group='spool')
        if tail:
            s.ribbon(tail, kind, .030, 5)

    def ribbon(s, pts, kind, w=.034, n=6, side=None, curl=.0, cut=.35, **k):
        """band along a smooth line through pts; side = direction of its width, cut = slanted end"""
        pts = A(pts, float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        L = d[-1]

        def line(v):
            t = np.clip(v, 0, 1) * L
            i = min(np.searchsorted(d, t, 'right') - 1, len(d) - 2)
            i = max(i, 0)
            g = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]
            x = (t - d[i]) / max(d[i + 1] - d[i], 1e-6)
            return .5 * (2 * g[1] + (g[2] - g[0]) * x + (2 * g[0] - 5 * g[1] + 4 * g[2] - g[3]) * x * x + (3 * g[1] - g[0] - 3 * g[2] + g[3]) * x ** 3)
        e = N(V(*(side if side is not None else (0, 0, -1))))
        t0 = N(line(1.) - line(0.))
        o = N(np.cross(e, t0))

        def F(u, v):
            a = curl * np.sin(v * 5 + pts[0][2] * 40)
            f = e * np.cos(a) + o * np.sin(a)
            return line(v * (1 - cut * w / L * (u if v > .9 else 0))) + f * (u - .5) * w
        s.sheet('rib_' + kind, F, 1, n, lambda u, v: V(u - .5, v * L, 0), size=(w * 1.1, L), group='ribbon', **{'lod': (1, 2), 'dens': 1.1, **k})

    def ware(s):
        s.tray(-.755, .125)
        # spools at the other end of the counter, one unrolls over the edge
        s.spool((-.705, s.cy(-.705), -.235), 'gold', .034, .060)
        s.spool((-.700, s.cy(-.700), -.150), 'rust', .033, .066)
        c = V(-.800, s.cy(-.8) + .031, -.215)
        s.spool(c, 'teal', .031, .056, ax=(.18, 0, 1))
        s.ribbon([c + V(-.004, .025, .030), c + V(-.050, .005, .032), c + V(-.090, -.030, .036), c + V(-.094, -.110, .030), c + V(-.076, -.185, .038), c + V(-.094, -.250, .030)], 'teal', .036, 9, side=(-.18, 0, -1))
        for x, z, k in ((-.845, .035, 1), (-.858, .105, 2), (-.836, .180, 0), (-.850, -.065, 3), (-.806, -.075, 1), (-.700, -.062, 2)):
            s.button((x, s.cy(x), z), P.BUTTONS[k], .020)
        # cord across the mouth with ribbons
        a, b = V(-.590, Y0 + .275, .335), V(-.590, Y0 + .275, -.335)
        sag = lambda t: a + (b - a) * t - Y * .040 * np.sin(t * np.pi)
        s.pipe([sag(t) for t in np.linspace(0, 1, 6)], .007, 4, 'rope', bend=.001, k=1, group='rope')
        kinds = ('rust', 'cream', 'teal', 'gold', 'wine', 'green', 'rust', 'gold', 'teal', 'cream')
        for i, k in enumerate(kinds):
            t = .075 + .85 * i / (len(kinds) - 1) + s.r(.012)
            p = sag(t)
            L = .175 + .085 * abs(2 * t - 1) + s.r(.030)
            q = s.r(.018)
            s.ribbon([p + V(.014, -.050, 0), p + V(.004, .008, 0), p + V(-.011, -.004, 0), p + V(-.016 - s.u(0, .012), -L * .40, q * .5), p + V(-.002, -L * .72, q), p + V(-.022 + s.r(.012), -L, q * 1.3)], k, .041, 7, curl=.35)
        # staff with a wreath of ribbons: the sign that can be seen from afar
        f, o = V(-.604, BED - .02, -.372), V(-.655, 1.245, -.425)
        s.lathe(f, o - f, [(0, .0165), (np.linalg.norm(o - f), .0125)], 6, 'mid', group='staff')
        for h in (.05, .20):
            s.strap(f + (o - f) * h + V(.004, 0, .006), N(o - f), .034, .038, .020)
        s.lathe(o - Y * .012, N(o - f), [(0, .012), (.008, .026), (.028, .030), (.046, .020), (.052, .002)], 8, 'red', group='knob')
        ring = .062
        rc = o - Y * .060
        s.pipe([rc + ring * V(np.cos(a), 0, np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)], .008, 4, 'pale', bend=.001, k=1, group='hoop')
        s.beam(rc - V(ring, 0, 0), rc + V(ring, 0, 0), .010, .010, mat='pale', ch=0., mid=False, wob=0, group='hoop', lod2=False)
        for i, k in enumerate(('rust', 'gold', 'teal', 'cream', 'wine', 'gold')):
            a = i * np.pi / 3 + .3
            p = rc + ring * V(np.cos(a), 0, np.sin(a))
            L = .20 + .07 * ((i * 5) % 3) / 2
            w = V(-.055, 0, -.035) * (.6 + .5 * (i % 3) / 2)
            s.ribbon([p + Y * .010, p + V(np.cos(a), -3, np.sin(a)) * .012, p + w * .45 - Y * L * .38, p + w * .75 - Y * L * .70, p + w * 1.5 - Y * L], k, .036, 6, side=(-np.sin(a), 0, np.cos(a)), curl=.4)

    # ---- load
    def load(s):
        for i, (y, z, m) in enumerate(((.062, -.205, 'roll1'), (.062, -.085, 'roll2'), (.166, -.150, 'roll4'), (.166, -.255, 'roll3'))):
            q = .0565 + s.r(.003)
            s.roll((-.525 + s.r(.02), BED + .012 + y, z), (.10, BED + .012 + y, z + s.r(.01)), q, m, 10)
        s.sackp(V(-.42, BED + .012, .135), .125, .27, (-.06, .05))
        s.sackp(V(-.20, BED + .012, .02), .13, .33, (-.05, -.02))

    def hanging(s):
        # lantern on an iron arm at the front, a bucket under the tail
        a = V(HL + .055, BED + RAIL + .015, -flare(RAIL) - .035)
        s.pipe([a - Y * .10 + V(-.04, 0, .02), a + Y * .175 + V(-.04, 0, .02), a + V(.055, .195, -.010)], .0085, 5, 'iron', bend=.05, k=2, group='lantern')
        l = a + V(.055, .065, -.010)
        for y, w, h in ((0, .066, .012), (.080, .070, .010)):
            s.box(l + Y * (y + h / 2), (w, h, w), 'iron', ch=.003, puff=0, group='lantern')
        s.box(l + Y * .046, (.050, .070, .050), 'lamp', ch=0., puff=0, group='lantern')
        for sx in (-1, 1):
            for sz in (-1, 1):
                s.beam(l + V(sx * .027, .008, sz * .027), l + V(sx * .027, .084, sz * .027), .009, .009, up=V(1, 0, 0), mat='iron', ch=0., mid=False, wob=0, group='lantern', lod2=False)
        s.lathe(l + Y * .090, Y, [(0, .044), (.026, .014), (.040, .010), (.040, .002)], 6, 'iron', round=False, group='lantern')
        b = V(-.36, .155, -.20)
        s.lathe(b, Y, [(0, .001), (0, .056), (0, .056), (.105, .070), (.105, .070), (.105, .060), (.035, .054), (.034, .001)], 9, 'stave', group='bucket')
        for y, q in ((.022, .060), (.082, .068)):
            s.ring(b + Y * y, Y, q, .013, .004, 9)
        s.pipe([b + V(0, .10, .066), b + V(0, .205, .020), b + V(0, .205, -.020), b + V(0, .10, -.066)], .006, 4, 'rope', bend=.03, k=2, group='rope')

    def goods(s):
        # on the grass next to the shafts: his barrel and two sacks, clear of the wheel
        c = V(.600, -.012, .600)
        H, r = .33, .128
        s.lathe(c, Y, [(0, r * .82), (.20 * H, r * .95), (.5 * H, r * 1.02), (.80 * H, r * .95), (H, r * .82), (H, r * .82), (H, r * .70), (H, r * .70), (H * .93, r * .70)], 12, 'stave', ph=.1, group='barrel', thin=(1, 3))
        s.add(loft(s.m['pale'], c + Y * H * .925, frame(Y), [(0, ngon(12, r * .74, .1)), (.004, ngon(12, r * .74, .1))], cap=(False, True), sides=False, group='barrel', grain='v'))
        for x, k in ((.10, .905), (.27, .985), (.70, .985), (.87, .905)):
            s.ring(c + Y * x * H, Y, r * k, .020, .0055, 12, ph=.1)
        s.sackp(V(.815, -.012, .545), .110, .235, (.05, .06))
        s.sackp(V(.745, -.012, .745), .098, .165, (.10, .22))


def lean(b, parts):
    """tilt finished parts with the broken cart"""
    for p in parts:
        if len(p.edges):
            p.edges = b.tilt(p.edges)
        turn = lambda v: (b.tilt(v[0]), b.tilt(v[1]) - b.tilt(np.zeros(3))) + tuple(v[2:])
        p.tri = [[tuple(turn(v) for v in t[:3]) + (t[3],) for t in T] for T in p.tri]


def build(seed=4, broken=False):
    b = Cart(seed, broken)
    if broken:
        b.brokenwheel()
    else:
        b.cartwheel(1, .12)
    b.cartwheel(-1, .70)
    b.body()
    b.canvas()
    b.counter()
    b.ware()
    b.load()
    i = len(b.parts)
    b.goods()
    j = len(b.parts)
    b.hanging()
    if broken:
        lean(b, b.parts[:i] + b.parts[j:])
        b.wreckage()
    for p in b.parts:
        p.lod1 = p.lod1 and p.group not in MID_DROP
    return b


def proxies(broken=False):
    """plain shapes that stand in for the wheel rims in the far level"""
    p = Cart(3, broken)
    if broken:
        c, u = V(AX, R - .008, WZ), lambda t: V(-np.sin(t), -np.cos(t), 0)
        p.lathe(c, V(0, 0, 1), [(-.06, .055), (.06, .050), (.06, .050), (.075, .002)], 7, 'mid', group='far')
        p.band([c + u(t) * (R - .039) for t in np.linspace(GAP[1], GAP[0] + 2 * np.pi, 11)], V(0, 0, 1), (.078, .060), 'strip', group='far')
        p.band(p.tilt([V(-.335, .37, .440), V(-.420, .205, .462), V(-.520, .030, .520), V(-.700, .030, .600)], back=True), V(0, 0, 1), (.020, .064), 'strip', group='far')
    for sd in (-1,) if broken else (-1, 1):
        c = V(AX, R - .008, sd * WZ)
        w = .030
        p.lathe(c, V(0, 0, sd), [(-.06, .055), (.06, .050), (.06, .050), (.075, .002)], 7, 'mid', group='far')
        p.lathe(c, V(0, 0, sd), [(-w, R - .078), (-w, R), (-w, R), (w, R), (w, R), (w, R - .078)], 14, 'tyre', group='far')
    p.box(V(-.755, BED + .035, .125), (.185, .045, .265), 'red', ch=0., group='far')
    p.lathe(V(HL + .068, BED + RAIL + .072, -flare(RAIL) - .045), Y, [(0, .033), (.085, .033), (.12, .010)], 5, 'iron', group='far')
    if broken:
        lean(p, p.parts)
        a = np.linspace(-.62, .74, 5)
        p.band([V(-.215 + .265 * np.sin(t), .035, .520 + .265 * np.cos(t)) for t in a], Y, (.058, .054), 'dark', group='far')
    return p


# too small to be seen from where the middle and the far level take over
MID_DROP = ('nail', 'ball', 'button', 'pin', 'hinge', 'mend', 'tie', 'band', 'bow', 'hoop', 'strap', 'axle')
FAR_DROP = ('rim', 'tyre', 'axle', 'strap', 'rope', 'hoop', 'inner', 'leg', 'bucket', 'floor', 'spool', 'hem', 'hub', 'buttons', 'tray', 'lantern', 'splinter')


def draft(b):
    """shapes only"""
    import json
    from blib import bake as K
    for d, e in ((0, 'draft'), (1, 'draft.lod1')):
        Q = K.soup(b.parts, d)
        v = np.concatenate([Q[k].reshape(-1, m).astype('<f4').ravel() for k, m in (('P', 3), ('N', 3), ('U', 2))])
        open(f'out/{e}.bin', 'wb').write(v.tobytes())
        json.dump(dict(n=len(Q['P']) * 3, material='x', node='x'), open(f'out/{e}.json', 'w'))
        W = Q['P'].reshape(-1, 3)
        print(e, len(Q['P']), W.min(0).round(2), W.max(0).round(2))


def mask(b, uv, S, size, name):
    """picture for light, roughness and metal like that of the houses: only the lantern shines, iron is smoother than wood"""
    from blib import bake as K
    look = {id(b.m['lamp']): (205, 60, 0), id(b.m['iron']): (0, 140, 50), id(b.m['tyre']): (0, 165, 30), id(b.m['strip']): (0, 165, 30)}
    silk = {'ribbon': (0, 135, 0), 'button': (0, 110, 0), 'buttons': (0, 130, 0), 'cover': (0, 235, 0), 'front': (0, 235, 0), 'sack': (0, 240, 0)}
    rgb = A([look.get(id(p.mat)) or silk.get(p.group) or (0, 205, 0) for p in b.parts], np.uint8)
    v = np.where(uv.any((1, 2)))[0]
    tri, _, _ = K.raster(uv[v], size, 3.5)
    out = np.full((size, size, 3), (0, 205, 0), np.uint8)
    out[tri >= 0] = rgb[S['I'][v[tri[tri >= 0]]]]
    K.Image.fromarray(out).save(f'out/{name}_mask.png')


if __name__ == '__main__':
    os.chdir(HERE)
    os.makedirs('out', exist_ok=True)
    broken = 'broken' in sys.argv
    model = 'cart_broken' if broken else 'cart'
    b = build(broken=broken)
    if 'draft' in sys.argv:
        draft(b)
        sys.exit()
    from blib import bake, far
    write = bake.write

    def keep(out, name, S, uv, size, **k):
        write(out, name, S, uv, size, **k)
        if name == model:
            mask(b, uv, S, size, name)
    bake.write = keep
    seen = bake.visible

    def visible(parts, S, *a, **k):
        """the front lining is only seen past the ribbons: never leave holes in it"""
        lining = A([p.group == 'inner' for p in parts])
        return seen(parts, S, *a, **k) | lining[S['I']]
    bake.visible = visible
    far.export(b, 0., model, 'cart', proxies(broken).parts, lambda q: q.group not in FAR_DROP, quick='quick' in sys.argv, low=-.05, lights=())
