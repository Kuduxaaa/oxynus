<script setup lang="ts">
/**
 * Body of the token composer: name and description, permitted vaults,
 * grants (preset and matrix) and expiry. Editing an existing token keeps
 * its expiry unless "Change expiry" is chosen.
 */

import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import PTextarea from '@/components/atoms/PTextarea.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import type { PermissionModel } from '@/api/connectionsTypes'
import type { TokenForm } from '@/composables/useTokenForm'
import { useVaultsStore } from '@/stores/vaults'
import { EXPIRY_OPTIONS, describeExpiry } from '@/utils/connections/expiry'
import PConnGrantMatrix from './PConnGrantMatrix.vue'
import PConnPresetPick from './PConnPresetPick.vue'

interface Props {
  form:  TokenForm
  model: PermissionModel
}

defineProps<Props>()

const vaults = useVaultsStore()
</script>

<template>
  <section class="p-composer-section">
    <div class="p-composer-row p-composer-row--wide-first">
      <PFormField label="Name" required>
        <PInput v-model="form.name.value" placeholder="Claude Code on my laptop" autofocus />
      </PFormField>

      <PFormField label="Description" hint="Optional; where and why it is used.">
        <PTextarea v-model="form.description.value" :rows="1" placeholder="Recon assistant" />
      </PFormField>
    </div>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Vaults</h3>
      <p class="p-composer-section__hint">The agent sees and touches only these vaults. "All vaults" includes vaults created later and allows workstation-wide changes the grants permit.</p>
    </header>

    <label class="p-token-form__all">
      <PToggle v-model="form.allVaults.value" aria-label="All vaults" />
      <span>All vaults, including future ones</span>
    </label>

    <div v-if="!form.allVaults.value" class="p-token-form__vaults" role="group" aria-label="Permitted vaults">
      <button
        v-for="vault in vaults.items"
        :key="vault.id"
        type="button"
        role="checkbox"
        :aria-checked="form.vaultIds.value.includes(vault.id)"
        :class="{ 'is-on': form.vaultIds.value.includes(vault.id) }"
        @click="form.toggleVault(vault.id)"
      >
        {{ vault.name }}
      </button>
      <span v-if="!vaults.items.length" class="p-token-form__none">No vaults yet; create one first or choose all vaults.</span>
    </div>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Permissions</h3>
      <p class="p-composer-section__hint">Read only is the default. Hard rules (settings, scope, history deletion, finalising reports, tokens) stay refused whatever you grant.</p>
    </header>

    <PConnPresetPick v-model="form.grants.value" :presets="model.presets" />
    <PConnGrantMatrix v-model="form.grants.value" :applicable="model.applicable" />
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Expiry</h3>
      <p v-if="form.original.value" class="p-composer-section__hint">{{ describeExpiry(form.original.value.expires_at) }}.</p>
    </header>

    <label v-if="form.original.value" class="p-token-form__all">
      <PToggle :model-value="!form.keepExpiry.value" aria-label="Change expiry" @update:model-value="(value: boolean) => (form.keepExpiry.value = !value)" />
      <span>Change expiry</span>
    </label>

    <div v-if="!form.keepExpiry.value" class="p-token-form__expiry">
      <PSegmented v-model="form.expiry.value" :options="EXPIRY_OPTIONS" label="Expires after" />
      <input v-if="form.expiry.value === 'custom'" v-model="form.customDate.value" type="date" class="p-token-form__date" aria-label="Expiry date" />
    </div>
  </section>
</template>

<style scoped>
.p-token-form__all {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 12.5px;
  color: var(--fg-muted);
}

.p-token-form__vaults {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.p-token-form__vaults button {
  height: 28px;
  padding: 0 12px;
  border-radius: var(--r-full);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-token-form__vaults button.is-on {
  background: var(--selected);
  box-shadow: inset 0 0 0 1px var(--fg-faint);
  color: var(--fg);
}

.p-token-form__vaults button:focus-visible,
.p-token-form__date:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}

.p-token-form__none {
  font-size: 12px;
  color: var(--fg-faint);
}

.p-token-form__expiry {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.p-token-form__date {
  height: 30px;
  padding: 0 10px;
  border-radius: var(--r-2);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  color: var(--fg);
  font: inherit;
  font-size: 12.5px;
  color-scheme: dark;
}
</style>
