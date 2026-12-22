"""Nelia, complete: clothes, hands, boots, cape. Joints from the existing skeleton (review/sculpt/nelia.skel.json)."""
import numpy as np, sys
from sdf import *
from strands import Strands
from body import *
from rig import Rig
import nelia_head

MAG = hexc('ff00ff')
SH, EL, WR = V(.156, 1.075, .028), V(.250, .899, .015), V(.373, .7285, .046)
HI, KN, AN, TO = V(.100, .724, .033), V(.150, .4055, .082), V(.206, .114, .079), V(.2205, .040, .146)
ZB = .018
CAPE = [(i, j) for i in 'LCR' for j in range(4)]
CAPE_Y = [1.02, .84, .66, .48]


def make_rig(file):
    r = Rig(file)
    for i in 'LCR':
        x = {'L': .13, 'C': 0, 'R': -.13}[i]
        for j, y in enumerate(CAPE_Y): r.bone(f'Cape{i}{j}', 'Spine' if j == 0 else f'Cape{i}{j-1}', (x * (1 + .12 * j), y, -.085 - .024 * j + (.03 if x else 0)))
    for j, (y, z) in enumerate(((1.225, -.155), (1.12, -.187), (1.02, -.197))): r.bone(f'Braid{j}', 'Head' if j == 0 else f'Braid{j-1}', (0, y, z))
    r.bone('Jaw', 'Head', (0, 1.285, .010)); r.bone('Lids', 'Head', (0, 1.338, .083)); r.bone('Brows', 'Head', (0, 1.40, .12))
    r.bone('Eyes', 'Head', (0, 1.338, .083))
    return r


def weights(r):
    def face(p):
        h = np.ones(len(p), F); y, z, x = p[:, 1], p[:, 2], p[:, 0]
        my = nelia_head.mouthy(x); wide = step(.075, .030, np.abs(x))
        low = (y < my).astype(F)
        jaw = low * step(-.02, .07, z) * (1 - step(1.18, 1.15, y) * step(.09, .03, z)) * np.maximum(wide, step(1.25, 1.215, y) * .8) * step(1.262, 1.240, y + 0 * z)
        E = nelia_head.EYES; q = E.local(p); rr = np.sqrt((q ** 2).sum(1)); o = E.opening(q)
        lid = step(.0100, .0060, rr - E.r) * step(.017, .006, o) * step(-.012, -.004, q[:, 1]) * (q[:, 2] > 0)
        nk = step(1.215, 1.13, y - .25 * np.clip(z, -.1, .06)) * step(.10, .06, z)
        h = (1 - jaw) * (1 - lid)
        return r.pack(p, {'Head': h * (1 - nk), 'neck': h * nk * step(1.07, 1.12, y), 'Spine': h * nk * (1 - step(1.07, 1.12, y)), 'Jaw': jaw * (1 - lid), 'Lids': lid})
    def braid(p):
        c = r.chain(p, ['Head', 'Braid0', 'Braid1', 'Braid2'], .035); return r.pack(p, c)
    def cape(p):
        x = p[:, 0]; w = {}; col = {'L': step(.02, .12, x), 'R': step(-.02, -.12, x)}; col['C'] = 1 - col['L'] - col['R']
        top = step(1.0, 1.05, p[:, 1])
        for i in 'LCR':
            t = np.clip((CAPE_Y[0] + .06 - p[:, 1]) / .18, 0, 3.999)
            for j in range(4):
                a = np.clip(1 - np.abs(t - j - .5), 0, 1) if 0 < j < 3 else (np.clip(1.5 - t, 0, 1) if j == 0 else np.clip(t - 2.5, 0, 1))
                w[f'Cape{i}{j}'] = col[i] * a * (1 - top)
        w['Spine'] = top; return r.pack(p, w)
    def mantle(p):
        ax = np.abs(p[:, 0]); a = step(.11, .24, ax) * .55; l = step(-.01, .01, p[:, 0]); t = {'Spine': step(1.10, 1.02, p[:, 1]) * .5 + .5, 'neck': step(1.09, 1.15, p[:, 1]) * .4}
        return r.merge(p, (1 - a, t), (a * l, {'LeftArm': np.ones(len(p), F)}), (a * (1 - l), {'RightArm': np.ones(len(p), F)}))
    def blouse_w(p):   # the hem follows hips and thighs
        a = (p[:, 1] < .775)[:, None]; return np.where(a, r.trousers(.05, .55)(p), r.shirt()(p))
    d = dict(face=face, braid=braid, cape=cape, mantle=mantle, blouse=blouse_w, arm=r.limb('arm'), leg=r.limb('leg'), trousers=r.trousers(), torso=lambda p: r.pack(p, r.torso(p)),
             eyes=r.one('Eyes'), brows=r.one('Brows'))
    return lambda n: d.get(n) or r.one(n)


