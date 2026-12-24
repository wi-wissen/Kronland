// Poses of the ambient animals (wildlife.js): footsteps, leg positions and bone matrices. Pure arithmetic without WebGL
// (tests/render/wildlife.test.js). A planted hoof stays where it stands in the world until its next step, the leg follows
// by two-bone IK – nothing slides, neither in curves nor on slopes.
//
// Matrices are 3×4 (row by row, 12 numbers), from the rest pose of the model (tiles, y up, +z ahead) to the drawn animal
// relative to its place on the ground.

const { sin, cos, min, max, abs, sqrt, PI, hypot, exp } = Math;
const TAU = PI * 2;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const smooth = (t) => t * t * (3 - 2 * t);
/** Remainder in 0…1. */
const frac = (v) => v - Math.floor(v);
export const wrap = (a) => { a %= TAU; return a > PI ? a - TAU : a < -PI ? a + TAU : a; };

/**
 * Gaits per kind: `stride` tiles per cycle (at size 1), `swing` share of the cycle a foot is in the air, `at` start of
 * the swing per foot (front left, front right, back left, back right), `lift` height of the step, `bob`/`pitch` of the body.
 */
export const GAITS = {
  deer: {
    walk: { stride: 0.52, swing: 0.38, at: [0.25, 0.75, 0, 0.5], lift: 0.055, bob: 0.006, pitch: 0 },
    run: { stride: 1.75, swing: 0.72, at: [0.52, 0.58, 0, 0.05], lift: 0.15, bob: 0.085, pitch: 0.17 },
  },
  hare: {
    walk: { stride: 0.34, swing: 0.6, at: [0.42, 0.47, 0, 0], lift: 0.045, bob: 0.035, pitch: 0.24 },
    run: { stride: 0.92, swing: 0.74, at: [0.50, 0.57, 0, 0.03], lift: 0.06, bob: 0.075, pitch: 0.3 },
  },
};
const FEET = ['FL', 'FR', 'BL', 'BR'];

/** Skeleton of a model from the rows [name, parent, x, y, z] and the soles of the feet. @param {any[][]} rows @param {Record<string, number[]>} [feet] */
export function makeRig(rows, feet = {}) {
  const index = new Map(rows.map((r, i) => [r[0], i]));
  return {
    names: rows.map((r) => r[0]), index, count: rows.length, feet,
    parent: rows.map((r) => (r[1] ? index.get(r[1]) : -1)), rest: rows.map((r) => [r[2], r[3], r[4]]),
  };
}

// ---------- Small matrix kit ----------

const M = () => new Float32Array(12);
/** o = a · b (3×4). */
function mul(o, a, b) {
  for (let r = 0; r < 3; r++) {
    const x = a[r * 4], y = a[r * 4 + 1], z = a[r * 4 + 2];
    for (let c = 0; c < 4; c++) o[r * 4 + c] = x * b[c] + y * b[4 + c] + z * b[8 + c] + (c === 3 ? a[r * 4 + 3] : 0);
  }
  return o;
}
export function apply(m, x, y, z, o = [0, 0, 0]) {
  for (let r = 0; r < 3; r++) o[r] = m[r * 4] * x + m[r * 4 + 1] * y + m[r * 4 + 2] * z + m[r * 4 + 3];
  return o;
}
/** Rotation about the joint j: yaw (y), then pitch (x, positive = nose down), then roll (z), scaled. */
function turn(o, j, yaw, pitch, roll, sx = 1, sy = sx, sz = sx) {
  const cy = cos(yaw), sy_ = sin(yaw), cx = cos(pitch), s = sin(pitch), cz = cos(roll), sz_ = sin(roll);
  // Ry · Rx · Rz
  const a = cy * cz + sy_ * s * sz_, b = -cy * sz_ + sy_ * s * cz, c = sy_ * cx;
  const d = cx * sz_, e = cx * cz, f = -s;
  const g = -sy_ * cz + cy * s * sz_, h = sy_ * sz_ + cy * s * cz, i = cy * cx;
  o[0] = a * sx; o[1] = b * sy; o[2] = c * sz; o[4] = d * sx; o[5] = e * sy; o[6] = f * sz; o[8] = g * sx; o[9] = h * sy; o[10] = i * sz;
  o[3] = j[0] - (o[0] * j[0] + o[1] * j[1] + o[2] * j[2]);
  o[7] = j[1] - (o[4] * j[0] + o[5] * j[1] + o[6] * j[2]);
  o[11] = j[2] - (o[8] * j[0] + o[9] * j[1] + o[10] * j[2]);
  return o;
}
const T1 = M(), T2 = M();

