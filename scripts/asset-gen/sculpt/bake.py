"""Parts -> low-poly mesh, UV atlas, painted colour + normal map, skin weights."""
import numpy as np, xatlas, fast_simplification
from numba import njit
from scipy.ndimage import distance_transform_edt, gaussian_filter
from sdf import F, step, noise


@njit(cache=True)
def raster(uv, idx, W, H, tri, bar):
    for f in range(idx.shape[0]):
        a, b, c = uv[idx[f, 0]], uv[idx[f, 1]], uv[idx[f, 2]]
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        x0, x1 = int(max(0, min(a[0], b[0], c[0]) - 1)), int(min(W - 1, max(a[0], b[0], c[0]) + 1))
        y0, y1 = int(max(0, min(a[1], b[1], c[1]) - 1)), int(min(H - 1, max(a[1], b[1], c[1]) + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5
                u = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den; v = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den; w = 1 - u - v
                if u >= -1e-4 and v >= -1e-4 and w >= -1e-4: tri[y, x] = f; bar[y, x, 0] = u; bar[y, x, 1] = v; bar[y, x, 2] = w


def norm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def vnormals(v, f):
    n = np.zeros_like(v); c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], c)
    return norm(n)


def tangents(v, n, uv, f):
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]; d1, d2 = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(det) > 1e-14, 1 / np.where(det == 0, 1, det), 0)[:, None]
    t, b = np.zeros_like(v), np.zeros_like(v)
    for i in range(3): np.add.at(t, f[:, i], (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * r); np.add.at(b, f[:, i], (e2 * d1[:, :1] - e1 * d2[:, :1]) * r)
    t = norm(t - n * (t * n).sum(1, keepdims=True)); bad = np.linalg.norm(t, axis=1) < .5; t[bad] = norm(np.cross(n[bad], [.3, .9, .1]))
    w = np.where((np.cross(n, t) * -b).sum(1) < 0, -1, 1); return np.concatenate([t, w[:, None]], 1).astype(F)     # image row grows downwards, green points up


def occlusion(p, n, meshes, rays=20, far=.14, seed=1):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    sc = rs.EmbreeScene()
    for v, f in meshes: TriangleMesh(sc, v[f].astype(F))
    rng = np.random.RandomState(seed); hit = np.zeros(len(p), F); o = (p + n * .0035).astype(F)
    for _ in range(rays):
        d = rng.normal(size=p.shape).astype(F); d = norm(norm(d) + n * 1.02)
        r = sc.run(o, d, dists=np.full(len(p), far, F)); hit += (r >= 0)
    return 1 - hit / rays


def fill(img, mask):
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True); return img[tuple(i)]


