"""Ambient animals (src/render/wildlife*.js): deer, hare, bird, duck, butterfly – sculpted as distance fields, reduced, unwrapped
and painted into one shared atlas. Writes public/models/nature/wildlife.glb (docs/MODELLE.md, "Wildtiere").

  <python with numpy scipy scikit-image xatlas fast_simplification pillow> scripts/asset-gen/sculpt/animals.py [out.glb]

Units are tiles, Y up, animals look to +Z, x > 0 is their left. Every mesh carries JOINTS_0/WEIGHTS_0 and in `extras` the
rest joints `bones` [name, parent, x, y, z], the soles `feet` and `skins` (offset of each coat in the atlas); there is no glTF skin, the poses are calculated in wildlifePose.js.
"""
import io, json, struct, sys, os
import numpy as np, xatlas, fast_simplification
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes
sys.path.insert(0, os.path.dirname(__file__))
from sdf import F, V, smin, smax, mix, step, hexc, rot, ell, ball, seg, cone, tube, noise

ATLAS = (1024, 512)
N = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
lin = lambda c: c


def polygonise(f, lo, hi, h):
    ax = [np.arange(a, b + h, h, F) for a, b in zip(lo, hi)]
    p = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(F)
    v, t, _, _ = marching_cubes(f(p), 0, spacing=(h, h, h))
    return (v + np.array(lo, F)).astype(F), t[:, ::-1].astype(np.int32)


def grad(f, p, e=2e-3):
    d = np.eye(3, dtype=F) * e
    return N(np.stack([f(p + d[i]) - f(p - d[i]) for i in range(3)], -1))


class Piece:
    """One closed or open part. f: distance field (normals, painting), colour(p, n, variant) → rgb, bones: names it may follow."""
    def __init__(s, v, t, colour, f=None, bones=None, dens=1., nor=None, ao=True, two=False):
        s.v, s.t, s.colour, s.f, s.bones, s.dens, s.ao = np.asarray(v, F), np.asarray(t, np.int32), colour, f, bones, dens, ao
        s.n = nor if nor is not None else grad(f, s.v) if f else None
        if s.n is None:
            fn = np.cross(s.v[s.t[:, 1]] - s.v[s.t[:, 0]], s.v[s.t[:, 2]] - s.v[s.t[:, 0]]); s.n = np.zeros_like(s.v)
            for k in range(3): np.add.at(s.n, s.t[:, k], fn)
            s.n = N(s.n)


def reduce(v, t, n, f=None):
    v2, t2 = fast_simplification.simplify(v, t.astype(np.int64), target_count=int(n), agg=5)
    v2 = v2.astype(F)
    if f:  # back onto the surface: the reduction eats into thin legs
        for _ in range(2): v2 = v2 - (grad(f, v2) * f(v2)[..., None] * F(.8)).astype(F)
    return v2, t2.astype(np.int32)


