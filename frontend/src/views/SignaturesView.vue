<script setup lang="ts">
/**
 * Signatures view: template catalog and the active signature's YAML source.
 *
 * User signatures are edited in place and saved; built-in signatures are
 * read-only and can be duplicated into an editable user copy. Every draft is
 * validated by the backend, debounced, and only the latest answer is kept.
 */

import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import PSecondaryNav from '@/components/organisms/PSecondaryNav.vue'
import PMainPanel from '@/components/organisms/PMainPanel.vue'
import PYamlEditor from '@/components/organisms/PYamlEditor.vue'
import type { YamlStatus } from '@/components/organisms/PYamlEditor.vue'
import PNavRow from '@/components/molecules/PNavRow.vue'
import PPanelHeader from '@/components/molecules/PPanelHeader.vue'
import type { PanelTab } from '@/components/molecules/PPanelHeader.vue'
import PSeverityBadge from '@/components/atoms/PSeverityBadge.vue'
import PEmptyTorii from '@/components/atoms/PEmptyTorii.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PIconButton from '@/components/atoms/PIconButton.vue'
import PButton from '@/components/atoms/PButton.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import { useTemplatesStore } from '@/stores/templates'
import { useUiStore } from '@/stores/ui'

const VALIDATE_DELAY_MS = 400

const templates = useTemplatesStore()

const ui = useUiStore()

const tabs: PanelTab[] = [{ id: 'source', label: 'Source' }]

const draft = ref<string>('')

const status = ref<YamlStatus>({ state: 'idle' })

const saving = ref<boolean>(false)

const duplicating = ref<boolean>(false)

const toggling = ref<boolean>(false)

const confirmingDelete = ref<boolean>(false)

const deleting = ref<boolean>(false)

let validateTimer: number | undefined

let validateSeq = 0

const isUser = computed<boolean>(() => templates.active?.source === 'user')

const loadedYaml = computed<string | null>(() =>
  templates.detail && String(templates.detail.id) === templates.activeId ? templates.detail.template : null,
)

const dirty = computed<boolean>(() => loadedYaml.value !== null && draft.value !== loadedYaml.value)

const categories = computed<string[]>(() =>
  Object.keys(templates.grouped).sort((a, b) => (a === 'custom' ? -1 : b === 'custom' ? 1 : a.localeCompare(b))),
)

const successRate = computed<string>(() => {
  const t = templates.active

  if (!t || !t.execution_count) {
    return '0.0'
  }

  return ((t.success_count / t.execution_count) * 100).toFixed(1)
})

const footer = computed<string>(
  () => `${templates.items.length} templates · ${templates.items.filter((t) => t.is_active).length} active`,
)

onMounted(() => {
  if (!templates.loaded) {
    templates.load().catch(ui.fail)
  }
})

onBeforeUnmount(() => window.clearTimeout(validateTimer))

watch(
  loadedYaml,
  (yaml) => {
    draft.value = yaml ?? ''
    confirmingDelete.value = false
    scheduleValidation()
  },
  { immediate: true },
)

watch(draft, () => {
  if (isUser.value && loadedYaml.value !== null) {
    scheduleValidation()
  }
})

/**
 * Validate the draft with the backend after a short pause in typing.
 * Built-in signatures are read-only and are not re-validated.
 */
function scheduleValidation(): void {
  window.clearTimeout(validateTimer)
  validateSeq++

  if (loadedYaml.value === null) {
    status.value = { state: 'idle', message: 'Loading…' }
    return
  }

  if (!isUser.value) {
    status.value = { state: 'idle', message: 'Built-in signature · read-only, duplicate it to make changes' }
    return
  }

  status.value = { state: 'checking' }

  const seq = validateSeq
  const source = draft.value

  validateTimer = window.setTimeout(async () => {
    try {
      const report = await templates.validate(source)

      if (seq !== validateSeq) {
        return
      }

      status.value = report.valid
        ? { state: 'valid', message: validMessage(report.metadata) }
        : { state: 'invalid', message: `${report.errors.length} ${report.errors.length === 1 ? 'error' : 'errors'}`, errors: report.errors }
    } catch (error) {
      if (seq === validateSeq) {
        status.value = { state: 'invalid', message: error instanceof Error ? error.message : 'Validation failed' }
      }
    }
  }, VALIDATE_DELAY_MS)
}

