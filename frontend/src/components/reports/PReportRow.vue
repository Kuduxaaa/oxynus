<script setup lang="ts">
/**
 * One report in the sidebar: title (search words highlighted), template,
 * finding count, open comments, a lock when final, and the last change
 * (the exact time on hover). Click or Enter opens it. Right click (or
 * Shift+F10) opens its menu (`utils/menus/report.ts`); F2 renames in
 * place and Delete asks to delete it in the row.
 */

import { computed, nextTick, ref } from 'vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PObjectMenu from '@/components/molecules/PObjectMenu.vue'
import PRowConfirm from '@/components/molecules/PRowConfirm.vue'
import PHighlightText from '@/components/notes/PHighlightText.vue'
import { ContextMenu, ContextMenuTrigger } from '@/components/ui/context-menu'
import type { ReportSummary } from '@/api/reportTypes'
import type { ReportExportKind } from '@/composables/useReportExport'
import { useObjectMenu } from '@/composables/useObjectMenu'
import { useReportRowActions } from '@/composables/useReportRowActions'
import { reportMenu, type ReportAction } from '@/utils/menus/report'
import { onMenuKey } from '@/utils/menuKey'
import { TEMPLATE_LABELS } from '@/utils/reports/kinds'
import { fmtRel } from '@/utils/time'

interface Props {
  report: ReportSummary
  active: boolean
  query:  string
}

const props = defineProps<Props>()

const emit = defineEmits<{ open: []; export: [kind: ReportExportKind] }>()

const menu = useObjectMenu()
const actions = useReportRowActions()

const renaming = ref<boolean>(false)
const confirming = ref<boolean>(false)
const busy = ref<boolean>(false)
const draft = ref<string>('')
const field = ref<HTMLInputElement | null>(null)
const row = ref<HTMLButtonElement | null>(null)

const changed = computed<string>(() => props.report.updated_at ?? props.report.created_at ?? '')
const findings = computed<string>(() => `${props.report.finding_count} ${props.report.finding_count === 1 ? 'finding' : 'findings'}`)
const items = computed(() => reportMenu(props.report))

function refocus(): void {
  void nextTick(() => row.value?.focus())
}

async function startRename(): Promise<void> {
  if (props.report.locked) {
    return
  }

  draft.value = props.report.title
  renaming.value = true
  await nextTick()
  field.value?.select()
}

function finishRename(save: boolean): void {
  if (!renaming.value) {
    return
  }

  renaming.value = false

  if (save) {
    void actions.rename(props.report, draft.value)
  }

  refocus()
}

async function remove(): Promise<void> {
  busy.value = true

  if (!(await actions.remove(props.report))) {
    confirming.value = false
    refocus()
  }

  busy.value = false
}

function keep(): void {
  confirming.value = false
  refocus()
}

function run(action: ReportAction): void {
  const report = props.report

  if (action.startsWith('export:')) {
    emit('export', action.slice(7) as ReportExportKind)

    return
  }

  switch (action) {
    case 'open':   emit('open'); break
    case 'rename': void startRename(); break
    case 'submit': void actions.move(report, 'in_review'); break
    case 'draft':
    case 'reopen': void actions.move(report, 'draft'); break
    case 'attach': menu.attach('report', report.id, report.title); break
    case 'delete': confirming.value = true; break
  }
}

function onKey(event: KeyboardEvent): void {
  if (event.key === 'F2') {
    event.preventDefault()
    void startRename()
  } else if (event.key === 'Delete') {
    event.preventDefault()
    confirming.value = true
  } else {
    onMenuKey(event)
  }
}
</script>

<template>
  <PRowConfirm v-if="confirming" :message="`Delete ${report.title} with its sections and snapshots?`" :busy="busy" :height="50" @keep="keep" @confirm="remove" />

  <input
    v-else-if="renaming"
    ref="field"
    v-model="draft"
    class="p-report-row__rename"
    maxlength="200"
    aria-label="Report title"
    @keydown.enter.prevent="finishRename(true)"
    @keydown.esc.stop.prevent="finishRename(false)"
    @blur="finishRename(true)"
  />

  <ContextMenu v-else :modal="false">
    <ContextMenuTrigger as-child>
      <button
        ref="row"
        type="button"
        class="p-nav-row p-report-row"
        :class="{ 'is-active': active }"
        :aria-current="active ? 'true' : undefined"
        @click="emit('open')"
        @keydown="onKey"
      >
        <span class="p-report-row__title">
          <PIcon v-if="report.locked" name="lock" :size="11" />
          <span><PHighlightText :text="report.title" :query="query" /></span>
          <em v-if="report.actor === 'agent'" class="p-report-row__badge" title="Last changed by an AI agent">Agent</em>
        </span>

        <span class="p-report-row__meta">
          <span>{{ TEMPLATE_LABELS[report.template] }}</span>
          <span aria-hidden="true">·</span>
          <span>{{ findings }}</span>
          <span v-if="report.open_comments" class="p-report-row__comments" :title="`${report.open_comments} open comments`">
            <PIcon name="comment" :size="11" />{{ report.open_comments }}
          </span>
          <time v-if="changed" :datetime="changed" :title="new Date(changed).toLocaleString()">{{ fmtRel(new Date(changed)) }}</time>
        </span>
      </button>
    </ContextMenuTrigger>

    <PObjectMenu :items="items" :label="report.title" @pick="run" />
  </ContextMenu>
</template>

<style scoped src="./report-row.css"></style>
