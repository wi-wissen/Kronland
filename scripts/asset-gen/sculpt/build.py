"""python build.py nelia|smith|neliaown|smithown <workDir>   -> <workDir>/<name>.json + textures, then pack.mjs (textures from repaint.py)"""
import sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial.transform import Rotation as Ro
import anim
from anim import *

what, wd = sys.argv[1], sys.argv[2]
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


if __name__ == '__main__':
    import bake as bk
    name = what
    if what in ('smith', 'smithown'):
        import smith as m; sk = Skel(f'{wd}/Smith.skel.json'); mesh, col, nor, rig, ham = m.make(wd, own='SmithOwn' if what == 'smithown' else None); clips = {k: m.clip(sk, k) for k in ('idle', 'walk', 'run', 'carry', 'cheer', 'die')}; clips['hammer'] = m.forge(sk, ham)
    else:
        import nelia as m; sk = Skel(f'{wd}/Nelia.skel.json'); mesh, col, nor, rig, lid = (m.make_own if what == 'neliaown' else m.make)(wd); clips = all_clips(sk, rig, CAPE_SETS, lid, .007)
    bk.save(f'{wd}/{name}', mesh, col, nor, rig, clips); print('saved', name)
