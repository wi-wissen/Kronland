"""Game versions of the detailed figure: every piece is reduced on its own, unwrapped again and the lost detail is baked
into colour and normal map.   python lod.py <near|far> <work dir>   (reads nelia.npz / nelia.json, writes nelia.<level>.*)"""
import json, subprocess, sys, numpy as np, trimesh, xatlas
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
from bake import raster, norm, tangents, fill, top4
from face import NX, NR, MW, MY
F = np.float32; level, wd = sys.argv[1], sys.argv[2]; NEAR = level == 'near'; SIZE = 2048 if NEAR else 1024
#            0 old mesh  1 face  2 nose back  3 lids  4 mouth  5 cape  6 cape inside  7 its rim  8 chest  9 hood lining  10 throat  11 new parts
TARGET = [7480, 3100, 100, 384, 420, 950, 0, 0, 90, 380, 150, 1780] if NEAR else [1000, 320, 0, 0, 0, 200, 0, 0, 12, 40, 18, 310]
DENSE = [1., 2.0 if NEAR else 1.75, .3, .5, .35, .62, .25, .4, .5, .45, .7, .85]                                  # share of the texture per piece
d = np.load(f'{wd}/nelia.npz' if NEAR else f'{wd}/nelia.plain.npz'); pos, nor, tan, uv, w, idx, block = [d[k] for k in ('pos', 'nor', 'tan', 'uv', 'w', 'idx', 'block')]; names = list(d['names']); ix = names.index; fb = block[idx[:, 0]]
if not NEAR:                                                                    # the far face is a picture: the jaw would only smear the painted mouth
    w = w.copy(); w[:, ix('Head')] += w[:, ix('Jaw')]; w[:, ix('Jaw')] = 0
Cm, Nm = [np.asarray(Image.open(f'{wd}/nelia.{k}.png').convert('RGB'), F) / 255 for k in ('color', 'normal')]; H, WW = Cm.shape[:2]

# ---- weld per piece, then reduce
key = np.unique(np.c_[np.round(pos * 1e5), block], axis=0, return_inverse=True)[1].reshape(-1); lead = lambda k: (lambda a: (a.__setitem__(k[::-1], np.arange(len(k))[::-1]), a)[1])(np.full(k.max() + 1, -1))
# both sides of a leaf-thin lock stay apart
key = np.unique(np.c_[key, np.round(w[:, ix('Jaw')] * 20) if NEAR else 0 * key, np.where((block == 3) & NEAR, np.arange(len(key)), 0)], axis=0, return_inverse=True)[1].reshape(-1)          # lips that touch and lids that are folded up stay open
back = (nor * nor[lead(key)[key]]).sum(1) < (-.2 if NEAR else -9); key = np.unique(np.c_[key, back], axis=0, return_inverse=True)[1].reshape(-1); first = lead(key); P = pos[first]; WT = w[first]; N = np.zeros_like(P); np.add.at(N, key, nor); flat = np.linalg.norm(N, axis=1) < .3; N = norm(N); N[flat] = nor[first][flat]
f = key[idx]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f = f[ok]; g = fb[ok]
sets = [[n for n in names if n.replace('Left', '').replace('Right', '') == k] for k in ('Hips', 'Spine02', 'Spine01', 'Spine', 'neck', 'Head', 'Arm', 'ForeArm', 'Hand', 'Fingers', 'Tips', 'UpLeg', 'Leg', 'Foot', 'ToeBase', 'Braid0', 'Braid1', 'Braid2', 'Jaw', 'Lids', *(('MouthL', 'MouthR', 'LipUp', 'BrowL', 'BrowR') if NEAR else ()))] + [[n for n in names if n.startswith('Cape') and n.endswith(str(i))] for i in range(4)]
att = np.c_[N, np.stack([WT[:, [ix(n) for n in s]].sum(1) for s in sets], 1)]; aw = [.35] * 3 + [.12 if NEAR else .06] * len(sets)
hand = WT[:, [ix(a + b) for a in ('Left', 'Right') for b in ('Hand', 'Fingers', 'Tips')]].sum(1); head = WT[:, ix('Head')]
GB = block[first]; import face; from scipy.spatial import cKDTree; rv = face.rim(dict(pos=pos, idx=idx, block=block), True); seam = np.nonzero((block < 2) & (cKDTree(pos[rv]).query(pos)[0] < 3e-5))[0]; sc = 1 + (.7 * hand + 1.6 * head if NEAR else 1.1 * head + .3 * hand)
json.dump(dict(pos=P.ravel().tolist(), att=np.round(att, 4).ravel().tolist(), na=att.shape[1], aw=aw, scale=sc.tolist(), lock=((NEAR & np.isin(np.arange(len(P)), key[seam])) | (NEAR & (head > .5) & (GB == 0)) | (NEAR & (GB == 1) & (np.abs(MY(P[:, 0]) - P[:, 1]) < 3e-5) & (np.abs(P[:, 0]) < MW))).astype(int).tolist(), groups=[dict(name=str(i), idx=f[g == i].ravel().tolist(), target=TARGET[i], prune=not NEAR and i != 5) for i in range(12)]), open(f'{wd}/lod.in.json', 'w'))
print(subprocess.run(['node', 'lod.mjs', f'{wd}/lod.in.json', f'{wd}/lod.out.json'], capture_output=True, text=True).stdout)
out = [np.array(o, int).reshape(-1, 3) for o in json.load(open(f'{wd}/lod.out.json'))]

