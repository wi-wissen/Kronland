// Voiced sentences (public/audio/voice/, generated with scripts/asset-gen/voice.mjs, see docs/AUDIO.md#stimmen):
// load the index and find the file for voice + language + text. If a recording is missing, it stays silent or the
// browser reads it aloud – rendering never influences the course of the game.

import { siteUrl } from '../paths.js';

/**
 * Speakers of the missions without their own voice: they borrow the voice of a fitting role (the maids of the course
 * missions speak as the serf woman, the stranger at the forest edge is Orrin). Same table in scripts/asset-gen/voice.mjs.
 */
export const SPEAKER_VOICE = { elderNeighbor: 'elder', kunz: 'bandit', robber: 'prisoner', guard: 'collector', father: 'prisoner', maid: 'serfF', hedda: 'serfF', ilse: 'villager', runaways: 'serf', woodcutter: 'miner', stranger: 'orrin' };

/** Voice of a mission speaker. */
export const speakerVoice = (speaker) => SPEAKER_VOICE[speaker] ?? speaker;

/** Key in the index (same as in the generation script). */
export const voiceKey = (voice, lang, text) => `${voice}|${lang}|${text}`;

/** @type {Record<string, string>|null} */
let index = null;
/** Start of every word of a recording (s), by file. @type {Record<string, number[]>} */
let times = {};
/** @type {Promise<void>|null} */
let loading = null;

/** Load the index once (in the background; until then there are no recordings). */
export function loadVoiceIndex() {
  if (index || loading || typeof fetch === 'undefined') return loading ?? Promise.resolve();
  loading = fetch(siteUrl('audio/voice/index.json'))
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => { index = d?.files ?? {}; times = d?.words ?? {}; })
    .catch(() => { index = {}; });
  return loading;
}

/** Set the index directly (tests). @param {Record<string, string>|null} files @param {Record<string, number[]>} [words] */
export function setVoiceIndex(files, words = {}) { index = files; times = words; loading = null; }

/** Words of a sentence as the dialogue box shows them (whitespace separates; a lone dash belongs to the word before). */
export const splitWords = (text) => text.trim().split(/\s+(?![–—…-]+(?:\s|$))/u).filter(Boolean);

/** Start of every word (s) in the recording of a sentence, or null (none, or it does not fit the text). */
export function voiceWords(voice, lang, text) {
  const w = voice && text ? times[index?.[voiceKey(voice, lang, text)] ?? ''] : null;
  return w && w.length === splitWords(text).length ? w : null;
}

/** Recordings already asked for ahead of time */
const ahead = new Set();
/**
 * Load the recordings of the lines after `msg` into the browser's cache, so the next speaker answers without a delay.
 * @param {{ speaker: string, text: any }[]} lines lines of the mission in the order of its code
 */
export function preloadVoices(lines, msg, lang, count = 3) {
  const at = lines.findIndex((l) => l.speaker === msg.speaker && l.text?.de === msg.text?.de);
  if (at < 0 || typeof fetch === 'undefined') return;
  for (const l of lines.slice(at + 1, at + 1 + count)) {
    const url = voiceFile(speakerVoice(l.speaker), lang, l.text?.[lang]);
    if (!url || ahead.has(url)) continue;
    ahead.add(url);
    fetch(url).then((r) => r.blob()).catch(() => ahead.delete(url));
  }
}

/** URL of the recording or null. */
export function voiceFile(voice, lang, text) {
  const f = voice && text ? index?.[voiceKey(voice, lang, text)] : null;
  return f ? siteUrl(`audio/voice/${f}`) : null;
}