// ---------- Footsteps ----------

/** Feet of an animal, planted at the neutral places. @param {any} a animal { x, z, yaw, size, kind } @param {any} rig */
export function plantFeet(a, rig) {
  a.feet = FEET.map((n) => {
    const r = rig.feet[n];
    return { name: n, rx: r[0], rz: r[2], x: 0, z: 0, h: 0, fx: 0, fz: 0, fh: 0, t: 1, t0: 0, own: false };
  });
  for (const f of a.feet) { const p = neutral(a, f); f.x = f.fx = p[0]; f.z = f.fz = p[1]; }
  a.phase = 0; a.gait = null;
}
/** Place of a foot below its joint, `ahead` tiles further on. */
function neutral(a, f, ahead = 0) {
  const s = a.size, c = cos(a.yaw), n = sin(a.yaw), z = (f.rz + (f.rz > 0 ? a.reach ?? 0 : 0)) * s + ahead, x = f.rx * s;
  return [a.x + c * x + n * z, a.z - n * x + c * z];
}

/**
 * Advance the feet after the animal has moved.
 * @param {any} a animal @param {number} dt seconds @param {number} dist tiles moved in this step @param {'walk'|'run'|null} gait
 */
export function stepFeet(a, dt, dist, gait) {
  const G = gait ? GAITS[a.kind][gait] : null;
  if (gait !== a.gait) {
    // start with the hind leg (from standing) or carry on from where every foot is
    if (!a.gait) a.phase = 0;
    a.gait = gait;
    for (const f of a.feet) { f.fx = f.x; f.fz = f.z; f.fh = f.h; f.t0 = -1; }
  }
  if (G) {
    const L = G.stride * a.size;
    a.phase = frac(a.phase + dist / L);
    a.feet.forEach((f, i) => {
      const p = frac(a.phase - G.at[i]);
      if (p < G.swing) {
        let t = p / G.swing;
        if (f.t >= 1) { f.t0 = 0; f.fx = f.x; f.fz = f.z; f.fh = 0; }
        if (f.t0 < 0) f.t0 = f.t < 1 ? min(t, 0.95) : 0; // gait changed in mid-air
        t = clamp((t - f.t0) / (1 - f.t0), 0, 1);
        // lands so far ahead that the foot is under its joint in the middle of the stance
        const left = (1 - p / G.swing) * G.swing * L, q = neutral(a, f, left + (1 - G.swing) * L * 0.5), e = smooth(t);
        f.x = f.fx + (q[0] - f.fx) * e; f.z = f.fz + (q[1] - f.fz) * e;
        f.h = f.fh * (1 - e) + sin(PI * t) * G.lift * a.size * (f.name[0] === 'F' ? 1 : 0.85);
        f.t = min(t, 0.999); f.own = false;
      } else { f.t = 1; f.h = 0; f.t0 = 0; }
    });
    return;
  }
  // standing: feet in the air come down, badly placed ones take a small step one after the other
  let busy = false;
  for (const f of a.feet) {
    if (f.t >= 1) continue;
    busy = true;
    if (!f.own) { f.own = true; f.fx = f.x; f.fz = f.z; f.fh = f.h; f.t = 0; }
    f.t = min(1, f.t + dt / (a.kind === 'hare' ? 0.12 : 0.26));
    const q = neutral(a, f), e = smooth(f.t);
    f.x = f.fx + (q[0] - f.fx) * e; f.z = f.fz + (q[1] - f.fz) * e;
    f.h = f.fh * (1 - e) + sin(PI * f.t) * 0.03 * a.size;
    if (f.t >= 1) { f.h = 0; f.own = false; }
  }
  if (busy) return;
  let worst = null, far = (a.kind === 'hare' ? 0.02 : 0.07) * a.size;
  for (const f of a.feet) { const q = neutral(a, f), d = hypot(f.x - q[0], f.z - q[1]); if (d > far) { far = d; worst = f; } }
  if (!worst) return;
  // hares move both feet of a pair at once
  for (const f of a.feet) if (f === worst || (a.kind === 'hare' && f.name[0] === worst.name[0])) { f.own = true; f.fx = f.x; f.fz = f.z; f.fh = 0; f.t = 0; }
}

