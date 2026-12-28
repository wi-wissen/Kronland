"""Paints of the pedlar's cart, on top of the building materials (../buildings/new/_base/blib/mats.py): felloes, tyre, staves, canvas,
ribbons and buttons. Same contract: col(ctx) -> 0..255, rel(ctx, L) -> relief height in tiles."""
import copy
import numpy as np
from blib import mats as M
A, mix, ss, vn, fbm = M.A, M.mix, M.ss, M.vn, M.fbm
TAU = 2 * np.pi
tint = lambda n, c: np.tile(A(*c), (n, 1))
gauss = lambda d, w: np.exp(-(d / w) ** 2)


def other(c, L):
    """the same place seen in other grain coordinates"""
    x = copy.copy(c)
    x.L = L
    return x


def around(L):
    """turned shapes: angle, distance from the axis, way along the outline"""
    return np.arctan2(L[:, 2], L[:, 1]), np.hypot(L[:, 1], L[:, 2]), L[:, 0]


def frac(a, n, ph=0.):
    """position within one of n equal parts of the circle: number of the part and distance to its nearest border (radians)"""
    t = (a / TAU + ph) * n
    k = np.floor(t)
    f = t - k
    return k.astype(int) % n, np.minimum(f, 1 - f) * TAU / n


def felloe(wood, R, n=6, seed=3):
    """wheel rim of n bent pieces: grain follows the curve, open joints with a pair of wooden pegs"""
    turn = lambda L: (lambda a, r, d: np.stack([a * R, r, d], 1))(*around(L))
    tones = 1 + (np.random.default_rng(seed).random(n) - .5) * .34

    def marks(L):
        a, r, _ = around(L)
        k, d = frac(a, n)
        joint = gauss(d * r, .0045)
        peg = np.clip(1 - np.hypot(d * r - .026, r - R) / .0075, 0, 1)
        return k, joint, ss(0, .45, peg)

    def col(c):
        k, joint, peg = marks(c.L)
        o = wood.col(other(c, turn(c.L))) * tones[k][:, None]
        o = mix(o, A(52, 30, 16), joint * .85)
        return mix(o, A(226, 176, 112), peg * .6)

    def rel(c, L):
        _, joint, peg = marks(L)
        return wood.rel(c, turn(L)) - .006 * joint + .0025 * peg
    m = M.Mat(col, rel, wood.light, .9, .0085)
    m.cav, m.st = A(.56, .42, .32), .9
    return m


def tyre(R, n=12, strip=False):
    """iron hoop: hammered, rubbed bright where it rolls, nails, rust and dried mud. strip = torn open, grain coordinates run along it"""
    def nails(L):
        a, r, d = (L[:, 0] / R, L[:, 1], L[:, 2]) if strip else around(L)
        _, e = frac(a, n, .5)
        return ss(.0, .5, np.clip(1 - np.hypot(e * R, d - np.median(d)) / .011, 0, 1))

    def col(c):
        q = c.P
        o = mix(tint(len(q), (98, 87, 78)), A(58, 50, 45), ss(.42, .75, fbm(q, 26, c.seed)))
        o = mix(o, A(168, 162, 156), ss(.55, .85, vn(q, 20, c.seed + 2)) * .40)
        o = mix(o, A(142, 78, 40), ss(.52, .72, fbm(q, (15, 15, 15), c.seed + 5)) * .55)
        o = mix(o, A(126, 98, 66), ss(.55, .75, fbm(q, (9, 9, 30), c.seed + 8)) * .45)
        return mix(o, A(190, 184, 176), nails(c.L) * .6)
    m = M.Mat(col, lambda c, L: .0045 * (fbm(L, 34, c.seed) - .5) + .006 * nails(L), A(206, 200, 192), 1., .006)
    m.cav, m.st = A(.48, .42, .40), .85
    return m


