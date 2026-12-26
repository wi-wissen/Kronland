// The edge of the water as it runs up the bank and falls back, shared by the water (breakers rolling in) and the ground
// (the thin sheet of water, its seam of foam and the wet strip it leaves). Both read the same clock, so a line of foam
// that arrives at the bank becomes the sheet that runs up. Distances are those of the field map of the water
// (waterField.js), in tiles; on land they are negative.

/** Seconds between two waves, distance of two lines of foam on the water (tiles), farthest run-up (tiles). */
export const BEAT_S = 7.5, WAVE_GAP = 1.5, RUN_UP = 0.62;
/** After this time (s) waves (1/7.5 per second) and rings (0.9 per second) are where they began: the clock may start over. */
export const SHORE_TURN = 3000;
/** Share of the beat in which the water runs up; the rest of the time it falls back. */
const UP = 0.3;

const fract = (v) => v - Math.floor(v);
const soft = (t) => t * t * (3 - 2 * t);

/** Own time of a stretch of the bank (turns), as shoreOwn() in the shader. @param {number} x @param {number} z */
export const ownTime = (x, z) => 0.42 * Math.sin(x * 0.31 + 1.3 * Math.sin(z * 0.23)) + 0.36 * Math.sin(z * 0.37 - x * 0.11 + 2);

/**
 * How far the water reaches onto the land and how far the ground is wet, as shares of the farthest run-up.
 * @param {number} turn beat of the waves (turns) @returns {{ reach: number, wet: number }}
 */
export function runUp(turn) {
  const q = fract(turn);
  const reach = q < UP ? 1 - (1 - q / UP) ** 2 : 1 - soft((q - UP) / (1 - UP));
  // the mark of the last wave dries from its edge, until the next one runs over it
  return { reach, wet: Math.max(reach, 1 - 0.5 * fract(q - UP)) };
}

/**
 * On land the distances are stretched where the water is small: ponds and brooks only lick at their bank.
 * @param {number} open farthest distance to the bank nearby (tiles)
 */
export const landStretch = (open) => 3.2 - 2.2 * soft(Math.max(0, Math.min(1, (open - 1) / 3)));

const f = (v) => v.toFixed(4);
export const SHORE_GLSL = `
float shoreOwn(vec2 p) { return 0.42 * sin(p.x * 0.31 + 1.3 * sin(p.y * 0.23)) + 0.36 * sin(p.y * 0.37 - p.x * 0.11 + 2.0); }
// x: how far the sheet of water reaches, y: how far the ground is wet (tiles)
vec2 shoreRun(float turn) {
  float q = fract(turn), up = 1.0 - q / ${f(UP)}, back = clamp((q - ${f(UP)}) / ${f(1 - UP)}, 0.0, 1.0);
  float reach = q < ${f(UP)} ? 1.0 - up * up : 1.0 - back * back * (3.0 - 2.0 * back);
  return vec2(reach, max(reach, 1.0 - 0.5 * fract(q - ${f(UP)}))) * ${f(RUN_UP)};
}`;

/** Slope of the rings that drops draw on still water; one size of cells per tile of q, time in seconds. */
export const RINGS_GLSL = `
vec4 dropHash(vec2 c) {
  vec4 q = vec4(dot(c, vec2(127.1, 311.7)), dot(c, vec2(269.5, 183.3)), dot(c, vec2(419.2, 371.9)), dot(c, vec2(73.7, 157.1)));
  return fract(sin(q) * 43758.5453);
}
vec2 dropRing(vec2 q, float time) {
  vec2 cell = floor(q);
  float beat = time * 0.9 + dropHash(cell).w, t = fract(beat);
  vec2 o = q - cell - 0.3 - 0.4 * dropHash(cell + mod(floor(beat), 2700.0) * 0.37).xy;
  float d = max(length(o), 0.01), wave = (d - t * 0.3) * 26.0;
  return o / d * cos(wave * 2.0) * exp(-wave * wave) * (1.0 - t);
}`;
