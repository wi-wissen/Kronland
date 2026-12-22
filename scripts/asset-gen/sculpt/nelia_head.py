"""Nelia: head, eyes, brows, hair, braid."""
import numpy as np
from sdf import *
from strands import Strands
from face import Eyes

SKIN, BLUSH, LIP = hexc('fbc49c'), hexc('e07f62'), hexc('c9685a')
HAIR, HAIRD, HAIRL = hexc('e0a349'), hexc('a86c28'), hexc('f7cf7c')
BROW = hexc('8a5424')
EYES = Eyes(.0545, 1.338, .083, .049, (.0365, .0300))
MY, MZ = 1.2375, .135                       # mouth


def mouthy(x): return MY + 5.2 * x * x - 60 * np.abs(x) ** 3   # gentle smile


def head_sdf(p):
    ax = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    d = ell(p, (0, 1.372, -.012), (.134, .142, .142))
    d = smin(d, ell(p, (0, 1.29, .030), (.118, .098, .102)), .05)
    d = smin(d, ell(p, (0, 1.214, .078), (.045, .034, .044)), .05)              # chin
    d = smin(d, ball(ax, (.066, 1.276, .076), .047), .04)                       # cheeks
    d = smin(d, ell(p, (0, 1.243, .104), (.046, .032, .026)), .035)             # muzzle
    d = smax(d, -ell(ax, (.057, 1.338, .152), (.046, .038, .034)), .035)        # eye sockets
    d = smin(d, ell(ax, (.05, 1.384, .100), (.045, .016, .024)), .03)           # brow ridge
    d = smin(d, cone(p, (0, 1.345, .116), (0, 1.300, .150), .011, .0165), .020) # nose
    d = smin(d, ball(p, (0, 1.2985, .1505), .0158), .010)
    d = smin(d, ball(ax, (.0135, 1.2935, .139), .0092), .010)                   # nostril wings
    d = smax(d, -ell(ax, (.0085, 1.2845, .1495), (.0045, .0035, .006)), .004)
    d = EYES.lids(d, p)
    # mouth: lips and a real slit, so the jaw can open
    x = p[..., 0]; my = mouthy(x); lz = MZ - 7 * x * x
    w = np.clip(1 - (x / .036) ** 2, 0, 1)
    up = np.sqrt((p[..., 1] - my - .0045) ** 2 + ((p[..., 2] - lz + .006) * .8) ** 2) - .0082 * np.sqrt(w) - .001 * step(.012, 0, np.abs(np.abs(x) - .008))
    lo = np.sqrt((p[..., 1] - my + .0062) ** 2 + ((p[..., 2] - lz + .008) * .8) ** 2) - .0094 * np.sqrt(w)
    lips = np.where(np.abs(x) < .036, np.minimum(up, lo), 1.)
    d = smin(d, lips, .008)
    slit = np.maximum(np.abs(p[..., 1] - my) - .0009 - .012 * step(MZ - .012, MZ - .03, p[..., 2]), np.abs(x) - .034)
    slit = np.maximum(slit, MZ - .055 - p[..., 2])
    d = smax(d, -slit, .0025)
    d = smax(d, -ball(ax, (.0385, MY + .0045, MZ - .004), .004), .008)          # corners
    # ears
    R = rot(0, -22, -8).T
    e = ell(ax, (.139, 1.315, -.004), (.016, .036, .026), R)
    e = smax(e, -ell(ax, (.151, 1.318, .004), (.010, .024, .016), R), .010)
    d = smin(d, e, .012)
    # neck
    return smin(d, cone(p, (0, 1.24, -.012), (0, 1.08, -.004), .044, .054), .03)


def head_col(p, n):
    c = np.repeat(SKIN[None], len(p), 0); ax = np.abs(p[:, 0]); y, z = p[:, 1], p[:, 2]
    def tint(col, a): nonlocal c; c = mix(c, col, np.clip(a, 0, 1)[:, None])
    tint(BLUSH, .50 * np.exp(-(((ax - .078) / .034) ** 2 + ((y - 1.282) / .026) ** 2)) * (z > 0))
    tint(BLUSH, .50 * np.exp(-((ax / .02) ** 2 + ((y - 1.299) / .016) ** 2)) * step(.12, .15, z))
    tint(BLUSH, .55 * step(.125, .15, ax) * step(.06, .02, z))
    tint(hexc('c98560'), .55 * step(1.235, 1.19, y) * step(.11, .05, z))        # below the chin
    # freckles
    rng = np.random.RandomState(4)
    for _ in range(34):
        fx, fy = rng.uniform(.012, .098), rng.uniform(1.283, 1.312); s = rng.choice([-1, 1]); r = rng.uniform(.0012, .0021)
        tint(hexc('b8714a'), .55 * step(r * 1.4, r * .5, np.hypot(p[:, 0] - s * fx, y - fy)) * (z > .05))
    x = p[:, 0]; my = mouthy(x); w = np.sqrt(np.clip(1 - (x / .036) ** 2, 0, 1))
    tint(LIP, .75 * step(.0125, .008, np.abs(y - my + .001) / np.maximum(w, .05)) * (np.abs(x) < .037) * step(.105, .118, z))
    c = EYES.paint_lids(c, p)
    deep = MZ - 7 * x * x - z
    tint(hexc('5a1f1c'), step(.010, .016, deep) * (np.abs(x) < .035) * (np.abs(y - my) < .016) * (n[:, 1] * np.sign(y - my) < .3))
    return c


