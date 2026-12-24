"""Nelia's cape, cut anew from the generated one. Seen from outside the old cape is whole: it is measured on rays towards
the body axis (angle, height -> radius, colour, shading) and laid out again as one sheet with an inside, a clean border
and room for the arms. Hood and shoulders are one piece with it."""
import numpy as np, trimesh
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator as RGI
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, label, binary_dilation, maximum_filter1d
from sdf import F, step
from bake import norm

DEBUG = ''
NC, NR, TOP, DY = 1440, 560, 1.20, .002                               # columns around (0 = back, NC/2 = front), rows downwards
curve = lambda x, y: (lambda g: lambda t: g(np.clip(t, x[0], x[-1])))(PchipInterpolator(x, y))
HEM = curve([40, 60, 100, 200, 280, 345, 400, 460], [72, 75, 82, 101, 113, 120, 137, 160])        # lower border of the front flap, over the arm
EDGE = curve([80, 160, 300, 520], [396, 392, 388, 382])                                            # front border of the hanging part
FOOT = curve([370, 440, 585, 720], [520, 508, 494, 506])
NECK = curve([40, 60, 80, 110, 150, 190, 240, 300, 400, 500, 600, 720], [48.5, 41.5, 34.5, 27, 20, 15, 11.5, 10, 10, 12, 14, 15])        # upper border, around the neck
to_u = lambda x, z: np.abs(np.arctan2(x, z)) / np.pi * NC / 2           # 0 front, 720 back
to_row = lambda y: (TOP - y) / DY


def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k * .25


def inside(u, row):
    """> 0 on the sheet, roughly in rows."""
    a = smax((HEM(u) - row) * .96, u - EDGE(row), 46); a = -smax(-a, -(FOOT(u) - row), 6); a = -smax(-a, -(u - 44), 8); return -smax(-a, -(row - NECK(u)) * .92, 3)




def measure(v, f, col, lit):
    """Outer surface of the old cape as maps. col(tri, bary), lit(tri, bary): colour and normal."""
    m = trimesh.Trimesh(v, f, process=False); th = (np.arange(NC) + .5) / NC * 2 * np.pi - np.pi; T, Y = np.meshgrid(th, TOP - (np.arange(NR) + .5) * DY); D = np.stack([np.sin(T), 0 * T, np.cos(T)], -1).reshape(-1, 3); O = D.copy(); O[:, 1] = Y.ravel()
    l, r, t = m.ray.intersects_location(O, -D, multiple_hits=False); ok = (m.face_normals[t] * D[r]).sum(1) > .03; l, r, t = l[ok], r[ok], t[ok]; b = trimesh.triangles.points_to_barycentric(m.triangles[t], l)
    R = np.full(T.size, np.nan); C = np.zeros((T.size, 3)); N = np.zeros((T.size, 3)); R[r] = np.hypot(l[:, 0], l[:, 2]); C[r] = col(t, b); N[r] = lit(t, b); return R.reshape(T.shape), C.reshape(*T.shape, 3), N.reshape(*T.shape, 3)


