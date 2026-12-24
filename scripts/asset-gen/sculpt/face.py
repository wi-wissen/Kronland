"""Face that acts: upper lids that slide out from under the crease, lips that part in a soft curve, teeth, tongue, brows and
corners of the mouth on their own bones, and what the face does in every clip.

apply(mesh, colour, normal, rig) works on the finished figure of nelia.py: it replaces the pieces 3 (lids) and 4 (inside of the
mouth) and changes weights and paint around eyes and mouth. tracks(...) returns the channels of the face bones for a clip."""
import numpy as np, trimesh, cv2
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator as RGI
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro
from scipy.spatial import cKDTree
from bake import norm
from sdf import F, V, step, hexc
import nelia as N_

S, PX, X0, Y1 = 2048, N_.PX, N_.X0, N_.Y1; MW, MY, upper, lower = .0410, N_.MY, N_.upper, N_.lower
DROP = np.array([0, -.052, -.004])                                  # way of the bone Lids from open to closed (viewer.js uses the same)
NX, NR = 25, 17                                                     # grid of a lid; every second row and column stays in the near model
SW = (1540, S + 40, 440, 330)                                       # picture of the lid; mouth pictures below it
BAG, TEETH, TONGUE = (1540, S + 490, 200, 170), (1760, S + 490, 230, 70), (1760, S + 580, 150, 80)
BROW, CORNER = V(.062, 1.400, .165), V(.041, 1.2568, .180)
BONES = ['Jaw', 'Lids', 'Brows', 'BrowL', 'BrowR', 'MouthL', 'MouthR', 'LipUp']
crease = lambda x: upper(x) + .0040 + .0012 * step(.070, .085, np.abs(x))
prof = lambda x: np.clip(1 - (np.abs(x) / MW) ** 2, 0, 1) ** .62     # how far the lips part, from the middle to the corner


def bones(r):
    r.bone('Brows', 'Head', (0, 1.400, .165))
    for s, m in (('L', 1), ('R', -1)): r.bone('Brow' + s, 'Brows', BROW * [m, 1, 1])
    for s, m in (('L', 1), ('R', -1)): r.bone('Mouth' + s, 'Head', CORNER * [m, 1, 1])
    r.bone('LipUp', 'Head', (0, 1.256, .195))


def jaw_old(p, low):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; k = MY(x) - y; ins = 1 - step(.041 - .008, .041, x); return (1 - step(.038, .092, x)) * step(.055, .135, z) * (step(0, .034, k) * (1 - ins) + low * ins)


