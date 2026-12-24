// Loading the CC0 models (KayKit by Kay Lousberg, www.kaylousberg.com).
// The mapping game type → model is here; without loaded models the procedural placeholders take over.
// Swapping graphics: replace files in public/assets and adjust the tables below.

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { loadCharacterManifest, loadCharacterModels, characterFileCount } from './characters.js';
import { loadGroundImages, GROUND_IMAGE_KINDS } from './textures.js';
import { loadNatureImages, NATURE_IMAGE_KINDS } from './naturetex.js';
import { getQuality } from './quality.js';
import { siteUrl, assetUrl } from '../paths.js';
import { playerColorIndex } from './playerColors.js';
import { SUMMER_NATURE_MODELS, NATURE_MODEL_LODS } from './treeModels.js';
import { trackLoad } from './lazyLoads.js';
import { prepareWaves } from './wave.js';

/** Colour versions of the models in palette order (player → colour: playerColorIndex in playerColors.js). */
export const ASSET_COLORS = ['blue', 'red', 'green', 'yellow'];

/**
 * Building type → model per level (last entry applies to higher levels). Own models (scripts/asset-gen/building.mjs)
 * exist ONCE (`buildings/<name>.glb`, pennant in magenta, the game colours it when drawing) and are only loaded
 * when the building appears; KayKit models per player colour (`<name>_<colour>.glb`) are preloaded.
 */
export const OWN_BUILDING_ASSETS = {
  headquarters: ['castle', 'castle2', 'castle3'],
  villageCenter: ['village', 'village2', 'village3'],
  residence: ['house', 'house2', 'house3'],
  farm: ['farm', 'farm2', 'farm3'],
  chapel: ['chapel', 'chapel2', 'chapel3'],
  storehouse: ['storehouse', 'storehouse2'],
  university: ['university', 'university2'],
  bank: ['bank1', 'bank2'],
  brickworks: ['brickworks', 'brickworks2'],
  sawmill: ['sawmill', 'sawmill2'],
  stonemason: ['stonemason', 'stonemason2'],
  smithy: ['smithy', 'smithy2'],
  alchemist: ['alchemist', 'alchemist2'],
  clayMine: ['clay_mine', 'clay_mine2', 'clay_mine3'],
  stoneMine: ['stone_mine', 'stone_mine2', 'stone_mine3'],
  ironMine: ['iron_mine', 'iron_mine2', 'iron_mine3'],
  sulfurMine: ['sulfur_mine', 'sulfur_mine2', 'sulfur_mine3'],
  barracks: ['barracks', 'barracks2'],
  archery: ['archery', 'archery2'],
  stable: ['stable', 'stable2'],
  foundry: ['foundry', 'foundry2'],
  tower: ['tower', 'tower2', 'tower3'],
  clock: ['clock'],
  windwheel: ['windwheel'],
  weatherTower: ['weather_tower'],
  weatherPlant: ['weather_plant'],
  banditCamp: ['bandit_camp'],
  fountain: ['fountain'],
  statue: ['statue'],
};
/** KayKit placeholders for types without their own model. */
export const KAYKIT_BUILDING_ASSETS = {};
export const BUILDING_ASSETS = { ...KAYKIT_BUILDING_ASSETS, ...OWN_BUILDING_ASSETS };

/** File name (without folder) of a building's own model at a level, or null. */
export const ownModelName = (type, level) => { const l = OWN_BUILDING_ASSETS[type]; return l ? l[Math.min(level, l.length - 1)] : null; };

