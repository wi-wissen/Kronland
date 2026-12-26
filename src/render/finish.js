// Finish of the picture: soft shade in corners, glow of fire and lit windows, a mood of colours per weather. The scene is
// drawn into a picture with depth, a few full-screen steps follow. Each part can be switched off on its own (quality.js,
// ?finish=0 or ?finish=shade,glow,tone); without any of them the renderer draws straight to the screen (level "low").

import * as THREE from 'three';
import { BRIGHT, LAST, PREPARE, SHADE, SMOOTH, SPREAD, VERT } from './finishShaders.js';

export const PARTS = ['shade', 'glow', 'tone'];

/** @typedef {{ shade: number, glow: number, tone: number }} FinishParts shade: 1 full size, 0.5 half the size, 0 off */

/**
 * Parts to draw: those of the graphics level, narrowed by the address.
 * @param {{ finish?: FinishParts|null }} quality @param {string|null} [wish] value of ?finish=
 * @returns {FinishParts|null} null: none, draw straight to the screen
 */
export function finishParts(quality, wish = new URLSearchParams(globalThis.location?.search ?? '').get('finish')) {
  if (!quality.finish) return null;
  const on = wish === null ? PARTS : wish.split(',');
  const parts = /** @type {any} */ (Object.fromEntries(PARTS.map((k) => [k, on.includes(k) ? quality.finish[k] : 0])));
  return PARTS.some((k) => parts[k]) ? parts : null;
}

/**
 * Mood of the colours per weather. shadeTint: colour of full shade; keep: how far bright spots stay free of it;
 * glow: strength per colour, shine: what counts as a light (warm, white); lights/darks: tint; tone: richness, contrast.
 */
export const FINISH_MOODS = {
  summer: { shadeTint: [0.30, 0.20, 0.22], keep: 0.55, glow: [0.55, 0.40, 0.22], shine: [0.35, 0.2], lights: [1.045, 1.01, 0.95], darks: [0.95, 0.985, 1.08], tone: [1.06, 0.22] },
  rain: { shadeTint: [0.22, 0.24, 0.30], keep: 0.5, glow: [3.0, 1.7, 0.6], shine: [1.6, 0], lights: [0.99, 1.01, 1.03], darks: [0.92, 0.99, 1.10], tone: [1.0, 0.26] },
  winter: { shadeTint: [0.30, 0.36, 0.52], keep: 0.15, glow: [1.8, 1.05, 0.42], shine: [1.3, 0], lights: [1.005, 1.0, 0.99], darks: [0.93, 0.98, 1.10], tone: [1.08, 0.14] },
};

/** Distance (tiles) up to which corners have shade; above this many pixels the shade is drawn at half the size. */
const REACH = 400, MOST = 2_600_000;
/** Seconds between two looks for new materials. */
const LOOK = 1;
/** Alpha of thin things, see finishShaders.js. */
export const THIN = 0.5;

/** Materials that write their share into the alpha already. */
const marked = new WeakSet();

/**
 * Colour as before, and into the alpha who takes part in the shade of corners. Changes only how the graphics card mixes.
 * @param {any} m @returns {boolean} changed
 */
export function markMaterial(m) {
  if (!m || marked.has(m)) return false;
  const from = (src, dst, a, da) => Object.assign(m, { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: src, blendDst: dst, blendSrcAlpha: a, blendDstAlpha: da });
  if (m.userData.thin && !m.transparent) {
    from(THREE.OneFactor, THREE.ZeroFactor, THREE.ConstantAlphaFactor, THREE.ZeroFactor).blendAlpha = THIN;
  } else if (m.transparent && !m.premultipliedAlpha) {
    // smoke, bars, water: what they cover is hidden, and so is its shade
    if (m.blending === THREE.NormalBlending) from(THREE.SrcAlphaFactor, THREE.OneMinusSrcAlphaFactor, THREE.ZeroFactor, THREE.OneMinusSrcAlphaFactor);
    else if (m.blending === THREE.AdditiveBlending) from(THREE.SrcAlphaFactor, THREE.OneFactor, THREE.ZeroFactor, THREE.OneMinusSrcAlphaFactor);
    else return false;
  } else return false;
  marked.add(m);
  return true;
}

