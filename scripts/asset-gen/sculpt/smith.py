"""Existing smith, repainted (repaint.py) and made to work: the arms get joints where the elbows and wrists really are,
the hammer is one rigid piece with the fist, and he forges on an anvil with tongs in the other hand."""
import json, numpy as np, trimesh
from PIL import Image
from scipy.spatial.transform import Rotation as Ro
from sdf import *
from body import shade, metal, grain
from rig import Rig
import moves as mv
from moves import R, pose, base
import bake as bk
from nelia import tangents

CX = .080                                                       # his plane of symmetry, metres
_both = lambda b, x, y, z: {'Left' + b: V(CX + x, y, z), 'Right' + b: V(CX - x, y, z)}
J = {'Hips': V(CX, .74, -.08), 'Spine02': V(CX, .84, -.07), 'Spine01': V(CX, .94, -.07), 'Spine': V(CX, 1.04, -.08), 'neck': V(CX, 1.15, -.08), 'Head': V(CX, 1.21, -.06), 'cx': CX, 'heel': -.200,      # measured on the mesh, the bones of the file sit beside the body
     **_both('Arm', .190, 1.065, -.085), **_both('ForeArm', .325, .895, -.115), **_both('Hand', .382, .742, -.070), **_both('UpLeg', .108, .700, -.085), **_both('Leg', .140, .410, -.065), **_both('Foot', .186, .110, -.100), **_both('ToeBase', .190, .030, .035)}
