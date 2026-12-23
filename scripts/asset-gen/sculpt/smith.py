"""Existing smith, repainted (repaint.py) and made to work: the arms get joints where the elbows and wrists really are,
the hammer is one rigid piece with the fist, and he forges on an anvil with tongs in the other hand."""
import json, numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Ro, Slerp
from sdf import *
from body import shade, metal, grain
from rig import Rig
from anim import chains, channels, swing
import bake as bk
from nelia import tangents

CX = .035                                                       # his plane of symmetry, metres
JOINTS = {'Left': (V(.225, 1.065, -.075), V(.355, .905, -.105), V(.412, .742, -.070)), 'Right': (V(-.155, 1.065, -.075), V(-.285, .905, -.105), V(-.342, .742, -.070))}      # shoulder, elbow, wrist, measured on the mesh
GRIP_L = V(.418, .588, .012)                                    # opening of the curled left hand
ANV = V(CX, 0, .44); AY = .600
unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
fr = lambda d, t: (lambda d, t: np.stack([t, d, np.cross(t, d)], 1))(unit(d), unit(np.asarray(t) - unit(d) * (np.asarray(t) @ unit(d))))      # columns: along the handle, down (strike), side
TL = fr((0, -1, .0), (.0, -.10, 1)).astype(F); TX = TL.T


def make_rig(file):
    r = Rig(file); r.bone('Tongs', 'LeftHand', JOINTS['Left'][2]); r.bone('Anvil', 'Armature', (0, 0, 0)); return r


def tongs(p):
    q = loc(p, GRIP_L, TX); st = None
    for s in (-1, 1):
        pts = [(-.105, s * .015, 0), (-.03, s * .0135, 0), (.075, s * .011, 0), (.115, 0, .002 * s), (.150, -s * .020, 0), (.190, -s * .017, 0), (.232, -s * .0095, 0)]
        d = tube(q, np.array(pts, F), [.0068, .0072, .0085, .0105, .0085, .0080, .0068]); st = d if st is None else np.minimum(st, d)
    return smin(st, cyl(q, (.115, 0, -.013), (.115, 0, .013), .010, .003), .002)


def iron(p): q = loc(p, GRIP_L, TX); return box(q, (.300, 0, 0), (.090, .0085, .014), .004)
def iron_col(p, n): q = loc(p, GRIP_L, TX); t = step(.22, .34, q[:, 0]); c = mix(hexc('5a2a1c')[None], hexc('ff6a1c')[None], t[:, None]); return mix(c, hexc('ffd873')[None], (step(.60, 1, t) * .75)[:, None])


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


def props(r):
    def anvcol(p, n): c = metal('54585f')(p, n); return mix(c, hexc('a4a9b0')[None], (step(.75, .95, n[:, 1]) * step(AY - .03, AY - .01, p[:, 1]) * .8)[:, None])
    b = lambda lo, hi: (tuple(GRIP_L + V(*lo)), tuple(GRIP_L + V(*hi))); a = lambda lo, hi: (tuple(ANV * [1, 0, 1] + V(*lo)), tuple(ANV * [1, 0, 1] + V(*hi)))
    P = [Part('tongs', *b((-.06, -.08, -.14), (.06, .06, .27)), .0020, tongs, metal('4b4e54'), r.one('Tongs'), tris=500, game=110, gloss=.3), Part('iron', *b((-.05, -.09, .17), (.05, .03, .42)), .0022, iron, iron_col, r.one('Tongs'), tris=60, game=24),
         Part('anvil', *a((-.22, .36, -.10), (.28, .63, .10)), .0030, anvil, anvcol, r.one('Anvil'), tris=700, game=150, detail=grain(.0007), gloss=.35), Part('stump', *a((-.20, -.01, -.20), (.20, .43, .20)), .0040, stump, stump_col, r.one('Anvil'), tris=400, game=90)]
    for p in P: p.prop = 'Tongs' if p.name in ('tongs', 'iron') else 'Anvil'
    return P


def split_arm(p, side):
    """Weights upper arm / forearm / hand along the measured joints."""
    sh, el, wr = JOINTS[side]; a, b = unit(el - sh), unit(wr - el); e = step(-.045, .045, (p - el) @ unit(a + b)); h = step(-.022, .022, (p - wr) @ b); return np.stack([1 - e, e * (1 - h), e * h], 1)


