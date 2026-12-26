// Small helpers for natural-looking ground (rendering only, not used in the simulation).

const linear = (t) => t, soft = (t) => t * t * (3 - 2 * t);

/** Smooth noise 0…1. */
export const vnoise = (x, y, seed) => noise(x, y, seed, soft);
/** The same noise in faces with edges instead of soft waves: for broken rock. */
export const facetNoise = (x, y, seed) => noise(x, y, seed, linear);

function noise(x, y, seed, ease) {
  const h = (i, j) => {
    let n = (Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(seed, 1442695041)) | 0;
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  };
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
  const sx = ease(fx), sy = ease(fy);
  const a = h(xi, yi) + (h(xi + 1, yi) - h(xi, yi)) * sx;
  const b = h(xi, yi + 1) + (h(xi + 1, yi + 1) - h(xi, yi + 1)) * sx;
  return a + (b - a) * sy;
}

/** Soft step from 0 at `a` to 1 at `b`. */
export const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
