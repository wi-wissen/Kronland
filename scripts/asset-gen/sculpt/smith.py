"""The smith: stocky, beard, beanie, leather apron, gauntlets that really grip hammer and tongs, anvil for work."""
import numpy as np, sys
from sdf import *
from strands import Strands
from body import *
from face import Eyes
from rig import Rig

MAG = hexc('ff00ff'); SKIN, BLUSH = hexc('e8a27c'), hexc('d8694c'); BEARD, BEARDL = hexc('2e2622'), hexc('6d5c50')
SH, EL, WR = V(.209, 1.089, -.036), V(.338, .9375, -.042), V(.497, .8015, -.003)
HI, KN, AN, TO = V(.100, .664, -.010), V(.1535, .400, .027), V(.186, .124, .022), V(.2325, .049, .091)
ZB = -.022
EYES = Eyes(.0500, 1.340, .056, .043, (.0290, .0215), iris=.0195, turn=8, col=('6d3d1c', 'b8702f', '2c1509'), lash=(.0020, .0006, .0004), lashcol='3a221a', lid='c27a5a', tilt=-.002, look=.003)
D, T, N = hand_frame(EL, WR); HS = 1.36; FIST = (74, 86, 62)
GRIP = (WR + D * .056 * HS + N * .0305 * HS).astype(F)          # where a handle runs through the fist (left; mirrored on the right)


def make_rig(file):
    r = Rig(file); r.bone('Jaw', 'Head', (0, 1.28, -.02)); r.bone('Lids', 'Head', EYES.c * np.array([0, 1, 1])); r.bone('Brows', 'Head', (0, 1.385, .09)); r.bone('Eyes', 'Head', EYES.c * np.array([0, 1, 1]))
    r.bone('Apron0', 'Hips', (0, .74, .13)); r.bone('Apron1', 'Apron0', (0, .58, .15))
    r.bone('Tongs', 'LeftHand', WR); r.bone('Anvil', 'Armature', (0, 0, 0)); return r


def sym(p): return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


def weights(r):
    def head(p):
        y, z = p[:, 1], p[:, 2]; q = EYES.local(p); rr = np.sqrt((q ** 2).sum(1)); o = EYES.opening(q)
        lid = step(.0100, .0060, rr - EYES.r) * step(.015, .005, o) * step(-.010, -.003, q[:, 1]) * (q[:, 2] > 0)
        nk = step(1.215, 1.13, y) * step(.08, .04, z); return r.pack(p, {'Head': (1 - nk) * (1 - lid), 'neck': nk, 'Lids': lid * (1 - nk)})
    def beard(p):
        j = step(1.258, 1.236, p[:, 1]) * step(-.05, .05, p[:, 2]); return r.pack(p, {'Head': 1 - j, 'Jaw': j})
    def apron(p):
        a = step(.80, .72, p[:, 1]); b = step(.62, .54, p[:, 1]); l = step(-.05, .05, p[:, 0]); w = {k: v * (1 - a) for k, v in r.torso(p).items()}
        side = step(.05, .15, np.abs(p[:, 0])) * .80 * a
        for k, v in (('Apron0', a * (1 - b) * (1 - side / np.maximum(a, 1e-3))), ('Apron1', a * b * (1 - side / np.maximum(a, 1e-3))), ('LeftUpLeg', side * l), ('RightUpLeg', side * (1 - l))): w[k] = w.get(k, 0) + v
        return r.pack(p, w)
    d = dict(face=head, beard=beard, shirt=r.shirt(.13, .23), arm=r.limb('arm'), leg=r.limb('leg'), trousers=r.trousers(), torso=lambda p: r.pack(p, r.torso(p)), apron=apron,
             scarf=lambda p: r.pack(p, {'Spine': step(1.17, 1.12, p[:, 1]), 'neck': step(1.12, 1.17, p[:, 1])}), eyes=r.one('Eyes'), brows=r.one('Brows'))
    return lambda n: d.get(n) or r.one(n)


