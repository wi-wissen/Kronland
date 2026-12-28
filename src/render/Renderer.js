// Rendering: reads the state of the simulation and draws it. Never changes the game state.

import * as THREE from 'three';
import { Terrain } from './terrain.js';
import { collectHeld } from './retain.js';
import { Water } from './water.js';
import { setClouds, moveClouds } from './cloudShadow.js';
import { Rain } from './rain.js';
import { Lightning, STRENGTH as LIGHTNING } from './lightning.js';
import { settleWet } from './puddles.js';
import { DRAW_ORDER, Environment } from './environment.js';
import { skyInView } from './horizon.js';
import { getQuality } from './quality.js';
import {
  treeLodVariants, stumpVariant, scatterKinds, depositModel, shaftMarker, spotMarker, markerUniforms, rng,
} from './nature.js';
import {
  ChunkedInstances, LodCounter, LodState, ViewTracker, cameraFrustum, effectiveDistance, lodSettings, LOD_TIERS, sphereVisible, splitGridMesh,
  screenHeightPx, pixelMetric,
} from './lod.js';
import { CharacterSystem, sharedCharacterRoots, cavalryGait, footGait } from './characters.js';
import { Effects, HealthBars, GroundMarks, sharedPuffTexture, sharedTongueTexture } from './effects.js';
import { OrderMarkers } from './orderMarker.js';
import { iceHole, SUNK } from './iceHole.js';
import { CameraRig, nearFactor, buildingTop } from './CameraRig.js';
import { BUILDINGS } from '../sim/data/buildings.js';
import { UNIT, TICKS_PER_SECOND } from '../sim/fixed.js';
import { WATER, CLIFF, OCCUPIED, RESERVED, BRIDGE } from '../sim/map.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

import {
  buildingModel, scaffold, serfModel, mat, PROF_COLORS, campfireModel,
  unitModel, heroModel, gadgetModel, horseModel, constructionStage, ruinModel, RUIN_ASSETS, CAMPFIRE_ASSET, hasConstructionStages, bridgeModel,
} from './models.js';
import { UNITS, HEROES, HERO_IDS } from '../sim/data/units.js';
import { figureRole } from './variants.js';
import { LevelModels } from './levelModels.js';
import { cloneMaterial, sharedModelMaterials } from './models.js';
import { setPeek } from './peek.js';
import { CART_ASSETS, CART_LOD_SCALE, cartModel } from './cart.js';
import { playerHex } from './playerColors.js';
import { WorkPlaces, placeSpot } from './workSpots.js';
import { rubble } from './cliff.js';
import { BOULDERS, PEAKS, PEBBLES, BOULDER_SLOPE, peakSeat, rockSeat } from './rockModels.js';
import { sharedAssetRoots, assetState, hasAsset, ownAsset, loadNatureModels } from './assets.js';
import { pickTreeVariant, neighborCount, forestType, treeHash, treeTint, applySeason, WINTER_NATURE_MODELS, MODEL_STUMP_SCALE, TREE_LOD_HEIGHT, PUZZLE_TREE_SCALE } from './treeModels.js';
import { sharedMarkerMaterials } from './nature.js';
import { sharedTerrainTextures, terrainTextures } from './textures.js';
import { Sward, SWARD, swardGeometry, swardMaterial, tallField } from './sward.js';
import { blow, windUniforms } from './wind.js';
import { sharedNatureTextures } from './naturetex.js';
import { HintMarker, NpcMarks } from './hints.js';
import { FogOfWar, patchFog, patchFogTree } from './fog.js';
import { snowObject, snowUniforms, LAMPS, snowMaterials, setSnowMelt, settleSnow } from './snow.js';
import { TrackLayer } from './ground.js';
import { DoorWalks, doorstep, SPEED as DOOR_SPEED } from './doorWalk.js';
import { MineGround } from './mineGround.js';
import { ItemLayer, itemScale } from './items.js';
import { TileGrid, overviewDist } from './grid.js';
import { knownBuildings } from '../sim/systems/vision.js';
import { jitterOffset, jitterTarget, JITTER_FADE } from './jitter.js';
import { updateSeparation } from './separation.js';
import { COMBAT } from '../sim/data/combat.js';
import { wrapAngle } from './angle.js';
import { pickFigure, inDepth } from './pick.js';
import { findParts, moveParts } from './movingParts.js';
import { waveObject, waveUniforms } from './wave.js';
import { buildingEffects, emitEffects, modelEffects, runEffects } from './buildingEffects.js';
import { Finish, finishParts } from './finish.js';
import { DRIFT_KINDS, grassPatch, flowerDrift } from './meadow.js';
import { vnoise } from './noise.js';
import { WildlifeLayer } from './wildlifeLayer.js';
import { withImpostor, impostorsOff, impostorBake } from './impostor.js';

/** Player colour; figures without owner (conversation figures) in neutral brown. */
/**
 * Which reconciliation draws a mobile figure? Serfs, workers and conversation figures go through
 * syncUnit, everything else (captains, soldiers, heroes, traps, siege weapons) through syncFighter – never both,
 * otherwise a serf additionally gets a replacement siege weapon (gadgetModel) and flickering clips.
 * @param {string} kind @returns {'unit'|'fighter'}
 */
export const figureSync = (kind) => (kind === 'unit' || kind === 'worker' || kind === 'npc' ? 'unit' : 'fighter');
/** Rotation per viewing direction from scripts (0 = north/−z, 1 = east/+x, 2 = south/+z, 3 = west). */
/** No offset / intermediate value for jitter() (read immediately, never stored). */
const NO_JITTER = Object.freeze({ dx: 0, dz: 0 }), JITTER_TMP = { dx: 0, dz: 0 }, OFFSET_TMP = { dx: 0, dz: 0 };
/** Orrin's cart stands at an angle, its open back and one wheel towards the usual view (CameraRig: yaw 0.7) */
const CART_YAW = 1.15;
const FACE_YAW = [Math.PI, Math.PI / 2, 0, -Math.PI / 2];

const tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpS = new THREE.Vector3(), tmpP = new THREE.Vector3(), tmpN = new THREE.Vector3();
const tmpBox = new THREE.Box3();

/**
 * WebGL context without alpha: the alpha of the picture tells the finish who takes part in the shade of corners
 * (finish.js, fog.js) and must never let the page shine through. three.js itself always asks for a transparent canvas.
 * @param {HTMLCanvasElement} canvas @param {boolean} antialias
 * @returns {WebGL2RenderingContext|null} null: three.js tries itself and reports the error
 */
function opaqueContext(canvas, antialias) {
  return canvas.getContext?.('webgl2', { alpha: false, antialias, depth: true, stencil: false, powerPreference: 'high-performance' }) ?? null;
}

