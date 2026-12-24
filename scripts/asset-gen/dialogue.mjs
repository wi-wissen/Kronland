#!/usr/bin/env node
// Spoken dialogue as whole scenes (ElevenLabs Text to Dialogue, eleven_v4): all speakers of a scene in one take, so they
// answer each other instead of reading single sentences. Nothing is cut inside a line; the take is only divided into the
// files of the game, in the breath between two lines. Direction per mission: scripts/asset-gen/dialogue/<mission>.mjs.
//
//   node scripts/asset-gen/dialogue.mjs c1 --dry             # characters that would be billed, no request
//   node scripts/asset-gen/dialogue.mjs c1 [scene …]         # record what is missing (--again: anew)
//   node scripts/asset-gen/dialogue.mjs c1 --cut             # divide existing takes again, no request
//
// Takes stay in DIALOGUE_DIR (default assets-src/voices/scenes, not in Git). Key: ELEVENLABS_API_KEY, or injected by the
// proxy of the cloud environment (then NODE_USE_ENV_PROXY=1).

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { ffmpeg, lineKey, voiceFileName, pool } from './voice.mjs';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const TAKES = process.env.DIALOGUE_DIR ?? path.join(ROOT, 'assets-src/voices/scenes');
const GAME_DIR = path.join(ROOT, 'public/audio/voice');
/** Voices supplied by ElevenLabs. */
const VOICES = {
  nelia: 'cgSgspJ2msm6clMCkdW9', orrin: 'JBFqnCBsd6RMkjVDRZzb', villager: 'XrExE9yKIg1WjnnlVkGX',
  collector: 'SOYHLrjzK2X1ezoPC6cr', elder: 'pFZP5JQG7iQjIQuC4Bku',
};
/** Silence kept before and after a line (s). */
const LEAD = 0.05, TAIL = 0.15;

const spoken = ([, text, direction, say]) => `[${direction}] ${(say ?? text).replace(/\s*…\s*/g, '… ').trim()}`;

async function record(scene, lang, base, tries = 8) {
  const res = await fetch('https://api.elevenlabs.io/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128', {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...(process.env.ELEVENLABS_API_KEY ? { 'xi-api-key': process.env.ELEVENLABS_API_KEY } : {}) },
    body: JSON.stringify({ model_id: 'eleven_v4', language_code: lang, settings: { stability: 0.5 }, seed: Number(process.env.DIALOGUE_SEED ?? 7), inputs: scene.lines.map((l) => ({ text: spoken(l), voice_id: VOICES[l[0]] })) }),
  });
  if (res.status === 429 && tries > 1) { await new Promise((r) => setTimeout(r, 10000)); return record(scene, lang, base, tries - 1); } // busy, nothing was billed
  if (!res.ok) throw new Error(`${scene.id}: ${res.status} ${(await res.text()).slice(0, 300)}`);
  const d = await res.json();
  fs.mkdirSync(TAKES, { recursive: true });
  fs.writeFileSync(`${base}.mp3`, Buffer.from(d.audio_base64, 'base64'));
  fs.writeFileSync(`${base}.json`, JSON.stringify(d.voice_segments));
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
  const quiet = silences(wav), seg = JSON.parse(fs.readFileSync(`${base}.json`, 'utf8'));
  // The reported change of speaker lies up to half a second beside the real one: take the breath closest to it
  const breath = (t) => {
    const near = ([x, y]) => (t < x ? x - t : t > y ? t - y : 0);
    const q = [...quiet].sort((p, r) => near(p) - near(r) || r[1] - r[0] - (p[1] - p[0]))[0];
    if (!q || near(q) > 0.5) throw new Error(`${scene.id}: no pause near ${t} s, record the scene again`);
    return q;
  };
  scene.lines.forEach((l, i) => {
    const own = seg.filter((s) => s.dialogue_input_index === i);
    if (!own.length) throw new Error(`${scene.id}: line ${i} missing in the take`);
    const from = i ? breath(own[0].start_time_seconds)[1] : quiet[0]?.[0] < 0.05 ? quiet[0][1] : 0;
    const last = quiet.at(-1), end = own.at(-1).end_time_seconds;
    const to = i < scene.lines.length - 1 ? breath(end)[0] : last && last[1] >= end - 0.1 ? last[0] : end;
    const a = Math.max(0, from - LEAD), b = to + TAIL;
    const file = voiceFileName(l[0], lang, l[1]), len = b - a, letters = (l[1].match(/\p{L}/gu) ?? []).length;
    ffmpeg(['-ss', a.toFixed(3), '-t', len.toFixed(3), '-i', wav, '-af', `afade=t=in:d=0.01,afade=t=out:st=${Math.max(0, len - 0.03).toFixed(3)}:d=0.03`, '-ar', '24000', '-ac', '1', '-b:a', '64k', path.join(GAME_DIR, file)]);
    index.files[lineKey(l[0], lang, l[1])] = file;
    console.log(`${scene.id.padEnd(11)}${l[0].padEnd(10)}${len.toFixed(1).padStart(5)} s ${(letters / len).toFixed(1).padStart(5)}/s  ${l[1].slice(0, 60)}`);
  });
  fs.rmSync(wav);
}

const [mission, ...rest] = process.argv.slice(2);
if (!mission) { console.log('node scripts/asset-gen/dialogue.mjs <mission> [--dry|--cut] [scene …]'); process.exit(1); }
const { default: plan } = await import(pathToFileURL(path.join(ROOT, `scripts/asset-gen/dialogue/${mission}.mjs`)).href);
const names = rest.filter((a) => !a.startsWith('--')), scenes = plan.scenes.filter((s) => !names.length || names.includes(s.id));
const chars = scenes.reduce((n, s) => n + s.lines.reduce((m, l) => m + spoken(l).length, 0), 0);
console.log(`${scenes.length} scenes, ${scenes.reduce((n, s) => n + s.lines.length, 0)} lines, ${chars} characters`);
// Every line must stand in the mission word for word, otherwise the game would not find its recording
const { missionLines } = await import(pathToFileURL(path.join(ROOT, 'src/sim/missions/dialogLines.js')).href);
const said = new Set(missionLines().filter((l) => l.mission === plan.mission).map((l) => `${l.speaker}|${l.text?.[plan.lang]}`)), planned = new Set(plan.scenes.flatMap((s) => s.lines.map((l) => `${l[0]}|${l[1]}`)));
for (const k of planned) if (!said.has(k)) { console.log(`Not in the mission: ${k}`); process.exitCode = 1; }
for (const k of said) if (!planned.has(k)) console.log(`Without direction: ${k}`);
if (!rest.includes('--dry') && !process.exitCode) {
  const base = (s) => path.join(TAKES, `${plan.mission}-${plan.lang}-${s.id}`);
  if (!rest.includes('--cut')) {
    // two at a time (the plan allows three); a take that exists is paid for and stays, unless --again
    const todo = scenes.filter((s) => rest.includes('--again') || !fs.existsSync(`${base(s)}.json`));
    await pool(todo.map((s) => () => record(s, plan.lang, base(s))), 2);
  }
  const file = path.join(GAME_DIR, 'index.json'), index = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const s of scenes) divide(s, plan.lang, base(s), index);
  fs.writeFileSync(file, JSON.stringify(index, null, 1) + '\n');
}