def head_sdf(p):
    s = sym(p); d = ell(p, (0, 1.375, -.035), (.128, .136, .138)); d = smin(d, ell(p, (0, 1.275, .000), (.120, .100, .102)), .05)
    d = smin(d, box(p, (0, 1.222, .022), (.082, .040, .062), .035), .05); d = smin(d, ball(s, (.066, 1.285, .050), .045), .035)
    d = smax(d, -ell(s, (.052, 1.338, .118), (.040, .030, .026)), .03); d = smin(d, ell(s, (.045, 1.376, .072), (.050, .017, .028)), .025)
    d = smin(d, cone(p, (0, 1.345, .086), (0, 1.300, .118), .014, .026), .02); d = smin(d, ell(p, (0, 1.297, .124), (.030, .026, .027)), .010); d = smin(d, ball(s, (.026, 1.290, .105), .0165), .010)
    d = EYES.lids(d, p, (.0068, .0050))
    R = rot(0, -24, -8).T; e = ell(s, (.137, 1.318, -.032), (.019, .043, .031), R); e = smax(e, -ell(s, (.151, 1.322, -.022), (.011, .028, .019), R), .010); d = smin(d, e, .012)
    return smin(d, cone(p, (0, 1.24, -.035), (0, 1.07, -.030), .075, .092), .03)


def head_col(p, n):
    c = np.repeat(SKIN[None], len(p), 0); x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    def tint(col, a): nonlocal c; c = mix(c, col, np.clip(a, 0, 1)[:, None])
    tint(BLUSH, .55 * np.exp(-(((x - .080) / .032) ** 2 + ((y - 1.292) / .026) ** 2)) * (z > 0)); tint(BLUSH, .80 * np.exp(-((x / .032) ** 2 + ((y - 1.293) / .026) ** 2)) * step(.09, .125, z))
    tint(BLUSH, .55 * step(.125, .15, x)); tint(BEARD, .75 * step(1.262, 1.235, y) * step(-.075, -.045, z)); tint(hexc('7a5a4a'), .22 * step(.25, 1, noise(p, 34, 5)) * step(1.33, 1.28, y))   # soot
    return EYES.paint_lids(c, p)


def beard():
    st = Strands(.007); rng = np.random.RandomState(3); C = np.array([0, 1.30, -.03])
    for s in (-1, 1):
        for i in range(7):                                      # from the ear along the jaw to the chin
            t = i / 6; a = np.radians(82 - 72 * t); q = lambda y, r: np.array([s * np.sin(a) * r * 1.06, y, -.012 + np.cos(a) * r * 1.02])
            lo = 1.232 - .080 * t ** 1.3
            st.add([q(1.330 - .080 * t ** .6, .118), q(1.285 - .070 * t, .126), q(lo + .010, .118 - .006 * t), q(lo - .030, .098 - .010 * t), q(lo - .052, .078 - .012 * t) + (0, 0, .006)], [.008, .021, .027, .022, .005], center=C, flat=.72, seg=18)
        st.add([(s * .118, 1.392, -.020), (s * .126, 1.345, -.012), (s * .124, 1.295, -.002), (s * .112, 1.245, .012)], [.010, .018, .020, .012], center=C, flat=.6, seg=14)
    st.add([(0, 1.236, .085), (0, 1.200, .102), (0, 1.150, .092), (0, 1.118, .078)], [.014, .026, .024, .006], center=C, flat=.75, seg=12)
    return st


def nape(p):
    a = np.arctan2(np.abs(p[..., 0]), -(p[..., 2] + .035)); d = np.minimum(ell(p, (0, 1.375, -.035), (.138, .146, .148)), smin(ell(p, (0, 1.375, -.035), (.138, .146, .148)), ell(p, (0, 1.290, -.055), (.112, .085, .098)), .04))
    low = 1.245 + .012 * np.sin(p[..., 0] * 90) + .085 * step(.9, 1.7, a) - p[..., 1]; return smax(d - .003 * np.sin(a * 24), np.maximum(low, np.maximum(p[..., 2] - .006, p[..., 1] - 1.43)), .012)


