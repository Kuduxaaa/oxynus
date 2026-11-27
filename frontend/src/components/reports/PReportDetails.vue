<script setup lang="ts">
/**
 * Details and branding of the open report: client, program, tester, the
 * testing window and the version (the template's required ones marked,
 * missing ones flagged), and the organisation name, accent colour
 * (`#rrggbb`, with a picker) and footer printed on every page. Checked
 * as typed; saved with the button or Enter. Read-only while final.
 */

import { computed, reactive, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import type { Branding, MetaField, Report } from '@/api/reportTypes'
import { useReportsStore } from '@/stores/reports'
import { useUiStore } from '@/stores/ui'
import { brandingProblems, cleanFields, isAccentColor, META_FIELDS, metaProblems, missingMeta } from '@/utils/reports/details'

interface Props {
  report: Report
}

const props = defineProps<Props>()

const reports = useReportsStore()
const ui = useUiStore()

const meta = reactive<Record<MetaField, string>>({ client: '', program: '', tester: '', start_date: '', end_date: '', version: '' })
const brand = reactive<Record<keyof Branding, string>>({ org_name: '', accent_color: '', footer: '' })

const required = computed<string[]>(() => reports.templates.find((template) => template.name === props.report.template)?.required_meta ?? [])
const missing = computed<Set<string>>(() => new Set(missingMeta(required.value, meta)))
const metaIssues = computed(() => metaProblems(meta))
const brandIssues = computed(() => brandingProblems(brand))
const valid = computed<boolean>(() => !Object.keys(metaIssues.value).length && !Object.keys(brandIssues.value).length)

const dirty = computed<boolean>(() => differs(props.report))

const swatch = computed<string>(() => (isAccentColor(brand.accent_color) ? brand.accent_color : 'transparent'))

function adopt(): void {
  for (const field of META_FIELDS) {
    meta[field.key] = props.report.meta[field.key] ?? ''
  }

  brand.org_name = props.report.branding.org_name ?? ''
  brand.accent_color = props.report.branding.accent_color ?? ''
  brand.footer = props.report.branding.footer ?? ''
}

/**
 * Whether the form differs from stored details and branding.
 */
function differs(stored: Pick<Report, 'meta' | 'branding'>): boolean {
  return META_FIELDS.some((field) => meta[field.key] !== (stored.meta[field.key] ?? ''))
    || (Object.keys(brand) as (keyof Branding)[]).some((key) => brand[key] !== (stored.branding[key] ?? ''))
}

watch(() => props.report.id, adopt, { immediate: true })

watch(() => ({ meta: props.report.meta, branding: props.report.branding }), (_next, previous) => {
  if (!differs(previous)) {
    adopt()
  }
})

async function save(): Promise<void> {
  if (!dirty.value || !valid.value || props.report.locked) {
    return
  }

  try {
    await reports.update({ meta: cleanFields<MetaField>({ ...meta }), branding: cleanFields<keyof Branding>({ ...brand }) })
    adopt()
    ui.notify('Details saved')
  } catch (failure) {
    ui.fail(failure)
  }
}
</script>

<template>
  <form class="p-details" @submit.prevent="save">
    <fieldset :disabled="report.locked">
      <legend>Details</legend>

      <label v-for="field in META_FIELDS" :key="field.key" class="p-details__field" :class="{ 'is-missing': missing.has(field.key), 'has-problem': metaIssues[field.key] }">
        <span>
          {{ field.label }}
          <em v-if="required.includes(field.key)">{{ missing.has(field.key) ? 'Missing' : 'Required' }}</em>
        </span>
        <input v-model="meta[field.key]" :type="field.type" :placeholder="field.placeholder" :aria-invalid="Boolean(metaIssues[field.key]) || missing.has(field.key)" />
        <small v-if="metaIssues[field.key]" role="alert">{{ metaIssues[field.key] }}</small>
      </label>
    </fieldset>

    <fieldset :disabled="report.locked">
      <legend>Branding</legend>

      <label class="p-details__field is-wide" :class="{ 'has-problem': brandIssues.org_name }">
        <span>Organisation</span>
        <input v-model="brand.org_name" type="text" placeholder="Printed in the header" />
        <small v-if="brandIssues.org_name" role="alert">{{ brandIssues.org_name }}</small>
      </label>

      <label class="p-details__field" :class="{ 'has-problem': brandIssues.accent_color }">
        <span>Accent colour</span>
        <span class="p-details__colour">
          <input v-model="brand.accent_color" type="text" placeholder="#f0553a" maxlength="7" spellcheck="false" :aria-invalid="Boolean(brandIssues.accent_color)" />
          <span class="p-details__swatch" :style="{ background: swatch }" aria-hidden="true" />
          <input class="p-details__picker" type="color" :value="isAccentColor(brand.accent_color) ? brand.accent_color : '#000000'" aria-label="Pick the accent colour" @input="brand.accent_color = ($event.target as HTMLInputElement).value" />
        </span>
        <small v-if="brandIssues.accent_color" role="alert">{{ brandIssues.accent_color }}</small>
      </label>

      <label class="p-details__field is-wide" :class="{ 'has-problem': brandIssues.footer }">
        <span>Footer</span>
        <input v-model="brand.footer" type="text" placeholder="Confidential · on every page" />
        <small v-if="brandIssues.footer" role="alert">{{ brandIssues.footer }}</small>
      </label>
    </fieldset>

    <div v-if="!report.locked" class="p-details__save">
      <button v-if="dirty" type="button" class="p-details__reset" @click="adopt">Discard</button>
      <PButton type="submit" variant="secondary" :disabled="!dirty || !valid">Save details</PButton>
    </div>
  </form>
</template>

<style scoped src="./details.css"></style>
