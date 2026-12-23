"""Repairs a generated figure from a few measured numbers (FIG): joints, outline of the body, the thing in its hand.

  python mend.py <Model> <work dir>        after extract.mjs; pack with pack.mjs <work dir>/<model> <Model> <out.glb>

Face, mesh and painting stay. New: weights along joints that sit inside the body, a clean and rigid tool, a rigid head, and
the shared movement of library.py. `body` gives, per side, how far the body reaches out without the arm at some heights."""
import json, sys, numpy as np
from PIL import Image
import bake as bk, library as lib, moves as mv
from anim import Skel
from nelia import tangents, flat_tangents
from rig import Rig
from sdf import F, V, Part, step, smin, cone, ell, noise, hexc, mix

both = lambda b, x, y, z: {'Left' + b: V(x, y, z), 'Right' + b: V(-x, y, z)}
R = mv.R


# ---- Orrin: walking stick in the left hand -----------------------------------------------------------
STICK = (V(.314, .0, .213), V(.431, 1.02, .205))
def stick(p):
    a, b = STICK; u = mv.unit(b - a).astype(F); at = lambda t: a + u * t; d = cone(p, at(.02), at(.955), .0125, .0185)
    d = smin(d, ell(p, at(.985), V(.044, .044, .044)), .006); d = np.minimum(d, cone(p, at(.900), at(.930), .024, .031) - .002)
    return np.minimum(d, cone(p, at(.012), at(.085), .0145, .0150)) * .85
def stick_col(p, n):
    a, b = STICK; u = mv.unit(b - a).astype(F); t = (p - a) @ u; g = noise(p * V(1, .12, 1), 90, 3); wood = mix(hexc('4a2817')[None], hexc('70401f')[None], np.clip(.5 + g, 0, 1)[:, None]); brass = np.repeat(hexc('b8863c')[None], len(p), 0) * (1 + .12 * noise(p, 30, 4))[:, None]
    return np.where(((t > .885) | (t < .088))[:, None], brass, wood).astype(F)


OCHRE, RED, LEATHER, LINEN, BRASS = [hexc(h) for h in ('b0752a', '96301c', '7a4526', 'e9dcc0', 'c9a052')]
def sleeves(J, bend):
    """New sleeves, cuffs and a lining under the coat: the generated ones are full of holes even at rest."""
    out = []
    for s, m in mv.SIDES:
        sh, el, wr = [J[s + b].astype(F) for b in ('Arm', 'ForeArm', 'Hand')]; u, f = mv.unit(el - sh).astype(F), mv.unit(wr - el).astype(F); n = np.linalg.norm(wr - el); side = mv.unit(np.cross(f, [0, 0, 1.]) * -m + [m * .2, 0, .5]).astype(F); side = mv.unit(side - f * (side @ f)).astype(F); other = np.cross(f, side).astype(F)
        def cloth(p, sh=sh, el=el, u=u, f=f, n=n):
            d = smin(cone(p, sh + u * .02, el, .076, .074), cone(p, el, el + f * n * .55, .074, .070), .03); t = (p - sh) @ u; near = step(.10, .0, np.abs(t - np.linalg.norm(el - sh)))
            return (d + .0045 * np.sin(t * 105 + 5 * noise(p, 9, 2)) * near + .004 * noise(p, 16, 5)) * .8
        def cloth_col(p, nn, el=el, u=u, f=f, sh=sh, m=m):
            k = np.cross(u, [0, 0, 1.]).astype(F); a = (p - sh) @ mv.unit(k).astype(F) * -m; c = np.where((a < -.012)[:, None], RED, OCHRE) * (1 + .13 * noise(p, 40, 6) + .10 * noise(p, 9, 7))[:, None]; seam = np.abs(a + .012); t = (p - sh) @ u
            dark = (seam < .0022) | (seam < .010) & (np.abs((t / .021) % 1 - .5) < .07); return np.where(dark[:, None], c * .35, c).astype(F)
        def cuff(p, el=el, f=f, n=n, side=side, other=other):
            a, b = el + f * n * .20, el + f * (n + .012); d = np.maximum(cone(p, a, b, .099, .086), np.maximum(-(p - a) @ f, (p - b) @ f)); t = (p - a) @ f; d = d - .003 * step(.010, .004, np.minimum(t, np.linalg.norm(b - a) - t))
            for q in knobs(el, f, n, side, other): d = np.minimum(d, ell(p, q, V(.013, .013, .013)))
            return (d - .002) * .85
        def cuff_col(p, nn, el=el, f=f, n=n, side=side, other=other):
            c = LEATHER * (1 + .28 * noise(p, 22, 8) + .16 * noise(p, 75, 9))[:, None]; near = np.min([np.linalg.norm(p - q, axis=1) for q in knobs(el, f, n, side, other)], 0); return np.where((near < .024)[:, None], BRASS, c).astype(F)
        cuff_box = [el, wr, el + f * n * .2, wr + f * .03]
        def linen(p, wr=wr, f=f): a, b = wr - f * .02, wr + f * .024; return np.maximum(cone(p, a, b, .064, .060), (p - b) @ f) - .003
        w = lambda q, s=s: bend(q, s)
        for name, fn, col, pts, tris in (('Sleeve', cloth, cloth_col, [sh, el, wr], 700), ('Cuff', cuff, cuff_col, cuff_box, 900), ('Linen', linen, lambda p, nn: np.repeat(LINEN[None], len(p), 0) * (1 + .06 * noise(p, 60, 3))[:, None], [wr, wr + f * .03], 160)):
            q = np.array(pts); out.append((name + s, q.min(0) - .13, q.max(0) + .13, fn, col, w, tris))
    def lining(p): y = p[..., 1]; k = np.interp(y, [.40, .58, .74, .90, 1.0], [.80, .84, .90, 1.0, .80]).astype(F); q = np.stack([p[..., 0] / k, y * 0, (p[..., 2] + .025) / k], -1); return np.maximum(ell(q, V(0, 0, 0), V(.236, 1, .108)), np.maximum(.42 - y, y - .97)) * .7
    out.append(('Lining', np.array([-.27, .38, -.22]), np.array([.27, 1.0, .15]), lining, lambda p, nn: np.repeat((RED * .8)[None], len(p), 0) * (1 + .1 * noise(p, 20, 4))[:, None], 'body', 500)); return out
