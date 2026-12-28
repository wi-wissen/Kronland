<!-- One box for the whole conversation: only its content changes. Tap: next line, ✕: end the conversation -->
<template>
  <div v-if="current" class="dialogbox frame" role="status" aria-live="polite" data-testid="dialog" @click="next">
    <span class="dlg-seal" :class="{ pic: portrait }" :style="{ '--sp': speaker.color }" aria-hidden="true">
      <img v-if="portrait" :src="portrait" alt="" draggable="false" @error="brokenPortrait = portrait"><template v-else>{{ speaker.initial }}</template>
    </span>
    <div class="dlg-body">
      <b class="dlg-name" data-testid="dialog-speaker">{{ $tr(speaker.name) }}</b>
      <p data-testid="dialog-text" :class="{ spoken: reading }"><template v-if="words"><span v-for="(w, i) in words" :key="i" :class="{ said: i <= word, now: i === word }">{{ w }}{{ i < words.length - 1 ? ' ' : '' }}</span></template><template v-else>{{ $tr(current.text) }}</template></p>
    </div>
    <button class="icon-btn ghost dlg-close" :aria-label="$t('mission.skipTalk')" data-testid="dialog-skip-all" data-no-sound @click.stop="skipAll"><Icon name="close" /></button>
  </div>
</template>

<script>
import { tr } from '../../i18n/index.js';
import { SPEAKERS } from '../../sim/missions/speakers.js';
import { speak, stopSpeech, speechTime, speechLeft } from '../../audio/speech.js';
import { loadVoiceIndex, voiceWords, speakerVoice, splitWords } from '../../audio/voiceLines.js';
import { speakerPortrait } from '../icons/index.js';
import { siteUrl } from '../../paths.js';
import { levelAssetUrl } from '../../levels/assets.js';

const SHOW_MS = 14000;
/** The word lights up a touch before it is heard (s) */
const WORD_LEAD = 0.06;
/** The script may fetch the next line this long before the end of the recording (s), so the answer comes without a gap */
const NEXT_LEAD = 0.3;
/** Longest recording; the box stays this long after a line that no other follows */
const MAX_VOICE_MS = 20000, LINGER_MS = 900;
/** A voice that ends faster than this per letter never spoke (file missing, no speech output): time to read instead */
const MIN_VOICE_MS = 25;
/** A recording that has not started by then waits for the first tap: the line is bright until it does */
const START_MS = 500;

