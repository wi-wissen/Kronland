"""The smith built from scratch: every measure is read off his concept sheet (metres, x = 0 is his middle, z as in the side view).
   python built_smith.py <workDir> <sheet.png> [debugDir]   -> <workDir>/SmithOwn.near.json + textures painted from the sheet"""
import sys, numpy as np
from sdf import *
from body import *

MAG = hexc('f000d8'); SKIN, BEARD, BROWN, SHIRT, GREY, GLOVE, BOOT, CUFF = [hexc(c) for c in ('e8a07a', '45403f', '6b4430', 'd8c6ac', '66645e', '4e4036', '6e4430', 'a87850')]
SH, EL, WR = V(.215, 1.045, -.110), V(.335, .840, -.115), V(.408, .680, -.075)
AX = (EL - SH) / np.linalg.norm(EL - SH); GX = (WR - EL) / np.linalg.norm(WR - EL)
D, T, N = hand_frame(EL, WR, (-.35, 0, .94)); HS = 1.85
HT = np.array([-.586, 0, .810], F); HD = V(0, -1, 0); TAIL = V(-.262, .612, -.172); LEN = .530                      # hammer: axis, strike direction, end of the handle
def sym(p): return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


def head(p):
    s = sym(p); d = ell(p, (0, 1.325, .000), (.112, .150, .128)); d = smin(d, ell(p, (0, 1.245, .030), (.096, .090, .098)), .04); d = smin(d, ell(s, (.060, 1.275, .070), (.042, .040, .044)), .03)
    d = smax(d, -ell(s, (.048, 1.332, .150), (.034, .024, .030)), .02); d = smin(d, ell(s, (.047, 1.332, .096), (.031, .026, .027)), .004)
    d = smin(d, cone(p, (0, 1.375, .108), (0, 1.300, .140), .017, .028), .020); d = smin(d, ell(p, (0, 1.287, .150), (.036, .032, .036)), .010); d = smin(d, ball(s, (.031, 1.282, .130), .0195), .008)
    d = smin(d, ell(p, (0, 1.236, .100), (.056, .030, .040)), .012); d = smin(d, cone(p, (0, 1.25, -.015), (0, 1.07, -.060), .080, .105), .03)
    R = rot(0, -22, -6).T; e = ell(s, (.123, 1.288, -.040), (.024, .047, .036), R); e = smax(e, -ell(s, (.142, 1.292, -.030), (.014, .030, .021), R), .008); return smin(d, e, .008)
def head_col(p, n):
    c = np.repeat(SKIN[None], len(p), 0); x = np.abs(p[:, 0]); r = np.hypot((x - .046) / 1.15, p[:, 1] - 1.332); f = (p[:, 2] > .05)
    c = mix(c, hexc('d4694c')[None], (.7 * np.exp(-((x / .04) ** 2 + ((p[:, 1] - 1.285) / .026) ** 2)) * f)[:, None]); c = np.where(((r < .0225) & f)[:, None], hexc('f4ece2')[None], c); return np.where(((np.hypot(x - .044, p[:, 1] - 1.333) < .0155) & f)[:, None], hexc('3a2014')[None], c)
def brows(p): s = sym(p); q = s - V(.053, 1.3720, .119); u = q @ V(.88, -.10, -.47); v = q @ V(.10, .99, 0); w = q @ V(.47, .05, .88); return smax(np.abs(w) - .0130 + 2.0 * u * u, np.maximum(np.abs(u) - .034, np.abs(v + 3 * u * u) - .0130 + .08 * u), .009)
def beard(p):
    s = sym(p); d = ell(p, (0, 1.212, .048), (.105, .073, .106)); d = smin(d, tube(s, [(.104, 1.345, -.008), (.105, 1.290, .004), (.098, 1.225, .022)], [.016, .024, .030], .01), .03)
    d = smax(d, -smin(ell(p, (0, 1.250, .150), (.058, .024, .06)), ell(p, (0, 1.330, .10), (.092, .062, .10)), .02), .008); return smax(d, -.022 - p[..., 2], .01) + .0016 * np.sin(np.arctan2(p[..., 0], p[..., 2]) * 34)
