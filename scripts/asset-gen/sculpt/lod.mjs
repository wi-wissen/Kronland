// Reduces the detailed figure piece by piece with meshoptimizer; remaining vertices are vertices of the original.
//   node lod.mjs <in.json> <out.json>     in: pos, att, na (attributes per vertex), scale, aw, groups: [{ idx, target, border }]
import { MeshoptSimplifier as M } from 'meshoptimizer'; import fs from 'node:fs';
await M.ready; const d = JSON.parse(fs.readFileSync(process.argv[2])), pos = new Float32Array(d.pos), n = pos.length / 3, big = pos.slice(), att = new Float32Array(d.att);
for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) big[i * 3 + c] *= d.scale[i];
const out = d.groups.map((g) => {
  if (!g.target) return []; const idx = new Uint32Array(g.idx); if (idx.length <= g.target * 3) return [...idx];
  const flags = g.border ? ['LockBorder'] : g.prune ? ['Prune'] : []; const [r, e] = M.simplifyWithAttributes(idx, big, 3, att, d.na, d.aw, g.name === '0' ? new Uint8Array(d.lock) : null, g.target * 3, 1, flags); console.log(g.name, idx.length / 3, '->', r.length / 3, 'error', e.toFixed(4)); return [...r];
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
