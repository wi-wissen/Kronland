#!/usr/bin/env node
// Spoken dialogue as whole scenes (ElevenLabs Text to Dialogue, eleven_v4): all speakers of a scene in one take, so they
// answer each other instead of reading single sentences. Nothing is cut inside a line; the take is only divided into the
// files of the game, in the breath between two lines. Direction per mission: scripts/asset-gen/dialogue/<mission>.mjs.
//
//   node scripts/asset-gen/dialogue.mjs c1 --dry             # characters that would be billed, no request
//   node scripts/asset-gen/dialogue.mjs c1 [scene …]         # record what is missing (--again: anew)
//   node scripts/asset-gen/dialogue.mjs c1 --cut             # divide existing takes again, no request
//   … --en                                                   # English instead of German
//   … --plain                                                # without direction, as a take of its own (to compare)
//
// Takes stay in DIALOGUE_DIR (default assets-src/voices/scenes, not in Git). Key: ELEVENLABS_API_KEY, or injected by the
// proxy of the cloud environment (then NODE_USE_ENV_PROXY=1).

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { ffmpeg, lineKey, voiceFileName, pool } from './voice.mjs';
import { wordTimes, reported } from './word-times.mjs';
import { speakerVoice } from '../../src/audio/voiceLines.js';

const LANG = process.argv.includes('--en') ? 'en' : 'de';
const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const TAKES = process.env.DIALOGUE_DIR ?? path.join(ROOT, 'assets-src/voices/scenes');
const GAME_DIR = path.join(ROOT, 'public/audio/voice');
/** Voices supplied by ElevenLabs; the narrator (Helmut Stieglbauer) and the elder of Erlenhof (Barbel) from its voice library. */
const VOICES = {
  narrator: process.env.ELEVENLABS_NARRATOR_VOICE_ID ?? 'JiW03c2Gt43XNUQAumRP', elderErlenhof: '2u6kiLUHZQyWv9FSjahn',
  nelia: 'cgSgspJ2msm6clMCkdW9', orrin: 'JBFqnCBsd6RMkjVDRZzb', taran: 'nPczCjzI2devNBz1zQrb', malvor: 'cjVigY5qzO86Huf0OWal',
  villager: 'XrExE9yKIg1WjnnlVkGX', elder: 'pFZP5JQG7iQjIQuC4Bku', collector: 'SOYHLrjzK2X1ezoPC6cr', prisoner: 'CwhRBWXzGAHq8TQ4Fs17',
  merchant: 'pNInz6obpgDQGcFmaJgB', bandit: 'N2lVS1w4EtoT3dr4eOWO', miner: 'pqHfZKP75CvOlQylNhV4', herald: 'onwK4e9ZLuTAKqWW03F9',
  scholar: 'Xb7hH8MSUJpSbSDYk0k2', serf: 'bIHbv24MWmeRgasZH58o', serfF: 'EXAVITQu4vr4xnSDxMaL',
};
/** Silence kept before and after a line (s). */
const LEAD = 0.05, TAIL = 0.15;

/** Text for the model: direction and line. */
const PLAIN = process.argv.includes('--plain');
const spoken = ([, text, direction, say]) => `${PLAIN || !direction ? '' : `[${direction}] `}${(say?.[LANG] ?? text).replace(/\s*…\s*/g, '… ').trim()}`;

async function record(scene, lang, base, tries = 8) {
  const res = await fetch('https://api.elevenlabs.io/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128', {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...(process.env.ELEVENLABS_API_KEY ? { 'xi-api-key': process.env.ELEVENLABS_API_KEY } : {}) },
    body: JSON.stringify({ model_id: 'eleven_v4', language_code: lang, settings: { stability: 0.5 }, seed: Number(process.env.DIALOGUE_SEED ?? 7), inputs: scene.lines.map((l) => ({ text: spoken(l), voice_id: VOICES[speakerVoice(l[0])] })) }),
  });
  if (res.status === 429 && tries > 1) { await new Promise((r) => setTimeout(r, 10000)); return record(scene, lang, base, tries - 1); } // busy, nothing was billed
  if (!res.ok) throw new Error(`${scene.id}: ${res.status} ${(await res.text()).slice(0, 300)}`);
  const d = await res.json();
  fs.mkdirSync(TAKES, { recursive: true });
  fs.writeFileSync(`${base}.mp3`, Buffer.from(d.audio_base64, 'base64'));
  fs.writeFileSync(`${base}.json`, JSON.stringify({ segments: d.voice_segments, alignment: d.alignment }));
}