function validMessage(metadata: { requests?: number; matchers?: number }): string {
  const parts = ['Valid']

  if (metadata.requests !== undefined) {
    parts.push(`${metadata.requests} ${metadata.requests === 1 ? 'request' : 'requests'}`)
  }

  if (metadata.matchers !== undefined) {
    parts.push(`${metadata.matchers} ${metadata.matchers === 1 ? 'matcher' : 'matchers'}`)
  }

  return parts.join(' · ')
}

/**
 * Backend validation errors carried by a failed save or create.
 */
function errorsOf(error: unknown): string[] {
  const details = (error as { details?: unknown }).details

  return Array.isArray(details) ? details.map(String) : []
}

async function save(): Promise<void> {
  const template = templates.active

  if (!template || !isUser.value) {
    return
  }

  saving.value = true

  try {
    await templates.save(template.pk, draft.value)
    ui.notify(`Saved ${template.name}`)
  } catch (error) {
    const errors = errorsOf(error)

    if (errors.length) {
      validateSeq++
      status.value = { state: 'invalid', message: 'Not saved · fix the errors below', errors }
    } else {
      ui.fail(error)
    }
  } finally {
    saving.value = false
  }
}

/**
 * Create an editable user copy of the active signature.
 *
 * Only the top-level `id` and `name` lines are rewritten; the backend
 * parses and validates the result.
 */
async function duplicate(): Promise<void> {
  const template = templates.active

  if (!template || loadedYaml.value === null) {
    return
  }

  const copy = loadedYaml.value
    .replace(/^id:.*$/m, `id: ${template.signature_id}-copy`)
    .replace(/^name:.*$/m, `name: ${JSON.stringify(`${template.name} (copy)`)}`)

  duplicating.value = true

  try {
    const created = await templates.create(copy)

    ui.notify(`Created ${created.name}`)
  } catch (error) {
    const errors = errorsOf(error)

    ui.fail(errors.length ? new Error(errors.join('; ')) : error)
  } finally {
    duplicating.value = false
  }
}

async function setEnabled(enabled: boolean): Promise<void> {
  const template = templates.active

  if (!template) {
    return
  }

  toggling.value = true

  try {
    await templates.setEnabled(template.pk, enabled)
  } catch (error) {
    ui.fail(error)
  } finally {
    toggling.value = false
  }
}

async function remove(): Promise<void> {
  const template = templates.active

  if (!template || !isUser.value) {
    return
  }

  deleting.value = true

  try {
    await templates.remove(template.pk)
    ui.notify(`Deleted ${template.name}`)

    if (templates.activeId) {
      await templates.setActive(templates.activeId)
    }
  } catch (error) {
    ui.fail(error)
  } finally {
    deleting.value = false
    confirmingDelete.value = false
  }
}

function select(id: string): void {
  if (id !== templates.activeId) {
    templates.setActive(id).catch(ui.fail)
  }
}
</script>