// ---------- Legs ----------

const dirY = (o, dx, dy, dz, px, py, pz) => { // columns: x = y × z, y = along the bone, z = towards the pole
  const l = 1 / max(1e-6, hypot(dx, dy, dz)); dx *= l; dy *= l; dz *= l;
  const k = px * dx + py * dy + pz * dz; px -= k * dx; py -= k * dy; pz -= k * dz;
  const m = 1 / max(1e-6, hypot(px, py, pz)); px *= m; py *= m; pz *= m;
  o[0] = dy * pz - dz * py; o[3] = dz * px - dx * pz; o[6] = dx * py - dy * px;
  o[1] = dx; o[4] = dy; o[7] = dz; o[2] = px; o[5] = py; o[8] = pz;
  return o;
};
const RF = new Float32Array(9), PF = new Float32Array(9);
/** Matrix of a bone that ran from r0 to r1 at rest and runs from p0 towards p1 now (pole: rest +z → now pole). */
function bone(o, r0, r1, p0, p1, pole, s) {
  dirY(RF, r1[0] - r0[0], r1[1] - r0[1], r1[2] - r0[2], 0, 0, 1);
  dirY(PF, p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2], pole[0], pole[1], pole[2]);
  for (let r = 0; r < 3; r++) {
    for (let c = 0; c < 3; c++) o[r * 4 + c] = s * (PF[r * 3] * RF[c * 3] + PF[r * 3 + 1] * RF[c * 3 + 1] + PF[r * 3 + 2] * RF[c * 3 + 2]);
    o[r * 4 + 3] = p0[r] - (o[r * 4] * r0[0] + o[r * 4 + 1] * r0[1] + o[r * 4 + 2] * r0[2]);
  }
  return o;
}
const len = (a, b) => hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
/** Middle joint of a two-bone chain a–b with lengths l0, l1, bent towards the pole; pulls b in if it is out of reach. */
export function bend(a, b, l0, l1, pole) {
  let dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], d = hypot(dx, dy, dz);
  const reach = (l0 + l1) * 0.998;
  if (d > reach) { const k = reach / d; b[0] = a[0] + dx * k; b[1] = a[1] + dy * k; b[2] = a[2] + dz * k; dx *= k; dy *= k; dz *= k; d = reach; }
  d = max(d, abs(l0 - l1) + 1e-4);
  const x = (l0 * l0 - l1 * l1 + d * d) / (2 * d), h = sqrt(max(0, l0 * l0 - x * x));
  const ux = dx / d, uy = dy / d, uz = dz / d, k = pole[0] * ux + pole[1] * uy + pole[2] * uz;
  let px = pole[0] - k * ux, py = pole[1] - k * uy, pz = pole[2] - k * uz; const m = h / max(1e-6, hypot(px, py, pz)); px *= m; py *= m; pz *= m;
  return [a[0] + ux * x + px, a[1] + uy * x + py, a[2] + uz * x + pz];
}