def moustache(p): s = sym(p); return smin(tube(s, [(.004, 1.258, .153), (.034, 1.262, .143), (.064, 1.246, .118)], [.013, .0165, .009], .006), cone(s, (.064, 1.246, .118), (.074, 1.222, .104), .009, .008), .01)
def hair(p): return smax(ell(p, (0, 1.285, -.040), (.110, .066, .078)), np.maximum(p[..., 2] + .008, 1.222 - p[..., 1]), .012)


rim = lambda p: p[..., 1] - 1.340 - .50 * p[..., 2]                  # height above the tilted edge
def beanie(p):
    b = ell(p, (0, 1.378, -.004), (.124, .122, .142)); b = smin(b, ell(p, (0, 1.408, -.085), (.103, .070, .072)), .03); b = b + .004 * np.sin((p[..., 1] - p[..., 2] * .5) * 60) * step(-.02, -.09, p[..., 2]); r = rim(p)
    band = smax(b - .0085, np.abs(r - .034) - .036, .012); return smin(smax(b, .012 - r, .01), band - .0012 * np.sin(np.arctan2(p[..., 0], p[..., 2]) * 26), .004)


def torso(p, g=0.): d = ell(p, (0, .935, -.018), (.196 + g, .262 + g, .182 + g)); return smin(d, ell(p, (0, .790, -.002), (.190 + g, .130 + g, .178 + g)), .05)
def shirt(p):
    s = sym(p); d = smin(torso(p), cone(s, (.04, 1.095, -.075), SH, .078, .090), .05); y = (s - SH) @ AX
    sl = cone(s, SH, SH + AX * .20, .090, .090) + .003 * np.sin(y * 70 + 2 * np.arctan2(s[..., 2] + .11, s[..., 0] - .28)); d = smin(d, np.maximum(sl, y - .20), .035)
    d = smin(d, np.minimum(torus(s, SH + AX * .152, .069, .0270, frame(AX), sy=1.1), torus(s, SH + AX * .196, .066, .0250, frame(AX), sy=1.05)), .005); return smax(d, .742 - p[..., 1] - .02 * step(0, -.1, p[..., 2]), .01)
def arm(p): s = sym(p); return smin(cone(s, SH + AX * .1, EL, .078, .078), cone(s, EL, EL + (WR - EL) * .55, .079, .062), .02)


def front(p, g):
    """Leather surface: hugs the belly on top, hangs straight below the belt."""
    t = np.clip((.72 - p[..., 1]) / .36, 0, 1); rx, rz = .186 + .046 * t, .204 - .004 * t; z = p[..., 2] + .020; k = np.sqrt((p[..., 0] / rx) ** 2 + (z / rz) ** 2); return mix(torso(p, .013), (k - 1) * np.minimum(rx, rz), step(.80, .72, p[..., 1])) - g
def apron(p):
    s = front(p, 0); x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = np.interp(y, [.70, .80, .90, 1.0], [.200, .184, .165, .146]).astype(F); edge = np.where(y > .72, np.maximum(x - w, -z), .014 - z)
    e = np.maximum(edge, np.maximum(y - 1.012 + .010 * step(.10, 0, x), .372 - .024 * np.cos(p[..., 0] * 8) - y)); d = smax(np.abs(s) - .0085, e, .006)
    def pocket(px, y0, y1): return smax(np.abs(s - .0100) - .0062, np.maximum(np.maximum(x - px, -z), np.maximum(y - y1, y0 - y)), .004)
    return smin(d, np.minimum(pocket(.095, .790, .925), pocket(.143, .458 , .640)), .002)
def belt(p): return smax(np.abs(front(p, .010)) - .0105, np.abs(p[..., 1] - .730 - .010 * step(.05, -.10, p[..., 2])) - .0290, .006)
def straps(p): s = sym(p); b = smin(torso(p, .012), cone(s, (.04, 1.095, -.075), SH, .090, .102), .05); return smax(np.abs(b) - .0085, np.maximum(np.abs(s[..., 0] - .126 + .10 * np.clip(p[..., 1] - 1., 0, 1)) - .0235, np.maximum(np.maximum(.965 - p[..., 1], p[..., 1] - 1.135), -.06 - p[..., 2])), .005)
def studs(p): return ell(sym(p), (.120, .986, .149), (.0125, .0125, .012))


