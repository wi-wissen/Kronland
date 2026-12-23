"""Nelia built from scratch: measures read off her concept sheet (metres on the sheet at 1.60 m, x = 0 is her middle).
   python built_nelia.py <workDir> <sheet.png> [debugDir]   -> <workDir>/NeliaOwn.near.json + textures painted from the sheet"""
import sys, numpy as np
from sdf import *
from body import *
from strands import Strands

MAG = hexc('d010e8'); SKIN, HAIR, VEST, LINEN, PANTS, BOOT, CUFF, BAG = [hexc(c) for c in ('f0b083', 'c98c3c', '64402c', 'e6d6c0', '8c4f28', '69402c', 'aa7440', '7c4426')]
SH, EL, WR = V(.155, 1.035, -.055), V(.290, .840, -.070), V(.392, .728, -.060); AX = (EL - SH) / np.linalg.norm(EL - SH); GX = (WR - EL) / np.linalg.norm(WR - EL); L2 = float(np.linalg.norm(WR - EL))
def sym(p): return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
def shell(p, c, rx, rz):
    """Distance to an upright elliptic tube (first order)."""
    x, z = p[..., 0] - c[0], p[..., 2] - c[1]; k = np.sqrt((x / rx) ** 2 + (z / rz) ** 2) + 1e-6; g = np.sqrt((x / rx ** 2) ** 2 + (z / rz ** 2) ** 2) / k; return (k - 1) / np.maximum(g, 1e-3)


def head(p):
    s = sym(p); d = ell(p, (0, 1.420, -.030), (.135, .130, .135)); d = smin(d, ell(p, (0, 1.345, .014), (.122, .108, .104)), .05); d = smin(d, ell(p, (0, 1.266, .062), (.050, .040, .056)), .05); d = smin(d, ell(s, (.068, 1.312, .062), (.046, .040, .046)), .03)
    d = smax(d, -ell(s, (.058, 1.367, .150), (.040, .030, .036)), .025); d = smin(d, ell(s, (.057, 1.364, .078), (.038, .031, .034)), .006); d = smin(d, cone(p, (0, 1.375, .100), (0, 1.325, .128), .011, .014), .02); d = smin(d, ell(p, (0, 1.318, .138), (.0185, .0155, .021)), .010); d = smin(d, ball(s, (.015, 1.314, .124), .010), .006)
    d = smin(d, ell(p, (0, 1.283, .110), (.034, .014, .020)), .012); d = smin(d, cone(p, (0, 1.29, -.020), (0, 1.09, -.030), .050, .062), .03)
    R = rot(0, -24, -8).T; e = ell(s, (.140, 1.345, -.045), (.020, .046, .034), R); e = smax(e, -ell(s, (.156, 1.349, -.036), (.012, .031, .021), R), .008); return smin(d, e, .008)
def head_col(p, n):
    c = np.repeat(SKIN[None], len(p), 0); x, y = np.abs(p[:, 0]), p[:, 1]; f = p[:, 2] > .05; r = np.hypot((x - .059) / 1.16, y - 1.364)
    c = mix(c, hexc('e8835c')[None], (.5 * np.exp(-(((x - .08) / .03) ** 2 + ((y - 1.318) / .02) ** 2)) * f)[:, None]); c = np.where(((r < .0285) & f)[:, None], hexc('fbf3ec')[None], c); c = np.where(((np.hypot(x - .057, y - 1.364) < .0200) & f)[:, None], hexc('6c2412')[None], c); c = np.where(((np.hypot(x - .057, y - 1.364) < .0115) & f)[:, None], hexc('160806')[None], c)
    c = np.where(((np.abs(r - .0305) < .003) & (y > 1.375) & f)[:, None], hexc('2a120a')[None], c); return np.where(((np.abs(y - 1.276 - 3.2 * x * x) < .0022) & (x < .045) & f)[:, None], hexc('a4483a')[None], c)