def tubes(paths, sides=4):
    """Low-poly tubes with a tip: [(points, radii), …]"""
    P, T = [], []
    for pts, rad in paths:
        pts = np.asarray(pts, float); o = len(P)
        for i, (c, r) in enumerate(zip(pts, rad)):
            d = N(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = N(np.cross(d, [0.21, .1, 1.])); w = np.cross(d, u)
            for k in range(sides): a = 2 * np.pi * k / sides + .6; P.append(c + r * (np.cos(a) * u + np.sin(a) * w))
        for i in range(len(pts) - 1):
            for k in range(sides):
                a, b = o + i * sides + k, o + i * sides + (k + 1) % sides
                T += [(a, b, b + sides), (a, b + sides, a + sides)]
    return np.array(P, F), np.array(T)


def dome(c, r, axis, colour, dens, flat=.55, sides=7):
    """Eye: a shallow dome sitting on the head."""
    a = N(np.asarray(axis, float)); u = N(np.cross(a, [0, 1, .01])); w = np.cross(u, a); c = np.asarray(c, float)
    ring = lambda q, h: [c + r * (q * (np.cos(x) * u + np.sin(x) * w) + h * a) for x in 2 * np.pi * np.arange(sides) / sides]
    P = np.array(ring(1, -.35) + ring(.72, flat * .75) + [c + r * flat * a], F); n = sides; T = []
    for k in range(n): j = (k + 1) % n; T += [(k, j, n + j), (k, n + j, n + k), (n + k, n + j, 2 * n)]
    t = np.array(T); fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
    if (fn @ a).sum() < 0: t = t[:, ::-1]
    return Piece(P, t, lambda p, nn, var: colour((p - c.astype(F)) / r, u, w), None, None, dens, ao=False)


def eye(ring='e9d2ac', gleam=(-.32, .38)):
    """Dark, large, with a gleam: reads friendly from afar."""
    def col(q, u, w):
        x, y = q @ u.astype(F), q @ w.astype(F); d = np.hypot(x, y)
        c = mix(hexc('1b0f0a')[None], hexc('4a2814')[None], step(.1, -.6, y)[:, None] * .8)
        c = mix(c, np.ones(3, F)[None] * .97, step(.27, .17, np.hypot(np.abs(x) - 0.05 + gleam[0] * 0, y - gleam[1]))[:, None])
        return mix(c, hexc(ring)[None], step(.86, .97, d)[:, None])
    return col


class Kind:
    def __init__(s, name, bones, rad, pieces, size, tau=.018):
        s.name, s.bones, s.rad, s.pieces, s.size, s.tau = name, bones, rad, pieces, size, tau
        s.idx = {b[0]: i for i, b in enumerate(bones)}

    def weights(s, p, only):
        """Softmax over the distance to the bones (capsules in s.rad: name → [(a, b, radius)])."""
        names = only or [n for n in s.rad if not n.startswith('!')]
        if len(names) == 1:
            j = np.zeros((len(p), 4), np.uint8); j[:, 0] = s.idx[names[0]]; w = np.zeros((len(p), 4)); w[:, 0] = 1; return j, w
        D = np.stack([np.min([seg(p, a, b)[0] - r for a, b, r in s.rad[n]], 0) for n in names], 1)
        W = np.exp(-(D - D.min(1, keepdims=True)) / s.tau); o = np.argsort(-W, 1)[:, :4]
        w = np.take_along_axis(W, o, 1); w[w < .04] = 0; w /= w.sum(1, keepdims=True)
        j = np.array([s.idx[n] for n in names], np.uint8)[o]
        if j.shape[1] < 4: k = 4 - j.shape[1]; j = np.pad(j, ((0, 0), (0, k))); w = np.pad(w, ((0, 0), (0, k)))
        j[w == 0] = 0
        return j, w

    def build(s, variants, spots, size):
        """Unwrap all pieces together, paint each variant into its square of the atlas."""
        at = xatlas.Atlas()
        for q in s.pieces: at.add_mesh(q.v * F(q.dens), q.t.astype(np.uint32), q.n)
        co = xatlas.ChartOptions(); co.max_iterations = 4; co.normal_deviation_weight = 1.; co.max_cost = 4.
        po = xatlas.PackOptions(); po.resolution = size - 4; po.padding = 3; po.bilinear = True
        lo, hi = 20., 4000.
        for _ in range(14):  # largest scale that still fits the square
            po.texels_per_unit = (lo + hi) / 2; at.generate(co, po)
            if at.atlas_count == 1 and max(at.width, at.height) <= size - 4: lo = po.texels_per_unit
            else: hi = po.texels_per_unit
        po.texels_per_unit = lo; at.generate(co, po)
        P, NN, U, J, W, T = [], [], [], [], [], []; base = 0; imgs = [np.zeros((size, size, 3), F) for _ in variants]; hit = np.zeros((size, size), bool)
        for i, q in enumerate(s.pieces):
            vm, t, uv = at[i]; uv = uv * [at.width, at.height] + 2; t = t.astype(np.int64)
            v, n = q.v[vm], q.n[vm]; j, w = s.weights(v, q.bones)
            # texels: position and normal by barycentric coordinates
            for a, b, c in t:
                A, B, C = uv[a], uv[b], uv[c]; x0, y0 = np.floor(np.minimum(np.minimum(A, B), C) - 1).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(A, B), C) + 1).astype(int)
                X, Y = np.meshgrid(np.arange(max(x0, 0), min(x1, size)), np.arange(max(y0, 0), min(y1, size))); den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
                if abs(den) < 1e-9: continue
                l0 = ((B[1] - C[1]) * (X + .5 - C[0]) + (C[0] - B[0]) * (Y + .5 - C[1])) / den; l1 = ((C[1] - A[1]) * (X + .5 - C[0]) + (A[0] - C[0]) * (Y + .5 - C[1])) / den; l2 = 1 - l0 - l1
                m = (l0 > -.12) & (l1 > -.12) & (l2 > -.12)
                if not m.any(): continue
                L = np.clip(np.stack([l0[m], l1[m], l2[m]], 1), 0, 1); L /= L.sum(1, keepdims=True); L = L.astype(F)
                p = L @ v[[a, b, c]]; nn = N(L @ n[[a, b, c]]); occ = 1.
                if q.f and q.ao:
                    p = p - (nn * q.f(p)[:, None])
                    occ = 1 - np.clip(sum(max(0, 1) * np.maximum(h - s.solid(p + nn * F(h)), 0) * k for h, k in ((.02, 9.), (.05, 3.6), (.1, 1.4))), 0, .55)
                for img, var in zip(imgs, variants):
                    c3 = np.broadcast_to(q.colour(p, nn, var), p.shape)
                    if q.ao: c3 = c3 * (occ if np.isscalar(occ) else occ[:, None]) * (.86 + .14 * np.clip(nn[:, 1:2] * .8 + .55, 0, 1.2))
                    img[Y[m], X[m]] = c3
                hit[Y[m], X[m]] = True
            P.append(v); NN.append(n); U.append(uv); J.append(j); W.append(w); T.append(t + base); base += len(v)
        near = distance_transform_edt(~hit, return_indices=True)[1]
        for img, (x, y) in zip(imgs, spots): IMG[y:y + size, x:x + size] = img[near[0], near[1]]
        s.mesh = dict(pos=np.concatenate(P), nor=np.concatenate(NN), uv=(np.concatenate(U) + spots[0]) / ATLAS, j=np.concatenate(J), w=np.concatenate(W), t=np.concatenate(T),
                      skins=[[(x - spots[0][0]) / ATLAS[0], (y - spots[0][1]) / ATLAS[1]] for x, y in spots])
        print(f"{s.name:10} {len(s.mesh['t']):5} triangles {base:5} vertices  {lo:.0f} texels/tile")

    def solid(s, p): return s.f(p)


IMG = np.zeros((ATLAS[1], ATLAS[0], 3), F)
side = lambda f: [f(1), f(-1)]
brush = lambda p, k=.07, fr=34, seed=3: (1 + k * noise(p * F([1.4, .8, 1.]), fr, seed))[:, None]