export class Finish {
  /** @param {THREE.WebGLRenderer} renderer @param {FinishParts} parts @param {boolean} smooth soft edges */
  constructor(renderer, parts, smooth) {
    this.renderer = renderer;
    this.parts = parts;
    this.smoothEdges = smooth;
    this.looked = -Infinity;
    /** @type {THREE.WebGLRenderTarget[]} */
    this.targets = [];
    /** @type {THREE.ShaderMaterial[]} */
    this.materials = [];
    const rt = (o = {}) => { const t = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, ...o }); this.targets.push(t); return t; };
    const near = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
    const main = this.main = rt({ depthBuffer: true, samples: smooth ? 4 : 0 });
    main.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    // The scene keeps tone mapping and colour space exactly as on the screen, so all programs stay the same (three.js does
    // that for targets with this flag). RGBA8 by name: otherwise storage with and without samples differs and all is black.
    /** @type {any} */ (main).isXRRenderTarget = true;
    main.texture.colorSpace = THREE.SRGBColorSpace;
    /** @type {any} */ (main.texture).internalFormat = 'RGBA8';

    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
    this.quad.frustumCulled = false;
    this.flat = new THREE.Scene();
    this.flat.add(this.quad);
    this.eye = new THREE.Camera();
    const v = (value) => ({ value }), v2 = () => v(new THREE.Vector2()), v3 = () => v(new THREE.Vector3()), pic = (t) => v(t.texture);
    /** @type {Record<string, { value: any }>} */
    const U = this.uniforms = {
      tScene: pic(main), tDepth: v(main.depthTexture), tNear: v(null), tShade: v(null), tGlow: v(null),
      uNearFar: v2(), uTan: v2(), uPx: v2(), uFull: v2(), uStep: v(1), uHaze: v2(), uUp: v3(), uReach: v(REACH), uKeep: v(0),
      uShadeTint: v3(), uGlow: v3(), uLights: v3(), uDarks: v3(), uTone: v2(), uShine: v2(),
    };
    const mat = (fragmentShader, uniforms = U, defines = {}) => {
      const m = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader, uniforms, defines, depthTest: false, depthWrite: false, toneMapped: false });
      this.materials.push(m);
      return m;
    };
    if (parts.shade) {
      this.near = rt(near); this.raw = rt(near); this.soft = rt(near);
      U.tNear.value = this.near.texture; U.tShade.value = this.soft.texture;
      this.prepare = mat(PREPARE);
      this.shade = mat(SHADE, U, { TAPS: parts.shade === 1 ? 14 : 9 });
      this.smooth = mat(SMOOTH, { ...U, tShade: pic(this.raw) });
    }
    if (parts.glow) {
      this.small = rt(); this.halo = [rt(), rt()];
      U.tGlow.value = this.halo[1].texture;
      this.bright = mat(BRIGHT, { ...U, tFrom: pic(main), uPx: v2() });
      this.across = mat(SPREAD, { tFrom: pic(this.small), uDir: v2() });
      this.along = mat(SPREAD, { tFrom: pic(this.halo[0]), uDir: v2() });
    }
    this.last = mat(LAST, U, { ...(parts.shade && { SHADE: '' }), ...(parts.glow && { GLOW: '' }), ...(parts.tone && { TONE: '' }) });
    this.setMood('summer');
    // the numbers are those of the whole picture, not of the last step
    renderer.info.autoReset = false;
  }

  /** @param {string} state weather */
  setMood(state) {
    const m = FINISH_MOODS[state] ?? FINISH_MOODS.summer, U = this.uniforms;
    for (const [u, k] of [['uShadeTint', 'shadeTint'], ['uGlow', 'glow'], ['uLights', 'lights'], ['uDarks', 'darks'], ['uTone', 'tone'], ['uShine', 'shine']]) U[u].value.fromArray(m[k]);
    U.uKeep.value = m.keep;
  }

  resize() {
    const s = this.renderer.getDrawingBufferSize(new THREE.Vector2());
    if (s.x === this.main.width && s.y === this.main.height) return;
    const part = (n) => [Math.max(1, Math.ceil(s.x / n)), Math.max(1, Math.ceil(s.y / n))];
    this.main.setSize(s.x, s.y);
    if (this.near) {
      const step = this.parts.shade === 1 && s.x * s.y <= MOST ? 1 : 2, [w, h] = part(step);
      this.uniforms.uStep.value = step;
      this.uniforms.uFull.value.set(1 / s.x, 1 / s.y);
      for (const t of [this.near, this.raw, this.soft]) t.setSize(w, h);
      this.uniforms.uPx.value.set(1 / w, 1 / h);
    }
    if (this.halo) {
      const [w, h] = part(4), [x, y] = part(8);
      this.small.setSize(w, h);
      for (const t of this.halo) t.setSize(x, y);
      this.bright.uniforms.uPx.value.set(1 / s.x, 1 / s.y);
      this.across.uniforms.uDir.value.set(1 / x, 0);
      this.along.uniforms.uDir.value.set(0, 1 / y);
    }
  }

  /** Materials come with houses, figures and effects. @param {THREE.Object3D} scene @param {number} [now] seconds */
  look(scene, now = performance.now() / 1000) {
    if (!this.near || now - this.looked < LOOK) return;
    this.looked = now;
    scene.traverse((o) => {
      const { material } = /** @type {any} */ (o);
      if (Array.isArray(material)) material.forEach(markMaterial); else if (material) markMaterial(material);
    });
  }

  pass(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.flat, this.eye);
  }

  /** @param {THREE.Scene} scene @param {THREE.PerspectiveCamera} camera */
  render(scene, camera) {
    const { renderer: r, uniforms: U } = this;
    this.look(scene);
    this.resize();
    r.info.reset();
    const t = Math.tan((camera.fov * Math.PI) / 360), fog = /** @type {THREE.Fog|null} */ (scene.fog);
    U.uNearFar.value.set(camera.near, camera.far);
    U.uTan.value.set(t * camera.aspect, t);
    // shade ends where the haze takes over
    U.uHaze.value.set((fog?.near ?? 100) * 0.9, (fog?.far ?? 300) * 0.7);
    r.setRenderTarget(this.main);
    r.render(scene, camera);
    U.uUp.value.set(0, 1, 0).transformDirection(camera.matrixWorldInverse);
    U.uUp.value.z *= -1; // here z grows away from the eye
    if (this.near) { this.pass(this.prepare, this.near); this.pass(this.shade, this.raw); this.pass(this.smooth, this.soft); }
    if (this.halo) { this.pass(this.bright, this.small); this.pass(this.across, this.halo[0]); this.pass(this.along, this.halo[1]); }
    this.pass(this.last, null);
  }

  dispose() {
    for (const t of this.targets) { t.depthTexture?.dispose(); t.dispose(); }
    for (const m of this.materials) m.dispose();
    this.quad.geometry.dispose();
    this.renderer.info.autoReset = true;
  }
}