def knobs(el, f, n, side, other): return [el + f * n * t + (side * np.cos(a) + other * np.sin(a)) * r for t, r in ((.42, .099), (.80, .092)) for a in (-.75, .75)]


def orrin_clip(name, J, floor):
    a, b = STICK; T = mv.unit(b - a); rest = J['LeftHand'] - J['LeftArm']; n = {}
    def held(up=.0, back=.45, tilt=0., reach=1.):
        """The stick stays upright in front of him, the arm keeps only a part of its swing."""
        def f(i, S, w, H): d = (w - S - n.setdefault('w', w - S)) * back; q = S + rest * reach + d + [0, up, 0]; return q, R(tilt + d[2] * 60, 0, 0)
        return f
    if name == 'idle': return lib.play(J, name, floor=floor, loop=1., amount=.4, carry={'Left': lambda i, S, w, H: (J['LeftHand'] + (S - J['LeftArm']) * [.0, .0, .0], np.eye(3))})
    if name == 'walk': return lib.play(J, name, floor=floor, calm=1., carry={'Left': held(.045, .55)})
    if name == 'run': return lib.play(J, name, floor=floor, carry={'Left': held(.10, .55, 38)})
    if name == 'cheer': return lib.play(J, name, floor=floor, arms_out=8, carry={'Left': lambda i, S, w, H: (np.maximum(w, [J['LeftHand'][0] * .8, J['LeftHand'][1] + .02, .10]), R(-8, 0, 6))})
    if name == 'attack': return lib.play(J, name, floor=floor, mirror=True, hold=lambda bl, e: mv.base(bl, e) @ mv.base(-T, mv.unit(J['LeftHand'] - J['LeftForeArm'])).T)
    return lib.play(J, name, floor=floor, loop=0, lie=True)


FIG = {'Orrin': dict(
    J={'Hips': V(0, .62, 0), 'Spine02': V(0, .70, 0), 'Spine01': V(0, .80, 0), 'Spine': V(0, .91, -.01), 'neck': V(0, 1.04, -.03), 'Head': V(0, 1.10, -.02), 'cx': 0., 'heel': -.125,
       'LeftArm': V(.195, .985, -.035), 'LeftForeArm': V(.300, .800, -.040), 'LeftHand': V(.365, .785, .120), 'RightArm': V(-.195, .985, -.035), 'RightForeArm': V(-.345, .820, -.030), 'RightHand': V(-.425, .665, .020),
       **both('UpLeg', .100, .560, -.005), **both('Leg', .130, .330, -.010), **both('Foot', .150, .125, -.030), **both('ToeBase', .175, .030, .085)},
    body={'Left': ((.40, .66, .685, .72, .80, .90, .97), (.40, .36, .27, .250, .235, .228, .22)), 'Right': ((.40, .60, .72, .80, .90, .97), (.36, .320, .295, .245, .235, .22))}, hem=.30, head=1.13, tool=('LeftHand', STICK, stick, stick_col), sleeves=sleeves, keep=.10, clip=orrin_clip)}


