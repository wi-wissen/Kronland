"""Clips: forward kinematics of the existing ones, simulated cloth/braid bones, hand-made forging clip."""
import json, numpy as np
from scipy.spatial.transform import Rotation as Ro, Slerp


class Skel:
    def __init__(s, file):
        d = json.load(open(file)); s.n = {n['name']: n for n in d['nodes']}; s.clips = d['clips']; s.order = []
        def add(k):
            if k in s.order: return
            if s.n[k]['parent']: add(s.n[k]['parent'])
            s.order.append(k)
        for k in s.n: add(k)
        s.rest = {k: np.array(s.n[k]['world']).reshape(4, 4).T for k in s.n}

    def local(s, clip=None):
        """name -> (t, r, sc) arrays over the frames."""
        F = len(clip[0]['times']) if clip else 1; o = {k: [np.tile(n['t'], (F, 1)), np.tile(n['r'], (F, 1)), np.tile(n['s'], (F, 1))] for k, n in s.n.items()}
        T = np.array(clip[0]['times']) if clip else np.zeros(1)
        for c in clip or []:
            v = np.array(c['values']).reshape(len(c['times']), -1); t = np.array(c['times'])
            i = {'translation': 0, 'rotation': 1, 'scale': 2}[c['path']]
            if len(t) != F or i == 1 and len(t) > 1 and not np.allclose(t, T): v = Slerp(t, Ro.from_quat(v))(np.clip(T, t[0], t[-1])).as_quat() if i == 1 and len(t) > 1 else np.stack([np.interp(T, t, v[:, k]) for k in range(v.shape[1])], 1)
            o[c['node']][i] = v
        return T, o

    def world(s, loc):
        F = len(next(iter(loc.values()))[0]); W = {}
        for k in s.order:
            t, r, c = loc[k]; M = np.tile(np.eye(4), (F, 1, 1)); M[:, :3, :3] = Ro.from_quat(r).as_matrix() * c[:, None, :]; M[:, :3, 3] = t; p = s.n[k]['parent']; W[k] = W[p] @ M if p else M
        return W

    def delta(s, W, k):
        """rest world -> posed world (rigid)."""
        return W[k] @ np.linalg.inv(s.rest[k])


def swing(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
    return Ro.identity() if np.linalg.norm(v) < 1e-7 else Ro.from_rotvec(v / np.linalg.norm(v) * np.arctan2(np.linalg.norm(v), c))


def chains(sk, W, T, rig, chain_list, wind=0., loop=True, coll=(), stiff=.10, damp=.90, tail=None, grav=5., ground=-9.):
    """Verlet strands hanging from animated bones. Returns bone -> (F,4,4) world delta."""
    F = len(T); dt = (T[-1] / max(F - 1, 1)) if F > 1 else 1 / 30; out = {}
    D = {k: sk.delta(W, k) for k in {rig.parent[c[0]] for c in chain_list} | {b for a, b, *_ in coll} | {a for a, *_ in coll}}
    cycles = (2 if T[-1] > 3 else 4) if loop else 1; sub = 3
    for ch in chain_list:
        root = rig.parent[ch[0]]; R0 = np.array([rig.pos[b] for b in ch] + [rig.pos[ch[-1]] + (tail or {}).get(ch[0], rig.pos[ch[-1]] - rig.pos[ch[-2]])], float)
        L = np.linalg.norm(np.diff(R0, axis=0), axis=1); tgt = lambda i: R0 @ D[root][i][:3, :3].T + D[root][i][:3, 3]
        P = tgt(0).copy(); Q = P.copy(); rec = np.zeros((F, *P.shape))
        for step in range(-20 * (not loop), F * cycles):
            i = max(step, 0) % F
            for u in range(sub):
                A = tgt(i); V = (P - Q) * damp; Q = P.copy(); h = dt / sub; P = P + V + np.array([0, -grav, 0]) * h * h; P[1:] += np.array([0, .25, -1]) * wind * h * h * (1 + .35 * np.sin(np.arange(1, len(P)) * 1.1 + 2 * np.pi * i / F * max(1, round(T[-1] * 1.4))))[:, None]
                P += (A - P) * stiff / sub * np.linspace(1.6, .35, len(P))[:, None]; P[0] = A[0]
                for _ in range(3):
                    for a, b, r in coll:
                        pa, pb = [(D[k][i] @ np.append(rig.pos[k], 1))[:3] for k in (a, b)]; d = pb - pa
                        for j in range(1, len(P)):
                            t = np.clip((P[j] - pa) @ d / (d @ d + 1e-9), 0, 1); e = P[j] - pa - t * d; l = np.linalg.norm(e)
                            if l < r:
                                e = e / max(l, 1e-6); back = D[root][i][:3, :3] @ np.array([0, 0, -1.]); e = e + back * .8; P[j] += e / np.linalg.norm(e) * (r - l)
                    for j in range(1, len(P)): e = P[j] - P[j - 1]; P[j] = P[j - 1] + e * L[j - 1] / max(np.linalg.norm(e), 1e-9)
                    P[1:, 1] = np.maximum(P[1:, 1], ground)
            rec[i] = P
        if loop and F > 8:                                            # close the loop
            k = min(8, F // 3); a = np.linspace(0, 1, k)[:, None, None]; rec[-k:] = rec[-k:] * (1 - a) + rec[0] * a
        for j, b in enumerate(ch):
            M = np.tile(np.eye(4), (F, 1, 1))
            for i in range(F):
                RR = Ro.from_matrix(D[root][i][:3, :3]); d = RR.apply(R0[j + 1] - R0[j]); r = swing(d, rec[i, j + 1] - rec[i, j]) * RR; M[i, :3, :3] = r.as_matrix(); M[i, :3, 3] = rec[i, j] - r.apply(rig.pos[b])
            out[b] = M
    return out


def rest_world(p): m = np.eye(4) * .01; m[3, 3] = 1; m[:3, 3] = p; return m


def channels(sk, W, rig, delta):
    """World deltas of the extra bones -> local TRS channels."""
    out = []
    for b, M in delta.items():
        pw = W[rig.parent[b]] if rig.parent[b] in W else np.stack([m @ rest_world(rig.pos[rig.parent[b]]) for m in delta[rig.parent[b]]]); L = np.linalg.inv(pw) @ (M @ rest_world(rig.pos[b]))
        s = np.linalg.norm(L[:, :3, 0], axis=1); q = Ro.from_matrix(L[:, :3, :3] / s[:, None, None]).as_quat()
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        out += [dict(node=b, path='translation', values=np.round(L[:, :3, 3], 4).ravel().tolist()), dict(node=b, path='rotation', values=np.round(q, 5).ravel().tolist())]
    return out


def on_parent(sk, W, rig, b, local):
    """Extra bone moved relative to its parent; local = (F,4,4) deltas in rest space."""
    return sk.delta(W, rig.parent[b]) @ local


def pulse(T, times, w=.075):
    return np.clip(sum(np.clip(1 - np.abs(T - t) / w, 0, 1) for t in times) * 1.6, 0, 1)


def rotx(a, c):
    M = np.tile(np.eye(4), (len(a), 1, 1)); R = Ro.from_euler('x', np.asarray(a, float)[:, None], degrees=True).as_matrix(); M[:, :3, :3] = R; M[:, :3, 3] = np.asarray(c) - R @ np.asarray(c); return M


def shift(a, v): M = np.tile(np.eye(4), (len(a), 1, 1)); M[:, :3, 3] = a[:, None] * np.asarray(v); return M