def brows(p): q = sym(p) - V(.062, 1.4265, .1015); u = q @ V(.90, 0, -.44); v = q[..., 1]; w = q @ V(.44, 0, .90); return smax(np.abs(w + 2.5 * u * u) - .0065, np.maximum(np.abs(u) - .031, np.abs(v + 4 * u * u - .001) - .0070 + .05 * u), .005)


def strands():
    st = Strands(.005); C = np.array([0, 1.40, -.03]); rng = np.random.RandomState(4)
    for s in (-1, 1):                                             # swept back over the ears into the plait
        for i in range(8):
            t = i / 7; a = [s * (.012 + .004 * t), 1.545 + .042 * np.sin(np.pi * min(1, .25 + t * .75)), .085 - .17 * t]; w = rng.uniform(.026, .033)
            m1 = [s * (.112 - .030 * t), 1.545 + .012 * t, .100 - .215 * t]; m2 = [s * (.160 - .055 * t), 1.450 - .01 * t, .042 - .212 * t]; m3 = [s * (.142 - .060 * t), 1.350 - .01 * t, -.055 - .118 * t]; st.add([a, m1, m2, m3, [s * .028 * (1 - t), 1.262 + .02 * (1 - t), -.158 - .02 * t]], [.016, w, w * 1.1, w, .020], center=C, flat=.6, seg=28)
        # fringe: out of the parting, forward and down beside the face
        for q, r in (([(.004, 1.540, .085), (.040, 1.560, .150), (.092, 1.505, .160), (.130, 1.430, .115), (.142, 1.370, .060)], .026), ([(.004, 1.560, .060), (.060, 1.575, .115), (.124, 1.510, .118), (.155, 1.420, .070), (.158, 1.350, .020)], .027), ([(.010, 1.575, .020), (.080, 1.580, .060), (.142, 1.510, .062), (.163, 1.420, .020), (.150, 1.330, -.030)], .028),
                     ([(.004, 1.530, .098), (.030, 1.530, .152), (.066, 1.490, .160), (.092, 1.445, .140)], .017)): st.add([(s * x, y, z) for x, y, z in q], [r * .5, r, r * 1.05, r * .85, r * .25], center=C, flat=.6, seg=26)
        for q, r in (([(.128, 1.420, .078), (.146, 1.340, .056), (.130, 1.280, .062), (.144, 1.235, .058), (.134, 1.215, .060)], .0095), ([(.140, 1.420, .040), (.172, 1.340, .020), (.158, 1.285, .030), (.170, 1.250, .028)], .008), ([(.150, 1.470, .040), (.180, 1.420, .030), (.196, 1.395, .030)], .008)): st.add([(s * x, y, z) for x, y, z in q], [r, r, r * .8, r * .3], center=C, flat=.8, seg=22)
    return st
CAP = lambda p: smax(smin(ell(p, (0, 1.425, -.045), (.150, .150, .140)), ell(p, (0, 1.330, -.095), (.105, .100, .080)), .05), -ell(p, (0, 1.365, .130), (.116, .148, .150)), .01)
def plait():
    st = Strands(.003); t = np.linspace(0, 1, 60); Y = 1.275 - .325 * t; ZP = np.interp(Y, [.95, 1.0, 1.12, 1.24, 1.275], [-.232, -.234, -.222, -.182, -.160]); A = .027 - .008 * t
    for k in range(3): u = 2 * np.pi * (t * 3.1 + k / 3); st.add(np.stack([A * np.sin(u), Y, ZP + .012 * np.sin(2 * u)], 1)[::3], [.026, .025, .020], up=(0, 0, -1), flat=.8, seg=70)
    return st
def tail(): st = Strands(.004); [st.add([(x * .3, .945, -.232), (x, .895, -.240 + z), (x * .9, .850, -.238 + z), (x * .2 + .008, .800, -.250)], [.012, .020, .015, .003], up=(0, 0, 1), seg=16) for x, z in ((-.019, 0), (.019, 0), (0, -.012), (0, .012))]; return st
def tie(p): return torus(p, (0, .950, -.232), .0165, .0085, sy=1.7)


