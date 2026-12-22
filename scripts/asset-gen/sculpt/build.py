"""python build.py nelia|smith|upgrade <workDir> [game]   -> <workDir>/<name>.json + textures, then pack.mjs"""
import sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial.transform import Rotation as Ro
import anim
from anim import *

what, wd = sys.argv[1], sys.argv[2]; game = len(sys.argv) > 3
LEGS = lambda r: [(a + 'UpLeg', a + 'Leg', r) for a in ('Left', 'Right')] + [(a + 'Leg', a + 'Foot', r * .85) for a in ('Left', 'Right')]
WIND = {'walk': 1.6, 'run': 5.5}; LOOPS = {'idle', 'walk', 'run', 'cheer', 'carry', 'hammer', 'attack'}


def face_tracks(sk, W, T, rig, name, lid, brow):
    b = pulse(T, [1.1, 3.4, 3.62, 6.2]) if name == 'idle' else pulse(T, [1.5, 4.8, 8.0]) if name in ('cheer', 'carry') else pulse(T, [2.2]) if name == 'walk' else np.where(T > .9, 1., 0) * np.clip((T - .9) / .3, 0, 1) if name == 'die' else 0 * T
    up = {'cheer': .7, 'attack': -.8, 'die': .5}.get(name, 0) * np.ones(len(T)) + (.35 * np.sin(T * 2 * np.pi / T[-1]) if name == 'idle' else 0)
    if b.any(): yield 'Lids', on_parent(sk, W, rig, 'Lids', lid_move(lid, b))
    if up.any(): yield 'Brows', on_parent(sk, W, rig, 'Brows', shift(up * brow, (0, 1, 0)))


def clip_job(a):
    name, sk, rig, sets, lid, brow = a; T, loc = sk.local(sk.clips[name]); W = sk.world(loc); d = {}
    for s in sets: d.update(chains(sk, W, T, rig, wind=WIND.get(name, 0) * s.get('wind', 1), loop=name in LOOPS, **{k: v for k, v in s.items() if k != 'wind'}))
    for k, M in face_tracks(sk, W, T, rig, name, lid, brow): d[k] = M
    return name, dict(times=np.round(T, 4).tolist(), tracks=channels(sk, W, rig, d))


def all_clips(sk, rig, sets, lid, brow, names=None):
    with ProcessPoolExecutor(4) as ex: return dict(ex.map(clip_job, [(n, sk, rig, sets, lid, brow) for n in (names or sk.clips)]))


def eyelid(center, deg): return ('rot', np.asarray(center, float), deg)
def lid_move(l, b): return rotx(b * l[2], l[1]) if l[0] == 'rot' else shift(b, l[1])


CAPE_SETS = [dict(chain_list=[[f'Cape{i}{j}' for j in range(4)] for i in 'LCR'], coll=LEGS(.095) + [('Hips', 'Spine01', .125)], stiff=.05, tail={f'Cape{i}0': np.array([0, -.20, -.03]) for i in 'LCR'}),
             dict(chain_list=[['Braid0', 'Braid1', 'Braid2']], stiff=.08, wind=.4, coll=[('Spine01', 'neck', .165)], tail={'Braid0': np.array([0, -.16, -.004])})]


