<template>
  <!-- Property card: what the tool places next, or what is selected on the map -->
  <section class="ed-card frame" :class="{ compact }" data-testid="thing-panel">
    <header class="ed-card-head">
      <Icon v-if="icon" :name="icon" />
      <b>{{ title }}</b>
      <span v-if="selection" class="ed-card-at num">{{ $t('editor.thing.at', { x: selection.rect.x, y: selection.rect.y }) }}</span>
      <button v-if="selection" class="icon-btn ghost" :aria-label="$t('common.close')" data-testid="thing-close" @click="$emit('close')"><Icon name="close" /></button>
    </header>
    <div v-if="thing" class="ed-card-body">
      <!-- Building -->
      <template v-if="thing.kind === 'building'">
        <label v-if="!selection">{{ $t('editor.thing.type') }}
          <select :value="thing.type" data-testid="thing-type" @change="setType($event.target.value)"><option v-for="b in buildings" :key="b" :value="b">{{ $name.building(b) }}</option></select>
        </label>
        <label v-if="levels.length > 1">{{ $t('editor.thing.level') }}
          <select :value="thing.level ?? 0" data-testid="thing-level" @change="set({ level: +$event.target.value })"><option v-for="(l, i) in levels" :key="i" :value="i">{{ i + 1 }} · {{ l }}</option></select>
        </label>
        <label v-if="states.length > 1">{{ $t('editor.thing.state') }}
          <select :value="thing.state ?? 'done'" data-testid="thing-state" @change="set({ state: $event.target.value === 'done' ? undefined : $event.target.value })"><option v-for="s in states" :key="s" :value="s">{{ $t('editor.thing.state.' + s) }}</option></select>
        </label>
      </template>
      <!-- Figure -->
      <template v-else>
        <label v-if="!selection">{{ $t('editor.thing.kind') }}
          <select :value="thing.kind" data-testid="thing-kind" @change="setKind($event.target.value)"><option v-for="k in kinds" :key="k" :value="k">{{ $t('editor.thing.kind.' + k) }}</option></select>
        </label>
        <template v-if="thing.kind === 'troop'">
          <label>{{ $t('editor.thing.kind.troop') }}
            <select :value="thing.def" data-testid="thing-def" @change="set({ def: $event.target.value, soldiers: undefined })"><option v-for="u in units" :key="u" :value="u">{{ $name.unit(u) }}</option></select>
          </label>
          <label v-if="maxSoldiers">{{ $t('editor.thing.soldiers') }}
            <input type="number" min="0" :max="maxSoldiers" :value="thing.soldiers ?? maxSoldiers" class="ed-num" data-testid="thing-soldiers" @change="set({ soldiers: Math.max(0, Math.min(maxSoldiers, Math.trunc(+$event.target.value) || 0)) })">
          </label>
        </template>
        <label v-if="thing.kind === 'hero'">{{ $t('editor.thing.kind.hero') }}
          <select :value="thing.hero" data-testid="thing-hero" @change="set({ hero: $event.target.value })"><option v-for="h in heroes" :key="h" :value="h">{{ $name.hero(h) }}</option></select>
        </label>
        <label v-if="thing.kind === 'npc'">{{ $t('editor.thing.look') }}
          <select :value="thing.look" data-testid="thing-look" @change="set({ look: $event.target.value })"><option v-for="l in looks" :key="l" :value="l">{{ lookName(l) }}</option></select>
        </label>
      </template>
      <label v-if="thing.kind !== 'npc'">{{ $t('editor.thing.owner') }}
        <select :value="String(thing.owner)" data-testid="thing-owner" @change="setOwner($event.target.value)"><option v-for="o in owners" :key="o.id" :value="String(o.id)">{{ o.label }}</option></select>
      </label>
      <label v-if="thing.kind === 'troop' && thing.owner === 'bandits' && camps.length">{{ $t('editor.thing.guards') }}
        <select :value="thing.guards ?? ''" data-testid="thing-guards" @change="set({ guards: $event.target.value || undefined })"><option value="">{{ $t('editor.thing.guardsAuto') }}</option><option v-for="c in camps" :key="c" :value="c">{{ c }}</option></select>
      </label>
      <template v-if="selection">
        <label v-if="thing.type === 'banditCamp' && thing.owner === 'bandits'">{{ $t('editor.thing.radius') }}
          <input type="number" min="0" max="64" :value="thing.r ?? 7" class="ed-num" data-testid="thing-radius" @change="set({ r: Math.max(0, Math.min(64, Math.trunc(+$event.target.value) || 0)) })">
        </label>
        <!-- Names are for mission scripts: maps for free games only need them to tell camps apart -->
        <label v-if="scripted || thing.type === 'banditCamp'" class="wide">{{ $t('editor.thing.name') }}
          <input :value="thing.name ?? ''" :placeholder="$t('editor.thing.namePlaceholder')" maxlength="64" data-testid="thing-name" @change="setName($event)">
          <code v-if="thing.name && thing.kind !== 'npc' && scripted" class="ed-card-code">{{ $t('editor.thing.nameHint', { name: thing.name }) }}</code>
        </label>
        <template v-if="thing.kind === 'npc'">
          <label>{{ $t('editor.thing.titleDe') }}<input :value="textOf('de')" data-testid="thing-title-de" @change="setText('de', $event.target.value)"></label>
          <label>{{ $t('editor.thing.titleEn') }}<input :value="textOf('en')" @change="setText('en', $event.target.value)"></label>
        </template>
      </template>
    </div>
    <!-- Trees, piles, sites -->
    <div v-else-if="selection" class="ed-card-body">
      <label v-if="selection.node?.kind === 'pile'">{{ $t('editor.res') }}
        <select :value="selection.node.res" @change="set({ res: $event.target.value })"><option v-for="r in resources" :key="r" :value="r">{{ $name.res(r) }}</option></select>
      </label>
      <label v-if="selection.node">{{ $t('editor.amount') }}<input type="number" min="1" max="5000" :value="selection.node.amount" class="ed-num" data-testid="thing-amount" @change="set({ amount: +$event.target.value })"></label>
      <label v-if="selection.target.type === 'shaft'">{{ $t('editor.res') }}
        <select :value="selection.res" @change="set({ res: $event.target.value })"><option v-for="r in ['clay', 'stone', 'iron', 'sulfur']" :key="r" :value="r">{{ $name.res(r) }}</option></select>
      </label>
      <p v-if="note" class="ed-note wide">{{ note }}</p>
    </div>
    <button v-if="removable" class="ed-card-del" data-testid="thing-remove" @click="$emit('remove')"><Icon name="trash" />{{ $t('editor.thing.remove') }}</button>
  </section>