def torso(p, g=0.):
    d = ell(p, (0, 1.010, .010), (.128 + g, .135 + g, .112 + g)); d = smin(d, ell(p, (0, .870, .002), (.116 + g, .150 + g, .100 + g)), .06); d = smin(d, ell(p, (0, .720, -.004), (.166 + g, .110 + g, .106 + g)), .07); return smin(d, cone(sym(p), (.03, 1.085, -.03), SH, .050 + g, .058 + g), .05)
def hem(p, y1, y0, wide, slit):
    """Flared skirt of vest or shirt, open in the middle of the front."""
    t = np.clip((.80 - p[..., 1]) / .16, 0, 1); a = np.arctan2(p[..., 0], p[..., 2]); f = shell(p, (0, .008), .140 + wide * t, .118 + (wide * .55) * t) - .003 * np.cos(a * 9) * t; e = np.maximum(p[..., 1] - y1, y0 + .28 * np.clip(.10 - np.abs(p[..., 0]), 0, .1) * -.6 - p[..., 1]); return smax(np.abs(f) - .0075, np.maximum(e, np.where(p[..., 2] > 0, slit * t + .001 - np.abs(p[..., 0]), -1)), .005)
def blouse(p):
    s = sym(p); d = smax(torso(p, .002), .735 - p[..., 1], .01); y = (s - SH) @ AX; sl = cone(s, SH, EL, .064, .062) + .0028 * np.sin(y * 85 + 2 * s[..., 2] * 30); d = smin(d, np.maximum(sl, y - .15), .03); d = smin(d, np.minimum(torus(s, SH + AX * .118, .052, .0215, frame(AX), sy=1.25), torus(s, SH + AX * .152, .050, .0190, frame(AX), sy=1.15)), .004)
    return smin(smax(d, -cone(p, (0, 1.17, .10), (0, 1.02, .165), .050, .020), .012), hem(p, .80, .636, .058, .045), .006)
def vest(p):
    x = np.abs(p[..., 0]); gap = np.where(p[..., 2] > .02, .012 + .032 * step(.80, 1.04, p[..., 1]) - x, -1); arm = .066 - np.sqrt(((sym(p) - V(.175, 1.055, -.04)) ** 2).sum(-1)); d = smax(torso(p, .0125), np.maximum(np.maximum(p[..., 1] - 1.105, .79 - p[..., 1]), np.maximum(gap, arm)), .006); return smin(d, hem(p, .82, .706, .046, .040), .006)
def laces():
    st = Strands(.001); ys = np.linspace(.885, 1.055, 5)
    for a, b in zip(ys[:-1], ys[1:]):
        for s in (-1, 1): w = lambda y: .016 + .030 * float(step(.80, 1.04, np.array(y))); st.add([(s * w(a), a, .128), (0, (a + b) / 2, .136 + .003 * s), (-s * w(b), b, .130)], [.0048] * 3, up=(0, 0, 1), flat=.8, seg=8)
    return st
def belt(p): f = shell(p, (0, .006), .148, .130); return smax(np.abs(f) - .0085, np.abs(p[..., 1] - .823) - .031, .005)
def buckle(p): q = p - V(-.001, .820, .146); r = np.maximum(np.abs(q[..., 0]) / .043, np.abs(q[..., 1]) / .043); return smax(np.abs(r - .84) * .043 - .0080, np.abs(q[..., 2]) - .0085, .004)
def pouch(p):
    R = rot(0, -38, 6).T; c = (-.146, .788, .086); d = box(p, c, (.056, .074, .034), .016, R); q = loc(p, c, R); return smin(d, smax(box(p, c, (.060, .080, .041), .016, R), np.maximum(.004 - q[..., 1] + .5 * np.abs(q[..., 0]) - .02, -q[..., 2] - .02), .004), .002)
def trousers(p):
    s = sym(p); d = ell(p, (0, .665, -.006), (.176, .120, .108)); leg = tube(s, [(.098, .640, -.010), (.138, .460, -.020), (.158, .325, -.045)], [.098, .085, .080], .02); leg = leg - .005 * np.sin((s[..., 1] - .30) * 80 + 2 * np.sin(np.arctan2(s[..., 0] - .15, s[..., 2] + .03) * 2)) * step(.48, .36, s[..., 1]); return smax(smin(d, leg, .03), .300 - s[..., 1], .01)
