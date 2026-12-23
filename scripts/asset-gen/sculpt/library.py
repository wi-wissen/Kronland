"""Shared movement: takes the clips that every figure of the game has in common off figures whose skeleton fits, and
puts them on any figure whose joints were measured on the mesh (J, see moves.py).

  python library.py <work dir>      Serf + Swordsman (extract.mjs) -> motions.json

Stored per frame, free of any skeleton: turns of hips, chest, head, hands and feet against the resting body, and the
places of the joints. `play` keeps the directions of the limbs and gives them the lengths of the new figure."""
import json, os, sys, numpy as np
from scipy.spatial.transform import Rotation as Ro
import moves as mv

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motions.json')
TURN = ['Hips', 'Spine', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase']
SPOT = ['Hips'] + [s + b for s in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand', 'UpLeg', 'Leg', 'Foot', 'ToeBase')]
CLIPS = {'walk': ('Serf', None), 'idle': ('Serf', None), 'run': ('Serf', None), 'cheer': ('Serf', (0, 6.9)), 'attack': ('Swordsman', None), 'die': ('Serf', None)}           # clip: figure, part of it


def blade(wd, model, sk):
    """Direction of the weapon in the resting right hand, from the mesh."""
    m = json.load(open(f'{wd}/{model}.near.json')); T = np.array(m['toWorld']).reshape(4, 4).T; v = np.array(m['POSITION']).reshape(-1, 3) @ T[:3, :3].T + T[:3, 3]; j = np.array(m['JOINTS_0']).reshape(-1, 4); w = np.array(m['WEIGHTS_0']).reshape(-1, 4); w = w / w.sum(1, keepdims=True)
    own = (w * (j == m['joints'].index('RightHand'))).sum(1) > .95; h = sk.rest['RightHand'][:3, 3]; p = v[own]; far = p[np.linalg.norm(p - h, axis=1) > .35]; tip = far[np.argmax(np.linalg.norm(far - h, axis=1))]
    ax = np.linalg.svd(far - far.mean(0), full_matrices=False)[2][0]; return ax * np.sign(ax @ (tip - h))


def take(sk, clip, span=None, weapon=None, fps=30):
    T, loc = sk.local(sk.clips[clip]); W = sk.world(loc); D = {b: sk.delta(W, b) for b in TURN}; a, b = span or (T[0], T[-1]); n = round((b - a) * fps); t = np.linspace(a, b, n + 1); from scipy.spatial.transform import Slerp
    rot = lambda M: np.round(Slerp(T, Ro.from_matrix(M[:, :3, :3]))(np.clip(t, T[0], T[-1])).as_quat(), 4).tolist(); pos = lambda b: np.round(np.stack([np.interp(t, T, W[b][:, i, 3]) for i in range(3)], 1), 4).tolist()
    o = dict(dur=round(float(b - a), 4), rest={k: np.round(sk.rest[k][:3, 3], 4).tolist() for k in SPOT}, turn={k: rot(D[k]) for k in TURN}, spot={k: pos(k) for k in SPOT})
    if weapon is not None: o['blade'] = np.round(weapon, 4).tolist()
    return o


def swing(a, b):
    """Shortest turn that brings direction a to b."""
    a, b = mv.unit(a), mv.unit(b); v = np.cross(a, b); n = np.linalg.norm(v); return np.eye(3) if n < 1e-7 else Ro.from_rotvec(v / n * np.arctan2(n, a @ b)).as_matrix()


def play(J, name, hold=None, floor=None, loop=.3, arms_out=0., legs_out=0., calm=.65, amount=1., mirror=False, carry={}, lie=False):
    """Clip `name` for the figure with joints J. hold(blade, edge) -> turn of the right hand that carries a weapon.
    floor(pose) -> lowest point of the body. calm: share of the nodding against the chest, big heads need less.
    amount: below 1 the clip stays closer to its average pose. mirror: swaps left and right, for a weapon in the left hand.
    carry: side -> function (step, shoulder, wrist, turn of the hand) that corrects a hand holding something.
    lie: the body always touches the ground, for falling down. Returns times and poses for moves.world."""
    m = json.load(open(FILE))[name]; r = {k: np.array(v) for k, v in m['rest'].items()}; Q = {k: Ro.from_quat(v).as_matrix() for k, v in m['turn'].items()}; P = {k: np.array(v) for k, v in m['spot'].items()}; n = len(P['Hips']); T = np.linspace(0, m['dur'], n); out = []
    if mirror:
        other = lambda b: b.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right'); flip = np.diag([-1., 1, 1])
        r, P = [{other(b): v * [-1, 1, 1] for b, v in d.items()} for d in (r, P)]; Q = {other(b): flip @ v @ flip for b, v in Q.items()}
    main = 'Left' if mirror else 'Right'; bl = np.array(m.get('blade', [0, 0, 1.])) * ([-1, 1, 1] if mirror else 1)
    leg = lambda q, s: sum(np.linalg.norm(q[s + a] - q[s + b]) for a, b in (('UpLeg', 'Leg'), ('Leg', 'Foot'))); k = np.mean([leg(J, s) / leg(r, s) for s in ('Left', 'Right')]); dirs = {b: Q[b] for b in Q}
    if amount < 1:
        for b in P: a = P[b].mean(0); P[b] = a + (P[b] - a) * amount
        for b in Q: a = Ro.from_matrix(Q[b]).mean().as_matrix(); Q[b] = np.stack([mv.between(a, q, amount) for q in Q[b]])
    if loop:                                                                          # the end runs back into the beginning
        e = max(2, round(loop * 30)); u = mv.ease(np.linspace(0, 1, e))
        for b in P: P[b][-e:] = P[b][-e:] * (1 - u[:, None]) + P[b][0] * u[:, None]
        for b in Q: Q[b][-e:] = np.stack([mv.between(Q[b][n - e + i], Q[b][0], u[i]) for i in range(e)])
    for i in range(n):
        hips, chest = Q['Hips'][i], Q['Spine'][i]; arms, legs = {}, {}; move = (P['Hips'][i] - r['Hips']) * k
        D = mv.pose(J, hips, move, chest)                                                # only to know where shoulders and hips are
        for s, sg in mv.SIDES:
            S = mv.go(D['Spine'], J[s + 'Arm']); U = mv.R(0, 0, -sg * -arms_out) @ mv.unit(P[s + 'ForeArm'][i] - P[s + 'Arm'][i]); F = mv.R(0, 0, sg * arms_out) @ mv.unit(P[s + 'Hand'][i] - P[s + 'ForeArm'][i]); a = np.linalg.norm(J[s + 'ForeArm'] - J[s + 'Arm']); b = np.linalg.norm(J[s + 'Hand'] - J[s + 'ForeArm'])
            H = Q[s + 'Hand'][i] @ swing(J[s + 'Hand'] - J[s + 'ForeArm'], r[s + 'Hand'] - r[s + 'ForeArm'])
            if hold and s == main: H = hold(Q[s + 'Hand'][i] @ bl, Q[s + 'Hand'][i] @ mv.unit(r[s + 'Hand'] - r[s + 'ForeArm']))
            w = S + U * a + F * b
            if s in carry: w, H = carry[s](i, S, w, H); d = w - S; full = np.linalg.norm(J[s + 'ForeArm'] - J[s + 'Arm']) + np.linalg.norm(J[s + 'Hand'] - J[s + 'ForeArm']); w = S + d * min(1, .985 * full / np.linalg.norm(d))
            arms[s] = dict(wrist=w, pole=U * a - (U * a + F * b) * .5, hand=H)
            A = P[s + 'Foot'][i] * k + J[s + 'Foot'] - r[s + 'Foot'] * k + [sg * legs_out, 0, 0]; flat = lambda q: (q[s + 'ToeBase'] - q[s + 'Foot']) * [1, 0, 1]; fix = swing(flat(J), flat(r)); FT = Q[s + 'Foot'][i] @ fix; toe = np.degrees(mv.twist(Q[s + 'ToeBase'][i].T @ Q[s + 'Foot'][i], np.array([1., 0, 0]))); hp = mv.go(D['Hips'], J[s + 'UpLeg']); knee = P[s + 'Leg'][i] - (P[s + 'UpLeg'][i] + P[s + 'Foot'][i]) / 2
            legs[s] = (A, FT, np.clip(toe, -5, 45), mv.unit(mv.unit(knee) + FT[:, 2] * .25))
        head = mv.between(chest, Q['Head'][i], calm); q = mv.pose(J, hips, move, chest, head, arms, legs)
        if q['miss'] > .004:                                                           # legs too short for the step: sink a little
            dn = np.array([0, min(q['miss'] * 1.3, .05), 0]); q = mv.pose(J, hips, move - dn, chest, head, {s: {**a, 'wrist': a['wrist'] - dn} for s, a in arms.items()}, legs)
        if floor:
            y = floor(q)
            if y < 0 or lie: up = np.eye(4); up[1, 3] = -y; q = {b: up @ M if b not in ('miss', 'Armature') else M for b, M in q.items()}
        out.append(q)
    return T, out


if __name__ == '__main__':
    from anim import Skel
    wd = sys.argv[1]; o = {}
    for c, (model, span) in CLIPS.items(): sk = Skel(f'{wd}/{model}.skel.json'); o[c] = take(sk, c, span, blade(wd, model, sk) if c == 'attack' else None); print(c, model, o[c]['dur'], o[c].get('blade'))
    json.dump(o, open(FILE, 'w'), separators=(',', ':')); print(os.path.getsize(FILE) // 1024, 'KB')
