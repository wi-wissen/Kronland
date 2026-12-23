"""Existing Nelia, repaired: keeps mesh and painting, refines the face in place (nose, right eye, mouth that opens, lids),
hangs cape and braid on their own bones, cuts cape from sleeves and removes stray team colour from hair, skin and leather."""
import json, os, numpy as np, trimesh
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, binary_dilation
from scipy.interpolate import RegularGridInterpolator as RGI
from sdf import F, step, hexc, mix, noise, V
from bake import vnormals, raster, norm
from rig import Rig

CAPE_Y = [1.02, .84, .66, .48]

MY = lambda x: 1.2503 + 3.9 * np.minimum(np.abs(x), .045) ** 2      # painted mouth line, measured
MW = .041
PX = 3200                                                           # face pixels per metre
X0, X1, Y0, Y1 = -.122, .122, 1.196, 1.480


def upper(x): a = np.abs(x); return np.interp(a, [.031, .034, .040, .050, .060, .070, .080, .090, .098], [1.334, 1.344, 1.3535, 1.3625, 1.3655, 1.3645, 1.3605, 1.3530, 1.3440])
def lower(x): a = np.abs(x); return np.interp(a, [.031, .034, .040, .050, .060, .070, .080, .088, .094, .098], [1.334, 1.3245, 1.3180, 1.3140, 1.3132, 1.3155, 1.3205, 1.3285, 1.3370, 1.3435])


def make_rig(file):
    r = Rig(file)
    for i in 'LCR':
        x = {'L': .13, 'C': 0, 'R': -.13}[i]
        for j, y in enumerate(CAPE_Y): r.bone(f'Cape{i}{j}', 'Spine' if j == 0 else f'Cape{i}{j-1}', (x * (1 + .12 * j), y, -.085 - .024 * j + (.03 if x else 0)))
    for j, (y, z) in enumerate(((1.225, -.155), (1.12, -.187), (1.02, -.197))): r.bone(f'Braid{j}', 'Head' if j == 0 else f'Braid{j-1}', (0, y, z))
    r.bone('Jaw', 'Head', (0, 1.285, .010)); r.bone('Lids', 'Head', (0, 1.338, .083))
    r.bone('Eyes', 'Head', (0, 1.338, .083))
    return r


def cape_weights(r, p):
    x = p[:, 0]; w = {}; col = {'L': step(.02, .12, x), 'R': step(-.02, -.12, x)}; col['C'] = 1 - col['L'] - col['R']
    top = step(1.0, 1.05, p[:, 1])
    for i in 'LCR':
        t = np.clip((CAPE_Y[0] + .06 - p[:, 1]) / .18, 0, 3.999)
        for j in range(4):
            a = np.clip(1 - np.abs(t - j - .5), 0, 1) if 0 < j < 3 else (np.clip(1.5 - t, 0, 1) if j == 0 else np.clip(t - 2.5, 0, 1))
            w[f'Cape{i}{j}'] = col[i] * a * (1 - top)
    w['Spine'] = top; return r.pack(p, w)


def tangents(d, M):
    t = np.array(d['TANGENT'], F).reshape(-1, 4); return np.concatenate([norm(t[:, :3] @ M[:3, :3].T), t[:, 3:]], 1).astype(F)


def flat_tangents(n):
    x = np.array([1., 0, 0]) - n * n[:, :1]; bad = np.linalg.norm(x, axis=1) < .1; x[bad] = np.array([0, 1., 0]) - n[bad] * n[bad, 1:2]; return np.concatenate([norm(x), np.ones((len(n), 1))], 1).astype(F)


def lit_at(n, tn, uv, nrm, f):
    """Normal per corner of the face triangles, old normal map included."""
    S = len(nrm)
    def g(tr, b):
        b = b[..., None]; n0, t0, u = norm((n[f[tr]] * b).sum(1)), (tn[f[tr]] * b).sum(1), (uv[f[tr]] * b).sum(1) * S; q = nrm[np.clip(u[:, 1].astype(int), 0, S - 1), np.clip(u[:, 0].astype(int), 0, S - 1)] * 2 - 1
        t1 = norm(t0[:, :3]); return norm(t1 * q[:, :1] + np.cross(n0, t1) * np.sign(t0[:, 3:]) * q[:, 1:2] + n0 * q[:, 2:])
    return g