</template>

<script>
import { BUILDINGS } from '../../sim/data/buildings.js';
import { UNITS, HERO_IDS } from '../../sim/data/units.js';
import { RESOURCES } from '../../sim/data/resources.js';

/** Looks for talk figures: people of the village and the heroes (roles of the character manifest). */
const LOOKS = ['npc.elder', 'npc.woodcutter', 'serf', 'worker.farmer', 'worker.miner', 'worker.smith', 'worker.scholar', 'worker.priest', 'worker.trader', 'worker.alchemist', 'soldier.sword', 'bandit', ...HERO_IDS.map((h) => `hero.${h}`)];
/** Bridges only stand at their sites, always finished */
const ORDER = ['residence', 'farm', 'villageCenter', 'headquarters', 'banditCamp', 'barracks', 'archery', 'stable', 'foundry', 'tower', 'clayMine', 'stoneMine', 'ironMine', 'sulfurMine', 'brickworks', 'sawmill', 'stonemason', 'smithy', 'alchemist', 'bank', 'storehouse', 'university', 'chapel', 'bridge'];

export default {
  name: 'ThingPanel',
  props: {
    /** Selected target of the map (EditorView.selection()) or null */
    selection: { type: Object, default: null },
    /** What the tool places next (without a selection) */
    template: { type: Object, default: null },
    /** Players of the scenario in their order: owners of buildings and figures */
    players: { type: Array, required: true },
    camps: { type: Array, default: () => [] },
    /** Has the scenario code that uses names? */
    scripted: Boolean,
    compact: Boolean,
  },
  emits: ['set', 'remove', 'close'],
  data: () => ({
    buildings: [...ORDER, ...Object.keys(BUILDINGS).filter((b) => !ORDER.includes(b))], units: Object.keys(UNITS), heroes: HERO_IDS, looks: LOOKS, resources: RESOURCES,
    kinds: ['troop', 'serf', 'hero', 'npc'],
  }),
  computed: {
    thing() { return this.selection ? this.selection.thing ?? null : this.template; },
    levels() { return this.thing?.type ? BUILDINGS[this.thing.type].levels.map((_, i) => this.$name.building(this.thing.type, i)) : []; },
    states() { return this.thing?.type === 'bridge' ? ['done'] : ['done', 'site', 'ruin']; },
    maxSoldiers() { return UNITS[this.thing?.def]?.soldiers ?? 0; },
    owners() {
      let n = 0;
      const out = [];
      for (const p of this.players) {
        if (p.kind === 'village') out.push({ id: p.name, label: p.name });
        else if (p.kind !== 'bandits') { out.push({ id: n, label: n ? this.$t('editor.thing.owner.n', { n: n + 1 }) : this.$t('editor.thing.owner.0') }); n++; }
      }
      out.push({ id: 'bandits', label: this.$t('editor.bandits') });
      return out;
    },
    icon() {
      const t = this.thing;
      if (t) return t.kind === 'building' ? `b-${t.type}` : t.kind === 'hero' ? `hero-${t.hero}` : t.kind === 'serf' ? 'serf' : t.kind === 'troop' ? 'soldiers' : 'scroll';
      const k = this.selection?.target.type;
      return k === 'node' ? (this.selection.node.kind === 'tree' ? 'wood' : this.selection.node.res) : k === 'spot' ? 'b-villageCenter' : k === 'shaft' ? this.selection.res : k === 'bridge' ? 'b-bridge' : k === 'place' ? 'target' : 'banner';
    },
    title() {
      const t = this.thing, s = this.selection;
      if (!s) return this.$t(`editor.thing.new.${t.kind === 'building' ? 'building' : 'figure'}`);
      if (t) {
        if (t.kind === 'building') return this.$name.building(t.type, t.level ?? 0);
        if (t.kind === 'hero') return this.$name.hero(t.hero);
        if (t.kind === 'troop') return this.$name.unit(t.def);
        return this.$t(`editor.thing.kind.${t.kind}`);
      }
      const k = s.target.type;
      if (k === 'node') return this.$t(`editor.kind.${s.node.kind}`);
      if (k === 'start') return this.$t('editor.startOf', { n: s.target.p + 1 });
      if (k === 'hero') return this.$name.hero(s.target.hero);
      if (k === 'item') return this.$t('editor.item');
      return this.$t(`editor.thing.${k}`, { name: s.target.name ?? '' });
    },
    note() {
      const t = this.selection?.target;
      if (t?.type === 'start') return this.$t('editor.thing.start', { n: t.p + 1 });
      if (t?.type === 'hero') return this.$t('editor.thing.hero', { n: t.owner + 1 });
      return '';
    },
    removable() { return !!this.selection && !['start', 'hero', 'place'].includes(this.selection.target.type); },
  },
  methods: {
    set(patch) { this.$emit('set', patch); },
    setType(type) { this.set({ type, level: undefined, state: type === 'bridge' ? undefined : this.thing.state, ...(type === 'banditCamp' ? { owner: 'bandits' } : this.thing.type === 'banditCamp' ? { owner: 0 } : {}) }); },
    /** Another kind of figure: only the fields that belong to it. */
    setKind(kind) {
      const none = { def: undefined, soldiers: undefined, guards: undefined, hero: undefined, look: undefined };
      const owner = this.thing.owner ?? 0;
      this.set({ ...none, kind, owner: kind === 'npc' ? undefined : owner, ...(kind === 'troop' ? { def: 'sword1' } : kind === 'hero' ? { hero: 'orrin' } : kind === 'npc' ? { look: LOOKS[0] } : {}) });
    },
    setOwner(v) { this.set({ owner: /^\d+$/.test(v) ? +v : v, ...(v === 'bandits' ? {} : { guards: undefined }) }); },
    setName(ev) { this.set({ name: ev.target.value.trim() || undefined }); this.$nextTick(() => { ev.target.value = this.thing?.name ?? ''; }); },
    textOf(l) { const t = this.thing.title; return typeof t === 'string' ? t : t?.[l] ?? ''; },
    setText(l, v) { const t = { de: this.textOf('de'), en: this.textOf('en'), [l]: v.trim() }; this.set({ title: t.de || t.en ? t : undefined }); },
    lookName(l) { return l.startsWith('hero.') ? this.$name.hero(l.slice(5)) : this.$t(`editor.look.${l}`); },
  },
};
</script>