/** Own building models: foundation in the model (no stone base from the game), team colour from magenta. */
export const OWN_BUILDING_MODELS = new Set(Object.values(OWN_BUILDING_ASSETS).flat());
const bareName = (asset) => asset.replace(/^buildings\//, '').replace(/_(blue|red|green|yellow)$/, '').replace(/\.lod\d$/, '');
/** @param {string|null} asset e.g. 'buildings/house' */
export const isOwnBuildingModel = (asset) => !!asset && OWN_BUILDING_MODELS.has(bareName(asset));

/** Outline of the hole (tiles from the centre of the plot) of a pit model: mineGround.js cuts the terrain open there. */
const PITS = Object.fromEntries(Object.entries(import.meta.glob('./buildingData/*.pit.json', { import: 'outline', eager: true }))
  .map(([k, v]) => [k.replace(/^.*\//, '').replace('.pit.json', ''), v]));
/** @param {string|null} asset @returns {number[][]|null} */
export const ownBuildingPit = (asset) => (asset ? PITS[bareName(asset)] ?? null : null);
/**
 * Models built in tiles around the centre of their plot, with their own y = 0 as the ground: they are drawn as they are,
 * so work places and effects (buildingData/) fit even where a flag or sail reaches beyond the plot. Foundation and posts
 * reach a little below the ground (no gap on uneven ground). Ruins and campfire keep this origin, but are scaled with their plot
 * (older savegames have smaller village centres). All others are fitted to the plot and stand on their lowest point.
 */
export const OWN_BUILDING_ZERO = new Set([
  'alchemist', 'alchemist2', 'archery', 'archery2', 'bank1', 'bank2', 'barracks', 'barracks2', 'brickworks',
  'brickworks2', 'chapel', 'chapel2', 'chapel3', 'farm', 'farm2', 'farm3', 'foundry', 'foundry2',
  'clay_mine', 'clay_mine2', 'clay_mine3', 'iron_mine', 'iron_mine2', 'iron_mine3',
  'sawmill', 'sawmill2', 'smithy', 'smithy2', 'stable', 'stable2', 'stone_mine', 'stone_mine2', 'stone_mine3',
  'stonemason', 'stonemason2', 'storehouse', 'storehouse2', 'sulfur_mine', 'sulfur_mine2', 'sulfur_mine3',
  'university', 'university2', 'village', 'village2', 'village3',
  'house', 'house2', 'house3', 'clock', 'fountain', 'statue', 'windwheel', 'weather_tower', 'weather_plant', 'bandit_camp',
  'house_ruin', 'village_ruin', 'campfire',
]);
/** @param {string|null} asset */
export const ownBuildingZero = (asset) => !!asset && OWN_BUILDING_ZERO.has(bareName(asset));

/** Tiles by which a fitted model reaches into the ground: without a ground slab its walls need it on uneven ground. */
const OWN_BUILDING_SINK = { castle: 0.1, castle2: 0.1, castle3: 0.1, tower3: 0.1 };

/** Own models that are needed right at the start (castle, village centre, level-1 house). */
const OWN_PRELOAD = ['castle', 'village', 'house'];

/** Number of simplified LOD levels per building model (<name>.lod1.glb …, see scripts/build-lods.mjs). */
export const BUILDING_LODS = 2;

const NEUTRAL = [
  'buildings/scaffolding', 'buildings/stage_A', 'buildings/stage_B', 'buildings/stage_C', 'buildings/destroyed',
  'nature/rock_single_A', 'nature/rock_single_B', 'nature/rock_single_C', 'nature/rock_single_D', 'nature/rock_single_E',
  'nature/mountain_A', 'nature/mountain_B', 'nature/mountain_C',
];

/** @type {Map<string, {scene: THREE.Object3D, animations: THREE.AnimationClip[]}>} */
const cache = new Map();
let base = './models/';

export const hasAsset = (name) => cache.has(name);

/** Loaded model into the cache: shadows on, cloth prepared for the wind. */
function store(name, g) {
  g.scene.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  prepareWaves(g.scene);
  cache.set(name, { scene: g.scene, animations: g.animations });
}
/** Cached models (for Renderer.dispose: free GPU data, models stay loaded). */
export const sharedAssetRoots = () => [...cache.values()].map((a) => a.scene);

/**
 * Loads all models for the given number of players. Errors are not fatal (placeholders remain).
 * @param {number} players
 * @param {(done: number, total: number) => void} [onProgress]
 */
export async function loadAssets(players, onProgress = () => {}, baseUrl = siteUrl('models/'), opts = {}) {
  base = baseUrl;
  const names = [...NEUTRAL];
  // own trees and bush (summer) immediately: original (texture) and the used LOD levels; winter on demand
  for (const f of SUMMER_NATURE_MODELS) names.push(...natureModelFiles(f));
  const files = new Set(Object.values(KAYKIT_BUILDING_ASSETS).flat());
  const lods = opts.lods ?? true;
  for (let p = 0; p < players; p++) for (const f of files) {
    const n = `buildings/${f}_${ASSET_COLORS[playerColorIndex(p)]}`;
    names.push(n);
    if (lods) for (let k = 1; k <= BUILDING_LODS; k++) names.push(`${n}.lod${k}`);
  }
  for (const f of OWN_PRELOAD) {
    names.push(`buildings/${f}`);
    if (lods) for (let k = 1; k <= BUILDING_LODS; k++) names.push(`buildings/${f}.lod${k}`);
  }
  useLods = lods;
  // file extension can be overridden (e.g. embedded .json version for hosts without .glb)
  const ext = globalThis.KRONLAND_MODEL_EXT ?? '.glb';
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  lazy = { loader, ext };
  // figure manifest first (small), so the total for the progress is known
  const manifest = opts.characters === false ? null : await loadCharacterManifest(base);
  const ground = opts.ground === false ? 0 : GROUND_IMAGE_KINDS.length;
  // texture for trees, bushes, rocks: not on level "low" (switched off there, saves download and shader)
  const nature = opts.ground === false || getQuality().tier === 'low' ? 0 : NATURE_IMAGE_KINDS.length;
  const total = names.length + (manifest ? characterFileCount() : 0) + ground + nature;
  let done = 0;
  const tick = () => onProgress(++done, total);
  await Promise.all([
    // painted ground textures at the size of the graphics level (phone: small version)
    ground ? loadGroundImages(siteUrl('textures/ground/'), getQuality().textureSize, tick) : null,
    nature ? loadNatureImages(siteUrl('textures/nature/'), tick) : null,
    ...names.map((n) => loader.loadAsync(assetUrl(`${base}${n}${ext}`))
      .then((g) => store(n, g))
      .catch(() => {})
      .finally(tick)),
    manifest ? loadCharacterModels((url) => loader.loadAsync(assetUrl(url.replace(/\.glb$/, ext))), base, tick) : null,
  ]);
  return cache.size;
}

/**
 * Copy of a loaded model, scaled to a footprint (width × depth in tiles).
 * @param {string} name @param {number} w @param {number} d @param {number} [fill]
 * @param {string} [fitTo] model whose dimensions determine the scaling (LOD levels thus fit the original exactly)
 * @param {boolean} [zero] draw the model in its own size (buildings from OWN_BUILDING_ZERO)
 */
export function fittedModel(name, w, d, fill = 0.9, fitTo = name, zero = false) {
  const a = cache.get(name);
  if (!a) return null;
  const obj = a.scene.clone(true);
  // LOD levels without a texture of their own take over the material of the original
  if (fitTo !== name && cache.has(fitTo)) shareMaterials(obj, cache.get(fitTo).scene);
  const box = boxOf(fitTo);
  const size = box.getSize(new THREE.Vector3());
  // fit per axis (long buildings use the long side of the plot), for a square footprint as before
  const s = zero ? 1 : Math.min((w * fill) / size.x, (d * fill) / size.z);
  obj.scale.setScalar(s);
  const c = box.getCenter(new THREE.Vector3());
  if (!ownBuildingZero(fitTo)) obj.position.set(-c.x * s, -box.min.y * s - (OWN_BUILDING_SINK[bareName(fitTo)] ?? 0), -c.z * s);
  const g = new THREE.Group();
  g.add(obj);
  return g;
}

const boxes = new Map();
function boxOf(name) {
  if (!boxes.has(name)) boxes.set(name, new THREE.Box3().setFromObject(cache.get(name).scene));
  return boxes.get(name);
}

/**
 * Transfer the materials of the original to a LOD level (same mesh names, otherwise first material).
 * Levels with an own look keep their material: vertex colours instead of UV (older far levels, scripts/build-lods.mjs)
 * or an own baked texture (scripts/asset-gen/lodbake).
 */
function shareMaterials(obj, src) {
  const byName = new Map();
  let first = null;
  src.traverse((m) => { if (m.isMesh) { byName.set(m.name, m.material); first ??= m.material; } });
  obj.traverse((m) => { if (m.isMesh && !hasOwnLook(m)) m.material = byName.get(m.name) ?? first; });
}
/** Mesh with vertex colours and without UV (standalone far level)? */
export const isBakedGeometry = (g) => !!g?.attributes?.color && !g.attributes.uv;
/** Mesh of a LOD level that needs nothing from the original: vertex colours or an own texture (lodbake). */
export const hasOwnLook = (m) => isBakedGeometry(m.geometry) || !!m.material?.map;

/** Existing LOD levels of a model (names), level 0 = original. */
export function assetLods(name) {
  const out = [name];
  for (let k = 1; k <= BUILDING_LODS; k++) if (cache.has(`${name}.lod${k}`)) out.push(`${name}.lod${k}`);
  return out;
}

/** Can a loaded model be displayed without the original (only meshes with an own look, e.g. the far level)? */
function standalone(name) {
  const a = cache.get(name);
  if (!a) return false;
  if (a.standalone === undefined) {
    let ok = true, any = false;
    a.scene.traverse((m) => { if (m.isMesh) { any = true; ok &&= hasOwnLook(m); } });
    a.standalone = ok && any;
  }
  return a.standalone;
}

/**
 * Model name for a building, or null. If the original of an own model is missing, it is reloaded; if the
 * standalone far level is already there (it loads before the original), it stands in for the whole building until then.
 */
export function buildingAssetName(type, level, owner) {
  const own = OWN_BUILDING_ASSETS[type];
  if (own) {
    const n = `buildings/${own[Math.min(level, own.length - 1)]}`;
    if (cache.has(n)) return n;
    requestAsset(n);
    const far = `${n}.lod${BUILDING_LODS}`;
    if (standalone(far)) return far;
    // until the own model is there: KayKit version if available, otherwise procedural
  }
  const list = KAYKIT_BUILDING_ASSETS[type];
  if (!list) return null;
  const n = `buildings/${list[Math.min(level, list.length - 1)]}_${ASSET_COLORS[playerColorIndex(owner)]}`;
  return cache.has(n) ? n : null;
}

/** Reload on demand (own building models including LOD levels); the building rebuilds at the next reconciliation. */
let lazy = null, useLods = true;
const pending = new Set();
/** @param {string} n @param {boolean} [withLods] false: models drawn without LOD levels (ruins, bridge, campfire, cannon) */
function requestAsset(n, withLods = true) {
  if (!lazy || pending.has(n) || cache.has(n)) return;
  pending.add(n);
  const load = (name) => lazy.loader.loadAsync(assetUrl(`${base}${name}${lazy.ext}`)).then((g) => store(name, g));
  // LOD levels first, so that the original only becomes visible when everything is there
  const lodNames = useLods && withLods ? Array.from({ length: BUILDING_LODS }, (_, k) => `${n}.lod${k + 1}`) : [];
  const done = Promise.all(lodNames.map((f) => load(f).catch(() => {}))).then(() => load(n)).catch(() => {}).finally(() => pending.delete(n));
  // the loading screen may wait for it (src/render/lazyLoads.js)
  trackLoad(done, [...lodNames, n].map((f) => assetUrl(`${base}${f}${lazy.ext}`)));
}
/** Own bridge model (a whole bridge, models.js stretches the middle part). */
export const BRIDGE_ASSET = 'bridge';

/** Own model without LOD levels (scene) or null – then it is reloaded (ruins, bridge, campfire, cannon). */
export function ownAsset(file) {
  const n = `buildings/${file}`;
  if (cache.has(n)) return cache.get(n).scene;
  requestAsset(n, false);
  return null;
}

/** Is a model currently being reloaded? (The building reconciliation checks this in order to rebuild after loading.) */
export const assetPending = (type, level) => assetState(type, level) < 2;
/**
 * Load state of a building's model: 2 = original there (or no own model), 1 = only the standalone
 * far level (simplified shape instead of placeholder), 0 = nothing yet. The reconciliation rebuilds on every change.
 */
export function assetState(type, level) {
  if (type === 'bridge') return lazy && !cache.has(`buildings/${BRIDGE_ASSET}`) ? 0 : 2;
  const own = OWN_BUILDING_ASSETS[type];
  if (!own) return 2;
  const n = `buildings/${own[Math.min(level, own.length - 1)]}`;
  return cache.has(n) ? 2 : standalone(`${n}.lod${BUILDING_LODS}`) ? 1 : 0;
}

/** Files of a tree or bush model: original and the used LOD levels. @param {string} name */
const natureModelFiles = (name) => [`buildings/${name}`, ...NATURE_MODEL_LODS.map((k) => `buildings/${name}.lod${k}`)];

/**
 * Reload tree/bush models (winter versions at the first winter). Missing files are not an error.
 * @param {string[]} models names without folder @returns {Promise<number>} number of originals now loaded
 */
export async function loadNatureModels(models) {
  if (!lazy) return 0;
  const files = models.flatMap(natureModelFiles).filter((n) => !cache.has(n));
  await Promise.all(files.map((n) => lazy.loader.loadAsync(assetUrl(`${base}${n}${lazy.ext}`)).then((g) => {
    g.scene.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    cache.set(n, { scene: g.scene, animations: g.animations });
  }).catch(() => {})));
  return models.filter((m) => cache.has(`buildings/${m}`)).length;
}

/**
 * Copy with float attributes. meshopt stores positions quantised (normalised Int16): transforming those in place would clip
 * values outside [-1, 1].
 * @param {THREE.BufferGeometry} src
 */
export function floatGeometry(src) {
  const g = src.clone();
  for (const [k, a] of Object.entries(g.attributes)) {
    if (a.array instanceof Float32Array && !a.isInterleavedBufferAttribute) continue;
    const f = new Float32Array(a.count * a.itemSize);
    for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) f[i * a.itemSize + c] = a.getComponent(i, c);
    g.setAttribute(k, new THREE.BufferAttribute(f, a.itemSize));
  }
  return g;
}

/**
 * Load a model on demand (null: missing or models switched off).
 * @param {string} name file without extension below models/ @returns {Promise<{ scene: THREE.Object3D }|null>}
 */
export async function loadModel(name) {
  if (!cache.has(name)) {
    if (!lazy) return null;
    try { store(name, await lazy.loader.loadAsync(assetUrl(`${base}${name}${lazy.ext}`))); } catch { return null; }
  }
  return cache.get(name) ?? null;
}

/** Geometry and material of a model for instancing (all sub-meshes in model coordinates). */
export function instancedParts(name) {
  const a = cache.get(name);
  if (!a) return null;
  a.scene.updateMatrixWorld(true);
  const parts = [];
  a.scene.traverse((m) => {
    if (!m.isMesh) return;
    parts.push({ geometry: floatGeometry(m.geometry).applyMatrix4(m.matrixWorld), material: m.material });
  });
  return parts;
}