if NEAR:                                                         # lids: every second row and column of their grid
    gi = key[block == 3].reshape(2, NR, NX)[::-1, ::2, ::2]; have3 = {tuple(sorted(x)) for x in f[g == 3].tolist()}; q = []
    a, b, c, e = gi[:, :-1, :-1].reshape(2, -1), gi[:, :-1, 1:].reshape(2, -1), gi[:, 1:, 1:].reshape(2, -1), gi[:, 1:, :-1].reshape(2, -1)
    out[3] = np.concatenate([np.c_[a[1], c[1], b[1]], np.c_[a[1], e[1], c[1]], np.c_[a[0], b[0], c[0]], np.c_[a[0], c[0], e[0]]])
UV1 = uv[first]; a2 = np.unique(key[block == 2]); P[a2] -= N[a2] * .0035          # reduced, the layer that closes the nose from behind must not come through
# ---- lining and border of the cape follow the reduced outside, so nothing crosses
import fast_simplification as fs; from scipy.spatial import cKDTree as KD
sf = f[g == 5]; su = np.unique(sf); mp = np.zeros(len(P), int); mp[su] = np.arange(len(su)); lv, lf = fs.simplify(P[su].astype(F), mp[sf].astype(np.int32), target_count=TARGET[5], agg=4); near_ = su[KD(P[su]).query(lv)[1]]; lf = near_[lf]; lf = lf[(lf[:, 0] != lf[:, 1]) & (lf[:, 1] != lf[:, 2]) & (lf[:, 0] != lf[:, 2])]; out[5] = lf; print('cape', len(lf))
a5, a6 = key[block == 5], key[block == 6]; assert len(a5) == len(a6), (len(a5), len(a6)); twin = np.full(len(P), -1); twin[a5] = a6; out[6] = twin[out[5]][:, ::-1]; P[a6] += N[a6] * (.002 if NEAR else .006)
if NEAR:
    e = np.r_[out[5][:, :2], out[5][:, 1:], out[5][:, [2, 0]]]; have = {tuple(x) for x in e.tolist()}; rim = np.array([x for x in e.tolist() if (x[1], x[0]) not in have]); use, inv = np.unique(rim, return_inverse=True); inv = inv.reshape(-1, 2); side = norm(np.cross(P[rim[:, 1]] - P[rim[:, 0]], N[rim[:, 0]])); nv = np.zeros((len(use), 3)); [np.add.at(nv, inv[:, k], side) for k in (0, 1)]; nv = norm(nv); b0, m_ = len(P), len(use)
    up_ = ((P[use][:, 1] > 1.06) & (nv[:, 1] > .1))[:, None]; P = np.r_[P, P[use] + nv * np.where(up_, .0003, .0008), np.where(up_, P[use] * .6 + P[twin[use]] * .4 - nv * .001, P[twin[use]] + nv * .0008)].astype(F); N = np.r_[N, norm(nv + N[use] * .5), norm(nv - N[use] * .5)]; WT = np.r_[WT, WT[use], WT[use]]; head = np.r_[head, np.zeros(2 * m_)]; A, B = b0 + inv[:, 0], b0 + inv[:, 1]; q = np.r_[np.c_[B, A, A + m_], np.c_[B, A + m_, B + m_]]; fl_ = (np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]]) * N[q[:, 0]]).sum(1) < 0; q[fl_] = q[fl_][:, ::-1]; out[7] = q