def moustache():
    st = Strands(.005); C = np.array([0, 1.27, .0])
    for s in (-1, 1):
        st.add([(s * .003, 1.272, .116), (s * .030, 1.268, .116), (s * .062, 1.248, .092), (s * .082, 1.232, .064)], [.013, .0195, .0165, .003], center=C, flat=.8, seg=16)
        st.add([(s * .003, 1.264, .114), (s * .026, 1.253, .113), (s * .052, 1.234, .094), (s * .066, 1.222, .076)], [.010, .014, .012, .003], center=C, flat=.8, seg=14)
    return st


def beard_col(st):
    def f(p, n):
        d, t, i, w = st.eval(p); g = np.sin(w * 9 + i * 1.7) * .5 + np.sin(w * 21 + i) * .25; l = np.clip(.30 + .28 * g + .34 * n[:, 1], 0, 1)
        return mix(BEARD[None], BEARDL[None], (l * .9)[:, None]) * (1 - .3 * step(.7, 1, np.abs(w)))[:, None]
    return f


def beanie(p):
    y, z = p[..., 1], p[..., 2]; q = loc(p, (0, 1.425, -.040), rot(-7, 0, 0).T); a = np.arctan2(q[..., 0], q[..., 2])
    crown = ell(p, (0, 1.425, -.042), (.143, .128, .150)); crown = smin(crown, ell(p, (0, 1.500, -.100), (.080, .050, .066), rot(-30, 0, 0).T), .05)
    crown = smax(crown, .0 - q[..., 1], .01) - .0030 * np.abs(np.sin(a * 15)) * step(.13, .04, q[..., 1])
    rr = np.hypot(q[..., 0], q[..., 2] / 1.05); band = np.sqrt(np.maximum(np.abs(rr - .139) - .006, 0) ** 2 + np.maximum(np.abs(q[..., 1] - .004) - .018, 0) ** 2) - .0085 - .0026 * np.sin(a * 44)
    return smin(crown, band, .003)


def torso(p, g=0.):
    d = ell(p, (0, 1.000, ZB - .004), (.172 + g, .125 + g, .118 + g)); d = smin(d, ell(p, (0, .845, ZB + .016), (.152 + g, .125 + g, .128 + g)), .08)
    d = smin(d, ell(p, (0, .735, ZB + .006), (.150 + g, .085 + g, .118 + g)), .05); return smin(d, cone(sym(p), (.05, 1.100, -.032), SH + V(-.01, 0, 0), .058 + g, .066 + g), .05)


def shirt(p):
    s = sym(p); d = np.maximum(torso(p, .004), .765 - p[..., 1]); d = d - .0030 * noise(p, 34, 2) * step(.12, .17, np.abs(p[..., 0]))
    ax = (EL - SH) / np.linalg.norm(EL - SH); y = (s - SH) @ ax; u = np.cross(ax, [0, 0, 1]).astype(F)
    sl = cone(s, SH, EL, .072, .063) + .0036 * np.sin(np.arctan2(s[..., 2] + .036, (s - SH) @ u) * 3 + 62 * y); sl = np.maximum(sl, y - .175); d = smin(d, sl, .03)
    d = smin(d, np.minimum(torus(s, SH + ax * .168, .052, .0150, frame(ax), sy=1.3), torus(s, SH + ax * .186, .049, .0125, frame(ax), sy=1.2)), .004)
    return smax(d, -cone(p, (0, 1.24, -.02), (0, 1.10, -.022), .098, .088), .010)


