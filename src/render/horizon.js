// The distance: haze that layers the land, and the sea that goes on beyond the border of the terrain. The player's camera looks
// down by at least 26° from far away (CameraRig PITCH_MIN), so what closes the picture there is the sea, not the sky; the
// horizon itself only shows close to the ground, as a narrow band that takes the colour of the haze (environment.js).
//
// The haze sits in the one place where every material mixes it in (shader chunk fog_fragment), so ground, trees, houses, figures
// and water vanish alike. It comes after the fog of war (fog.js) and covers it, it never uncovers anything.

import * as THREE from 'three';

/** Share of the haze at a way through it, t = 0 (Fog.near) … 1 (Fog.far): soon noticeable, then slowly towards all. The shader does the same. */
export const hazeAt = (t) => { const x = Math.max(0, Math.min(1, t)); return x * x * (3 - 2 * x) * 0.35 + x * (2 - x) * 0.65 * Math.min(1, x / 0.12); };

const FACTOR = 'float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );';
const MIX = 'gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );';
/** Thin haze is the blue of the air in front of dark woods, thick haze the pale colour of the horizon. */
const AIR = [0.72, 0.9, 1.06];

/** Put the haze into the chunk of three.js, once, before any material is compiled. @returns {boolean} found the place */
export function installHaze(chunks = THREE.ShaderChunk) {
  if (chunks.fog_fragment.includes('kHazeT')) return true;
  if (!chunks.fog_fragment.includes(FACTOR) || !chunks.fog_fragment.includes(MIX)) return false;
  chunks.fog_fragment = chunks.fog_fragment
    .replace(FACTOR, `float kHazeT = clamp( ( vFogDepth - fogNear ) / ( fogFar - fogNear ), 0.0, 1.0 );
		float fogFactor = kHazeT * kHazeT * ( 3.0 - 2.0 * kHazeT ) * 0.35 + kHazeT * ( 2.0 - kHazeT ) * 0.65 * min( 1.0, kHazeT / 0.12 );`)
    .replace(MIX, `gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor * mix( vec3( ${AIR.join(', ')} ), vec3( 1.0 ), smoothstep( 0.1, 0.8, fogFactor ) ), fogFactor );`);
  return true;
}
installHaze();

/** How far the sea reaches beyond the map (tiles): there the haze is complete in every weather. */
export const SEA_REACH = 420;

/**
 * The open sea around the water plane (which ends 30 tiles beyond the terrain): four strips in one mesh with the material of the water,
 * whose field map goes on as deep water beyond its edge.
 */
export class FarSea {
  /** @param {THREE.Material} material of the water @param {{ M: number, W: number, H: number }} field its area: border, size in tiles @param {number} y */
  constructor(material, { M, W, H }, y) {
    // half a tile over the edge of the plane: its many points and the few of the strips would leave cracks (the sea is opaque there)
    const x0 = 0.5 - M, z0 = 0.5 - M, x1 = W - M - 0.5, z1 = H - M - 0.5, a = x0 - SEA_REACH, b = z0 - SEA_REACH, c = x1 + SEA_REACH, d = z1 + SEA_REACH;
    /** Strips: x0, z0, x1, z1 */
    this.strips = [[a, b, c, z0], [a, z1, c, d], [a, z0, x0, z1], [x1, z0, c, z1]];
    const pos = [], normal = [], index = [];
    this.strips.forEach(([p, q, r, s], i) => {
      pos.push(p, 0, q, r, 0, q, p, 0, s, r, 0, s);
      for (let k = 0; k < 4; k++) normal.push(0, 1, 0);
      index.push(...[0, 2, 1, 1, 2, 3].map((k) => k + i * 4));
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
    g.setIndex(index);
    this.boxes = this.strips.map(([p, q, r, s]) => new THREE.Box3(new THREE.Vector3(p, y - 0.1, q), new THREE.Vector3(r, y + 0.1, s)));
    this.mesh = new THREE.Mesh(g, material);
    this.mesh.name = 'sea-far';
    this.mesh.position.y = y;
    this.mesh.renderOrder = 2;
    this.mesh.frustumCulled = false; // see update()
  }

  /** One draw call, and only while a strip is in the picture. @param {THREE.Frustum} frustum */
  update(frustum) { this.mesh.visible = this.boxes.some((b) => frustum.intersectsBox(b)); }

  dispose() { this.mesh.geometry.dispose(); }
}

/**
 * Can the sky be seen at all? From above the sea fills the picture up to its upper edge; then the dome need not be drawn.
 * @param {THREE.PerspectiveCamera} camera @param {number} seaY height of the water
 */
export function skyInView(camera, seaY) {
  // lowest slope among the rays through the upper corners and the middle of the upper edge
  let flattest = -Infinity;
  for (const x of [-1, 0, 1]) { const d = ray.set(x, 1, 0.5).unproject(camera).sub(camera.position).normalize(); flattest = Math.max(flattest, d.y); }
  // way to the water along that ray, over the ground
  return flattest > -0.02 || (camera.position.y - seaY) * Math.sqrt(1 - flattest * flattest) / -flattest > SEA_REACH - 60;
}
const ray = new THREE.Vector3();
