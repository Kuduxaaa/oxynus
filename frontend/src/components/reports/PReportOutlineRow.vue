<script setup lang="ts">
/**
 * One section in the outline: drag handle, kind icon, title with its
 * kind (or `F-01` for a finding), the validation dot, open comments,
 * attach to the agent conversation, the include toggle and delete (asked in the row: Enter deletes, Escape
 * keeps). Keys on the row: Up/Down move between sections, Alt+Up/Down
 * move this section, Delete asks to delete it, Shift+F10 opens the
 * right-click menu (`utils/menus/report.ts`): open, attach, include or
 * exclude, refresh a finding section, move, delete.
 */

import { computed, nextTick, ref, watch } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { ReportSection } from '@/api/reportTypes'
import { useAttachToAgent } from '@/composables/useAttachToAgent'
import { sectionMenu, type SectionAction } from '@/utils/menus/report'
import { onMenuKey } from '@/utils/menuKey'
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
  first?:     boolean
  last?:      boolean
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
  refresh: []
}>()

const keep = ref<HTMLButtonElement | null>(null)
const level = computed(() => sectionLevel(props.issues))
const count = computed<number>(() => (props.issues?.errors.length ?? 0) + (props.issues?.warnings.length ?? 0))
const kind = computed(() => SECTION_KINDS[props.section.kind])
const items = computed(() => sectionMenu(props.section, { locked: props.locked, first: Boolean(props.first), last: Boolean(props.last) }))

function attach(): void {
  agent.attach([{ kind: 'report_section', id: props.section.id, label: props.section.title }])
}

function run(action: SectionAction): void {
  switch (action) {
    case 'open':    emit('select'); break
    case 'attach':  attach(); break
    case 'include':
    case 'exclude': emit('include'); break
    case 'refresh': emit('refresh'); break
    case 'up':      emit('move', -1); break
    case 'down':    emit('move', 1); break
    case 'delete':  emit('confirm', true); break
  }
}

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
  } else {
    onMenuKey(event)
  }
}
</script>

<template>
  <ContextMenu :modal="false">
    <ContextMenuTrigger as-child>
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
          <button type="button" aria-label="Attach section to the agent conversation" title="Attach to conversation" @click="attach">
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
    </ContextMenuTrigger>

    <PObjectMenu :items="items" :label="section.title" @pick="run" />
  </ContextMenu>
</template>

<style scoped src="./outline-row.css"></style>
