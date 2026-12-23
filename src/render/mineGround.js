// Ground around mines (rendering only): real holes for pits and hills for the mines above ground.
//
// The terrain mesh is too coarse for both (one or two points per tile). Where a hill rises or a pit opens, its triangles
// are therefore taken out tile by tile and replaced by a finer piece of ground with the same material and the same
// weights – fog, snow, tracks and season come with the material. Terrain.heightAt() asks this module for the additional
// height, so figures, trees, selection and picking stand on the hill as well. Simulation, walkability and heights of the
// map stay as they are.
//   hills: hillShape.js – around every quarry and iron shaft, built on or not; they give way to neighbouring buildings
//   pits:  buildingData/<model>.pit.json – outline of the hole in tiles from the centre of the plot

import * as THREE from 'three';
import { HILLS, HILL_REACH, SHAFT, hillLift, hillProps, smooth, vnoise } from './hillShape.js';
import { ChunkedInstances } from './lod.js';
import { patchFog } from './fog.js';
import { WATER } from '../sim/map.js';
import { padHeight } from '../sim/systems/terrain.js';

/** Height below which a hill does not count (world units). */
const EPS = 0.002;
const KEY = 4096, OFF = 512;
const tileKey = (x, z) => (z + OFF) * KEY + x + OFF;

/**
 * Additional heights on a fine grid, per tile. `n` steps per tile; shared border points have the same value in both tiles.
 */
export class Relief {
  /** @param {(x: number, z: number) => number} base height of the ground without hills @param {number} n */
  constructor(base, n) {
    this.base = base; this.n = n;
    /** @type {any[]} */
    this.sites = [];
    /** @type {Map<number, { x: number, z: number, site: any, h: Float32Array }>} */
    this.tiles = new Map();
  }

  /** Tiles a site can change. */
  static area(s) { return { x: s.x - HILL_REACH, y: s.y - HILL_REACH, w: SHAFT + 2 * HILL_REACH, h: SHAFT + HILL_REACH + 2 }; }

  /** Rise at any place from all sites (the highest counts). */
  lift(x, z, sites = this.sites) {
    const base = this.base(x, z);
    let top = 0;
    for (const s of sites) { const v = hillLift(s, x, z, base); if (v > top) top = v; }
    return top;
  }

  /** Recompute the tiles in the rectangle (tiles). */
  rebuild(x0, z0, w, h) {
    const n = this.n, m = n + 1;
    const near = this.sites.filter((s) => { const a = Relief.area(s); return a.x < x0 + w && x0 < a.x + a.w && a.y < z0 + h && z0 < a.y + a.h; });
    for (let z = z0; z < z0 + h; z++) for (let x = x0; x < x0 + w; x++) {
      const key = tileKey(x, z);
      const own = near.filter((s) => { const a = Relief.area(s); return x >= a.x && x < a.x + a.w && z >= a.y && z < a.y + a.h; });
      this.tiles.delete(key);
      if (!own.length) continue;
      const f = new Float32Array(m * m);
      let top = 0;
      for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) { const v = this.lift(x + i / n, z + j / n, own); f[j * m + i] = v; if (v > top) top = v; }
      if (top <= EPS) continue;
      const d = (s) => (s.x + 1 - x) ** 2 + (s.y + 1 - z) ** 2;
      this.tiles.set(key, { x, z, site: own.reduce((a, b) => (d(b) < d(a) ? b : a)), h: f });
    }
  }

  /** Rise at a place, exactly as in the fine mesh. */
  at(x, z) {
    if (!this.tiles.size) return 0;
    const tx = Math.floor(x), tz = Math.floor(z), t = this.tiles.get(tileKey(tx, tz));
    if (!t) return 0;
    const n = this.n, m = n + 1, fx = (x - tx) * n, fz = (z - tz) * n;
    const i = Math.min(n - 1, Math.floor(fx)), j = Math.min(n - 1, Math.floor(fz)), u = fx - i, v = fz - j, k = j * m + i;
    const a = t.h[k], b = t.h[k + 1], c = t.h[k + m], d = t.h[k + m + 1];
    return u + v <= 1 ? a + (b - a) * u + (c - a) * v : d + (c - d) * (1 - u) + (b - d) * (1 - v);
  }

  /** Rise at a grid point (i, j in steps), 0 where there is no hill. */
  node(i, j) {
    const n = this.n, tx = Math.floor(i / n), tz = Math.floor(j / n), t = this.tiles.get(tileKey(tx, tz));
    if (t) return t.h[(j - tz * n) * (n + 1) + i - tx * n];
    return 0;
  }
}

