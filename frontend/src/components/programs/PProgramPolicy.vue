<script setup lang="ts">
/**
 * A program's policy as the platform gave it, shown as data (links are
 * not followed), with its earlier versions: each fetch that changed the
 * text is kept, and the picker shows any of them.
 */

import { computed, ref, watch } from 'vue'
import PNoteMarkdown from '@/components/notes/PNoteMarkdown.vue'
import { bountyApi } from '@/api/resources'
import type { PolicyVersion } from '@/api/bountyTypes'
import type { NoteLink } from '@/api/notesTypes'
import { parseMarkdown } from '@/utils/notes/markdown'

const props = defineProps<{ programId: number; policy: string | null }>()

const NO_LINKS = new Map<string, NoteLink>()

const versions = ref<PolicyVersion[]>([])
const shown = ref<number>(0)

const text = computed<string>(() => versions.value[shown.value]?.text ?? props.policy ?? '')
const blocks = computed(() => parseMarkdown(text.value))

async function load(): Promise<void> {
  versions.value = await bountyApi.policyHistory(props.programId).catch(() => [])
  shown.value = 0
}

watch(() => [props.programId, props.policy], load, { immediate: true })
</script>

<template>
  <section v-if="text" aria-label="Policy">
    <header class="p-program-policy__head">
      <h3>Policy</h3>
      <select v-if="versions.length > 1" v-model.number="shown" aria-label="Policy version">
        <option v-for="(item, index) in versions" :key="item.id" :value="index">{{ index === 0 ? 'Current' : 'Earlier' }} · {{ new Date(item.fetched_at).toLocaleString() }}</option>
      </select>
    </header>
    <p v-if="shown > 0" class="p-program-policy__old" role="status">An earlier version, replaced {{ new Date(versions[shown - 1]!.fetched_at).toLocaleDateString() }}.</p>
    <div class="p-program-policy__text">
      <PNoteMarkdown :blocks="blocks" :reveal="false" :links="NO_LINKS" readonly />
    </div>
  </section>
</template>

<style scoped>
.p-program-policy__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.p-program-policy__head select {
  height: 28px;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-1);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12px;
  color: var(--fg);
}

.p-program-policy__old {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--warn);
}

.p-program-policy__text {
  margin-top: 10px;
  padding: 14px 16px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-soft);
  max-height: 520px;
  overflow: auto;
}
</style>
