import { describe, it, expect } from 'vitest';
import { longPress } from '../../src/game/longPress.js';

/** Timers like a browser's: after a stall every timer that is due runs once, new ones start counting from then. */
function clock() {
  let now = 0, next = 1;
  const due = new Map();
  return {
    timers: { set: (fn, ms) => { due.set(next, { fn, at: now + ms }); return next++; }, clear: (id) => due.delete(id) },
    pass(ms) { now += ms; for (const [id, t] of [...due]) if (t.at <= now) { due.delete(id); t.fn(); } },
  };
}

describe('Long press', () => {
  it('fires once after the finger has rested long enough', () => {
    const c = clock(); let n = 0;
    longPress(550, () => n++, c.timers);
    for (let i = 0; i < 10; i++) c.pass(50);
    expect(n).toBe(0);
    for (let i = 0; i < 10; i++) c.pass(50);
    expect(n).toBe(1);
  });

  it('does not take a stall of the page for a long press', () => {
    const c = clock(); let n = 0;
    const cancel = longPress(550, () => n++, c.timers);
    c.pass(900);
    expect(n).toBe(0);
    cancel(); // the finger moved, the event arrives after the stall
    for (let i = 0; i < 20; i++) c.pass(50);
    expect(n).toBe(0);
  });
});
