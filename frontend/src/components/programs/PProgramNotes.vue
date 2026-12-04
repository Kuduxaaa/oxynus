<script setup lang="ts">
/**
 * Private notes on a program (where to sign in, what is out of bounds in
 * practice, ideas to try), kept on this workstation and never sent to the
 * platform. Saved when the field loses focus or on Ctrl/Cmd+S.
 */

import { ref, watch } from 'vue'
import { bountyApi } from '@/api/resources'
import { useUiStore } from '@/stores/ui'

const props = defineProps<{ programId: number; notes: string | null | undefined }>()

const emit = defineEmits<{ saved: [notes: string | null] }>()

const ui = useUiStore()

const draft = ref<string>(props.notes ?? '')
const state = ref<'idle' | 'saving' | 'saved'>('idle')

watch(() => props.notes, (value) => {
  draft.value = value ?? ''
})

async function save(): Promise<void> {
  if (draft.value === (props.notes ?? '')) return

  state.value = 'saving'

  try {
    await bountyApi.updateProgram(props.programId, { notes: draft.value })
    state.value = 'saved'
    emit('saved', draft.value || null)
  } catch (error) {
    state.value = 'idle'
    ui.fail(error)
  }
}

function onKey(event: KeyboardEvent): void {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
    event.preventDefault()
    void save()
  }
}
</script>

<template>
  <section aria-label="Your notes">
    <header class="p-program-notes__head">
      <h3>Your notes</h3>
      <span class="p-program-notes__state" role="status">{{ state === 'saving' ? 'Saving…' : state === 'saved' ? 'Saved' : 'Only on this workstation' }}</span>
    </header>
    <textarea
      v-model="draft"
      class="p-program-notes__field"
      rows="4"
      maxlength="50000"
      placeholder="Where to sign in, what is off limits in practice, ideas to try…"
      aria-label="Your notes on this program"
      @input="state = 'idle'"
      @blur="save"
      @keydown="onKey"
    />
  </section>
</template>

<style scoped>
.p-program-notes__head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.p-program-notes__state {
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-program-notes__field {
  width: 100%;
  min-height: 84px;
  margin-top: 8px;
  padding: 10px 12px;
  border: 0;
  border-radius: var(--r-2);
  outline: none;
  resize: vertical;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font: inherit;
  font-size: 13px;
  line-height: 1.55;
  color: var(--fg);
}

.p-program-notes__field:focus {
  box-shadow: inset 0 0 0 1px var(--focus);
}
</style>