def forge(sk, rig, sm, n=48, dur=1.6):
    """One-handed forging: tongs hold the iron on the anvil, the hammer face really lands on it."""
    T = np.linspace(0, dur, n); _, loc = sk.local(sk.clips['idle']); base = {k: [v[0][:1], v[1][:1], v[2][:1]] for k, v in loc.items()}; W0 = {k: v[0] for k, v in sk.world(base).items()}
    f = T / dur; ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    up = ease(.10, .52, f) * (1 - np.clip((f - .60) / .155, 0, 1) ** 2.2); up = up + .10 * np.exp(-((f - .815) / .045) ** 2) * (f > .755); hit = np.exp(-np.clip(f - .755, 0, 9) / .05) * (f >= .755)
    J = sk.rest; D, Th, N = sm.D, sm.T, sm.N; mir = np.array([-1, 1, 1.]); HR = np.array([-.262, 0, 0]); top = sm.ANV + [0, sm.AY, 0]
    fr = lambda d, t: (lambda d, t: np.stack([t, d, np.cross(t, d)], 1))(d / np.linalg.norm(d), (lambda t: t / np.linalg.norm(t))(t - d * (t @ d) / (d @ d)))
    tracks = {b: [] for b in sk.order}
    for i in range(n):
        W = {}; lean = 13 + 5 * (1 - up[i]) + 2.5 * hit[i]; twist = 13 * up[i] - 5 * (1 - up[i])
        add = {'Spine02': Ro.from_euler('xy', [lean * .4, twist * -.3], degrees=True), 'Spine01': Ro.from_euler('xy', [lean * .35, twist * -.4], degrees=True), 'Spine': Ro.from_euler('xy', [lean * .25, twist * -.3], degrees=True),
               'neck': Ro.from_euler('xy', [6, twist * .5], degrees=True), 'Head': Ro.from_euler('xy', [7 - 4 * up[i], twist * .5], degrees=True)}
        for b in sk.order:                                             # body: idle stance plus lean and twist (world axes)
            p = sk.n[b]['parent']
            if not p: W[b] = W0[b]; continue
            W[b] = W[p] @ np.linalg.inv(W0[p]) @ W0[b]
            if b == 'Hips': W[b] = W[b].copy(); W[b][1, 3] -= .012 + .010 * (1 - up[i]) + .008 * hit[i]
            if b in add: W[b] = W[b].copy(); W[b][:3, :3] = add[b].as_matrix() @ W[b][:3, :3]
        for side in ('Left', 'Right'):
            m = np.ones(3) if side == 'Left' else mir
            if side == 'Left':                                         # iron lies on the anvil and jumps a little at the blow
                t = np.array([-.34, -.12, .93]); t /= np.linalg.norm(t); d = np.array([.10, -1, -.05]); tip = top + [.015, .010 + .006 * hit[i], -.01]; g = tip - t * .335
            else:
                a = up[i]; q = Ro.from_rotvec(np.radians(-112 * a) * np.array([.985, 0, .17])); t0 = np.array([.26, -.02, .965]); d0 = np.array([0, -1, -.02])
                t, d = q.apply(t0), q.apply(d0); g = (1 - a) * (top + np.array([-.005, .018, .0]) - t0 / np.linalg.norm(t0) * .262 - np.array([0, -1, 0]) * .083) + a * np.array([-.315, 1.12, .135]) + np.array([-.05, .02, .10]) * np.sin(np.pi * a)
            RT = fr(d, t); RR = fr(D * m, Th * m); Rh = RT @ RR.T; grip_off = (sm.GRIP - sm.WR) * m
            wrist = g - Rh @ grip_off; A, B, C = side + 'Arm', side + 'ForeArm', side + 'Hand'; S = W[A][:3, 3]
            l1 = np.linalg.norm(J[B][:3, 3] - J[A][:3, 3]); l2 = np.linalg.norm(J[C][:3, 3] - J[B][:3, 3]); v = wrist - S; L = np.linalg.norm(v); L2 = min(L, (l1 + l2) * .998); v = v / L
            err = L - L2; wrist = S + v * L2; pole = np.array([m[0] * .75, -.55, -.55]); pole -= v * (pole @ v); pole /= np.linalg.norm(pole)
            c = (l1 ** 2 + L2 ** 2 - l2 ** 2) / (2 * l1 * L2); E = S + v * l1 * c + pole * l1 * np.sqrt(max(0, 1 - c * c)); u, w = E - S, wrist - E
            if i in (0, n * 3 // 4 + 1, n // 2): print(side, i, 'reach error %.3f' % err)
            flex = lambda x, y: (lambda h: h / np.linalg.norm(h))(np.cross(x, y)); h = flex(u, w); hr = flex(D * m, Th * m)
            for bone, dirT, dirR, sec, secR, pos in ((A, u, J[B][:3, 3] - J[A][:3, 3], h, hr, S), (B, w, J[C][:3, 3] - J[B][:3, 3], None, None, E)):
                R = fr(dirT, sec) @ fr(dirR, secR).T if sec is not None else fr(dirT, .55 * np.cross(h, w / np.linalg.norm(w)) + .45 * t) @ fr(dirR, .55 * np.cross(hr, dirR / np.linalg.norm(dirR)) + .45 * Th * m).T
                W[bone] = J[bone].copy(); W[bone][:3, :3] = R @ J[bone][:3, :3]; W[bone][:3, 3] = pos
            W[C] = J[C].copy(); W[C][:3, :3] = Rh @ J[C][:3, :3]; W[C][:3, 3] = wrist
        for b in sk.order: tracks[b].append(W[b])
    W = {b: np.stack(v) for b, v in tracks.items()}; out = []
    for b in sk.order:
        p = sk.n[b]['parent']
        if not p: continue
        L = np.linalg.inv(W[p]) @ W[b]; s = np.linalg.norm(L[:, :3, 0], axis=1); q = Ro.from_matrix(L[:, :3, :3] / s[:, None, None]).as_quat()
        for i in range(1, n):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        out.append(dict(node=b, path='rotation', values=np.round(q, 5).ravel().tolist()))
        if b == 'Hips': out.append(dict(node=b, path='translation', values=np.round(L[:, :3, 3], 4).ravel().tolist()))
    d = chains(sk, W, T, rig, [['Apron0', 'Apron1']], stiff=.12, coll=LEGS(.115), tail={'Apron0': np.array([0, -.15, .02])})
    for k, M in face_tracks(sk, W, T, rig, 'hammer', eyelid(rig.pos['Lids'], 46), .010): d[k] = M
    d['Brows'] = on_parent(sk, W, rig, 'Brows', shift(-.004 * hit - .002, (0, 1, 0))); d['Lids'] = on_parent(sk, W, rig, 'Lids', rotx(30 * np.exp(-((f - .775) / .035) ** 2), rig.pos['Lids']))
    return dict(times=np.round(T, 4).tolist(), tracks=out + channels(sk, W, rig, d), replace=True)


if __name__ == '__main__':
    import bake as bk
    size, level = (1024, 'game') if game else (2048, 'tris'); name = what + ('.lod1' if game else '')
    if what == 'nelia':
        import nelia as m; sk = Skel(f'{wd}/Nelia.skel.json'); rig = m.make_rig(f'{wd}/Nelia.skel.json'); clips = all_clips(sk, rig, CAPE_SETS, eyelid(rig.pos['Lids'], 52), .010)
    elif what == 'smith':
        import smith as m; sk = Skel(f'{wd}/Serf.skel.json'); rig = m.make_rig(f'{wd}/Serf.skel.json'); keep = ['idle', 'walk', 'run', 'carry', 'cheer', 'die']
        clips = all_clips(sk, rig, [dict(chain_list=[['Apron0', 'Apron1']], stiff=.12, wind=0, coll=LEGS(.115), tail={'Apron0': np.array([0, -.15, .02])})], eyelid(rig.pos['Lids'], 46), .010, keep)
        for k, c in clips.items(): c['hide'] = ['Anvil', 'Tongs']
        clips['hammer'] = forge(sk, rig, m)
    if what != 'upgrade': mesh, col, nor = bk.bake(m.parts(rig), size, level, 1.0 if game else .85)
    else:
        import upgrade as m; sk = Skel(f'{wd}/Nelia.skel.json'); mesh, col, nor, rig, lid = m.make(wd); clips = all_clips(sk, rig, CAPE_SETS, lid, .007)
    bk.save(f'{wd}/{name}', mesh, col, nor, rig, clips); print('saved', name)