def skirt(p, t0=0.):
    """Front surface of the apron: follows the body on top, falls straight below the belly."""
    t = np.clip((.80 - p[..., 1]) / .36, 0, 1); a = np.arctan2(p[..., 0], p[..., 2] - ZB); rx, rz = .174 + .046 * t, .150 + .046 * t; r = np.hypot(p[..., 0], p[..., 2] - ZB)
    fall = r - rx * rz / np.sqrt((rz * np.sin(a)) ** 2 + (rx * np.cos(a)) ** 2) - .006 * t * np.cos(a * 6 + 1.0)
    return mix(torso(p, .0195), fall, step(.86, .77, p[..., 1])), a, r


def apron_edge(p):
    y = p[..., 1]; x = np.abs(p[..., 0]); s, a, r = skirt(p); w = mix(.098 + .10 * np.clip(1.06 - y, 0, .3), .185, step(.875, .800, y)); side = np.where(y > .815, x - w, (np.abs(a) - 1.22 + .10 * np.clip(.80 - y, 0, 1)) * r)
    return np.maximum(np.maximum(side, np.where(p[..., 2] > ZB, -1., .1)), np.maximum(y - 1.062 - .010 * step(.03, .10, x), .435 + .012 * np.cos(p[..., 0] * 26) - y))


def apron(p):
    s, a, r = skirt(p); d = smax((np.abs(s) - .0080) * .9, apron_edge(p), .006)
    pk = np.maximum(np.maximum(np.abs(s - .0095) - .0045, np.abs(p[..., 0]) - .070), np.maximum(p[..., 1] - 1.0, .925 - p[..., 1] + 2.0 * p[..., 0] ** 2)); pk = np.where(p[..., 2] > ZB, pk, 1)
    d = smin(d, pk * .9, .0015)
    f = lambda c: np.where(p[..., 2] > ZB, np.maximum(np.abs(s - .0095) - .0045, np.maximum(np.abs(np.abs(p[..., 0]) - .095) - .046, np.maximum(p[..., 1] - .690, .600 - p[..., 1]))), 1) * .9
    return smin(d, f(0), .0015)


def straps(p):
    b = torso(p, .0190); x = np.abs(p[..., 0]); y = p[..., 1]; c = .082 - .56 * np.clip(1.10 - y, 0, .4)
    c = np.where(p[..., 2] > -.03, np.abs(x - .082), np.minimum(np.abs(p[..., 0] - c), np.abs(p[..., 0] + c)))
    return np.maximum(smax(np.abs(b) - .0055, c - .0175, .004), np.where(p[..., 2] > -.03, 1.035, .80) - y)


def scarf(p):
    s = sym(p); q = loc(p, (0, 1.142, -.026), rot(15, 0, 0).T); a = np.arctan2(q[..., 0], q[..., 2]); rr = np.hypot(q[..., 0] / 1.10, q[..., 2])
    d = np.sqrt((rr - .098) ** 2 + (q[..., 1] / 1.45) ** 2) - (.0215 + .0035 * np.sin(a * 4 + q[..., 1] * 95))
    tri = smax(np.abs(torso(p, .017)) - .0065, np.maximum(np.abs(p[..., 0]) * .95 - (p[..., 1] - .965) * 1.1, p[..., 1] - 1.14), .006); d = smin(d, np.where(p[..., 2] < ZB, tri, 1), .015)
    k = V(0, 1.098, .098); d = smin(d, ell(p, k, (.022, .020, .017)), .006)
    tail = cone(s, (.008, 1.094, .098), (.052, 1.030, .112), .009, .026); tail = smax(tail, np.abs(p[..., 2] - .104 - .16 * (1.09 - p[..., 1])) - .0065, .006); tail = np.maximum(tail, 1.012 + .4 * np.abs(s[..., 0] - .04) - p[..., 1])
    return smin(d, tail - .0012 * np.sin(s[..., 0] * 260), .005)