def brows():
    st = Strands(.004)
    for s in (-1, 1):
        st.add([(s * .023, 1.4040, .1335), (s * .046, 1.4085, .1280), (s * .072, 1.4025, .110), (s * .091, 1.387, .086)], [.0050, .0062, .0050, .0018], up=(0, .2, 1), flat=.55, seg=10)
    return st


def hair():
    """Side parting, big swept clumps to the nape, loose wisps around the face."""
    st = Strands(.0045); C = np.array([0, 1.365, -.012]); rng = np.random.RandomState(11)
    def on(az, el, r):  # point on the skull: az 0 = front, el 90 = top
        a, e = np.radians([az, el]); return C + np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]) * r * np.array([.97, 1.0, 1.02])
    part = lambda t: on(-14 + 10 * t, 58 + 62 * t, .152) + np.array([0, .016 * np.sin(np.pi * min(1, t + .1)), 0])      # from the hairline over the crown
    nape = np.array([0, 1.235, -.135])
    for side in (-1, 1):
        n = 9
        for i in range(n):
            t = i / (n - 1); a = part(t * .95)
            az = side * (62 + 62 * t); low = 26 - 34 * t
            m1 = on(side * (26 + 70 * t) - 8 * (1 - t), 54 - 6 * t, .166 + .006 * (1 - t)); m2 = on(az, low, .160)
            e = nape + np.array([side * .035 * (1 - t), .055 * (1 - t) + .01, .012 * (1 - t)])
            m3 = on(side * (118 + 40 * t), low * .4 - 12, .154)
            w = rng.uniform(.026, .032)
            st.add([a, m1, m2, m3, e], [.014, w, w * 1.05, w * .95, .018], center=C, flat=.62, seg=30)
        for t in (0., .33, .66):   # back of the head
            a = on(side * 40, 88 - 4 * t, .163)
            st.add([a, on(side * (128 + 48 * t), 58, .164), on(side * (140 + 36 * t), 24, .163), on(side * (150 + 26 * t), -8, .156), nape + np.array([side * .018 * (1 - t), .01, 0])],
                   [.016, .032, .036, .030, .018], center=C, flat=.62, seg=26)
    st.add([on(180, 84, .163), on(180, 56, .167), on(180, 24, .166), on(180, -8, .158), nape], [.016, .030, .032, .026, .018], center=C, flat=.62, seg=26)
    # volume over the forehead
    for s, pts in ((1, [(-.028, 1.496, .088), (.018, 1.524, .110), (.068, 1.480, .124), (.108, 1.408, .096), (.128, 1.338, .052), (.138, 1.268, .030)]),
                   (1, [(-.026, 1.498, .070), (.036, 1.546, .080), (.100, 1.498, .086), (.134, 1.408, .060), (.146, 1.330, .020)]),
                   (-1, [(-.030, 1.496, .088), (-.056, 1.500, .110), (-.092, 1.452, .112), (-.118, 1.384, .084), (-.132, 1.312, .046), (-.136, 1.250, .034)]),
                   (-1, [(-.030, 1.500, .066), (-.078, 1.530, .076), (-.124, 1.456, .072), (-.144, 1.362, .036), (-.146, 1.300, .006)])):
        st.add(pts, [.012, .024, .026, .022, .014, .003], center=C, flat=.6, seg=30)
    # wisps
    for pts, r in (([(-.020, 1.500, .092), (.004, 1.496, .128), (.030, 1.452, .144), (.040, 1.414, .143)], .0095),
                   ([(.118, 1.392, .082), (.142, 1.320, .058), (.128, 1.250, .066), (.136, 1.204, .060), (.124, 1.170, .066)], .0085),
                   ([(-.116, 1.392, .084), (-.140, 1.320, .058), (-.126, 1.246, .066), (-.136, 1.196, .056)], .0085),
                   ([(-.034, 1.498, .094), (-.052, 1.486, .126), (-.078, 1.444, .126), (-.088, 1.412, .120)], .008),
                   ([(.128, 1.300, -.040), (.142, 1.240, -.030), (.126, 1.190, -.018), (.132, 1.160, -.010)], .008),
                   ([(-.128, 1.300, -.040), (-.140, 1.236, -.030), (-.122, 1.186, -.018)], .008)):
        st.add(pts, [r * .8, r, r * .8, .0012], center=C, flat=.6, seg=22)
    for (x, y, z), (dx, dy, dz) in (((.02, 1.522, .02), (.05, .035, .02)), ((-.04, 1.52, .0), (-.05, .030, -.01))):
        a = np.array([x, y, z]); st.add([a, a + np.array([dx, dy, dz]) * .6, a + np.array([dx * 1.5, dy * .7, dz * 1.4])], [.006, .005, .001], center=C, flat=.6, seg=8)
    return st, C


