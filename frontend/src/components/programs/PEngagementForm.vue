<script setup lang="ts">
/**
 * Record or edit a private engagement in a side panel: a client test or
 * a program without a researcher API. Its name, the link to its source
 * (contract, ticket, program page), who authorized the testing with the
 * reference and dates, the rules as Markdown, and the scope, typed or
 * read from a file (one asset per line with `-` for exclusions, CSV with
 * an identifier column, or JSON). Editing the scope keeps a new snapshot:
 * a narrowing change reaches the vault at once, a widening one waits for
 * Adopt.
 */

import { computed, ref, watch } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PComposer from '@/components/organisms/PComposer.vue'
import { bountyApi } from '@/api/resources'
import type { BountyProgramDetail, EngagementInput } from '@/api/bountyTypes'
import { useUiStore } from '@/stores/ui'

const props = defineProps<{ program?: BountyProgramDetail | null }>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{ saved: [program: BountyProgramDetail] }>()

const ui = useUiStore()

const EXAMPLE = '*.example.com\nhttps://app.example.com\n- legacy.example.com\n# one asset per line; - excludes'

const form = ref({ name: '', url: '', policy: '', scope: '', grantedBy: '', reference: '', startsOn: '', endsOn: '', note: '' })
const working = ref<boolean>(false)
const problem = ref<string>('')

const editing = computed<boolean>(() => Boolean(props.program))
const ready = computed<boolean>(() => Boolean(form.value.name.trim() && form.value.grantedBy.trim() && (editing.value || form.value.scope.trim())))

watch(open, (value) => {
  if (!value) return

  const program = props.program
  const authorization = (program?.raw?.authorization ?? {}) as Record<string, string | null>

  problem.value = ''
  form.value = {
    name:      program?.name ?? '',
    url:       (program?.raw?.source as string | null) ?? '',
    policy:    program?.policy ?? '',
    scope:     '',
    grantedBy: authorization.granted_by ?? '',
    reference: authorization.reference ?? '',
    startsOn:  authorization.starts_on ?? '',
    endsOn:    authorization.ends_on ?? '',
    note:      authorization.note ?? '',
  }
}, { immediate: true })

async function readFile(event: Event): Promise<void> {
  const file = (event.target as HTMLInputElement).files?.[0]

  if (file) {
    form.value.scope = await file.text()
  }
}

async function submit(): Promise<void> {
  working.value = true
  problem.value = ''

  const input: EngagementInput = {
    name:   form.value.name.trim(),
    url:    form.value.url.trim() || null,
    policy: form.value.policy || null,
    authorization: {
      granted_by: form.value.grantedBy.trim(),
      reference:  form.value.reference.trim() || null,
      starts_on:  form.value.startsOn || null,
      ends_on:    form.value.endsOn || null,
      note:       form.value.note.trim() || null,
    },
  }

  if (form.value.scope.trim()) {
    input.scope = form.value.scope
  }

  try {
    const saved = props.program ? await bountyApi.updateEngagement(props.program.id, input) : await bountyApi.createEngagement({ ...input, name: form.value.name.trim(), scope: form.value.scope })

    ui.notify(editing.value ? `Saved ${saved.name}` : `Recorded ${saved.name}`)
    emit('saved', saved)
    open.value = false
  } catch (failure) {
    problem.value = failure instanceof Error ? failure.message : 'The engagement could not be saved'
  } finally {
    working.value = false
  }
}
</script>

<template>
  <PComposer v-model:open="open" :title="editing ? `Edit · ${program?.name}` : 'Add a private engagement'" description="A client test or a program without a researcher API, with the record of who authorized it. Kept on this workstation only." icon="shield">
    <form id="p-engagement" class="p-engagement" @submit.prevent="submit">
      <section class="p-composer-section">
        <h3 class="p-composer-section__title">Engagement</h3>
        <div class="p-composer-row">
          <label><span>Name</span><input v-model="form.name" maxlength="200" required /></label>
          <label><span>Source link</span><input v-model="form.url" type="url" placeholder="https://… (contract, ticket, program page)" /></label>
        </div>
      </section>

      <section class="p-composer-section">
        <h3 class="p-composer-section__title">Authorization</h3>
        <div class="p-composer-row">
          <label><span>Granted by</span><input v-model="form.grantedBy" maxlength="200" placeholder="Name and role" required /></label>
          <label><span>Reference</span><input v-model="form.reference" maxlength="500" placeholder="SOW, ticket or email" /></label>
        </div>
        <div class="p-composer-row">
          <label><span>From</span><input v-model="form.startsOn" type="date" /></label>
          <label><span>Until</span><input v-model="form.endsOn" type="date" /></label>
        </div>
        <label><span>Note</span><input v-model="form.note" maxlength="2000" /></label>
        <p class="p-composer-section__hint">The dates become the engagement window of a vault made from it.</p>
      </section>

      <section class="p-composer-section">
        <h3 class="p-composer-section__title">Scope</h3>
        <p class="p-composer-section__hint">{{ editing ? 'Leave empty to keep the current scope. ' : '' }}One asset per line (a line starting with - excludes it), CSV with an identifier column, or JSON.</p>
        <textarea v-model="form.scope" rows="7" spellcheck="false" :placeholder="EXAMPLE" />
        <label class="p-engagement__file">Read from a file <input type="file" accept=".txt,.csv,.json,text/plain,text/csv,application/json" @change="readFile" /></label>
      </section>

      <section class="p-composer-section">
        <h3 class="p-composer-section__title">Rules</h3>
        <textarea v-model="form.policy" rows="6" placeholder="The rules of engagement, as Markdown" />
      </section>

      <p v-if="problem" class="p-engagement__problem" role="alert">{{ problem }}</p>
    </form>

    <template #footer="{ close }">
      <PButton variant="ghost" @click="close">Cancel</PButton>
      <PButton type="submit" form="p-engagement" variant="primary" :disabled="!ready || working">{{ working ? 'Saving…' : editing ? 'Save' : 'Record engagement' }}</PButton>
    </template>
  </PComposer>
</template>

<style scoped>
.p-engagement label {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 6px;
  margin-top: 8px;
  font-size: 12px;
  font-weight: 500;
  color: var(--fg-muted);
}

.p-engagement input:not([type='file']),
.p-engagement textarea {
  padding: 8px 10px;
  border: 0;
  border-radius: var(--r-1);
  outline: none;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font: inherit;
  font-size: 13px;
  color: var(--fg);
}

.p-engagement textarea {
  width: 100%;
  resize: vertical;
  font-family: var(--font-mono);
  font-size: 12.5px;
  line-height: 1.5;
}

.p-engagement :is(input, textarea):focus {
  box-shadow: inset 0 0 0 1px var(--focus);
}

.p-engagement__file {
  flex-direction: row !important;
  align-items: center;
  font-size: 12px;
}

.p-engagement__problem {
  margin: 12px 0 0;
  font-size: 12.5px;
  color: var(--err);
}
</style>