def simplify(p, target):
    v, f = p.mesh()
    if len(f) > target: v, f = fast_simplification.simplify(v, f.astype(np.int32), target_reduction=1 - target / len(f), agg=5)
    v = p.project(v.astype(F), 2); v, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True); f = inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    if ((v[f[:, 0]] * np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0): f = f[:, ::-1]
    return v.astype(F), f


def hidden(low, dense, rays=40, far=.05):
    """Triangles that other parts cover completely (skin under a glove, shirt under the apron) are dropped - nothing can poke through."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    out = []; rng = np.random.RandomState(3)
    for i, (p, v, f) in enumerate(low):
        others = [m for q, m in dense if q.name != p.name and q.name not in ('cape', 'braid', 'braidtail', 'laces', 'bootlaces', 'pouch') and not getattr(q, 'prop', None)]
        if getattr(p, 'prop', None) or p.name in ('eyes', 'head', 'cape', 'beanie', 'apron', 'mantle', 'hair', 'gauntlets', 'hands', 'hammer', 'hammerhead', 'scarf'): out.append((v, f)); continue
        sc = rs.EmbreeScene(); [TriangleMesh(sc, a[b].astype(F)) for a, b in others]; n = p.normal(v, e=p.h * 2); hit = np.zeros(len(v))
        for _ in range(rays): d = norm(norm(rng.normal(size=v.shape)) + n * 1.05).astype(F); hit += sc.run((v + n * .001).astype(F), d, dists=np.full(len(v), far, F)) >= 0
        cov = hit / rays > .93; out.append((v, f[~cov[f].all(1)]))
    return out


def surface(p, q, n, cage):
    """From just outside straight inwards to the first surface - never the back of a thin sheet."""
    s = q + n * cage; done = np.zeros(len(q), bool)
    for _ in range(26):
        d = p.at(s); done |= d < p.h * .12; s = np.where(done[:, None], s, s - n * np.clip(d * .85, p.h * .1, cage)[:, None]); done |= ((q - s) * n).sum(1) > cage * 1.6
    ok = np.abs(p.at(s)) < p.h * .5; alt = p.project(q, 3); return np.where(ok[:, None], s, alt).astype(F)


def bake(parts, size=2048, level='tris', scale=1.0, log=print):
    at = xatlas.Atlas(); low = []
    raw = [(p, *simplify(p, int(getattr(p, level) * scale))) for p in parts]; dense = [(p, simplify(p, 9000)) for p in parts]
    for p, (v, f) in zip(parts, hidden(raw, dense)):
        u = np.unique(f); mp = np.zeros(len(v), np.int64); mp[u] = np.arange(len(u)); v, f = v[u], mp[f]; low.append((v, f)); at.add_mesh(v * p.uv, f.astype(np.uint32))
    co = xatlas.ChartOptions(); co.max_iterations = 3; co.normal_deviation_weight = 1.2; po = xatlas.PackOptions(); po.resolution = size; po.padding = max(2, size // 512); po.bilinear = True
    at.generate(co, po); W, H = at.width, at.height; log('atlas', W, H, 'utilisation %.2f' % at.utilization)
    col, nor, mask = np.zeros((size, size, 3), F), np.zeros((size, size, 3), F), np.zeros((size, size), bool); out = dict(pos=[], nor=[], tan=[], uv=[], w=[], idx=[], base=0); out['part'] = []
    body = [m for p, m in zip(parts, low) if not getattr(p, 'prop', None)]; S = size / max(W, H)
    for i, p in enumerate(parts):
        vm, idx, uv = at[i]; v = low[i][0][vm]; f = idx.astype(np.int64); n = p.normal(v, e=p.h * 2.2); uvp = (uv * [W, H] * S).astype(F); uvn = uvp / size
        if ((np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * n[f].mean(1)).sum() < 0): f = f[:, ::-1]
        t = tangents(v, n, uvn, f); tri = np.full((size, size), -1, np.int32); bar = np.zeros((size, size, 3), F); raster(uvp, f, size, size, tri, bar)
        ys, xs = np.nonzero(tri >= 0); fi = f[tri[ys, xs]]; b = bar[ys, xs][..., None]
        q = (v[fi] * b).sum(1).astype(F); qn = norm((n[fi] * b).sum(1)); qt = (t[fi] * b).sum(1); s = surface(p, q, qn, .004 if p.name in ('hair', 'braid', 'braidtail', 'beard', 'moustache', 'hands', 'head', 'gauntlets', 'laces', 'bootlaces', 'tongs') else .009); far = np.linalg.norm(s - q, axis=1) > .02; s[far] = q[far]
        dn = p.normal(s, e=p.h * .9, detail=True); dn[far] = qn[far]; dn = np.where((dn * qn).sum(1, keepdims=True) < .1, qn, dn)
        c = np.clip(p.color(s, dn), 0, 1)
        e = p.h * 2.4; lap = np.zeros(len(s), F); ds = (lambda x: p.at(x) - p.detail(x)) if p.detail else p.at
        for k in range(3):
            o = np.zeros(3, F); o[k] = e; lap += ds(s + o) + ds(s - o)
        lap = np.clip((lap - 6 * ds(s)) / e * .55, -1, 1)                                                      # > 0 ridge, < 0 groove
        sub = ((ys + xs) % 2 == 0) & (ys % 2 == 0); ao = np.ones((size, size), F); m2 = np.zeros((size, size), F)
        ao[ys[sub], xs[sub]] = occlusion(s[sub], norm(dn[sub] + qn[sub]), body if not getattr(p, 'prop', None) else [low[i]]); m2[ys[sub], xs[sub]] = 1
        ao = (gaussian_filter(ao * m2, 1.6) / np.maximum(gaussian_filter(m2, 1.6), 1e-6))[ys, xs]
        dark = np.array({'eyes': (.75, .62, .60), 'head': (.84, .58, .48), 'forearms': (.84, .58, .48), 'hands': (.84, .58, .48)}.get(p.name, (.60, .44, .42)), F); mg = (c[:, 0] > .4) & (c[:, 1] < .1)     # warm shadow colour; team colour stays pure magenta
        shd = np.clip((1 - ao) * 1.15, 0, 1)[:, None]; light = 1 + .10 * step(-.4, 1, qn[:, 1])[:, None] - .05
        k = (1 - shd) + shd * dark; k = np.where(mg[:, None], k[:, 1:2] * .75 + .25, k)
        c = c * k * light * (1 + np.where(lap > 0, .42, .75) * lap * (.35 if p.name in ('head', 'eyes') else .45 if p.name in ('hair', 'braid', 'braidtail') else 1))[:, None]
        tt = norm(qt[:, :3] - qn * (qt[:, :3] * qn).sum(1, keepdims=True)); bb = np.cross(qn, tt) * np.sign(qt[:, 3:])
        col[ys, xs] = np.clip(c, 0, 1); nor[ys, xs] = np.stack([(dn * tt).sum(1), (dn * bb).sum(1), np.maximum((dn * qn).sum(1), .1)], 1); mask[ys, xs] = True
        out['pos'].append(v); out['nor'].append(n); out['tan'].append(t); out['uv'].append(uvn); out['w'].append(p.weights(v)); out['idx'].append(f + out['base']); out['base'] += len(v); out['part'] += [p.name] * len(f)
    m = {k: np.concatenate(out[k]).astype(F if k != 'idx' else np.uint32) for k in ('pos', 'nor', 'tan', 'uv', 'w', 'idx')}
    m['part'] = out['part']                                          # name of the part per triangle
    log('triangles', len(m['idx']), 'vertices', len(m['pos']))
    return m, (fill(col, mask) * 255 + .5).astype(np.uint8), (norm(fill(nor, mask)) * 127.5 + 128).clip(0, 255).astype(np.uint8)


def top4(w):
    j = np.argsort(-w, 1)[:, :4]; v = np.take_along_axis(w, j, 1); return np.where(v > 0, j, 0), v / v.sum(1, keepdims=True)


def save(path, m, col, nor, rig, clips):
    import json; from PIL import Image
    Image.fromarray(col).save(path + '.color.png'); Image.fromarray(nor).save(path + '.normal.png'); j, w = top4(m['w'])
    r = lambda a, d=6: np.round(np.asarray(a, float), d).ravel().tolist()
    json.dump(dict(pos=r(m['pos']), nor=r(m['nor'], 4), tan=r(m['tan'], 4) if 'tan' in m else None, uv=r(m['uv']), joints=j.ravel().tolist(), weights=r(w, 4), idx=m['idx'].ravel().tolist(), names=rig.names,
                   extra=[dict(name=n, parent=rig.parent[n], pos=rig.pos[n].tolist()) for n in rig.extra], clips=clips), open(path + '.json', 'w'))