def kinds(fig, v, at):
    """What a vertex belongs to, from place and colour: head, tool, trousers and boots."""
    J = fig['J']; y = v[:, 1]; hi, lo = at.max(1), at.min(1); grey = (hi - lo < .20) & (hi < .68); magenta = np.minimum(at[:, 0], at[:, 2]) - at[:, 1] > .15; skin = (at[:, 0] > .76) & (at[:, 1] < .74) & (at[:, 2] > .28)
    h = np.where(y > fig['head'], 1, np.where((y > .99) & (grey | magenta), 1, np.where(skin, step(1.03, 1.10, y), 0)))
    a, b = fig['tool'][1]; u = mv.unit(b - a); t = (v - a) @ u; d = np.linalg.norm(v - a - t[:, None] * u, axis=1); tool = (d < np.where(t > .86, .062, .030)) & ~skin
    leg = np.zeros(len(v), bool)
    for s, m in mv.SIDES:
        k = np.interp(y, [J[s + b][1] for b in ('Foot', 'Leg', 'UpLeg')], [J[s + b][0] for b in ('Foot', 'Leg', 'UpLeg')]); z = np.interp(y, [.1, .33, .56], [0, -.01, -.005]); r = np.hypot(v[:, 0] - k, v[:, 2] - z); leg |= (y < .25) | (y < .315) & (r < .122) | (y < .60) & (hi < .40) & (r < .135)
    return h, tool, leg & ~tool


