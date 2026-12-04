<script setup lang="ts">
/**
 * Editable details of a target: type and status (saved as soon as they
 * change), a description with explicit save and revert, and the
 * technology detected by scans.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PSelect from '@/components/atoms/PSelect.vue'
import PTextarea from '@/components/atoms/PTextarea.vue'
import type { Target, TargetStatus, TargetType } from '@/types'
import { useTargetsStore } from '@/stores/targets'
import { useUiStore } from '@/stores/ui'

interface Props {
  target: Target
}

const props = defineProps<Props>()

const targets = useTargetsStore()
const ui = useUiStore()

const TYPE_OPTIONS = [
  { value: 'WEB',     label: 'Web application' },
  { value: 'API',     label: 'API endpoint' },
  { value: 'MOBILE',  label: 'Mobile app' },
  { value: 'NETWORK', label: 'Network host' },
  { value: 'CLOUD',   label: 'Cloud resource' },
  { value: 'OTHER',   label: 'Other' },
]

const STATUS_OPTIONS = [
  { value: 'ACTIVE',      label: 'Active' },
  { value: 'VULNERABLE',  label: 'Vulnerable' },
  { value: 'ARCHIVED',    label: 'Archived' },
  { value: 'BLACKLISTED', label: 'Blacklisted' },
]

const saving = ref<boolean>(false)
const draft = ref<string>('')

const dirty = computed<boolean>(() => draft.value.trim() !== (props.target.description ?? '').trim())

/**
 * Follow the saved description when another target is shown, or when it
 * changes while the draft holds no unsaved edits.
 */
watch(
  () => [props.target.id, props.target.description] as const,
  ([id, description], previous) => {
    const switched = !previous || previous[0] !== id
    const untouched = draft.value.trim() === (previous?.[1] ?? '').trim()

    if (switched || untouched) {
      draft.value = description ?? ''
    }
  },
  { immediate: true },
)

async function patch(input: { status?: TargetStatus; target_type?: TargetType; description?: string | null }, message: string): Promise<void> {
  saving.value = true

  try {
    await targets.update(props.target.id, input)
    ui.notify(message)
  } catch (error) {
    ui.fail(error)
  } finally {
    saving.value = false
  }
}

function saveDescription(): void {
  const value = draft.value.trim()

  void patch({ description: value || null }, 'Description saved')
}
</script>

<template>
  <section class="p-target-details">
    <h2>Details</h2>

    <div class="p-target-details__grid">
      <PFormField label="Type">
        <PSelect
          :model-value="target.target_type"
          :options="TYPE_OPTIONS"
          :disabled="saving"
          size="sm"
          @update:model-value="(value: string) => patch({ target_type: value as TargetType }, 'Type saved')"
        />
      </PFormField>

      <PFormField label="Status">
        <PSelect
          :model-value="target.status"
          :options="STATUS_OPTIONS"
          :disabled="saving"
          size="sm"
          @update:model-value="(value: string) => patch({ status: value as TargetStatus }, 'Status saved')"
        />
      </PFormField>

      <PFormField label="Description" class="p-target-details__wide">
        <template v-if="dirty" #action>
          <span class="p-target-details__actions">
            <PButton variant="ghost" :disabled="saving" @click="draft = target.description ?? ''">Revert</PButton>
            <PButton variant="accent" :disabled="saving" @click="saveDescription">Save</PButton>
          </span>
        </template>

        <PTextarea v-model="draft" :rows="3" placeholder="Scope notes, testing constraints, credentials to request…" />
      </PFormField>
    </div>

    <div v-if="target.tech_stack.length" class="p-target-details__tech">
      <span class="p-target-details__label">Detected technology</span>
      <div>
        <span v-for="tech in target.tech_stack" :key="tech">{{ tech }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.p-target-details h2 {
  margin: 0 0 16px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-target-details__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px 16px;
}

.p-target-details__wide {
  grid-column: 1 / -1;
}

.p-target-details__actions {
  display: inline-flex;
  gap: 6px;
}

.p-target-details__tech {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 18px;
}

.p-target-details__label {
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-target-details__tech div {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-target-details__tech div span {
  height: 26px;
  display: inline-flex;
  align-items: center;
  padding: 0 10px;
  border-radius: var(--r-2);
  background: var(--surface-3);
  box-shadow: inset 0 0 0 1px var(--line);
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--fg-muted);
}

@media (max-width: 639.98px) {
  .p-target-details__grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