def sym(p): return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


def torso(p, g=0.0):
    """Upper body; g = growth. Slim waist, soft chest."""
    d = ell(p, (0, 1.000, ZB - .002), (.112 + g, .115 + g, .078 + g))
    d = smin(d, ell(p, (0, .840, ZB + .002), (.092 + g, .10 + g, .070 + g)), .07)
    d = smin(d, ell(p, (0, .745, ZB + .008), (.118 + g, .085 + g, .084 + g)), .06)
    d = smin(d, ell(sym(p), (.042, .985, ZB + .052), (.046 + g, .042 + g, .036 + g)), .04)
    return smin(d, cone(sym(p), (.03, 1.085, .012), SH, .040 + g, .050 + g), .04)


def folds(p, c, axis, f, amp):
    q = p - np.asarray(c, F); a = np.arctan2(q[..., 0], q[..., 2]); return amp * np.sin(a * f + 6 * q[..., 1] / .1 * .12 + 2 * np.sin(q[..., 1] * 23))


def blouse(p):
    s = sym(p); d = torso(p, .003)
    d = np.maximum(d, .775 - p[..., 1]); t = np.clip((.80 - p[..., 1]) / .16, 0, 1); a = np.arctan2(p[..., 0], p[..., 2] - ZB - .006)
    rx, rz = .116 + .070 * t, .092 + .052 * t; r = np.hypot(p[..., 0], p[..., 2] - ZB - .006)
    skirt = r - rx * rz / np.sqrt((rz * np.sin(a)) ** 2 + (rx * np.cos(a)) ** 2) - .0055 * t * np.cos(a * 9 + 1.2 * np.sin(a * 2))
    slit = .001 + .045 * t * t - np.abs(np.abs(a) - 1.62) * r * 1.0                      # open at the sides
    skirt = smax(smax(np.abs(skirt) - .0048, np.maximum(.655 + .012 * np.cos(a * 2) - p[..., 1], p[..., 1] - .80), .005), slit, .005) * .85
    d = smin(d, skirt, .008)
    ax = (EL - SH) / np.linalg.norm(EL - SH); y = (s - SH) @ ax
    puff = cone(s, SH, SH + ax * .150, .058, .056) + .0032 * np.sin(np.arctan2(s[..., 2] - .02, (s @ np.cross(ax, [0, 0, 1]).astype(F)) - SH @ np.cross(ax, [0, 0, 1]).astype(F)) * 9 + 30 * y)
    puff = np.maximum(puff, y - .163)
    d = smin(d, puff, .028)
    cuff = torus(s, SH + ax * .158, .045, .0125, frame(ax), sy=1.35)
    d = smin(d, cuff, .004)
    d = smax(d, -cone(p, (0, 1.150, .07), (0, 1.03, .125), .055, .022), .012)   # open neckline
    d = smax(d, -cone(p, (0, 1.2, -.0), (0, 1.09, .006), .062, .055), .010)
    return d


def bodice_edge(p):
    """> 0 outside the bodice area."""
    x = np.abs(p[..., 0]); front = step(-.02, .05, p[..., 2])
    top = p[..., 1] - (1.035 - .022 * front * step(.075, .0, x) + .03 * step(.05, .10, x))
    bot = .775 - .030 * front * step(.06, 0, x) - p[..., 1]
    gap = np.where(p[..., 2] > .02, (.010 + .026 * step(.80, 1.02, p[..., 1])) - x, -1.)
    arm = .062 - np.sqrt(((sym(p) - V(.165, 1.06, .02)) ** 2).sum(-1))
    return np.maximum(np.maximum(top, bot), np.maximum(gap, arm))


def bodice(p): return smax(torso(p, .0125), bodice_edge(p), .007)