def trousers(p):
    s = sym(p); d = ell(p, (0, .690, ZB + .008), (.150, .095, .116)); leg = cone(s, HI + V(.006, -.02, 0), KN, .092, .080); leg = smin(leg, cone(s, KN, AN + V(-.002, .135, 0), .080, .074), .03)
    d = smin(d, leg - .0036 * np.sin((s[..., 1] - .28) * 88 + 3 * np.sin(np.arctan2(s[..., 0] - .16, s[..., 2]) * 2)) * step(.50, .32, s[..., 1]), .035); c = AN + V(0, .118, .002)
    d = np.maximum(d, c[1] - p[..., 1]); return smin(d, torus(s, c + V(0, .014, 0), .064, .0190, sy=1.35), .005)


def gauntlet(p):
    s = sym(p); d = hand(s, EL, WR, FIST, HS, fr=(D, T, N)); L = float(np.linalg.norm(WR - EL)); y = (s - EL) @ D
    cuff = cone(s, EL + D * L * .42, WR + D * .012, .060, .042); cuff = np.maximum(cuff, L * .44 - y); cuff = smax(cuff, -np.maximum(cone(s, EL + D * L * .3, EL + D * L * .62, .054, .044), y - L * .6), .004)
    d = smin(d, np.maximum(cuff, y - L * 1.05), .02); return smin(d, np.minimum(torus(s, EL + D * L * .46, .057, .0060, frame(D)), torus(s, EL + D * L * .90, .0425, .0050, frame(D), sy=1.4)), .003)


# ---- tools, modelled right in the fist ------------------------------------------------------------
def mir(v): return np.asarray(v, F) * V(-1, 1, 1)
TX = np.array([T, D, N], F)                                     # local axes: along the handle, down (strike), palm


def hammer(p):
    q = loc(sym(p), GRIP, TX); w = .0195 + .0030 * np.cos(q[..., 0] * 28)
    h = np.sqrt((q[..., 1] / 1.12) ** 2 + q[..., 2] ** 2) - w; h = np.maximum(h, np.abs(q[..., 0] - .095) - .195); return smax(h, np.abs(q[..., 0] - .095) - .192, .006)


def hammer_head(p):
    q = loc(sym(p), GRIP, TX) - V(.262, 0, 0); o = np.maximum(np.maximum(np.abs(q[..., 0]), np.abs(q[..., 2])), (np.abs(q[..., 0]) + np.abs(q[..., 2])) * .76); b = smax(o - .046, np.abs(q[..., 1]) - .076, .010)
    b = smin(b, smax(o - .038, np.abs(q[..., 1]) - .086, .008), .006); b = smax(b, -smax(np.abs(np.abs(q[..., 1]) - .040) - .004, .043 - o, .003), .003); return b


def tongs(p):
    q = loc(p, GRIP, TX); st = None
    for s in (-1, 1):
        pts = [(-.105, s * .015, 0), (-.03, s * .0135, 0), (.075, s * .011, 0), (.115, 0, .002 * s), (.150, -s * .020, 0), (.190, -s * .017, 0), (.232, -s * .0095, 0)]
        d = tube(q, np.array(pts, F), [.0068, .0072, .0085, .0105, .0085, .0080, .0068]); st = d if st is None else np.minimum(st, d)
    return smin(st, cyl(q, (.115, 0, -.013), (.115, 0, .013), .010, .003), .002)


def iron(p): q = loc(p, GRIP, TX); return box(q, (.300, 0, 0), (.090, .0085, .014), .004)
def iron_col(p, n): q = loc(p, GRIP, TX); t = step(.22, .34, q[:, 0]); c = mix(hexc('5a2a1c')[None], hexc('ff6a1c')[None], t[:, None]); return mix(c, hexc('ffd873')[None], (step(.60, 1, t) * .75)[:, None])


