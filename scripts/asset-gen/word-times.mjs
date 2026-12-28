// Word times of a recorded line for reading along in the dialogue box, see dialogue.mjs.

import { splitWords } from '../../src/audio/voiceLines.js';

/**
 * Start of every word of a line in the cut file. The service times every character of the take; directions in brackets
 * are left out. Its times drift a little, so they are stretched onto the real start and end of the line.
 * @param {{ characters: string[], character_start_times_seconds: number[], character_end_times_seconds: number[] }} al
 */
export function wordTimes(text, own, al, from, to, a) {
  if (!al) return null;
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
  const words = splitWords(text);
  if (starts.length !== words.length) return null;
  const k = (to - from) / Math.max(0.05, end - starts[0]);
  return starts.map((t) => Math.round((from + (t - starts[0]) * k - a) * 100) / 100);
}