def staves(wood, n=11, seed=5):
    """barrel: upright boards with their own tones and dark joints"""
    tones = 1 + (np.random.default_rng(seed).random(n) - .5) * .30

    def cut(L):
        a, r, _ = around(L)
        k, d = frac(a, n)
        return k, gauss(d * r, .0036)

    def col(c):
        k, j = cut(c.L)
        return mix(wood.col(c) * tones[k][:, None], A(48, 28, 16), j * .85)
    m = M.Mat(col, lambda c, L: wood.rel(c, L) - .006 * cut(L)[1], wood.light, .6, .008)
    m.cav, m.st = A(.56, .42, .33), .9
    return m


def paintwork(wood, paint=(168, 70, 40), pale=(206, 112, 70), deep=(112, 40, 24), worn=.52):
    """old oil paint on wood: rubbed off at the edges and in long flakes along the grain, a raised rim round the flakes"""
    def left(c, L):
        n = .62 * fbm(L, (5, 26, 26), c.seed + 11, 4) + .38 * vn(L, (16, 60, 60), c.seed + 12)
        return ss(worn - .015, worn + .03, 1 - n + .06 - .30 * gauss(c.e, .009))

    def col(c):
        k = left(c, c.L)
        o = mix(tint(len(k), paint), A(*deep), ss(.45, .8, fbm(c.L, (7, 14, 14), c.seed + 4)) * .6)
        o = mix(o, A(*pale), ss(.5, .85, vn(c.L, (4, 48, 48), c.seed + 6)) * .45)
        rim = np.clip(1 - np.abs(k - .5) * 2, 0, 1)
        return mix(mix(wood.col(c), o, k), A(*deep) * .7, rim * .5)
    m = M.Mat(col, lambda c, L: wood.rel(c, L) + .0028 * left(c, L), A(222, 160, 104), .35, .007)
    m.cav, m.st = A(.58, .40, .32), .9
    return m


def rope(base=(186, 142, 84), dark=(104, 68, 34), light=(232, 196, 136), r=.008):
    """laid cord: strands wind round the line L[0]"""
    lay = lambda L: np.sin(L[:, 0] * 260 + np.arctan2(L[:, 2], L[:, 1]) * 2)

    def col(c):
        t = lay(c.L)
        o = mix(tint(len(t), base), A(*dark), ss(-.2, -.95, t) * .75)
        return mix(o, A(*light), ss(.3, .95, t) * .45)
    return M.Mat(col, lambda c, L: .0025 * lay(L), None, 0., .01, (.55, .42, .30), .8)


def weave(q, f=150):
    """fine warp and weft, just enough to catch the light close up"""
    return np.sin(q[:, 0] * f * TAU / 2) * np.sin(q[:, 1] * f * TAU / 2)


def stitches(d, s, w=.0035, step=.022):
    """running stitch: d distance from the seam, s way along it"""
    return gauss(d, w) * ss(.12, .3, np.abs(np.modf(s / step + 99)[0] - .5))