<template>
  <PSecondaryNav title="Signatures" :footer="footer">
    <template #action>
      <PIconButton tooltip="New signature" shortcut="N" @click="ui.open('signature')">
        <PIcon name="plus" :size="14" />
      </PIconButton>
    </template>

    <div v-if="templates.loading && !templates.items.length" class="p-sigs__hint">Loading signatures…</div>

    <div v-for="cat in categories" :key="cat" class="p-sigs__group">
      <div class="label p-sigs__cat">{{ cat }}</div>
      <PNavRow
        v-for="t in templates.grouped[cat]"
        :key="t.id"
        :active="t.id === templates.activeId"
        :label="t.name"
        :sub="t.signature_id"
        @click="select(t.id)"
      >
        <template #leading>
          <span
            class="p-sigs__sev-dot"
            :style="{ background: `var(--sev-${t.severity.toLowerCase()})` }"
          />
        </template>
        <template v-if="!t.is_active" #trailing>
          <span class="p-sigs__off">off</span>
        </template>
      </PNavRow>
    </div>
  </PSecondaryNav>

  <PMainPanel>
    <template v-if="templates.active">
      <PPanelHeader
        :breadcrumb="[
          { label: 'Signatures' },
          { label: templates.active.category },
          { label: templates.active.signature_id },
        ]"
        :title="templates.active.name"
        :tabs="tabs"
        active-tab="source"
      >
        <template #subtitle>
          <span class="p-sigs__subtitle">
            <PSeverityBadge :level="templates.active.severity" variant="dot" />
            <span class="p-sigs__sep">·</span>
            <span class="p-sigs__mono">v{{ templates.active.version }}</span>
            <template v-if="templates.active.author">
              <span class="p-sigs__sep">·</span>
              <span>by {{ templates.active.author }}</span>
            </template>
            <span class="p-sigs__sep">·</span>
            <span>{{ isUser ? 'custom' : 'built-in · read-only' }}</span>
            <span class="p-sigs__sep">·</span>
            <span class="tabular">
              {{ templates.active.execution_count.toLocaleString() }} executions ·
              {{ successRate }}% success
            </span>
          </span>
        </template>

        <template #actions>
          <template v-if="confirmingDelete">
            <PButton variant="ghost" :disabled="deleting" @click="confirmingDelete = false">Cancel</PButton>
            <PButton variant="accent" :disabled="deleting" @click="remove">Delete signature</PButton>
          </template>

          <template v-else>
            <label class="p-sigs__active">
              <PToggle
                :model-value="templates.active.is_active"
                :disabled="toggling"
                @update:model-value="setEnabled"
              />
              <span>Active</span>
            </label>

            <PButton v-if="isUser" variant="ghost" @click="confirmingDelete = true">Delete</PButton>

            <PButton
              :variant="isUser ? 'ghost' : 'primary'"
              :disabled="duplicating || loadedYaml === null"
              @click="duplicate"
            >
              <template #icon><PIcon name="copy" :size="12" /></template>
              Duplicate
            </PButton>

            <PButton
              v-if="isUser"
              variant="primary"
              :disabled="saving || !dirty || status.state === 'invalid'"
              @click="save"
            >
              <template #icon><PIcon name="check" :size="12" /></template>
              {{ saving ? 'Saving…' : 'Save' }}
            </PButton>
          </template>
        </template>
      </PPanelHeader>

      <PYamlEditor v-model="draft" :readonly="!isUser" :status="status" />
    </template>

    <PEmptyTorii
      v-else-if="templates.loaded"
      title="No signatures yet"
      hint="Create a signature to describe a request and the response it should match."
    >
      <template #action>
        <PButton variant="secondary" @click="ui.open('signature')">
          <template #icon><PIcon name="plus" :size="12" /></template>
          New signature
        </PButton>
      </template>
    </PEmptyTorii>
  </PMainPanel>
</template>

<style scoped>
.p-sigs__group {
  margin-bottom: 8px;
}

.p-sigs__cat {
  padding: 6px 8px 4px;
}

.p-sigs__hint {
  padding: 6px 8px;
  font-size: var(--t-sm);
  color: var(--fg-subtle);
}

.p-sigs__sev-dot {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  display: inline-block;
}

.p-sigs__off {
  font-size: 9px;
  color: var(--fg-faint);
  text-transform: uppercase;
  letter-spacing: var(--tracking-label);
}

.p-sigs__subtitle {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.p-sigs__sep {
  color: var(--fg-faint);
}

.p-sigs__mono {
  font-family: var(--font-mono);
}

.p-sigs__active {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-right: 6px;
  font-size: var(--t-sm);
  color: var(--fg-muted);
  cursor: pointer;
}
</style>