# ---- deer -----------------------------------------------------------------------------------------------------------------------
class Deer(Kind):
    BONES = [('hips', None, 0, .50, -.17), ('chest', 'hips', 0, .51, .06), ('neck', 'chest', 0, .57, .23), ('head', 'neck', 0, .815, .335),
             ('antlers', 'head', 0, .895, .345), ('earL', 'head', .052, .885, .315), ('earR', 'head', -.052, .885, .315), ('tail', 'hips', 0, .575, -.345)]
    LEGS = {'F': [(.078, .41, .165), (.074, .225, .185), (.074, 0, .175)], 'B': [(.080, .45, -.19), (.090, .335, -.135), (.080, .205, -.275), (.078, 0, -.25)]}

    def __init__(s, tris, far=False):
        bones = list(s.BONES); R = {
            'hips': [(V(0, .485, -.23), V(0, .485, -.10), .13)], 'chest': [(V(0, .49, .06), V(0, .49, .17), .135)],
            'neck': [(V(0, .60, .25), V(0, .77, .325), .062)], 'head': [(V(0, .845, .365), V(0, .80, .50), .065)], 'tail': [(V(0, .56, -.36), V(0, .50, -.39), .025)]}
        for sg, q in ((1, 'L'), (-1, 'R')):
            f, b = ([V(x * sg, y, z) for x, y, z in s.LEGS[k]] for k in 'FB')
            bones += [('F' + q + '0', 'chest', *map(float, f[0])), ('F' + q + '1', 'F' + q + '0', *map(float, f[1])), ('B' + q + '0', 'hips', *map(float, b[0])), ('B' + q + '1', 'B' + q + '0', *map(float, b[1])), ('B' + q + '2', 'B' + q + '1', *map(float, b[2]))]
            R['F' + q + '0'] = [(f[0], f[1], .045)]; R['F' + q + '1'] = [(f[1], f[2], .036)]
            R['B' + q + '0'] = [(b[0], b[1], .06)]; R['B' + q + '1'] = [(b[1], b[2], .045)]; R['B' + q + '2'] = [(b[2], b[3], .036)]
        s.f = s.field
        v, t = polygonise(s.f, (-.2, -.02, -.46), (.2, 1.0, .62), .0075)
        v, t = reduce(v, t, tris, s.f)
        pieces = [Piece(v, t, s.coat, s.f, [k for k in R])]
        for sg in (1, -1):
            c = V(.052 * sg, .885, .318); tip = V(.158 * sg, .955, .262); d = N(tip - c); L = float(np.linalg.norm(tip - c)); fwd = N(V(.42 * sg, .1, .9)); sidew = np.cross(d, fwd)
            # ear: a pointed bowl, open to the front
            def ear(p, c=c, d=d, fwd=fwd, sidew=sidew, L=L):
                q = p - c; y = q @ d; x = q @ sidew; z = q @ fwd; u = np.clip(y / L, 0, 1); w = .036 * np.maximum(np.sin(np.pi * np.clip(u, .02, 1) ** .62), 0) ** .85 + .006; zc = z + .010 - 9 * x * x
                return (np.sqrt((x / w) ** 2 + (zc / .013) ** 2) - 1) * .011 + np.maximum(np.abs(y - L / 2) - L / 2, 0)
            ev, et = polygonise(ear, (-.2 if sg < 0 else .03, .84, .2), (-.03 if sg < 0 else .2, 1.0, .4), .005)
            ev, et = reduce(ev, et, 10 if far else 34)
            def ecol(p, n, var, c=c, d=d, fwd=fwd):
                u = np.clip((p - c) @ d / L, 0, 1); inn = step(.25, .6, n @ fwd) * step(.02, .2, u) * step(1., .82, u)
                base = mix(s.base(var)[None], hexc('4a2c1c')[None], step(.72, 1., u)[:, None] * .75); return mix(base, hexc('f0cfae')[None], inn[:, None])
            pieces.append(Piece(ev, et, ecol, ear, ['earL' if sg > 0 else 'earR'], 1.1, ao=False))
            if not far: pieces.append(dome((.0635 * sg, .855, .408), .0235, (.86 * sg, .20, .47), eye(), 3.2)); pieces[-1].bones = ['head']
            # antlers: a beam that swings out and back up, three tines
            pt = lambda *a: [(x * sg, y, z) for x, y, z in a]
            r = 1.0; beam = pt((.028, .895, .335), (.075, .975, .285), (.135, 1.06, .265), (.155, 1.155, .295), (.13, 1.235, .345))
            ts = [(beam, np.array([.0165, .0150, .0135, .0115, .004]) * r), (pt((.052, .935, .31), (.075, .985, .375), (.072, 1.045, .415)), np.array([.012, .010, .003]) * r),
                  (pt((.118, 1.035, .27), (.185, 1.085, .28), (.215, 1.145, .30)), np.array([.012, .010, .003]) * r), (pt((.153, 1.14, .29), (.185, 1.20, .25), (.19, 1.255, .235)), np.array([.011, .009, .003]) * r)]
            if far: ts = [(beam[::2], np.array([.019, .017, .006])), (ts[1][0][::2], np.array([.014, .005])), (ts[2][0][::2], np.array([.014, .005]))]
            tv, tt = tubes(ts, 3 if far else 4)
            acol = lambda p, n, var: mix(hexc('8a6544')[None], hexc('f0e0bd')[None], (step(.93, 1.2, p[:, 1]) * .85 + .1 * noise(p, 90, 5))[:, None])
            pieces.append(Piece(tv, tt, acol, None, ['antlers'], .9, ao=False))
        super().__init__('deer.far' if far else 'deer', bones, R, pieces, 1., .016)

    @classmethod
    def field(s, p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); f, b = s.LEGS['F'], s.LEGS['B']
        d = ell(p, (0, .505, .10), (.118, .142, .175)); d = smin(d, ell(p, (0, .50, -.045), (.108, .122, .20)), .10); d = smin(d, ell(p, (0, .515, -.22), (.112, .132, .145)), .08)
        d = smin(d, ell(p, (0, .60, .13), (.06, .055, .13)), .06)                                        # withers
        nk = tube(p, [V(0, .56, .20), V(0, .68, .285), V(0, .80, .335)], [.098, .068, .056], .03); d = smin(d, nk, .07)
        # head: round skull, short soft muzzle, brows
        h = ell(p, (0, .855, .365), (.066, .064, .080)); h = smin(h, cone(p, V(0, .838, .40), V(0, .797, .505), .050, .032), .045)
        h = smin(h, ell(p, (0, .803, .515), (.033, .029, .029)), .02); h = smin(h, ell(q, (.036, .82, .385), (.032, .030, .045)), .03); d = smin(d, h, .035)
        fl = smin(cone(q, V(.062, .47, .15), V(*f[0]), .070, .050), cone(q, V(*f[0]), V(*f[1]), .048, .029), .03)
        fl = smin(fl, cone(q, V(*f[1]), V(.074, .055, .175), .0290, .0235), .012); fl = smin(fl, cone(q, V(.074, .045, .178), V(.074, .013, .190), .027, .030), .012)
        d = smin(d, smax(fl, -p[..., 1], .004), .035)
        bl = smin(ell(q, (.068, .435, -.205), (.062, .115, .095), rot(-14)), cone(q, V(*b[1]), V(*b[2]), .054, .029), .05)
        bl = smin(bl, cone(q, V(*b[2]), V(.078, .055, -.252), .0300, .0235), .016); bl = smin(bl, cone(q, V(.078, .045, -.247), V(.078, .013, -.235), .027, .030), .012)
        d = smin(d, smax(bl, -p[..., 1], .004), .04)
        t = tube(p, [V(0, .575, -.335), V(0, .535, -.378), V(0, .485, -.392)], [.026, .030, .012], .02); return smin(d, t, .015)

    @staticmethod
    def base(var): return hexc('9a5f33') if var == 'stag' else hexc('b07a47')

    @classmethod
    def coat(s, p, n, var):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; c = np.repeat(s.base(var)[None], len(p), 0); dark = hexc('633a1e' if var == 'stag' else '7c4f2b'); cream = hexc('f3dcb4')
        nz = noise(p, 26, 8) * .012
        c = mix(c, (c * [1.16, 1.14, 1.1]).astype(F), (step(.40, .56, y + nz) * step(.35, -.1, n[:, 1]) * step(-.36, -.2, z) * step(.33, .2, z))[:, None])     # lit flank
        c = mix(c, dark[None], (step(.35, .95, n[:, 1]) * step(.52, .60, y) * step(.36, .25, z) * .75)[:, None])                                               # back
        if var == 'stag': c = mix(c, dark[None], (step(.56, .66, y + nz * 2) * step(.86, .74, y) * step(.17, .24, z) * step(.40, .33, z) * (.65 + 2 * nz * 12))[:, None])  # mane
        c = mix(c, cream[None], (step(-.35, -.85, n[:, 1] + nz * 6) * step(.30, .36, y) * step(.24, .1, z) * step(.13, .09, x))[:, None])                       # belly
        c = mix(c, cream[None], (step(-.300, -.335, z + nz) * step(.40, .47, y + nz) * step(.62, .58, y))[:, None])                                              # rump
        c = mix(c, dark[None], (step(-.345, -.365, z) * step(.03, .02, x) * step(.47, .50, y) * step(-.2, .1, -n[:, 2] + n[:, 1] * .5))[:, None])                 # tail top
        c = mix(c, hexc('6a3a20')[None], (step(.27, .10, y) * .8)[:, None]); c = mix(c, hexc('2e1d16')[None], step(.043, .036, y)[:, None])                      # legs, hooves
        hd = step(.33, .37, z) * step(.72, .76, y)
        c = mix(c, dark[None], (hd * step(.885, .91, y + nz) * step(.045, .02, x) * .7)[:, None])                                                                 # forehead
        c = mix(c, cream[None], (hd * np.maximum(step(.815, .795, y + nz * .6), step(.475, .50, z + nz * .5) * step(.75, .35, n[:, 1])))[:, None])                       # chin, muzzle
        c = mix(c, dark[None], (hd * step(.45, .8, n[:, 1]) * step(.40, .43, z) * step(.035, .015, x) * .55)[:, None])                                            # bridge of the nose
        ring = np.sqrt((y - .855) ** 2 + (z - .408) ** 2); c = mix(c, cream[None], (hd * step(.040, .031, ring + nz * .5) * step(.038, .05, x) * .9)[:, None])
        c = mix(c, cream[None], (step(.70, .77, y) * step(.28, .34, z) * step(-.1, -.5, n[:, 1]))[:, None])                                                      # throat
        c = mix(c, hexc('241613')[None], (step(.512, .522, z) * step(.798, .806, y) * step(.034, .026, x))[:, None])                                               # nose
        c = mix(c, hexc('5b3420')[None], (step(.0035, .0015, np.abs(y - .789 - x * .12)) * step(.47, .49, z) * .7)[:, None])                                        # mouth
        return c * brush(p, .06)