// ---------- Four-legged animals ----------

/** Posture channels and their rest values (all smoothed towards the target, see `POSTURES`). */
const REST = { neck: 0, head: 0, look: 0, body: 0, low: 0, ears: 0, tail: 0, reach: 0 };
/**
 * Postures per kind: neck/head (rad, positive = down), body (pitch, negative = chest up), low (tiles the hips sink),
 * ears (rad backwards), tail (rad upwards), reach (tiles the front feet stand further ahead).
 */
export const POSTURES = {
  deer: {
    stand: {}, alert: { neck: -0.14, head: 0.06, ears: -0.15 }, walk: { neck: 0.22, head: -0.12 },
    graze: { neck: 2.02, head: -0.42, body: 0.17, low: 0.012, reach: 0.05, ears: 0.12 }, run: { neck: 0.42, head: -0.34, ears: 0.7, tail: 1.5 },
  },
  hare: {
    stand: { body: -0.1 }, alert: { body: -0.62, neck: 0.18, head: 0.34, low: 0.012, reach: -0.035 }, walk: { ears: 0.35 },
    graze: { neck: 0.42, head: 0.24, body: 0.06, ears: 0.5 }, run: { ears: 1.05, neck: 0.1, head: -0.1, tail: 0.4 },
  },
};

/** Smooth the posture channels. @param {any} a @param {number} dt @param {string} name posture @param {number} [look] yaw of the head */
export function easePosture(a, dt, name, look = 0) {
  const to = POSTURES[a.kind][name] ?? {}, p = (a.pose ??= { ...REST, ...to }), slow = name === 'graze' || (a.was === 'graze' && name === 'stand');
  a.was = name;
  const k = 1 - exp(-dt * (name === 'run' ? 9 : slow ? 2.6 : 5));
  for (const c of Object.keys(REST)) p[c] += ((c === 'look' ? look : to[c] ?? 0) - p[c]) * k;
  a.reach = p.reach;
}

/**
 * Bone matrices of a four-legged animal.
 * @param {any} rig @param {any} a animal with feet and pose @param {(x: number, z: number) => number} ground
 * @param {Float32Array} out 12 numbers per bone @param {number} t seconds (breathing, ears, tail)
 * @returns {number} height of the origin the matrices refer to
 */
