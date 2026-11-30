<script setup lang="ts">
/**
 * One asset in detail: its value and type, the review decision (accept,
 * ignore, back to discovered), its bookmark, tags and note, its custom
 * fields, scope,
 * confidence and when it was first
 * and last seen; which sources saw it and how often; its attributes;
 * its relations to other assets, findings and targets; its latest
 * observations; and its history. Discovery never grants testing
 * permission: scope is shown, not changed, here.
 */

import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectAnnotations from '@/components/annotations/PObjectAnnotations.vue'
import PAssetFields from './PAssetFields.vue'
import type { AssetDetail, AssetReview } from '@/api/assetTypes'
import { fmtRel } from '@/utils/time'

interface Props {
  asset: AssetDetail
}

defineProps<Props>()

const emit = defineEmits<{
  review: [value: AssetReview]
  fields: [value: Record<string, string>]
  close:  []
}>()

function detailText(details: Record<string, unknown>): string {
  return Object.entries(details).slice(0, 4).map(([key, value]) => `${key}: ${typeof value === 'object' ? JSON.stringify(value) : String(value)}`).join(' · ')
}
</script>

<template>
  <aside class="p-asset-inspector" :aria-label="`Asset ${asset.value}`" @keydown.esc="emit('close')">
    <header>
      <div>
        <small>{{ asset.type.replace('_', ' ') }}</small>
        <h2>{{ asset.value }}</h2>
      </div>
      <button type="button" class="p-asset-inspector__close" aria-label="Close" @click="emit('close')"><PIcon name="close" :size="14" /></button>
    </header>

    <div class="p-asset-inspector__review" role="group" aria-label="Review">
      <PButton :variant="asset.review === 'accepted' ? 'accent' : 'ghost'" size="sm" @click="emit('review', 'accepted')">Accept</PButton>
      <PButton :variant="asset.review === 'ignored' ? 'accent' : 'ghost'" size="sm" @click="emit('review', 'ignored')">Ignore</PButton>
      <PButton v-if="asset.review !== 'discovered'" variant="ghost" size="sm" @click="emit('review', 'discovered')">Back to discovered</PButton>
    </div>

    <PObjectAnnotations kind="asset" :object-id="asset.id" />

    <dl class="p-asset-inspector__facts">
      <div><dt>Scope</dt><dd>{{ asset.scope === 'in' ? 'In scope' : asset.scope === 'out' ? 'Out of scope' : 'Unknown' }}</dd></div>
      <div><dt>Confidence</dt><dd>{{ Math.round(asset.confidence * 100) }}%</dd></div>
      <div><dt>First seen</dt><dd>{{ fmtRel(new Date(asset.first_seen_at)) }}</dd></div>
      <div><dt>Last seen</dt><dd>{{ fmtRel(new Date(asset.last_seen_at)) }}</dd></div>
      <div><dt>Observations</dt><dd>{{ asset.observation_count }}</dd></div>
      <div><dt>Findings</dt><dd>{{ asset.finding_count }}</dd></div>
    </dl>

    <PAssetFields :fields="asset.custom_fields" @save="(value) => emit('fields', value)" />

    <section v-if="Object.keys(asset.sources).length">
      <h3>Seen by</h3>
      <ul class="p-asset-inspector__list">
        <li v-for="(source, name) in asset.sources" :key="name">
          <span>{{ String(name).replace('_', ' ') }}</span>
          <small>{{ source.count }}× · {{ Math.round(source.confidence * 100) }}%{{ source.last_seen ? ` · ${fmtRel(new Date(source.last_seen))}` : '' }}</small>
        </li>
      </ul>
    </section>

    <section v-if="Object.keys(asset.attributes).length">
      <h3>Attributes</h3>
      <dl class="p-asset-inspector__attrs">
        <div v-for="(value, key) in asset.attributes" :key="key"><dt>{{ key }}</dt><dd>{{ typeof value === 'object' ? JSON.stringify(value) : value }}</dd></div>
      </dl>
    </section>

    <section v-if="asset.relations.length">
      <h3>Relations</h3>
      <ul class="p-asset-inspector__list">
        <li v-for="relation in asset.relations" :key="relation.id">
          <span>{{ relation.relation.replace('_', ' ') }} {{ relation.direction === 'in' ? '←' : '→' }} <strong :class="{ 'is-missing': relation.peer.missing }">{{ relation.peer.label }}</strong></span>
          <small>{{ relation.peer.type ?? relation.peer.kind }} · {{ Math.round(relation.confidence * 100) }}%</small>
        </li>
      </ul>
    </section>

    <section v-if="asset.observations.length">
      <h3>Latest observations</h3>
      <ul class="p-asset-inspector__list">
        <li v-for="item in asset.observations" :key="item.id">
          <span>{{ item.source_kind.replace('_', ' ') }} <code>{{ item.source_ref }}</code><em v-if="item.exists === false"> (gone)</em></span>
          <small>{{ fmtRel(new Date(item.observed_at)) }}{{ Object.keys(item.details).length ? ` · ${detailText(item.details)}` : '' }}</small>
        </li>
      </ul>
    </section>

    <section v-if="asset.history.length">
      <h3>History</h3>
      <ul class="p-asset-inspector__list">
        <li v-for="event in asset.history" :key="event.id">
          <span>{{ event.kind.replace('_', ' ') }} <small>by {{ event.actor }}</small></span>
          <small>{{ event.created_at ? fmtRel(new Date(event.created_at)) : '' }}{{ Object.keys(event.details).length ? ` · ${detailText(event.details)}` : '' }}</small>
        </li>
      </ul>
    </section>
  </aside>
</template>

<style scoped src="./asset-inspector.css"></style>