class Canvas:
    """Bowed cover. L[0] along the cart, L[1] way round the bow from the +z edge (0) to the -z edge (arc), L[2] 0 cover, 1 front closing.
    Rust-red hems, seams over the bows, folds that start at the lacing, a patch and the pedlar's sign on both flanks: a button."""
    BASE, LIGHT, STAIN, RUST, DEEP = (224, 200, 154), (250, 236, 204), (160, 122, 76), (176, 70, 36), (116, 40, 22)

    def __init__(s, x0, x1, arc, bows, ties, sign, sign_r=.115, patches=()):
        s.x0, s.x1, s.arc, s.bows, s.ties, s.sign, s.sign_r, s.patches = x0, x1, arc, bows, ties, sign, sign_r, patches

    def edges(s, L):
        return np.minimum(L[:, 0] - s.x0, s.x1 - L[:, 0]), np.minimum(L[:, 1], s.arc - L[:, 1])

    def folds(s, L):
        """soft creases: fans above each lacing point, slack across the bays"""
        x, (_, v) = L[:, 0], s.edges(L)
        o = np.zeros(len(L))
        for i, t in enumerate(s.ties):
            d = np.hypot(x - t, v + .015)
            a = np.arctan2(x - t, v + .015)
            o += np.sin(a * 9 + i * 1.7) * np.exp(-d / .11) * ss(.0, .03, d)
        slack = vn(np.stack([x * 1., L[:, 1], x * 0], 1), (9, 5, 1), 41) - .5
        return o * .0075 + slack * .012 + .006 * (vn(np.stack([x + .35 * L[:, 1], L[:, 1], x * 0], 1), (16, 4, 1), 43) - .5)

    def seam(s, L):
        return np.min([np.abs(L[:, 0] - b) for b in s.bows], 0)

    def emblem(s, L):
        """painted button: rim, raised ring, four holes. returns paint cover and dark inner drawing"""
        cov, dark = np.zeros(len(L)), np.zeros(len(L))
        for sy in (s.sign[1], s.arc - s.sign[1]):
            x, y = L[:, 0] - s.sign[0], L[:, 1] - sy
            r = np.hypot(x, y) / s.sign_r + .05 * (vn(np.stack([x, y, x * 0], 1), 14, 7) - .5)
            hole = np.min([np.hypot(np.abs(x) - s.sign_r * .27, np.abs(y) - s.sign_r * .27) / s.sign_r], 0)
            disc = ss(1.02, .97, r) * ss(.135, .165, hole)
            cov = np.maximum(cov, disc)
            dark = np.maximum(dark, gauss(r - .70, .045) * disc)
        return cov, dark

    def patch(s, L):
        """sewn-on pieces: inside, stitches near the rim, rim shadow"""
        inn, st, rim, tone = np.zeros(len(L)), np.zeros(len(L)), np.zeros(len(L)), np.zeros(len(L), int)
        for i, (px, py, w, h, a) in enumerate(s.patches):
            x, y = L[:, 0] - px, L[:, 1] - py
            u, v = x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a)
            wob = .005 * np.sin(v * 60 + i) + .004 * np.sin(u * 47)
            d = np.minimum(w / 2 - np.abs(u), h / 2 - np.abs(v)) + wob
            k = ss(-.001, .002, d)
            inn = np.maximum(inn, k)
            rim = np.maximum(rim, gauss(d + .003, .005) * (1 - k))
            st = np.maximum(st, gauss(d - .011, .003) * ss(.1, .3, np.abs(np.modf((u + v) / .02 + 99)[0] - .5)))
            tone[k > .5] = i
        return inn, st, rim, tone

    def col(s, c):
        L, n = c.L, len(c.L)
        e, v = s.edges(L)
        q = np.stack([L[:, 0], L[:, 1], L[:, 2] * 3.1], 1)
        o = mix(tint(n, s.BASE), A(*s.LIGHT), ss(.45, .8, fbm(q, (5, 5, 5), 21)) * .7)
        o = mix(o, A(*s.STAIN), ss(.50, .80, fbm(q, (7, 4, 5), 22, 4)) * .42)
        o = mix(o, A(*s.STAIN) * .9, np.clip(ss(.20, .0, v) * (.35 + .9 * ss(.35, .7, fbm(q, (17, 5, 5), 23))), 0, .62))       # damp and dust creeping up from the rail
        cov = L[:, 2] < .5
        w = np.where(cov, s.seam(L), 1.)
        o = mix(o, A(*s.LIGHT), gauss(w, .022) * .55)                                                                       # rubbed bright over the bows
        o = mix(o, A(130, 94, 56), (gauss(np.abs(w - .012), .0028) * .55) + stitches(np.abs(w - .012), L[:, 1]) * .35)
        inn, st, rim, tone = s.patch(L)
        o = mix(o, np.array([(196, 150, 92), (186, 84, 46), (206, 176, 130)], float)[tone % 3] * (1 + .25 * (fbm(q, 24, 31) - .5))[:, None], inn * cov)
        o = mix(o, A(110, 74, 42), rim * .7 * cov)
        o = mix(o, A(252, 238, 206), st * .95 * cov)
        emb, ring = s.emblem(L)
        wear = ss(.72, .50, .6 * fbm(q, (13, 13, 13), 33, 4) + .4 * vn(q, 60, 34))
        o = mix(o, mix(tint(n, s.RUST), A(*s.DEEP), ss(.4, .8, fbm(q, 11, 35)) * .5), emb * cov * (.55 + .42 * wear))
        o = mix(o, A(*s.LIGHT), ring * .75 * cov)
        # hems: broad bands at the mouth, narrow along the rail; a double row of light stitches
        hem = np.maximum(ss(.064, .060, e + .004 * np.sin(L[:, 1] * 38)), ss(.034, .031, v + .003 * np.sin(L[:, 0] * 44)))
        rust = mix(tint(n, s.RUST), A(*s.DEEP), ss(.40, .78, fbm(q, (10, 10, 10), 36)) * .65)
        rust = mix(rust, A(222, 122, 72), ss(.5, .85, vn(q, (26, 9, 9), 37)) * .45)
        o = mix(o, rust, hem)
        o = mix(o, A(244, 206, 150), stitches(e - .052, L[:, 1]) * .85 + stitches(v - .026, L[:, 0], .0028) * .6 * (e > .06))
        o = mix(o, A(120, 84, 50), gauss(np.minimum(np.abs(e - .068), 9), .006) * .4)
        f = s.folds(L) * cov
        o = o * (1 + np.clip(f * 22, -.20, .14))[:, None]
        return o * (1 + .035 * weave(L))[:, None]

    def rel(s, c, L):
        e, v = s.edges(L)
        cov = L[:, 2] < .5
        w = s.seam(L)
        inn, st, rim, _ = s.patch(L)
        hem = np.maximum(ss(.066, .058, e), ss(.036, .029, v))
        return (s.folds(L) + .003 * gauss(w, .012) - .0025 * gauss(np.abs(w - .013), .003) + .0035 * inn - .002 * st) * cov + .0035 * hem - .003 * stitches(e - .052, L[:, 1]) \
            + .0007 * weave(L) + .0015 * (vn(np.c_[L[:, :2] * 1., L[:, 2]], 44, 45) - .5)

    def mat(s):
        m = M.Mat(s.col, s.rel, None, 0., .01)
        m.cav, m.st = A(.66, .50, .36), .74
        return m


