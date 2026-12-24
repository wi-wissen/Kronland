"""Hand-made movement for both figures: feet that stay on the ground, a calm chest, arms on solved joints.

The skeletons of the generated figures sit up to 10 cm beside the body, so every clip turns the body parts around
joints measured on the mesh (`J`). A pose is a dict bone -> 4x4 matrix that moves the resting body."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Ro, Slerp

SIDES = (('Left', 1), ('Right', -1)); TAU = 2 * np.pi
unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
R = lambda x=0, y=0, z=0: Ro.from_euler('yxz', [y, x, z], degrees=True).as_matrix()      # x: bow, y: turn to his left, z: lean to his right
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
part = lambda Q, k: Ro.from_rotvec(Ro.from_matrix(Q).as_rotvec() * k).as_matrix()
between = lambda A, B, k: A @ part(A.T @ B, k)


def base(d, side): d = unit(d); s = np.asarray(side, float); s = unit(s - d * (s @ d)); return np.stack([d, s, np.cross(d, s)], 1)


def at(Q, piv, to): m = np.eye(4); m[:3, :3] = Q; m[:3, 3] = to - Q @ piv; return m
def go(D, p): return D[:3, :3] @ p + D[:3, 3]


def two_bones(S, end, l1, l2, pole):
    v = end - S; L = np.linalg.norm(v); L2 = min(L, (l1 + l2) * .998); v = v / L; pole = unit(pole - v * (pole @ v)); c = np.clip((l1 ** 2 + L2 ** 2 - l2 ** 2) / (2 * l1 * L2), -1, 1)
    return S + v * l1 * c + pole * l1 * np.sqrt(1 - c * c), S + v * L2, L - L2


def pose(J, hips=np.eye(3), move=(0, 0, 0), chest=np.eye(3), head=np.eye(3), arms={}, legs={}):
    """hips, chest, head: turns in the world. arms: dict(up, bend, hand) forward, or dict(wrist, hand, pole) solved.
    legs: (ankle, turn of the foot, bend of the toes[, where the knee points])."""
    D = {'Armature': np.eye(4), 'Hips': at(hips, J['Hips'], J['Hips'] + move)}; p = 'Hips'
    for b, k in (('Spine02', .3), ('Spine01', .65), ('Spine', 1.)): D[b] = at(between(hips, chest, k), J[b], go(D[p], J[b])); p = b
    D['neck'] = at(between(chest, head, .5), J['neck'], go(D['Spine'], J['neck'])); D['Head'] = at(head, J['Head'], go(D['neck'], J['Head'])); D['head_end'] = D['headfront'] = D['Head']; miss = 0.
    for side, m in SIDES:
        sh, el, wr = [J[side + b] for b in ('Arm', 'ForeArm', 'Hand')]; D[side + 'Shoulder'] = D['Spine']; S = go(D['Spine'], sh); a = arms.get(side, dict(up=np.eye(3), bend=0))
        if 'wrist' in a:
            E, w, e = two_bones(S, a['wrist'], np.linalg.norm(el - sh), np.linalg.norm(wr - el), np.asarray(a['pole'], float)); miss = max(miss, e); h0 = unit(np.cross(el - sh, wr - el)); h = unit(np.cross(E - S, a['wrist'] - E))
            up = base(E - S, h) @ base(el - sh, h0).T; fore = base(w - E, h) @ base(wr - el, h0).T; hand = a.get('hand')
            if hand is None: hand = fore
            else: fore = Ro.from_rotvec(unit(w - E) * twist(hand @ fore.T, unit(w - E)) * a.get('twist', .6)).as_matrix() @ fore
        else:
            up = chest @ a['up']; fore = up @ Ro.from_rotvec(np.radians(a['bend']) * unit([-1, m * .15, 0])).as_matrix(); E = go(at(up, sh, S), el); w = go(at(fore, el, E), wr); hand = fore @ a.get('hand', np.eye(3))
        D[side + 'Arm'], D[side + 'ForeArm'], D[side + 'Hand'] = at(up, sh, S), at(fore, el, E), at(hand, wr, w)
        hi, kn, an, to = [J[side + b] for b in ('UpLeg', 'Leg', 'Foot', 'ToeBase')]; A, F, toe, *kp = legs.get(side, (an, np.eye(3), 0)); H = go(D['Hips'], hi); K, A2, e = two_bones(H, A, np.linalg.norm(kn - hi), np.linalg.norm(an - kn), kp[0] if kp else F @ [m * .12, 0, 1]); miss = max(miss, e)
        x = F[:, 0]; D[side + 'UpLeg'] = at(base(K - H, x) @ base(kn - hi, [1, 0, 0]).T, hi, H); D[side + 'Leg'] = at(base(A2 - K, x) @ base(an - kn, [1, 0, 0]).T, kn, K); D[side + 'Foot'] = at(F, an, A2); D[side + 'ToeBase'] = at(F @ R(-toe), to, go(D[side + 'Foot'], to))
    D['miss'] = miss; return D


def twist(Q, ax): q = Ro.from_matrix(Q).as_quat(); return 2 * np.arctan2(q[:3] @ ax, q[3])


def world(sk, frames):
    """Poses -> world matrices of the bones; poses may carry extra bones of their own."""
    print('   reach missing %.3f m' % max(f['miss'] for f in frames)); return {b: np.stack([f[b] for f in frames]) @ sk.rest[b] for b in sk.order}


def tracks(sk, W):
    """World matrices -> channels. Every joint also carries its place, because the joints were measured anew."""
    out = []
    for b in sk.order:
        p = sk.n[b]['parent']
        if not p: continue
        L = np.linalg.inv(W[p]) @ W[b]; s = np.linalg.norm(L[:, :3, 0], axis=1); q = Ro.from_matrix(L[:, :3, :3] / s[:, None, None]).as_quat()
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        out += [dict(node=b, path='rotation', values=np.round(q, 5).ravel().tolist()), dict(node=b, path='translation', values=np.round(L[:, :3, 3], 4).ravel().tolist())]
    return out


# ---- feet -------------------------------------------------------------------------------------------
def foot(J, side, p, A, st, lift, strike, off, narrow=1., out=0., kick=0.):
    """Ankle and turn of one foot at phase p: heel strike, flat on the ground, rolls off over the ball, swings through."""
    an, ball = J[side + 'Foot'], J[side + 'ToeBase'] * [1, 0, 1]; heel = np.array([an[0], 0, J['heel']]); mid = (an[2]); m = 1 if side == 'Left' else -1; shift = np.array([(J['cx'] + (an[0] - J['cx']) * narrow) - an[0], 0, 0])
    def stance(s):
        z = A * (1 - 2 * s); a = -strike * (1 - ease(s / .16)); b = off * ease((s - .60) / .40) ; Q = R(a + b, m * out); piv = heel if a < 0 else ball; return Q @ (an - piv) + piv + [0, 0, z] + shift, a + b
    if p < st: s = p / st; q, a = stance(s); return q, R(a, m * out), max(a, 0) * .75
    u = (p - st) / (1 - st); (q0, a0), (q1, a1) = stance(1.), stance(0.); k = ease(u); v = -2 * A * (1 - st) / st; h = u * u * (3 - 2 * u); z = q0[2] * (1 - h) + q1[2] * h + v * .55 * (u * (1 - u) ** 2 - u * u * (1 - u))
    y = q0[1] * (1 - k) + q1[1] * k + lift * np.sin(np.pi * u ** .8) ** 1.5; a = a0 * (1 - ease(u / .75)) + a1 * ease((u - .35) / .65); b = np.sin(np.pi * np.clip(u / .62, 0, 1)) ** 2 * kick; return np.array([q0[0], y + b * .9, z - b * .45]), R(a + b * 260, m * out), a0 * .75 * (1 - ease(u / .4))


def gait(J, n, dur, A, st, lift, strike, off, drop, bob, sway, yaw, roll, turn, lean, swing, bend, tuck, narrow=.75, out=5, arms=None, high=None, cycles=1, look=0., kick=0.):
    """One or more steps with each foot. A: half the way of a foot on the ground, st: share of the cycle it stays there."""
    c = st / 2; frames = []; T = np.linspace(0, dur * cycles, n * cycles + 1)
    for t in T:
        p = (t / dur) % 1; w = np.cos(TAU * p); s = np.cos(TAU * (p - c)); hips = R(lean * .35, -yaw * w, roll * s); mv = np.array([sway * s, -drop + bob * np.cos(2 * TAU * (p - (c if high is None else high))), 0])
        chest = R(lean, turn * w, -roll * .35 * s); head = R(lean * .15 + .8 * np.cos(2 * TAU * (p - c - .08)), turn * .15 * w + look * np.sin(TAU * t / T[-1]), 0); a = {}
        for side, m in SIDES:
            q = np.cos(TAU * (p - .03)) * m; f = max(-q, 0); a[side] = dict(up=R(swing[0] * q - swing[1], 0, -m * tuck), bend=bend[0] + bend[1] * f, hand=R(-4 * np.cos(TAU * (p - .12)) * m))
        if arms: a.update(arms(t / dur, chest, hips))
        frames.append(pose(J, hips, mv, chest, head, a, {'Left': foot(J, 'Left', p, A, st, lift, strike, off, narrow, out, kick), 'Right': foot(J, 'Right', (p + .5) % 1, A, st, lift, strike, off, narrow, out, kick)}))
    return T, frames


def tear(mesh, names, rest, runs, zone):
    """Removes slivers that the generator welded between limbs, cloth and body: whatever is pulled far apart in any clip.
    rest: resting world matrices, runs: list of dict bone -> moving matrices (F, 4, 4)."""
    import trimesh
    v, f, w = mesh['pos'], mesh['idx'], mesh['w']; cen = v[f].mean(1); cand = np.nonzero(zone(cen) & ~mesh['cloth'][f].all(1))[0]; g = f[cand]; use, inv = np.unique(g, return_inverse=True); g = inv.reshape(-1, 3); p = np.c_[v[use], np.ones(len(use))]; ww = w[use]
    E = lambda q: np.stack([np.linalg.norm(q[g[:, a]] - q[g[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1); r = E(p[:, :3]); bad = np.zeros(len(g), bool); act = [i for i in range(len(names)) if ww[:, i].any()]
    for D in runs:
        for k in range(0, len(next(iter(D.values()))), 3): q = sum(ww[:, i:i + 1] * (p @ D[names[i]][k].T)[:, :3] for i in act if names[i] in D); bad |= (E(q) > 2.2 * r + .022).any(1)
    f = np.delete(f, cand[bad], 0); key = np.unique(np.c_[np.round(v, 4), mesh['cloth']], axis=0, return_inverse=True)[1].reshape(-1); cc = trimesh.graph.connected_component_labels(key[f][:, [0, 1, 1, 2]].reshape(-1, 2), key.max() + 1)[key[f[:, 0]]]; size = np.bincount(cc)[cc]; loose = (size < 30) & zone(v[f].mean(1)) | (size < 10) & mesh['cloth'][f].all(1)
    print('torn slivers', int(bad.sum()), 'loose bits', int(loose.sum())); mesh['idx'] = f[~loose]; del mesh['cloth']


# ---- key poses ---------------------------------------------------------------------------------------
def keys(T, at_, vals):
    """Smooth run through key values, without overshoot."""
    v = np.array(vals, float); return PchipInterpolator(at_, v, axis=0)(T)
def key_turns(T, at_, mats):
    """Smooth run through key turns."""
    from scipy.spatial.transform import RotationSpline
    return RotationSpline(at_, Ro.from_matrix(np.array(mats)))(T).as_matrix()


def stand(J, spread=1., fwd=(0, 0), out=(8, 8), y=(0, 0), pitch=(0, 0)):
    """Feet on the ground, `fwd` metres in front of the resting place."""
    o = {}
    for i, (side, m) in enumerate(SIDES):
        an, ball = J[side + 'Foot'], J[side + 'ToeBase'] * [1, 0, 1]; Q = R(pitch[i], m * out[i]); o[side] = (Q @ (an - ball) + ball + [m * abs(an[0] - J['cx']) * (spread - 1), y[i], fwd[i]], Q, pitch[i] * .8)
    return o


def idle(J, arms, dur=4., n=60, drop=.008, out=8, spread=.85):
    """Breathes, shifts the weight a little and looks around."""
    T = np.linspace(0, dur, n + 1); F = []; feet = stand(J, spread=spread, out=(out, out))
    for t in T:
        p = t / dur; b = np.sin(TAU * p * 2); s = np.sin(TAU * p); F.append(pose(J, R(0, 1.5 * s, .8 * s), (.010 * s, -drop + .0015 * b, 0), R(1 - .9 * b, 1.0 * s, -.6 * s), R(.8 * np.sin(TAU * p + 1), 7 * np.sin(TAU * p - .6), 1.2 * s), arms(b, s), feet))
    return T, F


def cheer(J, right, left, dur=2.4, n=72, hop=.035):
    """Fist in the air, two pumps per round. right, left: k (0 low, 1 high) -> arm."""
    T = np.linspace(0, dur, n + 1); F = []
    for t in T:
        p = t / dur; k = .5 - .5 * np.cos(TAU * 2 * p); k = k ** .8; s = np.sin(TAU * p); feet = stand(J, spread=1.0, out=(10, 10), pitch=(9 * k, 9 * k))
        F.append(pose(J, R(2, 3 * s, 1.5 * s), (.012 * s, -.012 - hop * (1 - k), 0), R(3 - 7 * k, 5 * s, -1.5 * s), R(2 - 9 * k, 6 * s, 2 * s), {'Right': right(k), 'Left': left(1 - .6 * k)}, feet))
    return T, F


def retarget(sk, J, name, floor):
    """Old clip around the measured joints; `floor` gives the lowest point of the body for a pose."""
    T, loc = sk.local(sk.clips[name]); W = sk.world(loc); D = {b: sk.delta(W, b) for b in sk.order}; out = []; par = lambda b: sk.n[b]['parent']
    for i in range(len(T)):
        q = {'Armature': np.eye(4), 'miss': 0}
        for b in sk.order:
            if par(b): Q = D[b][i][:3, :3]; q[b] = at(Q, J.get(b, sk.rest[b][:3, 3]), (go(D[b][i], J['Hips']) if b == 'Hips' else go(q[par(b)], J.get(b, sk.rest[b][:3, 3]))))
        y = floor(q); up = np.eye(4); up[1, 3] = -y; out.append({k: up @ m if k not in ('miss', 'Armature') else m for k, m in q.items()})
    return T, out


def floor_of(v, W, names, step=7):
    p = np.c_[v, np.ones(len(v))][::step]; w = W[::step]
    return lambda q: float(sum(w[:, i] * (p @ q[b][1]) for i, b in enumerate(names) if b in q and w[:, i].any()).min())


def slash(J, grip, turn, n=42, dur=1.4):
    """Sword stroke from the right shoulder down to the left hip, with a step into it.
    grip: rest place of the handle in the right hand, turn(blade, edge) -> turn of the hand."""
    T = np.linspace(0, dur, n + 1); t = np.array([0, .42, .52, .66, .76, .98, 1.4]); K = lambda *v: keys(T, t, v); c = J['cx']
    G = K((-.17, .88, .25), (-.27, 1.20, -.02), (-.26, 1.21, -.02), (-.06, 1.03, .36), (.14, .80, .27), (.10, .80, .27), (-.17, .88, .25))
    B = [((.10, .80, .60), (0, -.60, .80)), ((-.25, .55, -.80), (.1, .85, .50)), ((-.25, .45, -.85), (.1, .85, .45)), ((.25, .40, .88), (.45, -.85, .30)), ((.75, -.45, .48), (-.2, -.85, -.45)), ((.75, -.40, .52), (-.2, -.85, -.40)), ((.10, .80, .60), (0, -.60, .80))]
    H = key_turns(T, t, [turn(*b) for b in B]); tw = K(-8, -38, -40, 18, 42, 38, -8); hp = K(-4, -16, -17, 12, 22, 20, -4); ln = K(5, -3, -3, 14, 17, 15, 5); st_ = K(0, 0, .15, 1, 1, .9, 0); z = K(0, -.030, -.025, .060, .070, .060, 0); y = K(-.030, -.015, -.018, -.055, -.060, -.055, -.030); lu = K(-38, -52, -52, -10, 12, 6, -38); lb = K(75, 70, 70, 70, 62, 62, 75); F = []
    for i in range(len(T)):
        k = st_[i]; feet = stand(J, spread=1.12, fwd=(.05 + .10 * k, -.10), out=(4, 26), y=(.035 * np.sin(np.pi * np.clip(k, 0, 1)) ** 2, 0), pitch=(0, 16 * k))
        F.append(pose(J, R(ln[i] * .3, hp[i]), (0, y[i], z[i]), R(ln[i], tw[i]), R(4 + .2 * ln[i], .15 * tw[i]), {'Right': dict(wrist=np.array([c, 0, 0]) + G[i] - H[i] @ (grip - J['RightHand']), hand=H[i], pole=(-.8, -.55, -.25)), 'Left': dict(up=R(lu[i], 0, 6), bend=lb[i])}, feet))
    return T, F


# ---- weights ------------------------------------------------------------------------------------------
def body_weights(names, J, v, own, skirt, st, hem=.27, follow=.95, split=.10):
    """Torso and legs along the measured joints. own: share of the body per vertex (without arms, head, cloth),
    skirt: 0..1 for tunic or apron, which follow both thighs smoothly instead of splitting in the middle."""
    y = v[:, 1]; x = v[:, 0] - J['cx']; W = np.zeros((len(v), len(names)), np.float32); ix = names.index; hy = J['LeftUpLeg'][1]
    up = 1 - st(hy + .03, hy - .10, y); sk = st(hy + .03, hy - hem, y) * follow * (1 - .4 * st(.12, .20, np.abs(x)) * (split < .1)); leg = (1 - up) * (1 - skirt) + sk * skirt; left = st(-.025, .025, x) * (1 - skirt) + st(-split, split, x) * skirt
    rest = own * (1 - leg); C = ['Hips', 'Spine02', 'Spine01', 'Spine']
    for a, b in zip(C, C[1:] + [None]):
        if b: t = st(J[b][1] - .055, J[b][1] + .055, y); W[:, ix(a)] += rest * (1 - t); rest = rest * t
        else: W[:, ix(a)] += rest
    for side, m in SIDES:
        l = own * leg * (left if m > 0 else 1 - left); kn, an, to = [J[side + b] for b in ('Leg', 'Foot', 'ToeBase')]; k = st(kn[1] + .05, kn[1] - .05, y) * (1 - skirt); a = st(an[1] + .035, an[1] - .025, y); t = st(to[2] - .025, to[2] + .025, v[:, 2]) * a
        W[:, ix(side + 'UpLeg')] += l * (1 - k); W[:, ix(side + 'Leg')] += l * k * (1 - a); W[:, ix(side + 'Foot')] += l * k * a * (1 - t); W[:, ix(side + 'ToeBase')] += l * k * a * t
    return W