def scarf(p):
    s = sym(p); L = lambda q: q * V(1, .74, 1); d = tube(L(s), [L(V(*q)) for q in ((0, 1.176, -.165), (.082, 1.172, -.132), (.128, 1.160, -.060), (.118, 1.142, .022), (.066, 1.108, .092), (.010, 1.084, .126))], [.034, .036, .038, .036, .031, .020], .02)
    a = np.arctan2(s[..., 0], p[..., 2] + .03); d = d + .0022 * np.sin(p[..., 1] * 110 + a * 1.6) * step(0, .03, s[..., 0]); b = smin(torso(p, .016), cone(s, (.04, 1.095, -.075), SH, .096, .106), .05)
    tri = smax(np.abs(b) - .010, np.maximum(np.abs(p[..., 0]) * .55 - (p[..., 1] - 1.066), p[..., 1] - 1.17), .008); d = smin(d, np.where(p[..., 2] < -.06, tri, 1), .025)
    d = smin(d, ell(p, (0, 1.082, .136), (.026, .029, .022)), .005); tail = smax(cone(s, (.010, 1.078, .138), (.046, 1.018, .162), .012, .030), np.abs(p[..., 2] - .142 - .38 * (1.078 - p[..., 1])) - .0105, .006); tail = np.maximum(tail, .992 + .5 * np.abs(s[..., 0] - .058) - p[..., 1]); return smin(d, tail, .005)


def trousers(p):
    s = sym(p); d = ell(p, (0, .645, -.015), (.188, .145, .146)); leg = tube(s, [(.098, .620, -.028), (.138, .440, -.050), (.160, .300, -.068)], [.108, .100, .096], .02); y = s[..., 1]
    leg = leg - .006 * np.sin((y - .28) * 62 + 2 * np.sin(np.arctan2(s[..., 0] - .16, s[..., 2] + .06) * 2)) * step(.50, .36, y); d = smin(d, leg, .03); return smax(d, .272 - y, .01)
def cuffs(p): s = sym(p); q = s - V(.164, .247, -.080); r = np.hypot(q[..., 0], q[..., 2]); return smax(np.abs(r - .088 - .05 * q[..., 1] - .003 * np.sin(np.arctan2(q[..., 0], q[..., 2]) * 5)) - .0145, np.abs(q[..., 1] + .02 * q[..., 2]) - .046, .014)
B = dict(ankle=V(.165, .10, -.095), toe=V(.232, .05, .055), top=V(.170, .230, -.090))
def boots(k): return lambda p: boot(sym(p), B['ankle'], B['toe'], B['top'], r=(.057, .056), size=1.24)[k] + (.0022 * np.sin(p[..., 1] * 150) * step(.09, .13, p[..., 1]) if k == 0 else 0)


def gauntlets(p):
    s = sym(p); q = s - EL; y = q @ GX; L = float(np.linalg.norm(WR - EL)); left = hand(s, EL, WR, (38, 58, 50), HS, thumb_in=1.4, fr=(D, T, N)); k = np.where(p[..., 0] > 0, left, fist(p))
    c = cone(s, EL + GX * .045, WR + GX * .01, .094, .054); c = smax(c, .050 - .10 * (s[..., 0] - .37) - y, .008); c = smax(c, -np.maximum(cone(s, EL, EL + GX * .13, .090, .062), y - .11), .006); d = smin(np.maximum(c, y - L - .012), k, .022)
    return d
def fist(p):
    """Right hand closed around the handle: four finger rolls and a thumb across."""
    w = WR * V(-1, 1, 1); g = TAIL + HT * .190; u = p - g; a = u @ HT; r = np.sqrt(np.maximum((u ** 2).sum(-1) - a * a, 0)); n = np.cross(HT, V(0, 1, 0)); n = n if n[0] < 0 else -n
    d = smin(cone(p, w, w * .35 + g * .65 + n * .022, .054, .056), ell(p, g + n * .020 + V(0, .012, 0), np.array([.062, .060, .040]), np.array([HT, V(0, 1, 0), n], F)), .03)
    f = None
    for i in range(4): c = np.sqrt((r - .0330) ** 2 + ((a - .052 + .034 * i) / 1.02) ** 2) - (.0195 - .0010 * abs(i - 1.3)); f = c if f is None else smin(f, c, .003)
    th = tube(p, [w + HT * .030 + V(0, -.02, 0), g + HT * .068 - n * .020 + V(0, .030, 0), g + HT * .040 - n * .048 + V(0, -.004, 0)], [.024, .021, .018], .01); return smin(smin(d, f, .010), th, .008)