def ribbon(base, dark, light, trim=None):
    """silk: L[0] across (-.5..+.5), L[1] down its length; sheen in long waves, a woven border"""
    def col(c):
        x, y = c.L[:, 0], c.L[:, 1]
        w = np.sin(y * 34 + c.seed + 1.4 * vn(c.L, (3, 14, 1), c.seed))
        o = mix(tint(len(x), base), A(*dark), ss(.1, -.9, w) * .75)
        o = mix(o, A(*light), ss(.25, .95, w) * .75)
        if trim:
            o = mix(o, A(*trim), ss(.30, .34, np.abs(x)) * ss(.46, .43, np.abs(x)) * .9)
        return mix(o, A(*dark) * .8, ss(.46, .5, np.abs(x)) * .5)
    return M.Mat(col, lambda c, L: .0012 * (vn(L, (60, 60, 1), c.seed) - .5), None, 0., .01, (.6, .5, .45), .45)


def spool(base, dark, light):
    """ribbon wound up: fine turns, a loose end"""
    def col(c):
        a, r, d = around(c.L)
        t = np.sin((r * 700 if np.ptp(r) > .012 else a * 2) + d * 420)
        return mix(mix(tint(len(a), base), A(*dark), ss(.2, -.8, t) * .6), A(*light), ss(.4, .9, t) * .4 + ss(.6, .85, vn(c.P, 30, c.seed)) * .3)
    return M.Mat(col, None, None, 0., .01, (.5, .4, .35), .7)