/** Silent stretches of a recording [[from, to], …] in seconds. */
function silences(file) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', 'silencedetect=n=-42dB:d=0.08', '-f', 'null', '-'], { encoding: 'utf8' }).stderr;
  const from = [...r.matchAll(/silence_start: (-?[\d.]+)/g)].map((m) => +m[1]), to = [...r.matchAll(/silence_end: ([\d.]+)/g)].map((m) => +m[1]);
  return from.map((a, i) => [Math.max(0, a), to[i] ?? Infinity]);
}

/** Divide a take into the files of the game; the loudness is set for the whole scene, a whisper stays a whisper. */
function divide(scene, lang, base, index) {
  const wav = `${base}.wav`;
  ffmpeg(['-i', `${base}.mp3`, '-af', 'loudnorm=I=-18:TP=-1.5:LRA=11', '-ar', '44100', '-ac', '1', wav]);
  const quiet = silences(wav), take = JSON.parse(fs.readFileSync(`${base}.json`, 'utf8')), seg = take.segments ?? take;
  // The reported change of speaker lies up to half a second beside the real one. Choose one breath per change, in
  // order (very short answers have two changes close together), as near as possible, a long breath rather than a short one
  const lines = scene.lines.map((_, i) => seg.filter((s) => s.dialogue_input_index === i));
  lines.forEach((own, i) => { if (!own.length) throw new Error(`${scene.id}: line ${i} missing in the take`); });
  // The reported times drift: a scene runs ahead or behind evenly, so a sudden jump of the difference costs as well.
  const off = (t, [x, y]) => (t < x ? x - t : t > y ? y - t : 0);
  const cost = (t, [x, y]) => { const d = Math.abs(off(t, [x, y])); return d > 0.9 ? Infinity : 0.5 * d + 0.3 * (0.5 - Math.min(0.5, y - x)); };
  let best = quiet.map(() => ({ sum: 0, path: [], off: 0 }));
  for (const own of lines.slice(1)) {
    const before = best, t = own[0].start_time_seconds;
    best = quiet.map((q, k) => {
      const o = off(t, q);
      let from = { sum: Infinity, path: [] };
      before.forEach((x, j) => { const sum = x.sum + Math.abs(o - x.off); if ((x.path.length ? j < k : j <= k) && sum < from.sum) from = { ...x, sum }; });
      return { sum: from.sum + cost(t, q), path: [...from.path, q], off: o };
    });
  }
  const breaths = best.reduce((m, x) => (x.sum < m.sum ? x : m), { sum: Infinity, path: [] });
  if (breaths.sum === Infinity) throw new Error(`${scene.id}: not a pause between every two lines, record the scene again`);
  scene.lines.forEach((l, i) => {
    const own = lines[i];
    const from = i ? breaths.path[i - 1][1] : quiet[0]?.[0] < 0.05 ? quiet[0][1] : 0;
    const last = quiet.at(-1), end = own.at(-1).end_time_seconds;
    const to = i < scene.lines.length - 1 ? breaths.path[i][0] : last && last[1] >= end - 0.1 ? last[0] : end;
    const a = Math.max(0, from - LEAD), b = to + TAIL;
    // the real line is about as long as the reported one; otherwise the take was divided in the wrong pause
    const r = take.alignment && reported(own, take.alignment), told = r ? r.end - r.starts[0] : to - from;
    if (scene.lines.length > 1 && Math.abs(to - from - told) > 0.5) console.log(`CHECK ${scene.id} line ${i}: ${(to - from).toFixed(1)} s cut, ${told.toFixed(1)} s reported`);
    const file = voiceFileName(speakerVoice(l[0]), lang, l[1]), len = b - a, letters = (l[1].match(/\p{L}/gu) ?? []).length;
    ffmpeg(['-ss', a.toFixed(3), '-t', len.toFixed(3), '-i', wav, '-af', `afade=t=in:d=0.01,afade=t=out:st=${Math.max(0, len - 0.03).toFixed(3)}:d=0.03`, '-ar', '24000', '-ac', '1', '-b:a', '64k', path.join(GAME_DIR, file)]);
    index.files[lineKey(speakerVoice(l[0]), lang, l[1])] = file;
    const words = wordTimes(l[1], own, take.alignment, from, to, a, quiet);
    if (words) (index.words ??= {})[file] = words; else { delete index.words?.[file]; console.log(`No word times: ${l[1]}`); }
    console.log(`${scene.id.padEnd(11)}${l[0].padEnd(10)}${len.toFixed(1).padStart(5)} s ${(letters / len).toFixed(1).padStart(5)}/s  ${l[1].slice(0, 60)}`);
  });
  fs.rmSync(wav);
}

