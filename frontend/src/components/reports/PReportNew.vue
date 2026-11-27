<script setup lang="ts">
/**
 * New report, in two steps: the template (its sections and required
 * details shown), then the findings, title, details, notes to embed and
 * automatic evidence. Creating opens the report. Docked like every
 * creation panel; `template` starts at step two with it chosen.
 */

import { watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import type { ReportTemplateName } from '@/api/reportTypes'
import { useNewReportForm } from '@/composables/useNewReportForm'
import { useReportsStore } from '@/stores/reports'
import PReportFindingPick from './PReportFindingPick.vue'
import PReportNewDetails from './PReportNewDetails.vue'
import PReportTemplatePick from './PReportTemplatePick.vue'

interface Props {
  open:     boolean
  template: ReportTemplateName | null
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const reports = useReportsStore()
const form = useNewReportForm()

watch(() => props.open, (open) => {
  if (open) {
    void reports.loadTemplates()
    form.reset(props.template)
  }
})

async function create(): Promise<void> {
  if (await form.submit()) {
    emit('update:open', false)
  }
}
</script>

<template>
  <PComposer
    :open="open"
    title="New report"
    icon="report"
    size="lg"
    :description="form.step.value === 1 ? 'Step 1 of 2 · Choose a template. Its sections and starter text can all be changed later.' : `Step 2 of 2 · ${form.template.value?.title ?? 'Report'}: the findings to include and the report's details.`"
    @update:open="(value) => emit('update:open', value)"
  >
    <ol class="p-report-new__steps" aria-label="Steps">
      <li :class="{ 'is-on': form.step.value === 1 }" :aria-current="form.step.value === 1 ? 'step' : undefined">
        <button type="button" @click="form.step.value = 1"><span>1</span>Template</button>
      </li>
      <li :class="{ 'is-on': form.step.value === 2 }" :aria-current="form.step.value === 2 ? 'step' : undefined">
        <button type="button" @click="form.step.value = 2"><span>2</span>Findings and details</button>
      </li>
    </ol>

    <PReportTemplatePick v-if="form.step.value === 1" v-model="form.templateName.value" :templates="reports.templates" @confirm="form.step.value = 2" />

    <template v-else>
      <PReportFindingPick :form="form" />
      <PReportNewDetails :form="form" />
    </template>

    <p v-if="form.error.value" class="p-report-new__error" role="alert">{{ form.error.value }}</p>

    <template #footer="{ close }">
      <PButton v-if="form.step.value === 2" variant="ghost" size="md" @click="form.step.value = 1">Back</PButton>
      <PButton v-else variant="ghost" size="md" @click="close">Cancel</PButton>

      <PButton v-if="form.step.value === 1" variant="accent" size="md" :disabled="!form.template.value" @click="form.step.value = 2">Continue</PButton>
      <PButton v-else variant="accent" size="md" :disabled="!form.canCreate.value" @click="create">
        {{ form.submitting.value ? 'Creating…' : form.selected.value.size ? `Create with ${form.selected.value.size} ${form.selected.value.size === 1 ? 'finding' : 'findings'}` : 'Create report' }}
      </PButton>
    </template>
  </PComposer>
</template>

<style scoped>
.p-report-new__steps {
  display: flex;
  gap: 4px;
  margin: -8px 0 0;
  padding: 0;
  list-style: none;
}

.p-report-new__steps button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 28px;
  padding: 0 10px 0 4px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--fg-faint);
}

.p-report-new__steps button:hover {
  color: var(--fg-subtle);
}

.p-report-new__steps span {
  width: 20px;
  height: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-report-new__steps .is-on button {
  color: var(--fg);
  background: var(--surface-3);
}

.p-report-new__steps .is-on span {
  color: var(--accent-text);
  background: var(--accent-solid);
  box-shadow: none;
}

.p-report-new__error {
  margin: 0;
  padding: 8px 12px;
  border-radius: var(--r-2);
  font-size: 12.5px;
  color: var(--err);
  background: var(--sev-critical-bg);
}
</style>
