<script setup lang="ts">
/**
 * "New vault" modal: creates a vault from name, platform, target domain,
 * and optional program URL and scope rules.
 *
 * Submits via the vaults store and shows backend errors inline.
 * Two-way bound via `v-model:open`.
 */
import { computed, ref, watch } from 'vue'
import PModal from '../atoms/PModal.vue'
import PFormField from '../atoms/PFormField.vue'
import PInput from '../atoms/PInput.vue'
import PSelect from '../atoms/PSelect.vue'
import PTextarea from '../atoms/PTextarea.vue'
import PButton from '../atoms/PButton.vue'
import { useVaultsStore } from '@/stores/vaults'
import { useUiStore } from '@/stores/ui'
import type { Platform } from '@/api/types'

interface Props {
  open: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const vaults = useVaultsStore()
const ui = useUiStore()

const name = ref<string>('')
const platform = ref<Platform>('hackerone')
const targetDomain = ref<string>('')
const programUrl = ref<string>('')
const scopeIn = ref<string>('')
const scopeOut = ref<string>('')
const submitting = ref<boolean>(false)
const error = ref<string | null>(null)

const PLATFORM_OPTIONS = [
  { value: 'hackerone', label: 'HackerOne' },
  { value: 'bugcrowd', label: 'Bugcrowd' },
  { value: 'intigriti', label: 'Intigriti' },
  { value: 'yeswehack', label: 'YesWeHack' },
  { value: 'custom', label: 'Custom' },
]

const canSubmit = computed<boolean>(
  () => name.value.trim() !== '' && targetDomain.value.trim() !== '' && !submitting.value,
)

watch(
  () => props.open,
  (open) => {
    if (open) {
      error.value = null
    }
  },
)

function close(): void {
  emit('update:open', false)
}

function reset(): void {
  name.value = ''
  platform.value = 'hackerone'
  targetDomain.value = ''
  programUrl.value = ''
  scopeIn.value = ''
  scopeOut.value = ''
  error.value = null
}

/**
 * Split a textarea into one pattern per non-empty line.
 */
function lines(value: string): string[] {
  return value
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
}

async function submit(): Promise<void> {
  if (!canSubmit.value) {
    return
  }

  submitting.value = true
  error.value = null

  const rulesIn = lines(scopeIn.value)
  const rulesOut = lines(scopeOut.value)

  try {
    let vault = await vaults.create({
      name: name.value.trim(),
      platform: platform.value,
      target_domain: targetDomain.value.trim(),
      program_url: programUrl.value.trim() || null,
      scope_rules: rulesIn.length ? { in: rulesIn, out: rulesOut } : undefined,
    })

    if (!rulesIn.length && rulesOut.length) {
      vault = await vaults.update(vault.id, { scope_rules: { in: vault.scope_rules.in, out: rulesOut } })
    }

    ui.notify(`Vault ${vault.name} created`)
    reset()
    close()
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : 'Cannot create the vault'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <PModal
    :open="open"
    title="New vault"
    description="Track a bug bounty program — its scope, targets, and findings live inside the vault."
    size="md"
    @update:open="(v: boolean) => emit('update:open', v)"
  >
    <PFormField label="Program name" required>
      <PInput v-model="name" placeholder="Example Inc" autofocus />
    </PFormField>

    <PFormField label="Platform">
      <PSelect v-model="platform" :options="PLATFORM_OPTIONS" />
    </PFormField>

    <PFormField
      label="Target domain"
      required
      hint="The primary domain of the program."
    >
      <PInput v-model="targetDomain" placeholder="example.com" mono />
    </PFormField>

    <PFormField label="Program URL">
      <PInput v-model="programUrl" placeholder="https://hackerone.com/example" mono type="url" />
    </PFormField>

    <PFormField label="In scope" hint="Optional. One pattern per line; left empty, the domain and its subdomains are in scope.">
      <PTextarea v-model="scopeIn" :rows="3" placeholder="*.example.com" mono />
    </PFormField>

    <PFormField label="Out of scope" hint="Optional. One pattern per line.">
      <PTextarea v-model="scopeOut" :rows="2" placeholder="admin.example.com" mono />
    </PFormField>

    <div v-if="error" class="p-new-vault__error" role="alert">{{ error }}</div>

    <template #footer>
      <PButton variant="ghost" @click="close">Cancel</PButton>
      <PButton variant="accent" :disabled="!canSubmit" @click="submit">
        {{ submitting ? 'Creating…' : 'Create vault' }}
      </PButton>
    </template>
  </PModal>
</template>

<style scoped>
.p-new-vault__error {
  font-size: var(--t-sm);
  color: var(--err);
  line-height: 1.5;
}
</style>