def braid():
    st = Strands(.002); path = bez([(0, 1.262, -.128), (0, 1.215, -.168), (0, 1.13, -.186), (0, 1.03, -.196), (0, .93, -.198)], 60)
    n = 60; k = 4.2 * np.pi
    for j in range(3):
        ph = j * 2 * np.pi / 3; pts = []
        for i in range(n):
            t = i / (n - 1); r = .0245 * (1 - .35 * t) * step(-.05, .12, t)
            pts.append(path[i] + np.array([np.sin(k * t + ph) * r * 1.05, 0, np.sin(2 * (k * t + ph)) * r * .55]))
        st.add(pts, [.016, .0235, .0225, .020, .017, .014], up=(0, 0, 1), flat=.85, seg=60)
    tail = Strands(.004); rng = np.random.RandomState(2)
    for i in range(9):
        a = i * 2.4; o = np.array([np.sin(a), 0, np.cos(a)]) * .010
        b = path[-1] + np.array([0, .004, 0])
        tail.add([b + o * .6, b + o * 1.9 + (0, -.030, 0), b + o * 1.5 + (0, -.062, 0), b + o * .5 + (rng.uniform(-.006, .006), -.098, 0)], [.007, .011, .009, .001], center=b - np.array([0, .04, 0]), flat=.8, seg=8)
    return st, tail, path


def hair_color(st, light=(0, .75, .25)):
    def f(p, n):
        d, t, i, w = st.eval(p)
        g = np.sin(w * 9 + i * 1.7) * .5 + np.sin(w * 21 + i) * .25
        l = np.clip(.42 + .26 * g + .35 * n[:, 1] + .12 * np.sin(i * 2.3), 0, 1)
        c = mix(HAIRD[None], HAIR[None], step(0, .45, l)[:, None]); c = mix(c, HAIRL[None], (step(.55, 1.05, l) * .8)[:, None])
        edge = step(.72, 1.0, np.abs(w)) * .35
        return c * (1 - edge)[:, None]
    return f


def hair_detail(st):
    def f(p):
        d, t, i, w = st.eval(p); return .0007 * np.sin(w * 9 + i * 1.7) + .0003 * np.sin(w * 21 + i)
    return f


def parts(W):
    H = W('Head'); st, C = hair(); br, tail, path = braid(); bw = brows()
    cap = lambda p: smax(ell(p, (0, 1.372, -.016), (.142, .150, .150)), -(-(p[..., 2] - .035) * 1.0 + (p[..., 1] - 1.405) * .8), .02)
    capc = lambda p: np.maximum(cap(p), -(p[..., 1] - 1.235))
    hc = hair_color(st)
    return [
        Part('head', (-.18, 1.09, -.17), (.18, 1.53, .185), .0021, head_sdf, head_col, W('face'), tris=3600, game=560, uv=1.9),
        Part('eyes', (-.115, 1.28, .02), (.115, 1.395, .14), .0018, EYES.ball, EYES.paint, W('eyes'), tris=260, game=60, uv=2.2, gloss=.8),
        Part('brows', (-.11, 1.365, .06), (.11, 1.425, .15), .0014, bw, lambda p, n: BROW[None] * (1 + .12 * np.sin(p[:, 0] * 900 + p[:, 1] * 500))[:, None], W('brows'), tris=150, game=32, uv=1.2),
        Part('hair', (-.20, 1.12, -.21), (.20, 1.60, .18), .0024, lambda p: smin(st(p), capc(p), .006), hc, H, tris=3000, game=420, detail=hair_detail(st), uv=1.1),
        Part('braid', (-.06, .915, -.25), (.06, 1.29, -.09), .0020, br, hair_color(br), W('braid'), tris=900, game=130, detail=hair_detail(br)),
        Part('braidtail', (-.05, .81, -.24), (.05, .95, -.15), .0018, tail, hair_color(tail), W('braid'), tris=260, game=40, detail=hair_detail(tail)),
        Part('braidtie', (-.04, .905, -.24), (.04, .955, -.16), .0016, lambda p: torus(p, (0, .931, -.198), .0135, .0075, sy=1.5), lambda p, n: np.repeat(hexc('7a3b1e')[None], len(p), 0), W('braid'), tris=90, game=24),
    ]


if __name__ == '__main__':
    import sys, time; from preview import sheet
    t = time.time(); ps = parts(lambda n: None); print('sdf', time.time() - t)
    sheet(ps, sys.argv[1], (0, 1.33, 0), 1.35); print(time.time() - t)