def handle(p): q = p - TAIL; a = q @ HT; r = np.sqrt(np.maximum((q ** 2).sum(-1) - a * a, 0)); return smax(r - .0215 - .0015 * np.cos(a * 22), np.abs(a - LEN / 2) - LEN / 2, .006)
def hammerhead(p):
    q = p - (TAIL + HT * (LEN - .095)); a, y, b = q @ HT, np.abs(q[..., 1]), np.abs(q @ np.cross(HT, V(0, 1, 0))); a = np.abs(a); w = .070 - .013 * np.clip((y - .060) / .046, 0, 1); return smax(smax(np.maximum(a, b) - w, (a + b) * .7071 - w * 1.18, .003), y - .105, .008)


def sculpt():
    fl = lambda c, amt=.14: (lambda p, n: shade(np.repeat(c[None], len(p), 0), p, n, amt)); g = lambda n: (lambda p: np.zeros((len(p), 1), F)); W = g(0)
    def P(name, lo, hi, h, f, c, tris, **k): return lambda: Part(name, lo, hi, h, f, c if callable(c) else fl(c), W, tris=tris, game=tris // 6, **k)
    from concurrent.futures import ThreadPoolExecutor
    todo = [P('head', (-.19, 1.06, -.19), (.19, 1.50, .20), .0024, head, head_col, 2600, uv=1.7), P('hair', (-.14, 1.20, -.14), (.14, 1.37, .02), .0030, hair, BEARD, 260), P('brows', (-.12, 1.34, .08), (.12, 1.41, .17), .0020, brows, BEARD, 260, uv=1.2),
            P('beard', (-.15, 1.12, -.04), (.15, 1.38, .18), .0024, beard, BEARD, 1500, uv=1.4), P('moustache', (-.10, 1.20, .08), (.10, 1.29, .18), .0018, moustache, BEARD, 420, uv=1.3), P('beanie', (-.17, 1.24, -.19), (.17, 1.53, .17), .0028, beanie, MAG, 1500),
            P('shirt', (-.42, .70, -.24), (.42, 1.20, .19), .0036, shirt, SHIRT, 2200, detail=weave()), P('forearms', (-.48, .66, -.21), (.48, 1.00, .00), .0036, arm, SKIN, 460), P('scarf', (-.20, .97, -.24), (.20, 1.25, .19), .0028, scarf, MAG, 1500, detail=weave()),
            P('straps', (-.17, .94, -.17), (.17, 1.20, .19), .0026, straps, BROWN, 500), P('studs', (-.14, .965, .12), (.14, 1.005, .17), .0018, studs, hexc('77716c'), 120), P('apron', (-.26, .31, -.02), (.26, 1.04, .23), .0030, apron, BROWN, 2300, detail=grain()),
            P('belt', (-.24, .69, -.25), (.24, .78, .23), .0028, belt, BROWN, 700, detail=grain()), P('trousers', (-.29, .24, -.20), (.29, .80, .16), .0038, trousers, GREY, 1500, detail=weave()), P('cuffs', (-.30, .18, -.21), (.30, .32, .05), .0030, cuffs, CUFF, 900),
            P('boots', (-.35, .0, -.20), (.35, .26, .16), .0034, boots(0), BOOT, 1300, detail=grain()), P('soles', (-.35, -.01, -.20), (.35, .05, .16), .0030, boots(1), hexc('54362a'), 420),
            P('gauntlets', (-.53, .46, -.23), (.53, .86, .10), .0028, gauntlets, GLOVE, 3000, detail=grain(), uv=1.1), P('hammer', (-.62, .57, -.21), (-.22, .66, .30), .0024, handle, hexc('8a5636'), 300), P('hammerhead', (-.64, .49, .06), (-.38, .74, .32), .0030, hammerhead, hexc('4a484c'), 360)]
    with ThreadPoolExecutor(4) as ex: return list(ex.map(lambda t: t(), todo))


if __name__ == '__main__': from adopt import export; export(sculpt(), sys.argv[1], 'SmithOwn', *sys.argv[2:4])
