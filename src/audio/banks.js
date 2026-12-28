// A bank is a sequence of complete files. decodeAudioData detaches its input, so give
// each decoder its own exact slice. No playback offsets or encoder delay corrections.
import { assetUrl, siteUrl } from '../paths.js';
import { resolvePath } from './manifest.js';

async function fetchAudio(url, priority = 'auto') {
  const r = await fetch(assetUrl(url), { priority });
  if (!r.ok || (r.headers.get('content-type') ?? '').includes('html')) return null;
  return r.arrayBuffer();
}

const START = 'banks/start.bank';

/** Overlap the small starter download with the manifest, only when present in the build. */
export function fetchStarter() {
  const url = siteUrl('audio/') + START;
  return assetUrl(url) === url ? null : fetchAudio(url, 'high').catch(() => null);
}

export class SoundBanks {
  constructor(index = {}, base = 'audio/', starter = null) {
    this.clips = new Map();
    for (const [file, entries] of Object.entries(index ?? {})) {
      if (!/^banks\/[a-z0-9-]+\.bank$/.test(file) || !Array.isArray(entries)) continue;
      const bank = { url: base + file, size: 0, pending: file === START ? starter : null, remaining: entries.length };
      const ranges = new Map();
      for (const row of entries) {
        if (!Array.isArray(row)) break;
        const [name, length] = row;
        const url = resolvePath(name, base);
        const end = bank.size + length;
        if (!url || ranges.has(url) || this.clips.has(url) || !Number.isSafeInteger(length) || length <= 0 || !Number.isSafeInteger(end)) break;
        ranges.set(url, { bank, start: bank.size, end });
        bank.size = end;
      }
      // A broken index invalidates this bank only. Do not shift any later clip.
      if (ranges.size !== entries.length) continue;
      for (const [url, clip] of ranges) this.clips.set(url, clip);
    }
  }

  /** One shared request per bank. AudioEngine caches each resulting decode promise. */
  async read(url) {
    const clip = this.clips.get(url);
    if (!clip) return fetchAudio(url);
    const { bank, start, end } = clip;
    bank.pending ??= fetchAudio(bank.url).catch(() => null);
    const bytes = await bank.pending;
    if (--bank.remaining === 0) bank.pending = null;
    return bytes?.byteLength === bank.size ? bytes.slice(start, end) : null;
  }

  /** Bank order is set at build time. Keep the variant-first order for loose files in development. */
  jobs(groups) {
    const loose = new Set(groups.flat());
    const jobs = new Map();
    for (const [url, { bank }] of this.clips) {
      if (!loose.delete(url)) continue;
      if (!jobs.has(bank)) jobs.set(bank, []);
      jobs.get(bank).push(url);
    }
    const queue = [...jobs.values()];
    for (let i = 0; groups.some(files => i < files.length); i++) {
      for (const files of groups) if (loose.delete(files[i])) queue.push([files[i]]);
    }
    return queue;
  }
}
