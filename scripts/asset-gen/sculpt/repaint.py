"""Paints an existing figure from its concept sheet: each of the four views is fitted to the mesh (scale, offset, dense
warp) and projected onto the texture; areas no view shows take the colour shift of their neighbours.
   python repaint.py <workDir> <Model> <sheet.png> [debugDir]     -> <workDir>/<Model>.color.png is replaced (.orig kept)"""
import json, os, shutil, sys
import cv2, numpy as np, trimesh
from PIL import Image
from scipy.ndimage import label, binary_erosion, binary_fill_holes, distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree
from bake import raster

PX, PAD = 820, 40                                                   # pixels per metre of the working images
VIEWS = [0, 270, 180, 90]                                           # camera direction of sheet columns: front, right, back, left
norm = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def axes(az): a = np.radians(az); return np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])


def split(sheet):
    """Figures of the sheet, left to right, as (image, mask)."""
    bg = np.median(np.concatenate([sheet[:40].reshape(-1, 3), sheet[-40:].reshape(-1, 3)]), 0)
    m = binary_fill_holes(np.abs(sheet - bg).max(-1) > .075); l, n = label(m); area = np.bincount(l.ravel())[1:]; big = np.sort(np.argsort(area)[-4:] + 1); out = []
    for k in big:
        ys, xs = np.nonzero(l == k); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; out.append((x0, sheet[y0:y1, x0:x1].copy(), (l == k)[y0:y1, x0:x1]))
    return [(i, k) for _, i, k in sorted(out, key=lambda t: t[0])]


def unlit(c, gamma=.86, sat=.97):
    """The sheet is a lit picture; the game lights it again. Lift the shades, calm the colour; team cloth becomes pure magenta."""
    team = np.clip((np.minimum(c[..., 0], c[..., 2]) - c[..., 1] - .16) / .15, 0, 1)[..., None]; v = c.max(-1, keepdims=True); mg = np.concatenate([v, c[..., 1:2] * .8, v], -1)
    y = (c * [.30, .59, .11]).sum(-1, keepdims=True); o = np.clip(y + (c - y) * sat, 0, 1) ** gamma; o = o * [.985, 1.0, 1.0]; return (o * (1 - team) + mg * team).clip(0, 1).astype(np.float32)


def sample(img, x, y, border=cv2.BORDER_REPLICATE):
    """cv2.remap for a list of points (its images are limited to 32k rows)."""
    n = len(x); p = -n % 4096; f = lambda a: np.pad(a.astype(np.float32), (0, p)).reshape(-1, 4096); r = cv2.remap(img, f(x), f(y), cv2.INTER_LINEAR, borderMode=border, borderValue=0); return r.reshape(-1, *r.shape[2:])[:n].reshape(n, -1)


def render(mesh, uv, tex, az):
    r, c = axes(az); v = mesh.vertices; lo = np.array([(v @ r).min(), v[:, 1].min()]); hi = np.array([(v @ r).max(), v[:, 1].max()])
    w, h = [int(x) + 2 * PAD for x in (hi - lo) * PX]; X, Y = np.meshgrid(lo[0] + (np.arange(w) - PAD + .5) / PX, hi[1] - (np.arange(h) - PAD + .5) / PX)
    o = X.reshape(-1, 1) * r + Y.reshape(-1, 1) * np.array([0, 1, 0]) + 3 * c; loc, ri, ti = mesh.ray.intersects_location(o, np.tile(-c, (len(o), 1)), multiple_hits=False)
    b = trimesh.triangles.points_to_barycentric(mesh.triangles[ti], loc); q = (uv[mesh.faces[ti]] * b[..., None]).sum(1).astype(np.float32); S = tex.shape[0]
    col = sample(tex, q[:, 0] * S - .5, q[:, 1] * S - .5)
    I = np.full((h * w, 3), np.nan, np.float32); D = np.full(h * w, -9, np.float32); I[ri] = col; D[ri] = loc @ c; return I.reshape(h, w, 3), D.reshape(h, w), lo, hi