export class Renderer {
  /**
   * @param {HTMLCanvasElement} canvas @param {import('../sim/sim.js').Sim} sim
   * @param {{ player?: number, from?: Renderer }} [opts] player: from whose point of view it is drawn (fog of war);
   *   from: the renderer of the old world (stage restart, world switch) – its WebGL renderer, with all compiled
   *   shader programs, is taken over instead of creating a new one (see Renderer.dispose)
   */
  constructor(canvas, sim, opts = {}) {
    this.sim = sim;
    /** Point of view for the fog of war */
    this.viewer = opts.player ?? 0;
    /** Graphics level (pixel density, shadows, textures, decoration density, water) */
    const q = this.quality = getQuality();
    const parts = finishParts(q);
    // with a finish the soft edges belong to its own picture, the screen needs none
    this.renderer = opts.from?.renderer ?? new THREE.WebGLRenderer({ canvas, context: opaqueContext(canvas, q.antialias && !parts) ?? undefined });
    /** Finish of the picture (finish.js), null: drawn straight to the screen. Does not depend on the world. @type {Finish|null} */
    this.finish = opts.from ? opts.from.finish : parts && new Finish(this.renderer, parts, q.antialias);
    this.finish?.setMood('summer');
    /** The WebGL renderer was taken over from the previous world: programs and uploaded textures are still there */
    this.adopted = !!opts.from;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, q.maxPixelRatio));

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(40, 1, 0.3, 700);
    this.env = new Environment(this.renderer, this.scene, q);
    setClouds('summer', q);
    this.sun = this.env.sun;
    /** Snow on buildings (snow.js; shared by all renderers, read by tests) */
    this.snowUniforms = snowUniforms;
    /** Shared uniforms of nature (wind, snow) */
    this.natureUniforms = opts.from?.natureUniforms ?? { uTime: { value: 0 }, uSnow: { value: 0 } };
    /**
     * Tree and decoration models (geometries, materials) do not depend on the world: built once, handed on to the
     * renderer of the next world and rebuilt only when the graphics level changes (about 90 ms per build with models)
     * @type {{ trees?: { detail: boolean, variants: any[] }, scatter?: Record<string, any> }}
     */
    this.natureCache = opts.from?.natureCache ?? {};

    this.terrain = new Terrain(sim.map, sim.waterLevel, q);
    this.water = new Water(this.terrain, q);
    this.terrain.water = this.water.mesh; // compatibility for older accesses
    // Fog of war: data texture and shader addition for all world materials
    this.fog = new FogOfWar(sim, this.viewer);
    patchFog(this.terrain.mesh.material);
    patchFog(this.water.material);
    // Tracks (texture in the terrain shader) and items on tiles (coins, flowers)
    this.tracks = new TrackLayer(sim, this.viewer, this.terrain.uniforms);
    // tufts of grass give way on trodden paths
    (this.natureUniforms.tTrack ??= { value: null }).value = this.terrain.uniforms.tTrack.value;
    (this.natureUniforms.uTrackSize ??= { value: new THREE.Vector2() }).value.set(sim.map.width, sim.map.height);
    // height, light and colour of the ground for grass and flowers (meadow.js)
    const ground = this.terrain.groundTextures();
    for (const [k, v] of Object.entries({ tGround: ground.tGround, uGround: ground.size, uTrackOn: 1, uRain: 0 })) (this.natureUniforms[k] ??= { value: null }).value = v;
    this.items = new ItemLayer(this.scene, this.terrain, patchFogTree);
    // Draw terrain and water in tiles: areas outside the screen drop out
    this.terrain.mesh.renderOrder = DRAW_ORDER.ground; // the tiles take it over
    this.terrainChunks = splitGridMesh(this.terrain.mesh, 24);
    this.waterChunks = splitGridMesh(this.water.mesh, 48);
    this.scene.add(this.terrainChunks, this.waterChunks, this.water.far.mesh);
    this.scene.add(this.water.decor.build(sim.bridgeSites ?? []));
    patchFog(this.water.decor.material);
    patchFog(this.water.decor.ringMaterial);
    this.rig = new CameraRig(this.camera, { w: sim.map.width, h: sim.map.height });
    this.rig.groundAt = (x, z) => this.terrain.surfaceAt(x, z);
    this.rig.obstacleAt = (x, z) => this.buildingTopAt(x, z);

    // Holes of the mines in the ground
    this.mineGround = new MineGround(this);

    // Trees, decoration and markers are only created at the first frame (see buildWorld)
    this.piles = new Map();
    this.markers = [];
    /** @type {Map<number, {v:number, i:number, x:number, z:number, s:number}>} */
    this.treeIndex = new Map();
    this.scatter = [];
    /** @type {Map<number, THREE.Group>} */
    this.buildings = new Map();
    /** Building surfaces for which the ground is levelled */
    this.padIds = new Set();
    /** @type {Map<number, THREE.Group>} */
    this.units = new Map();
    /** Visible work places at buildings (workSpots.js); showWork = false draws nobody there (measurements) */
    this.workPlaces = new WorkPlaces();
    this.doorWalks = new DoorWalks();
    this.showWork = true;
    this.lastPos = new Map();
    this.selectionGroup = new THREE.Group();
    this.scene.add(this.selectionGroup);
    this.ghost = null;
    this.ghostKey = '';
    this.raycaster = new THREE.Raycaster();

    // LOD levels, visibility check, figures, effects
    this.lodTier = LOD_TIERS[q.tier] ?? LOD_TIERS.high;
    this.lodCounter = new LodCounter();
    this.frustum = new THREE.Frustum();
    this.view = new ViewTracker();
    /** @type {ChunkedInstances[]} */
    this.chunked = [];
    this.chars = new CharacterSystem(this.scene, q, { procedural: proceduralFigures() });
    if (opts.from?.chars) this.chars.adoptVariants(opts.from.chars);
    this.fx = new Effects(this.scene, q);
    this.bars = new HealthBars(this.scene);
    this.marks = new GroundMarks(this.scene);
    this.orderMarks = new OrderMarkers();
    /** Holes in the ice around figures that have broken through, by entity ID. @type {Map<number, THREE.Group>} */
    this.iceHoles = new Map();
    /** Deer, hares, birds … (decoration only, wildlife.js) */
    this.wildlife = new WildlifeLayer(this);
    /** Destroyed buildings as ruins (rendering only) */
    this.ruins = [];
    /** Construction values from the last frame (dust clouds on progress) */
    this.buildProgress = new Map();
    /** Developer-mode hooks (src/dev/DevTools.js): beforeRender/afterRender, otherwise null */
    this.devHook = null;

    const hq = sim.findBuilding(0, 'headquarters');
    if (hq) this.rig.lookAt(hq.x + hq.w / 2, hq.y + hq.h / 2 + 3);
    else {
      // Without castle (learning adventure): calm overview of the whole small map instead of following the
      // hero. North up, east right – like on a worksheet (nelia.turn_left() stays intuitive)
      const { width: w, height: h } = sim.map;
      this.rig.yaw = 0;
      this.rig.dist = overviewDist(w, h);
      this.rig.lookAt(w / 2, h / 2 + 1);
      this.rig.clamp?.();
    }
    // Same canvas size as before: no new buffers; projection and figure LOD as in setSize
    const vp = opts.from?.viewport;
    if (vp) this.applyViewport(vp.w, vp.h);
  }

  /**
   * Free GPU resources (game end, new game, loading). The canvas and with it the WebGL context
   * are reused for the next game; without disposal buffers, textures and programs of
   * every game would stay in the context. Jointly cached models are re-uploaded by three.js on demand.
   *
   * Stage restart and world switch pass the successor that took over the WebGL renderer (`new Renderer(…, { from })`):
   * the WebGL renderer, the shared models, materials and textures stay alive, only what belongs to this world
   * goes. Disposing a shared material would drop its compiled shader program and cost a recompile (about a second).
   * Call it only after the successor drew once (startup()), so that its materials already hold the programs.
   * @param {{ successor?: Renderer }} [opts]
   */
  dispose({ successor = null } = {}) {
    this.disposed = true;
    this.rain?.dispose(); // before the sweep below: it reads the fog texture, which may be the successor's by now
    this.rain = null;
    this.devHook = null;
    const seen = new Set();
    const free = (x) => { if (x && !seen.has(x)) { seen.add(x); x.dispose?.(); } };
    const props = this.renderer.properties;
    const freeMaterial = (m) => {
      // three.js r186 attaches a listener per renderer to its global DFG table (PBR materials)
      const lut = successor ? null : props.get(m)?.uniforms?.dfgLUT?.value;
      if (lut?.isTexture) free(lut);
      for (const v of Object.values(m)) if (v?.isTexture) free(v);
      if (m.uniforms) for (const u of Object.values(m.uniforms)) if (u?.value?.isTexture) free(u.value);
      free(m);
    };
    const freeTree = (root) => root?.traverse?.((o) => {
      free(o.geometry);
      for (const m of Array.isArray(o.material) ? o.material : o.material ? [o.material] : []) freeMaterial(m);
      if (o.isInstancedMesh) free(o);
    });
    if (successor) {
      // Keep what other worlds use as well: shared models/materials/textures and everything the successor holds
      const keep = new Set([...sharedModelMaterials(), ...snowMaterials, ...sharedMarkerMaterials(), ...sharedTerrainTextures(), ...sharedNatureTextures(), sharedPuffTexture(), sharedTongueTexture(), this.arrowMat, this.ballGeo, this.arrowGeo, this.boomGeo]);
      collectHeld([...sharedAssetRoots(), ...sharedCharacterRoots(), successor.scene], keep);
      for (const x of keep) seen.add(x);
      freeTree(this.scene);
      this.env?.dispose?.();
      this.fog?.dispose();
      this.tracks?.dispose();
      this.items?.dispose();
      this.wildlife?.dispose();
      this.grid?.dispose();
      this.terrain?.dispose?.();
      this.lawn?.dispose();
      this.water?.dispose?.();
      this.scene.environment = null;
      return;
    }
    freeTree(this.scene);
    // Also module-wide cached resources: three.js attaches a 'dispose' listener of this renderer to every used geometry,
    // material and texture. If they stay, the
    // cache holds on to the old renderer including context, canvas, UI and simulation.
    for (const root of [...sharedAssetRoots(), ...sharedCharacterRoots(), this.ghost]) freeTree(root);
    for (const m of [...sharedModelMaterials(), ...snowMaterials, ...sharedMarkerMaterials(), this.arrowMat].filter(Boolean)) freeMaterial(m);
    for (const x of [...sharedTerrainTextures(), ...sharedNatureTextures(), sharedPuffTexture(), sharedTongueTexture(), this.ballGeo, this.arrowGeo, this.boomGeo]) free(x);
    this.env?.dispose?.();
    this.fog?.dispose();
    this.tracks?.dispose();
    this.items?.dispose();
    this.wildlife?.dispose();
    this.grid?.dispose();
    this.terrain?.dispose?.();
    this.lawn?.dispose();
    this.water?.dispose?.();
    this.scene.environment = null;
    this.finish?.dispose();
    this.renderer.renderLists.dispose();
    this.renderer.dispose();
    // No forceContextLoss(): when loading from within the game the same canvas (and with it the same
    // context) stays in use for the next renderer. Without references the browser collects old contexts.
  }

  /**
   * Compile and bind all shader programs (incl. shadow pass) at the first frame, with all
   * objects visible. Deliberately not in the constructor so that the game start is not blocked.
   */
  warmUp() {
    try {
      this.rig.update(0);
      this.env.follow(this.rig.target, this.rig.dist, nearFactor(this.rig.dist), this.rig.yaw);
      const r = this.renderer;
      const size = r.getSize(new THREE.Vector2());
      // Taken-over WebGL renderer (stage restart): a small viewport instead of a smaller drawing buffer – resizing
      // the buffers twice is by far the most expensive part (about 1.4 s of 1.7 s measured under SwiftShader)
      const port = this.adopted ? r.getViewport(new THREE.Vector4()) : null;
      if (port) { r.setViewport(0, 0, 32, 32); r.setScissor(0, 0, 32, 32); r.setScissorTest(true); }
      else r.setSize(32, 32, false);
      const cull = [], hidden = [];
      this.chars.prewarm(true);
      for (const lv of this.buildingLods?.values() ?? []) for (const m of lv) if (!m.visible) { hidden.push(m); m.visible = true; }
      for (const c of this.chunked) for (const m of c.meshes) if (!m.visible) { hidden.push(m); m.visible = true; }
      for (const m of [this.fx.smoke.mesh, this.fx.fire.mesh, this.fx.flames.mesh, this.bars.mesh, this.marks.mesh]) if (!m.visible) { hidden.push(m); m.visible = true; }
      // Models that only appear in the middle of the game (campfire, construction site, scaffolding, ruin): draw once along,
      // so that their shaders are compiled now and do not later stop the running game for seconds
      // (measured on a crowd: new shader "campfire" in the middle of the game, see docs/PERFORMANCE.md)
      // (not for a taken-over WebGL renderer: its programs of these models exist already)
      const extras = new THREE.Group();
      if (!this.adopted) for (const make of [() => campfireModel(), () => scaffold(3, 3), () => constructionStage(0, 2.6, 2.6), () => constructionStage(1, 2.6, 2.6), () => constructionStage(2, 2.6, 2.6), () => ruinModel(3, 3, 'residence')]) {
        try { const g = make(); if (g) { snowObject(g); patchFogTree(g); extras.add(g); } } catch { /* model missing: then later */ }
      }
      extras.position.copy(this.rig.target ?? new THREE.Vector3());
      this.scene.add(extras);
      this.scene.traverse((o) => { if (o.frustumCulled) { cull.push(o); o.frustumCulled = false; } });
      // a taken-over renderer has the programs of the finish already; those of the scene are the same with and without it
      if (this.finish) { this.finish.looked = -Infinity; this.finish.look(this.scene); }
      if (this.finish && !this.adopted) this.finish.render(this.scene, this.camera); else r.render(this.scene, this.camera);
      this.scene.remove(extras);
      // Only the buffers: the materials keep their compiled programs for the models that appear later in the game
      extras.traverse((o) => o.geometry?.dispose());
      for (const o of cull) o.frustumCulled = true;
      for (const o of hidden) o.visible = false;
      this.chars.prewarm(false);
      if (port) { r.setScissorTest(false); r.setViewport(port); }
      else r.setSize(Math.max(1, size.x), Math.max(1, size.y), false);
    } catch { /* without GL context */ }
  }

  /**
   * Take over the graphics level in the running game: pixel density, shadows (on/off, map size), decoration density,
   * LOD thresholds (trees, decoration, buildings, figures). Anti-aliasing (WebGL context), texture size,
   * terrain/water/tree detail and figure models need a restart.
   * @param {import('./quality.js').QualitySettings} [q]
   * @returns {string[]} parts that only take effect at the next game start
   */
  applyQuality(q = getQuality()) {
    const old = this.quality;
    this.quality = q;
    this.lodTier = LOD_TIERS[q.tier] ?? LOD_TIERS.high;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, q.maxPixelRatio));
    this.chars.pixelRatio = this.renderer.getPixelRatio();
    if (this.viewport) this.renderer.setSize(this.viewport.w, this.viewport.h, false);
    if (this.env.setQuality(q)) {
      // shadows on/off: recompile the shaders of all materials
      this.scene.traverse((o) => {
        for (const m of Array.isArray(o.material) ? o.material : o.material ? [o.material] : []) m.needsUpdate = true;
      });
    }
    this.chars.setQuality(q);
    setClouds(this.weather ?? 'summer', q);
    const parts = finishParts(q);
    if (JSON.stringify(parts) !== JSON.stringify(this.finish?.parts ?? null)) {
      this.finish?.dispose();
      this.finish = parts && new Finish(this.renderer, parts, q.antialias);
      this.finish?.setMood(this.weather ?? 'summer');
    }
    if (old.scatter !== q.scatter && this.scatter.length) this.rebuildScatter();
    // choose LOD levels and chunks anew at the next frame
    this.view.pos.set(Infinity, 0, 0);
    const later = [];
    for (const k of ['antialias', 'textureSize', 'terrainDetail', 'margin', 'treeDetail', 'waterDetail', 'terrainBump', 'anisotropy', 'characterModels']) {
      if (old[k] !== q[k]) later.push(k);
    }
    this.pendingQuality = later.length ? later : null;
    return later;
  }

  /** Build decoration with new density (same arrangement, fade-outs under buildings stay). */
  rebuildScatter() {
    const old = new Set(this.scatter);
    // Decoration geometries and materials are created anew per build (scatterKinds) and are disposed with it
    for (const ci of this.scatter) for (const m of ci.meshes) { m.parent?.remove(m); m.geometry.dispose(); m.material.dispose(); m.dispose?.(); }
    this.natureCache.scatter = this.natureCache.sward = null;
    this.chunked = this.chunked.filter((c) => !old.has(c));
    this.buildScatter();
    for (const id of this.padIds) {
      const e = this.sim.entities.get(id);
      if (e) this.hideScatter(e.x, e.y, e.w, e.h);
    }
    for (const l of this.landmarks ?? []) if (l.lodScale) this.clearCart(l.foot);
    const snow = this.weather === 'winter';
    for (const m of this.scatter) m.visible = snow ? m.userData.winter : true;
    this.setNatureSeason(snow);
  }

  /**
   * Show trees and bushes from own models in summer or winter version (broadleaf bare, conifers and bush
   * snowy). The instance matrices stay, only geometry and material per LOD level change – no
   * recomputation per frame. If the winter models are missing, they are reloaded once; until then (or entirely without)
   * the summer version shows snow from the shader.
   * @param {boolean} winter
   */
  setNatureSeason(winter) {
    const { missing, materials } = applySeason([...(this.treeGroups ?? []), ...(this.scatter ?? [])], winter);
    for (const m of materials) patchFog(m);
    if (missing && !this.winterModelsRequested) {
      this.winterModelsRequested = true;
      loadNatureModels(WINTER_NATURE_MODELS).then((n) => {
        if (n && !this.disposed && this.weather === 'winter') this.setNatureSeason(true);
      });
    }
  }

  setSize(w, h) {
    // Same size again (ResizeObserver, layout passes of the code panel): no new buffers, no projection update
    if (this.viewport && this.viewport.w === w && this.viewport.h === h) return;
    this.renderer.setSize(w, h, false);
    this.applyViewport(w, h);
  }

  /** Projection and figure LOD for a canvas size (the drawing buffer itself is set by setSize). */
  applyViewport(w, h) {
    this.camera.aspect = w / h;
    this.camera.fov = w < h ? 55 : 40;
    this.camera.updateProjectionMatrix();
    this.viewport = { w, h };
    // LOD levels of the figures by screen height in rendered pixels (CSS pixels × pixel ratio): on a phone or a
    // scaled display the game model would otherwise be shown up to twice as large as intended
    this.chars.viewH = h;
    this.chars.pixelRatio = this.renderer.getPixelRatio();
  }

  // ---------- Static objects ----------

  /**
   * Build trees, decoration and markers. Runs at the first frame instead of in the constructor: the game loop
   * thus starts without a long block before it (otherwise game time only slowly catches up).
   */
  buildWorld() {
    this.mineGround.sync();
    this.buildTrees();
    this.buildScatter();
    this.buildMarkers();
    if (this.weather && this.weather !== 'summer') this.applyWeather(this.weather);
  }

  /** Height above the water level in world units. */
  altitude(x, z) { return this.terrain.heightAt(x, z) - this.terrain.waterLevelY; }

  /**
   * Trees as InstancedMesh per variant: broadleaf trees and birches in the valley, conifers at altitude.
   * In addition non-fellable ornamental trees outside the map and on mountain slopes.
   */
  buildTrees() {
    const q = this.quality;
    const trees = [...this.sim.entities.values()].filter((e) => e.kind === 'tree');
    const cache = this.natureCache;
    if (cache.trees?.detail !== q.treeDetail) cache.trees = { detail: q.treeDetail, variants: treeLodVariants(q.treeDetail, this.natureUniforms) };
    // farthest level of the model trees as impostor: photographed once per kind (no download); a reduced
    // crown of ~250 triangles looked like crumpled paper
    cache.trees.imp ??= cache.trees.variants.map((v) => (v.model && v.levels.length > 1 && !impostorsOff()
      ? withImpostor(this.renderer, v, impostorBake(q)) : v));
    const variants = cache.trees.imp;
    const byKind = { leafy: [], birch: [], conifer: [] };
    variants.forEach((v, i) => byKind[v.kind].push(i));
    const byModel = {};
    variants.forEach((v, i) => { if (v.model && byModel[v.model] === undefined) byModel[v.model] = i; });
    // kind by position, height, density and hash (rendering; the simulation only knows the tile): stands of the same kind,
    // pines only in dense forest, single trees mostly oaks
    const W = this.sim.map.width;
    const occupied = new Set(trees.map((t) => t.y * W + t.x));
    const forest = forestType(this.sim);
    const pickVariant = (x, z, h) => pickTreeVariant({ x, z, h, forest, alt: this.altitude(x, z), neighbors: neighborCount(occupied, Math.floor(x), Math.floor(z), W) }, byKind, byModel);
    /** @type {{x:number,z:number,v:number,s:number,rot:number,h:number,id:number}[]} */
    const items = [];
    for (const t of trees) {
      const h = treeHash(t.id, t.x, t.y);
      const x = t.x + 0.5 + ((h >>> 4) % 36 - 18) / 100, z = t.y + 0.5 + ((h >>> 12) % 36 - 18) / 100;
      items.push({ x, z, v: pickVariant(x, z, h), s: (0.78 + (h % 45) / 100) * (this.puzzleMap ? PUZZLE_TREE_SCALE : 1), rot: (h % 628) / 100, h, id: t.id });
    }
    // ornamental trees: map edge (outside) and walkable slopes without game value stay empty; cliff ledges get conifers
    const deco = this.decorTreeSpots();
    for (const d of deco) items.push({ ...d, v: pickVariant(d.x, d.z, d.h), id: 0 });

    // per variant a chunk grid with LOD levels (near: full geometry, far: few faces)
    const groups = variants.map((v, k) => new ChunkedInstances({
      name: `trees-${k}`, chunkSize: 8, colors: true, kind: 'tree',
      // LOD level by screen height: height of the variant at medium instance size
      // Model trees are about twice as tall as the earlier ones: calculate with half the height so that the levels switch at
      // the same distances (otherwise they would stay in the full model far out, ~2000 triangles per tree)
      height: (v.geometry.boundingBox ?? (v.geometry.computeBoundingBox(), v.geometry.boundingBox)).max.y * v.scale * (v.model ? TREE_LOD_HEIGHT[q.tier] ?? 0.5 : 1),
      // farthest level without shadow casting: saves the expensive shadow pass for the horizon
      levels: v.levels.map((g, i) => ({ geometry: g, material: v.materials?.[i] ?? v.material, castShadow: i < v.levels.length - 1 || v.levels.length === 1, receiveShadow: i === 0 })),
    }));
    /** @type {Map<number, {v:number, h:any, x:number, z:number, s:number}>} */
    this.treeIndex = new Map();
    /** Ornamental trees (not fellable) for the clear-view test of the camera */
    this.decoTrees = [];
    this.treeVariants = variants;
    const c = new THREE.Color();
    const up = new THREE.Vector3(0, 1, 0);
    for (const it of items) {
      const v = variants[it.v];
      const s = it.s * v.scale;
      tmpP.set(it.x, this.terrain.heightAt(it.x, it.z) - 0.04, it.z);
      tmpQ.setFromAxisAngle(up, it.rot);
      tmpS.set(s, s * (0.9 + ((it.h >>> 20) % 25) / 100), s);
      tmpM.compose(tmpP, tmpQ, tmpS);
      // colour variation per tree (autumn dabs on broadleaf trees)
      c.setRGB(...treeTint(v.kind, it.h, v.model));
      const handle = groups[it.v].add(it.x, it.z, tmpM, c);
      if (it.id) this.treeIndex.set(it.id, { v: it.v, h: handle, x: it.x, z: it.z, s });
      else this.decoTrees.push({ v: it.v, x: it.x, z: it.z, s });
    }
    for (const g of groups) { g.finalize(this.scene); this.chunked.push(g); for (const m of g.meshes) patchFog(m.material); }
    // season: remember summer version, winter version (lazy) for swapping on weather change
    groups.forEach((g, k) => { g.userData.summer = variants[k]; g.userData.season = variants[k].winter; });
    this.treeGroups = groups;
    // tree stumps (felled trees)
    const st = stumpVariant(this.natureUniforms);
    this.stumps = new THREE.InstancedMesh(st.geometry, st.material, Math.max(1, trees.length));
    this.stumps.count = 0;
    this.stumps.castShadow = true; this.stumps.receiveShadow = true;
    this.stumps.frustumCulled = false;
    patchFog(st.material);
    this.scene.add(this.stumps);
  }

  /**
   * Rebuild trees, resource piles and markers – when a script or the world editor has
   * added some (event natureChanged). Removal alone is handled by removeTree/nodeDepleted.
   */
  rebuildNature() {
    if (!this.treeGroups) return; // not built yet: buildWorld fetches everything at the first frame
    const old = new Set(this.treeGroups);
    for (const g of this.treeGroups) for (const m of g.meshes) { m.parent?.remove(m); m.dispose?.(); }
    this.chunked = this.chunked.filter((c) => !old.has(c));
    if (this.stumps) { this.scene.remove(this.stumps); this.stumps.dispose?.(); }
    for (const g of this.piles.values()) this.scene.remove(g);
    this.piles.clear();
    for (const m of this.markers) this.scene.remove(m.g);
    this.markers = [];
    this.buildTrees();
    this.buildMarkers();
    if (this.weather === 'winter') this.applyWeather('winter');
    this.view.pos.set(Infinity, 0, 0);
  }

  /** Spots for ornamental trees outside the map and on forestable cliff ledges. */
  decorTreeSpots() {
    const { map } = this.sim;
    const W = map.width, H = map.height, M = this.terrain.M;
    const out = [];
    const r = rng(this.sim.seed * 7 + 3);
    const dens = this.quality.tier === 'low' ? 0.5 : 1;
    for (let z = -M + 1; z < H + M - 1; z++) for (let x = -M + 1; x < W + M - 1; x++) {
      const inside = x >= 0 && z >= 0 && x < W && z < H;
      const h = (Math.imul(x + 1000, 73856093) ^ Math.imul(z + 1000, 19349663)) >>> 0;
      const n = (Math.sin(x * 0.21 + this.sim.seed) + Math.sin(z * 0.17 + x * 0.05) + 2) / 4; // forest patches
      if (!inside) {
        const d = Math.max(-x, -z, x - W + 1, z - H + 1);
        // small maps (learning adventure): more spacing so that the map edge and the path stay recognisable
        if (d < (Math.min(W, H) < 48 ? 7 : 2)) continue;
        if (this.altitude(x + 0.5, z + 0.5) < 0.4) continue;
        if (r() > (n > 0.45 ? 0.55 : 0.12) * dens) continue;
      } else {
        const f = map.flags[map.idx(x, z)];
        if (!(f & CLIFF) || f & WATER) continue;
        // only moderately steep cliffs at medium height
        const alt = this.altitude(x + 0.5, z + 0.5);
        if (alt > 7.2 || this.slopeAt(x + 0.5, z + 0.5) > 0.9) continue;
        if (r() > 0.22 * dens) continue;
      }
      out.push({ x: x + 0.2 + r() * 0.6, z: z + 0.2 + r() * 0.6, s: 0.7 + r() * 0.5, rot: r() * 6.28, h });
    }
    return out;
  }

  /** Slope of the terrain (height change per unit). */
  slopeAt(x, z) {
    const t = this.terrain;
    const dx = t.heightAt(x + 0.5, z) - t.heightAt(x - 0.5, z), dz = t.heightAt(x, z + 0.5) - t.heightAt(x, z - 0.5);
    return Math.hypot(dx, dz);
  }

  removeTree(id) {
    const t = this.treeIndex.get(id);
    if (!t) return;
    this.treeGroups[t.v].hide(t.h);
    this.view.pos.set(Infinity, 0, 0); // collect chunks anew
    this.treeIndex.delete(id);
    // leave stump standing
    if (this.stumps.count < this.stumps.instanceMatrix.count) {
      // Model trees are larger than the earlier procedural ones: let the stump grow along
      const s = (0.8 + t.s * 0.25) * (this.treeVariants[t.v]?.model ? MODEL_STUMP_SCALE : 1);
      tmpP.set(t.x, this.terrain.heightAt(t.x, t.z) - 0.02, t.z);
      tmpQ.setFromAxisAngle(new THREE.Vector3(0, 1, 0), (id % 628) / 100);
      tmpS.set(s, s, s);
      tmpM.compose(tmpP, tmpQ, tmpS);
      this.stumps.setMatrixAt(this.stumps.count++, tmpM);
      this.stumps.instanceMatrix.needsUpdate = true;
    }
  }

  /** Non-blocking decoration: grass, flowers, bushes, pebbles, reeds, rocks (density per graphics level). */
  buildScatter() {
    const { map } = this.sim;
    const W = map.width, H = map.height;
    const t = this.terrain;
    const kinds = this.natureCache.scatter ??= scatterKinds(this.natureUniforms);
    // bush model: farthest level as impostor like the trees
    if (kinds.bush?.model && kinds.bush.levels?.length > 1 && !kinds.bush.impostor && !impostorsOff()) {
      const b = withImpostor(this.renderer, { levels: kinds.bush.levels, material: kinds.bush.material, materials: kinds.bush.materials, winter: kinds.bush.season ?? null }, impostorBake(this.quality));
      kinds.bush = { ...kinds.bush, geometry: b.levels[0], levels: b.levels, materials: b.materials, season: b.winter, impostor: true };
    }
    const dens = this.quality.scatter;
    const r = rng(this.sim.seed * 13 + 1);
    /** @type {Record<string, {x:number,z:number,s:number,rot:number,tile:number}[]>} */
    const lists = Object.fromEntries(Object.keys(kinds).map((k) => [k, []]));
    const kk = BOULDERS.filter((k) => kinds[k]), mt = PEAKS.filter((k) => kinds[k]);
    /** peaks placed so far @type {{x:number,z:number}[]} */
    const peaks = [];
    const splat = (x, z) => {
      const gx = Math.round((x + t.M) * t.R), gz = Math.round((z + t.M) * t.R);
      const k = Math.max(0, Math.min(t.GH - 1, gz)) * t.GW + Math.max(0, Math.min(t.GW - 1, gx));
      return [t.splatA[k * 4], t.splatA[k * 4 + 1], t.splatA[k * 4 + 2], t.splatA[k * 4 + 3], t.splatB[k * 4]];
    };
    const near = (x, y, mask) => {
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        if (map.inBounds(x + dx, y + dy) && map.flags[map.idx(x + dx, y + dy)] & mask) return true;
      }
      return false;
    };
    const add = (kind, x, z, s, tile) => lists[kind]?.push({ x, z, s, rot: r() * 6.283, tile });
    // meadow plants choose their place by the patches in meadow.js; own random numbers, so that everything else stays put
    const r2 = rng(this.sim.seed * 17 + 5);
    const plant = (kind, x, z, s, tile) => lists[kind]?.push({ x, z, s, rot: r2() * 6.283, tile });
    const field = tallField(map, t);
    const r3 = rng(this.sim.seed * 19 + 7); // rubble on the rock, likewise
    const tuft = (x, z, s, tile, dry) => {
      if (dry) { const g = grassPatch(x, z); if (r2() < 0.22 + g * 0.8) { const rot = r2() * 6.283; if (g > 0.55) lists.grassWinter?.push({ x, z, s: s * (0.75 + g * 0.35), rot, tile }); } return; } // only a few patches look out of the snow
      // the lawn (sward.js) closes the ground: tufts only in the zones of tall grass, there in groups
      if (field.at(x, z) < 0.6 || r2() > 0.66) return;
      const n = dens < 0.5 ? 2 : 3;
      for (let i = 0; i < n; i++) plant('grassLush', x + (i && (r2() - 0.5) * 0.6), z + (i && (r2() - 0.5) * 0.6), Math.min(1.1, s * (i ? 0.75 : 1)), tile);
    };
    // islands of flowers of one kind, strong enough to be seen from game height
    const island = (x, y, k) => {
      const mid = flowerDrift(x + 0.5, y + 0.5);
      if (mid.amount < 0.2) return;
      for (let i = Math.round((dens < 0.5 ? 0.6 : 1.4 + 2.6 * dens) * mid.amount); i > 0; i--) {
        const px = x + r2(), pz = y + r2(), [, dirt, sand, rock, snow] = splat(px, pz), d = flowerDrift(px, pz);
        if (d.amount < r2() * 0.9 + 0.1 || dirt > 0.4 || sand > 0.3 || rock > 0.3 || snow > 0.3) continue;
        // two or three colours together: the own one, one neighbour, some white
        const pick = r2(), own = DRIFT_KINDS.indexOf(d.kind), kind = pick < 0.74 || d.kind === 'clover' ? d.kind : pick < 0.88 ? DRIFT_KINDS[(own + 1) % 4] : 'flowerW';
        // white stands out most: in small groups with grass between them
        if (d.kind === 'flowerW' && vnoise(px * 0.9, pz * 0.9, 75) < 0.35 + 0.3 * r2()) continue;
        if (kind === 'clover' && i % 2) continue; // a wide cushion, half as many close the place
        if (kinds[kind]) plant(kind, px, pz, 0.9 + r2() * 0.4, k); // ("low" has fewer kinds: there the painted ones stay close by)
      }
    };
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const k = map.idx(x, y), f = map.flags[k];
      if (f & WATER) {
        // reeds in shallow water at the shore
        if (near(x, y, 0xff) && this.altitude(x + 0.5, y + 0.5) > -0.45 && r() < 0.35 * dens) {
          let shore = false;
          for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (map.inBounds(x + dx, y + dy) && !(map.flags[map.idx(x + dx, y + dy)] & WATER)) shore = true;
          if (shore) {
            const px = x + r(), pz = y + r(), s = 0.8 + r() * 0.6;
            if (this.water.shoreAt(px, pz) > 0.05) add('reeds', px, pz, s, k); // feet in the water, not on the dry sand
          }
        }
        continue;
      }
      if (f & CLIFF) {
        if (this.quality.tier !== 'low') for (const it of rubble(t.cliff, x, y, dens, r3)) {
          const kind = it.kind === 'block' ? kk[(it.pick * kk.length) | 0] ?? 'rock' : it.kind === 'grass' ? 'grassLush' : it.kind;
          lists[kind]?.push({ x: it.x, z: it.z, s: it.s, rot: it.rot, tile: k });
        }
        // boulders at cliffs and peaks: they lie where the rock is flat and at the foot of the walls. That the tile is
        // blocked shows in the rock ground itself (terrain.js), not in the boulders
        const steep = this.slopeAt(x + 0.5, y + 0.5);
        // rock peaks scattered on high ridges
        const mh = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663)) >>> 0;
        if (mt.length && this.altitude(x + 0.5, y + 0.5) > 6.5 && mh % 47 === 0) {
          const name = mt[(r() * mt.length) | 0], s = 1.2 + r() * 0.9, turn = r() < 0.5 ? 0 : Math.PI, spot = this.peakSpot(x + 0.5, y + 0.5, s, peaks);
          if (spot) { peaks.push(spot); lists[name].push({ ...spot, rot: spot.rot + turn, tile: (spot.z | 0) * W + (spot.x | 0) }); }
          continue;
        }
        const chance = (steep > 0.7 ? 0.42 : 0.14) * Math.max(dens < 0.5 ? 0.36 : 0.5, dens);
        if (r() < chance) {
          const kind = kk.length && r() < 0.6 ? kk[(r() * kk.length) | 0] : r() < 0.5 ? 'rock' : 'rockB';
          const px = x + r(), pz = y + r(), s = kk.includes(kind) ? 0.7 + r() * 0.75 : 0.8 + r() * 0.9, turn = r() * 6.283;
          // (none on the snow domes either: there only the peaks look out)
          if (this.altitude(px, pz) < 6.5 && this.fallAround(px, pz, 0.5 * s) < BOULDER_SLOPE * 0.5 * s) lists[kind].push({ x: px, z: pz, s, rot: turn, tile: k });
        }
        continue;
      }
      const occupied = (f & (OCCUPIED | RESERVED)) !== 0;
      if (!occupied) island(x, y, k);
      const n = Math.round((4 + r() * 3) * dens);
      for (let i = 0; i < n; i++) {
        const px = x + r(), pz = y + r();
        const [meadow, dirt, sand, rock, snow] = splat(px, pz);
        if (snow > 0.5) continue;
        if (occupied && r() < 0.85) continue; // under trees and on spots only a little
        const roll = r();
        if (sand > 0.5) { if (roll < 0.25) add('pebbles', px, pz, 0.6 + r() * 0.6, k); else if (roll < 0.4) add('grassDry', px, pz, 0.8 + r() * 0.4, k); continue; }
        if (rock > 0.45) { if (roll < 0.2) add(r() < 0.5 ? 'rock' : 'pebbles', px, pz, 0.4 + r() * 0.5, k); else if (roll < 0.5) add('grassDry', px, pz, 0.8, k); continue; }
        if (dirt > 0.55) { if (roll < 0.24) add('pebbles', px, pz, 0.5 + r() * 0.5, k); else if (roll < 0.5) add('grassDry', px, pz, 0.8 + r() * 0.4, k); continue; }
        if (roll < 0.62) { const dry = r() < 0.2, s = 0.75 + r() * 0.7; r(); tuft(px, pz, s, k, dry); }
        else if (meadow > 0.4 && roll < 0.82) { r(); const s = 0.8 + r() * 0.5; r(); tuft(px, pz, s, k, false); }
        // bush model (larger, one type): only half of the spots ('bushB' does not exist then)
        else if (roll < 0.86 && near(x, y, OCCUPIED) && !occupied && !this.puzzleMap) add(r() < 0.5 ? 'bush' : 'bushB', px, pz, 0.7 + r() * 0.6, k);
        else if (roll < 0.868) { add('pebbles', px, pz, 0.5 + r() * 0.4, k); lists.pebbles.at(-1).lawn = true; }
        else if (roll < 0.88) { add('rock', px, pz, 0.35 + r() * 0.3, k); lists.rock.at(-1).lawn = true; }
      }
    }
    // every second one is enough: the meadow must stay calm (dropped here so that the seeded order above stays as it is)
    // stones belong on bare ground, in the lawn they stand out: few there
    lists.pebbles = lists.pebbles.filter((p, i) => i % (p.lawn ? 7 : 2) === 0);
    lists.rock = lists.rock.filter((p, i) => !p.lawn || i % 3 === 0);
    /** Per tile the instances (for fading out under buildings) */
    this.scatterByTile = new Map();
    this.scatter = [];
    this.buildSward(field, lists.grassLush);
    /** Large boulders and rock peaks for the clear-view test of the camera: { x, z, r, y0, y1 } */
    this.boulders = [];
    const up = new THREE.Vector3(0, 1, 0), tilt = new THREE.Quaternion();
    for (const [name, list] of Object.entries(lists)) {
      if (!list.length) continue;
      const kind = kinds[name];
      const peak = mt.includes(name), boulder = peak || kk.includes(name), stone = boulder || name.startsWith('rock') || name === PEBBLES;
      const big = boulder || name.startsWith('rock') || name.startsWith('bush'), seat = stone ? rockSeat(name) : null;
      // small decoration (grass, flowers, pebbles) in tight chunks that drop out entirely in the distance
      const level = { geometry: kind.geometry, material: kind.material, castShadow: big, receiveShadow: true };
      const ci = new ChunkedInstances({
        name: 'scatter-' + name, chunkSize: kind.small ? 6 : 12, kind: kind.small ? 'scatterSmall' : kind.levels ? 'bush' : big && kind.far ? 'rock' : 'scatterLarge',
        // bush model: own LOD levels (far without shadows); rocks: coarser and without shadow casting in
        // the distance; procedural ones only without shadows (second level, same geometry)
        levels: kind.levels ? kind.levels.map((g, i) => ({ geometry: g, material: kind.materials?.[i] ?? kind.material, castShadow: i === 0, receiveShadow: true }))
          : big ? [level, { ...level, geometry: kind.far ?? kind.geometry, castShadow: false }] : kind.far ? [level, { ...level, geometry: kind.far }] : [level],
      });
      for (const it of list) {
        // let rocks sink in a little
        const n = seat && this.groundNormal(it.x, it.z, 0.4 * it.s, seat.lean); // the steeper, the deeper
        let y = t.surfaceAt(it.x, it.z) - (seat ? (seat.sink + (name === PEBBLES ? 0 : 0.9 * (1 - n.y))) * it.s : big ? 0.06 * it.s : 0.01);
        if (peak) y = it.y;
        tmpP.set(it.x, y, it.z);
        tmpQ.setFromAxisAngle(up, it.rot);
        // stones lie along the slope, so that they neither float downhill nor stand on an edge
        if (seat) tmpQ.premultiply(tilt.setFromUnitVectors(up, n));
        tmpS.set(it.s, it.s, it.s);
        tmpM.compose(tmpP, tmpQ, tmpS);
        const h = ci.add(it.x, it.z, tmpM);
        if (boulder) {
          const bb = kind.geometry.boundingBox ?? (kind.geometry.computeBoundingBox(), kind.geometry.boundingBox);
          const r = 0.4 * Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z) * it.s;
          this.boulders.push({ x: it.x, z: it.z, r, y0: y + bb.min.y * tmpS.y, y1: y + bb.max.y * tmpS.y, tile: it.tile });
        }
        if (!this.scatterByTile.has(it.tile)) this.scatterByTile.set(it.tile, []);
        this.scatterByTile.get(it.tile).push([ci, h]);
      }
      ci.finalize(this.scene);
      for (const m of ci.meshes) patchFog(m.material);
      ci.userData.winter = kind.winter;
      ci.userData.only = kind.only;
      if (kind.season) { ci.userData.summer = { levels: kind.levels, material: kind.material, materials: kind.materials }; ci.userData.season = kind.season; }
      this.chunked.push(ci);
      this.scatter.push(ci);
    }
  }

  /**
   * The lawn (sward.js): zones of short and tall grass in ground and plants, blades around the camera. Geometry and materials live with the
   * scatter kinds. @param {ReturnType<typeof tallField>} field @param {{x:number,z:number,s:number}[]} tufts throw a shade into it
   */
  buildSward(field, tufts) {
    const q = this.quality, { natureUniforms: shared, natureCache: cache, terrain, sim } = this, set = SWARD[q.tier];
    const { macro, grass } = terrainTextures(q.textureSize, q.anisotropy);
    if (cache.sward?.tier !== q.tier) {
      cache.sward = { tier: q.tier, geometry: set.reach ? swardGeometry(set) : null, material: set.reach ? swardMaterial(shared, macro) : null };
      patchFog(cache.sward.material);
    }
    this.lawn?.dispose();
    const lawn = this.lawn = new Sward({ renderer: this.renderer, map: sim.map, terrain, shared, tier: q.tier, ...cache.sward, macro, grass, field, tufts, rects: () => terrain.pads.values() });
    terrain.uniforms.tLawn.value = lawn.tex; terrain.uniforms.tBloom.value = lawn.bloomTex;
    terrain.uniforms.uZones.value = 1;
    lawn.finalize(this.scene);
    this.chunked.push(lawn);
    this.scatter.push(lawn);
  }

  /** How far the ground falls away around a point (two circles). */
  fallAround(x, z, radius) {
    const t = this.terrain;
    let low = Infinity;
    for (let i = 0; i < 24; i++) {
      const a = (i / 12) * Math.PI * 2, d = i < 12 ? radius : radius * 0.6;
      low = Math.min(low, t.surfaceAt(x + Math.cos(a) * d, z + Math.sin(a) * d));
    }
    return t.surfaceAt(x, z) - low;
  }

  /**
   * Place for a peak near a point: on the crest of the ridge, its long side along it, never on a flank (there the foot
   * would show); smaller where the crest is narrow, none where it is too narrow.
   * @param {number} x @param {number} z @param {number} s size @param {{x:number,z:number}[]} others peaks already placed
   * @returns {{x:number,z:number,y:number,s:number,rot:number}|null}
   */
  peakSpot(x, z, s, others) {
    const { width, height } = this.sim.map, t = this.terrain;
    let best = null, score = -Infinity;
    for (let dz = -5; dz <= 5; dz += 0.5) for (let dx = -5; dx <= 5; dx += 0.5) {
      const px = x + dx, pz = z + dz;
      if (px < 1 || pz < 1 || px > width - 1 || pz > height - 1) continue;
      const alt = this.altitude(px, pz);
      if (alt < 5.5 || !(this.sim.map.flags[(pz | 0) * width + (px | 0)] & CLIFF) || others.some((o) => Math.hypot(o.x - px, o.z - pz) < 4)) continue;
      for (const size of [s, s * 0.8, s * 0.65, s * 0.5]) for (let i = 0; i < 6; i++) {
        const rot = (i * Math.PI) / 6, seat = peakSeat((u, v) => t.surfaceAt(px + u, pz + v), size, rot);
        const v = seat ? alt * 0.25 - seat.lean * 3 + size - Math.hypot(dx, dz) * 0.1 : -Infinity;
        if (v > score) { score = v; best = { x: px, z: pz, y: seat.y, s: size, rot }; }
      }
    }
    return best;
  }

  /** Direction a stone stands in: straight up (lean 0) to the normal of the ground, measured over ±d tiles (lean 1). */
  groundNormal(x, z, d, lean) {
    const t = this.terrain, k = lean / (2 * d);
    return tmpN.set((t.surfaceAt(x - d, z) - t.surfaceAt(x + d, z)) * k, 1, (t.surfaceAt(x, z - d) - t.surfaceAt(x, z + d)) * k).normalize();
  }

  /** Hide decoration under a surface (new buildings). */
  hideScatter(x, y, w, h) {
    const { map } = this.sim;
    for (let j = y - 1; j <= y + h; j++) for (let i = x - 1; i <= x + w; i++) {
      if (!map.inBounds(i, j)) continue;
      const list = this.scatterByTile.get(map.idx(i, j));
      if (!list) continue;
      for (const [ci, handle] of list) ci.hide(handle);
      this.scatterByTile.delete(map.idx(i, j));
    }
    this.view.pos.set(Infinity, 0, 0);
  }

  /** Create resource piles. */
  addPileMarker(e) {
    const g = new THREE.Group();
    const d = depositModel(e.res, e.id);
    d.rotation.y = (e.id * 1.7) % 6.28;
    // the heap follows the slope, otherwise its rim would stand out downhill
    g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), this.groundNormal(e.x + 0.5, e.y + 0.5, 0.6, 0.9));
    g.add(d);
    g.position.set(e.x + 0.5, this.terrain.heightAt(e.x + 0.5, e.y + 0.5) - 0.03, e.y + 0.5);
    patchFogTree(g);
    this.scene.add(g);
    this.piles.set(e.id, g);
    return g;
  }

  buildMarkers() {
    for (const e of this.sim.entities.values()) if (e.kind === 'pile') this.addPileMarker(e);
    // bridge sites (posts at both banks, weak board over the water)
    for (const s of this.sim.bridgeSites ?? []) {
      const g = bridgeSiteMarker(s, this.bridgeDeckY(s));
      patchFogTree(g);
      this.scene.add(g);
      this.markers.push({ g, x: s.x, y: s.y, cx: s.x + s.w / 2, cz: s.y + s.h / 2, free: true, bridge: true });
    }
    for (const s of this.sim.shafts) {
      const g = shaftMarker(s.res);
      g.position.set(s.x + 1.5, this.terrain.rectHeight(s.x, s.y, 3, 3) - 0.1, s.y + 1.5);
      g.rotation.y = ((s.x * 7 + s.y * 3) % 4) * (Math.PI / 2);
      patchFogTree(g);
      this.scene.add(g);
      this.markers.push({ g, x: s.x, y: s.y, cx: s.x + 1.5, cz: s.y + 1.5, free: true });
    }
    for (const s of this.sim.spots) {
      const g = this.spotModel(s);
      this.scene.add(g);
      this.markers.push({ g, x: s.x, y: s.y, cx: s.x + s.w / 2, cz: s.y + s.h / 2, free: true, spot: s });
    }
  }

  /**
   * Settlement spot: the ruin of a village centre (only a village centre can be rebuilt there). Until the
   * model is reloaded, the staked-out area with pennant (userData.pending; frame() then swaps).
   */
  spotModel(s) {
    const ruin = ownAsset(RUIN_ASSETS.villageCenter) ? ruinModel(s.w, s.h, 'villageCenter') : null;
    const g = ruin ?? spotMarker(s.w, s.h);
    if (!ruin) g.userData.pending = true;
    g.position.set(s.x + s.w / 2, this.terrain.rectHeight(s.x, s.y, s.w, s.h) - (ruin ? 0 : 0.1), s.y + s.h / 2);
    if (ruin) snowObject(g);
    patchFogTree(g);
    return g;
  }

  /**
   * Adjust building surfaces (exactly flat edge corners) to the current buildings. No earth is painted around them:
   * bare ground comes only from the tracks of the simulation, so a building nobody visits stays in the grass.
   */
  syncGround() {
    const ids = this.buildings;
    let changed = ids.size !== this.padIds.size;
    if (!changed) for (const id of ids.keys()) if (!this.padIds.has(id)) { changed = true; break; }
    if (!changed) return;
    for (const id of this.padIds) if (!ids.has(id)) { const r = this.terrain.pads.get(id); if (r) this.reshapeGround(r, () => this.terrain.clearPad(id)); }
    for (const [id, g] of ids) {
      // rectangle from the rendering (also last seen buildings in the fog that no longer exist)
      const e = g.userData.rect;
      if (!e || g.userData.noPad) continue;
      if (!this.padIds.has(id)) { this.reshapeGround(e, () => this.terrain.setPad(id, e.x, e.y, e.w, e.h)); this.hideScatter(e.x, e.y, e.w, e.h); }
    }
    this.padIds = new Set(ids.keys());
  }

  /**
   * Rebuild terrain in a tile area and put everything standing on it (trees, decoration, stumps,
   * piles, markers) onto the new ground. Figures and buildings read the height every frame anyway.
   * @param {{x:number,y:number,w:number,h:number}} r @param {() => void} update changes the terrain
   */
  reshapeGround(r, update) {
    const t = this.terrain;
    // area of influence: corners of the rectangle act two corners far (Catmull-Rom)
    const x0 = r.x - 3, z0 = r.y - 3, x1 = r.x + r.w + 3, z1 = r.y + r.h + 3;
    const before = new Map();
    const key = (x, z) => `${Math.round(x * 1000)}:${Math.round(z * 1000)}`;
    const old = (x, z) => { const k = key(x, z); let v = before.get(k); if (v === undefined) { v = t.heightAt(x, z); before.set(k, v); } return v; };
    // remember old heights of the affected instances
    const groups = [...(this.treeGroups ?? []), ...(this.scatter ?? [])];
    for (const g of groups) g.shiftY(x0, z0, x1, z1, (x, z) => (old(x, z), 0));
    const st = this.stumps, sm = st?.instanceMatrix.array;
    if (st) for (let i = 0; i < st.count; i++) old(sm[i * 16 + 12], sm[i * 16 + 14]);
    update();
    const dy = (x, z) => t.heightAt(x, z) - old(x, z);
    for (const g of groups) g.shiftY(x0, z0, x1, z1, (x, z) => (before.has(key(x, z)) ? dy(x, z) : 0));
    if (st) {
      let any = false;
      for (let i = 0; i < st.count; i++) {
        const x = sm[i * 16 + 12], z = sm[i * 16 + 14];
        if (x < x0 || x > x1 || z < z0 || z > z1) continue;
        const d = dy(x, z);
        if (d) { sm[i * 16 + 13] += d; any = true; }
      }
      if (any) st.instanceMatrix.needsUpdate = true;
    }
    for (const g of this.piles.values()) {
      if (g.position.x < x0 || g.position.x > x1 || g.position.z < z0 || g.position.z > z1) continue;
      g.position.y = t.heightAt(g.position.x, g.position.z) - 0.03;
    }
    for (const m of this.markers) {
      if (m.cx < x0 || m.cx > x1 || m.cz < z0 || m.cz > z1) continue;
      if (m.bridge) continue; // bridge sites: deck between the banks, banks are not levelled
      const w = (m.cx - m.x) * 2;
      m.g.position.y = t.rectHeight(m.x, m.y, w, w) - 0.1;
    }
    if (this.view) this.view.pos.set(Infinity, 0, 0); // collect chunks anew
    this.items?.invalidate(); // items onto the new ground
  }

  /**
   * Take over levelling from the simulation. In fog only when the player sees the area
   * (otherwise the ground would reveal enemy construction sites).
   */
  syncTerrain() {
    const list = this.pendingTerrain;
    if (!list?.length) return;
    const fog = this.fog;
    this.pendingTerrain = list.filter((r) => {
      if (fog.active && !fog.rectVisible(r.x, r.y, r.w, r.h)) return true;
      this.reshapeGround(r, () => this.terrain.updateArea(r.x, r.y, r.w, r.h));
      return false;
    });
    this.grid?.rebuild();
  }

  /** Show or hide the tile grid (learning adventure, world editor). Rendering only. */
  setGrid(on) {
    if (!on) { this.grid?.dispose(); this.grid = null; return; }
    if (this.grid) return;
    this.grid = new TileGrid(this.terrain, this.sim.map.width, this.sim.map.height);
    this.scene.add(this.grid.group);
    this.grid.setSnow(this.weather === 'winter');
  }

  // ---------- Events ----------

  onEvents(events) {
    const fog = this.fog;
    for (const ev of events) {
      // fog: show shots, hits and explosions only where the player is looking
      if (ev.type === 'shot') { if (fog.visibleAt(ev.from.x / UNIT, ev.from.y / UNIT) || fog.visibleAt(ev.to.x / UNIT, ev.to.y / UNIT)) this.addProjectile(ev); }
      else if (ev.type === 'hit') {
        (this.hitAt ??= new Map()).set(ev.by, this.time ?? 0);
        const t = this.sim.entities.get(ev.target);
        if (t?.px !== undefined && fog.visibleAt(t.px / UNIT, t.py / UNIT) && this.fx.chance(0.5)) {
          const r = this.chars.records.get(t.id);
          const x = r ? r.position.x : t.px / UNIT, z = r ? r.position.z : t.py / UNIT;
          this.fx.sparks(x, this.terrain.heightAt(x, z) + 0.55, z);
        }
      }
      else if (ev.type === 'explosion') { if (fog.visibleAt(ev.x / UNIT, ev.y / UNIT)) this.addExplosion(ev.x / UNIT, ev.y / UNIT); }
      else if (ev.type === 'weather') this.applyWeather(ev.state, true);
      else if (ev.type === 'killed') this.onKilled(ev);
      else if (ev.type === 'buildingDestroyed' || ev.type === 'demolished') this.onBuildingGone(ev);
      else if (ev.type === 'buildingDone') this.onBuildingDone(ev);
      else if (ev.type === 'terrainChanged') (this.pendingTerrain ??= []).push({ x: ev.x, y: ev.y, w: ev.w, h: ev.h });
      else if (ev.type === 'natureChanged') this.natureDirty = true;
      else if (ev.type === 'item' && ev.action === 'take' && fog.visibleAt(ev.x + 0.5, ev.y + 0.5)) {
        const x = ev.x + 0.5, z = ev.y + 0.5;
        this.fx.glint(x, this.terrain.heightAt(x, z) + 0.3, z, ev.kind === 'coin' ? 0xffd75a : 0xfff6f0);
      }
      if (ev.type === 'nodeDepleted') {
        this.removeTree(ev.node);
        const p = this.piles.get(ev.node);
        if (p) { this.scene.remove(p); this.piles.delete(ev.node); }
      }
    }
  }

  /** Unit died: death animation at its last position. */
  onKilled(ev) {
    if (ev.kind === 'building' || ev.kind === 'hero') return;
    this.chars.kill(ev.id);
  }

  /** Destroyed/demolished building: dust cloud and (if the simulation keeps no ruin) a fading ruin. */
  onBuildingGone(ev) {
    const g = this.buildings.get(ev.building);
    const e = g?.userData.rect;
    if (!e) return;
    // in fog: show nothing, the building stays as the last seen state
    if (!this.fog.rectVisible(e.x, e.y, e.w, e.h)) return;
    const cx = e.x + e.w / 2, cz = e.y + e.h / 2, y = g.position.y;
    this.fx.poof(cx, y, cz, Math.max(e.w, e.h) * 0.6, 0xb8ab94, 30);
    if (ev.type === 'buildingDestroyed') {
      for (let i = 0; i < 6; i++) this.fx.smokePuff(cx + (Math.random() - 0.5) * e.w * 0.6, y + 0.4, cz + (Math.random() - 0.5) * e.h * 0.6, 1, 0.5);
      // a ruin from the simulation (kind 'ruin') takes precedence
      const simRuin = [...this.sim.entities.values()].some((r) => r.kind === 'ruin' && r.x === e.x && r.y === e.y);
      if (!simRuin) {
        const r = ruinModel(e.w, e.h, e.type);
        r.position.set(cx, y, cz);
        r.rotation.y = (ev.building % 4) * (Math.PI / 2);
        snowObject(r);
        r.traverse((m) => {
          if (!m.isMesh) return;
          const src = m.material;
          m.material = src.clone();
          // clone() does not take over the shader additions (snow): take them along
          m.material.onBeforeCompile = src.onBeforeCompile;
          m.material.customProgramCacheKey = src.customProgramCacheKey;
          m.material.transparent = true;
        });
        patchFogTree(r);
        this.scene.add(r);
        this.ruins.push({ g: r, t: 0, x: cx, y, z: cz, w: e.w });
      }
    }
  }

  /** Construction finished: dust ring and sparkle. */
  onBuildingDone(ev) {
    const e = this.sim.entities.get(ev.building);
    if (!e) return;
    const g = this.buildings.get(e.id);
    if (!g || !this.fog.rectVisible(e.x, e.y, e.w, e.h)) return;
    this.fx.poof(e.x + e.w / 2, g?.position.y ?? this.terrain.heightAt(e.x, e.y), e.y + e.h / 2, Math.max(e.w, e.h) * 0.55);
  }

  // ---------- Per frame ----------

  /**
   * @param {number} alpha 0…1 between last and current tick
   * @param {number} dt seconds since last frame
   * @param {Map<number,{px:number,py:number}>} prev positions before the last tick
   * @param {{ selected: Set<number>, ghost: null|{type:string,x:number,y:number,valid:boolean}, paused?: boolean, speed?: number }} view
   *   paused: world animations (figures, fire, water, wind, projectiles) freeze; camera, fog and markers keep running
   */
  /**
   * Build the static world and compile the shaders – once, at the first frame (or earlier: a stage restart calls it
   * before the old renderer is disposed, so that the programs of the old world are reused).
   */
  startup() {
    if (this.warmed) return;
    this.warmed = true;
    const t0 = performance.now();
    this.buildWorld();
    const t1 = performance.now();
    this.prepareFigures();
    const t2 = performance.now();
    this.warmUp();
    this.startupMs = { world: Math.round(t1 - t0), figures: Math.round(t2 - t1), warmUp: Math.round(performance.now() - t2) };
  }

  frame(alpha, dt, prev, view) {
    this.startup();
    const sim = this.sim;
    if (this.natureDirty) { this.natureDirty = false; this.rebuildNature(); }
    // animation time stands still while paused (the camera keeps using the real dt)
    const realDt = dt;
    if (view.paused) dt = 0;
    this.frameDt = dt;
    this.time = (this.time ?? 0) + dt;
    waveUniforms.uWaveTime.value = this.time;
    // camera first: LOD levels and visibility check refer to the current frame
    this.rig.update(realDt);
    this.camera.updateMatrixWorld();
    cameraFrustum(this.camera, this.frustum);
    this.chars.begin(this.time);
    this.lodCounter.groups = {};
    this.bars.begin();
    this.marks.begin();
    this.selectedIds = view.selected;
    this.gameSpeed = this.chars.gameSpeed = view.speed ?? 1;
    const seen = new Set();
    // fog of war: game end or eliminated player sees everything
    const fog = this.fog;
    if (view.revealAll) fog.revealAll();
    fog.update(realDt);
    const fogOn = fog.active, me = this.viewer;
    if (view.revealAll) this.tracks.revealAll();
    this.tracks.update();
    this.items.update(sim.map, this.time, fogOn ? (x, z) => fog.exploredAt(x, z) : null, fogOn ? String(sim.vision?.version ?? 0) : '', itemScale(this.rig.dist));
    const mine = (o) => o !== undefined && o >= 0 && !!sim.players[o] && sim.allied(o, me);
    const talkers = [];

    for (const e of sim.entities.values()) {
      if (e.kind === 'building') {
        // enemy buildings only if visible; otherwise as last seen state (below)
        if (fogOn && !mine(e.owner) && !fog.rectVisible(e.x, e.y, e.w, e.h)) continue;
        seen.add(e.id); this.syncBuilding(e);
      } else if (e.px !== undefined) {
        // enemy figures, traps and projectiles only in visible tiles
        if (fogOn && !mine(e.owner) && !fog.visibleAt(e.px / UNIT, e.py / UNIT)) continue;
        seen.add(e.id);
        if (figureSync(e.kind) === 'unit') {
          this.syncUnit(e, alpha, prev.get(e.id), dt);
          if (e.kind === 'npc' && e.talk) talkers.push(e);
        } else this.syncFighter(e, alpha, prev.get(e.id));
      } else if (e.kind === 'camp') {
        // campfires (workers without bed or dining spot): foreign ones only in sight
        if (fogOn && !mine(e.owner) && !fog.visibleAt(e.x + 0.5, e.y + 0.5)) continue;
        seen.add(e.id); this.syncCamp(e, dt);
      } else if (e.kind === 'ruin') {
        if (fogOn && !fog.rectVisible(e.x, e.y, e.w ?? 3, e.h ?? 3)) continue;
        seen.add(e.id); this.syncRuin(e);
      } else if (e.kind === 'pile') {
        const g = this.piles.get(e.id) ?? (this.warmed ? this.addPileMarker(e) : null);
        if (g) {
          g.visible = fog.exploredAt(e.x + 0.5, e.y + 0.5);
          if (!fogOn || fog.visibleAt(e.x + 0.5, e.y + 0.5)) g.scale.setScalar(0.55 + 0.45 * Math.min(1, e.amount / 400));
        }
      }
    }
    // last seen enemy buildings and ruins (darkened by the fog, without smoke and fire)
    const ghosts = fogOn ? knownBuildings(sim, me) : null;
    if (ghosts) {
      for (const gh of ghosts.values()) {
        if (seen.has(gh.id)) continue;
        // just disappeared from sight (destroyed, demolished): do not keep showing until the next vision computation
        if (!sim.entities.has(gh.id) && fog.rectVisible(gh.x, gh.y, gh.w, gh.h)) continue;
        seen.add(gh.id);
        if (gh.kind === 'ruin') this.syncRuin(gh, true);
        else this.syncBuilding(this.ghostEntity(gh), true);
      }
    }
    for (const [id, g] of this.buildings) if (!seen.has(id)) { this.scene.remove(g); this.buildings.delete(id); this.buildProgress.delete(id); }
    for (const [id, g] of this.units) if (!seen.has(id)) { this.scene.remove(g); this.units.delete(id); }
    for (const [id, g] of this.iceHoles) if (!seen.has(id)) { this.scene.remove(g); g.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); }); this.iceHoles.delete(id); }
    this.levelModels?.prune(seen);
    for (const [id, g] of this.simRuins ?? []) if (!seen.has(id)) { this.scene.remove(g); this.simRuins.delete(id); }
    for (const [id, g] of this.camps ?? []) if (!seen.has(id)) { this.scene.remove(g); this.camps.delete(id); }
    // clean up per-unit markers (occasionally is enough)
    if ((this.frameNo = (this.frameNo ?? 0) + 1) % 120 === 0) {
      for (const m of [this.unitYaw, this.hitAt, this.shotAt, this.jitterW, this.lastIn]) if (m) for (const id of m.keys()) if (!seen.has(id)) m.delete(id);
      this.workPlaces.prune((id) => seen.has(id));
      this.doorWalks.prune((id) => this.sim.entities.has(id));
    }
    // figures close to each other step aside (rendering only, applied in the next frame)
    updateSeparation(this.sepPts ?? [], (this.sepOff ??= new Map()), dt);
    if (this.sepPts) this.sepPts.length = 0;
    this.chars.prune();

    // hide markers as soon as something is built there (in fog the last seen state stays)
    for (const m of this.markers) {
      // settlement spot: ruin model has been reloaded → swap placeholder
      if (m.spot && m.g.userData.pending && hasAsset(`buildings/${RUIN_ASSETS.villageCenter}`)) {
        this.scene.remove(m.g);
        m.g = this.spotModel(m.spot);
        this.scene.add(m.g);
      }
      if (m.bridge) { if (fog.visibleAt(m.cx, m.cz)) m.free = !(sim.map.flags[sim.map.idx(m.x, m.y)] & (OCCUPIED | BRIDGE)); }
      else if (fog.visibleAt(m.cx, m.cz)) m.free = sim.map.owner[sim.map.idx(m.x, m.y)] === 0;
      m.g.visible = m.free && fog.exploredAt(m.cx, m.cz);
    }

    this.updateEffects(dt);
    this.syncSelection(view.selected);
    this.syncGhost(view.ghost);
    (this.hintMarker ??= new HintMarker(this.scene, this.terrain)).update(view.hint, realDt);
    (this.npcMarks ??= new NpcMarks(this.scene, this.terrain)).update(talkers, realDt);
    // click confirmation is UI feedback: it runs on while paused, like the camera
    this.orderMarks.update(realDt, this.rig.dist, this.marks, (x, z) => this.groundY(x, z));
    this.syncLandmarks(view.landmarks, fog, sim.map);

    this.syncTerrain();
    this.syncGround();
    this.mineGround.sync();
    this.natureUniforms.uTime.value = this.time;
    snowUniforms.uBldSnow.value = settleSnow(snowUniforms.uBldSnow.value, this.snowTarget ?? 0, realDt);
    this.water.update(this.time, this.buildings);
    for (const m of this.markers) {
      const b = m.g.getObjectByName('banner');
      if (b) { const { x, y, z } = windUniforms.uWind.value; b.rotation.y = Math.atan2(-y, x) + Math.sin(this.time * 2.2 + m.x) * 0.25 * Math.min(1, z); }
    }

    this.updateLod();
    this.wildlife.update(dt);
    this.chars.render(this.camera, this.frustum, this.lodCounter);
    this.fx.update(dt);
    this.bars.end(this.viewport ?? { w: 1280, h: 800 }, this.renderer.getPixelRatio());
    this.marks.end();
    this.env.follow(this.rig.target, this.rig.dist, nearFactor(this.rig.dist), this.rig.yaw);
    this.env.tick();
    this.devHook?.beforeRender();
    this.syncPeek();
    if (this.finish) this.finish.render(this.scene, this.camera); else this.renderer.render(this.scene, this.camera);
    setPeek(null, this.camera, 0, 0); // impostor pictures and the like are rendered without it
    this.devHook?.afterRender();
  }

  /**
   * Top edge of the buildings at (x, z) for the camera (never into a house): above the footprint the house height
   * (under construction the height of the shell), outside a soft edge so that the camera rises steadily instead of jumping.
   * @returns {number} −∞ if there is no building
   */
  buildingTopAt(x, z) {
    let top = -Infinity;
    for (const g of this.buildings.values()) {
      const r = g.userData.rect;
      if (!r) continue;
      const h = (g.userData.height ?? 2) * (g.userData.body?.scale.y ?? 1);
      top = Math.max(top, buildingTop(r, g.position.y, h, x, z));
    }
    return top;
  }

  /**
   * Stand-ins for everything that can hide figures from the camera within an area (clear view of scripted camera
   * moves, see sightline.js): tree crowns as cylinders, houses as boxes.
   * @returns {import('./sightline.js').Blocker[]}
   */
  sightBlockers(x0, z0, x1, z1) {
    const out = [];
    const tree = (t) => {
      const v = this.treeVariants?.[t.v];
      if (!v || t.x < x0 - 3 || t.x > x1 + 3 || t.z < z0 - 3 || t.z > z1 + 3) return;
      const bb = v.geometry.boundingBox ?? (v.geometry.computeBoundingBox(), v.geometry.boundingBox);
      const h = bb.max.y * t.s, base = this.terrain.heightAt(t.x, t.z);
      // crowns are irregular at the rim: a bit narrower than the bounding box; conifers reach almost to the ground
      const r = 0.45 * Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z) * t.s;
      out.push({ type: 'cyl', x: t.x, z: t.z, r, y0: base + h * 0.12, y1: base + h });
    };
    for (const t of this.treeIndex.values()) tree(t);
    for (const t of this.decoTrees ?? []) tree(t);
    for (const b of this.boulders ?? []) {
      if (b.x < x0 - 4 || b.x > x1 + 4 || b.z < z0 - 4 || b.z > z1 + 4 || !this.scatterByTile.has(b.tile)) continue;
      out.push({ type: 'cyl', x: b.x, z: b.z, r: b.r, y0: b.y0, y1: b.y1 });
    }
    for (const g of this.piles.values()) {
      const p = g.position;
      if (p.x < x0 - 2 || p.x > x1 + 2 || p.z < z0 - 2 || p.z > z1 + 2) continue;
      const bb = tmpBox.setFromObject(g);
      out.push({ type: 'cyl', x: p.x, z: p.z, r: 0.4 * Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z), y0: bb.min.y, y1: bb.max.y });
    }
    for (const g of this.buildings.values()) {
      const r = g.userData.rect;
      if (!r || r.x > x1 || r.x + r.w < x0 || r.y > z1 || r.y + r.h < z0) continue;
      const h = (g.userData.height ?? 2) * (g.userData.body?.scale.y ?? 1);
      out.push({ type: 'box', x0: r.x, z0: r.y, x1: r.x + r.w, z1: r.y + r.h, y0: g.position.y - 1, y1: g.position.y + h });
    }
    return out;
  }

  /** Programming mission: the player's program steers a figure. */
  get steered() { return !!this.sim.mission?.def?.scenario?.sections?.some((s) => s.level === 'player'); }
  /** Small map of a programming mission: a tree marks a blocked tile, the player counts tiles and must see the ways. */
  get puzzleMap() { return this.steered && Math.min(this.sim.map.width, this.sim.map.height) < 48; }

  /** Trees in front of the figure steered by the program, or of a hidden speaker (talker), open up (peek.js). */
  syncPeek() {
    const sim = this.sim;
    let hero = this.talker ? { id: this.talker } : null;
    if (!this.steered && !hero && !this.peeking) return;
    if (this.steered && !hero) for (const e of sim.entities.values()) if (e.kind === 'hero' && e.owner === 0) { hero = e; break; }
    const g = hero && this.chars.records.get(hero.id)?.position;
    this.peeking = !!g;
    const el = this.renderer.domElement;
    setPeek(g ? { x: g.x, y: g.y + 0.6, z: g.z } : null, this.camera, el.width, el.height);
  }

  /** Choose LOD levels of trees, decoration and buildings by camera. */
  updateLod() {
    const cam = this.camera;
    const bias = this.lodTier.bias, tier = this.quality.tier;
    const eff = (d) => effectiveDistance(d, cam.fov, bias);
    blow(Math.max(0, Math.min(0.2, this.time - (this.windTime ?? this.time))));
    this.windTime = this.time;
    this.water.far.update(this.frustum);
    this.env.sky.visible = skyInView(cam, this.terrain.surfaceY);
    this.natureUniforms.uRain.value = this.terrain.uniforms.uWet.value;
    this.terrain.uniforms.uLawn.value = this.lawn?.reach ? this.natureUniforms.uLawn.value : 0;
    // small decoration: shrinks into the ground in the shader with distance; chunks drop out as soon as they lie entirely behind
    // the end of the shrinking (before, they were still drawn there invisibly)
    const wide = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) / Math.tan(THREE.MathUtils.degToRad(20));
    const fade = this.natureUniforms.uFade;
    if (fade) {
      const cut = lodSettings('scatterSmall', tier).cull * bias / wide;
      fade.value.set(cut * 0.72, cut * 0.97);
    }
    for (const c of this.chunked) if (c.userData.only) c.visible = this.natureUniforms.uSnow.value > 0.5;
    if (this.view.changed(cam)) {
      const viewH = this.viewport?.h ?? 800;
      for (const c of this.chunked) {
        if (c.kind === 'sward') { c.update(this.frustum, cam.position, 1 / Math.sqrt(wide), this.lodCounter); continue; }
        const s = lodSettings(c.kind, tier);
        const e = s.pixels
          ? (d) => pixelMetric(screenHeightPx(c.height, d, cam.fov, viewH) * s.bias)
          : (d) => effectiveDistance(d, cam.fov, s.bias);
        c.update(this.frustum, cam.position, e, s, this.lodCounter, c.kind === 'scatterSmall' && fade ? fade.value.y : Infinity);
      }
      this.lastChunkCounts = structuredClone(this.lodCounter.groups);
    } else if (this.lastChunkCounts) {
      for (const [k, v] of Object.entries(this.lastChunkCounts)) v.forEach((n, i) => this.lodCounter.add(k, i, n));
    }
    // buildings and the pedlar's cart: one level per model (group with userData.lods)
    const bs = lodSettings('building', this.quality.tier);
    const choose = (g, scale = 1) => {
      const lods = g.userData.lods;
      if (!lods || lods.length < 2) return 0;
      const st = (g.userData.lodState ??= new LodState());
      const lvl = Math.min(st.update(eff(cam.position.distanceTo(g.position) * scale), bs), lods.length - 1);
      if (lvl !== g.userData.lodLevel) {
        lods.forEach((m, i) => { m.visible = i === lvl; });
        g.userData.lodLevel = lvl;
      }
      return lvl;
    };
    for (const l of this.landmarks ?? []) if (l.lodScale) choose(l.mesh, l.lodScale);
    for (const g of this.buildings.values()) this.lodCounter.add('building', choose(g));
  }

  /** Numbers for the debug display and measurements. */
  debugStats() {
    const info = this.renderer.info;
    const particles = this.fx.smoke.alive + this.fx.fire.alive + this.fx.flames.alive + this.fx.tongues.alive;
    return {
      tier: this.quality.tier, calls: info.render.calls, triangles: info.render.triangles, geometries: info.memory.geometries,
      chars: this.chars.info(), particles, projectiles: this.projectiles?.length ?? 0, lod: this.lodCounter.groups,
    };
  }

  /** LOD counters (for tests and measurements). */
  lodStats() { return { ...this.debugStats(), lod: structuredClone(this.lodCounter.groups) }; }

  /** Pre-bake frequent figures (avoids hitches at first appearance). */
  prepareFigures() {
    for (const k of ['serf', 'worker', 'soldier.sword', 'soldier.sword.leader', 'soldier.bow', 'soldier.spear', `hero.${[...this.sim.entities.values()].find((e) => e.kind === 'hero')?.hero ?? 'nelia'}`]) this.chars.variantFor(k);
  }

  /**
   * Last seen state of an enemy building as an entity-like object for syncBuilding.
   * @param {any} gh snapshot from src/sim/systems/vision.js
   */
  ghostEntity(gh) {
    const def = BUILDINGS[gh.type];
    return {
      id: gh.id, kind: 'building', type: gh.type, owner: gh.owner, x: gh.x, y: gh.y, w: gh.w, h: gh.h, level: gh.level,
      done: gh.done, progress: gh.progress, work: 1000, hp: def?.levels[gh.level]?.hp ?? 1, burning: false, workers: [],
    };
  }

  /** @param {any} e building (or ghostEntity) @param {boolean} [ghost] last seen state: no effects */
  syncBuilding(e, ghost = false) {
    let g = this.buildings.get(e.id);
    const stages = !e.done && e.type !== 'bridge' && hasConstructionStages();
    const p = e.work ? e.progress / e.work : 1;
    // construction phase: foundation → walls → roof truss, afterwards the finished house growing under the scaffolding
    const stage = !stages ? -1 : e.level > 0 ? 3 : p < 0.22 ? 0 : p < 0.45 ? 1 : p < 0.68 ? 2 : 3;
    // own models are reloaded: rebuild once after loading
    const key = `${e.level}:${e.done}:${stage}:${assetState(e.type, e.level)}`;
    if (!g || g.userData.key !== key) {
      const old = g;
      g = buildingModel(e.type, e.w, e.h, e.level, e.owner);
      g.userData.key = key;
      g.userData.rect = { x: e.x, y: e.y, w: e.w, h: e.h };
      if (!e.done) {
        if (stage >= 0 && stage < 3) {
          const body = g.getObjectByName('body');
          body.visible = false;
          g.userData.lods = null;
          const st = constructionStage(stage, e.w - 0.4, e.h - 0.4);
          if (st) { st.name = 'stage'; g.add(st); }
        }
        if (e.type !== 'bridge') { const sc = scaffold(e.w, e.h); sc.name = 'scaffold'; g.add(sc); }
      }
      g.position.set(e.x + e.w / 2, e.type === 'bridge' ? this.bridgeDeckY(e) : this.footY(e.x, e.y, e.w, e.h), e.y + e.h / 2);
      // bridge: do not level the terrain below
      if (e.type === 'bridge') g.userData.noPad = true;
      // height of the house (for smoke, fire, health bars, camera)
      const body = g.getObjectByName('body');
      g.userData.body = body;
      const bb = new THREE.Box3().setFromObject(body);
      g.userData.height = Number.isFinite(bb.max.y) ? Math.max(0.6, bb.max.y) : 2;
      // chimneys: smoke while working (position relative to half the footprint, height relative to house size)
      const cp = buildingEffects(e.type, e.level).some((f) => f.kind === 'smoke') ? null : CHIMNEY[e.type];
      g.userData.chimney = cp ? new THREE.Vector3(cp[0] * e.w / 2, cp[1] * g.userData.height, cp[2] * e.h / 2) : null;
      g.traverse((m) => { m.userData.entity = e.id; });
      snowObject(g);
      patchFogTree(g);
      waveObject(g);
      this.scene.add(g);
      this.buildings.set(e.id, g);
      if (old) {
        this.scene.remove(old);
        // phase change: dust
        if (!e.done && !ghost) this.fx.dust(g.position.x, g.position.y, g.position.z, 10, 0.5);
      }
    }
    const flame = g.getObjectByName('flame');
    if (flame) flame.scale.y = 0.8 + Math.sin(this.time * 12 + e.id) * 0.2;
    g.userData.ghost = ghost;
    const near = sphereVisible(this.frustum, g.position.x, g.position.y + 1, g.position.z, Math.max(e.w, e.h));
    // sails, wheels, bellows, cloth (movingParts.js); still while being built, seen from memory or out of the picture
    const parts = (g.userData.parts ??= findParts(g)), work = e.done && !ghost && near && this.atWork(e);
    if (e.done && !ghost && near && parts.length) moveParts(parts, { time: this.time, dt: this.frameDt ?? 0, work, seed: e.id });
    if (ghost) {
      if (!e.done && (stage === 3 || stage < 0)) g.getObjectByName('body').scale.y = 0.08 + 0.92 * (stage === 3 ? Math.min(1, (p - 0.68) / 0.32 * 0.85 + 0.15) : p);
      return;
    }
    if (!e.done) {
      const body = g.getObjectByName('body');
      if (stage === 3 || stage < 0) body.scale.y = 0.08 + 0.92 * (stage === 3 ? Math.min(1, (p - 0.68) / 0.32 * 0.85 + 0.15) : p);
      // progress: small dust clouds while building
      const last = this.buildProgress.get(e.id) ?? e.progress;
      if (near && e.progress > last && this.fx.chance(0.35)) {
        this.fx.dust(g.position.x + (Math.random() - 0.5) * e.w * 0.7, g.position.y + 0.1, g.position.z + (Math.random() - 0.5) * e.h * 0.7, 2, 0.28);
      }
      this.buildProgress.set(e.id, e.progress);
    }
    if (!near) return;
    // construction site and upgrade: progress bar above the scaffolding
    if (!e.done && e.work) this.bars.add(g.position.x, g.position.y + (g.userData.height ?? 2.5) + 0.45, g.position.z, p, 64, 8, 1);
    // damage: below 50 % smoke, below 25 % (or e.burning) fire
    const maxHp = BUILDINGS[e.type]?.levels[e.level]?.hp ?? e.hp;
    const frac = e.done ? e.hp / maxHp : 1;
    const burning = e.burning || (e.done && frac < 0.25);
    const dt = this.frameDt ?? 0.016;
    if (e.done && (frac < 0.5 || e.burning)) {
      const H = g.userData.height ?? 2;
      // fixed fire spots (same per building): more with damage, flames in building size
      const spots = (g.userData.fireSpots ??= roofOnModel(g, fireSpots(e.id, e.w, e.h, H)));
      const heat = burning ? Math.min(1, 0.35 + (1 - Math.min(1, frac / 0.5)) * 0.9) : 0;
      const nSpots = burning ? Math.max(1, Math.round(heat * spots.length)) : 0; // roof first (order in fireSpots)
      const size = 0.32 * Math.sqrt(e.w * e.h);
      for (let i = 0; i < nSpots; i++) {
        const sp = spots[i];
        const fx = g.position.x + sp.x, fy = g.position.y + sp.y, fz = g.position.z + sp.z;
        const n = Math.random() < (dt * 55 * this.fx.density) % 1 ? Math.ceil(dt * 55 * this.fx.density) : Math.floor(dt * 55 * this.fx.density);
        for (let j = 0; j < n; j++) {
          const r = size * 0.55, a = Math.random() * Math.PI * 2;
          this.fx.flame(fx + Math.cos(a) * r * Math.random(), fy, fz + Math.sin(a) * r * Math.random(), size * (0.45 + heat * 0.35));
        }
        // smoke column above every spot
        if (Math.random() < dt * 6 * this.fx.density) this.fx.smokePuff(fx, fy + size * 1.2, fz, 1, size * 1.1);
      }
      // only smoke (damaged, no fire yet) or general fumes
      const k = (1 - Math.min(1, frac / 0.5)) * 0.8 + (burning ? 0.3 : 0.35);
      if (Math.random() < dt * 6 * k * this.fx.density) {
        const sx = g.position.x + (Math.random() - 0.5) * e.w * 0.45, sz = g.position.z + (Math.random() - 0.5) * e.h * 0.45;
        this.fx.smokePuff(sx, g.position.y + H * (0.75 + Math.random() * 0.25), sz, burning ? 1 : 0.6, burning ? 0.6 : 0.45);
      }
    }
    // charring and being lit by the fire (materials per building, only copied at the first damage)
    scorch(g, e.done ? Math.max(0, 1 - frac / 0.5) : 0, burning, this.time);
    // chimney smoke when the building works (workers inside) or castle/village centre
    const ch = g.userData.chimney;
    if (ch && e.done && frac >= 0.5 && Math.random() < dt * 2.2 * this.fx.density) {
      if (e.type === 'headquarters' || e.type === 'villageCenter' || work) this.fx.smokePuff(g.position.x + ch.x, g.position.y + ch.y, g.position.z + ch.z, 0, 0.22);
    }
    // fire, smoke and sparks at the places of the model (buildingEffects.js), not in a ruinous or burning house
    if (e.done && frac >= 0.5 && !burning && assetState(e.type, e.level)) {
      runEffects(this.fx, e, g.position, g.rotation.y, {
        dt, work, far: g.userData.lodLevel > 1, low: this.quality.tier === 'low',
        beat: (i) => { const id = this.workPlaces.held.get(e.id)?.who[i], w = id && this.sim.entities.get(id); return w?.inside && w.state === 'working' ? this.chars.beat(id) : null; },
      });
    }
  }

  /** Is somebody working in this building right now? */
  atWork(e) { return !!e.workers?.some((id) => this.sim.entities.get(id)?.state === 'working'); }

  /** Ground height of a building surface: the plane from the simulation, otherwise (older save games) from the mesh. */
  footY(x, y, w, h) {
    const m = this.sim.map;
    if (m.inBounds(x, y) && m.inBounds(x + w - 1, y + h - 1) && m.slope(x, y, w, h) === 0) return this.terrain.padY(m.heights[m.idx(x, y)]);
    return this.terrain.rectHeight(x, y, w, h);
  }

  /** Campfire from the simulation: flickering flame, plus some smoke. */
  syncCamp(e, dt) {
    const m = (this.camps ??= new Map());
    let g = m.get(e.id);
    // procedural placeholder until the own model is loaded – then rebuild once
    if (g?.userData.pending && hasAsset(`buildings/${CAMPFIRE_ASSET}`)) { this.scene.remove(g); g = null; }
    if (!g) {
      g = campfireModel();
      if (!g.userData.own) g.scale.setScalar(2);
      g.position.set(e.x + 0.5, this.terrain.heightAt(e.x + 0.5, e.y + 0.5), e.y + 0.5);
      patchFogTree(g);
      this.scene.add(g);
      m.set(e.id, g);
    }
    const near = sphereVisible(this.frustum, g.position.x, g.position.y, g.position.z, 1);
    if (g.userData.own) {
      if (near) emitEffects(this.fx, modelEffects(CAMPFIRE_ASSET), [], g.position, 0, { dt, work: true });
      return;
    }
    const flame = g.getObjectByName('flame');
    if (flame) flame.scale.y = 0.8 + Math.sin(this.time * 12 + e.id) * 0.25;
    if (near && Math.random() < dt * 3 * this.fx.density) {
      this.fx.smokePuff(g.position.x, g.position.y + 0.55, g.position.z, 0, 0.2);
    }
  }

  /**
   * Landmark of the mission (rendering only): Orrin's cart (`cart`, or `cartBroken` with a broken wheel; middle on tile `at`) or foundations of a building (`ruin` with `building`, top left corner
   * at `at`; disappear as soon as something is built there).
   * Visible as soon as the place is explored.
   * @param {Array<{model:string, building?:string|null, at:{x:number,y:number}}>|null} list
   */
  syncLandmarks(list, fog, map) {
    // own ruin model or cart reloaded → rebuild once
    const loaded = [...Object.values(RUIN_ASSETS), ...Object.values(CART_ASSETS)].map((f) => (hasAsset(`buildings/${f}`) ? 1 : 0)).join('');
    const key = list?.length ? list.map((l) => `${l.model}@${l.at.x},${l.at.y}`).join(';') + loaded : '';
    if (key !== this.landmarkKey) {
      for (const g of this.landmarks ?? []) this.scene.remove(g.mesh);
      this.landmarks = [];
      this.landmarkKey = key;
      for (const l of list ?? []) {
        if (Object.hasOwn(CART_ASSETS, l.model)) {
          const mesh = cartModel(l.model);
          snowObject(mesh);
          patchFogTree(mesh);
          mesh.position.set(l.at.x + 0.5, this.terrain.heightAt(l.at.x + 0.5, l.at.y + 0.5), l.at.y + 0.5);
          // it follows the slope, otherwise legs, wheels and what lies beside it would hang in the air downhill
          mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), this.groundNormal(l.at.x + 0.5, l.at.y + 0.5, 0.8, 1)).multiply(tmpQ.setFromAxisAngle(new THREE.Vector3(0, 1, 0), CART_YAW));
          this.scene.add(mesh);
          this.clearCart(l.at);
          this.landmarks.push({ mesh, x: l.at.x + 0.5, z: l.at.y + 0.5, foot: l.at, lodScale: CART_LOD_SCALE });
          continue;
        }
        if (l.model !== 'ruin' || !BUILDINGS[l.building]) continue;
        const { w, h } = BUILDINGS[l.building];
        const mesh = ruinModel(w, h, l.building);
        snowObject(mesh);
        patchFogTree(mesh);
        const x = l.at.x + w / 2, z = l.at.y + h / 2;
        mesh.position.set(x, this.footY(l.at.x, l.at.y, w, h), z);
        const foot = { x: l.at.x + (w >> 1), y: l.at.y + (h >> 1) };
        this.scene.add(mesh);
        this.landmarks.push({ mesh, x, z, foot });
      }
    }
    // foundations disappear as soon as something stands there (construction site or building)
    for (const l of this.landmarks) l.mesh.visible = fog.exploredAt(l.x, l.z) && !map.owner[map.idx(l.foot.x, l.foot.y)];
  }

  /** No bushes and grass in and in front of the cart: its wheels must stay in sight. @param {{x:number,y:number}} at */
  clearCart(at) { this.hideScatter(at.x - 1, at.y - 1, 3, 3); }

  /** Ruin from the simulation (if present). @param {any} e @param {boolean} [ghost] last seen state: no smoke */
  syncRuin(e, ghost = false) {
    const m = (this.simRuins ??= new Map());
    const old = m.get(e.id);
    // own ruin model is being reloaded: then rebuild once
    if (old && !(old.userData.pending && hasAsset(`buildings/${RUIN_ASSETS[e.type]}`))) {
      // it smoulders until it is gone (a remembered one does not)
      if (!ghost && old.userData.effects && sphereVisible(this.frustum, old.position.x, old.position.y, old.position.z, Math.max(e.w ?? 3, e.h ?? 3))) {
        emitEffects(this.fx, old.userData.effects, [], old.position, 0, { dt: this.frameDt ?? 0, work: false, low: this.quality.tier === 'low' });
      }
      return;
    }
    if (old) this.scene.remove(old);
    const w = e.w ?? 3, h = e.h ?? 3;
    const g = ruinModel(w, h, e.type);
    g.position.set(e.x + w / 2, this.footY(e.x, e.y, w, h), e.y + h / 2);
    snowObject(g);
    patchFogTree(g);
    this.scene.add(g);
    m.set(e.id, g);
  }

  /** Role of a serf/worker/fighter for the figure manifest. */
  roleOf(e) {
    return figureRole(e, this.sim.players, UNITS);
  }


  /**
   * Rendering offset of a figure in tiles (see jitter.js): fixed per ID, faded in and out softly,
   * where the exact position matters. Picking, selection rings and health bars read the drawn position along.
   */
  jitter(e, moving) {
    const w = (this.jitterW ??= new Map());
    const want = jitterTarget(e, moving);
    let k = w.get(e.id);
    if (k === undefined) k = want; // new figure: immediately at its spot
    else if (k !== want) k = want > k ? Math.min(want, k + JITTER_FADE * (this.frameDt ?? 0)) : Math.max(want, k - JITTER_FADE * (this.frameDt ?? 0));
    w.set(e.id, k);
    if (k === 0) return NO_JITTER;
    const o = jitterOffset(e.id);
    JITTER_TMP.dx = o.dx * k; JITTER_TMP.dz = o.dz * k;
    return JITTER_TMP;
  }

  /**
   * Drawn offset of a figure in tiles: jitter plus the sidestep from separation.js (figures close to each other
   * step aside). Collects the figure for the separation pass after the entity loop (one frame delay).
   */
  drawOffset(e, moving, prev, px, py) {
    const j = this.jitter(e, moving);
    const w = this.jitterW.get(e.id) ?? 0;
    (this.sepPts ??= []).push({ id: e.id, x: px / UNIT + j.dx, z: py / UNIT + j.dz,
      vx: moving ? e.px - prev.px : 0, vz: moving ? e.py - prev.py : 0, w });
    const s = this.sepOff?.get(e.id);
    OFFSET_TMP.dx = j.dx + (s ? s.dx * w : 0); OFFSET_TMP.dz = j.dz + (s ? s.dz * w : 0);
    return OFFSET_TMP;
  }

  /** Ground speed in tiles per real-time second (for the walking pace of the legs); 0 when standing. */
  groundSpeed(e, prev) {
    if (!prev) return 0;
    return (Math.hypot(e.px - prev.px, e.py - prev.py) / UNIT) * TICKS_PER_SECOND * (this.gameSpeed ?? 1);
  }

  /**
   * Worker at a visible work place of the building (workSpots.js) instead of invisible inside. The place belongs to the
   * model: without it (still loading, seen only from memory in the fog) the worker stays inside.
   * @returns {boolean} drawn at a place
   */
  syncAtWork(e) {
    const at = this.workPlaceOf(e);
    if (!at) return false;
    const { role, spot, b, p } = at;
    // exact place: no offset, no sidestep; both fade in again on the way out
    (this.jitterW ??= new Map()).set(e.id, 0);
    (this.unitYaw ??= new Map()).set(e.id, p.yaw);
    this.chars.set(e.id, role, { ...p, clip: spot.clip, team: playerHex(e.owner), tint: PROF_COLORS[e.prof] ?? null, workplace: b.id });
    return true;
  }

  /** Visible work place of a worker inside: figure role, place, building and world position, or null. */
  workPlaceOf(e) {
    if (!this.showWork || !e.inside) return null;
    const b = this.sim.entities.get(e.workplace), g = b && this.buildings.get(b.id);
    if (!g || g.userData.ghost || !assetState(b.type, b.level)) return null;
    const role = this.roleOf(e);
    const spot = this.workPlaces.spotFor(e, b, (id) => this.sim.entities.get(id), (s) => s.clip === 'idle' || this.chars.ownsClip(role, e.id, s.clip));
    return spot ? { role, spot, b, p: placeSpot(spot, g.position, g.rotation.y) } : null;
  }

  /**
   * Worker on the steps between the ground in front of the door and the doorstep (doorWalk.js).
   * @returns {boolean} drawn on the way
   */
  syncDoorWalk(e, px, py, dt) {
    const b = this.sim.entities.get(e.inside ? e.target || e.workplace : this.lastIn?.get(e.id));
    if (e.inside && b) (this.lastIn ??= new Map()).set(e.id, b.id);
    const at = { x: px / UNIT, z: py / UNIT };
    const p = this.doorWalks.update(e.id, !!e.inside, at, () => (b?.kind === 'building' && b.done ? doorstep(b) : null), this.workPlaceOf(e)?.p ?? null, (dt ?? 0) * (this.gameSpeed ?? 1));
    if (!p) return false;
    (this.jitterW ??= new Map()).set(e.id, 0);
    (this.unitYaw ??= new Map()).set(e.id, p.yaw);
    this.chars.set(e.id, this.roleOf(e), { x: p.x, y: this.groundY(p.x, p.z), z: p.z, yaw: p.yaw, clip: footGait(DOOR_SPEED * (this.gameSpeed ?? 1), this.chars.records.get(e.id)?.clip), team: playerHex(e.owner), tint: PROF_COLORS[e.prof] ?? null, visible: true, speed: 1, ground: DOOR_SPEED * (this.gameSpeed ?? 1) });
    return true;
  }

  syncUnit(e, alpha, prev, dt) {
    const px = prev ? prev.px + (e.px - prev.px) * alpha : e.px;
    const py = prev ? prev.py + (e.py - prev.py) * alpha : e.py;
    if (e.kind === 'worker' && this.syncDoorWalk(e, px, py, dt)) return;
    if (e.inside && this.syncAtWork(e)) return;
    const moving = prev && (prev.px !== e.px || prev.py !== e.py);
    const j = this.drawOffset(e, moving, prev, px, py);
    const x = px / UNIT + j.dx, z = py / UNIT + j.dz;
    const st = (this.unitYaw ??= new Map());
    let yaw = st.get(e.id) ?? 0;
    if (moving) yaw = Math.atan2(e.px - prev.px, e.py - prev.py);
    let clip = moving ? 'walk' : 'idle';
    let visible = true;
    if (e.kind === 'worker') {
      visible = !e.inside;
      if (e.state === 'camping') {
        clip = 'sit';
        // turn towards the fire (resting workers sit in a circle)
        const f = this.sim.entities.get(e.target);
        if (f) yaw = Math.atan2(f.x + (f.w ?? 1) / 2 - x, f.y + (f.h ?? 1) / 2 - z);
      } else if (e.state === 'waiting' && e.slot >= 0 && !moving) {
        // waiting workers on their ring slot look towards the building
        const b = this.sim.entities.get(e.target);
        if (b) yaw = Math.atan2(b.x + (b.w ?? 1) / 2 - x, b.y + (b.h ?? 1) / 2 - z);
      } else if (moving && e.carry && e.intent === 'work' && this.chars.hasLoad(this.roleOf(e), e.id)) clip = 'carry'; // raw goods from the store
    } else {
      const working = !moving && e.job && e.path.length === 0;
      if (working) {
        const t = this.sim.entities.get(e.job.target);
        if (t) {
          const cx = t.kind === 'building' ? t.x + t.w / 2 : t.x + 0.5, cz = t.kind === 'building' ? t.y + t.h / 2 : t.y + 0.5;
          yaw = Math.atan2(cx - x, cz - z);
          clip = t.kind === 'building' ? 'build' : t.kind === 'tree' ? 'chop' : 'mine';
        }
      } else if (moving && e.carry) clip = 'carry';
    }
    st.set(e.id, yaw);
    const tint = e.kind === 'worker' ? PROF_COLORS[e.prof] ?? null : null;
    // Talk figure with an own model of the level: it replaces the figure once loaded
    if (e.kind === 'npc' && e.look?.startsWith('assets/')) {
      this.levelModels ??= new LevelModels(this.scene, patchFogTree);
      if (this.levelModels.sync(e, x, this.groundY(x, z), z, yaw, dt ?? 0)) visible = false;
    }
    let y = this.groundY(x, z);
    // Broken through the ice: up to the chest in a hole, waving for help
    if (e.sunk) {
      let hole = this.iceHoles.get(e.id);
      if (!hole) { hole = iceHole(); this.scene.add(hole); this.iceHoles.set(e.id, hole); }
      hole.position.set(x, y, z);
      y -= SUNK; clip = 'cheer';
      yaw = Math.atan2(this.camera.position.x - x, this.camera.position.z - z); // he calls the player
    }
    const ground = this.groundSpeed(e, prev);
    if (clip === 'walk' || clip === 'carry') clip = footGait(ground, this.chars.records.get(e.id)?.clip, clip === 'carry');
    this.chars.set(e.id, this.roleOf(e), { x, y, z, yaw, clip, team: playerHex(e.owner), tint, visible, speed: 1, ground });
  }

  /** Captains, soldiers, heroes, traps and siege weapons. */
  syncFighter(e, alpha, prev) {
    const px = prev ? prev.px + (e.px - prev.px) * alpha : e.px;
    const py = prev ? prev.py + (e.py - prev.py) * alpha : e.py;
    const moving = prev && (prev.px !== e.px || prev.py !== e.py);
    const j = this.drawOffset(e, moving, prev, px, py);
    const x = px / UNIT + j.dx, z = py / UNIT + j.dz;
    const y = this.groundY(x, z);
    const st = (this.unitYaw ??= new Map());
    let yaw = st.get(e.id) ?? 0;
    // script step (nelia.step()): keep the facing direction instead of turning to the walking direction
    if (moving && e.face === undefined) yaw = Math.atan2(e.px - prev.px, e.py - prev.py);
    else if (moving && e.face !== undefined) yaw = FACE_YAW[e.face] ?? yaw;
    else if (e.face !== undefined && !e.targetId) {
      // facing direction from a script (nelia.turn_left() …): turn there smoothly
      const want = FACE_YAW[e.face] ?? yaw;
      yaw += wrapAngle(want - yaw) * 0.25;
    } else if (e.targetId) {
      const t = this.sim.entities.get(e.targetId);
      if (t) {
        const r = this.chars.records.get(t.id); // drawn position of the target (with offset)
        const tx = t.kind === 'building' ? t.x + t.w / 2 : r ? r.position.x : (t.px ?? t.x * UNIT) / UNIT;
        const tz = t.kind === 'building' ? t.y + t.h / 2 : r ? r.position.z : (t.py ?? t.y * UNIT) / UNIT;
        yaw = Math.atan2(tx - x, tz - z);
      }
    }
    st.set(e.id, Number.isFinite(yaw) ? yaw : 0);
    // traps, bombs, self-firing: small static objects (few)
    if (e.kind !== 'hero' && e.kind !== 'leader' && e.kind !== 'soldier') {
      let g = this.units.get(e.id);
      // field gun: own model reloaded → rebuild
      if (g?.userData.pendingAsset && hasAsset(g.userData.pendingAsset)) { this.scene.remove(g); this.units.delete(e.id); g = null; }
      if (!g) {
        g = gadgetModel(e.kind, e.owner);
        g.traverse((m) => { m.userData.entity = e.id; });
        this.scene.add(g);
        this.units.set(e.id, g);
      }
      g.position.set(x, y, z);
      g.rotation.y = g.userData.spin ? (this.time ?? 0) * 0.3 : yaw;
      const flame = g.getObjectByName('flame');
      if (flame) flame.scale.y = 0.8 + Math.sin((this.time ?? 0) * 13 + e.id) * 0.25;
      return;
    }
    const hit = this.hitAt?.get(e.id);
    const shot = this.shotAt?.get(e.id);
    const line = e.kind === 'hero' ? null : UNITS[e.def]?.line;
    const ranged = line === 'bow' || line === 'lightCav';
    // shooters stay in the shot loop while they keep firing (draw – release – reach for the next arrow, one cycle per
    // shot, release in time with the arrow); melee strikes and single shots show briefly
    const cycle = shot ? shotCycle(shot, UNITS[e.def]?.cooldown) : 0;
    const attacking = (hit !== undefined && this.time - hit < 0.7) || (shot !== undefined && this.time - shot.at < (ranged ? Math.max(0.7, cycle * 1.6) : 0.7));
    const ground = this.groundSpeed(e, prev);
    // cavalry: walk when advancing slowly, otherwise gallop (horse and legs in time with the ground speed); on foot: brisk walk,
    // running only towards an enemy; a gun crew always walks
    const before = this.chars.records.get(e.id)?.clip;
    const gait = line === 'lightCav' || line === 'heavyCav' ? cavalryGait(ground, before) : footGait(ground, before, false, line !== 'cannon' && !!e.targetId);
    const clip = e.down ? 'die' : attacking && !(ranged && moving) ? (ranged ? 'shoot' : 'attack') : moving ? gait : 'idle';
    const role = this.roleOf(e);
    const rec = this.chars.set(e.id, role, { x, y, z, yaw, clip, team: playerHex(e.owner), speed: line === 'cannon' ? 0.6 : 1, ground, ...(clip === 'shoot' && shot ? { shotAt: shot.at, cycle } : {}) });
    // hoof dust
    if (moving && (line === 'lightCav' || line === 'heavyCav') && this.fx.chance(0.22) && rec.lod.level >= 0 && rec.lod.level <= 1) this.fx.hoofDust(x, y, z);
    // health bars: captains (squad as a whole) and heroes
    if (e.kind === 'soldier' || rec.lod.level < 0 || rec.lod.level > 2) return;
    let frac;
    if (e.kind === 'leader') {
      const d = UNITS[e.def];
      const total = d.hp + d.soldierHp * d.soldiers;
      let cur = e.hp;
      for (const id of e.soldiers) cur += this.sim.entities.get(id)?.hp ?? 0;
      frac = Math.max(0, cur / total);
    } else frac = Math.max(0, e.hp / HEROES[e.hero].hp);
    const sel = this.selectedIds?.has(e.id);
    if (frac < 0.999 || sel || e.kind === 'hero') this.bars.add(x, y + (e.kind === 'hero' ? 1.38 : 1.3) + (rec.variant?.seat ?? 0), z, frac, e.kind === 'hero' ? 40 : 32, 6);
  }

  addProjectile(ev) {
    const from = new THREE.Vector3(ev.from.x / UNIT, 0, ev.from.y / UNIT);
    const to = new THREE.Vector3(ev.to.x / UNIT, 0, ev.to.y / UNIT);
    // shooter: shot animation (the firing unit itself, otherwise the fighter at the firing position)
    const by = this.sim.entities.get(ev.by);
    const shooter = by && (by.kind === 'leader' || by.kind === 'soldier' || by.kind === 'hero') ? by.id : this.nearestFighter(ev.from.x, ev.from.y, ev.owner);
    if (shooter) {
      const m = (this.shotAt ??= new Map()), last = m.get(shooter), now = this.time ?? 0;
      m.set(shooter, { at: now, gap: last && now - last.at < 6 ? now - last.at : last?.gap ?? 0 });
    }
    // arrows leave at chest height – riders from the saddle
    const seat = shooter ? this.chars.records.get(shooter)?.variant?.seat ?? 0 : 0;
    from.y = this.terrain.heightAt(from.x, from.z) + (ev.kind === 'bolt' ? 2.6 : 0.6 + seat);
    if (by?.type === 'tower' && by.level === 2) {
      const m = towerMuzzle(to.x - from.x, to.z - from.z);
      from.set(from.x + m.x, from.y - 0.6 + m.y, from.z + m.z);
    }
    to.y = this.terrain.heightAt(to.x, to.z) + 0.4;
    const geo = ev.kind === 'ball' ? (this.ballGeo ??= new THREE.SphereGeometry(0.08, 8, 6)) : (this.arrowGeo ??= arrowGeometry());
    const m = new THREE.Mesh(geo, ev.kind === 'ball' ? mat(0x2a2a2e) : (this.arrowMat ??= new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8 })));
    m.position.copy(from); m.lookAt(to);
    m.castShadow = true;
    this.scene.add(m);
    const dist = from.distanceTo(to);
    (this.projectiles ??= []).push({ m, from, to, t: 0, dur: Math.max(0.15, dist / (ev.kind === 'ball' ? 16 : 22)), arc: ev.kind === 'ball' ? 0.25 + dist * 0.06 : 0.15 + dist * 0.05, kind: ev.kind, trail: 0 });
    if (ev.kind === 'ball') this.fx.smokePuff(from.x, from.y + 0.1, from.z, 0.3, 0.3);
    else if (ev.kind === 'bullet') this.fx.smokePuff(from.x, from.y + 0.35, from.z, 0.15, 0.18);
  }

  /**
   * Fighter at the firing position (for the shot animation). Searches in the simulation's search grid (sim.grid, only
   * read) instead of in all entities – in large battles there are hundreds of shots per second.
   */
  nearestFighter(px, py, owner) {
    let best = 0, bd = 400 * 400;
    const check = (e) => {
      if (e.owner !== owner || (e.kind !== 'leader' && e.kind !== 'soldier' && e.kind !== 'hero')) return;
      const d = (e.px - px) ** 2 + (e.py - py) ** 2;
      if (d < bd) { bd = d; best = e.id; }
    };
    const grid = this.sim.grid;
    if (!grid) { for (const e of this.sim.entities.values()) check(e); return best; }
    const C = COMBAT.gridCell * UNIT;
    for (let cy = Math.floor((py - 400) / C); cy <= Math.floor((py + 400) / C); cy++) {
      for (let cx = Math.floor((px - 400) / C); cx <= Math.floor((px + 400) / C); cx++) {
        const list = grid.get(cy * 4096 + cx);
        if (list) for (const e of list) check(e);
      }
    }
    return best;
  }

  addExplosion(x, z) {
    const m = new THREE.Mesh(this.boomGeo ??= new THREE.SphereGeometry(0.5, 12, 8), new THREE.MeshBasicMaterial({ color: 0xffb040, transparent: true, opacity: 0.85 }));
    m.position.set(x, this.terrain.heightAt(x, z) + 0.3, z);
    this.scene.add(m);
    (this.booms ??= []).push({ m, t: 0 });
    this.fx.explosion(x, this.terrain.heightAt(x, z), z);
  }

  updateEffects(dt) {
    const tmp = new THREE.Vector3();
    for (const p of this.projectiles ?? []) {
      p.t += dt / p.dur;
      const k = Math.min(1, p.t);
      tmp.copy(p.m.position);
      p.m.position.lerpVectors(p.from, p.to, k);
      p.m.position.y += Math.sin(k * Math.PI) * p.arc;
      // align to the flight direction
      if (k < 1) { const dir = p.m.position.clone().sub(tmp); if (dir.lengthSq() > 1e-8) p.m.lookAt(p.m.position.clone().add(dir)); }
      // trail
      p.trail += dt;
      if (p.trail > 0.016) { p.trail = 0; this.fx.trail(p.m.position.x, p.m.position.y, p.m.position.z, p.kind); }
      if (k >= 1) {
        this.scene.remove(p.m);
        if (p.kind === 'ball') this.fx.dust(p.to.x, p.to.y - 0.3, p.to.z, 6, 0.4, 0x8c7a5e);
      }
    }
    this.projectiles = (this.projectiles ?? []).filter((p) => p.t < 1);
    for (const b of this.booms ?? []) {
      b.t += dt * 2.5;
      b.m.scale.setScalar(1 + b.t * 3);
      b.m.material.opacity = Math.max(0, 0.85 * (1 - b.t));
      if (b.t >= 1) { this.scene.remove(b.m); b.m.material.dispose(); }
    }
    this.booms = (this.booms ?? []).filter((b) => b.t < 1);
    // ruins: smoke, sink after a while and disappear
    for (const r of this.ruins) {
      r.t += dt;
      if (r.t < 8 && Math.random() < dt * 4 * this.fx.density) this.fx.smokePuff(r.x + (Math.random() - 0.5) * r.w * 0.5, r.y + 0.5, r.z + (Math.random() - 0.5) * r.w * 0.5, 1, 0.4);
      if (r.t < 3 && Math.random() < dt * 10 * this.fx.density) this.fx.flame(r.x + (Math.random() - 0.5) * r.w * 0.4, r.y + 0.3, r.z + (Math.random() - 0.5) * r.w * 0.4, 0.3);
      const fade = Math.max(0, Math.min(1, (r.t - RUIN_TIME) / 2.5));
      if (fade > 0) {
        r.g.position.y = r.y - fade * 0.8;
        r.g.traverse((m) => { if (m.isMesh) m.material.opacity = 1 - fade; });
      }
      if (fade >= 1) { this.scene.remove(r.g); r.g.traverse((m) => { if (m.isMesh) m.material.dispose(); }); }
    }
    this.ruins = this.ruins.filter((r) => r.t < RUIN_TIME + 2.5);
    this.rain?.update(dt, this.camera.position, this.rig.target, this.rig.dist);
    this.updateSky(dt);
  }

  /**
   * Make weather visible: rain as falling streaks, winter with snow on terrain, trees, buildings and ice.
   * @param {string} state @param {boolean} [settle] change in the running game: snow on buildings fades in/out
   */
  applyWeather(state, settle = false) {
    this.rain?.dispose();
    this.rain = null;
    const snow = state === 'winter';
    // buildings: the snow settles and thaws over a few seconds when the weather changes in the running game
    this.snowTarget = snow ? 1 : 0;
    if (!settle) snowUniforms.uBldSnow.value = this.snowTarget;
    snowUniforms.uBldWet.value = state === 'rain' ? 1 : 0;
    snowUniforms.uLamp.value = LAMPS[state] ?? LAMPS.summer;
    this.weather = state;
    this.grid?.setSnow(snow);
    this.env.setMood(state);
    this.finish?.setMood(state);
    this.terrain.uniforms.uSnow.value = snow ? 1 : 0;
    // the ground soaks and dries slowly; puddles stay for a while after the rain, but never under snow
    this.wetTarget = state === 'rain' ? 1 : 0;
    const ground = this.terrain.uniforms;
    if (!settle || snow) ground.uWet.value = this.wetTarget;
    ground.uSkyHi.value.copy(this.env.skyUniforms.uZenith.value); ground.uSkyLo.value.copy(this.env.skyUniforms.uHorizon.value);
    setClouds(state, this.quality);
    this.skyLight = this.env.hemi.intensity;
    this.natureUniforms.uSnow.value = snow ? 1 : 0;
    markerUniforms.uSnow.value = snow ? 1 : 0;
    this.water.setWeather(state);
    // hide grass and flowers in winter
    for (const m of this.scatter ?? []) m.visible = snow ? m.userData.winter : true;
    this.setNatureSeason(snow);
    if (state !== 'summer') this.rain = new Rain(this.scene, this.quality, snow, (x, z) => { const y = this.terrain.surfaceAt(x, z); return y > this.terrain.surfaceY ? y : -99; });
  }

  /** What moves above the land: clouds, far lightning; the ground gets wet or dries. @param {number} dt seconds */
  updateSky(dt) {
    const u = this.terrain.uniforms;
    moveClouds(dt);
    u.uWet.value = settleWet(u.uWet.value, this.wetTarget ?? 0, dt);
    const flash = (this.lightning ??= new Lightning()).update(dt, this.weather === 'rain');
    u.uFlash.value = flash;
    if (this.skyLight) this.env.hemi.intensity = this.skyLight * (1 + LIGHTNING * flash);
  }

  // ---------- Bridges ----------

  /** Deck height of a bridge (rectangle in tiles): shore height at both ends. */
  bridgeDeckY(r) {
    const t = this.terrain, horiz = r.w >= r.h;
    const a = horiz ? t.heightAt(r.x - 0.5, r.y + r.h / 2) : t.heightAt(r.x + r.w / 2, r.y - 0.5);
    const b = horiz ? t.heightAt(r.x + r.w + 0.5, r.y + r.h / 2) : t.heightAt(r.x + r.w / 2, r.y + r.h + 0.5);
    return Math.max(t.waterLevelY + 0.25, Math.min(a, b) + 0.05);
  }

  /** Ground height for figures: on bridges the deck instead of the riverbed, in winter the ice. */
  groundY(x, z) {
    const h = this.terrain.heightAt(x, z);
    const m = this.sim.map, tx = Math.floor(x), tz = Math.floor(z);
    if (!m.inBounds(tx, tz)) return h;
    const f = m.flags[m.idx(tx, tz)];
    // on the ice, not on the ground of the lake below it
    if (!(f & BRIDGE)) return f & WATER && this.weather === 'winter' ? Math.max(h, this.terrain.surfaceY) : h;
    const b = this.sim.entities.get(m.owner[m.idx(tx, tz)]) ?? (this.sim.bridgeSites ?? []).find((s) => tx >= s.x && tz >= s.y && tx < s.x + s.w && tz < s.y + s.h);
    return Math.max(h, b ? this.bridgeDeckY(b) : this.terrain.waterLevelY + 0.25);
  }

  /** Click confirmation at a walk target. @param {number} x @param {number} z world coordinates (tiles) */
  orderMarker(x, z) { this.orderMarks.add(x, z); }

  /** Selection: rings under units, frames around buildings, health bars for selected buildings. */
  syncSelection(selected) {
    const t = this.time ?? 0;
    const pulse = 0.85 + Math.sin(t * 5) * 0.15;
    for (const id of selected) {
      const e = this.sim.entities.get(id);
      if (!e) continue;
      if (e.kind === 'building') {
        const g = this.buildings.get(id);
        const y = g ? g.position.y : this.terrain.rectHeight(e.x, e.y, e.w, e.h);
        this.marks.rect(e.x + e.w / 2, y + 0.06, e.y + e.h / 2, e.w + 0.2, e.h + 0.2, 0xfff2b0, 0.95 * pulse, 0.09);
        const maxHp = BUILDINGS[e.type]?.levels[e.level]?.hp ?? e.hp;
        if (e.done) this.bars.add(e.x + e.w / 2, y + (g?.userData.height ?? 2.5) + 0.45, e.y + e.h / 2, e.hp / maxHp, 64, 8);
        continue;
      }
      const ids = e.kind === 'leader' ? [e.id, ...e.soldiers] : [e.id];
      for (const k of ids) {
        const r = this.chars.records.get(k);
        if (!r || !r.visible) continue;
        const big = r.variant?.attach.length ? 0.5 : 0.32;
        // fit the ring to the slope (slope from the height field over the ring diameter)
        const px = r.position.x, pz = r.position.z, hf = this.terrain;
        const sx = (hf.heightAt(px + big, pz) - hf.heightAt(px - big, pz)) / (2 * big);
        const sz = (hf.heightAt(px, pz + big) - hf.heightAt(px, pz - big)) / (2 * big);
        const gy = Math.max(r.position.y, hf.heightAt(px, pz));
        this.marks.ring(px, gy + 0.05, pz, big, k === e.id ? 0xfff2b0 : 0xe8dca0, k === e.id ? pulse : 0.7, 0.05, 0.4, sx, sz);
      }
    }
  }

  syncGhost(ghost) {
    const key = ghost ? `${ghost.type}:${ghost.w ?? ''}x${ghost.h ?? ''}` : '';
    if (key !== this.ghostKey) {
      if (this.ghost) this.scene.remove(this.ghost);
      this.ghost = null;
      this.ghostKey = key;
      if (ghost) {
        const def = BUILDINGS[ghost.type];
        const gw = ghost.w ?? def.w, gh = ghost.h ?? def.h;
        const g = buildingModel(ghost.type, gw, gh, 0, 0);
        g.traverse((m) => {
          if (m.isMesh) { m.material = cloneMaterial(m.material); m.material.transparent = true; m.material.opacity = 0.55; m.castShadow = false; }
        });
        const pad = new THREE.Mesh(new THREE.PlaneGeometry(gw, gh).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.45 }));
        pad.name = 'pad'; pad.position.y = 0.08; g.add(pad);
        this.ghost = g;
        this.scene.add(g);
      }
    }
    if (ghost && this.ghost) {
      const def = BUILDINGS[ghost.type];
      const gw = ghost.w ?? def.w, gh = ghost.h ?? def.h;
      // Building on a slope: ghost stands on the future plane; green = flat, yellow = will be levelled, red = not possible.
      // bridge: deck height between the banks (is not levelled)
      const lvl = ghost.slope?.state;
      const y = ghost.type === 'bridge' ? this.bridgeDeckY({ x: ghost.x, y: ghost.y, w: gw, h: gh })
        : ghost.valid && ghost.slope ? this.terrain.padY(ghost.slope.target) : this.terrain.rectHeight(ghost.x, ghost.y, gw, gh);
      this.ghost.position.set(ghost.x + gw / 2, y, ghost.y + gh / 2);
      const pad = this.ghost.getObjectByName('pad');
      pad.material.color.setHex(!ghost.valid ? 0xe5484d : lvl === 'level' ? 0xf4bd4f : 0x4cd964);
      pad.position.y = lvl === 'level' && ghost.valid ? 0.03 : 0.08;
    }
  }

  // ---------- Picking ----------

  /** Ground point under a screen position. @returns {{x:number,z:number}|null} */
  pickGround(clientX, clientY) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(ndc, this.camera);
    // let the ray run over the height field (faster than a raycast against the fine mesh)
    const { origin, direction } = this.raycaster.ray;
    const t = this.terrain;
    const above = (d) => origin.y + direction.y * d - t.surfaceAt(origin.x + direction.x * d, origin.z + direction.z * d);
    let prev = 0, step = 0.35;
    if (above(0) < 0) return null;
    for (let d = step; d < 700; d += step) {
      if (above(d) <= 0) {
        let lo = prev, hi = d;
        for (let i = 0; i < 18; i++) { const mid = (lo + hi) / 2; if (above(mid) > 0) lo = mid; else hi = mid; }
        return { x: origin.x + direction.x * hi, z: origin.z + direction.z * hi };
      }
      prev = d;
      step = Math.min(2, step * 1.04);
    }
    return null;
  }

  /**
   * Entity under a screen position. Figures are instanced: selection via the screen distance
   * to the body (capsule from foot and head point, `pickFigure` in pick.js: only drawn figures on screen,
   * pick radius limited); buildings and small stuff via raycast. The closer one wins.
   */
  pickEntity(clientX, clientY) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(ndc, this.camera);
    // last seen buildings in fog are not selectable (otherwise they would reveal the current state)
    const objs = [...this.units.values(), ...[...this.buildings.values()].filter((g) => !g.userData.ghost), ...(this.levelModels?.objects() ?? [])];
    // only visible things (invisible meshes are also hit by the raycaster otherwise)
    const hit = this.raycaster.intersectObjects(objs, true).find((h) => shownInScene(h.object));
    const view = { width: rect.width, height: rect.height, touch: !!matchMedia?.('(pointer: coarse)').matches };
    const a = new THREE.Vector3(), b = new THREE.Vector3();
    // foot and head point of every figure drawn in this frame (drawn position including offset)
    const figures = function* (chars, camera) {
      for (const r of chars.records.values()) {
        if (!r.visible || r.dying || r.lod.level < 0) continue;
        a.copy(r.position).project(camera);
        b.copy(r.position); b.y += 0.95 + (r.variant?.seat ?? 0);
        b.project(camera);
        yield {
          r, drawn: r.meshLvl >= 0, az: a.z, bz: b.z,
          ax: (a.x + 1) / 2 * rect.width, ay: (1 - a.y) / 2 * rect.height,
          bx: (b.x + 1) / 2 * rect.width, by: (1 - b.y) / 2 * rect.height,
        };
      }
    };
    const best = pickFigure(figures(this.chars, this.camera), clientX - rect.left, clientY - rect.top, view);
    if (best && (!hit || best.az <= new THREE.Vector3().copy(hit.point).project(this.camera).z)) {
      // at a work place inside the plot: the click means the building (the worker counts as inside, cannot be attacked)
      if (best.r.workplace) return best.r.workplace;
      const e = this.sim.entities.get(best.r.id);
      return e?.kind === 'soldier' ? e.leader : best.r.id;
    }
    return hit ? hit.object.userData.entity ?? null : null;
  }

  /**
   * Last seen enemy building (fog) under a screen position: centre in tiles
   * for an attack move, or null.
   */
  pickGhost(clientX, clientY) {
    const ghosts = [...this.buildings.values()].filter((g) => g.userData.ghost);
    if (!ghosts.length) return null;
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    this.raycaster.setFromCamera(ndc, this.camera);
    const hit = this.raycaster.intersectObjects(ghosts, true)[0];
    let o = hit?.object;
    while (o && !o.userData.rect) o = o.parent;
    const r = o?.userData.rect;
    return r ? { x: r.x + r.w / 2, y: r.y + r.h / 2, id: o.userData.entity ?? null } : null;
  }

  /** World point in screen coordinates. */
  project(x, y, z) {
    const v = new THREE.Vector3(x, y, z).project(this.camera);
    const rect = this.renderer.domElement.getBoundingClientRect();
    // behind: behind the camera (z > 1) or between the camera and the near clipping plane (z < −1, huge coordinates)
    return { x: rect.left + ((v.x + 1) / 2) * rect.width, y: rect.top + ((1 - v.y) / 2) * rect.height, behind: !inDepth(v.z) };
  }
}

