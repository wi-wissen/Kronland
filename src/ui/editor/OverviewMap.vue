<template>
  <!-- Overview map of the editor: whole map, sites, starts and the visible part; tap or drag jumps there -->
  <canvas ref="cv" class="ed-overview-canvas" role="img" :aria-label="$t('editor.overviewHint')" data-testid="editor-overview-canvas" @pointerdown.prevent="down" @pointermove="move" @pointerup="held = false" @pointercancel="held = false" @contextmenu.prevent></canvas>
</template>

<script>
import { fitMap, toTile } from '../hud/hudLayout.js';
import { playerColor } from '../plugin.js';

const REFRESH_MS = 200;
const RES_DOT = { clay: '#e08a55', stone: '#d8d2c8', iron: '#9fb4c6', sulfur: '#f2dc3c' };

export default {
  name: 'OverviewMap',
  props: { /** EditorView (markRaw) */ view: { type: Object, required: true } },
  data: () => ({ held: false }),
  mounted() {
    this.ground = document.createElement('canvas');
    let last = 0;
    const loop = (now) => {
      this.raf = requestAnimationFrame(loop);
      if (now - last < REFRESH_MS) return;
      last = now;
      this.draw();
    };
    this.raf = requestAnimationFrame(loop);
  },
  beforeUnmount() { cancelAnimationFrame(this.raf); },
  methods: {
    draw() {
      const cv = this.$refs.cv, view = this.view, sim = view.sim;
      if (!cv || !sim || !view.renderer) return;
      const dpr = Math.min(2, window.devicePixelRatio || 1), size = Math.max(1, Math.round(cv.clientWidth * dpr));
      if (cv.width !== size) { cv.width = size; cv.height = size; }
      const t = view.minimapTerrain();
      if (this.image !== t) {
        this.ground.width = t.w; this.ground.height = t.h;
        this.ground.getContext('2d').putImageData(new ImageData(t.data, t.w, t.h), 0, 0);
        this.image = t;
      }
      const ctx = cv.getContext('2d'), { s, ox, oy } = (this.map = fitMap(size, t.w, t.h, 1));
      ctx.clearRect(0, 0, size, size);
      ctx.drawImage(this.ground, ox, oy, t.w * s, t.h * s);
      const box = (r, color, fill = false) => { ctx.fillStyle = ctx.strokeStyle = color; const w = Math.max(2 * dpr, r.w * s), h = Math.max(2 * dpr, r.h * s); if (fill) ctx.fillRect(ox + r.x * s, oy + r.y * s, w, h); else ctx.strokeRect(ox + r.x * s, oy + r.y * s, w, h); };
      ctx.lineWidth = dpr;
      for (const q of sim.spots) box(q, 'rgba(255,244,207,.9)');
      for (const q of sim.bridgeSites ?? []) box(q, '#c98f4e', true);
      for (const q of sim.shafts) { ctx.fillStyle = RES_DOT[q.res]; ctx.strokeStyle = 'rgba(30,20,10,.8)'; ctx.beginPath(); ctx.arc(ox + (q.x + 1.5) * s, oy + (q.y + 1.5) * s, Math.max(2.5 * dpr, s * 1.5), 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
      for (const e of sim.entities.values()) {
        if (e.kind === 'building') { box(e, playerColor(e.owner), true); box(e, 'rgba(20,12,6,.8)'); }
        else if (e.kind === 'ruin') box(e, '#6d6257', true);
        else if (e.kind === 'leader' || e.kind === 'hero' || e.kind === 'npc') { ctx.fillStyle = e.kind === 'npc' ? '#fff' : playerColor(e.owner); ctx.beginPath(); ctx.arc(ox + (e.px / 1000) * s, oy + (e.py / 1000) * s, Math.max(1.75 * dpr, s * 0.7), 0, Math.PI * 2); ctx.fill(); }
      }
      // Start spots with their number
      ctx.font = `800 ${11 * dpr}px system-ui, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 3 * dpr;
      sim.starts.forEach((q, i) => { ctx.strokeStyle = 'rgba(20,12,6,.9)'; ctx.fillStyle = '#fff'; ctx.strokeText(i + 1, ox + (q.x + 0.5) * s, oy + (q.y + 0.5) * s); ctx.fillText(i + 1, ox + (q.x + 0.5) * s, oy + (q.y + 0.5) * s); });
      ctx.beginPath();
      view.cameraFootprint().forEach((p, i) => { const x = ox + p.x * s, y = oy + p.y * s; if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); });
      ctx.closePath();
      ctx.fillStyle = 'rgba(255,240,200,.14)'; ctx.fill();
      ctx.strokeStyle = '#fff4cf'; ctx.lineWidth = 1.5 * dpr; ctx.stroke();
    },
    down(e) { this.held = true; this.$refs.cv.setPointerCapture?.(e.pointerId); this.jump(e); },
    move(e) { if (this.held) this.jump(e); },
    jump(e) {
      if (!this.map) return;
      const r = this.$refs.cv.getBoundingClientRect(), k = this.$refs.cv.width / r.width, p = toTile(this.map, (e.clientX - r.left) * k, (e.clientY - r.top) * k);
      this.view.jumpTo(p.x, p.y);
    },
  },
};
</script>

<style>
.ed-overview-canvas { display: block; width: 100%; aspect-ratio: 1; border-radius: var(--r-md); background: #1e3a52; cursor: pointer; touch-action: none; }
</style>
