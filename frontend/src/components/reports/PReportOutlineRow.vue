<script setup lang="ts">
/**
 * One section in the outline: drag handle, kind icon, title with its
 * kind (or `F-01` for a finding), the validation dot, open comments,
 * attach to the agent conversation, the include toggle and delete (asked in the row: Enter deletes, Escape
 * keeps). Keys on the row: Up/Down move between sections, Alt+Up/Down
 * move this section, Delete asks to delete it.
 */

import { computed, nextTick, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import type { ReportSection } from '@/api/reportTypes'
import { useAttachToAgent } from '@/composables/useAttachToAgent'
import { SECTION_KINDS } from '@/utils/reports/kinds'
import { sectionLevel, type SectionIssues } from '@/utils/reports/validation'

interface Props {
  section:    ReportSection
  active:     boolean
  number?:    string
  issues?:    SectionIssues
  locked:     boolean
  faded:      boolean
  confirming: boolean
}

const props = defineProps<Props>()

const agent = useAttachToAgent()

const emit = defineEmits<{
  select:  []
  include: []
  move:    [delta: number]
  step:    [delta: number]
  confirm: [start: boolean]
  remove:  []
}>()

const keep = ref<HTMLButtonElement | null>(null)
const level = computed(() => sectionLevel(props.issues))
const count = computed<number>(() => (props.issues?.errors.length ?? 0) + (props.issues?.warnings.length ?? 0))
const kind = computed(() => SECTION_KINDS[props.section.kind])

watch(() => props.confirming, async (on) => {
  if (on) {
    await nextTick()
    keep.value?.focus()
  }
})

function onKey(event: KeyboardEvent): void {
  if ((event.key === 'ArrowUp' || event.key === 'ArrowDown') && !event.ctrlKey && !event.metaKey) {
    event.preventDefault()

    const delta = event.key === 'ArrowUp' ? -1 : 1

    if (event.altKey) {
      !props.locked && emit('move', delta)
    } else {
      emit('step', delta)
    }
  } else if (event.key === 'Delete' && !props.locked) {
    event.preventDefault()
    emit('confirm', true)
  }
}
</script>

<template>
  <div class="p-outline-row" :class="{ 'is-active': active, 'is-excluded': !section.included, 'is-faded': faded, 'is-confirming': confirming }">
    <span v-if="!locked" class="p-outline-row__grip" aria-hidden="true" data-grip><PIcon name="grip" :size="12" /></span>

    <button
      type="button"
      class="p-outline-row__main"
      data-outline-row
      :aria-current="active ? 'true' : undefined"
      :aria-keyshortcuts="locked ? undefined : 'Alt+ArrowUp Alt+ArrowDown Delete'"
      @click="emit('select')"
      @keydown="onKey"
    >
      <PIcon :name="kind.icon" :size="13" class="p-outline-row__kind" />
      <span class="p-outline-row__text">
        <span class="p-outline-row__title">{{ section.title }}</span>
        <span class="p-outline-row__sub">
          {{ number ?? kind.label }}<template v-if="!section.included"> · excluded</template><template v-else-if="faded"> · technical only</template>
        </span>
      </span>
      <span v-if="level" class="p-outline-row__dot" :class="`is-${level}`" :aria-label="`${count} ${count === 1 ? 'issue' : 'issues'}`" :title="`${count} ${count === 1 ? 'issue' : 'issues'}`" />
      <span v-if="section.open_comments" class="p-outline-row__comments" :aria-label="`${section.open_comments} open comments`"><PIcon name="comment" :size="11" />{{ section.open_comments }}</span>
    </button>

    <template v-if="confirming">
      <span class="p-outline-row__ask" @keydown.esc.stop.prevent="emit('confirm', false)">
        <button ref="keep" type="button" @click="emit('confirm', false)">Keep</button>
        <button type="button" class="is-danger" @click="emit('remove')">Delete</button>
      </span>
    </template>

    <span v-else class="p-outline-row__tools">
      <button type="button" aria-label="Attach section to the agent conversation" title="Attach to conversation" @click="agent.attach([{ kind: 'report_section', id: section.id, label: section.title }])">
        <PIcon name="agent" :size="12" />
      </button>
      <button v-if="!locked" type="button" :aria-pressed="section.included" :aria-label="section.included ? 'Exclude from the report' : 'Include in the report'" :title="section.included ? 'Exclude' : 'Include'" @click="emit('include')">
        <PIcon :name="section.included ? 'eye' : 'plus'" :size="12" />
      </button>
      <button v-if="!locked" type="button" aria-label="Delete section" title="Delete" @click="emit('confirm', true)">
        <PIcon name="trash" :size="12" />
      </button>
    </span>
  </div>
</template>

<style scoped src="./outline-row.css"></style>
