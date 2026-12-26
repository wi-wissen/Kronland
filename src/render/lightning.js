// Far lightning in the rain: rarely the light of the sky swells once, softly, and fades. No bolt, no sound, never a flicker.

/** Seconds between two flashes (shortest, longest), length of a flash, how much brighter the sky gets. */
export const PAUSE = [25, 70], LENGTH = 0.9, STRENGTH = 0.55;

/** Brightness 0…1 at a time after its start: up within a tenth of a second, then fading. @param {number} t seconds */
export function flashAt(t) {
  if (t <= 0 || t >= LENGTH) return 0;
  const up = Math.min(1, t / 0.12), down = 1 - Math.max(0, t - 0.12) / (LENGTH - 0.12);
  return up * up * (3 - 2 * up) * down * down;
}

/** Does the player want less movement? Asked anew each time: the setting can change while the game runs. */
export const calm = () => !!globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

export class Lightning {
  constructor(random = Math.random) { this.random = random; this.t = -this.pause(); }
  pause() { return PAUSE[0] + (PAUSE[1] - PAUSE[0]) * this.random(); }
  /** @param {number} dt seconds @param {boolean} on it rains @returns {number} brightness 0…1 */
  update(dt, on) {
    const before = this.t;
    this.t += dt;
    if (before < 0 && this.t >= 0 && (!on || calm())) this.t = -this.pause();
    if (this.t >= LENGTH) this.t = -this.pause();
    return on ? flashAt(this.t) : 0;
  }
}
