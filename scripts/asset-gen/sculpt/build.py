"""python build.py nelia|smith <workDir>   -> <workDir>/<name>.json + textures, then pack.mjs (textures from repaint.py)"""
import sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial.transform import Rotation as Ro
import anim
from anim import *

what, wd = sys.argv[1], sys.argv[2]
LEGS = lambda r: [(a + 'UpLeg', a + 'Leg', r) for a in ('Left', 'Right')] + [(a + 'Leg', a + 'Foot', r * .85) for a in ('Left', 'Right')]
WIND = {'walk': 1.6, 'run': 3.2}; LOOPS = {'idle', 'walk', 'run', 'cheer', 'carry', 'hammer', 'attack'}


def blinks(T, name):
    return pulse(T, [1.1, 3.4, 3.62, 6.2]) if name == 'idle' else pulse(T, [1.5, 4.8, 8.0]) if name in ('cheer', 'carry') else pulse(T, [2.2]) if name == 'walk' else np.where(T > .9, 1., 0) * np.clip((T - .9) / .3, 0, 1) if name == 'die' else 0 * T


def clip_job(a):
    import nelia, moves as mv; name, sk, rig, sets, lid, body = a; T, poses, curl = nelia.motion(sk, name, *body, rig.names); W = mv.world(sk, poses); d = nelia.fingers({b: np.stack([f[b] for f in poses]) for b in ('LeftHand', 'RightHand')}, curl)
    for s in sets: d.update(chains(sk, W, T, rig, wind=WIND.get(name, 0) * s.get('wind', 1), loop=name in LOOPS, damp=.82 if name == 'die' else .90, **{k: v for k, v in s.items() if k != 'wind'}))
    b = 0 * T if what == 'nelia' else blinks(T, name)                       # the face of Nelia acts in face.py
    if b.any(): d['Lids'] = on_parent(sk, W, rig, 'Lids', lid_move(lid, b))
    tracks = mv.tracks(sk, W) + channels(sk, W, rig, d)
    if b.any(): tracks.append(dict(node='Lids', path='scale', values=np.repeat(np.where(b > .01, 1., .001), 3).tolist()))          # open lids shrink away inside the head
    return name, dict(times=np.round(T, 4).tolist(), tracks=tracks, replace=True, hide=['Hilt'] if name == 'attack' else ['Sword']), {**{b: np.stack([f[b] for f in poses]) for b in sk.order}, **{k: x for k, x in d.items() if k != 'Lids'}}


def all_clips(sk, rig, sets, lid, body, names=None):
    with ProcessPoolExecutor(2) as ex: return list(ex.map(clip_job, [(n, sk, rig, sets, lid, body) for n in (names or sk.clips)]))


def eyelid(center, deg): return ('rot', np.asarray(center, float), deg)
def lid_move(l, b): return rotx(b * l[2], l[1]) if l[0] == 'rot' else shift(b, l[1])


CAPE_SETS = [dict(chain_list=[[f'Cape{i}{j}' for j in range(4)] for i in 'LCR'], coll=LEGS(.095) + [('Hips', 'Spine01', .125)], stiff=.05, ground=.022, tail={f'Cape{i}0': np.array([0, -.20, -.03]) for i in 'LCR'}),
             dict(chain_list=[['Braid0', 'Braid1', 'Braid2']], stiff=.08, ground=.045, wind=1.2, coll=[('Spine01', 'neck', .165)], tail={'Braid0': np.array([0, -.16, -.004])})]


if __name__ == '__main__':
    import bake as bk
    name = what
    if what == 'smith':
        import smith as m; sk = Skel(f'{wd}/Smith.skel.json'); mesh, col, nor, rig, ham = m.make(wd); clips = {k: m.clip(sk, k, ham) for k in ('idle', 'walk', 'run', 'carry', 'cheer', 'die')}; clips['hammer'] = m.forge(sk, ham)
    else:
        import nelia as m, face, os, pickle; sk = Skel(f'{wd}/Nelia.skel.json'); keep = f'{wd}/stage.pkl'                        # KEEP=1: only the face changed, take body and clips from the last run
        if os.environ.get('KEEP'): made, done = pickle.load(open(keep, 'rb'))
        else: made = m.make(wd); done = all_clips(sk, made[3], CAPE_SETS, *made[4:], names=[*sk.clips, 'talk']); pickle.dump((made, done), open(keep, 'wb'))
        mesh, col, nor, rig, lid, body = made; plain = {k: v.copy() for k, v in mesh.items()}; mesh, col, nor = face.apply(mesh, col, nor, rig); clips = {k: c for k, c, _ in done}
        for k, c, d in done: c['tracks'] += face.tracks(sk, rig, {b: d[b] @ sk.rest[b] for b in sk.order}, np.array(c['times']), k)
        for x in (mesh, plain): m.mv.tear(x, rig.names, sk.rest, [d for _, _, d in done], lambda c: (c[:, 1] > .72) & (c[:, 1] < 1.10) & ((np.abs(c[:, 0]) > .12) | (c[:, 2] < -.10)))
        np.savez(f'{wd}/{name}.plain.npz', names=np.array(rig.names), **{k: plain[k] for k in ('pos', 'nor', 'tan', 'uv', 'w', 'idx', 'block')})              # without the pieces of the acting face: source of the far model
    if 'block' in mesh: np.savez(f'{wd}/{name}.npz', names=np.array(rig.names), **{k: mesh[k] for k in ('pos', 'nor', 'tan', 'uv', 'w', 'idx', 'block')})
    bk.save(f'{wd}/{name}', mesh, col, nor, rig, clips); print('saved', name)
    if 'block' in mesh: from clean import clean; clean(wd, name)