export function poseQuad(rig, a, ground, out, t) {
  const s = a.size, I = rig.index, R = rig.rest, p = a.pose, G = a.gait ? GAITS[a.kind][a.gait] : null;
  const fx = sin(a.yaw), fz = cos(a.yaw), hz = -R[0][2] * s;
  // the ground under chest and hips gives height and slope
  const yf = ground(a.x + fx * hz, a.z + fz * hz), yb = ground(a.x - fx * hz, a.z - fz * hz), y0 = (yf + yb) / 2;
  const slope = -Math.atan2(yf - yb, 2 * hz) * 0.75;
  let bob = 0, pitch = p.body, flex = 0, sway = 0;
  const ph = a.phase;
  if (G) {
    if (a.gait === 'run' || a.kind === 'hare') {
      bob = G.bob * s * (0.35 + 0.65 * cos((ph - 0.15) * TAU)); pitch -= G.pitch * cos((ph - 0.03) * TAU); flex = 0.2 * sin((ph - 0.1) * TAU);
    } else { bob = G.bob * s * cos(ph * 2 * TAU); sway = 0.02 * sin(ph * TAU); }
    bob *= a.go ?? 1; pitch = p.body + (pitch - p.body) * (a.go ?? 1); flex *= a.go ?? 1;
  }
  const at = (n) => out.subarray(I.get(n) * 12, I.get(n) * 12 + 12);
  const breath = 1 + 0.008 * sin(t * 2.1 + a.seed);
  // root: yaw, slope and pitch about the hips, size
  const hips = at('hips');
  turn(T1, [0, 0, 0], a.yaw, 0, 0, s);
  turn(T2, R[0], 0, slope + pitch, sway, 1);
  mul(hips, T1, T2);
  hips[7] += bob - p.low * s;
  const child = (n, par, yaw, pit, roll, sx = 1, sy = sx, sz = sx) => mul(at(n), at(par), turn(T1, R[I.get(n)], yaw, pit, roll, sx, sy, sz));
  child('chest', 'hips', 0, flex, 0, breath);
  const buck = a.sex === 'stag', nod = G && a.gait === 'walk' && a.kind === 'deer' ? 0.05 * sin(ph * 2 * TAU + 1) : 0;
  child('neck', 'chest', p.look * 0.45, p.neck - (slope + pitch) * 0.6 - flex + nod, 0, buck ? 1.12 : 1, 1, buck ? 1.12 : 1);
  // chewing while the head is down, small glances otherwise
  const chew = p.neck > 1 ? 0.05 * sin(t * 7 + a.seed) * (sin(t * 0.9 + a.seed) > -0.2 ? 1 : 0) : 0;
  const hd = child('head', 'neck', p.look * 0.55, p.head + chew - nod, 0, a.headSize ?? 1);
  // antlers: only stags, otherwise folded into the head
  mul(at('antlers'), hd, turn(T1, R[I.get('antlers')], 0, 0, 0, buck ? 1 : 0.0001));
  const flick = (k) => { const v = sin(t * 0.83 + a.seed * k) + sin(t * 1.9 + a.seed * 2.3 * k); return v > 1.55 ? sin(t * 22) * 0.35 : 0; };
  child('earL', 'head', 0, -p.ears + flick(1), a.kind === 'deer' ? -p.ears * 0.5 : 0); child('earR', 'head', 0, -p.ears + flick(1.7), a.kind === 'deer' ? p.ears * 0.5 : 0);
  const wag = sin(t * 0.61 + a.seed) > 0.82 ? sin(t * 17) * 0.45 : 0;
  child('tail', 'hips', wag, p.tail, 0);

  // legs: the foot is given (world), the joints follow
  const c = cos(a.yaw), n = sin(a.yaw), fwd = [fx, 0.12, fz], A = [0, 0, 0], B = [0, 0, 0], K = [0, 0, 0];
  for (const f of a.feet) {
    const front = f.name[0] === 'F', i0 = I.get(f.name + '0'), r0 = R[i0], r1 = R[i0 + 1], par = front ? 'chest' : 'hips';
    apply(at(par), r0[0], r0[1], r0[2], A);
    B[0] = f.x - a.x; B[1] = ground(f.x, f.z) - y0 + f.h; B[2] = f.z - a.z;
    if (front) {
      const r2 = rig.feet[f.name];
      const k = bend(A, B, len(r0, r1) * s, len(r1, r2) * s, fwd);
      bone(at(f.name + '0'), r0, r1, A, k, fwd, s); bone(at(f.name + '1'), r1, r2, k, B, fwd, s);
    } else {
      const r2 = R[i0 + 2], r3 = rig.feet[f.name], l2 = len(r2, r3) * s;
      // cannon bone: at rest as sculpted; leans over the hoof that stays behind (hares lift the heel), folds in the air
      const back = ((f.x - a.x) * fx + (f.z - a.z) * fz) / s - f.rz, hare = a.kind === 'hare', tilt = (hare ? clamp(-back * 1.1, -0.35, 0.8) : clamp(back * 1.5, -0.75, 0.3)) + (f.h / s) * (hare ? 6 : 4.2);
      const dy = r2[1] - r3[1], dz = r2[2] - r3[2], ct = cos(tilt), st = sin(tilt), ky = dy * ct + dz * st * (a.kind === 'hare' ? -1 : 0.2), kz = dz * ct - dy * st * (a.kind === 'hare' ? 0.4 : 1);
      const q = l2 / max(1e-6, hypot(ky, kz)), dx = (r2[0] - r3[0]) * s;
      K[0] = B[0] + (kz * q) * n + dx * c; K[1] = B[1] + ky * q; K[2] = B[2] + (kz * q) * c - dx * n;
      const k = bend(A, K, len(r0, r1) * s, len(r1, r2) * s, fwd);
      // out of reach: the whole foot hangs on the hock
      bone(at(f.name + '0'), r0, r1, A, k, fwd, s); bone(at(f.name + '1'), r1, r2, k, K, fwd, s); bone(at(f.name + '2'), r2, r3, K, B, fwd, s);
    }
  }
  return y0;
}