# ---- hare -----------------------------------------------------------------------------------------------------------------------
class Hare(Kind):
    BONES = [('hips', None, 0, .105, -.075), ('chest', 'hips', 0, .115, .005), ('neck', 'chest', 0, .14, .065), ('head', 'neck', 0, .165, .085),
             ('antlers', 'head', 0, .2, .09), ('earL', 'head', .016, .205, .075), ('earR', 'head', -.016, .205, .075), ('tail', 'hips', 0, .115, -.155)]
    LEGS = {'F': [(.030, .085, .052), (.031, .045, .058), (.031, 0, .070)], 'B': [(.040, .105, -.085), (.052, .075, -.030), (.048, .030, -.115), (.048, 0, -.050)]}

    def __init__(s, tris):
        bones = list(s.BONES); R = {'hips': [(V(0, .11, -.105), V(0, .11, -.06), .05)], 'chest': [(V(0, .11, .0), V(0, .115, .04), .045)], 'neck': [(V(0, .13, .055), V(0, .15, .075), .032)],
                                    'head': [(V(0, .175, .095), V(0, .165, .125), .035)], 'tail': [(V(0, .115, -.165), V(0, .13, -.175), .018)]}
        for sg, q in ((1, 'L'), (-1, 'R')):
            f, b = ([V(x * sg, y, z) for x, y, z in s.LEGS[k]] for k in 'FB')
            bones += [('F' + q + '0', 'chest', *map(float, f[0])), ('F' + q + '1', 'F' + q + '0', *map(float, f[1])), ('B' + q + '0', 'hips', *map(float, b[0])), ('B' + q + '1', 'B' + q + '0', *map(float, b[1])), ('B' + q + '2', 'B' + q + '1', *map(float, b[2]))]
            R['F' + q + '0'] = [(f[0], f[1], .016)]; R['F' + q + '1'] = [(f[1], f[2], .015)]
            R['B' + q + '0'] = [(b[0], b[1], .034)]; R['B' + q + '1'] = [(b[1], b[2], .018)]; R['B' + q + '2'] = [(b[2], b[3], .014)]
        s.f = s.field; v, t = polygonise(s.f, (-.12, -.01, -.21), (.12, .24, .2), .0032); v, t = reduce(v, t, tris, s.f)
        pieces = [Piece(v, t, s.coat, s.f, [k for k in R])]
        for sg in (1, -1):
            c = V(.016 * sg, .20, .078); d = N(V(.17 * sg, .95, -.26)); L = .125; fwd = N(V(.35 * sg, .22, .9)); sidew = np.cross(d, fwd)
            def ear(p, c=c, d=d, fwd=fwd, sidew=sidew):
                q = p - c; y = q @ d; x = q @ sidew; z = q @ fwd; u = np.clip(y / L, 0, 1); w = .0175 * np.maximum(np.sin(np.pi * np.clip(u, .03, 1) ** .7), 0) ** .7 + .004; zc = z + .004 - 14 * x * x
                return (np.sqrt((x / w) ** 2 + (zc / .0068) ** 2) - 1) * .006 + np.maximum(np.abs(y - L / 2) - L / 2, 0)
            ev, et = polygonise(ear, (-.07, .18, .0), (.07, .345, .13), .0026); ev, et = reduce(ev, et, 36)
            def ecol(p, n, var, c=c, d=d, fwd=fwd):
                u = np.clip((p - c) @ d / L, 0, 1); inn = step(.2, .6, n @ fwd) * step(.02, .15, u) * step(.95, .8, u)
                return mix(mix(mix(s.base(var)[None], hexc('eeb79c')[None], inn[:, None]), hexc('2b1c17')[None], step(.80, .90, u)[:, None]), hexc('2b1c17')[None], 0)
            pieces.append(Piece(ev, et, ecol, ear, ['earL' if sg > 0 else 'earR'], 1.2, ao=False))
            pieces.append(dome((.0345 * sg, .180, .108), .0125, (.90 * sg, .18, .38), eye('ecd9b8'), 2.6)); pieces[-1].bones = ['head']
        super().__init__('hare', bones, R, pieces, 1., .008)

    @classmethod
    def field(s, p):
        q = p.copy(); q[..., 0] = np.abs(q[..., 0]); f, b = s.LEGS['F'], s.LEGS['B']
        d = ell(p, (0, .112, -.075), (.060, .066, .088)); d = smin(d, ell(p, (0, .108, .015), (.047, .050, .072)), .05); d = smin(d, ell(q, (.038, .092, -.070), (.034, .054, .062), rot(-20)), .02)
        d = smin(d, cone(p, V(0, .12, .045), V(0, .16, .085), .040, .034), .03); h = ell(p, (0, .175, .100), (.0385, .038, .048)); h = smin(h, ell(p, (0, .163, .138), (.022, .021, .024)), .02)
        h = smin(h, ell(q, (.013, .156, .140), (.015, .013, .017)), .008); d = smin(d, h, .02)
        fl = smin(cone(q, V(*f[0]), V(*f[1]), .020, .0145), cone(q, V(*f[1]), V(.031, .012, .066), .0145, .0125), .008); fl = smin(fl, ell(q, (.031, .010, .074), (.0135, .011, .021)), .008); d = smin(d, smax(fl, -p[..., 1], .003), .016)
        bl = smin(cone(q, V(*b[1]), V(*b[2]), .024, .016), ell(q, (.048, .012, -.075), (.0165, .0125, .052)), .012); d = smin(d, smax(bl, -p[..., 1], .003), .014)
        return smin(d, ell(p, (0, .128, -.166), (.021, .024, .019)), .006)

    @staticmethod
    def base(var): return hexc('ab7b4a') if var == 'brown' else hexc('f3efe9')

    @classmethod
    def coat(s, p, n, var):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; w = var == 'white'; c = np.repeat(s.base(var)[None], len(p), 0); dark = hexc('d9d3cd' if w else '6f4826'); cream = hexc('fffdf8' if w else 'f3e0c0'); nz = noise(p, 70, 8) * .006
        c = mix(c, dark[None], (step(.3, .95, n[:, 1] + nz * 20) * step(.11, .15, y) * step(.05, .0, z) * .6)[:, None])
        c = mix(c, cream[None], (step(-.1, -.6, n[:, 1]) * step(.02, .03, y))[:, None]); c = mix(c, cream[None], (step(.142, .136, y + nz) * step(.052, .075, z) * step(.16, .15, z) * .8)[:, None])
        c = mix(c, cream[None], step(-.150, -.156, z + nz)[:, None])                                                                         # tail
        hd = step(.075, .09, z) * step(.13, .145, y); c = mix(c, cream[None], (hd * np.maximum(step(.140, .150, z), step(.158, .148, y)))[:, None])
        ring = np.hypot(y - .180, z - .108); c = mix(c, cream[None], (hd * step(.021, .0165, ring) * step(.015, .025, x) * .85)[:, None])
        c = mix(c, hexc('c4756a')[None], (step(.156, .160, z) * step(.164, .168, y) * step(.008, .006, x))[:, None])
        c = mix(c, hexc('4a2c20')[None], (step(.0013, .0004, x) * step(.150, .155, z) * step(.166, .162, y) * .7)[:, None])
        return c * brush(p, .07, 80)