JOINTS = {k: tuple(J[k + b] for b in ('Arm', 'ForeArm', 'Hand')) for k in ('Left', 'Right')}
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
    W = np.zeros((len(v), len(rig.names)), F); j4 = np.array(d['JOINTS_0'], int).reshape(-1, 4); w4 = np.array(d['WEIGHTS_0'], F).reshape(-1, 4); jm = np.array([rig.names.index(k) for k in d['joints']])
    for k in range(4): np.add.at(W, (np.arange(len(v)), jm[j4[:, k]]), w4[:, k])
    load = lambda k: np.asarray(Image.open(f'{wd}/{model}.{k}.png').convert('RGB'), F) / 255
    tex, nrm, old = load('color'), load('normal'), load('orig'); S = len(tex); at = old[(uv[:, 1] * S).astype(int).clip(0, S - 1), (uv[:, 0] * S).astype(int).clip(0, S - 1)]

    # ---- the hammer: axis of the handle, centre and height of the head
    low = (v[:, 0] < -.175) & (v[:, 1] < .80) & (v[:, 1] > .49); tail, t = np.array([-.25, .66, -.15]), unit([-.55, -.07, .82]); off = lambda: np.linalg.norm(np.cross(v - tail, t), axis=1)
    for _ in range(6): wood = low & (off() < .034) & (at[:, 0] > at[:, 2] * 1.35); q = v[wood]; m = q.mean(0); u = np.linalg.svd(q - m, full_matrices=False)[2][0]; t = unit(u * np.sign(u @ t)); tail = m + t * ((q - m) @ t).min()
    s = (v - tail) @ t; end = s[wood].max(); head = low & (s > end - .20) & (off() > .034) & (s < end + .02) & (at.max(1) - at.min(1) < .07); s0 = s[head]; head = low & (s >= np.percentile(s0, 12)) & (off() < .16); D = unit(np.array([0, -1, 0]) + t * t[1])
    q = v[head]; s = (q - tail) @ t; c = tail + t * np.percentile(s, [3, 97]).mean(); h = (q - tail) @ D; print('handle', tail.round(3), 'length %.3f' % end, 'head from %.3f' % s.min(), 'faces', np.percentile(h, [1, 99]).round(3))
    wr = JOINTS['Right'][2]; grip = tail + t * ((wr + V(0, -.10, .05) - tail) @ t); ham = dict(T=t, D=D, grip=grip, reach=float((c - grip) @ t), half=float(np.percentile(h, 99)), wr=wr)
    print('hammer', {k: np.round(x, 3).tolist() for k, x in ham.items()}, 'head vertices', int(head.sum()))

    # ---- arm weights: everything below the sleeves belongs to the arm, nothing else does
    for side, sg in (('Left', 1), ('Right', -1)):
        x = (v[:, 0] - CX) * sg; ids = [rig.names.index(side + b) for b in ('Arm', 'ForeArm', 'Hand')]; out = (x > .25) & (v[:, 1] > .49); lo = v[:, 1] < .80; arm = W[:, ids].sum(1); tot = np.where(lo, np.where(out, 1, 0), arm)
        W[lo & out] = 0; W[:, ids] = split_arm(v, side) * tot[:, None]; rest = lo & ~out & (arm > 0); W[rest & (W.sum(1) < .05), rig.names.index('Hips')] = 1
    bib = (v[:, 1] >= .80) & ((at[:, 0] > at[:, 2] * 1.45) & (at[:, 0] < .62) | (np.minimum(at[:, 0], at[:, 2]) - at[:, 1] > .15)); x = np.abs(v[:, 0] - CX); k = np.where(bib & (x < .195) & (v[:, 1] < 1.22), 1, step(.20, .12, x) * (v[:, 1] < 1.2)); weld = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].reshape(-1); e = weld[np.r_[f[:, :2], f[:, 1:], f[:, ::2]]]; e = np.r_[e, e[:, ::-1]]; m = weld.max() + 1; q = np.bincount(weld, k, m) / np.bincount(weld, minlength=m); fix = np.bincount(weld, bib & (x < .185), m) > 0
    for _ in range(10): q = np.where(fix, q, .3 * q + .7 * np.bincount(e[:, 0], q[e[:, 1]], m) / np.maximum(np.bincount(e[:, 0], minlength=m), 1))
    k = np.where(v[:, 1] >= .80, q[weld], 0)     # apron and scarf hang on the chest, not on the arm
    ids = [rig.names.index(a + b) for a in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand')]
    for _ in range(4):                                                               # soften the shoulder, forearms excepted
        A = np.stack([np.bincount(weld, W[:, i], m) for i in range(W.shape[1])], 1) / np.bincount(weld, minlength=m)[:, None]; B = np.stack([np.bincount(e[:, 0], A[e[:, 1], i], m) for i in range(W.shape[1])], 1) / np.maximum(np.bincount(e[:, 0], minlength=m), 1)[:, None]; z = (step(.80, .86, v[:, 1]) * step(.30, .24, x) * .6)[:, None]; W = (W * (1 - z) + B[weld] * z).astype(F)
    part = W[:, ids].sum(1) * k; W[:, ids] *= (1 - k)[:, None]; W[:, rig.names.index('Spine')] += part
    # ---- the head is one rigid piece, body and legs follow the measured joints
    arm = W[:, ids].sum(1); mag = np.minimum(at[:, 0], at[:, 2]) - at[:, 1] > .15; shirt = (at.min(1) > .55); x = np.abs(v[:, 0] - CX); up = np.where(mag & (v[:, 1] < 1.29) | shirt & (v[:, 1] < 1.24), 0, step(1.135, 1.165, v[:, 1])) * (x < .20) * ~((v[:, 1] < 1.21) & (at.max(1) > .22) & (at[:, 0] < .70))
    up = np.bincount(weld, up, m) / np.bincount(weld, minlength=m); up = up[weld]; brown = (at[:, 0] > at[:, 2] * 1.45) & (at[:, 0] < .62); apron = np.bincount(weld, brown & (v[:, 2] > -.06) & (v[:, 1] > .40), m) > 0; apron = apron[weld].astype(F)
    A = W[:, ids] * (1 - up)[:, None]; W = mv.body_weights(rig.names, J, v, (1 - arm) * (1 - up), apron, step); W[:, ids] = A; W[:, rig.names.index('Head')] += up
    c = v[f].mean(1); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cand = np.nonzero((c[:, 1] > .22) & (c[:, 1] < .76) & (np.abs(c[:, 0] - CX) < .20) & (c[:, 2] > -.12) & ((fn[:, 2] > 0) | brown[f].all(1) & (c[:, 2] > 0)))[0]      # what the apron covers would only poke through it
    ray = trimesh.Trimesh(v, f[cand], process=False).ray; cov = lambda p: ray.intersects_any(p + [0, 0, .0015], np.tile([0, 0, 1.], (len(p), 1))); gone = cand[np.all([cov(v[f[cand]].mean(1) * .25 + v[f[cand][:, i]] * .75) for i in range(3)] + [cov(c[cand])], 0)]; f = np.delete(f, gone, 0); print('covered by the apron', len(gone))
    tool = head | wood; W[tool] = 0; W[tool, rig.names.index('RightHand')] = 1; W /= np.maximum(W.sum(1, keepdims=True), 1e-6)


    # ---- the dark gap painted between strap and sleeve would open like a wound when he lifts an arm
    c = v[f].mean(1); x = np.abs(c[:, 0] - CX); u = uv[f].mean(1) * S; o = old[u[:, 1].astype(int).clip(0, S - 1), u[:, 0].astype(int).clip(0, S - 1)]; gap = (x > np.where(c[:, 1] > .975, .152, .176)) & (x < .27) & (c[:, 1] > .85) & (c[:, 1] < 1.13) & (o.max(1) < .62) & (W[f].sum(1)[:, rig.names.index('RightHand')] < .1); linen = np.median(tex[u[:, 1].astype(int).clip(0, S - 1), u[:, 0].astype(int).clip(0, S - 1)][(o.min(1) > .55) & (c[:, 1] > .95) & (c[:, 1] < 1.1)], 0)
    t_, b_ = np.full((S, S), -1, np.int32), np.zeros((S, S, 3), F); bk.raster((uv * S).astype(F), f[gap], S, S, t_, b_); tex = tex.copy(); tex[t_ >= 0] = linen * .93; nrm = nrm.copy(); nrm[t_ >= 0] = (.5, .5, 1); print('gap at the strap', int(gap.sum()))

    # ---- props baked into a strip below the atlas
    pm, pc, pn = bk.bake(props(rig), 1024, 'tris', 1.0); H = S + 1024; T = np.zeros((H, S, 3), F); N = np.zeros((H, S, 3), F); N[:] = (.5, .5, 1); T[:S] = tex; N[:S] = nrm; T[S:, :1024] = pc / 255.; N[S:, :1024] = pn / 255.
    mesh = dict(pos=np.r_[v, pm['pos']], nor=np.r_[n, pm['nor']], tan=np.r_[tn, pm['tan']], uv=np.r_[uv * [1, S / H], pm['uv'] * [1024 / S, 1024 / H] + [0, S / H]], w=np.r_[W, pm['w']], idx=np.r_[f, pm['idx'].astype(int) + len(v)]); ham['floor'] = mv.floor_of(v[~tool], W[~tool], rig.names); print('triangles', len(mesh['idx']))
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); return mesh, b8(T), b8(N), rig, ham