/** Ground of a plot with a hole: triangles between the edge of the plot and the outline. @param {number[][]} outline tiles from the centre */
export function holeTriangles(outline, step = 0.5) {
  const h = SHAFT / 2, n = Math.round(SHAFT / step), edge = [];
  for (const [ax, az, dx, dz] of [[-h, -h, 1, 0], [h, -h, 0, 1], [h, h, -1, 0], [-h, h, 0, -1]]) for (let k = 0; k < n; k++) edge.push(new THREE.Vector2(ax + dx * k * step, az + dz * k * step));
  const hole = outline.map(([x, z]) => new THREE.Vector2(x, z));
  if (!THREE.ShapeUtils.isClockWise(hole)) hole.reverse();
  const contour = THREE.ShapeUtils.isClockWise(edge) ? edge.reverse() : edge;
  const faces = THREE.ShapeUtils.triangulateShape(contour, [hole]);
  return { points: [...contour, ...hole].map((p) => [p.x, p.y]), faces };
}

export class MineGround {
  /** @param {any} r Renderer (terrain, chunks, scene, simulation) */
  constructor(r) {
    this.r = r;
    const t = r.terrain;
    this.relief = new Relief((x, z) => t.baseHeightAt(x, z), r.quality.tier === 'low' ? 3 : 4);
    t.relief = this.relief;
    // changed ground below a hill: the hill settles on it again
    t.onArea = (a) => this.touch(a);
    /** @type {Map<string, any>} */
    this.sites = new Map();
    /** @type {Map<any, THREE.Mesh>} */
    this.meshes = new Map();
    /** tiles taken out of the coarse mesh: key → overwritten indices */
    this.cut = new Map();
    this.props = [];
    this.stale = new Set();
  }

  /**
   * Follow the state of the world: shafts (scripts and the editor add some), buildings in sight, building preview.
   * @param {{type: string, x: number, y: number, w?: number, h?: number}|null} [ghost]
   */
  sync(ghost = null) {
    const { sim, buildings } = this.r;
    const rects = [], pits = new Map();
    for (const g of buildings.values()) {
      const b = g.userData.rect;
      if (!b || g.userData.noPad) continue;
      rects.push(b);
      if (g.userData.pit && g.getObjectByName('body')?.visible) pits.set(`${b.x}:${b.y}`, g.userData.pit);
    }
    if (ghost?.type && ghost.type !== 'bridge') rects.push({ x: ghost.x, y: ghost.y, w: ghost.w ?? 3, h: ghost.h ?? 3 });
    const seen = new Set();
    let props = false;
    for (const s of sim.shafts) {
      if (!sim.map.inBounds(s.x, s.y) || !sim.map.inBounds(s.x + 2, s.y + 2)) continue;
      const key = `${s.x}:${s.y}`;
      seen.add(key);
      const hill = !!HILLS[s.res], a = Relief.area(s);
      const level = padHeight(sim.map, s.x, s.y, SHAFT, SHAFT);
      const near = !hill ? [] : rects.filter((b) => (b.x !== s.x || b.y !== s.y) && b.x < a.x + a.w && a.x < b.x + b.w && b.y < a.y + a.h && a.y < b.y + b.h);
      const pit = pits.get(key) ?? null;
      const sig = `${s.res}|${level}|${near.map((b) => `${b.x},${b.y},${b.w},${b.h}`).join(';')}`;
      const old = this.sites.get(key);
      if (old && old.sig === sig && old.pit === pit) continue;
      const site = { key, x: s.x, y: s.y, res: s.res, level: this.r.terrain.padY(level), sig, pit, hill, blockers: hill ? [...near, ...this.fixedBlockers(s, a)] : [] };
      this.sites.set(key, site);
      if (old && old.sig === sig) { this.stale.add(key); continue; } // only the hole opens or closes
      props ||= hill;
      this.reshape(site);
    }
    for (const [key, s] of this.sites) if (!seen.has(key)) { this.sites.delete(key); this.stale.add(key); props ||= s.hill; this.reshape(s, true); }
    if (this.stale.size) this.build();
    if (props && this.r.scatterByTile) this.buildProps();
  }