def cuffs(p):
    s = sym(p); q = s - V(.176, .290, -.056); a = np.arctan2(q[..., 0], q[..., 2]); r = np.hypot(q[..., 0], q[..., 2]); n = np.abs(np.arctan2(np.sin(a + .1), np.cos(a + .1))) * .09; return smax(np.abs(r - .085 + .14 * q[..., 1] - .003 * np.sin(a * 5)) - .0110, np.maximum(q[..., 1] - .060, -.058 + .035 * step(.03, 0, n) - q[..., 1]), .008)
B = dict(ankle=V(.190, .10, -.078), toe=V(.246, .05, .062), top=V(.190, .260, -.066))
def boots(k): return lambda p: boot(sym(p), B['ankle'], B['toe'], B['top'], r=(.048, .054), size=1.18)[k] + (.0022 * np.sin(p[..., 1] * 140) * step(.09, .13, p[..., 1]) if k == 0 else 0)
def bracers(p):
    s = sym(p); y = (s - EL) @ GX; d = smax(cone(s, EL, WR, .054, .044), np.maximum(.024 - y, y - L2 * .93), .006); b = lambda t, r: smax(cone(s, EL, WR, r + .008, r - .003), np.abs(y - t) - .0105, .005); return smin(d, np.minimum(b(.036, .054), np.minimum(b(.100, .054), b(.130, .053))), .002)
def arms(p): return cone(sym(p), SH + AX * .1, WR, .050, .034)
def hands(p): return hand(sym(p), EL, WR, (10, 16, 14), 1.24, thumb_in=.8)


def cape(p):
    y = p[..., 1]; zb = np.interp(y, [.18, .50, .80, 1.05, 1.12], [-.340, -.285, -.215, -.170, -.140]).astype(F); ze = np.interp(y, [.18, .50, .80, 1.0, 1.12], [-.160, -.150, -.125, -.050, -.02]).astype(F); w = np.interp(y, [.18, .25, .55, .85, 1.05, 1.13], [.372, .360, .300, .268, .215, .150]).astype(F)
    t = np.clip((1.05 - y) / .8, 0, 1); a = np.arctan2(p[..., 0] / w, (ze - p[..., 2]) / (ze - zb)); f = shell(p, (0, ze), w, ze - zb) - (.004 + .012 * t) * np.cos(a * 9); low = .222 + .012 * np.cos(p[..., 0] * 12) - .035 * step(.30, .37, np.abs(p[..., 0])); return smax(np.abs(f) - .0080, np.maximum(np.maximum(low - y, y - 1.12), p[..., 2] - ze), .006) * .8
def mantle(p):
    s = sym(p); x = s[..., 0]; b = smin(cone(s, (.02, 1.125, -.035), (.200, 1.045, -.060), .098, .092), cone(s, (.200, 1.045, -.060), (.245, .985, -.060), .092, .085), .02); front = np.where(p[..., 2] > -.09, 1.105 - .47 * np.clip(x - .045, 0, 1) - p[..., 1], .98 - p[..., 1]); neck = .046 + .55 * np.clip(p[..., 1] - 1.12, 0, .1) - x; d = smax(np.abs(b) - .0085, np.maximum(front, np.where(p[..., 2] > .0, neck, -1)), .006); d = smax(d, p[..., 1] - 1.19, .01)
    L = lambda q: q * V(1, .8, 1); h = tube(L(s), [L(V(*q)) for q in ((.052, 1.112, .096), (.098, 1.152, .078), (.150, 1.168, .005), (.142, 1.155, -.090), (.070, 1.125, -.160), (0, 1.105, -.178))], [.016, .034, .044, .048, .045, .044], .02); h = h + .0035 * np.sin(p[..., 1] * 90 + 8 * p[..., 2]); bag = ell(p, (0, 1.100, -.158), (.150, .080, .050)); return smin(d, smin(h, bag, .03), .012)