def laces():
    st = Strands(.001); z = lambda x, y: .0905 + ZB + (.018 * np.exp(-((y - .985) / .05) ** 2)) - .010 * np.clip((.93 - y) / .1, 0, 1) - 3.5 * x * x
    ys = np.linspace(.815, 1.000, 6); hw = lambda y: .017 + .024 * float(step(.80, 1.02, np.array(y)))
    for a, b in zip(ys[:-1], ys[1:]):
        for s in (-1, 1):
            x0, x1 = s * hw(a), -s * hw(b); m = (a + b) / 2
            st.add([(x0, a, z(x0, a) + .001), (0, m, z(0, m) + .006 + .002 * s), (x1, b, z(x1, b) + .001)], [.0036, .0036, .0036], up=(0, 0, 1), flat=.8, seg=8)
    return st


def belt(p): return smax(torso(p, .020), np.abs(p[..., 1] - .792 + .05 * (p[..., 2] - ZB)) - .0165, .005)


def trousers(p):
    s = sym(p); d = ell(p, (0, .725, ZB + .008), (.116, .085, .088))
    leg = cone(s, HI + V(-.012, -.02, 0), KN + V(0, .02, 0), .068, .066); leg = smin(leg, cone(s, KN, AN + V(-.012, .165, -.002), .067, .060), .03)
    w = .0030 * np.sin((s[..., 1] - .30) * 95 + 3 * np.sin(np.arctan2(s[..., 0] - .15, s[..., 2] - .06) * 2)) * step(.52, .34, s[..., 1])
    d = smin(d, leg - w, .035)
    cut = AN + V(-.013, .148, -.002); d = np.maximum(d, cut[1] - p[..., 1])
    return smin(d, torus(s, AN + V(-.011, .162, -.002), .053, .0165, sy=1.3), .005)


def bracer(p):
    s = sym(p); ax = (WR - EL) / np.linalg.norm(WR - EL); L = np.linalg.norm(WR - EL); y = (s - EL) @ ax
    d = cone(s, EL, WR, .042, .0325) - .0085
    return smax(d, np.maximum(L * .34 - y, y - L * .93), .006), y / L


def cape_r(p):
    """Radial cape surface around the body: distance and angle."""
    y = p[..., 1]; t = np.clip((1.08 - y) / .80, 0, 1); a = np.arctan2(np.abs(p[..., 0]), -(p[..., 2] - .03))   # 0 = back
    rx = .150 + .085 * t ** .8; rz = .100 + .100 * t; fold = (.004 + .013 * t) * np.cos(a * 8.5 + .5 * np.sin(y * 9)) + .006 * t * np.cos(a * 3)
    r = np.hypot(p[..., 0], p[..., 2] - .03); R0 = rx * rz / np.sqrt((rz * np.sin(a)) ** 2 + (rx * np.cos(a)) ** 2 + 1e-9)
    return r - R0 - fold, a, t


def cape(p):
    d, a, t = cape_r(p); y = p[..., 1]; r = np.maximum(np.hypot(p[..., 0], p[..., 2] - .03), .05)
    th = .0055 + .0035 * step(.32, .29, y)
    edge = (a - (1.55 - .12 * t + .05 * np.sin(y * 21))) * r
    return smax(smax((np.abs(d) - th) * .85, edge, .006), np.maximum(.275 + .010 * np.cos(a * 8.5) - y, y - 1.075), .006)


def mantle(p):
    s = sym(p); base = smin(torso(p, .024), cone(s, SH + V(-.012, -.010, 0), SH + (EL - SH) * .42, .066, .082), .05)
    d = np.abs(base) - .0065
    a = np.arctan2(p[..., 0], p[..., 2] - .01); low = 1.005 + .012 * np.sin(a * 6) - .025 * step(0, -.06, p[..., 2]) + .030 * step(.10, .02, np.abs(p[..., 0])) * (p[..., 2] > 0)
    d = smax(d, low - p[..., 1], .006)
    v = np.where(p[..., 2] > .0, (.012 + .85 * np.clip(p[..., 1] - 1.068, 0, 1) + 1.1 * np.clip(1.062 - p[..., 1], 0, 1)) - np.abs(p[..., 0]), -1.)
    d = smax(d, v, .006)
    d = smax(d, -cone(p, (0, 1.25, -.01), (0, 1.095, .005), .068, .064), .006)
    # cowl: thick rolled collar and the hood lying on the back
    R = rot(24, 0, 0).T
    q = loc(p, (0, 1.122, .000), R); rr = np.hypot(q[..., 0] / 1.12, q[..., 2]); an = np.arctan2(q[..., 0], q[..., 2])
    ring = np.sqrt((rr - .084) ** 2 + (q[..., 1] / 1.25) ** 2) - (.0255 + .004 * np.sin(an * 5 + q[..., 1] * 60)) * (1 - .55 * step(.9, .15, np.abs(an)))
    ring = np.where(p[..., 2] > .03, smax(ring, .020 - np.abs(p[..., 0]), .008), ring)
    d = smin(d, ring, .014)
    hood = ell(p, (0, 1.062, -.112), (.102, .082, .054), rot(-14, 0, 0).T); hood = smax(hood, -ell(p, (0, 1.130, -.108), (.066, .050, .026)), .014)
    hood = hood - .0035 * np.sin(p[..., 1] * 95 + 14 * p[..., 0] ** 2 * 60)
    return smin(d, hood, .022)