/** Object visible together with all its parents? */
function shownInScene(o) { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; }

/**
 * Muzzle of the cannon tower that faces the target: four guns look over the parapet, one to each side.
 * @param {number} dx @param {number} dz direction to the target @returns {{x: number, y: number, z: number}} tiles from the centre of the plot
 */
export function towerMuzzle(dx, dz) {
  const R = 1.0, y = 3.75;
  return Math.abs(dx) > Math.abs(dz) ? { x: Math.sign(dx) * R, y, z: 0 } : { x: 0, y, z: (Math.sign(dz) || 1) * R };
}

/** Time after which a ruin (without simulation ruin) begins to fade (seconds). */
const RUIN_TIME = 14;

/** Chimney positions per building type: x/z relative to half the footprint, y relative to house height (models without own places, buildingEffects.js). */
const CHIMNEY = {
  brickworks: [0.45, 0.95, 0.4], alchemist: [0.35, 0.95, -0.4], residence: [0.12, 1.0, -0.05],
  bank: [-0.3, 0.95, -0.3], villageCenter: [0.3, 0.9, -0.4], foundry: [0.5, 0.95, -0.4], headquarters: [0.15, 0.85, 0.1],
  sawmill: [-0.3, 0.9, -0.4], stonemason: [0.3, 0.95, -0.3], university: [-0.3, 0.95, -0.2], farm: [-0.45, 0.9, -0.2],
};