# ---- movement ---------------------------------------------------------------------------------------
def clip(sk, name, ham):
    out = dict(up=R(0, 0, 0)); rest = lambda side, m, b=0: dict(up=R(-2 + b, 0, -m * 5), bend=24 - b)
    if name == 'idle': T, f = mv.idle(J, lambda b, s: {k: rest(k, m, b) for k, m in mv.SIDES})
    elif name in ('walk', 'carry'):
        hold = (lambda t, chest, hips: {k: dict(up=R(-30 + 1.5 * np.cos(4 * np.pi * t), 0, -m * 9), bend=62) for k, m in mv.SIDES}) if name == 'carry' else None
        T, f = mv.gait(J, 33, 1.1, .135, .60, .055, 16, 38, .022, .010, .022, 6, 2.5, 6, 4, (17, 2), (24, 14), 5, narrow=.72, out=9, arms=hold)
    elif name == 'run': T, f = mv.gait(J, 21, .70, .165, .38, .12, 6, 42, .045, .022, .010, 7, 2, 8, 11, (30, 6), (62, 18), 4, narrow=.60, out=6, high=.44, kick=.10)
    elif name == 'cheer':
        T0, D0 = ham['T'], ham['D']; hand = lambda k: base((-.15, .78, .60 + .25 * (1 - k)), (0, -.55, .83)) @ base(T0, D0).T
        T, f = mv.cheer(J, lambda k: dict(wrist=V(CX - .30, 1.17 + .17 * k, .10), hand=hand(k), pole=(-1, -.45, -.15), twist=1.), lambda k: dict(wrist=V(CX + .37, .99 + .10 * k, .11), pole=(.5, -.85, -.1)))
    else: T, f = mv.retarget(sk, J, name, ham['floor'])
    return dict(times=np.round(T, 4).tolist(), tracks=mv.tracks(sk, mv.world(sk, f)), replace=True, hide=['Anvil', 'Tongs'])


