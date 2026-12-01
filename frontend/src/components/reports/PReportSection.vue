<script setup lang="ts">
/**
 * The section being written: its kind, title and body, the focus of the
 * studio. The body is the notes' live Markdown editor (`[[` links, `/`
 * blocks, selection toolbar) and autosaves; Ctrl/Cmd+S saves at once. A
 * finding section shows its finding live above the body; generated
 * sections say what the report adds after the text. Final reports show
 * the section read-only. An agent's highlight shows in either view.
 * History opens the section's earlier versions, which can be restored.
 */

import { computed, ref, toRef } from 'vue'
import { useEventListener } from '@vueuse/core'
import PIcon from '@/components/atoms/PIcon.vue'
import PNoteLiveEditor from '@/components/notes/PNoteLiveEditor.vue'
import PNoteMarkdown from '@/components/notes/PNoteMarkdown.vue'
import type { NoteLink } from '@/api/notesTypes'
import type { Report, ReportSection } from '@/api/reportTypes'
import { useReadAgentMark } from '@/composables/useAgentMark'
import { useOpenObject } from '@/composables/useOpenObject'
import { useSectionAutosave } from '@/composables/useSectionAutosave'
import { isLinkKind } from '@/utils/notes/links'
import { parseMarkdown } from '@/utils/notes/markdown'
import { findingNumbers } from '@/utils/reports/finding'
import { GENERATED_KINDS, SECTION_KINDS } from '@/utils/reports/kinds'
import type { IssueTarget, SectionIssues } from '@/utils/reports/validation'
import PReportFindingCard from './PReportFindingCard.vue'
import PReportIssueList from './PReportIssueList.vue'
import PReportSectionHistory from './PReportSectionHistory.vue'
import { isKey } from '@/utils/keys'

interface Props {
  report:  Report
  section: ReportSection
  issues?: SectionIssues
}

const props = defineProps<Props>()

const emit = defineEmits<{ go: [target: IssueTarget] }>()

const GENERATED: Record<string, string> = {
  findings: 'The severity counts and the findings table follow this text in the report.',
  evidence: 'Every finding’s evidence requests follow this text in the report.',
  retest:   'The retest table (Fixed, Risk accepted, Not an issue, Open from each finding’s status) follows this text.',
  appendix: 'The Sources table (each finding’s Phantom id and evidence request ids) follows this text.',
}

const locked = computed<boolean>(() => props.report.locked)
const { title, body, state, savedAt, dirty, problem, conflict, save, saveNow, keepMine, loadTheirs } = useSectionAutosave(toRef(props, 'section'), locked)
const openObject = useOpenObject()
const reading = ref<HTMLElement | null>(null)
const historyOpen = ref<boolean>(false)

useReadAgentMark(reading, () => `report_section:${props.section.id}`, () => body.value)

const kind = computed(() => SECTION_KINDS[props.section.kind])
const number = computed<string | undefined>(() => findingNumbers(props.report.sections).get(props.section.id))
const links = computed(() => new Map<string, NoteLink>(props.section.links.map((link) => [`${link.kind}:${link.id}`, link])))
const blocks = computed(() => parseMarkdown(body.value))
const issueList = computed(() => [...(props.issues?.errors ?? []), ...(props.issues?.warnings ?? [])])

const stateLabel = computed<string>(() => {
  if (state.value === 'saving') return 'Saving…'
  if (state.value === 'error') return 'Not saved'
  if (state.value === 'conflict') return 'Changed elsewhere'
  if (dirty.value) return 'Edited'
  return state.value === 'saved' ? 'Saved' : ''
})

function open(kindName: string, id: number): void {
  if (isLinkKind(kindName)) {
    openObject(kindName, id)
  }
}

useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  if ((event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey && isKey(event, 's')) {
    event.preventDefault()
    void saveNow()
  }
})

defineExpose({ flush: save })
</script>

<template>
  <article class="p-section" :aria-label="`Section: ${section.title}`">
    <div class="p-section__page">
      <div class="p-section__kicker">
        <PIcon :name="kind.icon" :size="13" />
        <span>{{ number ? `${number} · ${kind.label}` : kind.label }}</span>
        <span v-if="!section.included" class="p-section__chip">Excluded from the report</span>
        <span v-if="section.actor === 'agent'" class="p-section__chip">Last written by an agent</span>
        <button type="button" class="p-section__history" title="Earlier versions of this section" @click="historyOpen = true">
          <PIcon name="clock" :size="12" />
          History
        </button>
        <span :key="savedAt" class="p-section__state" :class="[`is-${state}`, { 'is-flash': savedAt && state === 'saved' }]" :title="problem || undefined" aria-live="polite">{{ stateLabel }}</span>
      </div>

      <div v-if="conflict" class="p-section__conflict" role="alert">
        <span>{{ conflict.actor === 'agent' ? 'An agent' : 'Someone' }} saved this section while you were editing. Your edits are not saved yet.</span>
        <button type="button" @click="keepMine">Keep mine</button>
        <button type="button" @click="loadTheirs">Load theirs</button>
      </div>

      <input v-model="title" class="p-section__title" type="text" maxlength="200" placeholder="Section title" aria-label="Section title" :readonly="locked" />

      <div v-if="issueList.length" class="p-section__issues" aria-label="Validation for this section">
        <PReportIssueList :issues="issueList" @go="(target) => emit('go', target)" />
      </div>

      <PReportFindingCard v-if="section.kind === 'finding'" :report="report" :section="section" />

      <p v-if="GENERATED_KINDS.has(section.kind)" class="p-section__generated">
        <PIcon name="layers" :size="13" />
        {{ GENERATED[section.kind] }}
      </p>

      <p v-if="section.note_id !== null" class="p-section__generated">
        <PIcon name="note" :size="13" />
        Embeds note {{ section.note_id }} below this text, read live.
        <button type="button" @click="open('note', section.note_id)">Open note</button>
      </p>

      <div class="p-section__body">
        <div v-if="locked" ref="reading" class="p-section__read" aria-label="Section text">
          <PNoteMarkdown v-if="body.trim()" :blocks="blocks" :reveal="false" :links="links" readonly />
          <p v-else class="p-section__empty">Nothing written in this section.</p>
        </div>

        <PNoteLiveEditor v-else v-model="body" :note-id="null" mode="live" :links="section.links" :mark-key="`report_section:${section.id}`" @open="open" />
      </div>
    </div>

    <PReportSectionHistory v-model:open="historyOpen" :section="section" :locked="locked" :flush="save" />
  </article>
</template>

<style scoped src="./section.css">
.p-section__conflict {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-2);
  background: var(--surface-2);
  font-size: 12.5px;
}

.p-section__conflict span {
  flex: 1;
}

.p-section__conflict button {
  font-weight: 600;
  color: var(--fg);
}
</style>