def mag(p, n):
    k = np.clip(.80 + .16 * n[:, 1] + .06 * noise(p, 22, 8), .4, 1)
    return MAG[None] * k[:, None] + np.array([0, .0, 0], F)


def parts(r):
    W = weights(r); P = nelia_head.parts(W)
    LI, BR, BD, BT = 'f1e6d0', '6b3f22', '8a5a34', '5a3218'
    lace = laces(); bcol = leather('6e4023', stitch=lambda p: (bodice_edge(p) + .008, p[:, 1] + p[:, 0]))
    def forearm(p): s = sym(p); return smin(cone(s, SH + (EL - SH) * .75, EL, .040, .040), cone(s, EL, WR, .040, .027), .02)
    def boots(i):
        def f(p):
            s = sym(p); b = boot(s, AN, TO, AN + V(-.012, .165, -.004), r=(.047, .051), size=.98)
            return b[1] if i else smin(b[0], np.minimum(torus(s, AN + V(-.008, .105, -.003), .046, .007, sy=2.2), torus(s, AN + V(-.002, .030, .0), .047, .005, sy=2.4)), .003)
        return f
    def boot_lace():
        st = Strands(.001)
        for s in (-1, 1):
            f = np.array([TO[0] - AN[0], 0, TO[2] - AN[2]]); f = f / np.linalg.norm(f); x = np.array([f[2], 0, -f[0]])
            for i in range(4):
                c = AN + f * (.060 - .006 * i + (.024 if i == 0 else 0)) + np.array([0, -.018 + .030 * i, 0]) + (V(-.002 * i, 0, 0))
                a, b = c - x * .026 - f * .010, c + x * .026 - f * .010
                pts = np.array([a, c, b]); pts[:, 0] *= s; st.add(pts, [.0046, .0052, .0046], up=(0, .5, .5), flat=.8, seg=6)
        return st
    bl = boot_lace(); clasp_z = .1095
    def clasp(p):
        s = sym(p); d = cyl(s, (.030, 1.0665, clasp_z - .010), (.031, 1.0665, clasp_z + .002), .0125, .003); d = np.minimum(d, ball(s, (.031, 1.0665, clasp_z + .002), .006))
        return smin(d, box(p, (0, 1.0665, clasp_z - .002), (.026, .0038, .003), .002), .002)
    def pouch(p):
        c, R = V(-.150, .735, .080), rot(0, -52, 6).T; d = box(p, c, (.034, .036, .019), .012, R); q = loc(p, c, R)
        fl = smax(box(p, c, (.0365, .0385, .0215), .013, R), -.001 - q[..., 1] - .010 * np.cos(q[..., 0] / .036 * 1.4), .003)
        return np.minimum(smin(d, fl, .001), ball(p, c + rot(0, -52, 6) @ V(0, -.010, .023), .0055))
    def buckle(p):
        c = V(0, .789, ZB + .099); q = loc(p, c); return np.minimum(np.maximum(box(p, c, (.022, .021, .006), .004), -box(p, c, (.0135, .012, .02), .002)), box(p, c + V(.004, 0, .003), (.014, .0025, .003), .002))
    def brcol(p, n):
        d, y = bracer(p); c = leather('5d351c')(p, n); return mix(c, hexc('b98a55')[None], (np.minimum(step(.030, .018, np.abs(y - .47)), 1) + step(.030, .018, np.abs(y - .80)))[:, None] * .75)
    def brsdf(p):
        d, y = bracer(p); return d - .0028 * np.maximum(step(.036, .026, np.abs(y - .47)), step(.036, .026, np.abs(y - .80)))
    skin = lambda p, n: mix(shade(np.repeat(nelia_head.SKIN[None], len(p), 0), p, n, .10), nelia_head.BLUSH[None], (.35 * step(.72, .66, p[:, 1]) + .15 * step(.07, .02, np.abs(p[:, 1] - EL[1])))[:, None])
    linen = lambda p, n: mix(shade(np.repeat(hexc(LI)[None], len(p), 0), p, n, .14, 4), hexc('b79a72')[None], (.35 * step(.685, .662, p[:, 1]))[:, None])
    def tcol(p, n):
        c = shade(np.repeat(hexc(BD)[None], len(p), 0), p, n, .22, 6, 30); return mix(c, hexc('c79a63')[None], (step(.305, .295, p[:, 1]) * .9)[:, None])
    P += [
        Part('blouse', (-.33, .66, -.13), (.33, 1.17, .17), .0030, blouse, linen, W('blouse'), tris=1700, game=230, detail=weave()),
        Part('bodice', (-.16, .72, -.10), (.16, 1.08, .16), .0026, bodice, bcol, W('torso'), tris=1300, game=170, detail=grain()),
        Part('laces', (-.06, .795, .06), (.06, 1.02, .15), .0014, lace, flat('d8b27a'), W('torso'), tris=420, game=24, uv=.7),
        Part('belt', (-.17, .755, -.11), (.17, .83, .16), .0024, belt, leather('4c2a14', stitch=lambda p: (np.abs(p[:, 1] - .792 + .05 * (p[:, 2] - ZB)) - .0115, np.arctan2(p[:, 0], p[:, 2]) * .12)), W('Hips'), tris=300, game=50, detail=grain()),
        Part('buckle', (-.03, .76, .10), (.03, .82, .15), .0013, buckle, metal('c79a4a'), W('Hips'), tris=140, game=12, gloss=.5),
        Part('pouch', (-.22, .68, .01), (-.09, .79, .15), .0018, pouch, leather('7d4b28'), W('Hips'), tris=300, game=40, detail=grain()),
        Part('trousers', (-.27, .24, -.10), (.27, .82, .19), .0034, trousers, tcol, W('trousers'), tris=1300, game=240, detail=weave()),
        Part('forearms', (-.41, .69, -.05), (.41, .97, .10), .0026, forearm, skin, W('arm'), tris=360, game=70),
        Part('bracers', (-.41, .70, -.05), (.41, .88, .11), .0024, brsdf, brcol, W('arm'), tris=1300, game=130, detail=grain()),
        Part('hands', (-.50, .56, -.05), (.50, .76, .13), .0022, lambda p: hand(sym(p), EL, WR, scale=1.02), skin, W('arm'), tris=1300, game=180, uv=1.1),
        Part('boots', (-.32, .0, -.03), (.32, .32, .27), .0030, boots(0), leather('5a3218', '9a6236'), W('leg'), tris=900, game=180, detail=grain()),
        Part('soles', (-.32, -.01, -.03), (.32, .04, .27), .0026, boots(1), flat('33200f'), W('leg'), tris=300, game=60),
        Part('bootlaces', (-.30, .06, .08), (.30, .26, .26), .0016, bl, flat('caa06a'), W('leg'), tris=240, game=12, uv=.6),
        Part('cape', (-.30, .24, -.27), (.30, 1.10, .10), .0036, cape, mag, W('cape'), tris=1500, game=230, detail=weave()),
        Part('mantle', (-.29, .93, -.20), (.29, 1.23, .16), .0028, mantle, mag, W('mantle'), tris=1400, game=230, detail=weave()),
        Part('clasp', (-.05, 1.04, .08), (.05, 1.09, .13), .0012, clasp, metal('d3a24a'), W('Spine'), tris=220, game=20, gloss=.5),
    ]
    return P


if __name__ == '__main__':
    import json; from preview import sheet
    J = 'Hips Spine02 Spine01 Spine neck Head LeftShoulder LeftArm LeftForeArm LeftHand LeftUpLeg LeftLeg LeftFoot LeftToeBase'.split()
    r = Rig.__new__(Rig); r.names, r.pos, r.parent, r.extra = J, {k: V(0, 0, 0) for k in J}, {}, []
    sheet(parts(r), sys.argv[1], (0, .78, 0), 4.6, size=(480, 700))