def sheet(v, f, col, lit, arms, body, cell=(18, 11), thick=.0055):
    """Returns blocks for outside, inside and border, plus colour and normal pictures. arms: (shoulder, elbow) per side."""
    R, C, N = measure(v, f, col, lit); cc, rr = np.meshgrid(np.arange(NC) + .5, np.arange(NR) + .5); u = np.abs(cc - NC / 2); g = inside(u, rr); W = lambda a, s: gaussian_filter(np.concatenate([a, a, a], 1), s)[:, NC:2 * NC]
    pure = (np.minimum(C[..., 0], C[..., 2]) - C[..., 1] > .35) & (C[..., 1] < .30); good = ~np.isnan(R) & (inside(u, rr + 8) > 15) & (g > 1) & pure
    if DEBUG: from PIL import Image; Image.fromarray(np.vstack([(np.clip(C, 0, 1) * 255), np.repeat(((good * 1. + (g > 0)) * 120)[..., None], 3, 2)]).astype(np.uint8)).save(DEBUG)
    # rays that slipped through onto something else
    R0 = np.where(np.isnan(R), 0, R); W3 = lambda a, s: np.stack([W(a[..., i], s) for i in range(3)], -1)
    def grow(a, good):
        wide = np.concatenate([good] * 3, 1); i = distance_transform_edt(~wide, return_distances=False, return_indices=True); A = np.concatenate([a] * 3, 1)[tuple(i)]; w = np.clip(distance_transform_edt(~wide) / 10, 0, 1); w = w[..., None] if a.ndim == 3 else w; s = np.stack([gaussian_filter(A[..., k], 7) for k in range(3)], -1) if a.ndim == 3 else gaussian_filter(A, 7); return (A * (1 - w) + s * w)[:, NC:2 * NC]
    med = gaussian_filter(grow(R0, good), 6); good &= np.abs(R0 - med) < .05; lum = C.sum(-1); odd = good & ((np.abs(R0 - gaussian_filter(R0, 3)) > .004) | (np.abs(lum - gaussian_filter(lum, 3)) > .07)); lb, nl = label(odd); odd &= np.bincount(lb.ravel(), minlength=nl + 1)[lb] < 120; good &= ~binary_dilation(odd, iterations=2)     # specks and cracks, not folds
    R = grow(R0, good); C = np.clip(grow(C, good), 0, 1); N = norm(grow(N, good)); C = W3(C, (.8, 5)); print('cape: measured', round(float((good & (g > 0)).sum() / (g > 0).sum()), 3))
    R = W(R, 2.2); t_ = cc / NC * 2 * np.pi - np.pi; ray = np.stack([np.sin(t_), 0 * t_, np.cos(t_)], -1); org = np.stack([0 * t_, TOP - rr * DY, 0 * t_], -1); need = np.zeros_like(R)
    for sh, el in arms:                                                           # room for the sleeve underneath: how far out it reaches on each ray
        d = el - sh; L = np.linalg.norm(d); d = d / L
        for q in np.linspace(.08, .42, 86): p = org + ray * q; t = (p - sh) @ d; ax = np.linalg.norm(p - sh - np.clip(t, 0, L + .01)[..., None] * d, axis=-1); need = np.where(ax < np.interp(t, [-.03, .0, .05, L - .06, L - .045, L + .02, L + .05], [0, .047, .0705, .0705, .0785, .0785, 0]), q, need)
    for i in range(1, NR): need[i] = np.maximum(need[i], need[i - 1] - np.where(g[i] > -12, .0007, .02))        # from there it falls straight
    need = np.where(need > .05, need, R - .06); need = W(need, 7); R = np.where(g > -30, smax(R, need, .022), R)
    bm = trimesh.Trimesh(v, body, process=False); l_, r_, _ = bm.ray.intersects_location((org + ray * .5).reshape(-1, 3), -ray.reshape(-1, 3), multiple_hits=False); B = np.zeros(R.size); B[r_] = np.hypot(l_[:, 0], l_[:, 2]); B = B.reshape(R.shape); B = W(maximum_filter1d(maximum_filter1d(np.where(B > 0, B, R - .04), 9, 0), 9, 1, mode='wrap'), 4) + .013 + .004 * np.clip((u - 120) / 80, 0, 1); R = np.where((u < 330) & (rr > 45), np.maximum(R, B), R); 
    zone = W(((u > 170) & (u < 470) & (rr > 40) & (rr < 210)).astype(float), 12)
    for s in ((3, 24), (3, 24), (14, 14), (14, 14)): R = R + np.maximum(W(R, s) - R, 0) * zone           # cloth spans the hollow between flap and arm
    R = W(R, 1.5)

    at = lambda A, c, r: map_coordinates(np.concatenate([A[:, -8:], A, A[:, :8]], 1), [np.clip(r - .5, 0, NR - 1), c + 7.5], order=1)
    # ---- grid, clipped along the border
    G = lambda c, r: inside(np.abs(c - NC / 2), r); n = NC // cell[0]; lines = np.r_[np.arange(0, 130, 8), np.arange(130, NR, 14)]; k = len(lines) - 1; P = [(c * cell[0], r) for r in lines for c in range(n + 1)]; gv = list(G(*np.array(P, float).T)); T = []; new = {}
    ix = lambda r, c: r * (n + 1) + c
    def cross(a, b):
        q = (min(a, b), max(a, b))
        if q not in new:
            A, B = np.array(P[a], float), np.array(P[b], float); lo, hi = 0., 1.; sa = gv[a] > 0
            for _ in range(14): m = (lo + hi) / 2; s = G(*(A + (B - A) * m)) > 0; lo, hi = (m, hi) if s == sa else (lo, m)
            new[q] = len(P); P.append(tuple(A + (B - A) * lo)); gv.append(0.)
        return new[q]
    # points of the grid close to the border move onto it: no slivers
    pa = np.array(P, float); ga = np.array(gv); eps = 1e-3; gx = np.stack([(G(pa[:, 0] + eps, pa[:, 1]) - G(pa[:, 0] - eps, pa[:, 1])), (G(pa[:, 0], pa[:, 1] + eps) - G(pa[:, 0], pa[:, 1] - eps))], 1) / (2 * eps); near = (np.abs(ga) < np.where(pa[:, 1] < 140, 3.0, 4.5)) & (pa[:, 0] > 0) & (pa[:, 0] < NC); st = -ga[:, None] * gx / np.maximum((gx ** 2).sum(1, keepdims=True), .05); st *= np.minimum(1, 5 / np.maximum(np.linalg.norm(st, axis=1, keepdims=True), 1e-9)); pa[near] += st[near]; P = [tuple(q) for q in pa]; gv = [0. if h else x for x, h in zip(ga, near)]
    for r in range(k):
        for c in range(n):
            a, b, d, e = ix(r, c), ix(r, c + 1), ix(r + 1, c + 1), ix(r + 1, c)
            for t in (((a, b, d), (a, d, e)) if (c < n // 2) else ((a, b, e), (b, d, e))):
                s = [gv[q] >= 0 for q in t]; z = [gv[q] == 0 for q in t]
                if all(s):
                    if not all(z) or G(*np.mean([P[q] for q in t], 0)) > -2.5: T.append(t)
                    continue
                if not any(gv[q] > 0 for q in t): continue
                o = []
                for i in range(3):
                    p_, q_ = t[i], t[(i + 1) % 3]
                    if gv[p_] >= 0: o.append(p_)
                    if gv[p_] * gv[q_] < 0: o.append(cross(p_, q_))
                T += [(o[0], o[i], o[i + 1]) for i in range(1, len(o) - 1)]
    P = np.array(P, float); T = np.array(T); wrap = P[:, 0] % NC; key = np.unique(np.c_[np.round(wrap, 2), np.round(P[:, 1], 2)], axis=0, return_inverse=True)[1].reshape(-1)
    c, r = wrap, P[:, 1]; uu = np.abs(P[:, 0] - NC / 2); th = c / NC * 2 * np.pi - np.pi; rad = at(R, c, r); y = TOP - r * DY; dirs = np.stack([np.sin(th), 0 * th, np.cos(th)], 1); pos = dirs * rad[:, None]; pos[:, 1] = y
    _, first = np.unique(key, return_index=True); fk = key[T]; nor = np.zeros((key.max() + 1, 3)); cr = np.cross(pos[T[:, 1]] - pos[T[:, 0]], pos[T[:, 2]] - pos[T[:, 0]]); [np.add.at(nor, fk[:, i], cr) for i in range(3)]; nor = norm(nor)[key]
    if (nor * dirs)[r > 200].sum(1).mean() < 0: nor = -nor; T = T[:, ::-1]
    tan = dirs[:, [2, 1, 0]] * [1, 0, -1]; tan = norm(tan - nor * (tan * nor).sum(1, keepdims=True)); used = np.unique(T); E = {}
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E.setdefault((min(key[a], key[b]), max(key[a], key[b])), []).append((a, b))
    rim = [e[0] for e in E.values() if len(e) == 1]
    out = np.zeros((len(P), 3)); bm = np.concatenate([[key[a], key[b]] for a, b in rim]); acc = np.zeros((key.max() + 1, 3))
    for a, b in rim: o = norm(np.cross(pos[b] - pos[a], nor[a])); acc[key[a]] += o; acc[key[b]] += o
    out = norm(acc[key]); inner = pos - nor * thick; uv = np.stack([P[:, 0] / NC, P[:, 1] / NR], 1)
    rv, rn, ru, rf, rs = [], [], [], [], []                                           # rounded border
    for a, b in rim:
        i = len(rv)
        for q in (a, b):
            for w_, o_ in ((0, 0.), (.5, .0022), (1, 0.)): rv.append(pos[q] * (1 - w_) + inner[q] * w_ + out[q] * o_); rn.append(norm((nor[q] * (1 - 2 * w_) + out[q] * (.35 if w_ in (0, 1) else 1.)))); ru.append(uv[q]); rs.append(q)
        for j in (0, 1): rf += [[i + j, i + j + 1, i + 3 + j], [i + 3 + j, i + j + 1, i + 4 + j]]
    print('cape: triangles', len(T), 'border', len(rim)); rf = np.array(rf)
    # normal picture: old shading seen from the new surface
    Rn = W(R, 6); dth = 2 * np.pi / NC; gr, gc = np.gradient(np.concatenate([Rn] * 3, 1)); gr, gc = gr[:, NC:2 * NC], gc[:, NC:2 * NC]; t_ = cc / NC * 2 * np.pi - np.pi; er = np.stack([np.sin(t_), 0 * t_, np.cos(t_)], -1); et = np.stack([np.cos(t_), 0 * t_, -np.sin(t_)], -1); ey = np.array([0, 1., 0]); n0 = norm(er - et * (gc / dth / np.maximum(Rn, .05))[..., None] + ey * (gr / DY)[..., None]); t1 = norm(et - n0 * (et * n0).sum(-1, keepdims=True)); b1 = np.cross(n0, t1)
    N = norm(W3(N, (1.2, 9))); loc = np.stack([(N * t1).sum(-1), (N * b1).sum(-1), (N * n0).sum(-1)], -1); low = np.stack([W(loc[..., i], 14) for i in range(3)], -1); loc = loc - low * [1, 1, 0]; loc[..., :2] *= .8; loc[..., 2] = np.maximum(loc[..., 2], .5); NP = norm(loc) * .5 + .5
    radius = lambda p: at(R, (np.arctan2(p[:, 0], p[:, 2]) + np.pi) / (2 * np.pi) * NC, to_row(p[:, 1])); return dict(radius=radius, pos=pos, inner=inner, nor=nor, tan=np.c_[tan, np.ones(len(tan))], uv=uv, idx=T, rim=(np.array(rv), np.array(rn), np.array(ru), rf, np.array(rs))), C, NP