def clasp(p): s = sym(p); return smin(ell(s, (.050, 1.113, .119), (.0185, .0170, .010)), box(p, (0, 1.112, .118), (.045, .0062, .0055), .004), .002)


def sculpt():
    W = lambda p: np.zeros((len(p), 1), F); fl = lambda c, amt=.14: (lambda p, n: shade(np.repeat(c[None], len(p), 0), p, n, amt)); st, pl, tl, la = strands(), plait(), tail(), laces()
    hc = lambda s: (lambda p, n: np.clip(HAIR[None] * (1 + .16 * np.sin(s.eval(p)[3] * 7 + s.eval(p)[2] * 2))[:, None], 0, 1)); hd = lambda s: (lambda p: .0010 * np.sin(s.eval(p)[3] * 9))
    def P(name, lo, hi, h, f, c, tris, **k): return lambda: Part(name, lo, hi, h, f, c if callable(c) else fl(c), W, tris=tris, game=tris // 6, **k)
    todo = [P('head', (-.18, 1.10, -.18), (.18, 1.57, .18), .0024, head, head_col, 3000, uv=1.8), P('brows', (-.11, 1.405, .06), (.11, 1.45, .13), .0014, brows, hexc('5e2f1a'), 200, uv=1.2),
            P('hair', (-.22, 1.19, -.24), (.22, 1.62, .20), .0028, lambda p: smin(st(p), CAP(p), .008), hc(st), 3600, detail=hd(st), uv=1.1), P('braid', (-.07, .93, -.28), (.07, 1.31, -.12), .0022, pl, hc(pl), 1300, detail=hd(pl)), P('braidtail', (-.05, .78, -.28), (.05, .96, -.19), .0020, tl, hc(tl), 300), P('braidtie', (-.04, .925, -.27), (.04, .975, -.20), .0018, tie, hexc('7c1e30'), 120),
            P('blouse', (-.36, .60, -.17), (.36, 1.15, .20), .0034, blouse, LINEN, 2600, detail=weave()), P('bodice', (-.23, .68, -.16), (.23, 1.13, .18), .0030, vest, VEST, 1700, detail=grain()), P('laces', (-.06, .87, .10), (.06, 1.075, .15), .0016, la, hexc('8c5630'), 380, uv=.7), P('belt', (-.17, .78, -.15), (.17, .87, .16), .0026, belt, BAG, 500), P('buckle', (-.05, .77, .125), (.05, .87, .165), .0016, buckle, hexc('9a7a64'), 220), P('pouch', (-.24, .68, -.01), (-.06, .90, .17), .0024, pouch, BAG, 500),
            P('trousers', (-.27, .27, -.15), (.27, .80, .13), .0036, trousers, PANTS, 1400), P('cuffs', (-.29, .215, -.18), (.29, .37, .07), .0028, cuffs, CUFF, 900), P('boots', (-.35, .0, -.18), (.35, .29, .16), .0032, boots(0), BOOT, 1300), P('soles', (-.35, -.01, -.18), (.35, .05, .16), .0030, boots(1), hexc('4c2e22'), 400),
            P('forearms', (-.43, .68, -.14), (.43, .99, .01), .0030, arms, SKIN, 420), P('bracers', (-.46, .68, -.15), (.46, .87, .02), .0026, bracers, VEST, 900), P('hands', (-.55, .54, -.16), (.55, .78, .06), .0024, hands, SKIN, 1500, uv=1.1),
            P('cape', (-.40, .16, -.37), (.40, 1.14, .01), .0040, cape, MAG, 2200, detail=weave()), P('mantle', (-.36, .93, -.24), (.36, 1.24, .15), .0032, mantle, MAG, 2200, detail=weave()), P('clasp', (-.08, 1.08, .10), (.08, 1.14, .14), .0016, clasp, hexc('b98a3c'), 260)]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex: return list(ex.map(lambda t: t(), todo))


if __name__ == '__main__': from adopt import export; export(sculpt(), sys.argv[1], 'NeliaOwn', *sys.argv[2:4])