  /** What a hill must not cover for good: other shafts with the way in front, settlement spots, bridge sites, water. */
  fixedBlockers(s, a) {
    const { sim } = this.r, m = sim.map, out = [];
    for (const o of sim.shafts) if (o.x !== s.x || o.y !== s.y) out.push({ x: o.x, y: o.y, w: 3, h: 4 });
    for (const o of sim.spots) out.push({ x: o.x, y: o.y, w: o.w, h: o.h });
    for (const o of sim.bridgeSites ?? []) out.push({ x: o.x, y: o.y, w: o.w, h: o.h });
    for (let y = a.y; y < a.y + a.h; y++) for (let x = a.x; x < a.x + a.w; x++) if (m.inBounds(x, y) && m.flags[m.idx(x, y)] & WATER) out.push({ x, y, w: 1, h: 1 });
    return out.filter((b) => b.x < a.x + a.w && a.x < b.x + b.w && b.y < a.y + a.h && a.y < b.y + b.h);
  }

  /** Level the plot of the shaft like the simulation will do when building, and set or remove its hill. */
  reshape(site, gone = false) {
    const t = this.r.terrain, id = `shaft:${site.key}`;
    this.r.reshapeGround(site.hill ? Relief.area(site) : { x: site.x, y: site.y, w: SHAFT, h: SHAFT }, () => {
      this.relief.sites = [...this.sites.values()].filter((s) => s.hill);
      t.pads.delete(id);
      if (!gone) t.pads.set(id, { x: site.x, y: site.y, w: SHAFT, h: SHAFT, y0: site.level });
      t.updateArea(site.x, site.y, SHAFT, SHAFT);
      if (site.hill) this.relief.rebuild(...Object.values(Relief.area(site)));
      this.markStale(Relief.area(site));
    });
  }

  /** Changed ground (terrain.updateArea): hills in the area settle again. @param {{x0:number,z0:number,x1:number,z1:number}} a */
  touch(a) {
    const r = { x: Math.floor(a.x0) - 1, y: Math.floor(a.z0) - 1, w: Math.ceil(a.x1 - a.x0) + 2, h: Math.ceil(a.z1 - a.z0) + 2 };
    if (!this.markStale(r)) return;
    this.relief.rebuild(r.x, r.y, r.w, r.h);
  }

  /** Sites whose ground lies in the rectangle have to be drawn anew. */
  markStale(r) {
    let any = false;
    for (const [key, s] of this.sites) {
      const a = Relief.area(s);
      if (a.x < r.x + r.w && r.x < a.x + a.w && a.y < r.y + r.h && r.y < a.y + a.h) { this.stale.add(key); any = true; }
    }
    return any;
  }

  /** Rebuild the pieces of ground of all changed sites and take the coarse triangles below them out. */
  build() {
    const want = new Set(this.relief.tiles.keys());
    const bySite = new Map();
    for (const t of this.relief.tiles.values()) (bySite.get(t.site.key) ?? bySite.set(t.site.key, []).get(t.site.key)).push(t);
    for (const s of this.sites.values()) if (s.pit) for (let z = 0; z < SHAFT; z++) for (let x = 0; x < SHAFT; x++) want.add(tileKey(s.x + x, s.y + z));
    this.cutTiles(want);
    for (const key of this.stale) {
      const old = this.meshes.get(key);
      if (old) { this.r.scene.remove(old); old.geometry.dispose(); this.meshes.delete(key); }
      const s = this.sites.get(key), tiles = bySite.get(key) ?? [];
      if (!s || (!s.pit && !tiles.length)) continue;
      const m = new THREE.Mesh(this.geometry(s, tiles), this.r.terrain.mesh.material);
      m.name = 'mine-ground';
      m.receiveShadow = true;
      m.castShadow = tiles.length > 0;
      this.r.scene.add(m);
      this.meshes.set(key, m);
    }
    this.stale.clear();
  }