const [mission, ...rest] = process.argv.slice(2);
if (!mission) { console.log('node scripts/asset-gen/dialogue.mjs <mission> [--dry|--cut] [scene …]'); process.exit(1); }
const { default: plan } = await import(pathToFileURL(path.join(ROOT, `scripts/asset-gen/dialogue/${mission}.mjs`)).href);
// Lines are written down in German; the English recording takes the text of the same say() call and the same direction
const { missionLines } = await import(pathToFileURL(path.join(ROOT, 'src/sim/missions/dialogLines.js')).href);
const { BARKS } = await import(pathToFileURL(path.join(ROOT, 'src/audio/barks.js')).href);
const said = plan.mission === 'barks' ? plan.scenes.flatMap((s) => Object.values(BARKS[s.id]).flat().map((text) => ({ speaker: s.id, text }))) : missionLines().filter((l) => l.mission === plan.mission),
   textOf = (l) => said.find((x) => x.speaker === l[0] && x.text?.de === l[1])?.text?.[LANG];
const wrong = plan.scenes.flatMap((s) => s.lines).filter((l) => !textOf(l));
for (const l of wrong) { console.log(`Not in the mission: ${l[0]}: ${l[1]}`); process.exitCode = 1; }
for (const x of said) if (!plan.scenes.some((s) => s.lines.some((l) => l[0] === x.speaker && l[1] === x.text?.de))) console.log(`Without direction: ${x.speaker}: ${x.text?.de}`);
if (!wrong.length) for (const s of plan.scenes) s.lines = s.lines.map((l) => [l[0], textOf(l), ...l.slice(2)]);
const names = rest.filter((a) => !a.startsWith('--')), scenes = plan.scenes.filter((s) => !names.length || names.includes(s.id));
const chars = scenes.reduce((n, s) => n + s.lines.reduce((m, l) => m + spoken(l).length, 0), 0);
for (const s of scenes) if (s.lines.reduce((m, l) => m + spoken(l).length, 0) > 2000) { console.log(`Scene ${s.id} is over the 2,000 characters of one request`); process.exitCode = 1; }
console.log(`${scenes.length} scenes, ${scenes.reduce((n, s) => n + s.lines.length, 0)} lines, ${chars} characters`);
if (!rest.includes('--dry') && !process.exitCode) {
  const base = (s) => path.join(TAKES, `${plan.mission}-${LANG}-${s.take ?? s.id}${PLAIN ? '-plain' : ''}`);
  if (!rest.includes('--cut')) {
    // two at a time (the plan allows three); a take that exists is paid for and stays, unless --again
    const todo = scenes.filter((s) => rest.includes('--again') || !fs.existsSync(`${base(s)}.json`));
    await pool(todo.map((s) => () => record(s, LANG, base(s)).catch((e) => console.log(`ERROR ${e.message}`))), 2);
  }
  const file = path.join(GAME_DIR, 'index.json');
  const index = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const s of scenes) try { divide(s, LANG, base(s), index); } catch (e) { console.log(`ERROR ${e.message}`); process.exitCode = 1; }
  fs.writeFileSync(file, JSON.stringify(index, null, 1) + '\n');
}