BUTTONS = np.array([(236, 222, 190), (206, 66, 38), (226, 168, 54), (70, 118, 104), (150, 92, 50), (244, 238, 222), (120, 138, 66), (188, 120, 86)], float)


def button_face(u, v, rgb):
    """face of a round button, u,v in radii: colour, height"""
    r = np.hypot(u, v)
    h = np.hypot(np.abs(u) - .24, np.abs(v) - .24)
    o = rgb * (1 + .22 * (v - u * .5))[:, None]
    o = mix(o, rgb * .60, gauss(r - .66, .09) * .8)
    o = mix(o, np.minimum(rgb * 1.28 + 16, 255), gauss(r - .84, .09) * .75)
    o = mix(o, A(46, 28, 20), ss(.15, .10, h))
    return mix(o, A(58, 36, 22), ss(.92, 1.0, r)), np.where(r < 1, .005 * (1 - ss(.10, .2, .2 - h) * .8 - .55 * ss(.72, .60, r)), 0.)


def one_button(rgb):
    """single button (turned disc): L[1], L[2] measured from its axis"""
    rgb = np.asarray(rgb, float)

    def col(c):
        R = c.info['r']
        o, _ = button_face(c.L[:, 1] / R, c.L[:, 2] / R, np.tile(rgb, (len(c.L), 1)))
        return np.where((np.abs(c.N @ c.info['ax']) > .6)[:, None], o, rgb * .72)
    return M.Mat(col, None, A(255, 244, 220), .3, .004, (.5, .38, .3), .8)


def button_heap(pick, r=.019):
    """a compartment full of buttons: three layers of discs thrown over each other; L[1], L[2] in the plane"""
    def look(L, seed):
        q = L[:, 1:3]
        col, hgt = np.tile(A(66, 42, 26), (len(q), 1)), np.zeros(len(q))
        for lay in range(4):
            g = r * 1.62
            o = np.array([.31, .57]) * lay * g + seed % 13 * .01
            i0 = np.floor((q + o) / g)
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    k = i0 + [a, b]
                    h = lambda s: np.modf(np.abs(np.sin(k[:, 0] * 127.1 + k[:, 1] * 311.7 + s + lay * 17 + seed % 97)) * 43758.5)[0]
                    p = (k + .5 + np.stack([h(1) - .5, h(2) - .5], 1) * .7) * g - o
                    d = (q - p) / (r * (.72 + .34 * h(3)))[:, None]
                    on = (np.hypot(d[:, 0], d[:, 1]) < 1) & (h(4) < .8)
                    if not on.any():
                        continue
                    t = h(6) * TAU
                    u, v = d[:, 0] * np.cos(t) + d[:, 1] * np.sin(t), d[:, 1] * np.cos(t) - d[:, 0] * np.sin(t)
                    f, z = button_face(u, v, BUTTONS[np.asarray(pick)[(h(5) * len(pick)).astype(int) % len(pick)]])
                    col, hgt = np.where(on[:, None], f, col), np.where(on, z + lay * .002, hgt)
        return col, hgt
    return M.Mat(lambda c: look(c.L, c.seed)[0], lambda c, L: look(L, c.seed)[1], None, 0., .01, (.5, .36, .28), .7)


def striped(cols, f=26):
    """woven blanket: bands across L[2]"""
    T = np.array(cols, float)

    def col(c):
        t = c.L[:, 2] * f + .15 * vn(c.L, (20, 30, 30), c.seed)
        o = T[np.floor(t).astype(int) % len(T)]
        return o * (1 + .16 * (fbm(c.P, 40, c.seed) - .5) + .07 * np.sin(c.L[:, 1] * 900))[:, None]
    return M.Mat(col, lambda c, L: .004 * (fbm(L, 40, c.seed) - .5), A(250, 226, 180), .4, .006, (.6, .44, .34), .9)
