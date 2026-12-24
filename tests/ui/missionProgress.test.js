// Campaign progress: best time, side goals and the decisions the finale asks for.

import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { recordWin, pastDeeds, loadProgress } from '../../src/ui/mission/progress.js';

describe('Campaign progress', () => {
  const old = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  beforeEach(() => {
    const data = new Map();
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => data.set(k, v) } });
  });
  afterEach(() => { if (old) Object.defineProperty(globalThis, 'localStorage', old); else delete globalThis.localStorage; });

  it('keeps the best time, but the decisions of the latest victory', () => {
    recordWin('c4', 900, 2, ['refugees']);
    recordWin('c4', 1200, 1, ['mercs']);
    expect(loadProgress().done.c4).toEqual({ best: 900, optional: 2, deeds: ['mercs'] });
    expect(pastDeeds()).toEqual({ c4: ['mercs'] });
  });

  it('chapters won before decisions were recorded are unknown, not "nobody helped"', () => {
    localStorage.setItem('kronland-campaign-1', JSON.stringify({ done: { c1: { best: 5, optional: 0 } } }));
    recordWin('c2', 10, 0, []);
    expect(pastDeeds()).toEqual({ c2: [] });
  });
});