/** Arrow with tip and fletching (corners coloured). */
/**
 * Seconds per shot of a shooter: the measured gap between its last two shots (follows the game speed), before that
 * the unit's cooldown (ticks of 100 ms).
 * @param {{ at: number, gap: number }} shot @param {number} [cooldown]
 */
export function shotCycle(shot, cooldown) {
  return shot.gap > 0.3 ? shot.gap : (cooldown ?? 20) / 10;
}

function arrowGeometry() {
  const parts = [];
  const shaft = new THREE.CylinderGeometry(0.012, 0.012, 0.42, 4).rotateX(Math.PI / 2);
  const tip = new THREE.ConeGeometry(0.03, 0.08, 4).rotateX(Math.PI / 2).translate(0, 0, 0.25);
  const fl = new THREE.BoxGeometry(0.06, 0.004, 0.08).translate(0, 0, -0.18);
  const fl2 = new THREE.BoxGeometry(0.004, 0.06, 0.08).translate(0, 0, -0.18);
  for (const [g, c] of [[shaft, 0x8a6a42], [tip, 0x9aa0a8], [fl, 0xe8e2d4], [fl2, 0xe8e2d4]]) {
    const n = g.index ? g.toNonIndexed() : g;
    const col = new Float32Array(n.attributes.position.count * 3);
    const cc = new THREE.Color(c);
    for (let i = 0; i < col.length; i += 3) { col[i] = cc.r; col[i + 1] = cc.g; col[i + 2] = cc.b; }
    n.setAttribute('color', new THREE.BufferAttribute(col, 3));
    n.deleteAttribute('uv');
    parts.push(n);
  }
  return mergeGeometries(parts);
}

