"""Existing Nelia, repaired: keeps mesh and painting, refines the face in place (nose, right eye, mouth that opens, lids),
hangs cape and braid on their own bones, cuts cape from sleeves and removes stray team colour from hair, skin and leather."""
import json, os, numpy as np, trimesh
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, binary_dilation
from scipy.interpolate import RegularGridInterpolator as RGI, PchipInterpolator
from sdf import F, step, hexc, mix, noise, V, Part, box, cyl, ball, cone, loc, smin, smax
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
from bake import vnormals, raster, norm
import bake as bk, moves as mv, library as lib, drape
from moves import R, base, at, go
from rig import Rig

unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
CAPE_Y = [1.02, .84, .66, .48]

MY = lambda x: 1.2503 + 3.9 * np.minimum(np.abs(x), .045) ** 2      # painted mouth line, measured
MW = .041
PX = 3200                                                           # face pixels per metre
X0, X1, Y0, Y1 = -.122, .122, 1.196, 1.480


def upper(x): a = np.abs(x); return np.interp(a, [.031, .034, .040, .050, .060, .070, .080, .090, .098], [1.334, 1.344, 1.3535, 1.3625, 1.3655, 1.3645, 1.3605, 1.3530, 1.3440])
def lower(x): a = np.abs(x); return np.interp(a, [.031, .034, .040, .050, .060, .070, .080, .088, .094, .098], [1.334, 1.3245, 1.3180, 1.3140, 1.3132, 1.3155, 1.3205, 1.3285, 1.3370, 1.3435])


_both = lambda b, x, y, z: {'Left' + b: V(x, y, z), 'Right' + b: V(-x, y, z)}
J = {'Hips': V(0, .76, .02), 'Spine02': V(0, .85, .02), 'Spine01': V(0, .94, .02), 'Spine': V(0, 1.03, .01), 'neck': V(0, 1.12, -.01), 'Head': V(0, 1.20, -.02), 'cx': 0., 'heel': -.070,      # measured on the mesh
     **_both('Arm', .156, 1.065, .028), **_both('ForeArm', .262, .890, .030), **_both('Hand', .372, .728, .046), **_both('UpLeg', .098, .715, .050), **_both('Leg', .132, .415, .045), **_both('Foot', .187, .105, .015), **_both('ToeBase', .196, .030, .125)}
CURL = unit([-.41, -.91, 0]); PALM = np.array([.91, -.41, 0.])                    # right hand: along the fingers, out of the palm
KNUCKLE, TIP = V(-.424, .637, .060), V(-.442, .597, .060); GRIP = KNUCKLE + PALM * .026 - CURL * .004
HIP, HIPT = V(.208, .768, .095), V(.240, .310, .025)                          # mouth and tip of the scabbard


def make_rig(file):
    r = Rig(file)
    for side, m in mv.SIDES: r.bone(side + 'Fingers', side + 'Hand', KNUCKLE * [-m, 1, 1]); r.bone(side + 'Tips', side + 'Fingers', TIP * [-m, 1, 1])
    r.bone('Sword', 'RightHand', GRIP); r.bone('Hilt', 'Hips', HIP)
    for i in 'LCR':
        x = {'L': .13, 'C': 0, 'R': -.13}[i]
        for j, y in enumerate(CAPE_Y): r.bone(f'Cape{i}{j}', 'Spine' if j == 0 else f'Cape{i}{j-1}', (x * (1 + .12 * j), y, -.085 - .024 * j + (.03 if x else 0)))
    for j, (y, z) in enumerate(((1.225, -.155), (1.12, -.187), (1.02, -.197))): r.bone(f'Braid{j}', 'Head' if j == 0 else f'Braid{j-1}', (0, y, z))
    r.bone('Jaw', 'Head', (0, 1.285, .010)); r.bone('Lids', 'Head', (0, 1.338, .083))
    import face; face.bones(r)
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


def sword(q):
    """x along the blade, y towards the edge, origin in the middle of the grip."""
    x, y, z = q[..., 0], q[..., 1], q[..., 2]; w = .0205 * np.clip((.500 - x) / .10, 0, 1) ** .6; w = np.where(x < .40, .0205 + .002 * (.4 - x), w)
    blade = np.maximum(np.maximum(np.abs(z) * 1.0 + np.abs(y) * .30 - w * .30, np.abs(y) - w), np.maximum(.045 - x, x - .5)) * .9
    guard = np.minimum(box(q, (.050, 0, 0), (.008, .058, .009), .005), np.minimum(ball(q, (.052, .060, 0), .0125), ball(q, (.052, -.060, 0), .0125))); grip = cyl(q, (-.048, 0, 0), (.048, 0, 0), .0115 + .0008 * np.sin(x * 700), .002)
    return np.minimum(np.minimum(blade, smin(guard, box(q, (.056, 0, 0), (.006, .016, .012), .004), .006)), np.minimum(grip, ball(q, (-.060, 0, 0), .0185)))
def sword_col(q, n):
    x, y = q[:, 0], np.abs(q[:, 1]); steel = mix(hexc('9aa3ad')[None], hexc('d9e0e6')[None], step(.010, .019, y)[:, None]) * (.92 + .08 * n[:, 2:3]); steel = mix(steel, hexc('6d7681')[None], (step(.0035, .002, y) * step(.36, .33, x) * .7)[:, None]); gold = np.repeat(hexc('c9973a')[None], len(q), 0) * (.85 + .25 * n[:, 2:3]); wrap = hexc('5a2f1c')[None] * (.85 + .25 * np.sin(x * 700))[:, None]
    return np.where((x > .066)[:, None], steel, np.where((np.abs(x) < .042)[:, None], wrap, gold)).astype(F)


def props(r):
    X = base((0, 0, 1), CURL).astype(F); d = HIPT - HIP; X2 = base(d, (0, 0, 1)).astype(F); o2 = HIP - unit(d) * .062
    inh = lambda p: (np.asarray(p, F) - GRIP.astype(F)) @ X; ath = lambda p: (np.asarray(p, F) - o2.astype(F)) @ X2; L = float(np.linalg.norm(d))
    def scab(p):
        q = ath(p) - np.array([.062, 0, 0], F); x, y, z = q[..., 0], q[..., 1], q[..., 2]; w = .027 - .010 * np.clip((x - L + .07) / .07, 0, 1) ** 2; b = np.maximum(np.hypot(z * 1.9, y) - w, np.maximum(-x, x - L)) * .6; ring = lambda a, h, e: np.maximum(np.hypot(z * 1.75, y) - w - e, np.abs(x - a) - h) * .6
        return np.minimum(np.minimum(b, ring(.016, .016, .0035)), np.minimum(ring(L - .035, .035, .0025), ring(.095, .010, .004)))
    def scab_col(p, n):
        x = ath(p)[:, 0] - .062; g = (x < .033) | (x > L - .071); q = ath(p); mouth = (x < .0025) & (np.hypot(q[:, 2] * 1.9, q[:, 1]) < .0225); return np.where(mouth[:, None], hexc('150b07')[None], np.where(g[:, None], hexc('c9973a')[None] * (.85 + .2 * n[:, 1:2]), np.where((np.abs(x - .095) < .011)[:, None], hexc('3a1d10')[None], hexc('5e3019')[None] * (.92 + .16 * noise(p, 60, 3))[:, None]))).astype(F)
    hilt = lambda p: np.maximum(sword(ath(p)), ath(p)[..., 0] - .075); lo = lambda a, b, e: (tuple(np.minimum(a, b) - e), tuple(np.maximum(a, b) + e)); u = unit(d)
    P = [Part('sword', *lo(GRIP + V(0, 0, -.085), GRIP + V(0, 0, .51), V(.045, .075, .004)), .0016, lambda p: sword(inh(p)), lambda p, n: sword_col(inh(p), n @ X), r.one('Sword'), tris=620, game=120, gloss=.4),
         Part('hilt', *lo(o2 - u * .085, o2 + u * .08, V(.045, .045, .080)), .0016, hilt, lambda p, n: sword_col(ath(p), n @ X2), r.one('Hilt'), tris=420, game=80, gloss=.4), Part('scabbard', *lo(HIP, HIPT, V(.04, .02, .045)), .0020, scab, scab_col, r.one('Hips'), tris=420, game=90)]
    for p, k in zip(P, ('Sword', 'Hilt', None)): p.prop = k
    return P