# ---- birds ---------------------------------------------------------------------------------------------------------------------
def blade(sg, root, spec, colour, bone, dens=1.):
    """Flat feathered plate (wing, tail) from outline rows [(x, front z, back z, y)], drawn from both sides with a little body."""
    P, T = [], []
    for x, a, b, y in spec: P += [(x * sg, y, a), (x * sg, y + .004, (a + b) / 2 + .15 * (a - b)), (x * sg, y - .003, b)]
    m = len(spec)
    for i in range(m - 1):
        for k in range(2): a = i * 3 + k; T += [(a, a + 1, a + 4), (a, a + 4, a + 3)]
    P = np.array(P, F) + np.asarray(root, F) * [sg, 1, 1]; T = np.array(T)
    if sg > 0: T = T[:, ::-1]
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if fn[:, 1].sum() < 0: T = T[:, ::-1]
    up = np.zeros_like(P); up[:, 1] = 1; low = P - V(0, .003, 0)
    return Piece(np.concatenate([P, low]), np.concatenate([T, T[:, ::-1] + len(P)]), colour, None, [bone] if isinstance(bone, str) else bone, dens, np.concatenate([up, -up]), ao=False)


class Bird(Kind):
    """Wood pigeon: folded wings (bone fold) and spread wings (wL/wR, tips wL1/wR1); the pose shows one of them."""
    def __init__(s, tris):
        bones = [('body', None, 0, .075, 0), ('head', 'body', 0, .105, .045), ('fold', 'body', 0, .085, 0), ('wL', 'body', .028, .098, .012), ('wL1', 'wL', .095, .098, .012), ('wR', 'body', -.028, .098, .012), ('wR1', 'wR', -.095, .098, .012), ('tail', 'body', 0, .078, -.062), ('legs', 'body', 0, .045, .005)]
        R = {'body': [(V(0, .075, -.03), V(0, .08, .02), .036)], 'head': [(V(0, .125, .062), V(0, .13, .07), .024)]}; s.f = s.field
        v, t = polygonise(s.f, (-.06, .02, -.09), (.06, .17, .12), .003); v, t = reduce(v, t, tris, s.f); pieces = [Piece(v, t, s.coat, s.f, ['body', 'head'])]
        grey = lambda var: hexc('7f93ad') if var == 'grey' else hexc('f6efe2')
        def tail(p, n, var): return mix(mix(grey(var), hexc('dfe5ea'), .3)[None], (hexc('343a48') if var == 'grey' else hexc('d9ccb8'))[None], step(-.115, -.123, p[:, 2])[:, None])
        for sg, q in ((1, 'L'), (-1, 'R')):
            f = lambda p, sg=sg: ell(p, (.0335 * sg, .084, -.018), (.0135, .030, .062), rot(12, 0, -6 * sg)); fv, ft = polygonise(f, (-.06, .03, -.1), (.06, .13, .07), .003); fv, ft = reduce(fv, ft, 26, f)
            fcol = lambda p, n, var: mix(mix(grey(var)[None], np.ones(3, F)[None] * .95, (step(.010, .004, np.abs(p[:, 2] + .012 + (p[:, 1] - .08) * .5)) * (var == 'grey'))[:, None]), (hexc('3d4454') if var == 'grey' else hexc('cfc0aa'))[None], (step(-.045, -.06, p[:, 2]))[:, None])
            pieces.append(Piece(fv, ft, fcol, f, ['fold'], 1., ao=False))
            wcol = lambda p, n, var: mix(mix(grey(var)[None], np.ones(3, F)[None] * .95, (step(.014, .008, np.abs(np.abs(p[:, 0]) - .098)) * (var == 'grey'))[:, None]), (hexc('343a48') if var == 'grey' else hexc('d9ccb8'))[None], (np.maximum(step(.125, .15, np.abs(p[:, 0])), step(-.030, -.040, p[:, 2] )* .7))[:, None])
            pieces.append(blade(sg, (.028, .098, .012), [(0, .034, -.046, 0), (.035, .040, -.052, .004), (.067, .040, -.050, .004)], wcol, 'w' + q))
            pieces.append(blade(sg, (.028, .098, .012), [(.067, .040, -.050, .004), (.105, .028, -.046, .002), (.145, -.004, -.034, 0)], wcol, 'w' + q + '1'))
            pieces.append(dome((.0205 * sg, .131, .070), .0075, (.93 * sg, .1, .3), eye('e8b04a'), 2.)); pieces[-1].bones = ['head']
        pieces.append(blade(1, (0, .078, -.055), [(-.022, 0, -.066, -.004), (0, .004, -.078, .001), (.022, 0, -.066, -.004)], tail, 'tail'))
        lv, lt = tubes([([(.014 * k, .05, .004), (.015 * k, .004, .010), (.016 * k, .002, .026)], [.0045, .0035, .003]) for k in (1, -1)], 3)
        pieces.append(Piece(lv, lt, lambda p, n, var: np.repeat(hexc('d0604a')[None], len(p), 0), None, ['legs'], .7, ao=False))
        super().__init__('bird', bones, R, pieces, 1., .006)

    @staticmethod
    def field(p):
        d = ell(p, (0, .078, -.004), (.036, .037, .062), rot(-14)); d = smin(d, ell(p, (0, .086, .030), (.030, .034, .032)), .02); d = smin(d, cone(p, V(0, .10, .042), V(0, .122, .058), .022, .019), .015)
        d = smin(d, ball(p, (0, .130, .065), .0225), .01); return smin(d, cone(p, V(0, .127, .083), V(0, .121, .103), .0075, .003), .004)

    @staticmethod
    def coat(p, n, var):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; g = var == 'grey'; c = np.repeat(hexc('8a9db4' if g else 'f8f2e6')[None], len(p), 0)
        c = mix(c, hexc('d79a94' if g else 'f4dccb')[None], (step(.005, .03, z) * step(.115, .10, y) * step(.4, -.1, n[:, 1]))[:, None]); c = mix(c, hexc('e6e3de')[None], (step(-.3, -.8, n[:, 1]) * step(.02, -.01, z))[:, None])
        if g: c = mix(c, hexc('5f8f86')[None], (step(.104, .110, y) * step(.120, .114, y))[:, None]); c = mix(c, np.ones(3, F)[None] * .96, (step(.011, .008, np.hypot(y - .108, z - .045)) * step(.008, .013, x))[:, None])
        c = mix(c, hexc('e79a3c')[None], step(.0845, .088, z)[:, None]); return c * brush(p, .05, 120)