def refine(v, ff, others, W, key, H, NI, lit, jaw, ix, L=.0058):
    """Splits the old face triangles in place and smooths them. Towards the neighbouring triangles position, shading and
    weights run back to the old ones, so there is no second surface and no border."""
    T = np.arange(3 * len(ff)).reshape(-1, 3); src = np.repeat(np.arange(len(ff)), 3); bc = np.tile(np.eye(3), (len(ff), 1))
    P = v[ff].reshape(-1, 3).astype(float)                                                             # corners stay separate per old triangle
    def split(cut):
        nonlocal T, src, bc, P
        nP, nB, nS = [], [], []; base = len(P); new = []; own = {}
        def mid(a, b, t):
            k = (min(a, b), max(a, b))
            if k not in own: own[k] = base + len(nP); nP.append(P[a] * (1 - t) + P[b] * t); nB.append(bc[a] * (1 - t) + bc[b] * t); nS.append(src[a])
            return own[k]
        for q in T:
            m = [cut(q[i], q[(i + 1) % 3]) for i in range(3)]; c = sum(x is not None for x in m)
            if c == 0: new.append(q); continue
            if c == 1: i = [x is not None for x in m].index(True); a, b, e = q[i], q[(i + 1) % 3], q[(i + 2) % 3]; x = mid(a, b, m[i]); new += [[a, x, e], [x, b, e]]; continue
            if c == 2: i = [x is None for x in m].index(True); a, b, e = q[i], q[(i + 1) % 3], q[(i + 2) % 3]; x, y = mid(b, e, m[(i + 1) % 3]), mid(e, a, m[(i + 2) % 3]); new += [[a, b, x], [a, x, y], [y, x, e]]; continue
            x, y, z = [mid(q[i], q[(i + 1) % 3], m[i]) for i in range(3)]; new += [[q[0], x, z], [x, q[1], y], [z, y, q[2]], [x, y, z]]
        T = np.array(new)
        if nP: P = np.vstack([P, nP]); bc = np.vstack([bc, nB]); src = np.append(src, nS)
    for _ in range(6): split(lambda a, b: .5 if np.linalg.norm(P[a] - P[b]) > L else None)
    s = MY(P[:, 0]) - P[:, 1]; near = (np.abs(s) < .0009) & (np.abs(P[:, 0]) < MW); P[near, 1] += s[near]                                      # vertices close to the mouth line move onto it
    def line(a, b): sa, sb = MY(P[a, 0]) - P[a, 1], MY(P[b, 0]) - P[b, 1]; return sa / (sa - sb) if sa * sb < 0 and min(abs(sa), abs(sb)) > 1e-7 and min(abs(P[a, 0]), abs(P[b, 0])) < MW else None
    split(line)
    # distance to the edges shared with the rest of the head
    E = lambda q: {tuple(sorted((a, b))) for x in key[q] for a, b in ((x[0], x[1]), (x[1], x[2]), (x[2], x[0]))}; rim = E(ff) & E(others); at = {}; [at.setdefault(int(k), p) for k, p in zip(key, v)]
    rim = {e for e in rim if not (max(abs(at[e[0]][0]), abs(at[e[1]][0])) < .046 and 1.245 < (at[e[0]][1] + at[e[1]][1]) / 2 < 1.365)}; d = np.full(len(P), 1.)
    for a, b in rim: A, B = at[a], at[b]; u = B - A; t = np.clip((P - A) @ u / max(u @ u, 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(P - A - t[:, None] * u, axis=1))
    x, y = np.abs(P[:, 0]), P[:, 1]; k = np.clip(d / .012, 0, 1); k = (k * k * (3 - 2 * k))[:, None]; mid_ = np.maximum(step(.062, .040, x) * step(1.225, 1.245, y) * step(1.385, 1.355, y), step(.110, .099, x) * step(1.300, 1.314, y) * step(1.384, 1.368, y))[:, None] * k                    # only nose, mouth and eyes are smoothed
    print('refined face', len(T), 'triangles, border edges', len(rim))
    N0 = lit(src, bc); W0 = (W[ff[src]] * bc[..., None]).sum(1); Q = np.c_[P[:, :2], H((P[:, 1], P[:, 0]))]; out = P * (1 - mid_) + Q * mid_; nor = norm(N0 * (1 - mid_) + NI(P[:, [1, 0]]) * mid_)
    s = MY(P[:, 0]) - P[:, 1]; low = s[T].mean(1) > 0; T2 = T.copy(); T2[low] += len(P); c = out[T].mean(1); fz = np.cross(out[T[:, 1]] - out[T[:, 0]], out[T[:, 2]] - out[T[:, 0]]); T2 = T2[~((fz[:, 2] < .25 * np.linalg.norm(fz, axis=1)) & (np.abs(c[:, 0]) < .040) & (c[:, 1] > 1.268) & (c[:, 1] < 1.352))];      # turned over flaps of the nose
    vl = np.r_[np.zeros(len(P)), np.ones(len(P))]; on = np.abs(s) < 1e-5     # lower lip has its own vertices
    P2, side = np.vstack([P, P]), np.where(np.r_[on, on], vl, (np.r_[s, s] > 0)).astype(F); jw = jaw(P2, side); pw = np.zeros((len(P2), W.shape[1]), F); pw[:, ix('Jaw')] = jw; pw[:, ix('Head')] = 1 - jw
    k2 = np.vstack([k, k]); return np.vstack([out, out]), np.vstack([nor, nor]), (np.vstack([W0, W0]) * (1 - k2) + pw * k2).astype(F), T2


def make(wd):
    d = json.load(open(f'{wd}/Nelia.near.json')); M = np.array(d['toWorld']).reshape(4, 4).T; v = (np.array(d['POSITION']).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(F); f = np.array(d['idx']).reshape(-1, 3)
    n = norm(np.array(d['NORMAL']).reshape(-1, 3) @ M[:3, :3].T).astype(F); uv = np.array(d['TEXCOORD_0'], F).reshape(-1, 2); rig = make_rig(f'{wd}/Nelia.skel.json'); tn = tangents(d, M)
    W = np.zeros((len(v), len(rig.names)), F); J = np.array(d['JOINTS_0'], int).reshape(-1, 4); w4 = np.array(d['WEIGHTS_0'], F).reshape(-1, 4); jm = np.array([rig.names.index(k) for k in d['joints']])
    for k in range(4): np.add.at(W, (np.arange(len(v)), jm[J[:, k]]), w4[:, k])
    tex = np.asarray(Image.open(f'{wd}/Nelia.color.png').convert('RGB'), F) / 255; nrm = np.asarray(Image.open(f'{wd}/Nelia.normal.png').convert('RGB').resize((2048, 2048)), F) / 255; S = 2048

    old = f'{wd}/Nelia.orig.png'; ctex = np.asarray(Image.open(old).convert('RGB'), F) / 255 if os.path.exists(old) else tex.copy()    # repaint.py keeps the old painting: it tells the materials apart

    # ---- what is which: mean colour per triangle
    tri = np.full((S, S), -1, np.int32); bar = np.zeros((S, S, 3), F); raster((uv * S).astype(F), f, S, S, tri, bar); t = tri[tri >= 0]; px = ctex[tri >= 0]
    mag = (px[:, 0] > .35) & (px[:, 2] > .35) & (px[:, 1] < .75 * np.minimum(px[:, 0], px[:, 2])); cnt = np.maximum(np.bincount(t, minlength=len(f)), 1)
    frac = np.bincount(t, mag, len(f)) / cnt; cy = v[f].mean(1); frac0 = np.where(cy[:, 1] > 1.21, 0, frac); frac[(cy[:, 1] > 1.21) ] = 0; mean = np.stack([np.bincount(t, px[:, i], len(f)) / cnt for i in range(3)], 1); cen = v[f].mean(1)
    cloth = frac > .5; fm = np.zeros((S, S), bool); fm[tri >= 0] = mag & (frac0[t] < .30)                      # stray magenta on non-cloth
    fm = binary_dilation(fm, iterations=2) & (tri >= 0); fm[tri >= 0] &= ~cloth[t]; good = np.zeros((S, S), bool); good[tri >= 0] = ~cloth[t]; good &= ~fm
    lock = (mean[:, 2] < .50 * mean[:, 0]) & (cen[:, 1] > 1.21) & ~((cen[:, 2] > .07) & (np.abs(cen[:, 0]) < .10) & (cen[:, 1] < 1.42)); pink = np.zeros((S, S), bool); pink[tri >= 0] = lock[t] & (px[:, 2] > .52 * px[:, 0]) & (px[:, 2] > .80 * px[:, 1]); pink = binary_dilation(pink, iterations=3) & (tri >= 0); fm |= pink; good &= ~pink; print('pink in the hair', int(pink.sum()))
    ind = distance_transform_edt(~good, return_distances=False, return_indices=True); tex = tex.copy(); tex[fm] = tex[ind[0][fm], ind[1][fm]]; print('cleaned texels', int(fm.sum()))

    # ---- face: flood fill over the skin surface, from the nose tip
    key = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].reshape(-1); wf = key[f]; fn = norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    hair = (mean[:, 2] < .36 * mean[:, 0]) & (mean[:, 0] > .30); ax, ay = np.abs(cen[:, 0]), cen[:, 1]
    features = ((ax > .028) & (ax < .100) & (np.abs(ay - 1.339) < .030)) | ((ax > .024) & (ax < .096) & (np.abs(ay - 1.3985) < .013)) | ((ax < .034) & (np.abs(ay - 1.285) < .022)) | ((ax < .05) & (np.abs(ay - 1.2525) < .02))
    box = (ax < .114) & (ay > 1.200) & (ay < 1.478) & (cen[:, 2] > .070) & (fn[:, 2] > -.45) & (~hair | features & (cen[:, 2] < .205 - 4.2 * ax ** 2 + .012))
    edge = {}; [edge.setdefault(tuple(sorted((a, b))), []).append(i) for i, q in enumerate(wf) for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0]))]
    seed = np.argmin(np.linalg.norm(cen - [0, 1.25, .20], axis=1) + 9 * ~box); face = np.zeros(len(f), bool); st = [seed]; face[seed] = True
    while st:
        i = st.pop()
        for a, b in ((0, 1), (1, 2), (2, 0)):
            for k in edge[tuple(sorted((wf[i][a], wf[i][b])))]:
                if box[k] and not face[k]: face[k] = True; st.append(k)
    # skin the flood missed or caught by mistake: judge by distance to a smooth, symmetric face surface
    basis = lambda x, y: np.stack([(np.abs(x) / .1) ** i * ((y - 1.33) / .1) ** j for i in (0, 2, 4) for j in range(5) if i + j < 7], -1)
    core = face & (ax < .10) & ~((ax < .034) & (np.abs(ay - 1.295) < .04)); area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); wt = area * core
    for _ in range(8): A0 = basis(cen[:, 0], ay); sw_ = np.sqrt(wt)[:, None]; k0 = np.linalg.lstsq(A0 * sw_, cen[:, 2] * sw_[:, 0], rcond=None)[0]; res = cen[:, 2] - A0 @ k0; wt = area * core / (1 + (res / .004) ** 2) ** 2
    nose = (ax < .036) & (np.abs(ay - 1.295) < .05); skinny = ~hair | features; face = box & skinny & ((np.abs(res) < .0085) | (ax < .036) & (ay > 1.215) & (ay < 1.41) & (np.abs(res) < .05) | ((ay < 1.27) & face) | ((ax > .085) & face & (res < .008)))
    face &= (fn[:, 2] > .42) | (ax < .055); face &= (fn[:, 2] > .30) | (ay > 1.235)                                   # the underside of the chin stays
    face |= (ax < .046) & (ay > 1.245) & (ay < 1.37) & (cen[:, 2] > .125)                                # every shell of the nose
    poly = lambda x, y: basis(x, y) @ k0; print('face triangles', int(face.sum()))
    nx, ny = int((X1 - X0) * PX), int((Y1 - Y0) * PX); gx, gy = X0 + (np.arange(nx) + .5) / PX, Y1 - (np.arange(ny) + .5) / PX; GX, GY = np.meshgrid(gx, gy)
    m = trimesh.Trimesh(v, f[face], process=False); o = np.stack([GX.ravel(), GY.ravel(), np.full(GX.size, .5)], 1); loc, ri, ti = m.ray.intersects_location(o, np.tile([0, 0, -1.], (len(o), 1)), multiple_hits=False)
    Z = np.full(GX.size, np.nan); Z[ri] = loc[:, 2]; C = np.zeros((GX.size, 3), F); bc = trimesh.triangles.points_to_barycentric(m.triangles[ti], loc); q = (uv[f[face][ti]] * bc[..., None]).sum(1) * S - .5
    qi = np.floor(q).astype(int); fr = (q - qi).astype(F); g = lambda a, b, tex=tex: tex[np.clip(qi[:, 1] + b, 0, S - 1), np.clip(qi[:, 0] + a, 0, S - 1)]
    C[ri] = (g(0, 0) * ((1 - fr[:, 0]) * (1 - fr[:, 1]))[:, None] + g(1, 0) * (fr[:, 0] * (1 - fr[:, 1]))[:, None] + g(0, 1) * ((1 - fr[:, 0]) * fr[:, 1])[:, None] + g(1, 1) * (fr[:, 0] * fr[:, 1])[:, None])
    C0 = np.zeros((GX.size, 3), F); C0[ri] = g(0, 0, ctex); C0 = C0.reshape(ny, nx, 3)
    Z = Z.reshape(ny, nx); C = C.reshape(ny, nx, 3); cover = ~np.isnan(Z); hole = (cover & cover[:, ::-1])
    clean = cover & (GX > 0) & ~((C0[..., 2] < .36 * C0[..., 0]) & (np.abs(GY - 1.2525) > .015) & ((np.abs(GY - 1.285) > .02) | (GX > .03))); src = np.where((GX > 0)[..., None] & cover[..., None], C, C[:, ::-1])   # left half is the clean one
    have = np.where(GX > 0, clean, clean[:, ::-1]); src = np.where(GX[..., None] > 0, C, C[:, ::-1]); own = cover & ~((C0[..., 2] < .36 * C0[..., 0]) & (GY > 1.27)); eyes_brows = ((np.abs(GX) > .026) & (GY > 1.309) & (GY < 1.375)) | ((np.abs(GX) > .022) & (GY > 1.381) & (GY < 1.413)); base_ok = have & ~eyes_brows
    i2 = distance_transform_edt(~base_ok, return_distances=False, return_indices=True); skin = src[tuple(i2)]; sm = np.stack([gaussian_filter(skin[..., k], 9) for k in range(3)], -1); near = gaussian_filter((~base_ok).astype(F), 3)[..., None]; near = np.clip(near * 1.6, 0, 1)
    mir = src[tuple(distance_transform_edt(~(have | eyes_brows & np.where(GX > 0, cover, cover[:, ::-1])), return_distances=False, return_indices=True))].astype(F)                          # the old painting, its clean half on both sides
    m_ = gaussian_filter(((GX < -.004) & (np.abs(GY - 1.352) < .068) | ~own | (np.abs(GX) < .05) & (np.abs(GY - 1.31) < .05)).astype(F), 6)[..., None]; col = mix(np.where(own[..., None], C, mir), mir, np.clip(m_ * 1.5, 0, 1)).astype(F)   # own paint everywhere but around the damaged eye
    zi = distance_transform_edt(~cover, return_distances=False, return_indices=True); PZ = poly(GX, GY); Zf = (Z - PZ)[tuple(zi)] * np.exp(-distance_transform_edt(~cover) / (.02 * PX)) + PZ; Zs = np.where(GX < 0, Zf[:, ::-1], Zf); both = cover & cover[:, ::-1]; mr = np.clip(distance_transform_edt(both) / (.030 * PX), 0, 1); mr = mr * mr * (3 - 2 * mr); Zs = Zf + (Zs - Zf) * mr; Zs = gaussian_filter(Zs, 9) * .3 + gaussian_filter(Zs, 24) * .7 * step(.03, .06, np.abs(GX)) + gaussian_filter(Zs, 9) * .7 * (1 - step(.03, .06, np.abs(GX)))
    # past the border the grid dives under the old skin instead of hovering in front of it
    side = ~face & ~hair & (fn[:, 2] > .02) & (cen[:, 2] > .03) & (ax < .13); m2 = trimesh.Trimesh(v, f[side], process=False); l2, r2, t2 = m2.ray.intersects_location(o, np.tile([0, 0, -1.], (len(o), 1)), multiple_hits=False); Zo = np.full(GX.size, np.nan); Zo[r2] = l2[:, 2]; Zo = Zo.reshape(ny, nx); past = ~cover & ~np.isnan(Zo) & (Zo < Zf + .002) & (Zo > Zf - .012)
    # shading: the old smooth normals at the border, the new surface's own further in
    No = np.zeros((GX.size, 3), F); fo = np.nonzero(face)[0]
    def lit(tr, b):                                                                               # normal including the old normal map: without it the border shows as an edge
        b = b[..., None]; n0, t0 = norm((n[f[tr]] * b).sum(1)), (tn[f[tr]] * b).sum(1); u = (uv[f[tr]] * b).sum(1) * S; q = nrm[np.clip(u[:, 1].astype(int), 0, S - 1), np.clip(u[:, 0].astype(int), 0, S - 1)] * 2 - 1
        t1 = norm(t0[:, :3]); return norm(t1 * q[:, :1] + np.cross(n0, t1) * np.sign(t0[:, 3:]) * q[:, 1:2] + n0 * q[:, 2:])
    No[r2] = lit(np.nonzero(side)[0][t2], trimesh.triangles.points_to_barycentric(m2.triangles[t2], l2)); No[~past.ravel()] = 0; No[ri] = lit(fo[ti], bc); No = No.reshape(ny, nx, 3); i4 = distance_transform_edt(np.abs(No).sum(-1) < .1, return_distances=False, return_indices=True); No = norm(np.stack([gaussian_filter(No[tuple(i4)][..., k], 5) for k in range(3)], -1))
    Zg = gaussian_filter(Zs, 4); dy, dx = np.gradient(Zg, 1 / PX); Ng = norm(np.stack([-dx, dy, np.ones_like(dx)], -1)); wn = np.clip(distance_transform_edt(cover) / (.016 * PX), 0, 1); wn = (wn * wn * (3 - 2 * wn))[..., None]; Ng = norm(No * (1 - wn) + Ng * wn); NI = RGI((gy[::-1], gx), Ng[::-1], bounds_error=False, fill_value=None)
    # its colour fades into the old skin's colour towards the border
    q = (uv[f[side][t2]] * trimesh.triangles.points_to_barycentric(m2.triangles[t2], l2)[..., None]).sum(1) * S; O = np.zeros((GX.size, 3), F); O0 = O.copy(); O0[r2] = ctex[np.clip(q[:, 1].astype(int), 0, S - 1), np.clip(q[:, 0].astype(int), 0, S - 1)]; O0 = O0.reshape(ny, nx, 3); O[r2] = tex[np.clip(q[:, 1].astype(int), 0, S - 1), np.clip(q[:, 0].astype(int), 0, S - 1)]; O = O.reshape(ny, nx, 3); okc = past & (O0[..., 2] > .36 * O0[..., 0])
    i3 = distance_transform_edt(~okc, return_distances=False, return_indices=True); O = O[tuple(i3)]; O = np.stack([gaussian_filter(O[..., k], 14) for k in range(3)], -1); fade = np.exp(-(distance_transform_edt(~okc) / (.011 * PX)) ** 2) * step(.066, .080, np.abs(GX) + .25 * np.clip(1.30 - GY, 0, 1)) * (1 - step(1.345, 1.365, GY)); fade = gaussian_filter(fade, 5) * ~eyes_brows; col = mix(col, O, fade[..., None]).astype(F)
    rim = np.clip(distance_transform_edt(cover) / (.007 * PX), 0, 1); Zs = np.where(cover, Zf * (1 - rim) + Zs * rim, np.where(past, np.clip(Zo, Zf - .014, Zf), Zf)); H = RGI((gy[::-1], gx), Zs[::-1], bounds_error=False, fill_value=None)
    keepmask = binary_dilation(cover, iterations=int(.0012 * PX)) | binary_dilation(cover, iterations=int(.0095 * PX)) & binary_dilation(past, iterations=3); K = RGI((gy[::-1], gx), keepmask[::-1].astype(float), bounds_error=False, fill_value=0)

    TH = S + 960; fuv = lambda p: np.stack([(p[:, 0] - X0) * PX / S, (S + (Y1 - p[:, 1]) * PX) / TH], 1)

    def jaw(p, lower_lip=None):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; k = MY(x) - y; insd = 1 - step(MW - .008, MW, x); sharp = (k > 1e-6).astype(F) if lower_lip is None else lower_lip
        return (1 - step(.038, .092, x)) * step(.055, .135, z) * mix(step(0, .034, k), sharp, insd)
    ix = rig.names.index

    # ---- lids: rows lie together on the upper lash line and spread over the eye when the bone moves
    LV, LF, LU, LW, LN = [], [], [], [], []; drop = np.array([0, -.052, -.004]); sw = (int(.75 * S), S + 40, 420, 300)                                            # swatch in the strip
    for sg in (-1, 1):
        nx_, nr = 19, 9; x = np.linspace(.0315, .0965, nx_); top, bot = upper(x) + .0012, lower(x) - .0006; base = len(LV)
        for j in range(nr):
            u = j / (nr - 1); y = top + (bot - top) * u; z = H((y, sg * x)) + (.0022 if j else -.0025) + .0016 * np.sin(np.pi * (x - .0315) / .067) * np.sin(np.pi * u); wj = u * (top - bot) / .0525
            for i in range(nx_): LV.append(np.array([sg * x[i], y[i], z[i]]) - wj[i] * drop); LW.append(wj[i]); LU.append([(sw[0] + 10 + 400 * i / (nx_ - 1)) / S, (sw[1] + 8 + 280 * u) / TH]); LN.append(norm(np.array([sg * (x[i] - .055) * 9, .25 - .5 * u, 1.])))
        for j in range(nr - 1):
            for i in range(nx_ - 1): a, b, c, e = base + j * nx_ + i, base + j * nx_ + i + 1, base + (j + 1) * nx_ + i + 1, base + (j + 1) * nx_ + i; LF += [[a, c, b], [a, e, c]] if sg > 0 else [[a, b, c], [a, c, e]]
    LV = np.array(LV); lw = np.zeros((len(LV), len(rig.names)), F); lw[:, ix('Lids')] = np.clip(LW, 0, 1); lw[:, ix('Head')] = 1 - lw[:, ix('Lids')]

    # ---- inside of the mouth: dark bag, upper teeth, tongue
    MVx, MF, MU, MWt, MN = [], [], [], [], []; colr = {'bag': (sw[0] + 30, S + 400), 'teeth': (sw[0] + 130, S + 400), 'tongue': (sw[0] + 230, S + 400)}
    def blob(c, r, up, kind, jawed, flip=False):
        b = len(MVx); K1, K2 = 13, 8
        for j in range(K2):
            for i in range(K1):
                a, e = np.pi * i / (K1 - 1), np.pi * (j / (K2 - 1) - .5); q = np.array([np.cos(a) * np.cos(e), np.sin(e), (-1 if flip else 1) * np.sin(a) * np.cos(e)]); p = np.array(c) + q * r; p[2] = min(p[2], float(H((p[1], p[0]))) - .0045); MVx.append(p); MN.append(norm(q * (-1 if flip else 1))); MU.append([colr[kind][0] / S, colr[kind][1] / TH]); MWt.append(jawed(q))
        for j in range(K2 - 1):
            for i in range(K1 - 1): a, bb, cc, dd = b + j * K1 + i, b + j * K1 + i + 1, b + (j + 1) * K1 + i + 1, b + (j + 1) * K1 + i; MF.extend([[a, bb, cc], [a, cc, dd], [a, cc, bb], [a, dd, cc]])
    zc = float(H((1.2503, 0.))) - .0135
    blob((0, 1.2520, zc), (.0385, .0170, .034), 0, 'bag', lambda q: step(.35, -.35, q[1]), True); blob((0, 1.2590, zc - .008), (.025, .0058, .0125), 0, 'teeth', lambda q: 0.); blob((0, 1.2365, zc - .010), (.021, .0060, .014), 0, 'tongue', lambda q: 1.)
    mw = np.zeros((len(MVx), len(rig.names)), F); mw[:, ix('Jaw')] = MWt; mw[:, ix('Head')] = 1 - mw[:, ix('Jaw')]

    # ---- old mesh: jaw below the chin, cape and braid on their own bones
    skinv = np.zeros(len(v), bool); skinv[f[(mean[:, 2] > .42) & (mean[:, 0] > .75) & ~cloth].ravel()] = True; j = jaw(v) * skinv * (v[:, 1] < 1.26) * step(1.165, 1.19, v[:, 1]); W *= (1 - j)[:, None]; W[:, ix('Jaw')] += j
    clv = np.zeros(len(v), bool); clv[f[cloth].ravel()] = True; clv = clv[np.argsort(key, kind='stable')][np.searchsorted(np.sort(key), key)] | clv
    cap = cape_weights(rig, v); bd = rig.pack(v, rig.chain(v, ['Head', 'Braid0', 'Braid1', 'Braid2'], .035))
    clv &= v[:, 1] > .15
    k = clv * step(1.09, 1.01, v[:, 1]) * (step(.02, -.03, v[:, 2]) + (np.abs(v[:, 0]) > .13) * step(.95, .88, v[:, 1])).clip(0, 1)
    hv = np.zeros(len(v), bool); hv[f[~cloth & (cen[:, 1] < 1.22) & (cen[:, 1] > .74) & (cen[:, 2] < -.09) & (np.abs(cen[:, 0]) < .075)].ravel()] = True; k = np.where(hv & (v[:, 2] < -.12), 0, k); W = W * (1 - k)[:, None] + cap * k[:, None]; b = hv * step(1.23, 1.19, v[:, 1]); W = W * (1 - b)[:, None] + bd * b[:, None]; print('cape', int((k > .5).sum()), 'braid', int((b > .5).sum()))
    pv, pn, pw, pf = refine(v, f[face], f[~face], W, key, H, NI, lit_at(n, tn, uv, nrm, f[face]), lambda p, low: jaw(p, low), ix);
    ax_, ay_ = np.meshgrid(np.linspace(-.040, .040, 25), np.linspace(1.268, 1.352, 26)); np_ = np.stack([ax_.ravel(), ay_.ravel()], 1); nn = norm(NI(np_[:, ::-1])); np_ = np.c_[np_, H(np_[:, ::-1])] - nn * .0004; g0 = np.arange(25 * 26).reshape(26, 25); qa, qb, qc, qe = [q.ravel() for q in (g0[:-1, :-1], g0[:-1, 1:], g0[1:, 1:], g0[1:, :-1])]     # the shells of the nose leave gaps: close them from behind
    nw = np.zeros((len(np_), len(rig.names)), F); nw[:, ix('Head')] = 1; nf = np.r_[np.c_[qa, qb, qc], np.c_[qa, qc, qe]]; f = f[~face]
    # Meshy welded cape, braid and boots together: cut the bridges so nothing is stretched
    g = lambda m_: m_[f]; br_ = (g(b) > .5).any(1) & (g(b) < .5).any(1) & (g(v[:, 1]) < 1.12).all(1); lg = (g(k) > .5).any(1) & (g(k) < .3).any(1) & (g(v[:, 1]) < .62).any(1) & ~cloth[~face]; print('bridges', int(br_.sum()), int(lg.sum())); aw = W[:, [ix(a + c) for a in ('Left', 'Right') for c in ('Arm', 'ForeArm', 'Hand')]].sum(1); sl = (g(k) > .3).any(1) & (g(aw) > .35).any(1) & ~cloth[~face]; print('sleeve bridges', int(sl.sum())); f = f[~br_ & ~lg & ~sl]
    # strand that pierced the eye: drop its triangles in front of the right eye
    c = v[f].mean(1); bad = (c[:, 0] < -.040) & (c[:, 0] > -.092) & (c[:, 1] > 1.325) & (c[:, 1] < 1.372) & (c[:, 2] > .12); f = f[~bad]; print('dropped strand triangles', int(bad.sum()))

    # ---- texture strip below the atlas
    T = np.zeros((TH, S, 3), F); T[:S] = tex; T[S:] = hexc('f4b98c'); N = np.zeros((TH, S, 3), F); N[:] = (.5, .5, 1); N[:S] = nrm; T[S:S + ny, :nx] = col
    lid = np.zeros((sw[3], sw[2], 3), F); u = np.linspace(0, 1, sw[3])[:, None, None]; lid[:] = mix(hexc('e9a077')[None, None], hexc('f7bd92')[None, None], np.sin(u * np.pi) ** .8); lid = mix(lid, hexc('2a1409'), step(.86, .93, u) * 1.); T[sw[1]:sw[1] + sw[3], sw[0]:sw[0] + sw[2]] = lid
    for kd, cc in (('bag', '4a1512'), ('teeth', 'f6eee0'), ('tongue', 'c25a55')): x, y = colr[kd]; T[y - 30:y + 30, x - 40:x + 40] = hexc(cc)
    uv2 = uv * [1, S / TH]; blocks = [(v, n, uv2, W, f), (pv, pn, fuv(pv), pw, pf), (np_, nn, fuv(np_), nw, nf), (LV, np.array(LN), np.array(LU), lw, np.array(LF)), (np.array(MVx), np.array(MN), np.array(MU), mw, np.array(MF))]
    out = {k: [] for k in ('pos', 'nor', 'tan', 'uv', 'w', 'idx')}; base = 0
    for a, b, c, e, g3 in blocks: out['pos'].append(a); out['nor'].append(b); out['tan'].append(tn if len(a) == len(v) else flat_tangents(b)); out['uv'].append(c); out['w'].append(e); out['idx'].append(g3 + base); base += len(a)
    mesh = {k: np.concatenate(x) for k, x in out.items()}; used = np.unique(mesh['idx']); mp = np.zeros(base, int); mp[used] = np.arange(len(used)); mesh = {k: (mp[x] if k == 'idx' else x[used]) for k, x in mesh.items()}; print('triangles', len(mesh['idx']))
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); return mesh, b8(T), b8(N), rig, ('shift', drop)