def sleeves(r, white, skin):
    """The old sleeves were open shreds without a back. New ones: tapered, wrinkled, with a rolled cuff, and an elbow below."""
    out = []
    for side, m in mv.SIDES:
        sh, el, wr = [J[side + b].astype(F) for b in ('Arm', 'ForeArm', 'Hand')]; L = float(np.linalg.norm(el - sh)); X = base(el - sh, (0, 0, 1)).astype(F); E = L - .012
        def tubef(p, X=X, sh=sh, L=L, E=E):
            q = (p - sh) @ X; t, a = q[..., 0], np.arctan2(q[..., 2], q[..., 1]); rr = np.hypot(q[..., 1] / 1.06, q[..., 2]); w = np.interp(t, [-.02, .02, .07, E - .05, E], [.018, .029, .049, .0545, .053]) + .0022 * np.sin(t * 95 + 1.6 * np.sin(a * 2 + 1)) * np.clip((E - .045 - t) / .03, 0, 1) + .0014 * np.sin(a * 5 + t * 40)
            d = np.maximum(rr - w, np.maximum(-.02 - t, t - E)); roll = lambda c, h, e: np.maximum(np.abs(rr - .053 - e) - .0065, np.abs(t - c - .003 * np.sin(a + 1)) - h) - .0035
            return smin(smin(d, roll(E - .020, .012, .0050), .006), roll(E - .042, .008, .0025), .006) * .8
        def wt(p, X=X, sh=sh, L=L, side=side): t = (p - sh) @ X[:, 0]; s_ = step(.035, -.045, t); e = step(L - .045, L + .02, t) * .30; return r.pack(p, {'Spine': s_, side + 'Arm': (1 - s_) * (1 - e), side + 'ForeArm': (1 - s_) * e})
        def col(p, n, X=X, sh=sh, E=E): t = (p - sh) @ X[:, 0]; c = np.repeat(white[None], len(p), 0) * (.965 + .07 * noise(p, 22, 4))[:, None]; return (c * (1 - .16 * np.exp(-((t - E + .031) / .0035) ** 2) - .14 * np.exp(-((t - E + .053) / .004) ** 2))[:, None]).astype(F)
        lo, hi = np.minimum(sh, el) - .085, np.maximum(sh, el) + .085; out.append(Part(side + 'Sleeve', tuple(lo), tuple(hi), .0030, tubef, col, wt, tris=900, game=150, uv=.55, detail=lambda p: .0004 * noise(p, 260, 5)))
        f_ = unit(wr - el).astype(F); u_ = X[:, 0]; joint = lambda p, el=el, f_=f_, u_=u_: smin(cone(p, el - u_ * .035, el, .037, .0375), cone(p, el, el + f_ * .085, .0375, .0345), .006)
        def wj(p, el=el, b=unit(unit(wr - el) + unit(el - sh)), side=side): e = step(-.028, .028, (p - el) @ b); return r.pack(p, {side + 'Arm': 1 - e, side + 'ForeArm': e})
        out.append(Part(side + 'Elbow', tuple(el - .135), tuple(el + .135), .0030, joint, lambda p, n: np.repeat(skin[None], len(p), 0).astype(F), wj, tris=260, game=60, uv=.4))
    for side, m in mv.SIDES: sa, sb = V(.098 * m, 1.030, .024), V(.146 * m, 1.054, .028); out.append(Part(side + 'Yoke', tuple(np.minimum(sa, sb) - .06), tuple(np.maximum(sa, sb) + .06), .0035, lambda p, sa=sa, sb=sb: cone(p, sa, sb, .046, .036), lambda p, n: np.repeat(white[None], len(p), 0).astype(F), r.one('Spine'), tris=120, game=60, uv=.4))          # shirt between vest and sleeve, seen when the arms go up
    for p in out: p.prop = p.name            # shaded on their own
    return out


FIST = {'Right': (66, 84), 'Left': (72, 88)}; LOOSE = {'Right': (16, 20), 'Left': (16, 20)}
def motion(sk, name, v, W, names):
    rest = lambda side, m, b=0: dict(up=R(-3 + b, 0, -m * 7), bend=15 - b)
    if name == 'idle': return *lib.play(J, 'idle', floor=mv.floor_of(v, W, names), loop=1., amount=.4), LOOSE
    if name == 'talk':                                                 # stands as in idle, sways there and back, nods with the words, one hand explains a little
        T0, P0 = lib.play(J, 'idle', floor=mv.floor_of(v, W, names), loop=1., amount=.4); n = 90; T = np.linspace(0, 3., n + 1); out = []
        for t in T: a = 2 * np.pi * t / 3; out.append(talking(P0[int(round(24 * (1 - np.cos(a))))], t / 3))
        return T, out, LOOSE
    if name == 'walk': return *lib.play(J, 'walk', floor=mv.floor_of(v, W, names), calm=1.), LOOSE
    if name == 'run': return *lib.play(J, 'run', floor=mv.floor_of(v, W, names)), dict(Right=(50, 60), Left=(50, 60))
    if name == 'cheer': return *lib.play(J, 'cheer', floor=mv.floor_of(v, W, names)), LOOSE
    if name == 'attack': return *lib.play(J, 'attack', hold=lambda b, e: base(b, e) @ base((0, 0, 1), CURL).T, floor=mv.floor_of(v, W, names)), FIST
    if name == 'die':
        fl = mv.floor_of(v, W, names, 3); T, P = lib.play(J, 'die', floor=fl, loop=0, lie=True); return T, [settle(q, fl, step(1.85, 2.45, t)) for t, q in zip(T, P)], LOOSE
    return *mv.retarget(sk, J, name, mv.floor_of(v, W, names)), LOOSE


def talking(q, p):
    q = dict(q); w = lambda f, o=0.: np.sin(2 * np.pi * (f * p + o)); c = go(q['Head'], J['Head']); q['Head'] = at(R(1.6 * w(2, .1) + 1.1 * w(5), 3.2 * w(1, .2), 1.8 * w(1) + .8 * w(3)), c, c) @ q['Head']
    k = np.clip(np.sin(np.pi * np.clip((p - .05) / .80, 0, 1)), 0, 1) ** .8; el = go(q['RightForeArm'], J['RightForeArm']); M = at(R(-(34 + 7 * w(4)) * k, 0, -8 * k), el, el); wr = J['RightHand']
    q['RightForeArm'] = M @ q['RightForeArm']; q['RightHand'] = M @ q['RightHand']; e = go(q['RightHand'], wr); q['RightHand'] = at(R(-8 * k, -20 * k, 0), e, e) @ q['RightHand']; return q