class Duck(Kind):
    """Mallards: swim, body origin at the water line (y = 0), feet are never seen."""
    def __init__(s, tris):
        bones = [('body', None, 0, .03, 0), ('head', 'body', 0, .065, .085), ('fold', 'body', 0, .06, 0), ('tail', 'body', 0, .055, -.11)]
        R = {'body': [(V(0, .04, -.07), V(0, .035, .05), .055)], 'head': [(V(0, .11, .10), V(0, .155, .115), .030)], 'tail': [(V(0, .075, -.14), V(0, .085, -.16), .012)]}; s.f = s.field
        v, t = polygonise(s.f, (-.1, -.05, -.2), (.1, .22, .22), .004); v, t = reduce(v, t, tris, s.f); pieces = [Piece(v, t, s.coat, s.f, ['body', 'head', 'tail'])]
        for sg in (1, -1):
            f = lambda p, sg=sg: ell(p, (.056 * sg, .055, -.030), (.020, .034, .088), rot(8, 0, -14 * sg)); fv, ft = polygonise(f, (-.12, .0, -.16), (.12, .12, .09), .004); fv, ft = reduce(fv, ft, 40, f)
            def wcol(p, n, var):
                dr = var == 'drake'; z = p[:, 2] + (p[:, 1] - .05) * .6; c = np.repeat(hexc('b9b2a8' if dr else '9a7047')[None], len(p), 0); c = mix(c, hexc('8b7f74' if dr else '6d4a2b')[None], (step(.2, .8, np.sin(p[:, 2] * 190 + p[:, 1] * 120)) * .45)[:, None])
                c = mix(c, np.ones(3, F)[None] * .95, (step(.022, .017, np.abs(z + .062)))[:, None]); return mix(c, hexc('3a6fc4')[None], (step(.014, .010, np.abs(z + .062)))[:, None])
            pieces.append(Piece(fv, ft, wcol, f, ['fold'], 1., ao=False)); pieces.append(dome((.0265 * sg, .163, .128), .0085, (.92 * sg, .2, .3), eye('3a2a1c'), 2.)); pieces[-1].bones = ['head']
        super().__init__('duck', bones, R, pieces, 1., .010)

    @staticmethod
    def field(p):
        d = ell(p, (0, .036, -.015), (.071, .056, .122)); d = smin(d, ell(p, (0, .044, .06), (.053, .053, .055)), .03); d = smin(d, tube(p, [V(0, .06, .085), V(0, .11, .10), V(0, .145, .108)], [.036, .026, .026], .01), .025)
        d = smin(d, ell(p, (0, .157, .117), (.0325, .033, .037)), .014); d = smin(d, cone(p, V(0, .06, -.11), V(0, .096, -.168), .034, .007), .02)
        q = p.copy(); bill = ell(q, (0, .145, .168), (.0165, .0085, .032), rot(8)); return smin(d, bill, .008)

    @staticmethod
    def coat(p, n, var):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; dr = var == 'drake'; c = np.repeat(hexc('cfc8bc' if dr else 'ad8152')[None], len(p), 0); nk = (p @ V(0, .95, .3))
        if not dr: c = mix(c, hexc('6e4a2a')[None], (step(.1, .7, noise(p * F([1, 1, .6]), 120, 4)) * step(.13, .11, y) * .6)[:, None])
        if dr:
            c = mix(c, hexc('7c4428')[None], (step(.045, .06, z + (y - .05) * .2) * step(.115, .105, nk))[:, None]); c = mix(c, hexc('1f7a4d')[None], step(.128, .133, nk)[:, None])
            c = mix(c, np.ones(3, F)[None] * .96, (step(.118, .121, nk) * step(.134, .131, nk) * step(.04, .06, z))[:, None]); c = mix(c, hexc('2b2a2e')[None], (step(-.095, -.112, z) * step(.04, .06, y))[:, None]); c = mix(c, hexc('f4f0e8')[None], step(-.150, -.156, z)[:, None])
        else: c = mix(c, hexc('5b3b22')[None], (step(.165, .178, y) * .8)[:, None]); c = mix(c, hexc('d9b482')[None], (step(.13, .14, y) * step(.165, .155, y) * .5)[:, None])
        return mix(c, hexc('f2b134' if dr else 'd98a3a')[None], step(.148, .1525, z)[:, None]) * brush(p, .05, 90)