def make(wd, model='Smith'):
    d = json.load(open(f'{wd}/{model}.near.json')); M = np.array(d['toWorld']).reshape(4, 4).T; v = (np.array(d['POSITION']).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(F); f = np.array(d['idx']).reshape(-1, 3)
    n = bk.norm(np.array(d['NORMAL']).reshape(-1, 3) @ M[:3, :3].T).astype(F); uv = np.array(d['TEXCOORD_0'], F).reshape(-1, 2); rig = make_rig(f'{wd}/{model}.skel.json'); tn = tangents(d, M)
    W = np.zeros((len(v), len(rig.names)), F); J = np.array(d['JOINTS_0'], int).reshape(-1, 4); w4 = np.array(d['WEIGHTS_0'], F).reshape(-1, 4); jm = np.array([rig.names.index(k) for k in d['joints']])
    for k in range(4): np.add.at(W, (np.arange(len(v)), jm[J[:, k]]), w4[:, k])
    load = lambda k: np.asarray(Image.open(f'{wd}/{model}.{k}.png').convert('RGB'), F) / 255
    tex, nrm, old = load('color'), load('normal'), load('orig'); S = len(tex); at = old[(uv[:, 1] * S).astype(int).clip(0, S - 1), (uv[:, 0] * S).astype(int).clip(0, S - 1)]

    # ---- the hammer: axis of the handle, centre and height of the head
    low = ((v[:, 0] - CX) < -.21) & (v[:, 1] < .80) & (v[:, 1] > .49); tail, t = np.array([-.25, .66, -.15]), unit([-.55, -.07, .82]); off = lambda: np.linalg.norm(np.cross(v - tail, t), axis=1)
    for _ in range(6): wood = low & (off() < .034) & (at[:, 0] > at[:, 2] * 1.35); q = v[wood]; m = q.mean(0); u = np.linalg.svd(q - m, full_matrices=False)[2][0]; t = unit(u * np.sign(u @ t)); tail = m + t * ((q - m) @ t).min()
    s = (v - tail) @ t; end = s[wood].max(); head = low & (s > end - .20) & (off() > .034) & (s < end + .02) & (at.max(1) - at.min(1) < .07); s0 = s[head]; head = low & (s >= np.percentile(s0, 12)) & (off() < .16); D = unit(np.array([0, -1, 0]) + t * t[1])
    q = v[head]; s = (q - tail) @ t; c = tail + t * np.percentile(s, [3, 97]).mean(); h = (q - tail) @ D; print('handle', tail.round(3), 'length %.3f' % end, 'head from %.3f' % s.min(), 'faces', np.percentile(h, [1, 99]).round(3))
    wr = JOINTS['Right'][2]; grip = tail + t * ((wr + V(0, -.10, .05) - tail) @ t); ham = dict(T=t, D=D, grip=grip, reach=float((c - grip) @ t), half=float(np.percentile(h, 99)), wr=wr)
    print('hammer', {k: np.round(x, 3).tolist() for k, x in ham.items()}, 'head vertices', int(head.sum()))

    # ---- arm weights: everything below the sleeves belongs to the arm, nothing else does
    for side, sg in (('Left', 1), ('Right', -1)):
        x = (v[:, 0] - CX) * sg; ids = [rig.names.index(side + b) for b in ('Arm', 'ForeArm', 'Hand')]; out = (x > (.29 if sg > 0 else .21)) & (v[:, 1] > .49); lo = v[:, 1] < .80; arm = W[:, ids].sum(1); tot = np.where(lo, np.where(out, 1, 0), arm)
        W[lo & out] = 0; W[:, ids] = split_arm(v, side) * tot[:, None]; rest = lo & ~out & (arm > 0); W[rest & (W.sum(1) < .05), rig.names.index('Hips')] = 1
    bib = (v[:, 1] >= .80) & ((at[:, 0] > at[:, 2] * 1.45) & (at[:, 0] < .62) | (np.minimum(at[:, 0], at[:, 2]) - at[:, 1] > .15)); x = np.abs(v[:, 0] - CX); k = np.where(bib & (x < .165) & (v[:, 1] < 1.22), 1, step(.20, .12, x) * (v[:, 1] < 1.2)); weld = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].reshape(-1); e = weld[np.r_[f[:, :2], f[:, 1:], f[:, ::2]]]; e = np.r_[e, e[:, ::-1]]; m = weld.max() + 1; q = np.bincount(weld, k, m) / np.bincount(weld, minlength=m); fix = np.bincount(weld, bib & (x < .15), m) > 0
    for _ in range(10): q = np.where(fix, q, .3 * q + .7 * np.bincount(e[:, 0], q[e[:, 1]], m) / np.maximum(np.bincount(e[:, 0], minlength=m), 1))
    k = np.where(v[:, 1] >= .80, q[weld], 0)     # apron and scarf hang on the chest, not on the arm
    ids = [rig.names.index(a + b) for a in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand')]
    for _ in range(4):                                                               # soften the shoulder, forearms excepted
        A = np.stack([np.bincount(weld, W[:, i], m) for i in range(W.shape[1])], 1) / np.bincount(weld, minlength=m)[:, None]; B = np.stack([np.bincount(e[:, 0], A[e[:, 1], i], m) for i in range(W.shape[1])], 1) / np.maximum(np.bincount(e[:, 0], minlength=m), 1)[:, None]; z = (step(.80, .86, v[:, 1]) * step(.30, .24, x) * .6)[:, None]; W = (W * (1 - z) + B[weld] * z).astype(F)
    mv = W[:, ids].sum(1) * k; W[:, ids] *= (1 - k)[:, None]; W[:, rig.names.index('Spine')] += mv
    tool = head | wood; W[tool] = 0; W[tool, rig.names.index('RightHand')] = 1; W /= np.maximum(W.sum(1, keepdims=True), 1e-6)


    # ---- props baked into a strip below the atlas
    pm, pc, pn = bk.bake(props(rig), 1024, 'tris', 1.0); H = S + 1024; T = np.zeros((H, S, 3), F); N = np.zeros((H, S, 3), F); N[:] = (.5, .5, 1); T[:S] = tex; N[:S] = nrm; T[S:, :1024] = pc / 255.; N[S:, :1024] = pn / 255.
    mesh = dict(pos=np.r_[v, pm['pos']], nor=np.r_[n, pm['nor']], tan=np.r_[tn, pm['tan']], uv=np.r_[uv * [1, S / H], pm['uv'] * [1024 / S, 1024 / H] + [0, S / H]], w=np.r_[W, pm['w']], idx=np.r_[f, pm['idx'].astype(int) + len(v)]); print('triangles', len(mesh['idx']))
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); return mesh, b8(T), b8(N), rig, ham


