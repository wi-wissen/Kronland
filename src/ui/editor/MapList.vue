<template>
  <!-- Own maps saved in this browser (src/save/maps.js): start menu (choose) and editor (open) -->
  <div class="mp-list" role="listbox" :aria-label="$t('maps.pick')" data-testid="map-list">
    <div v-for="m in maps" :key="m.id" class="mp-row" :class="{ active: m.id === selected }">
      <button class="mp-pick" role="option" :aria-selected="m.id === selected" :data-testid="'map-' + m.id" @click="$emit('pick', m)">
        <b>{{ $tr(m.title) || '–' }}</b>
        <small>{{ $t(m.seats > 1 ? 'maps.info' : 'maps.infoOne', { size: m.size, n: m.seats }) }}<template v-if="m.file"> · {{ $t('maps.fromFile') }}</template></small>
      </button>
      <template v-if="deletable && !m.file">
        <button v-if="asking !== m.id" class="icon-btn ghost" :aria-label="$t('maps.delete')" data-testid="map-delete" @click="asking = m.id"><Icon name="trash" /></button>
        <button v-else class="mp-sure" data-testid="map-delete-sure" @click="asking = null; $emit('delete', m)">{{ $t('maps.deleteSure') }}</button>
      </template>
    </div>
  </div>
</template>

<script>
export default {
  name: 'MapList',
  props: { maps: { type: Array, required: true }, selected: { type: String, default: null }, deletable: Boolean },
  emits: ['pick', 'delete'],
  data: () => ({ asking: null }),
};
</script>

<style>
.mp-list { display: flex; flex-direction: column; gap: 0.25rem; max-height: 13rem; overflow-y: auto; }
.mp-row { display: flex; align-items: stretch; gap: 0.25rem; }
.mp-pick { flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; gap: 0.0625rem; text-align: left; padding: 0.4375rem 0.75rem; min-height: var(--touch); }
.mp-pick b { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mp-pick small { color: var(--ink-muted); font-weight: 400; }
.mp-row.active .mp-pick { box-shadow: inset 0 0 0 2px var(--gold-300); color: var(--gold-100); }
.mp-sure { flex: none; color: var(--warn); }
</style>