/**
 * Procedural figures (fallback without models) for the figure system.
 * Keys as in the manifest: 'serf', 'worker', 'sword', 'sword:leader', 'heavyCav', 'cannon', 'hero:nelia', 'horse' …
 */
function proceduralFigures() {
  const TEAM = 0xff00ff, TINT = 0x00ffff; // detection colours for the masks
  const swapColors = (g, from, to) => g.traverse((m) => { if (m.isMesh && m.material.color?.getHex() === from) m.material = mat(to); });
  const fig = (make, opts = {}) => (kind) => {
    const g = make(kind);
    // mark colour of player 0 (with colour choice) as mask
    swapColors(g, playerHex(0), TEAM);
    // own model is still loading (cannon): then bake anew
    const pending = g.userData.pendingAsset ? () => hasAsset(g.userData.pendingAsset) : undefined;
    return { group: g, team: TEAM, tint: opts.tint ? TINT : undefined, tintDefault: opts.tintDefault, saddle: opts.saddle, radius: opts.radius ?? 0.3, pending };
  };
  const unit = (line) => fig((kind) => unitModel(line, 0, kind.endsWith(':leader'), { figure: true }), { radius: line.endsWith('Cav') ? 0.5 : line === 'cannon' ? 0.5 : 0.3 });
  const out = {
    serf: fig(() => serfModel(0), {}),
    worker: fig(() => { const g = serfModel(0, TINT); g.userData.tool.visible = false; return g; }, { tint: true, tintDefault: 0xc39a5e }),
    horse: fig(() => { const h = horseModel(0x8a6a4a, 0, 1); const g = new THREE.Group(); g.add(h); g.userData = { horse: h, horseLegs: h.userData.legs }; return g; }, { saddle: 0.62, radius: 0.5 }),
  };
  for (const line of ['sword', 'spear', 'bow', 'lightCav', 'heavyCav', 'cannon']) out[line] = unit(line);
  for (const hero of HERO_IDS) out['hero:' + hero] = fig(() => heroModel(hero, 0), {});
  out.hero = out['hero:nelia'];
  return out;
}