# ---- movement ---------------------------------------------------------------------------------------
def tracks(sk, W):
    """All bones from world matrices; the arms also move their origin, because their joints were measured anew."""
    out = []
    for b in sk.order:
        p = sk.n[b]['parent']
        if not p: continue
        L = np.linalg.inv(W[p]) @ W[b]; s = np.linalg.norm(L[:, :3, 0], axis=1); q = Ro.from_matrix(L[:, :3, :3] / s[:, None, None]).as_quat()
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        out.append(dict(node=b, path='rotation', values=np.round(q, 5).ravel().tolist()))
        if b == 'Hips' or b[4:] in ('Arm', 'ForeArm', 'Hand') or b[5:] in ('Arm', 'ForeArm', 'Hand'): out.append(dict(node=b, path='translation', values=np.round(L[:, :3, 3], 4).ravel().tolist()))
    return out


def rejoin(sk, W, soft=.6):
    """Old turns of the arms, but around the measured joints. The hand keeps part of its old turn against the forearm."""
    W = dict(W)
    for side in ('Left', 'Right'):
        par = sk.delta(W, side + 'Shoulder'); piv = JOINTS[side]; old = {b: sk.delta(W, side + b)[:, :3, :3] for b in ('Arm', 'ForeArm', 'Hand')}
        for b, c in zip(('Arm', 'ForeArm', 'Hand'), piv):
            R = old[b]
            if b == 'Hand': rel = Ro.from_matrix(np.swapaxes(old['ForeArm'], 1, 2) @ R); R = old['ForeArm'] @ Ro.from_rotvec(rel.as_rotvec() * soft).as_matrix()
            D = np.tile(np.eye(4), (len(R), 1, 1)); at = par[:, :3, :3] @ c + par[:, :3, 3]; D[:, :3, :3] = R; D[:, :3, 3] = at - R @ c; W[side + b] = D @ sk.rest[side + b]; par = D
    return W


def clip(sk, name):
    T, loc = sk.local(sk.clips[name])
    if name == 'carry':                                                               # the old clip lifts the hands into the face: lower the arms towards the walk
        T2, walk = sk.local(sk.clips['walk']); f = np.interp(T, [T[0], T[-1]], [T2[0], T2[-1]])
        for b in [side + p for side in ('Left', 'Right') for p in ('Shoulder', 'Arm', 'ForeArm', 'Hand')]:
            a, w = Ro.from_quat(loc[b][1]), Slerp(T2, Ro.from_quat(walk[b][1]))(f); loc[b][1] = (a * Ro.from_rotvec((a.inv() * w).as_rotvec() * .7)).as_quat()
    return dict(times=np.round(T, 4).tolist(), tracks=tracks(sk, rejoin(sk, sk.world(loc))), replace=True, hide=['Anvil', 'Tongs'])


