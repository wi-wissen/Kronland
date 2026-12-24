/** Length of one step of the long press (ms) */
const STEP_MS = 50;

/**
 * Calls `fn` once the finger has rested for `ms`. The time is counted in short steps, so a stall of the page counts as
 * a single step: a plain timer would be due right after a long stall, before the finger's movement has been delivered,
 * and would take a stroke for a long press.
 * @param {number} ms @param {() => void} fn
 * @param {{ set: (fn: () => void, ms: number) => any, clear: (id: any) => void }} [timers]
 * @returns {() => void} cancels the press
 */
export function longPress(ms, fn, timers = { set: (f, t) => setTimeout(f, t), clear: (id) => clearTimeout(id) }) {
  let left = Math.max(1, Math.ceil(ms / STEP_MS)), id = null;
  const step = () => { if (--left <= 0) fn(); else id = timers.set(step, STEP_MS); };
  id = timers.set(step, STEP_MS);
  return () => timers.clear(id);
}