/** Marker of a free bridge site: posts at both banks, weak board above. */
function bridgeSiteMarker(s, deckY) {
  const g = new THREE.Group();
  const horiz = s.w >= s.h, len = Math.max(s.w, s.h), wid = Math.min(s.w, s.h);
  const post = new THREE.CylinderGeometry(0.06, 0.07, 0.7, 6).translate(0, 0.35, 0);
  const pm = mat(0x6a4a2a);
  for (const end of [-1, 1]) for (const side of [-1, 1]) {
    const m = new THREE.Mesh(post, pm);
    const a = end * (len / 2 + 0.35), b = side * (wid / 2 - 0.2);
    m.position.set(horiz ? a : b, -0.1, horiz ? b : a);
    g.add(m);
  }
  const plank = new THREE.Mesh(new THREE.PlaneGeometry(horiz ? len : wid - 0.3, horiz ? wid - 0.3 : len).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0xe8d29a, transparent: true, opacity: 0.22, depthWrite: false }));
  plank.position.y = 0.02;
  g.add(plank);
  g.position.set(s.x + s.w / 2, deckY, s.y + s.h / 2);
  return g;
}

/**
 * Fire spots of a building: places on the roof and at the walls (from the ID, so that they stay on rebuild).
 * @param {number} id @param {number} w @param {number} h @param {number} H building height
 */
