// Data files per building model: work places (<model>.spots.json, workSpots.js) and places for fire, smoke and sparks
// (<model>.effects.json, buildingEffects.js). A further building only needs its files in buildingData/.

/** @param {Record<string, any>} files path → content @returns {Record<string, any[]>} model name → list */
const byModel = (files) => Object.fromEntries(Object.entries(files).map(([k, v]) => [k.replace(/^.*\//, '').replace(/\.\w+\.json$/, ''), v]));

/** @type {Record<string, import('./workSpots.js').WorkSpot[]>} */
export const SPOTS = byModel(import.meta.glob('./buildingData/*.spots.json', { import: 'default', eager: true }));
/** @type {Record<string, import('./buildingEffects.js').EffectPlace[]>} */
export const EFFECTS = byModel(import.meta.glob('./buildingData/*.effects.json', { import: 'default', eager: true }));
