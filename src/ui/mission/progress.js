// Campaign progress in the browser: unlocked missions and best times.
// localStorage may be missing or blocked – then only mission 1 counts as unlocked.

import { CAMPAIGN } from '../../sim/missions/registry.js';

const KEY = 'kronland-campaign-1';

/** @returns {{ done: Record<string, { best: number, optional: number, deeds?: string[] }>, tutorial: boolean }} */
export function loadProgress() {
  try {
    const raw = globalThis.localStorage?.getItem(KEY);
    const p = raw ? JSON.parse(raw) : null;
    if (p && typeof p === 'object' && p.done) return { done: p.done, tutorial: !!p.tutorial };
  } catch { /* blocked or broken */ }
  return { done: {}, tutorial: false };
}

function saveProgress(p) {
  try { globalThis.localStorage?.setItem(KEY, JSON.stringify(p)); return true; } catch { return false; }
}

/**
 * Mission completed: remember best time (ticks), fulfilled side goals and the decisions later chapters ask for
 * (remember() in Python) – those of the latest victory.
 */
export function recordWin(id, ticks, optional = 0, deeds = []) {
  const p = loadProgress();
  if (id === 'tutorial') p.tutorial = true;
  else {
    const old = p.done[id];
    p.done[id] = { best: old ? Math.min(old.best, ticks) : ticks, optional: Math.max(old?.optional ?? 0, optional), deeds: [...deeds] };
  }
  saveProgress(p);
  return p;
}

/** Decisions of the won chapters for the next game: chapter id → keys. Chapters won before there were any are left out. */
export function pastDeeds(p = loadProgress()) {
  return Object.fromEntries(Object.entries(p.done).filter(([, d]) => Array.isArray(d?.deeds)).map(([id, d]) => [id, d.deeds]));
}

/** Is a mission playable? The first always, otherwise if the previous one is done. */
export function isUnlocked(p, id) {
  const i = CAMPAIGN.findIndex((m) => m.id === id);
  if (i <= 0) return true;
  return !!p.done[CAMPAIGN[i - 1].id];
}

/** Ticks as mm:ss. */
export function formatTime(ticks) {
  const s = Math.floor(ticks / 10);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}