<style>
.ed-card { position: absolute; z-index: 6; left: calc(13.75rem + var(--safe-l)); bottom: calc(3rem + var(--safe-b)); width: 19rem; max-height: calc(100dvh - 9rem); overflow-y: auto; padding: 0.625rem 0.75rem 0.75rem; display: flex; flex-direction: column; gap: 0.5rem; }
.ed-card-head { display: flex; align-items: center; gap: 0.5rem; }
.ed-card-head > .ico { width: 1.75rem; height: 1.75rem; flex: none; }
.ed-card-head > b { flex: 1; color: var(--gold-200); font-family: var(--display); font-size: var(--fs-lg); line-height: 1.15; }
.ed-card-head > .icon-btn { margin: -0.25rem -0.25rem -0.25rem 0; }
.ed-card-at { color: var(--ink-dim); font-size: var(--fs-xs); white-space: nowrap; }
.ed-card-body { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
.ed-card-body label { display: flex; flex-direction: column; gap: 0.2rem; min-width: 0; font-size: var(--fs-xs); color: var(--ink-muted); }
.ed-card-body label > select, .ed-card-body label > input { width: 100%; min-width: 0; }
.ed-card-body .wide { grid-column: 1 / -1; }
.ed-card-code { color: var(--gold-100); font-size: 0.75rem; }
.ed-card-del { display: inline-flex; align-items: center; justify-content: center; gap: 0.375rem; min-height: 2.25rem; }
.ed-card-del .ico { width: 1.25rem; height: 1.25rem; }
/* Phone: a flat card right above the tools, the map stays visible */
.ed-card.compact { left: calc(0.5rem + var(--safe-l)); right: calc(0.5rem + var(--safe-r)); width: auto; bottom: calc(7rem + var(--safe-b)); max-height: 34dvh; padding: 0.5rem; gap: 0.375rem; }
.ed-card.compact .ed-card-body { grid-template-columns: repeat(auto-fit, minmax(8.5rem, 1fr)); gap: 0.375rem; }
.ed-card.compact .ed-card-body select, .ed-card.compact .ed-card-body input { min-height: 2.5rem; }
</style>