def forge(sk, ham, n=48, dur=1.6):
    """One-handed forging: tongs hold the iron on the anvil, the hammer face really lands on it."""
    T = np.linspace(0, dur, n); f = T / dur; ease = lambda a, b, x: mv.ease((x - a) / (b - a)); F_ = []; feet = mv.stand(J, spread=1.0, fwd=(.03, -.03), out=(10, 14))
    H = 36 / (n - 1); up = ease(.10, .52, f) * (1 - np.clip((f - .60) / (H - .60), 0, 1) ** 2.2); up = up + .10 * np.sin(np.clip((f - H) / .12, 0, 1) * np.pi); hit = np.exp(-np.clip(f - H, 0, 9) / .05) * (f >= H - 1e-9); top = ANV + [0, AY, 0]
    for i in range(n):
        a = up[i]; lean = 11 + 6 * (1 - a) + 2.5 * hit[i]; tw = -(15 * a - 7 * (1 - a)); t = unit([-.46, -.10, .88]); Rl = base((.10, -1, -.05), t); Rl = np.stack([unit(t), unit(np.array([.10, -1, -.05]) - unit(t) * (np.array([.10, -1, -.05]) @ unit(t)))], 1)
        Rl = np.c_[Rl, np.cross(Rl[:, 0], Rl[:, 1])] @ TL.T; g = top + [.020, .010 + .006 * hit[i], -.01] - t * .330; arms = {'Left': dict(wrist=g - Rl @ (GRIP_L - J['LeftHand']), hand=Rl, pole=(.75, -.55, -.55), twist=1.)}
        q = Ro.from_rotvec(np.radians(-105 * a) * unit([.985, 0, .17])); t0 = unit([.34, -.02, .94]); t, d = q.apply(t0), q.apply([0, -1, -.02]); g = (1 - a) * (top + np.array([.0, .019 + ham['half'], .0]) - t0 * ham['reach']) + a * np.array([CX - .365, 1.13, .15]) + np.array([-.04, .02, .10]) * np.sin(np.pi * min(a, 1))
        Rr = fr(d, t) @ fr(ham['D'], ham['T']).T; arms['Right'] = dict(wrist=g - Rr @ (ham['grip'] - J['RightHand']), hand=Rr, pole=(-.75, -.55, -.55), twist=1.)
        F_.append(pose(J, R(2, tw * .3), (0, -.018 - .008 * (1 - a) - .006 * hit[i], -.015 + .012 * (1 - a)), R(lean, tw), R(lean + 6 - 4 * a, tw * .3), arms, feet))
    return dict(times=np.round(T, 4).tolist(), tracks=mv.tracks(sk, mv.world(sk, F_)), replace=True)