ANV = V(0, 0, .43); AY = .600                                   # anvil in front of him, height of the face
def anvil(p):
    q = p - ANV; x, y, z = q[..., 0], q[..., 1], q[..., 2]; b = box(q, (0, AY - .038, 0), (.118, .038, .058), .008)
    b = smin(b, np.maximum(cone(q, (.10, AY - .030, 0), (.250, AY - .016, 0), .042, .006), y - AY + .004), .008); b = smin(b, box(q, (-.145, AY - .022, 0), (.045, .020, .046), .006), .006)
    t = np.clip((AY - .06 - y) / .11, 0, 1); w = .070 - .10 * t * (1 - t) + .02 * t; waist = np.maximum(np.maximum(np.abs(x) - w * 1.15, np.abs(z) - w * .78), np.maximum(y - AY + .06, AY - .175 - y)) * .8
    return smin(smin(b, waist, .012), box(q, (0, AY - .180, 0), (.108, .018, .070), .008), .012)
def stump(p):
    q = p - ANV; a = np.arctan2(q[..., 0], q[..., 2]); r = np.hypot(q[..., 0], q[..., 2]); d = np.maximum(r - (.150 + .020 * np.clip(.12 - q[..., 1], 0, 1) / .12 + .005 * np.sin(a * 7) + .003 * np.sin(a * 17 + 1)), np.maximum(q[..., 1] - AY + .198, -q[..., 1]))
    return smin(smax(d, q[..., 1] - AY + .200, .008), np.minimum(torus(q, (0, .30, 0), .152, .0085, sy=1.8), torus(q, (0, .10, 0), .160, .0085, sy=1.8)), .001) * .9
def stump_col(p, n):
    q = p - ANV; a = np.arctan2(q[:, 0], q[:, 2]); r = np.hypot(q[:, 0], q[:, 2]); top = n[:, 1] > .7; c = np.repeat(hexc('6a4629')[None], len(p), 0) * (1 + .22 * np.sin(a * 23 + 2 * np.sin(q[:, 1] * 20)))[:, None]
    c = np.where(top[:, None], hexc('b98a56')[None] * (1 + .12 * np.sin(r * 420))[:, None], c); b = np.minimum(np.abs(q[:, 1] - .30), np.abs(q[:, 1] - .10)) < .0155
    return np.where((b & ~top)[:, None], hexc('4d5056')[None] * (.9 + .2 * n[:, 1:2]), shade(c, p, n, .12))


