// Where people enter a building: one entry per level, [side, along, depth] in milli-tiles.
//   side   's' = front (towards the viewer, +y), 'e' = right side
//   along  position of the door along that side, from the left (s) or from the back (e) corner of the plot
//   depth  how far the doorstep lies inside the plot (rendering only: length of the worn path, last steps of a figure)
// The simulation uses only the tile in front of the door. Measured from the models (public/models/buildings); a new
// model with its door elsewhere needs a new entry here. Types without an entry are open on all sides: the castle
// (its models show no gate; refiners fetch from it all day, a fixed side would cost a third of their output), towers,
// wells and the like. Open yards and pits: the gap through which one walks in.

/** @typedef {['s'|'e', number, number]} Door */

/** @type {Record<string, Door[]>} building type → door per level (missing levels use the last one) */
export const DOORS = {
  villageCenter: [['s', 3830, 2600], ['s', 3830, 2500], ['s', 3830, 2500]],
  residence: [['e', 1250, 200], ['e', 1500, 200], ['e', 1450, 200]],
  farm: [['s', 1570, 700], ['s', 1150, 250], ['s', 1190, 350]],
  chapel: [['s', 1570, 950], ['s', 1140, 100], ['s', 1500, 50]],
  storehouse: [['s', 1450, 900], ['s', 1970, 800]],
  university: [['s', 2050, 1700], ['s', 2170, 450]],
  bank: [['s', 1120, 500], ['s', 1100, 50]],
  brickworks: [['s', 1750, 1200], ['s', 1250, 1000]],
  sawmill: [['s', 1700, 1300], ['s', 750, 1200]],
  stonemason: [['s', 2050, 1200], ['s', 1700, 1000]],
  smithy: [['s', 1850, 1200], ['s', 1970, 1000]],
  alchemist: [['s', 1060, 900], ['s', 850, 150]],
  clayMine: [['s', 1300, 350], ['s', 2100, 400], ['s', 2200, 200]],
  stoneMine: [['s', 1450, 200], ['s', 1100, 350], ['s', 450, 400]],
  ironMine: [['s', 1350, 700], ['s', 1200, 600], ['s', 1100, 500]],
  sulfurMine: [['s', 1400, 250], ['s', 1600, 350], ['s', 1500, 300]],
  barracks: [['s', 2060, 1000], ['s', 2000, 1000]],
  archery: [['s', 3350, 1300], ['s', 3350, 1200]],
  stable: [['s', 1700, 450], ['s', 1950, 300]],
  foundry: [['s', 2500, 1400], ['s', 2750, 1200]],
  weatherTower: [['s', 960, 100]],
  weatherPlant: [['s', 2000, 1000]],
};

/** Door of a building type at a level, or null. @returns {Door|null} */
export const doorOf = (type, level = 0) => { const l = Object.hasOwn(DOORS, type) ? DOORS[type] : null; return l ? l[Math.min(level, l.length - 1)] : null; };