def place(img, m, w, h, s, dx, dy):
    A = np.array([[s, 0, dx], [0, s, dy]], np.float32); f = cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR
    return cv2.warpAffine(img, A, (w, h), flags=cv2.INTER_LINEAR if s > .6 else f, borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(m.astype(np.float32), A, (w, h), flags=cv2.INTER_LINEAR) > .5


def fit(img, m, M):
    """Scale and offset with the best overlap of the silhouettes."""
    h, w = M.shape; best = (-1,); s0 = (h - 2 * PAD) / m.shape[0]; small = lambda a: cv2.resize(a.astype(np.float32), (w // 4, h // 4), interpolation=cv2.INTER_AREA) > .5; Ms = small(M)
    for s in s0 * np.linspace(.96, 1.04, 9):
        P = place(img, m, w + 400, h, s, 200 if m.shape[1] * s > w else (w - m.shape[1] * s) / 2 + 200, PAD)[1]; F = np.fft.rfft2(cv2.resize(P.astype(np.float32), ((w + 400) // 4, h // 4), interpolation=cv2.INTER_AREA)); G = np.fft.rfft2(np.pad(Ms.astype(np.float32), ((0, 0), (50, (w + 400) // 4 - w // 4 - 50))))
        cc = np.fft.irfft2(G * F.conj(), s=(h // 4, (w + 400) // 4)); y, x = np.unravel_index(cc.argmax(), cc.shape); y -= (y > cc.shape[0] / 2) * cc.shape[0]; x -= (x > cc.shape[1] / 2) * cc.shape[1]
        base = 0 if m.shape[1] * s > w else (w - m.shape[1] * s) / 2; val = 2 * cc.max() - (P.sum() / 16)
        if val > best[0]: best = (val, s, base + 4 * x, PAD + 4 * y)
    return best[1:]


def warp(A, MA, B, MB):
    """Dense field: where in B lies the content of A."""
    def prep(I, m):
        g = cv2.cvtColor(np.where(m[..., None], I, .92).astype(np.float32), cv2.COLOR_RGB2LAB); g = g * [2.1, 1, 1] + [0, 128, 128]; return g
    a, b = prep(A, MA), prep(B, MB); mu = [(x[m].mean(0), x[m].std(0)) for x, m in ((a, MA), (b, MB))]; a[MA] = (a[MA] - mu[0][0]) / mu[0][1] * mu[1][1] + mu[1][0]
    f = np.zeros((*MA.shape, 2), np.float32); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); d.setPatchSize(12); d.setPatchStride(4); d.setVariationalRefinementAlpha(40.)
    fs = []
    for k in range(3): fs.append(d.calc(np.clip(a[..., k], 0, 255).astype(np.uint8), np.clip(b[..., k], 0, 255).astype(np.uint8), None))
    f = np.median(np.stack(fs), 0); f = np.stack([cv2.medianBlur(f[..., k].astype(np.float32), 5) for k in (0, 1)], -1); return cv2.GaussianBlur(f, (0, 0), 6)


SKIP = {'Smith': lambda p: (p[:, 0] < -.37) & (p[:, 1] < .76) & (p[:, 2] > .085), 'SmithOwn': lambda p: (p[:, 0] < -.40) & (p[:, 1] < .76) & (p[:, 2] > .02)}          # the hammer points another way in the side views of the sheet


def repaint(wd, model, sheet, dbg=None):
    d = json.load(open(f'{wd}/{model}.near.json')); T = np.array(d['toWorld']).reshape(4, 4).T; V = np.array(d['POSITION']).reshape(-1, 3) @ T[:3, :3].T + T[:3, 3]; F = np.array(d['idx']).reshape(-1, 3); uv = np.array(d['TEXCOORD_0'], np.float32).reshape(-1, 2); N = norm(np.array(d['NORMAL']).reshape(-1, 3) @ T[:3, :3].T)
    src = f'{wd}/{model}.color.png'; orig = src.replace('.color', '.orig')
    if not os.path.exists(orig): shutil.copy(src, orig)
    tex = np.asarray(Image.open(orig).convert('RGB'), np.float32) / 255; S = tex.shape[0]; mesh = trimesh.Trimesh(V, F, process=False)
    tri = np.full((S, S), -1, np.int32); bar = np.zeros((S, S, 3), np.float32); raster((uv * S).astype(np.float32), F, S, S, tri, bar); ok = tri >= 0; t = F[tri[ok]]; b = bar[ok][..., None]; P = (V[t] * b).sum(1); Nt = norm((N[t] * b).sum(1)); old = tex[ok]
    part = np.array(d.get('part') or [''] * len(F)); hairy = np.isin(part[tri[ok]], ('hair', 'braid', 'braidtail')) & model.startswith('Nelia'); face = (part[tri[ok]] == 'head') & model.startswith('Nelia'); neck = face & ((P[:, 1] < 1.27) | (P[:, 1] < 1.335) & (np.abs(P[:, 0]) > .066))          # no face may land on a lock, no lock on the neck
    acc = np.zeros((len(P), 3)); ws = np.zeros(len(P)); wp = np.zeros(len(P)); figs = [(unlit(i), m) for i, m in split(np.asarray(Image.open(sheet).convert('RGB'), np.float32) / 255)]; shots = []
    for (img, m), az in zip(figs, VIEWS):
        I, D, lo, hi = render(mesh, uv, tex, az); M = D > -8; h, w = M.shape; s, dx, dy = fit(img, m, M); C, MC = place(img, m, w, h, s, dx, dy); iou = (M & MC).sum() / (M | MC).sum(); fl = warp(np.nan_to_num(I), M, C, MC)
        gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); Cw = cv2.remap(C, gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 1); Mw = cv2.remap(MC.astype(np.float32), gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_LINEAR) > .9
        r, c = axes(az); x = ((P @ r - lo[0]) * PX + PAD - .5).astype(np.float32); y = ((hi[1] - P[:, 1]) * PX + PAD - .5).astype(np.float32); smp = lambda a: sample(a.astype(np.float32), x, y, cv2.BORDER_CONSTANT)
        jump = np.abs(D - cv2.medianBlur(D, 5)) > .02; safe = cv2.GaussianBlur((binary_erosion(Mw & M & ~jump, iterations=4)).astype(np.float32), (0, 0), 1.5); near = np.abs(smp(D)[:, 0] - P @ c) < .012
        col = smp(Cw); mg = lambda q: (np.minimum(q[:, 0], q[:, 2]) - q[:, 1] > .25); same = (mg(col) == mg(old)) & (~hairy | (col[:, 2] < .39 * col[:, 0]) & (col[:, 0] > .45)) & (~(neck | face & (az != 0)) | (col[:, 2] > .50 * col[:, 0]) & (col[:, 2] < col[:, 1] * .98))                   # team colour stays where it is
        q = np.clip((Nt @ c - .12) / .88, 0, 1) ** 2.5 * near * smp(safe)[:, 0] * same * ~(SKIP[model](P) if model in SKIP and az else np.zeros(len(P), bool)); front = q if az == 0 else front; q2 = q ** 3 * (1 if az == 0 else np.clip(1 - front / .32, 0, 1));  # the front view wins wherever it sees the surface
        acc += col * q2[:, None]; wp += q2; ws = np.maximum(ws, q); shots.append((I, C, Cw, M)); print(f'view {az:3d}: scale {s:.3f} overlap {iou:.3f} mean shift {np.abs(fl[M]).mean():.1f}px')
    seen = ws > .02; new = np.where(seen[:, None], acc / np.maximum(wp, 1e-9)[:, None], 0)
    idx = np.nonzero(seen & (ws > .08))[0]; idx = np.random.default_rng(1).choice(idx, min(len(idx), 160000), False); kind = (hairy * 1.)[:, None]; key = lambda p, c, n, t: np.concatenate([p * 5, c * 2.2, n * .12, t], 1)
    dist, nn = cKDTree(key(P[idx], old[idx], Nt[idx], kind[idx])).query(key(P, old, Nt, kind), k=16, workers=-1); wn = 1 / (dist + .02); wn /= wn.sum(1, keepdims=True); shift = ((new[idx][nn] - old[idx][nn]) * wn[..., None]).sum(1); guess = (old + shift).clip(0, 1)
    k = np.clip((ws - .02) / .16, 0, 1)[:, None]; out = new * k + guess * (1 - k); print('seen by a view: %.0f %%' % (100 * (ws > .1).mean()))
    R = tex.copy(); R[ok] = out; ind = distance_transform_edt(~ok, return_distances=False, return_indices=True); R = R[tuple(ind)]; Image.fromarray((R * 255 + .5).astype(np.uint8)).save(src)
    if dbg: np.save(f'{dbg}/{model}.ws.npy', ws); Image.fromarray((np.concatenate([np.concatenate([np.nan_to_num(a, nan=.8)[:1320, :], b_[:1320], c_[:1320]], 1) for a, b_, c_, _ in shots[:1]], 0) * 255).clip(0, 255).astype(np.uint8)).save(f'{dbg}/{model}.dbg.png')


if __name__ == '__main__': repaint(*sys.argv[1:5])
