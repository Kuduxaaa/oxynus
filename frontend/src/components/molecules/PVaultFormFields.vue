<script setup lang="ts">
/**
 * The fields of the New vault form (`useVaultForm`): the program (name,
 * platform, target domain, program URL) and its scope (in and out, one
 * pattern per line). Used by the New vault composer and by the first
 * vault step of the onboarding, which can leave the scope folded away.
 */
import { computed } from 'vue'
import { Translation as I18nT } from 'vue-i18n'
import PFormField from '../atoms/PFormField.vue'
import PInput from '../atoms/PInput.vue'
import PSelect from '../atoms/PSelect.vue'
import PTextarea from '../atoms/PTextarea.vue'
import PVaultAppearance from './PVaultAppearance.vue'
import type { VaultForm } from '@/composables/useVaultForm'
import { t } from '@/i18n'
import '../organisms/composer-content.css'

interface Props {
  form:       VaultForm
  autofocus?: boolean
  scope?:     boolean
}

withDefaults(defineProps<Props>(), {
  autofocus: true,
  scope:     true,
})

const PLATFORM_OPTIONS = computed(() => [
  { value: 'hackerone', label: 'HackerOne' },
  { value: 'bugcrowd',  label: 'Bugcrowd' },
  { value: 'intigriti', label: 'Intigriti' },
  { value: 'yeswehack', label: 'YesWeHack' },
  { value: 'custom',    label: t('shell.newVault.custom') },
])
</script>

<template>
  <section class="p-composer-section">
    <div class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ t('shell.newVault.program') }}</h3>
    </div>

    <div class="p-composer-row p-composer-row--wide-first">
      <PFormField :label="t('shell.newVault.name')" required>
        <PInput v-model="form.name.value" placeholder="Example Inc" :autofocus="autofocus" />
      </PFormField>

      <PFormField :label="t('shell.newVault.platform')">
        <PSelect v-model="form.platform.value" :options="PLATFORM_OPTIONS" />
      </PFormField>
    </div>

    <div class="p-composer-row">
      <PFormField :label="t('shell.newVault.domain')" required :hint="t('shell.newVault.domainHint')">
        <PInput v-model="form.targetDomain.value" placeholder="example.com" mono />
      </PFormField>

      <PFormField :label="t('shell.newVault.url')" :hint="t('shell.newVault.urlHint')">
        <PInput v-model="form.programUrl.value" placeholder="https://hackerone.com/example" mono type="url" />
      </PFormField>
    </div>
  </section>

  <section class="p-composer-section">
    <div class="p-composer-section__head">
      <h3 class="p-composer-section__title">Appearance</h3>
      <p class="p-composer-section__hint">How the vault shows in the vault column. A vault created from a program takes the program's picture.</p>
    </div>

    <PVaultAppearance
      :name="form.name.value"
      :color="form.avatarColor.value"
      :picture="form.avatarPicture.value"
      @update:color="form.avatarColor.value = $event"
      @update:picture="form.avatarPicture.value = $event"
    />
  </section>

  <section v-if="scope" class="p-composer-section">
    <div class="p-composer-section__head">
      <h3 class="p-composer-section__title">{{ t('shell.newVault.scope') }}</h3>
      <I18nT keypath="shell.newVault.scopeHint" tag="p" class="p-composer-section__hint" scope="global"><template #pattern><code>*.domain</code></template></I18nT>
    </div>

    <div class="p-composer-row">
      <PFormField :label="t('shell.newVault.inScope')">
        <PTextarea v-model="form.scopeIn.value" :rows="5" placeholder="*.example.com&#10;api.example.com" mono />
      </PFormField>

      <PFormField :label="t('shell.newVault.outOfScope')">
        <PTextarea v-model="form.scopeOut.value" :rows="5" placeholder="admin.example.com&#10;status.example.com" mono />
      </PFormField>
    </div>
  </section>

  <div v-if="form.error.value" class="p-vault-fields__error" role="alert">{{ form.error.value }}</div>
</template>

<style scoped>
.p-composer-section__hint code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-muted);
}

.p-vault-fields__error {
  font-size: var(--t-sm);
  color: var(--err);
  line-height: 1.5;
}
</style>