class Butterfly(Kind):
    def __init__(s):
        bones = [('body', None, 0, 0, 0), ('wL', 'body', .002, 0, 0), ('wR', 'body', -.002, 0, 0)]; pieces = []; cols = {'lemon': ('ffd83a', 'e9962a'), 'white': ('fffdf4', 'c9c2b4'), 'blue': ('6fa8f0', '2b4a9a'), 'fox': ('ef7a2c', '3a2018')}
        for sg, q in ((1, 'L'), (-1, 'R')):
            P = np.array([(0, 0, .018), (.052, 0, .044), (.060, 0, .012), (.030, 0, -.004), (0, 0, -.012), (.042, 0, -.040), (.016, 0, -.046)], F) * [sg, 1, 1]; T = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (4, 3, 5), (4, 5, 6)])
            if np.cross(P[1] - P[0], P[2] - P[0])[1] < 0: T = T[:, ::-1]
            up = np.zeros_like(P); up[:, 1] = 1
            def col(p, n, var): a, b = cols[var]; r = np.hypot(p[:, 0], p[:, 2]); return mix(mix(hexc(a)[None], hexc(b)[None], step(.044, .056, r)[:, None]), hexc('2a1c18')[None], step(.0045, .002, np.abs(p[:, 0]))[:, None])
            pieces.append(Piece(np.concatenate([P, P]), np.concatenate([T, T[:, ::-1] + len(P)]), col, None, ['w' + q], 1., np.concatenate([up, up]), ao=False))
        s.f = None; super().__init__('butterfly', bones, {}, pieces, 1.)


