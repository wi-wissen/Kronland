// Ground at mines (rendering only): real holes for the pits.
//
// The terrain mesh is too coarse to cut a hole into it (one or two points per tile). Where a pit opens, the triangles of
// its plot are therefore taken out and replaced by a piece of ground with a hole, with the same material and the same
// weights – fog, snow, tracks and season come with the material. Terrain.heightAt() still gives the closed ground, so
// picking and figures at the edge work as everywhere. Simulation, walkability and heights of the map stay as they are.
//   pits:  buildingData/<model>.pit.json – outline of the hole in tiles from the centre of the plot

import * as THREE from 'three';
import { padHeight } from '../sim/systems/terrain.js';

/** Plot of a mine in tiles. */
const SHAFT = 3;
/** Lowest floor of a pit below its plot (tiles). */
const DEPTH = 2;
/** Invisible lid above the ground water: only written to the depth buffer, before the (transparent) water is drawn. */
const LID = new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true, side: THREE.DoubleSide });
const KEY = 4096, OFF = 512;
const tileKey = (x, z) => (z + OFF) * KEY + x + OFF;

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
    // changed ground around a pit: its piece of ground has to be drawn anew
    r.terrain.onArea = (a) => this.markStale({ x: a.x0, y: a.z0, w: a.x1 - a.x0, h: a.z1 - a.z0 });
    /** @type {Map<string, { key: string, x: number, y: number, level: number, pit: number[][]|null }>} */
    this.sites = new Map();
    /** @type {Map<string, THREE.Mesh>} */
    this.meshes = new Map();
    /** tiles taken out of the coarse mesh: key → overwritten indices */
    this.cut = new Map();
    this.stale = new Set();
  }

  /** Follow the state of the world: shafts (scripts and the editor add some) and the mines in sight. */
  sync() {
    const { sim, buildings } = this.r, pits = new Map();
    for (const g of buildings.values()) {
      const b = g.userData.rect;
      if (b && !g.userData.noPad && g.userData.pit && g.getObjectByName('body')?.visible) pits.set(`${b.x}:${b.y}`, g.userData.pit);
    }
    const seen = new Set();
    for (const s of sim.shafts) {
      if (!sim.map.inBounds(s.x, s.y) || !sim.map.inBounds(s.x + 2, s.y + 2)) continue;
      const key = `${s.x}:${s.y}`;
      seen.add(key);
      const level = padHeight(sim.map, s.x, s.y, SHAFT, SHAFT), pit = pits.get(key) ?? null, old = this.sites.get(key);
      if (old && old.level === level && old.pit === pit) continue;
      const site = { key, x: s.x, y: s.y, level, pit };
      this.sites.set(key, site);
      this.stale.add(key);
      if (old?.level !== level) this.reshape(site);
    }
    for (const [key, s] of this.sites) if (!seen.has(key)) { this.sites.delete(key); this.stale.add(key); this.reshape(s, true); }
    if (this.stale.size) this.build();
  }

  /** Level the plot of the shaft like the simulation will do when building. */
  reshape(site, gone = false) {
    const t = this.r.terrain, id = `shaft:${site.key}`;
    this.r.reshapeGround({ x: site.x, y: site.y, w: SHAFT, h: SHAFT }, () => {
      t.pads.delete(id);
      if (!gone) t.pads.set(id, { x: site.x, y: site.y, w: SHAFT, h: SHAFT, y0: t.padY(site.level) });
      t.updateArea(site.x, site.y, SHAFT, SHAFT);
    });
  }

  /** Pits whose ground touches the rectangle have to be drawn anew. */
  markStale(r) {
    for (const [key, s] of this.sites) if (s.pit && s.x <= r.x + r.w && r.x <= s.x + SHAFT && s.y <= r.y + r.h && r.y <= s.y + SHAFT) this.stale.add(key);
  }

  /** Rebuild the pieces of ground of all changed pits and take the coarse triangles below them out. */
  build() {
    const want = new Set();
    for (const s of this.sites.values()) if (s.pit) for (let z = 0; z < SHAFT; z++) for (let x = 0; x < SHAFT; x++) want.add(tileKey(s.x + x, s.y + z));
    this.cutTiles(want);
    for (const key of this.stale) {
      const old = this.meshes.get(key), s = this.sites.get(key);
      if (old) { this.r.scene.remove(old); this.free(old); this.meshes.delete(key); }
      if (!s?.pit) continue;
      const m = new THREE.Mesh(this.geometry(s), this.r.terrain.mesh.material);
      m.name = 'mine-ground';
      m.receiveShadow = true;
      const lid = this.lid(s);
      if (lid) m.add(lid);
      this.r.scene.add(m);
      this.meshes.set(key, m);
    }
    this.stale.clear();
  }

  /**
   * The water is one plane below the whole map. A pit near a bank is deeper than that and would be flooded: a lid with the
   * outline of the hole keeps the water out of the picture there, everything above it stays visible.
   */
  lid(site) {
    const t = this.r.terrain, ground = t.padY(site.level);
    if (ground - DEPTH > t.surfaceY) return null;
    const pts = site.pit.map(([x, z]) => new THREE.Vector2(x, z)), g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flatMap((p) => [p.x, 0, p.y]), 3));
    g.setIndex(THREE.ShapeUtils.triangulateShape(pts, []).flat());
    const m = new THREE.Mesh(g, LID);
    m.name = 'mine-lid';
    m.renderOrder = -1;
    // above the waves, but never above the edge of the hole
    m.position.set(site.x + SHAFT / 2, Math.min(t.surfaceY + 0.12, ground - 0.02), site.y + SHAFT / 2);
    return m;
  }

  /** The plot of a pit around its hole; height, slope and ground colours as in the coarse mesh. */
  geometry(site) {
    const t = this.r.terrain, pos = [], nrm = [], sa = [], sb = [], idx = [], N = t.geometry.attributes.normal.array;
    const { points, faces } = holeTriangles(site.pit, 1 / t.R);
    for (const [px, pz] of points) {
      const x = site.x + SHAFT / 2 + px, z = site.y + SHAFT / 2 + pz, n = t.sample(x, z, N, 3), l = Math.hypot(...n);
      pos.push(x, t.heightAt(x, z), z);
      nrm.push(n[0] / l, n[1] / l, n[2] / l);
      sa.push(...t.sample(x, z, t.splatA, 4));
      sb.push(...t.sample(x, z, t.splatB, 4));
    }
    for (const [a, b, c] of faces) {
      // upwards (counter-clockwise from above)
      const [ax, az] = points[a], [bx, bz] = points[b], [ex, ez] = points[c];
      if ((bz - az) * (ex - ax) - (bx - ax) * (ez - az) > 0) idx.push(a, b, c); else idx.push(a, c, b);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    g.setAttribute('splatA', new THREE.Float32BufferAttribute(sa, 4));
    g.setAttribute('splatB', new THREE.Float32BufferAttribute(sb, 4));
    g.setIndex(idx);
    return g;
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

  free(m) { m.geometry.dispose(); for (const c of m.children) c.geometry.dispose(); }

  dispose() { for (const m of this.meshes.values()) this.free(m); }
}
