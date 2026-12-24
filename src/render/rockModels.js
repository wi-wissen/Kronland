// Own rocks and resource piles (built in code by scripts/asset-gen/sculpt/rocks): one file with all models on one shared
// texture atlas, public/models/buildings/rocks.glb. Here the names and the pure data (tests/render/rockModels.test.js);
// geometry and material are built by nature.js.

/** File (without folder) that holds every rock as a mesh of its own; '<name>_far' is the coarser level. */
export const ROCK_FILE = 'rocks';

/** Boulders and groups, about one tile wide at size 1; also in the clear-view test of the camera. */
export const BOULDERS = ['boulder_slab', 'boulder_split', 'boulder_lean', 'boulder_round', 'boulder_group'];
/** Rock peaks for high ridges, two tiles wide and up to 1.6 high at size 1. */
export const PEAKS = ['peak_tooth', 'peak_ridge', 'peak_steps'];
/** Small rocks of the meadow and between the boulders. */
export const SMALL_ROCKS = ['rock', 'rockB'];
export const PEBBLES = 'pebbles';

/** Resources with a pile model (`pile_<res>`); wood has a stack of logs of its own. */
export const PILE_RES = ['clay', 'stone', 'iron', 'sulfur', 'gold'];
export const pileName = (res) => `pile_${PILE_RES.includes(res) ? res : 'stone'}`;

/** Plain colours in the bottom strip of the atlas (24 px fields of 1024), used for the pennants of the shafts. */
const SWATCHES = ['clay', 'stone', 'iron', 'sulfur', 'gold'];
/** Texture coordinate of the plain colour of a resource. @returns {[number, number]} */
export const swatchUv = (res) => [(Math.max(0, SWATCHES.indexOf(res)) * 24 + 12) / 1024, 1 - 12 / 1024];

/** Ground falling away more steeply than this around a boulder (height per tile): it would seem to stick to the wall, so none lies there. */
export const BOULDER_SLOPE = 0.75;
/** Foot of a peak at size 1: how deep it reaches into the ground (bury in rocks.py), half its length (x) and depth (z). */
export const PEAK_FOOT = { deep: 0.85, x: 1.5, z: 1 };

/**
 * Seat of a peak: only on a crest, where the ground falls away about equally on opposite sides (on a flank one side would
 * be buried and the other would show its foot), and low enough that the foot stays in the ground all around.
 * @param {(dx: number, dz: number) => number} ground height next to the middle @param {number} s size @param {number} rot turn around the vertical axis
 * @returns {{ y: number, lean: number }|null} height of the model origin, difference between opposite sides (at size 1); null = no place
 */
export function peakSeat(ground, s, rot) {
  const c = Math.cos(rot), n = Math.sin(rot), mid = ground(0, 0);
  let lean = 0, low = Infinity;
  for (let i = 0; i < 6; i++) { // pairs of opposite points; most places drop out at the first one
    const a = (i / 6) * Math.PI, u = Math.cos(a) * PEAK_FOOT.x * s, v = Math.sin(a) * PEAK_FOOT.z * s, dx = u * c + v * n, dz = v * c - u * n;
    const h = ground(dx, dz), o = ground(-dx, -dz);
    lean = Math.max(lean, Math.abs(h - o) / s);
    low = Math.min(low, h, o);
    if (lean > 0.4 || mid - low > 0.6 * s) return null;
  }
  return { y: Math.min(mid - 0.25 * s, low + (PEAK_FOOT.deep - 0.12) * s), lean };
}

/**
 * How a kind sits in the ground: sink (share of its size below the surface) and lean (0 upright … 1 along the slope).
 * Boulders lie on the slope and peaks stand almost upright, but go deep, so that no underside shows downhill.
 * @param {string} name @returns {{ sink: number, lean: number }}
 */
export function rockSeat(name) {
  if (PEAKS.includes(name)) return { sink: 0.12, lean: 0 }; // upright; its height comes from peakSeat
  if (BOULDERS.includes(name)) return { sink: 0.07, lean: 0.75 };
  if (name === PEBBLES) return { sink: 0.01, lean: 1 };
  return { sink: 0.05, lean: 0.8 };
}
