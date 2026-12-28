// Word times of a recorded line for reading along in the dialogue box, see dialogue.mjs.

import { splitWords } from '../../src/audio/voiceLines.js';

/**
 * Starts of the words and the end of the last letter of a line as the service reports them; directions in brackets left out.
 * @returns {{ starts: number[], end: number }}
 */
export function reported(own, al) {
  const starts = [];
  let end = 0, tag = 0, letter = false;
  for (const s of own) for (let i = s.character_start_index; i < s.character_end_index; i++) {
    const c = al.characters[i];
    if (c === '[') { tag++; letter = false; continue; }
    if (c === ']') { tag--; letter = false; continue; }
    if (tag > 0) continue;
    if (/\s/.test(c)) { letter = false; continue; }
    if (!letter && /[\p{L}\p{N}]/u.test(c)) { starts.push(al.character_start_times_seconds[i]); letter = true; }
    if (/[\p{L}\p{N}]/u.test(c)) end = al.character_end_times_seconds[i];
  }
  return { starts, end };
}

/**
 * Start of every word of a line in the cut file. The service times every character of the take; directions in brackets
 * are left out. Its times drift a little, so they are stretched onto the real start and end of the line, and the word
 * after a punctuation mark starts where the measured pause ends.
 * @param {number[][]} [quiet] silent stretches of the take [[from, to], …]
 * @param {{ characters: string[], character_start_times_seconds: number[], character_end_times_seconds: number[] }} al
 */
export function wordTimes(text, own, al, from, to, a, quiet = []) {
  if (!al) return null;
  const { starts, end } = reported(own, al);
  const words = splitWords(text);
  if (starts.length !== words.length) return null;
  const k = (to - from) / Math.max(0.05, end - starts[0]);
  const at = starts.map((t) => from + (t - starts[0]) * k);
  for (let i = 1; i < at.length; i++) {
    if (!/[.,;:!?…–—]["“”»«’]*$/u.test(words[i - 1])) continue;
    const near = quiet.filter(([, y]) => y > at[i - 1] + 0.1 && y < (at[i + 1] ?? to) - 0.05 && Math.abs(y - at[i]) < 0.35);
    if (near.length) at[i] = near.reduce((m, q) => (Math.abs(q[1] - at[i]) < Math.abs(m[1] - at[i]) ? q : m))[1];
  }
  return at.map((t) => Math.round((t - a) * 100) / 100);
}