def ik(S, wrist, l1, l2, pole):
    v = wrist - S; L = np.linalg.norm(v); L2 = min(L, (l1 + l2) * .995); v = v / L; pole = pole - v * (pole @ v); pole = unit(pole); c = (l1 ** 2 + L2 ** 2 - l2 ** 2) / (2 * l1 * L2)
    return S + v * l1 * c + pole * l1 * np.sqrt(max(0, 1 - c * c)), S + v * L2, L - L2


def forge(sk, ham, n=48, dur=1.6):
    """One-handed forging: tongs hold the iron on the anvil, the hammer face really lands on it."""
    T = np.linspace(0, dur, n); W0 = {k: v.copy() for k, v in sk.rest.items()}; f = T / dur; ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    H = 36 / (n - 1); up = ease(.10, .52, f) * (1 - np.clip((f - .60) / (H - .60), 0, 1) ** 2.2); up = up + .10 * np.sin(np.clip((f - H) / .12, 0, 1) * np.pi); hit = np.exp(-np.clip(f - H, 0, 9) / .05) * (f >= H - 1e-9); top = ANV + [0, AY, 0]; tr = {b: [] for b in sk.order}; worst = {}
    for i in range(n):
        W = {}; lean = 11 + 6 * (1 - up[i]) + 2.5 * hit[i]; tw = 15 * up[i] - 7 * (1 - up[i]); R = lambda x, y: Ro.from_euler('xy', [x, y], degrees=True).as_matrix()
        add = {'Spine02': R(lean * .4, tw * -.3), 'Spine01': R(lean * .35, tw * -.4), 'Spine': R(lean * .25, tw * -.3), 'neck': R(5, tw * .5), 'Head': R(6 - 4 * up[i], tw * .5)}
        for b in sk.order:
            p = sk.n[b]['parent']; W[b] = W[p] @ np.linalg.inv(W0[p]) @ W0[b] if p else W0[b]
            if b == 'Hips': W[b] = W[b].copy(); W[b][2, 3] -= .015
            if b in add: W[b] = W[b].copy(); W[b][:3, :3] = add[b] @ W[b][:3, :3]
        for side in ('Left', 'Right'):
            sh, el, wr = JOINTS[side]; m = 1 if side == 'Left' else -1
            if side == 'Left': RR = TL; g0 = GRIP_L; t = unit([-.46, -.10, .88]); d = np.array([.10, -1, -.05]); g = top + [.020, .010 + .006 * hit[i], -.01] - t * .330
            else:
                RR = fr(ham['D'], ham['T']); g0 = ham['grip']; a = up[i]; q = Ro.from_rotvec(np.radians(-105 * a) * unit([.985, 0, .17])); t0 = unit([.34, -.02, .94]); d0 = np.array([0, -1, -.02]); t, d = q.apply(t0), q.apply(d0)
                g = (1 - a) * (top + np.array([.0, .019 + ham['half'], .0]) - t0 * ham['reach']) + a * np.array([-.30, 1.13, .15]) + np.array([-.04, .02, .10]) * np.sin(np.pi * min(a, 1))
            Rh = fr(d, t) @ RR.T; wrist = g - Rh @ (g0 - wr); DS = W[side + 'Shoulder'] @ np.linalg.inv(W0[side + 'Shoulder']); S = DS[:3, :3] @ sh + DS[:3, 3]
            E, wrist2, err = ik(S, wrist, np.linalg.norm(el - sh), np.linalg.norm(wr - el), np.array([m * .75, -.55, -.55])); worst[side] = max(worst.get(side, 0), err)
            hr = unit(np.cross(el - sh, wr - el)); h = unit(np.cross(E - S, wrist - E)); R1 = fr(E - S, h) @ fr(el - sh, hr).T; R2 = Rh.copy(); R2 = swing(R2 @ (wr - el), wrist - E).as_matrix() @ R2       # the gauntlet follows the fist and twists the forearm with it
            W[side + 'Arm'], W[side + 'ForeArm'], W[side + 'Hand'] = [(lambda D: D @ W0[side + b])(np.block([[Q, (at - Q @ c)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])) for b, Q, c, at in (('Arm', R1, sh, S), ('ForeArm', R2, el, E), ('Hand', Rh, wr, wrist2))]
        for b in sk.order: tr[b].append(W[b])
    print('reach missing (m)', {k: round(float(x), 3) for k, x in worst.items()}); return dict(times=np.round(T, 4).tolist(), tracks=tracks(sk, {b: np.stack(x) for b, x in tr.items()}), replace=True)
