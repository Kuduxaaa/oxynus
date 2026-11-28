<script setup lang="ts">
/**
 * "New vault" modal: creates a vault from name, platform, target domain,
 * and optional program URL and scope rules.
 *
 * Submits via the vaults store and shows backend errors inline.
 * Two-way bound via `v-model:open`.
 */
import { computed, ref, watch } from 'vue'
import PComposer from './PComposer.vue'
import PFormField from '../atoms/PFormField.vue'
import PInput from '../atoms/PInput.vue'
import PSelect from '../atoms/PSelect.vue'
import PTextarea from '../atoms/PTextarea.vue'
import PButton from '../atoms/PButton.vue'
import { useVaultsStore } from '@/stores/vaults'
import { useUiStore } from '@/stores/ui'
import type { Platform } from '@/api/types'
import { t } from '@/i18n'
import { Translation as I18nT } from 'vue-i18n'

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

const PLATFORM_OPTIONS = computed(() => [
  { value: 'hackerone', label: 'HackerOne' },
  { value: 'bugcrowd',  label: 'Bugcrowd' },
  { value: 'intigriti', label: 'Intigriti' },
  { value: 'yeswehack', label: 'YesWeHack' },
  { value: 'custom',    label: t('shell.newVault.custom') },
])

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

    ui.notify(t('shell.newVault.created', { name: vault.name }))
    reset()
    close()
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : t('shell.newVault.failed')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <PComposer
    :open="open"
    :title="t('shell.newVault.title')"
    :description="t('shell.newVault.description')"
    icon="vault"
    @update:open="(v: boolean) => emit('update:open', v)"
  >
    <section class="p-composer-section">
      <div class="p-composer-section__head">
        <h3 class="p-composer-section__title">{{ t('shell.newVault.program') }}</h3>
      </div>

      <div class="p-composer-row p-composer-row--wide-first">
        <PFormField :label="t('shell.newVault.name')" required>
          <PInput v-model="name" placeholder="Example Inc" autofocus />
        </PFormField>

        <PFormField :label="t('shell.newVault.platform')">
          <PSelect v-model="platform" :options="PLATFORM_OPTIONS" />
        </PFormField>
      </div>

      <div class="p-composer-row">
        <PFormField :label="t('shell.newVault.domain')" required :hint="t('shell.newVault.domainHint')">
          <PInput v-model="targetDomain" placeholder="example.com" mono />
        </PFormField>

        <PFormField :label="t('shell.newVault.url')" :hint="t('shell.newVault.urlHint')">
          <PInput v-model="programUrl" placeholder="https://hackerone.com/example" mono type="url" />
        </PFormField>
      </div>
    </section>

    <section class="p-composer-section">
      <div class="p-composer-section__head">
        <h3 class="p-composer-section__title">{{ t('shell.newVault.scope') }}</h3>
        <I18nT keypath="shell.newVault.scopeHint" tag="p" class="p-composer-section__hint" scope="global"><template #pattern><code>*.domain</code></template></I18nT>
      </div>

      <div class="p-composer-row">
        <PFormField :label="t('shell.newVault.inScope')">
          <PTextarea v-model="scopeIn" :rows="5" placeholder="*.example.com&#10;api.example.com" mono />
        </PFormField>

        <PFormField :label="t('shell.newVault.outOfScope')">
          <PTextarea v-model="scopeOut" :rows="5" placeholder="admin.example.com&#10;status.example.com" mono />
        </PFormField>
      </div>
    </section>

    <div v-if="error" class="p-new-vault__error" role="alert">{{ error }}</div>

    <template #footer>
      <PButton variant="ghost" @click="close">{{ t('common.actions.cancel') }}</PButton>
      <PButton variant="accent" :disabled="!canSubmit" @click="submit">
        {{ submitting ? t('shell.newVault.creating') : t('shell.newVault.create') }}
      </PButton>
    </template>
  </PComposer>
</template>

<style scoped>
.p-composer-section__hint code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-new-vault__error {
  font-size: var(--t-sm);
  color: var(--err);
  line-height: 1.5;
}
</style>
