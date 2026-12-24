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

/**
 * How a kind sits in the ground: sink (share of its size below the surface) and lean (0 upright … 1 along the slope).
 * Boulders lie on the slope and peaks stand almost upright, but go deep, so that no underside shows downhill.
 * @param {string} name @returns {{ sink: number, lean: number }}
 */
export function rockSeat(name) {
  if (PEAKS.includes(name)) return { sink: 0.32, lean: 0.35 };
  if (BOULDERS.includes(name)) return { sink: 0.07, lean: 0.75 };
  if (name === PEBBLES) return { sink: 0.01, lean: 1 };
  return { sink: 0.05, lean: 0.8 };
}