export function fireSpots(id, w, h, H) {
  let x = (id * 2654435761) >>> 0;
  const r = () => { x = (x * 1664525 + 1013904223) >>> 0; return x / 4294967296; };
  const out = [];
  // order = spread: first roof, then a window, then more roof …
  for (const roof of [true, false, true, true, false, true]) {
    const a = r() * Math.PI * 2;
    out.push(roof
      ? { x: (r() - 0.5) * w * 0.6, y: H * (0.7 + r() * 0.2), z: (r() - 0.5) * h * 0.6, roof: true }
      : { x: Math.cos(a) * w * 0.36, y: H * (0.25 + r() * 0.3), z: Math.sin(a) * h * 0.36, roof: false });
  }
  return out;
}

const fireRay = new THREE.Raycaster();
/** Put roof spots onto the roof surface, wall spots onto the outer wall of the model. */
const DOWN = new THREE.Vector3(0, -1, 0);
/**
 * Put roof fire spots onto the actual roof surface of the model (ray from above); wall spots stay.
 * @param {THREE.Object3D} g building group (origin centre of the footprint) @param {ReturnType<typeof fireSpots>} spots
 */
function roofOnModel(g, spots) {
  // finest LOD level (lod0), otherwise the whole body
  const body = g.getObjectByName('lod0') ?? g.getObjectByName('body') ?? g;
  g.updateMatrixWorld(true);
  const meshes = [];
  body.traverse((o) => { if (o.isMesh) meshes.push(o); });
  if (!meshes.length) return spots;
  const top = new THREE.Box3().setFromObject(body).max.y + 1;
  return spots.map((sp) => {
    if (sp.roof) {
      fireRay.set(new THREE.Vector3(g.position.x + sp.x, top, g.position.z + sp.z), DOWN);
      const hit = fireRay.intersectObjects(meshes, false)[0];
      return hit ? { ...sp, y: hit.point.y - g.position.y + 0.05 } : sp;
    }
    // wall: horizontally from outside towards the centre, flame just in front of the wall (flames out of the window)
    const out = new THREE.Vector3(sp.x, 0, sp.z).normalize();
    const from = new THREE.Vector3(g.position.x + out.x * 6, g.position.y + sp.y, g.position.z + out.z * 6);
    fireRay.set(from, out.clone().negate());
    const hit = fireRay.intersectObjects(meshes, false)[0];
    if (!hit) return sp;
    return { ...sp, x: hit.point.x - g.position.x + out.x * 0.08, z: hit.point.z - g.position.z + out.z * 0.08 };
  });
}