// ---------- Birds, ducks, butterflies ----------

/** Pigeon: on the ground (pecking, wings folded) or in the air (`air` 0…1, `flap` angle of the wings, `bank`). */
export function poseBird(rig, a, out) {
  const I = rig.index, R = rig.rest, s = a.size, at = (n) => out.subarray(I.get(n) * 12, I.get(n) * 12 + 12);
  const child = (n, par, yaw, pit, roll, k = 1) => mul(at(n), at(par), turn(T1, R[I.get(n)], yaw, pit, roll, k));
  const fly = a.air > 0.02, b = at('body');
  turn(T1, [0, 0, 0], a.yaw, 0, 0, s);
  mul(b, T1, turn(T2, R[0], 0, fly ? a.pitch : a.peck * 1.05, a.bank ?? 0));
  child('head', 'body', a.look ?? 0, fly ? 0.25 : a.peck * 0.5 - (a.bobbing ?? 0), 0);
  child('fold', 'body', 0, 0, 0, fly ? 0.0001 : 1);
  const w = fly ? 1 : 0.0001;
  child('wL', 'body', 0, 0, a.flap, w); child('wL1', 'wL', 0, 0, a.flap1); child('wR', 'body', 0, 0, -a.flap, w); child('wR1', 'wR', 0, 0, -a.flap1);
  child('tail', 'body', 0, fly ? 0.05 : a.peck * -0.25, 0); child('legs', 'body', 0, fly ? 1.1 : -a.peck * 1.05, 0, fly ? 0.7 : 1);
}

/** Duck on the water: `dip` 0…1 tips it over to dabble. */
export function poseDuck(rig, a, out, t) {
  const I = rig.index, R = rig.rest, s = a.size, at = (n) => out.subarray(I.get(n) * 12, I.get(n) * 12 + 12);
  const child = (n, par, yaw, pit, roll, k = 1) => mul(at(n), at(par), turn(T1, R[I.get(n)], yaw, pit, roll, k));
  turn(T1, [0, 0, 0], a.yaw, 0, 0, s);
  mul(at('body'), T1, turn(T2, R[0], 0, a.dip * 1.45 + 0.03 * sin(t * 1.7 + a.seed), 0.04 * sin(t * 1.3 + a.seed * 2)));
  child('head', 'body', a.look ?? 0, a.dip * 0.5, 0); child('fold', 'body', 0, 0, 0);
  const wag = sin(t * 0.7 + a.seed) > 0.86 ? sin(t * 24) * 0.4 : 0;
  child('tail', 'body', wag, 0, 0);
}

export function poseButterfly(rig, a, out) {
  const I = rig.index, R = rig.rest, at = (n) => out.subarray(I.get(n) * 12, I.get(n) * 12 + 12);
  turn(at('body'), [0, 0, 0], a.yaw, a.pitch ?? -0.35, 0, a.size);
  mul(at('wL'), at('body'), turn(T1, R[I.get('wL')], 0, 0, a.flap)); mul(at('wR'), at('body'), turn(T1, R[I.get('wR')], 0, 0, -a.flap));
}