def glb(path, kinds):
    im = np.clip(IMG, 0, 1); buf = io.BytesIO(); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(buf, 'WEBP', quality=86, method=6); tex = buf.getvalue()
    if os.environ.get('ATLAS'): Image.fromarray((im * 255 + .5).astype(np.uint8)).save(os.environ['ATLAS'])
    data = bytearray(); views, acc, meshes, nodes = [], [], [], []
    def view(b, target=None):
        while len(data) % 4: data.append(0)
        views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(b), **({'target': target} if target else {})}); data.extend(b); return len(views) - 1
    def add(a, ct, typ, target=34962, **k): acc.append({'bufferView': view(a.tobytes(), target), 'componentType': ct, 'count': len(a), 'type': typ, **k}); return len(acc) - 1
    for k in kinds:
        m = k.mesh; n4 = np.zeros((len(m['pos']), 4), np.int8); n4[:, :3] = np.round(m['nor'] * 127); w = np.round(m['w'] * 255).astype(int); w[:, 0] += 255 - w.sum(1)
        views_n = add(n4, 5120, 'VEC3', normalized=True); views[acc[views_n]['bufferView']]['byteStride'] = 4
        at = {'POSITION': add(m['pos'].astype(F), 5126, 'VEC3', min=[float(x) for x in m['pos'].min(0)], max=[float(x) for x in m['pos'].max(0)]), 'NORMAL': views_n, 'TEXCOORD_0': add(np.round(m['uv'] * 65535).astype(np.uint16), 5123, 'VEC2', normalized=True),
              'JOINTS_0': add(m['j'].astype(np.uint8), 5121, 'VEC4'), 'WEIGHTS_0': add(w.astype(np.uint8), 5121, 'VEC4', normalized=True)}
        meshes.append({'name': k.name, 'primitives': [{'attributes': at, 'indices': add(m['t'].astype(np.uint16).reshape(-1), 5123, 'SCALAR', 34963), 'material': 0}],
                       'extras': {'bones': [[b[0], b[1], *(round(float(x), 4) for x in b[2:])] for b in k.bones], 'feet': {e + q: [a * v[-1][0], 0, v[-1][2]] for e, v in getattr(k, 'LEGS', {}).items() for q, a in (('L', 1), ('R', -1))}, 'skins': [[round(x, 6) for x in q] for q in m['skins']]}})
        nodes.append({'name': k.name, 'mesh': len(meshes) - 1})
    g = {'asset': {'version': '2.0', 'generator': 'kronland animals.py'}, 'extensionsUsed': ['EXT_texture_webp', 'KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'], 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
         'materials': [{'name': 'wildlife', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .85}}], 'textures': [{'extensions': {'EXT_texture_webp': {'source': 0}}, 'sampler': 0}],
         'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'images': [{'mimeType': 'image/webp', 'bufferView': view(tex)}], 'accessors': acc, 'bufferViews': views}
    while len(data) % 4: data.append(0)
    g['buffers'] = [{'byteLength': len(data)}]; j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(data)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(path, os.path.getsize(path) // 1024, 'KB')


if __name__ == '__main__':
    ks = [Deer(1080), Deer(300, True), Hare(440), Bird(150), Duck(230), Butterfly()]
    ks[0].build(['stag', 'hind'], [(0, 0), (384, 0)], 384); ks[1].build(['stag', 'hind'], [(0, 384), (128, 384)], 128)
    ks[2].build(['brown', 'white'], [(768, 0), (896, 0)], 128); ks[3].build(['grey', 'white'], [(768, 128), (896, 128)], 128)
    ks[4].build(['drake', 'hen'], [(768, 256), (896, 256)], 128); ks[5].build(['lemon', 'white', 'blue', 'fox'], [(256, 384), (320, 384), (384, 384), (448, 384)], 64)
    glb(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '../../../public/models/nature/wildlife.glb'), ks)