def jaw_new(p, low):
    """Lower lip: full in the middle, nothing at the corner; the skin below evens this out until it moves as one."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; k = np.maximum(MY(x) - y, 0); q = prof(x) * low; return (1 - step(.038, .092, x)) * step(.055, .135, z) * (q + (1 - q) * step(0, .040, k) * (k > 0))


def surface(mesh, blocks):
    b = mesh['block'][mesh['idx'][:, 0]]; m = trimesh.Trimesh(mesh['pos'], mesh['idx'][np.isin(b, blocks)], process=False)
    def z(x, y):
        x, y = np.broadcast_arrays(x, y); o = np.stack([x.ravel(), y.ravel(), np.full(x.size, .5)], 1); l, r, _ = m.ray.intersects_location(o, np.tile([0, 0, -1.], (len(o), 1)), multiple_hits=False); q = np.full(x.size, np.nan); q[r] = l[:, 2]; return q.reshape(x.shape)
    return z


def split(m, near, L, rounds=3):
    """Halves the edges of the face (piece 1) that are longer than L where near(points) holds; both sides of an edge agree."""
    for _ in range(rounds):
        f = m['idx']; own = m['block'][f[:, 0]] == 1; g = f[own]; p = m['pos']; e = np.sort(np.stack([g, np.roll(g, -1, 1)], -1), -1).reshape(-1, 2); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); mid = (p[u[:, 0]] + p[u[:, 1]]) / 2; cut = near(mid) & (np.linalg.norm(p[u[:, 0]] - p[u[:, 1]], axis=1) > L)
        no = np.full(len(u), -1); no[cut] = len(p) + np.arange(cut.sum())
        for k in m:
            if k == 'idx': continue
            a, b = m[k][u[cut, 0]], m[k][u[cut, 1]]; m[k] = np.concatenate([m[k], a if m[k].dtype.kind in 'bi' else ((a + b) / 2).astype(m[k].dtype)])
        new = []
        for q, h in zip(g, no[inv]):
            c = (h >= 0).sum()
            if c == 0: new.append(q); continue
            if c == 3: new += [[q[0], h[0], h[2]], [h[0], q[1], h[1]], [h[2], h[1], q[2]], [h[0], h[1], h[2]]]; continue
            i = int(np.argmax(h >= 0)) if c == 1 else int(np.argmax(h < 0)); q, h = np.roll(q, -i), np.roll(h, -i)
            new += [[q[0], h[0], q[2]], [h[0], q[1], q[2]]] if c == 1 else [[q[0], q[1], h[1]], [q[0], h[1], h[2]], [h[2], h[1], q[2]]]
        m['idx'] = np.concatenate([f[~own], np.array(new)])
    return m


def rim(m, shared=False):
    """Vertices of the face on its border towards the old mesh, one per place. shared: only where the old mesh has it too."""
    f = m['idx'][m['block'][m['idx'][:, 0]] == 1]; p = m['pos']; key = np.unique(np.round(p * 1e5), axis=0, return_inverse=True)[1].reshape(-1); e = np.sort(np.stack([key[f], np.roll(key[f], -1, 1)], -1), -1).reshape(-1, 2); u, c = np.unique(e, axis=0, return_counts=True); own = np.zeros(key.max() + 1, int); q = np.nonzero(m['block'] == 1)[0]; own[key[q]] = q; k = np.unique(u[c == 1]); return own[k[np.isin(k, key[m['block'] == 0])] if shared else k]


def knit(m):
    """The old mesh gets every vertex the face has on the common edge: once a bone bends the edge, a missing one is a gap."""
    v = rim(m); p = m['pos'].astype(float); f = m['idx']; tree = cKDTree(p[v]); add = {k: [] for k in m if k != 'idx'}; n = len(p); new, gone = [], []
    c = p[f].mean(1); cand = np.nonzero((m['block'][f[:, 0]] == 0) & (tree.query(c)[0] < .06))[0]
    def vertex(i, w):
        nonlocal n
        for k in add: a = m[k][i]; add[k].append(a[0] if a.dtype.kind in 'bi' else (a * np.reshape(w, (-1, *[1] * (a.ndim - 1)))).sum(0).astype(a.dtype))
        n += 1; return n - 1
    for t in cand:
        q = f[t]; ring, hit = [], 0
        for i in range(3):
            a, b = q[i], q[(i + 1) % 3]; ring.append(a); d = p[b] - p[a]; L = np.linalg.norm(d)
            if L < 1e-6: continue
            near = v[tree.query_ball_point((p[a] + p[b]) / 2, L / 2)]; s = (p[near] - p[a]) @ d / L ** 2; off = np.linalg.norm(p[near] - p[a] - s[:, None] * d, axis=1); ok = (off < 4e-5) & (s * L > 5e-5) & ((1 - s) * L > 5e-5)
            for x in np.sort(s[ok]): ring.append(vertex([a, b], [1 - x, x])); hit += 1
        if hit: gone.append(t); z = vertex(q, [1 / 3] * 3); new += [[ring[i], ring[(i + 1) % len(ring)], z] for i in range(len(ring))]
    for k in add: m[k] = np.concatenate([m[k], np.array(add[k])]).astype(m[k].dtype)
    m['idx'] = np.concatenate([np.delete(f, gone, 0), np.array(new)]); print('knitted', len(gone), 'triangles to the face, now', len(new)); return m


def border(m):
    """0 at the border of the face towards the old mesh, 1 from 12 mm on. There the finely divided edge has to stay on the coarse one."""
    f = m['idx'][m['block'][m['idx'][:, 0]] == 1]; p = m['pos']; key = np.unique(np.round(p * 1e5), axis=0, return_inverse=True)[1].reshape(-1); e = np.sort(np.stack([key[f], np.roll(key[f], -1, 1)], -1), -1).reshape(-1, 2); u, c = np.unique(e, axis=0, return_counts=True); first = np.zeros(key.max() + 1, int); first[key] = np.arange(len(key)); u = first[u[c == 1]]; a, b = p[u[:, 0]], p[u[:, 1]]; mid = (a + b) / 2
    lips = (np.abs(MY(mid[:, 0]) - mid[:, 1]) < .0015) & (np.abs(mid[:, 0]) < .044); inner = (np.abs(mid[:, 0]) < .044) & (mid[:, 1] > 1.262) & (mid[:, 1] < 1.352); a, b = a[~lips & ~inner], b[~lips & ~inner]; s = np.concatenate([a * (1 - t) + b * t for t in (0, .25, .5, .75, 1)]); d = np.zeros(len(p)); q = m['block'] == 1; d[q] = cKDTree(s).query(p[q])[0]; print('border of the face', len(a)); return step(.0004, .012, d).astype(F)


def grid(a, b, flip):
    g = np.arange(a * b).reshape(a, b); p, q, r, s = [k.ravel() for k in (g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1])]; f = np.r_[np.c_[p, r, q], np.c_[p, s, r]]; return f[:, ::-1] if flip else f


def gridnormals(G):
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); return norm(n)


def look(img, x, y): return cv2.remap(img, np.asarray(x, F).reshape(-1, 1), np.asarray(y, F).reshape(-1, 1), cv2.INTER_LINEAR).reshape(*np.shape(x), 3)


def apply(mesh, col, nrm, rig):
    m = {k: v.copy() for k, v in mesh.items()}; T = col.astype(F) / 255; N = nrm.astype(F) / 255; H = len(T); ix = rig.names.index; ax = lambda q: np.clip(np.abs(q[:, 0]), .031, .098); split(m, lambda q: (np.abs(q[:, 0]) > .026) & (np.abs(q[:, 0]) < .103) & (np.abs(q[:, 1] - crease(ax(q))) < .009) & (q[:, 2] > .1), .0030); split(m, lambda q: (np.abs(q[:, 0]) < .05) & (np.abs(q[:, 1] - MY(q[:, 0])) < .006) & (q[:, 2] > .1), .0032); knit(m); px = lambda x, y: ((np.asarray(x) - X0) * PX - .5, S + (Y1 - np.asarray(y)) * PX - .5)
    pos, w, blk = m['pos'].astype(float), m['w'], m['block']; skin = blk == 1; inside = border(m); T = paint(T, px)

    # ---- the painted eye lies on a ridge towards the brow: sink it to one smooth ball, shading stays
    z = surface(m, [1]); balls = {}
    gx, gy = np.linspace(.022, .110, 89), np.linspace(1.300, 1.390, 91); GX, GY = np.meshgrid(gx, gy)
    for sg in (1, -1):
        Z = z(sg * GX, GY); ins = (GY < upper(GX) - .009) & (GY > lower(GX) + .001) & (GX > .034) & (GX < .095) & ~np.isnan(Z); A = lambda x, y: np.stack([((x - .065) / .03) ** i * ((y - 1.34) / .025) ** j for i in range(4) for j in range(3) if i + j < 4], -1)
        c = np.linalg.lstsq(A(GX[ins], GY[ins]), Z[ins], rcond=None)[0]; ball = lambda x, y, c=c: A(np.asarray(x), np.clip(y, 1.305, 1.368)) @ c + .08 * np.maximum(np.asarray(y) - 1.368, 0); balls[sg] = ball
        q = skin & (pos[:, 0] * sg > .024) & (pos[:, 0] * sg < .106) & (pos[:, 1] > 1.306) & (pos[:, 1] < 1.385); x, y = pos[q, 0] * sg, pos[q, 1]; xc = np.clip(x, .031, .098)
        k = step(.026, .034, x) * step(.105, .098, x) * step(lower(xc) - .004, lower(xc) + .003, y) * step(crease(xc) + .0065, crease(xc) + .0005, y); over = np.clip(pos[q, 2] - ball(x, y), -.0070, .0070); k = k * inside[q]
        Zb = gaussian_filter(np.where(np.isnan(Z), ball(GX, GY), Z), 2.5); soft = step(.028, .036, x) * step(.105, .098, x) * step(crease(xc) - .004, crease(xc) - .001, y) * step(crease(xc) + .011, crease(xc) + .005, y) * inside[q]; pos[q, 2] += (RGI((gy, gx), Zb, bounds_error=False, fill_value=None)((y, x)) - pos[q, 2]) * soft; pos[q, 2] -= over * k; print('eye', sg, 'sunk by up to', (over * k).max().round(4), 'fit', np.abs(A(GX[ins], GY[ins]) @ c - Z[ins]).max().round(4))
    m['pos'] = pos.astype(F); z = surface(m, [1])
    # the old skin around the lashes is full of holes and flaps: it goes under one clean, smooth patch with the same picture
    x, y = np.abs(pos[:, 0]), pos[:, 1]; xc = np.clip(x, .031, .098); q = (blk < 2) & (x > .0305) & (x < .0995) & (y > lower(xc) - .0010) & (y < crease(xc) + .0012); bz = np.where(pos[:, 0] > 0, balls[1](x, y), balls[-1](x, y)); q &= np.abs(pos[:, 2] - bz) < .011; nv, nn = pos[blk == 1], m['nor'][blk == 1]; good = nn[:, 2] > .45; nv, nn = nv[good], nn[good]; tree = cKDTree(nv[:, :2])
    xs = np.linspace(.0280, .1015, 31); xc = np.clip(xs, .031, .098); lo, hi = lower(xc) - .0045, crease(xc) + .0045; t = np.linspace(0, 1, 19)[:, None]; add = {k: [] for k in m}; base = len(pos)
    for sg in (1, -1):
        Y = hi + (lo - hi) * t; X = np.broadcast_to(xs, Y.shape); Zs = z(sg * X, Y); B = balls[sg](X, Y); Zs = gaussian_filter(np.where(np.isnan(Zs), B, Zs), 1.0, mode='nearest'); e = np.minimum(np.minimum(t, 1 - t) * (hi - lo) / .0045, np.minimum(xs - xs[0], xs[-1] - xs) / .0045); k = step(.15, 1.0, e); G = np.stack([sg * X, Y, (Zs - .0010 * step(.5, 0, e)) * (1 - k) + B * k], -1).reshape(-1, 3)
        dd, di = tree.query(G[:, :2], 40); g = np.exp(-(dd / .0035) ** 2) + 1e-9; n = norm((nn[di] * g[..., None]).sum(1)); W = np.zeros((len(G), len(rig.names)), F); W[:, ix('Head')] = 1
        for k_, v in dict(pos=G, nor=n, tan=N_.flat_tangents(n), uv=np.stack([(G[:, 0] - X0) * PX / S, (S + (Y1 - G[:, 1]) * PX) / H], 1), w=W, cloth=np.zeros(len(G), bool), block=np.ones(len(G), int)).items(): add[k_].append(v)
        add['idx'].append(grid(19, 31, sg < 0) + base); base += len(G)
    pos[q, 2] = np.minimum(pos[q, 2], bz[q] - .0022); m['pos'] = pos.astype(F)
    for k_ in m: m[k_] = np.concatenate([m[k_], *add[k_]]).astype(m[k_].dtype)
    pos, w, blk = m['pos'].astype(float), m['w'], m['block']; inside = np.concatenate([inside, np.zeros(base - len(inside), F)]); skin = blk == 1; z = surface(m, [1])

    # ---- lids
    LP, LN, LU, LW, LF = [], [], [], [], []; xs = np.linspace(.0295, .0995, NX); xc = np.clip(xs, .031, .098); lo, cr = lower(xc) - .0026 - .0040 * step(.046, .036, xs) * step(.0295, .033, xs), crease(xc); top = cr + .0075; ways = np.clip((upper(xc) + .0010 - lo) / .052, 0, 1); rows = NR - 2; u = np.linspace(0, 1, rows)[:, None]
    for sg in (1, -1):
        Y = top + (lo - top) * u; X = np.broadcast_to(xs, Y.shape); B = balls[sg](X, Y) + .0010 + .0016 * np.sin(np.pi * np.clip((xs - .03) / .069, 0, 1)) * np.sin(np.pi * np.clip((Y - lo) / (cr - lo), 0, 1)); need = np.zeros_like(Y)
        for b in np.linspace(.1, 1, 19):                                     # nowhere on its way may the face show through
            yb = Y - ways * (1 - b) * DROP[1]; zb = B - ways * (1 - b) * DROP[2]; vis = (yb < cr - .0004)
            for ox in (-.0018, 0, .0018): s = z(sg * (X + ox), yb); need = np.maximum(need, np.where(vis & ~np.isnan(s), s + .0011 - zb, 0))
        need = np.clip(need, 0, .0065); lift = gaussian_filter(np.maximum(need, gaussian_filter(need, 1.2)), .8, mode='nearest'); Zl = B + lift - 1.1 * np.maximum(Y - cr - .0004, 0) - .0035 * step(.0965, .0995, xs) - .0025 * step(.0325, .0295, xs); print('lid lifted', need.max().round(4), lift.mean().round(4), 'per column', (need.max(0) * 1000).round(1).tolist())
        G = np.stack([sg * X, Y, Zl], -1); n = gridnormals(G); n = n * np.sign(n[..., 2:]); n = norm(n + np.stack([sg * (X - .064) * 5, .42 - .75 * np.clip((cr + .001 - Y) / (cr - lo), 0, 1), 0 * X], -1))
        e1, e2 = G[-1] + [0, -.0006, -.0010], G[-1] + [0, .0004, -.0050]; G = np.concatenate([G, [e1, e2]]); n = np.concatenate([n, [norm(n[-1] + [0, -.8, 0])] * 2]); W = np.broadcast_to(ways, G.shape[:2])
        rest = G - W[..., None] * DROP; v = np.r_[u[:, 0], 1, 1]; LF.append(grid(NR, NX, sg < 0) + len(LF) * NR * NX); LP.append(rest.reshape(-1, 3)); LN.append(n.reshape(-1, 3)); LW.append(W.ravel()); LU.append(np.stack([np.broadcast_to((SW[0] + 6 + (SW[2] - 12) * (xs - xs[0]) / (xs[-1] - xs[0])), G.shape[:2]), np.broadcast_to((SW[1] + 6 + (SW[3] - 12) * v)[:, None], G.shape[:2])], -1).reshape(-1, 2))
    lidpicture(T, px, xs, top, lo, cr)
    LP, LN, LU, LW, LF = [np.concatenate(a) for a in (LP, LN, LU, LW, LF)]; lw = np.zeros((len(LP), len(rig.names)), F); lw[:, ix('Lids')] = LW; lw[:, ix('Head')] = 1 - LW

    # ---- weights around mouth and brows
    def around(p, side):
        """corner L, corner R, upper lip, brow L, brow R"""
        x, y = p[:, 0], p[:, 1]; h = y - MY(x); o = []
        for sg in (1, -1): d = np.hypot((x - sg * CORNER[0]) / .036, (y - CORNER[1]) / np.where(y > CORNER[1], .030, .032)); o.append(.9 * step(1, .05, d) * (p[:, 2] > .10))
        o.append(prof(x) * step(.019, 0, h) * (1 - side) * (p[:, 2] > .12) * (h > -1e-4))
        for sg in (1, -1): t = x * sg; o.append(step(.010, .034, t) * step(.126, .100, t) * step(1.3745, 1.3890, y) * step(1.452, 1.418, y) * (p[:, 2] > .06))
        return o
    p, tri = pos, m['idx'][blk[m['idx'][:, 0]] == 1]; s = MY(p[:, 0]) - p[:, 1]; low = (s > 0).astype(F); on = (np.abs(s) < 2e-5) & (blk == 1); below = np.zeros(len(p)); np.add.at(below, tri.ravel(), np.repeat(np.sign(s[tri].mean(1)), 3)); low[on] = below[on] > 0
    q = skin & (np.abs(p[:, 0]) < .075) & (p[:, 2] > .10) & (s > -.03) & (s < .045); dj = np.zeros(len(p), F); dj[q] = (jaw_new(p[q], low[q]) - jaw_old(p[q], low[q])) * inside[q]; nj = np.clip(w[:, ix('Jaw')] + dj, 0, 1); hd = w[:, ix('Head')] - (nj - w[:, ix('Jaw')]); nj += np.minimum(hd, 0); w[:, ix('Jaw')] = nj; w[:, ix('Head')] = np.maximum(hd, 0)
    ar = np.stack(around(p, low), 1) * (skin * inside)[:, None]; names = ('MouthL', 'MouthR', 'LipUp', 'BrowL', 'BrowR'); tot = ar.sum(1); ar /= np.maximum(tot, 1)[:, None]; w *= (1 - ar.sum(1))[:, None]
    for i, b in enumerate(names): w[:, ix(b)] += ar[:, i]
    m['w'] = w / w.sum(1, keepdims=True)

    # ---- inside of the mouth, hanging on the same lips
    zm = lambda x, y: np.nan_to_num(z(np.clip(x, -.05, .05), y), nan=.17); MP, MN, MU, MWt, MF = [], [], [], [], []; base = 0
    def add(G, n, uv, W, side=None):
        nonlocal base; a, b = G.shape[:2]; MP.append(G.reshape(-1, 3)); MN.append(n.reshape(-1, 3)); MU.append(uv.reshape(-1, 2)); MWt.append(W.reshape(-1, len(rig.names))); g = grid(a, b, False); q, h = G.reshape(-1, 3), n.reshape(-1, 3) if side is None else np.broadcast_to([0., side, 0.], (a * b, 3)); g = g[:, ::-1] if (np.cross(q[g[:, 1]] - q[g[:, 0]], q[g[:, 2]] - q[g[:, 0]]) * h[g].mean(1)).sum() < 0 else g; MF.append(g + base); base += a * b
    def wts(p, lowside, back):
        W = np.zeros((len(p), len(rig.names)), F); x = p[:, 0]; c, d, l, _, _ = around(np.c_[x, MY(x), np.full(len(x), .19)], np.zeros(len(x))); j = prof(x) if lowside else 0 * x; l = 0 * l if lowside else l; k = 1 - back; W[:, ix('MouthL')] = c * k; W[:, ix('MouthR')] = d * k; r = 1 - (c + d) * k; W[:, ix('LipUp')] = l * r * k; W[:, ix('Jaw')] = j * r * (1 - back) + .45 * back * np.clip(1 - (x / MW) ** 2, 0, 1); W[:, ix('Head')] = 1 - W.sum(1); return W
    xm = np.linspace(-1, 1, 25); xm = np.sign(xm) * (1 - (1 - np.abs(xm)) ** 1.25) * MW; dep = np.array([0, .10, .28, .60, 1.])
    zl = gaussian_filter1d(zm(xm, MY(xm)), .7, mode='nearest')
    for lowside in (False, True):
        G = np.zeros((len(dep), len(xm), 3)); W = np.zeros((len(dep), len(xm), len(rig.names)), F)
        for i, t in enumerate(dep):
            e = np.sqrt(np.clip(1 - (xm / MW) ** 2, 0, 1)); G[i, :, 0] = xm * (1 - .30 * t); G[i, :, 1] = MY(xm) + (-1 if lowside else 1) * ((.0014 + .0015 * step(0, .1, t)) * np.minimum(1, 2.5 * e) + ( e * .012 * np.sin(np.pi * min(1, t * 1.25 + .05)))) * (t < .99) - .002 * t; G[i, :, 2] = zl - .0013 - .040 * t * (.35 + .65 * e); W[i] = wts(np.c_[xm, MY(xm), zl], lowside, t)
        n = np.zeros_like(G); n[..., 1] = (1 if lowside else -1) * .55; n[..., 2] = .8; n[..., 0] = -np.sign(xm) * np.abs(xm / MW) ** 2 * .6; n = norm(n); uv = np.stack([np.broadcast_to(BAG[0] + 4 + (BAG[2] - 8) * (xm / MW * .5 + .5), G.shape[:2]), np.broadcast_to((BAG[1] + (4 + (BAG[3] / 2 - 8) * dep) + (BAG[3] / 2 if lowside else 0))[:, None], G.shape[:2])], -1); add(G, n, uv, W, 1 if lowside else -1)
    # upper teeth: one pale band on an arch behind the lip
    xt = np.linspace(-1, 1, 15); a = xt * 1.25; tx = .0285 * np.sin(a) / np.sin(1.25); zc = zm(np.zeros(1), MY(np.zeros(1)))[0]; arch = np.minimum(zc - .0062 - .020 * (1 - np.cos(a)) / (1 - np.cos(1.25)), np.interp(tx, xm, zl) - .0050); r_ = np.array([[.0085, -.003], [.0045, -.0002], [-.0010, .0], [-.0050, -.0003], [-.0063, -.0014], [-.0058, -.0042]]); rd = 1 - .30 * np.abs(xt) ** 6
    G = np.stack([np.stack([tx, MY(tx * .6) + yy * (rd if yy < 0 else 1), arch + zz], 1) for yy, zz in r_]); n = np.broadcast_to(norm(np.stack([np.sin(a) * .7, 0 * a + .10, np.cos(a)], 1)), G.shape); W = np.zeros((*G.shape[:2], len(rig.names)), F); W[..., ix('Head')] = 1; add(G, n, np.stack([np.broadcast_to(TEETH[0] + 4 + (TEETH[2] - 8) * (xt * .5 + .5), G.shape[:2]), np.broadcast_to((TEETH[1] + 4 + (TEETH[3] - 8) * np.linspace(0, 1, len(r_)))[:, None], G.shape[:2])], -1), W)
    # tongue: a soft pad behind the lower lip
    K1, K2 = 13, 7; a, e = np.meshgrid(np.linspace(0, np.pi, K1), np.linspace(-.35, 1.45, K2)); q = np.stack([-np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], -1); G = np.array([0, 1.2503 - .0105, zc - .0300]) + q * [.0215, .0105, .0205]; G[..., 1] -= .0022 * np.exp(-(G[..., 0] / .004) ** 2) * np.clip(q[..., 1], 0, 1); W = np.zeros((*G.shape[:2], len(rig.names)), F); W[..., ix('Jaw')] = .92; W[..., ix('Head')] = .08; add(G, norm(q / [.0215, .0105, .0205]), np.stack([TONGUE[0] + 4 + (TONGUE[2] - 8) * a / np.pi, TONGUE[1] + 4 + (TONGUE[3] - 8) * (1.45 - e) / 1.8], -1), W)
    mouthpictures(T); MP, MN, MU, MWt, MF = [np.concatenate(a) for a in (MP, MN, MU, MWt, MF)]

    # ---- swap the pieces, order of the blocks kept
    new = {3: (LP, LN, LU / [S, H], lw, LF), 4: (MP, MN, MU / [S, H], MWt / MWt.sum(1, keepdims=True), MF)}; out = {k: [] for k in m}; base = 0; fb = blk[m['idx'][:, 0]]
    for b in range(12):
        if b in new: P, n, uv, W, f = new[b]; part = dict(pos=P, nor=n, tan=N_.flat_tangents(np.asarray(n, float)), uv=uv, w=W, cloth=np.zeros(len(P), bool), block=np.full(len(P), b)); f = f + base
        else: sel = np.nonzero(blk == b)[0]; mp = np.zeros(len(blk), int); mp[sel] = np.arange(len(sel)); part = {k: v[sel] for k, v in m.items() if k != 'idx'}; f = mp[m['idx'][fb == b]] + base
        for k, v in part.items(): out[k].append(v)
        out['idx'].append(f); base += len(part['pos'])
    r = {k: np.concatenate(v) for k, v in out.items()}
    for k in ('pos', 'nor', 'tan', 'uv', 'w'): r[k] = r[k].astype(F)
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); print('triangles', len(r['idx']), 'bones', len(rig.names)); return r, b8(T), b8(N)


def paint(T, px):
    """Small repairs of the face picture: hair colour beside the brows, cracks in the eye, ragged end of the lashes."""
    b = (0, S, int((.244) * PX), int((Y1 - 1.196) * PX)); A = (np.clip(T[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], 0, 1) * 255).astype(np.uint8); h, wd = A.shape[:2]; gx, gy = np.meshgrid(X0 + (np.arange(wd) + .5) / PX, Y1 - (np.arange(h) + .5) / PX); x = np.abs(gx); f = A.astype(F) / 255
    # brows: gold and pink scraps at the outer end, everything below the brow is skin
    gold = (x > .064) & (x < .104) & (gy > 1.374) & (gy < 1.3895) & ((f[..., 2] < .47 * f[..., 0]) | (gy > 1.3815)); mk = cv2.dilate(gold.astype(np.uint8), np.ones((5, 5), np.uint8)); y0 = 1.3895
    sk = f[int((Y1 - 1.3775) * PX)][None]; sk = np.broadcast_to(cv2.GaussianBlur(np.ascontiguousarray(sk), (61, 1), 0), f.shape); ref = f[int((Y1 - 1.3775) * PX), [int((s * .078 - X0) * PX) for s in (1, -1)]].mean(0); k = gaussian_filter(mk.astype(F), 2.0)[..., None]; f = f * (1 - k) + (ref * .6 + sk * .4) * k
    brown = f[int((Y1 - 1.400) * PX), [int((s * .060 - X0) * PX) for s in (1, -1)]].mean(0); end = 1.4035 - .0135 * np.sqrt(np.clip(1 - np.clip((x - .085) / .016, 0, 1) ** 2, 0, 1)); kb = step(.060, .074, x) * step(.1015, .0995, x) * step(-.0011, .0011, gy - (end + .0002)) * (gy < 1.406); kb = gaussian_filter(kb.astype(F), 1.2)[..., None] * step(1.406, 1.400, gy)[..., None]; f = f * (1 - kb) + brown * kb
    # cracks of the painting: thin, against the median of their surroundings
    A = (np.clip(f, 0, 1) * 255).astype(np.uint8); eye = (x > .060) & (x < .094) & (gy < upper(np.clip(x, .031, .098)) - .008) & (gy > lower(np.clip(x, .031, .098)) + .002); med = cv2.medianBlur(A, 13); d = np.abs(A.astype(int) - med).max(-1); lilac = (x > .083) & (x < .0945) & (gy > 1.329) & (gy < 1.342) & (f[..., 1] < np.minimum(f[..., 0], f[..., 2]) - .012) & (f.max(-1) > .30)
    crack = (eye & (d > 9) & (x > .064) & (gy < 1.357) & (med.min(-1) > 150)) | lilac; k5 = np.ones((3, 3), np.uint8); crack = np.maximum(cv2.dilate(crack.astype(np.uint8), k5), cv2.dilate(lilac.astype(np.uint8), k5, iterations=2)); A = cv2.inpaint(A, crack, 4, cv2.INPAINT_TELEA); f = A.astype(F) / 255
    # outer half of the lash line as one clean stroke
    xc = np.clip(x, .031, .0985); top = upper(xc) + .0004; th = .0062 * step(.066, .074, x) * (1 - .55 * step(.080, .0985, x)); kl = step(.066, .075, x) * step(.1000, .0985, x) * step(-.0006, .0006, top - gy) * step(-.0008, .0008, gy - (top - th)); kl = gaussian_filter(kl.astype(F), .8)[..., None]; f = f * (1 - kl) + hexc('1d100d') * kl
    above = step(.070, .076, x) * step(.1010, .0985, x) * step(.0002, .0011, gy - top) * step(.0048, .0036, gy - top); dark = f.max(-1) < .78; ka = gaussian_filter((above * dark).astype(F), 1.0)[..., None]; lidc = f[int((Y1 - 1.3745) * PX), [int((s * .078 - X0) * PX) for s in (1, -1)]].mean(0) * .93; f = f * (1 - ka) + lidc * ka
    T = T.copy(); T[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] = f; return T


def lidpicture(T, px, xs, top, lo, cr):
    """Skin of the lid from the colours around the eye, a soft shade under the crease, pink towards the lashes, one lash line."""
    w, h = SW[2], SW[3]; i = np.clip((np.arange(w) - 6 + .5) / (w - 12), 0, 1); x = xs[0] + (xs[-1] - xs[0]) * i; j = np.clip((np.arange(h) - 6 + .5) / (h - 12), 0, 1)[:, None]; t, l, c = [np.interp(x, xs, a) for a in (top, lo, cr)]; y = t + (l - t) * j; X = np.broadcast_to(x, y.shape)
    pick = lambda f, dy: gaussian_filter1d(np.mean([look(T, *px(s * np.clip(x, .036, .092), f(np.clip(x, .036, .092)) + dy)) for s in (1, -1)], 0), 45, axis=0, mode='nearest')
    a, b = pick(crease, .0052), pick(lower, -.0075); k = np.clip((c - y) / (c - l), 0, 1)[..., None]; C = a[None] * (1 - k) + b[None] * k; d = (c - y) * 1000; e = (y - l) * 1000                                          # millimetres below the crease, above the edge
    C = C * (1 - .13 * np.exp(-(np.maximum(d, 0) / 3.2) ** 2))[..., None] * (1 + .035 * np.exp(-((k - .45) / .22) ** 2)); r = (.20 * np.exp(-(e / 10.) ** 2) + .03)[..., None]; C = C * (1 - r) + hexc('ef8f78') * r
    th = (.2 + 1.5 * step(.032, .045, x) + 2.4 * step(.045, .082, x)) * (1 - .35 * step(.088, .0995, x)); q = step(th + .45, th - .45, e)[..., None]; soft = .38 * np.exp(-(np.maximum(e - th, 0) / 1.5) ** 2)[..., None]; C = C * (1 - soft) + hexc('8a4632') * soft; C = C * (1 - q) + hexc('24120e') * q
    T[SW[1] - 4:SW[1] + h + 4, SW[0] - 4:SW[0] + w + 4] = np.pad(C, ((4, 4), (4, 4), (0, 0)), 'edge')


def mouthpictures(T):
    put = lambda r, a: T.__setitem__((slice(r[1] - 4, r[1] + r[3] + 4), slice(r[0] - 4, r[0] + r[2] + 4)), np.pad(a, ((4, 4), (4, 4), (0, 0)), 'edge')); mixc = lambda a, b, t: hexc(a) * (1 - t) + hexc(b) * t
    x, y, w, h = BAG; d = np.linspace(0, 1, h // 2)[:, None, None] * np.ones((1, w, 1)); half = mixc('d0605a', '8e3630', step(0, .16, d)); half = half * (1 - step(.15, .9, d)) + hexc('5a201c') * step(.15, .9, d); put(BAG, np.concatenate([half, half]))
    x, y, w, h = TEETH; u, v = np.meshgrid(np.linspace(-1, 1, w), np.linspace(0, 1, h)); C = hexc('fbf3e4') * (1 - .20 * np.abs(u)[..., None] ** 3) * (1 - .10 * step(.80, 1, v))[..., None]; put(TEETH, C)
    x, y, w, h = TONGUE; u, v = np.meshgrid(np.linspace(-1, 1, w), np.linspace(0, 1, h)); C = hexc('dd7168') * (1 - .22 * np.abs(u)[..., None] ** 2) * (1 - .10 * np.exp(-(u / .08) ** 2))[..., None]; put(TONGUE, C)


# ---- acting -----------------------------------------------------------------------------------------------------------------
def curve(T, keys, loop):
    """keys: [(time, value)]; runs smoothly through them, in a loop also across the end."""
    t, v = [np.array(a, float) for a in zip(*keys)]; D = T[-1]
    if loop: t, v = np.r_[t - D, t, t + D], np.r_[v, v, v]
    else: t, v = np.r_[-1, t, D + 1], np.r_[v[0], v, v[-1]]
    i = np.unique(t, return_index=True)[1]; return PchipInterpolator(t[i], v[i])(T)


def blink(T, times):
    """Closes in two frames, opens in four; the lids never jump."""
    return np.clip(np.max([np.interp(T - t, [-.09, 0, .035, .20], [0, 1, 1, 0]) for t in times], 0), 0, 1)


def acting(T, name):
    """jaw (radians), lip and corners (millimetres: up, out), brow (millimetres up, degrees inner end down), lids 0..1"""
    D = T[-1]; z = 0 * T; o = dict(jaw=z, lip=z, up=z, out=z, brow=z, tilt=z, lids=z, side=z); c = lambda *k, loop=True: curve(T, k, loop)
    if name == 'idle': o.update(lids=np.maximum(blink(T, [.95, 3.10, 3.42, 6.35]), .05 * 0), brow=c((0, 0), (1.6, 0), (2.2, 1.2), (3.2, 1.0), (4.0, 0), (D, 0)), up=c((0, 0), (4.2, 0), (5.0, .9), (6.2, .9), (7.2, 0), (D, 0)))
    if name == 'walk': o.update(lids=blink(T, [1.35, 3.55]))
    if name == 'run': s = .5 - .5 * np.cos(4 * np.pi * T / D); o.update(jaw=.040 + .022 * s, lip=.1 + .2 * s, brow=z - 1.4, tilt=z + 7, up=z - 4.0, out=z - 4.0)
    if name == 'cheer':
        s = .5 + .5 * np.sin(2 * np.pi * T / D * 13); k = c((0, .35), (.45, 1), (2.6, 1), (3.3, .72), (4.0, 1), (6.0, .95), (D, .35)); o.update(jaw=k * (.100 + .030 * s), lip=k * 2.6, up=k * 4.2, out=k * 3.0, brow=k * (4.6 + .6 * s), tilt=-k * 2.5, lids=np.maximum(k * .22, blink(T, [2.05, 5.2]) * 1.))
    if name == 'attack':
        k = c((0, .55), (.25, 1), (.75, 1), (1.15, .7), (D, .55)); g = c((0, .3), (.2, .8), (.42, 1), (.75, 1), (1.1, .4), (D, .3)); o.update(jaw=g * .046, lip=g * 3.6, up=-k * 8.0, out=g * 1.0, brow=-k * 5.6, tilt=k * 25, lids=k * .22)
    if name == 'die': o.update(jaw=c((0, 0), (.25, .080), (.9, .045), (1.7, .012), (D, .010), loop=False), lip=c((0, 0), (.25, 1.0), (1.2, 0), (D, 0), loop=False), up=c((0, 0), (.22, -8.5), (1.2, -6.0), (1.9, -4.0), (D, -4.0), loop=False), out=c((0, 0), (.25, -1.5), (1.4, 0), (D, 0), loop=False), brow=c((0, 0), (.25, 3.2), (1.0, 1.0), (1.8, 0), (D, 0), loop=False), tilt=c((0, 0), (.25, -14), (1.4, -6), (2.2, 0), (D, 0), loop=False), lids=c((0, 0), (.3, 0), (.8, .35), (1.1, .30), (1.75, 1), (D, 1), loop=False))
    if name == 'talk':                                                     # two short phrases with a breath between them
        j = [(0, .004), (.13, .070), (.24, .022), (.36, .095), (.50, .030), (.60, .012), (.72, .062), (.86, .110), (1.02, .040), (1.14, .066), (1.28, .006), (1.52, .003), (1.66, .056), (1.78, .020), (1.92, .100), (2.08, .036), (2.20, .074), (2.34, .016), (2.46, .050), (2.62, .012), (2.80, .003), (D, .004)]
        r = [(0, 0), (.13, 1.2), (.36, 1.6), (.55, -3.8), (.62, -4.2), (.86, .8), (1.14, 2.0), (1.35, .4), (1.66, 1.0), (1.80, -3.6), (1.92, -2.8), (2.20, 1.8), (2.46, -1.5), (2.8, .3), (D, 0)]
        jw = c(*j); o.update(jaw=jw, lip=.4 + jw * 16, out=c(*r), up=c((0, .8), (.9, .5), (1.4, 1.8), (2.2, .6), (D, .8)), brow=c((0, 0), (.30, 2.6), (.75, .8), (1.4, 0), (1.85, 3.2), (2.3, 1.2), (2.8, 0), (D, 0)), tilt=c((0, 0), (1.85, -2.5), (2.6, 0), (D, 0)), lids=blink(T, [1.42, 2.72]))
    return o


def local(o, n):
    """The same expression as movements of the bones against the head."""
    mv = lambda x, y, z: (lambda M: (M.__setitem__((slice(None), slice(None, 3), 3), np.stack(np.broadcast_arrays(x, y, z), -1).reshape(-1, 3)), M)[1])(np.tile(np.eye(4), (n, 1, 1)))
    def turn(ax, deg, c): M = np.tile(np.eye(4), (n, 1, 1)); R = Ro.from_euler(ax, np.broadcast_to(deg, n).astype(float)[:, None], degrees=True).as_matrix(); M[:, :3, :3] = R; M[:, :3, 3] = c - R @ c; return M
    k = 1e-3; r = {'Jaw': turn('x', np.degrees(o['jaw']), V(0, 1.285, .010).astype(float)), 'Lids': mv(*(np.asarray(o['lids'])[:, None] * DROP).T), 'Brows': mv(0 * o['jaw'], 0, 0), 'LipUp': mv(0 * o['jaw'], o['lip'] * k, o['lip'] * k * .15)}
    for s, m in (('L', 1), ('R', -1)):
        r['Brow' + s] = mv(-m * np.maximum(o['tilt'], 0) * .12 * k, o['brow'] * k, 0) @ turn('z', m * o['tilt'], (BROW * [m, 1, 1]).astype(float)); r['Mouth' + s] = mv(m * o['out'] * k, o['up'] * k - o['jaw'] * .035, -np.maximum(o['out'], 0) * k * .7)
    return r


def tracks(sk, rig, W, T, name):
    """Channels of all face bones. W: world matrices of the skeleton."""
    from anim import channels
    o = acting(T, name); L = local(o, len(T)); d = {b: sk.delta(W, 'Head') @ M for b, M in L.items()}; t = channels(sk, W, rig, {b: d[b] for b in BONES}); on = o['lids'] > .004; on = on | np.r_[on[1:], False] | np.r_[False, on[:-1]]
    return t + [dict(node='Lids', path='scale', values=np.repeat(np.where(on, 1., .001), 3).tolist())]