/**
 * Make damage visible: darker (charred) and orange flickering fire glow. Materials are only copied at the
 * first damage per building (shared model materials stay untouched).
 * @param {THREE.Object3D} g @param {number} char 0…1 @param {boolean} burning @param {number} time
 */
const SOOT = new THREE.Color(0x2a2522);
function scorch(g, char, burning, time) {
  const st = g.userData.scorch;
  if (!st && char <= 0) return;
  if (!st) {
    const mats = [];
    g.traverse((o) => {
      if (!o.isMesh || !o.material?.color) return;
      const src = o.material;
      o.material = cloneMaterial(src);
      mats.push({ m: o.material, c: o.material.color.clone(), e: o.material.emissive?.clone() });
    });
    g.userData.scorch = { mats, last: -1 };
  }
  const s = g.userData.scorch;
  const glow = burning ? 0.05 + 0.035 * Math.sin(time * 9 + g.id) + 0.02 * Math.sin(time * 23) : 0;
  const key = Math.round(char * 50) + (burning ? Math.round(glow * 100) * 100 : 0);
  if (key === s.last) return;
  s.last = key;
  // charred: darker and desaturated (towards soot)
  const dark = 1 - char * 0.6;
  for (const { m, c, e } of s.mats) {
    m.color.copy(c).lerp(SOOT, char * 0.35).multiplyScalar(dark);
    setSnowMelt(m, char * 1.5); // the fire thaws the roof
    if (m.emissive) { m.emissive.copy(e ?? new THREE.Color(0)); if (glow > 0) m.emissive.add(new THREE.Color(0xff5a10).multiplyScalar(glow)); }
  }
}