def make(wd, name):
    fig = FIG[name]; J = fig['J']; d = json.load(open(f'{wd}/{name}.near.json')); M = np.array(d['toWorld']).reshape(4, 4).T; v = (np.array(d['POSITION']).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(F); f = np.array(d['idx']).reshape(-1, 3); n = bk.norm(np.array(d['NORMAL']).reshape(-1, 3) @ M[:3, :3].T).astype(F); uv = np.array(d['TEXCOORD_0'], F).reshape(-1, 2); tn = tangents(d, M)
    load = lambda k: np.asarray(Image.open(f'{wd}/{name}.{k}.png').convert('RGB'), F) / 255; tex, nrm = load('color'), load('normal'); S = len(tex); nrm = nrm if len(nrm) == S else np.asarray(Image.open(f'{wd}/{name}.normal.png').convert('RGB').resize((S, S)), F) / 255
    c = v[f].mean(1); u = uv[f].mean(1); pick = lambda q: tex[(q[:, 1] * S).astype(int).clip(0, S - 1), (q[:, 0] * S).astype(int).clip(0, S - 1)]
    at = np.zeros((len(v), 3), F); cnt = np.zeros(len(v)); inside = [pick((uv[f] * np.array(w)[None, :, None]).sum(1)) for w in ((.7, .15, .15), (.15, .7, .15), (.15, .15, .7))]
    for i in range(3): np.add.at(at, f[:, i], inside[i]); np.add.at(cnt, f[:, i], 1)
    at /= np.maximum(cnt, 1)[:, None]                                                    # colour just inside the triangles, not on the seam
    rig = Rig(f'{wd}/{name}.skel.json'); ix = rig.names.index; weld = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].reshape(-1); m = weld.max() + 1; e = weld[np.r_[f[:, :2], f[:, 1:], f[:, ::2]]]; e = np.r_[e, e[:, ::-1]]; mean = lambda x: np.bincount(weld, x, m) / np.bincount(weld, minlength=m); deg = np.maximum(np.bincount(e[:, 0], minlength=m), 1)
    def soft(x, zone, rounds):
        q = mean(x); z = mean(zone.astype(float)) * .75
        for _ in range(rounds): q = q * (1 - z) + z * np.bincount(e[:, 0], q[e[:, 1]], m) / deg
        return q[weld]
    y = v[:, 1]; head, tool, leg = kinds(fig, v, at)
    # ---- arms: beyond the outline of the body and close to the bones of the arm
    W = np.zeros((len(v), len(rig.names)), F); arm = np.zeros(len(v))
    for s, sg in mv.SIDES:
        sh, el, wr = [J[s + b] for b in ('Arm', 'ForeArm', 'Hand')]; end = wr + mv.unit(wr - el) * .16; near = np.full(len(v), 9.); wide = np.interp(y, *fig['body'][s])
        for a, b in ((sh, el), (el, wr), (wr, end)): q = b - a; t = np.clip((v - a) @ q / (q @ q), 0, 1); near = np.minimum(near, np.linalg.norm(v - a - t[:, None] * q, axis=1))
        x = v[:, 0] * sg; up = step(-.045, .055, (v - sh) @ mv.unit([sg * .85, -.30, 0])); on = np.where(y > .93, up * (x > .08), (x > wide) & (near < .150)) * (near < .17); on = soft(on, (y > .84) & (x > .10) & (x < .30), 8) * (x > 0); arm += on
        k1 = step(-.040, .040, (v - el) @ mv.unit(mv.unit(wr - el) + mv.unit(el - sh))); k2 = step(-.022, .022, (v - wr) @ mv.unit(wr - el)); W[:, ix(s + 'Arm')] += on * (1 - k1); W[:, ix(s + 'ForeArm')] += on * k1 * (1 - k2); W[:, ix(s + 'Hand')] += on * k1 * k2
    head = soft(head, (y > 1.0) & (y < fig['head'] + .02) & (np.abs(v[:, 0]) < .16), 2) * np.where(y > fig['head'], 1, 1); W *= (1 - head)[:, None]; own = np.clip(1 - arm, 0, 1) * (1 - head); W += mv.body_weights(rig.names, J, v, own, 1 - leg.astype(F), step, hem=fig['hem']); W[:, ix('Head')] += head; W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    # ---- broken sleeves go: everything between the shoulder and the wrist
    def bend(q, s):
        sh, el, wr = [J[s + b] for b in ('Arm', 'ForeArm', 'Hand')]; k = step(-.060, .060, (q - el) @ mv.unit(mv.unit(wr - el) + mv.unit(el - sh))); h = step(.0, .05, (q - wr) @ mv.unit(wr - el)) * .5; o = np.zeros((len(q), len(rig.names)), F)
        o[:, ix(s + 'Arm')] = 1 - k; o[:, ix(s + 'ForeArm')] = k * (1 - h); o[:, ix(s + 'Hand')] = k * h; return o
    extra = fig['sleeves'](J, bend) if 'sleeves' in fig else []
    if extra:
        gone = np.zeros(len(v), bool)
        for s, sg in mv.SIDES: sh, el, wr = [J[s + b] for b in ('Arm', 'ForeArm', 'Hand')]; ids = [ix(s + b) for b in ('Arm', 'ForeArm', 'Hand')]; gone |= (W[:, ids].sum(1) > .5) & ((v - sh) @ mv.unit(el - sh) > fig['keep'] * np.linalg.norm(el - sh)) & ((v - wr) @ mv.unit(wr - el) < .004)
        f = f[~gone[f].any(1)]; print('old sleeve vertices', int(gone.sum()))
    # ---- the old tool goes, a clean one comes; what the coat hides would only poke through it
    bone, _, shape, col = fig['tool']; f = f[tool[f].sum(1) < 2]; rig.bone('Tool', bone, J[bone]); W = np.c_[W, np.zeros((len(v), len(rig.names) - W.shape[1]), F)]
    lo, hi = [fn(np.array(STICK) if name == 'Orrin' else 0, 0) for fn in (np.min, np.max)]; p = Part('Tool', tuple(lo - .07), tuple(hi + .07), .0035, shape, col, lambda q: rig.pack(q, {bone: np.ones(len(q), F)}), tris=900, game=200, uv=1.); p.prop = 'Tool'; ps = [p]
    for nm, a, b, fn, cl, wt, tr in extra: full = (lambda q, wt=wt: np.c_[wt(q, ) if wt != 'body' else mv.body_weights(rig.names, J, q, np.ones(len(q), F), np.ones(len(q), F), step, hem=fig['hem'])[:, :len(rig.names)], np.zeros((len(q), 0), F)]); ps.append(Part(nm, tuple(a), tuple(b), .005, fn, cl, full, tris=tr, game=tr // 3, uv=1.))
    pm, pc, pn = bk.bake(ps, 1024, 'tris', 1.); H = S + 1024; X = np.zeros((H, S, 3), F); N = np.zeros((H, S, 3), F); N[:] = (.5, .5, 1); X[:S] = tex; N[:S] = nrm; X[S:, :1024] = pc / 255.; N[S:, :1024] = pn / 255.
    mesh = dict(pos=np.r_[v, pm['pos']], nor=np.r_[n, pm['nor']], tan=np.r_[tn, pm['tan']], uv=np.r_[uv * [1, S / H], pm['uv'] * [1024 / S, 1024 / H] + [0, S / H]], w=np.r_[W, pm['w']], idx=np.r_[f, pm['idx'].astype(int) + len(v)]); b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    return fig, mesh, b8(X), b8(N), rig, mv.floor_of(v, W, rig.names)


def part(mesh, names, rest, runs, zone):
    """Where the generator welded sleeve and coat together, both sides get their own copy of the triangles in between:
    one moves with the arm, one with the body. Deleting them would leave holes."""
    v, f, w = mesh['pos'], mesh['idx'], mesh['w']; arm = w[:, [i for i, n in enumerate(names) if n.endswith(('Arm', 'Hand', 'Tool'))]].sum(1) > .5; k = arm[f].sum(1); cand = np.nonzero(zone(v[f].mean(1)) & (k > 0) & (k < 3))[0]; g = f[cand]
    E = lambda q: np.stack([np.linalg.norm(q[:, a] - q[:, b], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1); P = np.concatenate([v[g], np.ones(g.shape + (1,))], 2); r = E(v[g]); bad = np.zeros(len(g), bool)
    for D in runs:
        for t in range(0, len(next(iter(D.values()))), 3): q = sum(w[g][:, :, i:i + 1] * (P @ D[n][t].T)[:, :, :3] for i, n in enumerate(names) if n in D and w[g][:, :, i].any()); bad |= (E(q) > 2.2 * r + .022).any(1)
    g = g[bad]; new = {k: [mesh[k]] for k in ('pos', 'nor', 'tan', 'uv', 'w')}; tri = [np.delete(f, cand[bad], 0)]; at = len(v)
    for side in (True, False):
        for t in g:
            own = t[arm[t] == side]; ids = []
            for i in t:
                if arm[i] == side: ids.append(i); continue
                o = own[np.argmin(np.linalg.norm(v[own] - v[i], axis=1))]; mix_ = lambda k: mesh[k][o] * .55 + mesh[k][i] * .45
                for k in new: new[k].append((mesh[k][o] if k in ('w', 'tan') else mix_(k))[None])
                ids.append(at); at += 1
            tri.append(np.array(ids)[None])
    for k in new: mesh[k] = np.concatenate(new[k]).astype(mesh[k].dtype)
    mesh['idx'] = np.concatenate(tri); print('welded triangles doubled', len(g))


if __name__ == '__main__':
    name, wd = sys.argv[1:3]; fig, mesh, col, nor, rig, floor = make(wd, name); sk = Skel(f'{wd}/{name}.skel.json'); clips = {}; runs = []
    for c in ('idle', 'walk', 'run', 'cheer', 'attack', 'die'): T, P = fig['clip'](c, fig['J'], floor); clips[c] = dict(times=np.round(T, 4).tolist(), tracks=mv.tracks(sk, mv.world(sk, P)), replace=True); runs.append({b: np.stack([q[b] for q in P]) for b in sk.order})
    part(mesh, rig.names, sk.rest, runs, lambda c: (c[:, 1] > .55) & (c[:, 1] < 1.02) & (np.abs(c[:, 0]) > .15))
    J = fig['J']; a, b = fig['tool'][1]; hd = J['Head'] + [0, .17, .04]; line = a + (b - a) * np.linspace(0, 1, 40)[:, None]; h1 = lambda q: np.append(q, 1)
    for c, D in zip(clips, runs): print(c, 'tool to head %.2f m' % min(np.linalg.norm(np.c_[line, np.ones(40)] @ D['LeftHand'][t].T[:, :3] - (D['Head'][t] @ h1(hd))[:3], axis=1).min() for t in range(len(D['Head']))))
    bk.save(f'{wd}/{name.lower()}', mesh, col, nor, rig, clips); print('triangles', len(mesh['idx']))