  /** Fine piece of ground: hill tiles as a grid, the plot of a pit around its hole. */
  geometry(site, tiles) {
    const t = this.r.terrain, n = this.relief.n, pos = [], nrm = [], sa = [], sb = [], idx = [];
    const N = t.geometry.attributes.normal.array;
    const point = (x, z, y, gx, gz, hill) => {
      pos.push(x, y, z);
      // slope of the coarse ground (from its normals) plus that of the hill: no seam where the hill runs out
      const b = t.sample(x, z, N, 3), sx = -b[0] / b[1] + gx, sz = -b[2] / b[1] + gz, l = Math.hypot(sx, 1, sz);
      nrm.push(-sx / l, 1 / l, -sz / l);
      const A = t.sample(x, z, t.splatA, 4), B = t.sample(x, z, t.splatB, 4);
      if (hill > 0) this.paint(A, site, x, z, Math.hypot(gx, gz), hill);
      sa.push(...A); sb.push(...B);
      return pos.length / 3 - 1;
    };
    const nodes = new Map(), R = this.relief;
    const node = (i, j) => {
      const key = j * 65536 + i;
      let k = nodes.get(key);
      if (k === undefined) {
        const x = i / n, z = j / n, h = R.node(i, j);
        const gx = (R.node(i + 1, j) - R.node(i - 1, j)) * n / 2, gz = (R.node(i, j + 1) - R.node(i, j - 1)) * n / 2;
        nodes.set(key, k = point(x, z, t.baseHeightAt(x, z) + h, gx, gz, h));
      }
      return k;
    };
    for (const q of tiles) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const x = q.x * n + i, z = q.z * n + j, a = node(x, z), b = node(x + 1, z), c = node(x, z + 1), d = node(x + 1, z + 1);
      idx.push(a, c, b, b, c, d);
    }
    if (site.pit) {
      const cx = site.x + SHAFT / 2, cz = site.y + SHAFT / 2, { points, faces } = holeTriangles(site.pit, 1 / t.R);
      const k = points.map(([x, z]) => point(cx + x, cz + z, t.baseHeightAt(cx + x, cz + z), 0, 0, 0));
      for (const [a, b, c] of faces) {
        // upwards (counter-clockwise from above)
        const [ax, az] = points[a], [bx, bz] = points[b], [ex, ez] = points[c];
        if ((bz - az) * (ex - ax) - (bx - ax) * (ez - az) > 0) idx.push(k[a], k[b], k[c]); else idx.push(k[a], k[c], k[b]);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    g.setAttribute('splatA', new THREE.Float32BufferAttribute(sa, 4));
    g.setAttribute('splatB', new THREE.Float32BufferAttribute(sb, 4));
    g.setIndex(idx);
    return g;
  }

  /** Ground colour on the hill: grass, on steep places rock, earth where it meets the mine. A = meadow, earth, sand, rock. */
  paint(A, site, x, z, slope, h) {
    const n = vnoise(x * 0.9, z * 0.9, 40) * 0.6 + vnoise(x * 2.3, z * 2.3, 41) * 0.4 - 0.5, u = Math.abs(x - site.x - 1.5), v = z - site.y - 1.5;
    const near = 1 - smooth(1.3, 1.9, Math.max(u, -v));
    const rock = smooth(1.0, 1.35, slope + n * 1.4) * smooth(0.02, 0.2, h);
    A[3] = Math.max(A[3] * (1 - 0.5 * smooth(0.1, 0.6, h)), rock);
    A[0] *= 1 - smooth(0.35, 0.7, slope); // the flowers of the meadow smear on slopes
    A[1] = Math.max(A[1], near * smooth(-0.25, 0.3, n + 0.1) * 0.7, smooth(0.5, 0.9, slope + n * 0.6) * 0.5) * (1 - A[3]);
  }

  /** Take the triangles of exactly these tiles out of the coarse terrain mesh, put all others back. @param {Set<number>} want */
  cutTiles(want) {
    for (const [key, list] of this.cut) {
      if (want.has(key)) continue;
      for (const [attr, o, v] of list) { attr.array.set(v, o); attr.needsUpdate = true; }
      this.cut.delete(key);
    }
    for (const key of want) {
      if (this.cut.has(key)) continue;
      const list = [];
      for (const [attr, offsets] of this.chunkTiles(key)) for (const o of offsets) {
        list.push([attr, o, attr.array.slice(o, o + 3)]);
        attr.array.fill(attr.array[o], o, o + 3);
        attr.needsUpdate = true;
      }
      this.cut.set(key, list);
    }
  }

  /** Triangles of a tile in the pieces of the terrain mesh (looked up per piece on first use). */
  chunkTiles(key) {
    const x = (key % KEY) - OFF + 0.5, z = Math.floor(key / KEY) - OFF + 0.5, t = this.r.terrain, out = [];
    this.index ??= new Map();
    for (const m of this.r.terrainChunks.children) {
      const b = m.geometry.boundingBox;
      if (x < b.min.x || x > b.max.x || z < b.min.z || z > b.max.z) continue;
      let map = this.index.get(m);
      if (!map) {
        this.index.set(m, map = new Map());
        const attr = m.geometry.index, a = attr.array, p = m.geometry.attributes.position.array;
        for (let o = 0; o < a.length; o += 3) {
          const cx = (p[a[o] * 3] + p[a[o + 1] * 3] + p[a[o + 2] * 3]) / 3, cz = (p[a[o] * 3 + 2] + p[a[o + 1] * 3 + 2] + p[a[o + 2] * 3 + 2]) / 3;
          const k = tileKey(Math.floor(cx), Math.floor(cz));
          (map.get(k) ?? map.set(k, []).get(k)).push(o);
        }
      }
      const offsets = map.get(tileKey(Math.floor(x), Math.floor(z)));
      if (offsets) out.push([m.geometry.index, offsets]);
    }
    return out;
  }

  /** Loose rocks (in the colour of the mine) and bushes on the hills. */
  buildProps() {
    const r = this.r, old = new Set(this.props), kinds = r.natureCache.scatter;
    for (const c of old) for (const m of c.meshes) { m.parent?.remove(m); m.dispose?.(); }
    r.chunked = r.chunked.filter((c) => !old.has(c));
    r.scatter = r.scatter.filter((c) => !old.has(c));
    this.props = [];
    const lists = { rock: [], bush: [] };
    for (const s of this.sites.values()) for (const p of hillProps(s, r.quality.tier === 'low' ? 0.5 : 1)) {
      if (this.relief.at(p.x, p.z) > 0.12) lists[p.kind].push({ ...p, res: s.res });
    }
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), sc = new THREE.Vector3(), c = new THREE.Color();
    for (const [name, list] of Object.entries(lists)) {
      const kind = kinds?.[name];
      if (!kind || !list.length) continue;
      const near = kind.levels ? kind.levels.map((g, i) => ({ geometry: g, material: kind.materials?.[i] ?? kind.material, castShadow: i === 0 }))
        : [{ geometry: kind.geometry, material: kind.material }, { geometry: kind.geometry, material: kind.material, castShadow: false }];
      const ci = new ChunkedInstances({ name: `hill-${name}`, chunkSize: 12, kind: kind.levels ? 'bush' : 'scatterLarge', colors: name === 'rock', levels: near });
      for (const p of list) {
        at.set(p.x, r.terrain.heightAt(p.x, p.z) - (name === 'rock' ? 0.14 : 0.05) * p.s, p.z);
        m4.compose(at, q.setFromAxisAngle(up, p.rot), sc.setScalar(p.s));
        const l = 0.9 + 0.3 * (p.rot % 1);
        ci.add(p.x, p.z, m4, p.res === 'iron' ? c.setRGB(1.05 * l, 0.42 * l, 0.3 * l) : c.setRGB(l, l, l));
      }
      ci.finalize(r.scene);
      for (const m of ci.meshes) patchFog(m.material);
      ci.userData.winter = true;
      if (kind.season) { ci.userData.summer = { levels: kind.levels, material: kind.material, materials: kind.materials }; ci.userData.season = kind.season; }
      this.props.push(ci);
    }
    r.chunked.push(...this.props);
    r.scatter.push(...this.props);
    if (r.weather === 'winter') r.setNatureSeason(true);
    r.view.pos.set(Infinity, 0, 0);
  }

  dispose() { for (const m of this.meshes.values()) m.geometry.dispose(); }
}