def settle(q, floor, k):
    """Lets both legs sink to the ground once the figure has fallen: her big head props the body up."""
    if k <= 0: return q
    q = dict(q)
    for side, m in mv.SIDES:
        H, A, Z = [go(q[side + b], J[side + c]) for b, c in (('UpLeg', 'UpLeg'), ('Foot', 'Foot'), ('ToeBase', 'ToeBase'))]; low = max(min(A[1] - .10, Z[1] - .05), 0); d = A - H; ax = np.cross(d, [0, -1., 0]); ax /= max(np.linalg.norm(ax), 1e-6); M = at(Ro.from_rotvec(ax * k * np.arctan2(low, np.linalg.norm(d))).as_matrix(), H, H)
        for b in ('UpLeg', 'Leg', 'Foot', 'ToeBase'): q[side + b] = M @ q[side + b]
    y = floor(q); up = np.eye(4); up[1, 3] = -y; return {b: up @ M if b not in ('miss', 'Armature') else M for b, M in q.items()}


def fingers(D, curl):
    """Extra bones of the hands for a run of poses."""
    out = {}
    for side, m in mv.SIDES:
        f, t = KNUCKLE * [-m, 1, 1], TIP * [-m, 1, 1]; A, B = at(R(0, 0, -m * curl[side][0]), f, f), at(R(0, 0, -m * curl[side][1]), t, t); out[side + 'Fingers'] = D[side + 'Hand'] @ A; out[side + 'Tips'] = D[side + 'Hand'] @ A @ B
    return out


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


def clasp(r, pts):
    """Two round brooches with a bar. pts: (place, direction outwards) of both."""
    fr = [(np.asarray(p, F), base(d, (0, 1, 0)).astype(F)) for p, d in pts]; a, b = fr[0][0], fr[1][0]; mid = (a + b) / 2 + V(0, -.001, .010)
    def one(p, c, X):
        q = (p - c) @ X; h, l = q[..., 0], np.hypot(q[..., 1], q[..., 2]); return smin(smin(smax(l - .0165, np.abs(h) - .0035, .003), np.hypot(l - .0145, h - .0035) - .0028, .002), ball(q, (.0010, 0, 0), .0085), .002)
    bar = lambda p: np.minimum(cone(p, a, mid, .0050, .0046), cone(p, mid, b, .0046, .0050)); disc = lambda p: np.minimum(*[one(p, c, X) for c, X in fr])
    def col(p, n):
        d, e = disc(p), bar(p); l = np.min([np.hypot(*((p - c) @ X)[:, 1:].T) for c, X in fr], 0); gold = mix(hexc('8d5a1c')[None], hexc('d9a53f')[None], np.clip(step(.0122, .0140, l) + step(.0088, .0070, l), 0, 1)[:, None]) * (.92 + .14 * n[:, 1:2]); return np.where((d < e)[:, None], gold, hexc('8a4a22')[None] * (.92 + .2 * n[:, 1:2])).astype(F)
    lo, hi = np.minimum(a, b) - .026, np.maximum(a, b) + .026; hi[2] += .012; P = Part('clasp', tuple(lo), tuple(hi), .0011, lambda p: np.minimum(disc(p), bar(p)), col, r.one('Spine'), tris=700, game=150, uv=1.3); P.prop = 'clasp'; return P


def cape_part(rig, p, idx=None):
    """Weights of the hanging cape and of the piece over the shoulders, which follows the sleeve beneath it."""
    ix = rig.names.index; x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; k = step(1.09, 1.01, y) * (step(.02, -.03, z) + (x > .13) * step(.95, .88, y)).clip(0, 1); W = np.zeros((len(p), len(rig.names)), F); t = step(J['Spine'][1] - .055, J['Spine'][1] + .055, y) * step(-.02, .03, z) + 1 - step(-.02, .03, z); W[:, ix('Spine')] = (1 - k) * t; W[:, ix('Spine01')] = (1 - k) * (1 - t); W += cape_weights(rig, p) * k[:, None]
    for side, m in mv.SIDES:
        sh, el = J[side + 'Arm'], J[side + 'ForeArm']; L = np.linalg.norm(el - sh); d = (el - sh) / L; t = (p - sh) @ d; a = np.linalg.norm(p - sh - np.clip(t, 0, L)[:, None] * d, axis=1); w = step(ARM[1], ARM[0], a) * step(-.06, .02, t) * np.where(z > el[2], step(.13, .20, x), 1) * (p[:, 0] * m > 0); s_ = step(.035, -.045, t)
        if idx is not None:
            core = step(.088, .074, a) * step(-.02, .03, t) * step(.15, .20, x) * (p[:, 0] * m > 0); w0 = w; nb = np.r_[idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]]; nb = np.r_[nb, nb[:, ::-1]]; cn = np.maximum(np.bincount(nb[:, 0], minlength=len(p)), 1)
            for _ in range(30): w = np.maximum(w * .5 + .5 * np.bincount(nb[:, 0], w[nb[:, 1]], len(p)) / cn, core)
        w = w * (1 - step(0, .04, z) * (1 - step(.105, .175, x))); W *= (1 - w)[:, None]; W[:, ix('Spine')] += w * s_; W[:, ix(side + 'Arm')] += w * (1 - s_)
    return W


ARM = (.080, .160)                                              # cloth this close to the arm moves with it, further out it hangs


