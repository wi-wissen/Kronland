"""Hair, ropes, laces: many tapered strands as one distance field (numba)."""
import numpy as np
from numba import njit, prange
from sdf import bez, F


@njit(parallel=True, fastmath=True, cache=True)
def _eval(P, A, B, ra, rb, U, flat, sid, t0, t1, k, far):
    n = P.shape[0]; D = np.empty(n, np.float32); T = np.empty(n, np.float32); I = np.empty(n, np.int32); W = np.empty(n, np.float32)
    for i in prange(n):
        px, py, pz = P[i, 0], P[i, 1], P[i, 2]
        best = far; acc = far; bt = 0.0; bi = 0; bw = 0.0
        for j in range(A.shape[0]):
            ax, ay, az = A[j, 0], A[j, 1], A[j, 2]
            dx, dy, dz = B[j, 0] - ax, B[j, 1] - ay, B[j, 2] - az
            qx, qy, qz = px - ax, py - ay, pz - az
            L2 = dx * dx + dy * dy + dz * dz + 1e-12
            t = (qx * dx + qy * dy + qz * dz) / L2
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            ex, ey, ez = qx - t * dx, qy - t * dy, qz - t * dz
            r = ra[j] + (rb[j] - ra[j]) * t
            if ex * ex + ey * ey + ez * ez > (r * 1.6 + acc + k) ** 2 and acc < far: continue
            # flattened cross-section: squeeze along U
            u = ex * U[j, 0] + ey * U[j, 1] + ez * U[j, 2]
            s = 1.0 / flat[j] - 1.0
            fx, fy, fz = ex + u * s * U[j, 0], ey + u * s * U[j, 1], ez + u * s * U[j, 2]
            l = np.sqrt(fx * fx + fy * fy + fz * fz); e = np.sqrt(ex * ex + ey * ey + ez * ez)
            d = e - r * e / l if l > 1e-7 else -r * flat[j]
            if d < best:
                best = d; bt = t0[j] + (t1[j] - t0[j]) * t; bi = sid[j]
                # position across the strand (-1..1) for grooves
                cx = U[j, 1] * dz - U[j, 2] * dy; cy = U[j, 2] * dx - U[j, 0] * dz; cz = U[j, 0] * dy - U[j, 1] * dx
                cl = np.sqrt(cx * cx + cy * cy + cz * cz) + 1e-9
                bw = (ex * cx + ey * cy + ez * cz) / cl / max(r, 1e-5)
            h = max(k - abs(acc - d), 0.0) / k if k > 0 else 0.0
            acc = min(acc, d) - h * h * k * 0.25
        D[i] = acc; T[i] = bt; I[i] = bi; W[i] = bw
    return D, T, I, W


class Strands:
    def __init__(s, k=0.004): s.k, s.r, s.n = k, [], 0

    def add(s, ctrl, rad, up=None, flat=1.0, seg=10, center=None):
        """ctrl = control points, rad = radii along the strand, up = thin direction (or centre it points away from)."""
        p = bez(ctrl, seg + 1); r = np.interp(np.linspace(0, 1, seg + 1), np.linspace(0, 1, len(rad)), rad)
        for i in range(seg):
            m = (p[i] + p[i + 1]) / 2; d = p[i + 1] - p[i]; e = p[min(i + 2, seg)] - p[max(i - 1, 0)]  # smooth direction
            u = np.asarray(up if up is not None else m - np.asarray(center if center is not None else (0, 1.36, 0)), float)
            u = u - e * (u @ e) / (e @ e + 1e-12); u = u - d * (u @ d) / (d @ d + 1e-12); u /= np.linalg.norm(u) + 1e-9
            s.r.append((*p[i], *p[i + 1], r[i], r[i + 1], *u, flat, s.n, i / seg, (i + 1) / seg))
        s.n += 1; s.a = None
        return s

    def eval(s, P):
        a = np.array(s.r, F); sh = P.shape[:-1]
        D, T, I, W = _eval(np.ascontiguousarray(P.reshape(-1, 3), F), a[:, :3].copy(), a[:, 3:6].copy(), a[:, 6].copy(), a[:, 7].copy(), a[:, 8:11].copy(), a[:, 11].copy(), a[:, 12].astype(np.int32), a[:, 13].copy(), a[:, 14].copy(), s.k, F(9))
        return D.reshape(sh), T.reshape(sh), I.reshape(sh), W.reshape(sh)

    def __call__(s, P): return s.eval(P)[0]