export default {
  name: 'DialogBox',
  props: {
    messages: { type: Array, required: true },
    lang: { type: String, default: 'de' },
    /** Game speed: script dialogues last dur ticks of game time */
    speed: { type: Number, default: 1 },
    /** Clicking away also ends the script's waiting (say blocks) */
    scripted: Boolean,
    /** Own speakers of the level: id → { name, color?, portrait? } */
    speakers: { type: Object, default: () => ({}) },
  },
  /** line: another line is shown; heard: line (seq) spoken to the end; skip: go on, with true leave out the conversation */
  emits: ['skip', 'line', 'heard'],
  data() { return { seen: 0, finished: 0, brokenPortrait: null, words: null, word: -1, reading: false }; },
  computed: {
    /** Oldest message not yet read (order is preserved). */
    current() {
      // Unread ones in sequence (lines of a skipped conversation never show); a loose line more than 10 s of game time
      // older than the newest is obsolete – lines of a script conversation (dur) are paced by the game and all shown
      const open = this.messages.filter((x) => x.seq > this.seen && !x.skipped);
      if (!open.length) return null;
      const newest = open[open.length - 1].tick;
      return open.find((x) => x.dur || x.tick >= newest - 100) ?? null;
    },
    /** Painted portrait of the speaker (heroes, side characters), otherwise a seal with initial letter. */
    portrait() {
      const id = this.current?.speaker;
      const own = id && !SPEAKERS[id] && Object.hasOwn(this.speakers, id) ? levelAssetUrl(this.speakers[id].portrait) : null;
      const p = own ?? (speakerPortrait(id) ? siteUrl(speakerPortrait(id)) : null);
      // A portrait that does not load: the seal with the initial letter instead
      return p && p !== this.brokenPortrait ? p : null;
    },
    /** Further waiting sentences after the current one (the next line takes over at once). */
    waiting() { return this.current ? this.messages.filter((x) => x.seq > this.current.seq).length : 0; },
    speaker() {
      const id = this.current?.speaker;
      if (!id) return { name: { de: 'Erzähler', en: 'Narrator' }, color: '#8a7a5c', initial: '❧' };
      if (SPEAKERS[id]) return SPEAKERS[id];
      const own = Object.hasOwn(this.speakers, id) ? this.speakers[id] : null;
      const name = own?.name ?? id;
      return { name, color: own?.color ?? '#e0a93b', initial: (tr(name, this.lang)[0] ?? '?').toUpperCase() };
    },
  },
  watch: {
    'current.seq': {
      immediate: true,
      handler(seq) {
        this.clearTimers();
        this.stopWords();
        this.$emit('line', this.current ?? null);
        if (!seq) return;
        // Only once the index of the recordings is there (otherwise the first sentence of the mission would stay mute)
        loadVoiceIndex().then(() => { if (this.current?.seq === seq) this.present(seq); });
      },
    },
    /** The next line has arrived while the finished one was still standing there. */
    waiting(n) { if (n && this.finished === this.current?.seq) this.seen = this.finished; },
  },
  beforeUnmount() { this.clearTimers(); this.stopWords(); stopSpeech(); },
  methods: {
    clearTimers() { clearTimeout(this.timer); clearTimeout(this.linger); },
    /** Show and read aloud the line. With a voice it lasts exactly as long as the voice, otherwise the reading time. */
    present(seq) {
      const len = tr(this.current.text, this.lang).length;
      // Script lines without a voice: as long as the simulation waits
      const silent = this.current.dur ? (this.current.dur * 100) / Math.max(0.25, this.speed) : Math.min(SHOW_MS, 6000 + len * 45);
      const t0 = performance.now();
      const voiced = speak(this.current, this.lang, {
        onEnd: () => {
          const took = performance.now() - t0;
          if (this.current?.seq !== seq || took >= len * MIN_VOICE_MS) { this.finish(seq); return; }
          this.stopWords();
          clearTimeout(this.timer);
          this.timerFor = seq;
          this.timer = setTimeout(() => this.finish(seq), silent - took);
        },
      });
      if (voiced) this.followWords();
      // With a voice only a safety net, in case its end is never reported
      if (!voiced || this.timerFor !== seq) this.timer = setTimeout(() => this.finish(seq), voiced ? MAX_VOICE_MS : silent);
    },
    /** Tell the script once that the current line is (almost) heard. */
    heard() {
      const cur = this.current;
      if (!cur || this.told === cur.seq) return;
      this.told = cur.seq;
      if (this.scripted && cur.dur) this.$emit('heard', cur.seq);
    },
    /** The line is over: straight on to the next one; the box only closes if none follows. */
    finish(seq) {
      if (this.current?.seq !== seq || this.finished === seq) return;
      this.clearTimers();
      this.finished = seq;
      this.heard();
      if (this.waiting) this.seen = seq;
      else this.linger = setTimeout(() => { this.seen = Math.max(this.seen, seq); }, LINGER_MS);
    },
    /** Light up the words along with the recording (only recordings with word times). */
    followWords() {
      const text = tr(this.current.text, this.lang), own = this.current.voice;
      const times = own ? null : voiceWords(speakerVoice(this.current.speaker), this.lang, text);
      if (!times) return;
      this.words = splitWords(text);
      const t0 = performance.now();
      const step = () => {
        const t = speechTime();
        if (t !== null) this.word = Math.max(0, times.findLastIndex((x) => x <= t + WORD_LEAD));
        // dim from the start, so the line does not flash; bright while it waits for the first tap and after its end
        this.reading = t !== null || (this.word < 0 && performance.now() - t0 < START_MS);
        if (speechLeft() < NEXT_LEAD && t !== null) this.heard();
        this.frame = requestAnimationFrame(step);
      };
      step();
    },
    stopWords() { cancelAnimationFrame(this.frame); this.words = null; this.word = -1; this.reading = false; },
    /** Skip the whole conversation: all waiting sentences count as read. */
    skipAll() {
      const cur = this.current;
      if (!cur) return;
      this.seen = this.messages[this.messages.length - 1].seq;
      stopSpeech();
      // The script goes on at once and leaves out the rest of this conversation
      if (this.scripted && cur.dur) this.$emit('skip', true);
    },
    /** Tap on the box: on to the next line. */
    next() {
      const cur = this.current;
      if (!cur) return;
      this.seen = cur.seq;
      stopSpeech();
      if (this.scripted && cur.dur) this.$emit('skip', false);
    },
  },
};
</script>

<style>
.dialogbox { cursor: pointer; display: flex; gap: 0.75rem; align-items: flex-start; padding: 0.75rem 0.5rem 0.75rem 0.75rem; flex: none; }
.dlg-seal {
  flex: none; width: 3rem; height: 3rem; border-radius: 50%; display: grid; place-items: center;
  font-family: var(--display); font-size: 1.375rem; font-weight: 700; color: #fff8e6; text-shadow: 0 1px 2px rgba(0, 0, 0, 0.6);
  background: radial-gradient(circle at 35% 30%, color-mix(in srgb, var(--sp) 60%, #fff), var(--sp) 70%);
  box-shadow: inset 0 0 0 2px rgba(255, 255, 255, 0.3), 0 0 0 2px var(--gold-500), 0 0 0 4px var(--wood-950), 0 3px 6px rgba(0, 0, 0, 0.5);
}
.dlg-seal.pic { overflow: hidden; background: #f1ece4; }
.dlg-seal.pic img { width: 100%; height: 100%; object-fit: cover; display: block; }
.dlg-body { flex: 1; min-width: 0; }
.dlg-name { font-family: var(--display); font-size: var(--fs-md); display: block; margin-bottom: 0.125rem; color: var(--gold-200); }
.dlg-body p { margin: 0; font-size: var(--fs-md); line-height: 1.45; }
/* Reading along: what is still to come is dimmer, the word being spoken glows */
.dlg-body p span { transition: opacity 0.12s, color 0.12s; }
.dlg-body p.spoken span { opacity: 0.6; }
.dlg-body p.spoken span.said { opacity: 1; }
.dlg-body p.spoken span.now { color: var(--gold-200); }
@media (prefers-reduced-motion: reduce) { .dlg-body p span { transition: none; } }
.dlg-close { flex: none; width: 2.25rem !important; min-width: 2.25rem !important; min-height: 2.25rem; }
@media (max-width: 640px), (max-height: 480px) and (orientation: landscape) {
  .dlg-seal { width: 2.25rem; height: 2.25rem; font-size: 1.0625rem; }
  .dlg-body p { font-size: var(--fs-sm); }
  .dialogbox { padding: 0.5rem 0.375rem 0.5rem 0.5rem; gap: 0.5rem; }
}
</style>