def parts(r):
    W = weights(r); bd, mo = beard(), moustache(); AP = '6a3d22'
    bw = Strands(.004)
    for s in (-1, 1): bw.add([(s * .017, 1.3890, .099), (s * .044, 1.3955, .096), (s * .074, 1.3870, .078), (s * .092, 1.3700, .054)], [.0095, .0125, .0110, .0035], up=(0, .2, 1), flat=.7, seg=12)
    base = lambda p: np.maximum(np.maximum(head_sdf(p) - .010, p[..., 1] - 1.262 - .10 * np.clip(.055 - p[..., 2], -.04, .3) * 1.4), np.maximum(-.035 - p[..., 2], 1.175 - p[..., 1]))
    mag = lambda p, n: MAG[None] * np.clip(.80 + .16 * n[:, 1] + .06 * noise(p, 22, 8), .4, 1)[:, None]
    def capcol(p, n):
        a = np.arctan2(p[:, 0], p[:, 2] + .04); return MAG[None] * np.clip(.80 + .14 * n[:, 1] + .07 * np.sin(a * 44) * step(1.46, 1.44, p[:, 1]), .4, 1)[:, None]
    knit = lambda p: .0011 * np.sin(np.arctan2(p[:, 0], p[:, 2] + .04) * 60 + 1.6 * np.abs(np.sin(p[:, 1] * 260))) * step(1.45, 1.47, p[:, 1])
    skin = lambda p, n: mix(shade(np.repeat(SKIN[None], len(p), 0), p, n, .12), BLUSH[None], (.25 * step(.05, .01, np.abs(p[:, 1] - EL[1] + .01)))[:, None])
    def tcol(p, n): c = shade(np.repeat(hexc('575b63')[None], len(p), 0), p, n, .22, 6, 30); return mix(c, hexc('b78c5a')[None], (step(.292, .284, p[:, 1]) * .95)[:, None])
    st = lambda p: (np.maximum(apron_edge(p) + .012, -9), p[:, 0] + p[:, 1])
    def rivets(p):
        s = sym(p); z = .110; d = ell(s, (.082, 1.044, .1075), (.0115, .0115, .007)); return d
    wood = lambda p, n: shade(np.repeat(hexc('8c5a30')[None], len(p), 0) * (1 + .13 * np.sin((p[:, 0] + p[:, 2] * .3) * 700 + 3 * np.sin(p[:, 2] * 40)))[:, None], p, n, .16)
    def hot(p, n):
        q = loc(sym(p), GRIP, TX); c = metal('5b5f66')(p, n); return mix(c, hexc('a9aeb5')[None], (step(.066, .082, np.abs(q[:, 1])) * .8)[:, None])
    def anvcol(p, n): c = metal('54585f')(p, n); return mix(c, hexc('a4a9b0')[None], (step(.75, .95, n[:, 1]) * step(AY - .03, AY - .01, p[:, 1]) * .8)[:, None])
    right = lambda f: lambda p: np.where(p[..., 0] < 0, f(p), 1.)
    P = [
        Part('head', (-.19, 1.06, -.20), (.19, 1.53, .17), .0022, head_sdf, head_col, W('face'), tris=2600, game=430, uv=1.8),
        Part('hair', (-.16, 1.17, -.21), (.16, 1.44, .06), .0026, nape, lambda p, n: mix(BEARD[None], BEARDL[None], (np.clip(.25 + .3 * n[:, 1] + .25 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 70 + 2 * np.sin(p[:, 1] * 60)), 0, 1) * .8)[:, None]), W('Head'), tris=420, game=80,
             detail=lambda p: .0010 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 70 + 2 * np.sin(p[:, 1] * 60))),
        Part('eyes', (-.10, 1.29, .03), (.10, 1.39, .11), .0016, EYES.ball, EYES.paint, W('eyes'), tris=220, game=50, uv=2.2, gloss=.8),
        Part('brows', (-.11, 1.345, .03), (.11, 1.415, .125), .0014, bw, beard_col(bw), W('brows'), tris=170, game=36),
        Part('beard', (-.17, 1.07, -.09), (.17, 1.42, .16), .0024, lambda p: smin(bd(p), base(p), .01), beard_col(bd), W('beard'), tris=1300, game=220, detail=lambda p: .0011 * np.sin(bd.eval(p)[3] * 9 + bd.eval(p)[2])),
        Part('moustache', (-.10, 1.20, .03), (.10, 1.30, .15), .0016, mo, beard_col(mo), W('Head'), tris=360, game=70, detail=lambda p: .0009 * np.sin(mo.eval(p)[3] * 9)),
        Part('beanie', (-.17, 1.39, -.24), (.17, 1.58, .14), .0025, beanie, capcol, W('Head'), tris=1200, game=190, detail=knit),
        Part('shirt', (-.38, .75, -.18), (.38, 1.18, .14), .0034, shirt, lambda p, n: shade(np.repeat(hexc('efe3cb')[None], len(p), 0), p, n, .16, 4), W('shirt'), tris=1500, game=240, detail=weave()),
        Part('scarf', (-.15, .95, -.17), (.15, 1.20, .15), .0026, scarf, mag, W('scarf'), tris=900, game=150, detail=weave()),
        Part('apron', (-.23, .42, -.03), (.23, 1.09, .19), .0030, apron, leather(AP, stitch=st), W('apron'), tris=2400, game=260, detail=grain()),
        Part('straps', (-.12, .79, -.17), (.12, 1.19, .13), .0026, straps, leather('4a2914'), W('torso'), tris=800, game=70, detail=grain()),
        Part('rivets', (-.10, 1.025, .085), (.10, 1.06, .12), .0014, rivets, metal('c08e45'), W('torso'), tris=90, game=12, gloss=.5),
        Part('belt', (-.19, .765, -.16), (.19, .835, .15), .0026, lambda p: smax(smin(torso(p, .022), skirt(p)[0] - .012, .02), np.abs(p[..., 1] - .800) - .0165, .005), leather('43240f'), W('Spine02'), tris=500, game=50, detail=grain()),
        Part('trousers', (-.28, .22, -.16), (.28, .80, .14), .0036, trousers, tcol, W('trousers'), tris=1100, game=230, detail=weave()),
        Part('forearms', (-.45, .82, -.10), (.45, 1.02, .03), .0030, lambda p: smin(cone(sym(p), SH + (EL - SH) * .7, EL, .050, .049), cone(sym(p), EL, WR, .051, .038), .02), skin, W('arm'), tris=300, game=60),
        Part('gauntlets', (-.62, .64, -.09), (.62, .93, .10), .0028, gauntlet, leather('3f2616', '7a4e2c'), W('arm'), tris=1500, game=260, detail=grain(), uv=1.1),
        Part('boots', (-.32, .0, -.09), (.32, .29, .22), .0032, lambda p: boot(sym(p), AN, TO, AN + V(-.002, .145, 0), r=(.056, .060), size=1.10)[0], leather('5a3218', '9a6236'), W('leg'), tris=800, game=170, detail=grain()),
        Part('soles', (-.32, -.01, -.09), (.32, .04, .22), .0028, lambda p: boot(sym(p), AN, TO, AN + V(-.002, .145, 0), size=1.10)[1], flat('2e1c0e'), W('leg'), tris=300, game=60),
    ]
    P += [Part('hammer', (-.60, .60, -.16), (-.38, .85, .33), .0026, right(hammer), wood, W('RightHand'), tris=260, game=60),
          Part('hammerhead', (-.68, .52, .15), (-.30, .88, .36), .0026, right(hammer_head), hot, W('RightHand'), tris=420, game=100, detail=grain(.0007), gloss=.35)]
    P[-1].prop = P[-2].prop = None
    for part, prop in ((Part('tongs', (.38, .60, -.16), (.62, .86, .29), .0020, tongs, metal('4b4e54'), W('Tongs'), tris=500, game=110, gloss=.3), 'Tongs'),
                       (Part('iron', (.38, .60, .16), (.62, .86, .43), .0022, iron, iron_col, W('Tongs'), tris=60, game=24), 'Tongs'),
                       (Part('anvil', (-.22, .36, .33), (.28, .63, .53), .0030, anvil, anvcol, W('Anvil'), tris=700, game=150, detail=grain(.0007), gloss=.35), 'Anvil'),
                       (Part('stump', (-.20, -.01, .23), (.20, .43, .63), .0040, stump, stump_col, W('Anvil'), tris=400, game=90), 'Anvil')):
        part.prop = prop; P.append(part)
    return P


if __name__ == '__main__':
    from preview import sheet
    J = 'Hips Spine02 Spine01 Spine neck Head LeftShoulder LeftArm LeftForeArm LeftHand LeftUpLeg LeftLeg LeftFoot LeftToeBase'.split()
    r = Rig.__new__(Rig); r.names, r.pos, r.parent, r.extra = J, {k: V(0, 0, 0) for k in J}, {}, []
    P = parts(r); zoom = len(sys.argv) > 2
    sheet([p for p in P if getattr(p, 'prop', None) != 'Anvil'], sys.argv[1], (0, 1.3, 0) if zoom else (0, .78, 0), 1.5 if zoom else 4.6, size=(480, 700))