# ---- new layout
at = xatlas.Atlas(); part = [i for i in range(12) if len(out[i])]; low = []
for i in part:
    u = np.unique(out[i]); mp = np.zeros(len(P), int); mp[u] = np.arange(len(u)); s = DENSE[i] * (1 + (.35 * head[u] if i == 0 else 0 * u)); low.append((u, mp[out[i]])); at.add_mesh((np.c_[UV1[u] * [1, H / WW], 0 * u + (u >= np.median(u))] * [.55, .55, 1.] if i == 3 else np.c_[UV1[u] * [WW, H] / 3200 * DENSE[1], 0 * u] if i == 1 and NEAR else P[u] * s[:, None]).astype(F), mp[out[i]].astype(np.uint32), None if i == 3 or i == 1 and NEAR else N[u].astype(F))
co = xatlas.ChartOptions(); co.max_iterations = 4; co.normal_deviation_weight = 1.0; co.max_cost = 3.; po = xatlas.PackOptions(); po.resolution = SIZE; po.padding = 4 if NEAR else 2; po.bilinear = True; at.generate(co, po); S = SIZE / max(at.width, at.height); print('atlas', at.width, at.height, round(at.utilization, 2), 'pages', at.atlas_count)
col, nrm, mask = np.zeros((SIZE, SIZE, 3), F), np.zeros((SIZE, SIZE, 3), F), np.zeros((SIZE, SIZE), bool); o = {k: [] for k in ('pos', 'nor', 'tan', 'uv', 'w', 'idx')}; base = 0; rng = np.random.RandomState(1)
tri3 = pos[idx]; area = np.linalg.norm(np.cross(tri3[:, 1] - tri3[:, 0], tri3[:, 2] - tri3[:, 0]), axis=1) / 2
def look(img, q): x, y = np.clip(q[:, 0] * WW - .5, 0, WW - 1.001), np.clip(q[:, 1] * H - .5, 0, H - 1.001); a, b = x.astype(int), y.astype(int); u, v = (x - a)[:, None], (y - b)[:, None]; return (img[b, a] * (1 - u) + img[b, a + 1] * u) * (1 - v) + (img[b + 1, a] * (1 - u) + img[b + 1, a + 1] * u) * v
for k, i in enumerate(part):
    vm, fi_, uvn = at[k]; vid = low[k][0][vm]; fl = fi_.astype(int); v, n = P[vid], N[vid].astype(F); uvp = (uvn * [at.width, at.height] * S).astype(F); uvq = uvp / SIZE; fn = np.cross(v[fl[:, 1]] - v[fl[:, 0]], v[fl[:, 2]] - v[fl[:, 0]]); t = tangents(v, n, uvq, fl)
    tr = np.full((SIZE, SIZE), -1, np.int32); br = np.zeros((SIZE, SIZE, 3), F); raster(uvp, fl, SIZE, SIZE, tr, br); ys, xs = np.nonzero(tr >= 0); fx = fl[tr[ys, xs]]; b = br[ys, xs][..., None]; q = (v[fx] * b).sum(1); qn = norm((n[fx] * b).sum(1)); qt = (t[fx] * b).sum(1); gn = norm(fn)[tr[ys, xs]]
    # nearest point of the same piece that faces the same way
    src = np.nonzero(fb == i)[0]; cnt = np.maximum(1, (area[src] / area[src].sum() * min(500000, 4 * len(q))).astype(int)); sid = np.repeat(src, cnt); r1, r2 = np.sqrt(rng.rand(len(sid), 1)), rng.rand(len(sid), 1); sp = tri3[sid][:, 0] * (1 - r1) + tri3[sid][:, 1] * r1 * (1 - r2) + tri3[sid][:, 2] * r1 * r2; sn = norm(np.cross(tri3[sid][:, 1] - tri3[sid][:, 0], tri3[sid][:, 2] - tri3[sid][:, 0]))
    dd, di = cKDTree(sp).query(q, 10, workers=2); cost = dd + .012 * (1 - np.einsum('ijk,ik->ij', sn[di], norm(gn + qn))); hit = sid[di[np.arange(len(q)), cost.argmin(1)]]
    turn = lambda x: tuple(x[x.index(min(x)):] + x[:x.index(min(x))]); same = {turn(x): n_ for x, n_ in zip(key[idx[src]].tolist(), src)}; kept = np.array([same.get(turn(x), -1) for x in vid[fl].tolist()])[tr[ys, xs]]; hit = np.where(kept >= 0, kept, hit)
    # what shows from outside wins: first surface on the way in
    if i in (0, 11):
        h = .004 if NEAR else .014; rm = trimesh.Trimesh(pos, idx[src], process=False); l_, r_, t_ = rm.ray.intersects_location(q + qn * h, -qn, multiple_hits=False); fine = (kept[r_] < 0) & (np.linalg.norm(l_ - q[r_], axis=1) < h * 1.6) & ((rm.face_normals[t_] * qn[r_]).sum(1) > .25); hit[r_[fine]] = src[t_[fine]]; q = q.copy(); q[r_[fine]] = l_[fine]
    A, B, C = tri3[hit][:, 0], tri3[hit][:, 1], tri3[hit][:, 2]; e0, e1, e2 = B - A, C - A, q - A; d00, d01, d11, d20, d21 = [(x * y).sum(1) for x, y in ((e0, e0), (e0, e1), (e1, e1), (e2, e0), (e2, e1))]; de = np.maximum(d00 * d11 - d01 ** 2, 1e-16); bv, bw = (d11 * d20 - d01 * d21) / de, (d00 * d21 - d01 * d20) / de; bb = np.clip(np.stack([1 - bv - bw, bv, bw], 1), 0, 1); bb /= bb.sum(1, keepdims=True); bb = bb[..., None]; hv = idx[hit]
    old = (uv[hv] * bb).sum(1); mn = norm((nor[hv] * bb).sum(1)); mt = (tan[hv] * bb).sum(1); tx = norm(mt[:, :3] - mn * (mt[:, :3] * mn).sum(1, keepdims=True)); m = look(Nm, old) * 2 - 1; wn = norm(tx * m[:, :1] + np.cross(mn, tx) * np.where(mt[:, 3:] < 0, -1, 1) * m[:, 1:2] + mn * m[:, 2:])
    if i == 3 or i == 1 and NEAR: old = (UV1[vid][fx] * b).sum(1)
    if i == 3: wn = qn
    lt = norm(qt[:, :3] - qn * (qt[:, :3] * qn).sum(1, keepdims=True)); lb = np.cross(qn, lt) * np.where(qt[:, 3:] < 0, -1, 1); col[ys, xs] = look(Cm, old); nrm[ys, xs] = np.stack([(wn * lt).sum(1), (wn * lb).sum(1), np.maximum((wn * qn).sum(1), .12)], 1); mask[ys, xs] = True
    for kk, a in (('pos', v), ('nor', n), ('tan', t), ('uv', uvq), ('w', WT[vid]), ('idx', fl + base)): o[kk].append(a)
    base += len(v); print(i, 'triangles', len(fl), 'vertices', len(v), flush=True)
m = {k: np.concatenate(a) for k, a in o.items()}; print('total', len(m['idx']), len(m['pos']))
Image.fromarray((np.clip(fill(col, mask), 0, 1) * 255 + .5).astype(np.uint8)).save(f'{wd}/nelia.{level}.color.png'); Image.fromarray((norm(fill(nrm, mask)) * 127.5 + 128).clip(0, 255).astype(np.uint8)).save(f'{wd}/nelia.{level}.normal.png')
j, ww = top4(m['w']); full = json.load(open(f'{wd}/nelia.json')); R = lambda a, k=6: np.round(np.asarray(a, float), k).ravel().tolist()
full.update(pos=R(m['pos']), nor=R(m['nor'], 4), tan=R(m['tan'], 4), uv=R(m['uv']), joints=j.ravel().tolist(), weights=R(ww, 4), idx=m['idx'].ravel().tolist()); json.dump(full, open(f'{wd}/nelia.{level}.json', 'w'))