def make(wd):
    d = json.load(open(f'{wd}/Nelia.near.json')); M = np.array(d['toWorld']).reshape(4, 4).T; v = (np.array(d['POSITION']).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(F); f = np.array(d['idx']).reshape(-1, 3)
    n = norm(np.array(d['NORMAL']).reshape(-1, 3) @ M[:3, :3].T).astype(F); uv = np.array(d['TEXCOORD_0'], F).reshape(-1, 2); rig = make_rig(f'{wd}/Nelia.skel.json'); tn = tangents(d, M)
    W = np.zeros((len(v), len(rig.names)), F); j4 = np.array(d['JOINTS_0'], int).reshape(-1, 4); w4 = np.array(d['WEIGHTS_0'], F).reshape(-1, 4); jm = np.array([rig.names.index(k) for k in d['joints']])
    for k in range(4): np.add.at(W, (np.arange(len(v)), jm[j4[:, k]]), w4[:, k])
    tex = np.asarray(Image.open(f'{wd}/Nelia.color.png').convert('RGB'), F) / 255; nrm = np.asarray(Image.open(f'{wd}/Nelia.normal.png').convert('RGB').resize((2048, 2048)), F) / 255; S = 2048

    old = f'{wd}/Nelia.orig.png'; ctex = np.asarray(Image.open(old).convert('RGB'), F) / 255 if os.path.exists(old) else tex.copy()    # repaint.py keeps the old painting: it tells the materials apart

    # ---- what is which: mean colour per triangle
    tri = np.full((S, S), -1, np.int32); bar = np.zeros((S, S, 3), F); raster((uv * S).astype(F), f, S, S, tri, bar); t = tri[tri >= 0]; px = ctex[tri >= 0]
    mag = (px[:, 0] > .35) & (px[:, 2] > .35) & (px[:, 1] < .75 * np.minimum(px[:, 0], px[:, 2])); cnt = np.maximum(np.bincount(t, minlength=len(f)), 1)
    frac = np.bincount(t, mag, len(f)) / cnt; cy = v[f].mean(1); frac0 = np.where(cy[:, 1] > 1.21, 0, frac); frac[(cy[:, 1] > 1.21) ] = 0; mean = np.stack([np.bincount(t, px[:, i], len(f)) / cnt for i in range(3)], 1); cen = v[f].mean(1)
    cloth = (frac > .5) & ~((np.abs(cy[:, 0]) < .05) & (cy[:, 2] < -.17) & (cy[:, 1] > .88) & (cy[:, 1] < .98)); fm = np.zeros((S, S), bool); fm[tri >= 0] = mag & ((frac0[t] < .30) | (cy[t, 1] > 1.21))                      # stray magenta on non-cloth
    fm = binary_dilation(fm, iterations=2) & (tri >= 0); fm[tri >= 0] &= ~cloth[t]; good = np.zeros((S, S), bool); good[tri >= 0] = ~cloth[t]; good &= ~fm
    fz = np.zeros((S, S), bool); fz[tri >= 0] = cloth[t]; pure = np.zeros((S, S), bool); pure[tri >= 0] = cloth[t] & (np.minimum(px[:, 0], px[:, 2]) - px[:, 1] > .42) & (px[:, 2] > .8 * px[:, 0]); odd = fz & ~pure; odd = fz & binary_dilation(odd, iterations=2); inp = distance_transform_edt(~(fz & ~odd), return_distances=False, return_indices=True); tex = tex.copy(); tex[odd] = tex[inp[0][odd], inp[1][odd]]; print('odd colours on the cloth', int(odd.sum())); tie = (cen[:, 2] < -.12) & (cen[:, 1] > .88) & (cen[:, 1] < .98); viol = np.zeros((S, S), bool); viol[tri >= 0] = ~cloth[t] & ~tie[t] & (px[:, 2] > px[:, 1] + .015); chest_ = (cen[:, 1] > 1.082) & (cen[:, 1] < 1.20) & (cen[:, 2] > .02) & ~cloth & ((mean[:, 0] > .7) & (mean[:, 2] > .42 * mean[:, 0]) | (np.abs(cen[:, 0]) < .065) & (cen[:, 2] > .07) & (cen[:, 1] < 1.17)); viol[tri >= 0] |= chest_[t] & ((px[:, 2] > .66 * px[:, 0]) | (px[:, 0] < .80) | (px[:, 1] < .64)); viol = binary_dilation(viol, iterations=2) & (tri >= 0); viol[tri >= 0] &= ~cloth[t]; fm |= viol; good &= ~viol; print('violet on skin, hair, leather', int(viol.sum()))
    lock = (mean[:, 2] < .50 * mean[:, 0]) & (cen[:, 1] > 1.21) & ~((cen[:, 2] > .07) & (np.abs(cen[:, 0]) < .10) & (cen[:, 1] < 1.42)); pink = np.zeros((S, S), bool); pink[tri >= 0] = lock[t] & (px[:, 2] > .52 * px[:, 0]) & (px[:, 2] > .80 * px[:, 1]); pink = binary_dilation(pink, iterations=3) & (tri >= 0); fm |= pink; good &= ~pink; print('pink in the hair', int(pink.sum()))
    ind = distance_transform_edt(~good, return_distances=False, return_indices=True); tex = tex.copy(); tex[fm] = tex[ind[0][fm], ind[1][fm]]; b_ = np.zeros((S, S), bool); b_[tri >= 0] = tie[t] & (px[:, 2] > px[:, 1] + .015); b_ = binary_dilation(b_, iterations=1); lum = tex[b_].max(-1, keepdims=True); tex[b_] = hexc('7c1f24') * (.75 + .4 * np.clip(lum, 0, 1)); gut = distance_transform_edt(tri < 0, return_indices=True); gi = gut[1]; near_g = (tri < 0) & (gut[0] < 10); tex[near_g] = tex[gi[0][near_g], gi[1][near_g]]; print('cleaned texels', int(fm.sum()))

    # ---- cape, sleeves with arms and the body become shells of their own: the generator had welded them together
    kind = np.where(cloth & (cen[:, 1] < 1.21), 1, np.where((mean[:, 0] > .68) & (mean[:, 2] > .36) & (np.abs(cen[:, 0]) > .15) & (cen[:, 1] > .80) & (cen[:, 1] < 1.10), 2, 0)); linen = (kind == 2) & (mean[:, 2] > .56); old_ = (kind == 2) | (kind == 0) & (cen[:, 1] > .92) & (cen[:, 1] < 1.09) & (np.abs(cen[:, 0]) > .085) & (cen[:, 2] < .09) & (mean[:, 0] > .45) & (mean[:, 2] > .56 * mean[:, 0]) | (kind == 0) & (cen[:, 1] > .765) & (cen[:, 1] < 1.10) & (mean[:, 0] > .5) & (((np.abs(cen[:, 0]) > .13) & (mean[:, 2] > .56 * mean[:, 0])) | ((np.abs(cen[:, 0]) > .25) & (mean[:, 2] > .40 * mean[:, 0]) & (mean[:, 0] > .75))); bare = np.median(mean[(kind == 2) & ~linen & (cen[:, 1] < .92)], 0).astype(F); white = np.quantile(mean[linen], .6, axis=0).astype(F); print('sleeve', int(linen.sum()), white.round(2), bare.round(2)); orig = np.nonzero(~old_)[0]; f, kind, mean, cen, cloth = [a[~old_] for a in (f, kind, mean, cen, cloth)]
    q, iv = np.unique(np.c_[f.ravel(), np.repeat(kind, 3)], axis=0, return_inverse=True); f = iv.reshape(-1, 3); shell = q[:, 1]; v, n, uv, W, tn = [a[q[:, 0]] for a in (v, n, uv, W, tn)]

    # ---- face: flood fill over the skin surface, from the nose tip
    key = np.unique(np.c_[np.round(v, 4), np.where(v[:, 1] < 1.12, shell, 0)], axis=0, return_inverse=True)[1].reshape(-1); wf = key[f]; fn = norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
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
        nx_, nr = 19, 9; x = np.linspace(.0315, .0965, nx_); top, bot = upper(x) + .0012, lower(x) - .0018; base = len(LV)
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

    # ---- body and legs along the measured joints; hands with fingers that close
    x_, y_ = np.abs(v[:, 0]), v[:, 1]; ids = [ix(a + b) for a in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand')]; arm = W[:, ids].sum(1); lo = y_ < .80; far = lo & (x_ > .262) & (y_ > .5); arm = np.where(lo, far, arm)
    arm = np.where(~lo & (y_ < 1.10), np.where(shell == 2, np.maximum(arm, step(1.05, .985, y_)), np.where(shell == 1, .62 * step(.10, .20, x_) * step(1.12, 1.03, y_), x_ > .295)), arm); hd = W[:, [ix('Head'), ix('neck')]].sum(1) * (1 - arm) * step(1.09, 1.13, y_)
    A = np.zeros_like(W)
    for side, m in mv.SIDES:
        sh, el, wr = [J[side + b] for b in ('Arm', 'ForeArm', 'Hand')]; q = v[:, 0] * m > 0; a, b = unit(el - sh), unit(wr - el); e = step(-.040, .040, (v - el) @ unit(a + b)); h = step(-.016, .016, (v - wr - b * .035) @ b); g_ = CURL * [-m, 1, 1]; n_ = PALM * [-m, 1, 1]; kn = v - KNUCKLE * [-m, 1, 1]; c = step(-.008, .010, kn @ g_) * (kn @ n_ < .030); t = step(-.006, .008, (v - TIP * [-m, 1, 1]) @ g_)
        for k, z in (('Arm', 1 - e), ('ForeArm', e * (1 - h)), ('Hand', e * h * (1 - c)), ('Fingers', e * h * c * (1 - t)), ('Tips', e * h * c * t)): A[:, ix(side + k)] += arm * q * z
    skirt = np.zeros(len(v), bool); skirt[f[(cen[:, 1] > .60) & (cen[:, 1] < .80) & (np.abs(cen[:, 0]) < .27) & ((mean.min(1) > .5) | (np.abs(cen[:, 0]) > .165) | (cen[:, 1] > .69))].ravel()] = True; skirt = np.isin(key, np.unique(key[skirt])).astype(F)
    hd = np.maximum(hd, step(1.125, 1.165, y_) * (shell != 1) * (1 - arm)); away = step(.050, .066, np.hypot(v[:, 0], v[:, 2] + .012)) * step(1.145, 1.165, y_) * (shell != 1); n1 = np.maximum(step(1.16, 1.21, y_), away) * hd;      # chin and jaw stay with the head
    W = A + mv.body_weights(rig.names, J, v, np.clip(1 - arm - hd, 0, 1), skirt, step, hem=.10, split=.055); W[:, ix('Head')] += n1; W[:, ix('neck')] += hd - n1

    # ---- the hem of the shirt stood off the thighs like a board: lay it closer, and paint the brown scraps of its lining as linen
    hr = (cen[:, 1] > .60) & (cen[:, 1] < .76) & (np.abs(cen[:, 0]) < .25); lin_ = hr & (mean.min(1) > .5); kl = np.unique(key[f[lin_]]); shirt = lin_ | hr & (cen[:, 1] < .715) & (cen[:, 2] > -.06) & np.isin(key[f], kl).any(1) & (mean[:, 0] > .3); pants = (cen[:, 1] > .48) & (cen[:, 1] < .78) & ~shirt & ~np.isin(key[f], kl).any(1) & (np.abs(cen[:, 0]) < .22) & (mean[:, 0] < .72) & (kind == 0); pm = trimesh.Trimesh(v, f[pants], process=False); ps = trimesh.sample.sample_surface(pm, 20000, seed=1)[0]
    sv = np.unique(f[shirt]); sv = np.nonzero(np.isin(key, np.unique(key[sv])))[0]; pd_, pi_ = cKDTree(ps).query(v[sv], 8); pq = ps[pi_].mean(1); dd = np.linalg.norm(v[sv] - pq, axis=1); nd = np.where(dd > .006, .006 + (dd - .006) * .30, dd); mv_ = (v[sv] - pq) * (nd / np.maximum(dd, 1e-6) - 1)[:, None]
    hv = np.zeros(len(v), bool); hv[f[(cen[:, 1] > .58) & (cen[:, 1] < .78) & (np.abs(cen[:, 0]) < .27) & ~pants].ravel()] = True; hv[f[pants].ravel()] = False; hv = np.nonzero(hv)[0]; gk = np.exp(-((v[hv][:, None] - v[sv][None]) ** 2).sum(-1) / (2 * .022 ** 2)) + 1e-9; hk = step(.725, .665, v[hv, 1]) * step(-.10, -.02, v[hv, 2]); v[hv] += ((gk @ mv_) / gk.sum(1, keepdims=True) * hk[:, None]).astype(F); print('hem', len(sv), len(hv), 'was off by', np.percentile(dd, [50, 90]).round(3))     # one smooth pull for both layers and the vest, so nothing crosses
    dull = np.zeros((S, S), bool); dl_ = np.zeros(cnt.shape, bool); dl_[orig[shirt & ~lin_ & (cen[:, 1] < .678)]] = True; dull[tri >= 0] = dl_[tri[tri >= 0]]; lum = tex[dull].mean(-1, keepdims=True); tex[dull] = np.median(mean[lin_], 0) * np.clip(.80 + .35 * (lum - lum.mean()), .6, 1); near_g = (tri < 0) & (gut[0] < 6); tex[near_g] = tex[gi[0][near_g], gi[1][near_g]]

    # ---- old mesh: jaw below the chin, cape and braid on their own bones
    skinv = np.zeros(len(v), bool); skinv[f[(mean[:, 2] > .42) & (mean[:, 0] > .75) & ~cloth].ravel()] = True; j = jaw(v) * skinv * (v[:, 1] < 1.26) * step(1.165, 1.19, v[:, 1]); W *= (1 - j)[:, None]; W[:, ix('Jaw')] += j
    clv = np.zeros(len(v), bool); clv[f[cloth].ravel()] = True; clv = clv[np.argsort(key, kind='stable')][np.searchsorted(np.sort(key), key)] | clv
    cap = cape_weights(rig, v); bd = rig.pack(v, rig.chain(v, ['Head', 'Braid0', 'Braid1', 'Braid2'], .035))
    clv &= v[:, 1] > .15
    clv &= (shell == 1) | (y_ > 1.12); k = clv * step(1.09, 1.01, v[:, 1]) * (step(.02, -.03, v[:, 2]) + (np.abs(v[:, 0]) > .13) * step(.95, .88, v[:, 1])).clip(0, 1)
    hv = np.zeros(len(v), bool); hv[f[~cloth & (cen[:, 1] < 1.22) & (cen[:, 1] > .74) & (cen[:, 2] < -.09) & (np.abs(cen[:, 0]) < .075)].ravel()] = True; k = np.where(hv & (v[:, 2] < -.12), 0, k); W = W * (1 - k)[:, None] + cap * k[:, None]; b = hv * step(1.23, 1.19, v[:, 1]); W = W * (1 - b)[:, None] + bd * b[:, None]; print('cape', int((k > .5).sum()), 'braid', int((b > .5).sum()))
    pv, pn, pw, pf = refine(v, f[face], f[~face], W, key, H, NI, lit_at(n, tn, uv, nrm, f[face]), lambda p, low: jaw(p, low), ix);
    # the lids slide over the face as it really is: the old lash line stands a little in front of the smooth one
    lidm = trimesh.Trimesh(pv, pf, process=False); lift = np.zeros(len(LV)); wl = np.array(LW)
    for b_ in (.2, .35, .5, .65, .8, .9, 1.):
        p_ = LV + (wl * b_)[:, None] * drop
        for ox in (-.0025, 0, .0025):
            for oy in (-.0025, 0, .0025): o_ = p_ + [ox, oy, 0]; o_[:, 2] = .5; l_, r_, _ = lidm.ray.intersects_location(o_, np.tile([0, 0, -1.], (len(o_), 1)), multiple_hits=False); z_ = np.full(len(LV), -9.); np.maximum.at(z_, r_, l_[:, 2]); lift = np.maximum(lift, np.where(np.arange(len(LV)) % (19 * 9) >= 19, z_ + .0012 - p_[:, 2], 0))
    # an open lid is shrunk into the head: what stays outside because it hardly follows the bone must stay behind the lash line
    wc_ = np.clip(wl, 0, 1)[:, None]; po = (1 - wc_) * LV + wc_ * np.array([0, 1.338, .083]); room = np.full(len(LV), 9.)
    for ox in (-.002, 0, .002):
        for oy in (-.002, 0, .002): o_ = po + [ox, oy, 0]; o_[:, 2] = .5; l_, r_, _ = lidm.ray.intersects_location(o_, np.tile([0, 0, -1.], (len(o_), 1)), multiple_hits=False); z_ = np.full(len(LV), 9.); np.minimum.at(z_, r_, l_[:, 2]); room = np.minimum(room, (z_ - .001 - po[:, 2]) / np.maximum(1 - wc_[:, 0], .05))
    lift = np.minimum(lift, np.maximum(room, 0))
    LV[:, 2] += np.clip(lift, 0, .008); print('lids raised by up to', lift.max().round(4))
    ax_, ay_ = np.meshgrid(np.linspace(-.040, .040, 25), np.linspace(1.268, 1.352, 26)); np_ = np.stack([ax_.ravel(), ay_.ravel()], 1); nn = norm(NI(np_[:, ::-1])); np_ = np.c_[np_, H(np_[:, ::-1])] - nn * .0004; g0 = np.arange(25 * 26).reshape(26, 25); qa, qb, qc, qe = [q.ravel() for q in (g0[:-1, :-1], g0[:-1, 1:], g0[1:, 1:], g0[1:, :-1])]     # the shells of the nose leave gaps: close them from behind
    nw = np.zeros((len(np_), len(rig.names)), F); nw[:, ix('Head')] = 1; nf = np.r_[np.c_[qa, qb, qc], np.c_[qa, qc, qe]]; capf = f[cloth & (shell[f] == 1).all(1)]; f = f[~face]
    # Meshy welded cape, braid and boots together: cut the bridges so nothing is stretched
    g = lambda m_: m_[f]; br_ = (g(b) > .5).any(1) & (g(b) < .5).any(1) & (g(v[:, 1]) < 1.12).all(1); lg = (g(k) > .5).any(1) & (g(k) < .3).any(1) & (g(v[:, 1]) < .62).any(1) & ~cloth[~face]; print('bridges', int(br_.sum()), int(lg.sum())); aw = W[:, [ix(a + c) for a in ('Left', 'Right') for c in ('Arm', 'ForeArm', 'Hand', 'Fingers', 'Tips')]].sum(1); sl = (g(k) > .3).any(1) & (g(aw) > .35).any(1) & ~cloth[~face]; print('sleeve bridges', int(sl.sum())); keep_ = ~br_ & ~lg & ~sl; f = f[keep_]
    # strand that pierced the eye: drop its triangles in front of the right eye
    c = v[f].mean(1); bad = (c[:, 0] < -.040) & (c[:, 0] > -.092) & (c[:, 1] > 1.325) & (c[:, 1] < 1.372) & (c[:, 2] > .12); f = f[~bad]; keep_[keep_] = ~bad; print('dropped strand triangles', int(bad.sum()))

    # ---- the cape, cut anew
    sh_, Cc, Cn = drape.sheet(v, capf, lambda t, b: tex[tuple(np.clip(((uv[capf[t]] * b[..., None]).sum(1) * S).astype(int), 0, S - 1).T[::-1])], lit_at(n, tn, uv, nrm, capf), [(J[a + 'Arm'], J[a + 'ForeArm']) for a in ('Left', 'Right')], f[(shell[f] == 0).all(1) & (np.abs(v[f].mean(1)[:, 0]) < .17) & (v[f].mean(1)[:, 1] < 1.12) & (v[f].mean(1)[:, 1] > .9) & (v[f].mean(1)[:, 2] > 0)])
    cw = cape_part(rig, sh_['pos'], sh_['idx']); cu = np.unique(capf); cd, ci = cKDTree(v[cu]).query(sh_['pos'], 6); cb = 1 / (cd + .002) ** 2; cb = (cb / cb.sum(1, keepdims=True)).astype(F); near_ = step(1.08, 1.13, sh_['pos'][:, 1])[:, None].astype(F); cw = cw * (1 - near_) + (W[cu[ci]] * cb[..., None]).sum(1) * near_
    gone = (shell[f] == 1).all(1); c = v[f].mean(1); deep = (shell[f] == 0).all(1) & (np.hypot(c[:, 0], c[:, 2]) < sh_['radius'](c) + .004) & (drape.inside(drape.to_u(c[:, 0], c[:, 2]), drape.to_row(c[:, 1])) > 1.5) & (c[:, 1] > .98) & (c[:, 1] < 1.11) & (np.abs(c[:, 0]) > .052) & (c[:, 2] > -.02) & (mean[~face][keep_][:, 0] < .8); print('vest under the flap', int(deep.sum())); gone |= deep; c = v[f].mean(1); old_clasp = ((mean[~face][keep_][:, 2] < .45 * mean[~face][keep_][:, 0]) | (mean[~face][keep_][:, 0] < .82)) & (shell[f] == 0).all(1) & (np.abs(c[:, 0]) < .10) & (c[:, 1] > 1.055) & (c[:, 1] < 1.175) & (c[:, 2] > .10); print('old cape and clasp dropped', int(gone.sum()), int(old_clasp.sum())); f = f[~gone & ~old_clasp]
    # ---- the bar of the old clasp covered nothing but a hole: close the chest behind it
    gx_, gy_ = np.meshgrid(np.linspace(-.056, .056, 81), np.linspace(1.124, 1.040, 49)); o_ = np.stack([gx_.ravel(), gy_.ravel(), np.full(gx_.size, .5)], 1); fb = f[(shell[f] == 0).all(1)]; bm = trimesh.Trimesh(v, fb, process=False); l_, r_, t_ = bm.ray.intersects_location(o_, np.tile([0, 0, -1.], (len(o_), 1)), multiple_hits=False); bb = trimesh.triangles.points_to_barycentric(bm.triangles[t_], l_); Zb = np.full(gx_.size, np.nan); Zb[r_] = l_[:, 2]; Zb[Zb < .06] = np.nan; q = (uv[fb[t_]] * bb[..., None]).sum(1) * S; Cb = np.zeros((gx_.size, 3), F); Cb[r_] = tex[np.clip(q[:, 1].astype(int), 0, S - 1), np.clip(q[:, 0].astype(int), 0, S - 1)]
    Zb = Zb.reshape(gx_.shape); Cb = Cb.reshape(*gx_.shape, 3); ok_ = ~np.isnan(Zb) & (Cb[..., 0] > .8) & (Cb[..., 2] > .5 * Cb[..., 0]); print('chest filled', int((~ok_).sum())); i_ = distance_transform_edt(~ok_, return_distances=False, return_indices=True); sm_ = lambda a, k: gaussian_filter(a[tuple(i_)], k); Zc = np.minimum(sm_(np.where(ok_, Zb, 0), 2.5), np.where(ok_, Zb, 9)) - .0030; Cb = np.stack([sm_(Cb[..., k], 1) for k in range(3)], -1); chest = Cb; sk_ = np.median(Cb[ok_ & (gy_ > 1.10)], 0) if (ok_ & (gy_ > 1.10)).any() else bare; e_ = np.abs(gx_) - (gy_ - 1.040) * .62; chest = mix(sk_ * (.86 + .14 * step(0, -.018, e_))[..., None], white * (.90 + .1 * step(.001, .006, e_))[..., None], step(-.0008, .0008, e_)[..., None]); print('skin of the chest', sk_)
    dy_, dx_ = np.gradient(Zc, .084 / 48, .112 / 80); bn = norm(np.stack([-dx_, dy_, np.ones_like(dx_)], -1)).reshape(-1, 3); bp = np.stack([gx_.ravel(), gy_.ravel(), Zc.ravel()], 1); g0 = np.arange(gx_.size).reshape(gx_.shape); qa, qb, qc, qe = [q[::1, ::1].ravel() for q in (g0[1:, :-1], g0[1:, 1:], g0[:-1, 1:], g0[:-1, :-1])]; bf = np.r_[np.c_[qa, qb, qc], np.c_[qa, qc, qe]]; bs = [np.abs(np.diff(Zc[r_:r_ + 2, c_:c_ + 2])).max() for r_ in range(48) for c_ in range(80)]; bs = np.array(bs) < .02; bf = bf[np.r_[bs, bs]]; bf = bf[bp[bf][:, :, 1].max(1) < 1.0915]; bu = np.unique(fb); bd_, bi = cKDTree(v[bu]).query(bp, 4); bk_ = 1 / (bd_ + .003); bw = (W[bu[bi]] * (bk_ / bk_.sum(1, keepdims=True))[..., None]).sum(1).astype(F)
    # ---- the throat was shreds, open towards the back: one closed tube of skin in its place
    c = v[f].mean(1); mc_ = mean[~face][keep_][~gone & ~old_clasp]; shred = (shell[f] == 0).all(1) & ((c[:, 1] > 1.088) & (c[:, 1] < 1.205) & (np.abs(c[:, 0]) < .13) & (c[:, 2] > -.075) & (c[:, 2] < .150) | (c[:, 1] > 1.19) & (c[:, 1] < 1.228) & (np.abs(c[:, 0]) < .075) & (c[:, 2] < .06) & (c[:, 2] > -.02)) & (mc_[:, 0] > .55) & (mc_[:, 2] > np.where(c[:, 1] < 1.12, .33, .42) * mc_[:, 0]); print('shreds of the throat', int(shred.sum())); throat_off = shred
    ky = [1.085, 1.110, 1.130, 1.160, 1.200, 1.245]; ty, ta = np.linspace(1.085, 1.245, 17), np.linspace(-np.pi, np.pi, 33); tyy, taa = [q.ravel() for q in np.meshgrid(ty, ta, indexing='ij')]; from_ = lambda a: PchipInterpolator(ky, a)(tyy); hw, zf_, zb_ = from_([.080, .070, .056, .0455, .0430, .0450]), from_([.143, .1215, .0980, .0800, .0800, .0820]), from_([-.040, -.034, -.026, -.016, -.012, -.012])
    zm, zh = (zf_ + zb_) / 2, (zf_ - zb_) / 2; tp = np.stack([hw * np.sin(taa), tyy, zm + zh * np.cos(taa)], 1); G_ = tp.reshape(17, 33, 3); tn_ = norm(np.cross(np.gradient(G_, axis=1), np.gradient(G_, axis=0))).reshape(-1, 3); tn_ *= np.sign((tn_ * (tp - np.stack([0 * zm, tyy, zm], 1))).sum(1).mean()); g0 = np.arange(17 * 33).reshape(17, 33); qa, qb, qc, qe = [q.ravel() for q in (g0[:-1, :-1], g0[:-1, 1:], g0[1:, 1:], g0[1:, :-1])]; tf_ = np.r_[np.c_[qa, qb, qc], np.c_[qa, qc, qe]]
    if (np.cross(tp[tf_[:, 1]] - tp[tf_[:, 0]], tp[tf_[:, 2]] - tp[tf_[:, 0]]) * tn_[tf_[:, 0]]).sum() < 0: tf_ = tf_[:, ::-1]
    th = step(1.125, 1.165, tyy); th1 = step(1.16, 1.21, tyy) * th; tw_ = np.zeros((len(tp), len(rig.names)), F); tw_[:, ix('Spine')] = 1 - th; tw_[:, ix('neck')] = th - th1; tw_[:, ix('Head')] = th1
    # ---- lining of the hood from the new border down to the skin
    r2_ = []; us = np.r_[np.linspace(62, 224, 18), np.linspace(240, 720, 25)]; lp, ln, lw_, lf = [], [], [], []; near3 = lambda pts, q, w_: (lambda d_, i_: (w_[i_] * ((1 / (d_ + .003)) / (1 / (d_ + .003)).sum(1, keepdims=True))[..., None]).sum(1))(*cKDTree(pts).query(q, 4))
    sf = f[(shell[f] == 0).all(1)]; c_ = v[sf].mean(1); sf = sf[(c_[:, 1] < 1.21) & (np.abs(c_[:, 0]) < .15)]; sm3 = trimesh.Trimesh(np.vstack([v, bp, tp]), np.vstack([f[(shell[f] == 0).all(1) & ~throat_off & (v[f].mean(1)[:, 1] < 1.21) & (np.abs(v[f].mean(1)[:, 0]) < .15)], bf + len(v), tf_ + len(v) + len(bp)]), process=False)
    for sg in (-1, 1):
        an = us / 720 * np.pi * sg; di = np.stack([np.sin(an), 0 * an, np.cos(an)], 1); y1 = drape.TOP - (drape.NECK(us) + 1.5) * drape.DY; top_ = di * 1.; top_[:, 1] = y1; r1 = sh_['radius'](top_); y2 = y1 - .020; o3 = di * .5; o3[:, 1] = y2; l_, r_, _ = sm3.ray.intersects_location(o3, -di, multiple_hits=False); r2 = np.full(len(us), np.nan); r2[r_] = np.hypot(l_[:, 0], l_[:, 2]); r2[r2 > r1] = np.nan; good_ = ~np.isnan(r2); r2 = np.interp(us, us[good_], r2[good_]); r2 = gaussian_filter(np.minimum(r2, r1 - .012), 1.0, mode='nearest') - .007; en_ = step(48, 120, us); r2 = (r1 - .024) * (1 - en_) + r2 * en_; r2_.append(r2); b0 = len(lp) * 0 + sum(map(len, lp)); rows_ = []
        for a_, h_ in ((.0035, .000), (.0060, .0045), (.012, .0055), (.0185, .0015), (.022, -.006)): q = di * (r1 - a_)[:, None]; q[:, 1] = y1 + h_; rows_.append(q)          # a soft roll along the border
        for k_ in np.linspace(.25, 1, 4): q = di * ((r1 - .022) * (1 - k_) + r2 * k_)[:, None]; q[:, 1] = (y1 - .006) * (1 - k_) + (y2 * en_ + (y1 - .009) * (1 - en_)) * k_ - en_ * .010 * np.sin(np.pi * k_); rows_.append(q)
        G_ = np.stack(rows_); du = np.gradient(G_, axis=1); dk = np.gradient(G_, axis=0); nn_ = norm(np.cross(dk, du) * sg); nn_ *= np.sign((nn_[2:4, :, 1]).mean()); lp.append(G_.reshape(-1, 3)); ln.append(nn_.reshape(-1, 3)); m_ = len(us)
        for i in range(8):
            for j in range(m_ - 1): a, b_, c_, e_ = b0 + i * m_ + j, b0 + i * m_ + j + 1, b0 + (i + 1) * m_ + j + 1, b0 + (i + 1) * m_ + j; lf += [[a, b_, c_], [a, c_, e_]] if (np.cross(G_.reshape(-1, 3)[b_ - b0] - G_.reshape(-1, 3)[a - b0], G_.reshape(-1, 3)[c_ - b0] - G_.reshape(-1, 3)[a - b0]) @ nn_.reshape(-1, 3)[a - b0]) > 0 else [[a, c_, b_], [a, e_, c_]]
    lp, ln, lf = np.vstack(lp), np.vstack(ln), np.array(lf); k_ = np.tile(np.repeat([0, 0, 0, 0, 0, .25, .5, .75, 1], len(us)), 2)[:, None]; r2_.append(0); skv = np.unique(sf); lw_ = (near3(sh_['pos'], lp, cw) * (1 - k_) + near3(np.vstack([v[skv], tp]), lp, np.vstack([W[skv], tw_])) * k_).astype(F); luv = np.stack([drape.to_u(lp[:, 0], lp[:, 2]) * np.sign(lp[:, 0]) / drape.NC + .5, np.clip(drape.to_row(lp[:, 1]) + 25, 40, 90) / drape.NR], 1)
    c = v[f].mean(1); uc = drape.to_u(c[:, 0], c[:, 2]); far_ = np.hypot(c[:, 0], c[:, 2]) > np.interp(uc, [130, 170, 230, 300, 720], [.100, .085, .066, .058, .056]); mc_ = mean[~face][keep_][~gone & ~old_clasp]; flap_ = far_ & (uc > 130) & (shell[f] == 0).all(1) & (c[:, 1] > 1.09) & (c[:, 1] < 1.21) & (mc_[:, 2] > .42 * mc_[:, 0]) & (mc_[:, 0] > .6); print('loose skin under the hood', int(flap_.sum())); f = f[~flap_ & ~throat_off]
    CH, IW, IH = 768, 700, 250; fit = lambda a, w_, h_: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize((w_, h_), Image.LANCZOS), F) / 255; TT = TH; TH = TT + CH

    # ---- brow and lash paint that the generator left on locks of hair, now that the face has its own picture
    hairy = np.zeros(cnt.shape, bool); hairy[orig[(cen[:, 1] > 1.21) & ~face & (mean[:, 2] < .52 * mean[:, 0]) & (cKDTree(pv).query(cen)[0] > .004)]] = True; hp = np.zeros((S, S), bool); hp[tri >= 0] = hairy[tri[tri >= 0]]; stain = hp & (tex[..., 1] < .50 * tex[..., 0]); top_t = cy[:, 1] > 1.2; hq = np.zeros((S, S), bool); hq[tri >= 0] = top_t[tri[tri >= 0]]; dots = hq & (np.minimum(tex[..., 0], tex[..., 2]) - tex[..., 1] > .02); print('violet dots in the hair', int(dots.sum())); hp |= dots; stain |= dots; stain = binary_dilation(stain, iterations=3) & hp; hi = distance_transform_edt(~(hp & ~stain), return_distances=False, return_indices=True); tex[stain] = tex[hi[0][stain], hi[1][stain]]; near_g = (tri < 0) & (gut[0] < 10); tex[near_g] = tex[gut[1][0][near_g], gut[1][1][near_g]]; print('paint on the hair', int(stain.sum()))

    c = v[f].mean(1); uq = np.clip((uv[f].mean(1) * S).astype(int), 0, S - 1); cq = tex[uq[:, 1], uq[:, 0]]; sliver = (c[:, 1] > 1.2) & (np.minimum(cq[:, 0], cq[:, 2]) - cq[:, 1] > .08); print('slivers with foreign colour', int(sliver.sum())); f = f[~sliver]

    # ---- texture strip below the atlas
    T = np.zeros((TH, S, 3), F); T[:S] = tex; T[S:] = hexc('f4b98c'); N = np.zeros((TH, S, 3), F); N[:] = (.5, .5, 1); N[:S] = nrm; T[S:S + ny, :nx] = col
    lid = np.zeros((sw[3], sw[2], 3), F); u = np.linspace(0, 1, sw[3])[:, None, None]; lid[:] = mix(hexc('e9a077')[None, None], hexc('f7bd92')[None, None], np.sin(u * np.pi) ** .8); lid = mix(lid, hexc('2a1409'), step(.86, .93, u) * 1.); T[sw[1]:sw[1] + sw[3], sw[0]:sw[0] + sw[2]] = lid
    LU_, MU_ = np.array(LU), np.array(MU)
    for kd, cc in (('bag', '4a1512'), ('teeth', 'f6eee0'), ('tongue', 'c25a55')): x, y = colr[kd]; T[y - 30:y + 30, x - 40:x + 40] = hexc(cc)
    brooch = []
    for x in (-.047, .047): h_ = lambda a, b: (lambda q: np.array([np.sin(a) * q, b, np.cos(a) * q]))(float(sh_['radius'](np.array([[np.sin(a), b, np.cos(a)]]))[0])); a_ = np.arctan2(x, .165); p0 = h_(a_, 1.087); n_ = unit(np.cross(h_(a_ + .09, 1.087) - h_(a_ - .09, 1.087), h_(a_, 1.099) - h_(a_, 1.073))); brooch.append((p0 + n_ * .0055, n_)); print('clasp', p0, n_)
    pm, pc, pN = bk.bake(props(rig) + sleeves(rig, white, bare) + [clasp(rig, brooch)], 700, 'tris', 1.0); ph, pw_ = pc.shape[:2]; print('props', pc.shape); T[S:S + ph, 800:800 + pw_] = pc / 255.; N[S:S + ph, 800:800 + pw_] = pN / 255.; base_ = np.array([800 / S, S / TH])
    T[TT:] = fit(Cc, S, CH); N[TT:] = fit(Cn, S, CH); ib = (S + 706, 840); T[ib[0]:ib[0] + IH, ib[1]:ib[1] + IW] = fit(Cc * .80, IW, IH)
    q = TH / (TH - CH); [a_.__setitem__((slice(None), 1), a_[:, 1] / q) for a_ in (LU_, MU_)]
    ro = sh_['rim']; cuv = sh_['uv'] * [1, CH / TH] + [0, TT / TH]; iuv = np.array([ib[1] + 1, ib[0] + 1]) / [S, TH] + sh_['uv'] * [(IW - 2) / S, (IH - 2) / TH]; ruv = ro[2] * [1, CH / TH] + [0, TT / TH]
    uv2 = uv * [1, S / TH]; blocks = [(v, n, uv2, W, f), (pv, pn, fuv(pv), pw, pf), (np_, nn, fuv(np_), nw, nf), (LV, np.array(LN), LU_, lw, np.array(LF)), (np.array(MVx), np.array(MN), MU_, mw, np.array(MF)), (sh_['pos'], sh_['nor'], cuv, cw, sh_['idx']), (sh_['inner'], -sh_['nor'], iuv, cw, sh_['idx'][:, ::-1]), (ro[0], ro[1], ruv, cw[ro[4]], ro[3]), (bp, bn, np.array([ib[1] + IW + 12, ib[0] + 8]) / [S, TH] + np.stack([(bp[:, 0] + .056) / .112 * 158 / S, (1.124 - bp[:, 1]) / .084 * 94 / TH], 1), bw, bf), (lp, ln, np.array([ib[1] + 1, ib[0] + 1]) / [S, TH] + luv * [(IW - 2) / S, (IH - 2) / TH], lw_, lf), (tp, tn_, np.array([ib[1] + IW + 12, ib[0] + 124]) / [S, TH] + np.stack([(taa / np.pi * .5 + .5) * 158 / S, (1.245 - tyy) / .16 * 94 / TH], 1), tw_, tf_)]; ta2, ty2 = np.meshgrid(np.linspace(-1.09, 1.09, 174), np.linspace(1.258, 1.072, 110)); T[ib[0] + 116:ib[0] + 226, ib[1] + IW + 4:ib[1] + IW + 178] = np.clip(sk_ * (1 - .13 * step(1.165, 1.215, ty2) - .05 * np.abs(ta2))[..., None] * [1, .985, .965], 0, 1); T[ib[0]:ib[0] + 110, ib[1] + IW + 4:ib[1] + IW + 178] = fit(chest, 174, 110)
    out = {k: [] for k in ('pos', 'nor', 'tan', 'uv', 'w', 'cloth', 'idx', 'block')}; base = 0      # block: which piece a vertex belongs to, for lod.py
    for a, b, c, e, g3 in blocks: out['pos'].append(a); out['nor'].append(b); out['tan'].append(tn if a is v else np.c_[sh_['tan'][:, :3], np.ones(len(a))].astype(F) if a is sh_['pos'] else flat_tangents(b)); out['uv'].append(c); out['w'].append(e); out['cloth'].append(shell == 1 if a is v else np.full(len(a), e is cw or a is ro[0] or a is lp)); out['idx'].append(g3 + base); out['block'].append(np.full(len(a), len(out['block']))); base += len(a)
    for k in ('pos', 'nor', 'tan', 'w'): out[k].append(pm[k])
    out['block'].append(np.full(len(pm['pos']), 11)); out['cloth'].append(np.zeros(len(pm['pos']), bool)); out['uv'].append(pm['uv'] * [pw_ / S, ph / TH] + base_); out['idx'].append(pm['idx'].astype(int) + base); base += len(pm['pos'])
    mesh = {k: np.concatenate(x) for k, x in out.items()}; used = np.unique(mesh['idx']); mp = np.zeros(base, int); mp[used] = np.arange(len(used)); mesh = {k: (mp[x] if k == 'idx' else x[used]) for k, x in mesh.items()}; print('triangles', len(mesh['idx']))
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); return mesh, b8(T), b8(N), rig, ('shift', drop), (v, W)
