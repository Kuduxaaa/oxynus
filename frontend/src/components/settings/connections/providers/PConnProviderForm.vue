<script setup lang="ts">
/**
 * Where the provider is and how Phantom signs in: name, base URL,
 * remote or local, the exact host and port a local provider is allowed
 * to reach (confirmed by the user, again whenever it changes), and the
 * credential. A stored credential is never shown: only that it is set
 * and its last four characters.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PFormField from '@/components/atoms/PFormField.vue'
import PInput from '@/components/atoms/PInput.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import type { ProviderForm } from '@/composables/useProviderForm'
import '../connections.css'
import './providers.css'

interface Props {
  form: ProviderForm
}

const props = defineProps<Props>()

const emit = defineEmits<{ clearSecret: [] }>()

const MODES = [
  { value: 'remote' as const, label: 'Remote' },
  { value: 'local' as const, label: 'Local' },
]

const draft = computed(() => props.form.draft.value!)
const stored = computed(() => props.form.original.value)
const keyLabel = computed<string>(() => (props.form.preset.value?.needs_secret ? 'API key' : 'API key (optional)'))
</script>

<template>
  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Connection</h3>
      <p class="p-composer-section__hint">{{ form.preset.value?.hint }}. Remote providers are reached over https and only on public addresses.</p>
    </header>

    <div class="p-prov-grid">
      <PFormField label="Name" required>
        <PInput v-model="draft.displayName" placeholder="Display name" />
      </PFormField>

      <PFormField label="Where it runs">
        <PSegmented v-model="draft.mode" :options="MODES" label="Where it runs" />
      </PFormField>
    </div>

    <PFormField label="Base URL" required :hint="draft.mode === 'local' ? 'http is allowed for a local provider.' : 'https only.'">
      <PInput v-model="draft.baseUrl" type="url" mono placeholder="https://api.example.com/v1" />
    </PFormField>

    <div v-if="draft.mode === 'local' && form.target.value" class="p-prov-confirm" :class="{ 'is-done': form.confirmed.value || !form.needsConfirm.value }">
      <div>
        <template v-if="form.needsConfirm.value">
          Phantom will connect to exactly <code>{{ form.target.value }}</code> for this provider, and nothing else on this machine or your network.
          Redirects, other ports and cloud metadata addresses stay refused, as do Phantom's own API and proxy ports.
        </template>
        <template v-else>
          Authorised: <code>{{ form.target.value }}</code>. Changing the host or port asks again.
        </template>
      </div>

      <PButton
        v-if="form.needsConfirm.value"
        :variant="form.confirmed.value ? 'secondary' : 'accent'"
        size="sm"
        :aria-pressed="form.confirmed.value"
        @click="form.confirmed.value = !form.confirmed.value"
      >
        {{ form.confirmed.value ? 'Confirmed' : `Allow ${form.target.value}` }}
      </PButton>
    </div>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Credential</h3>
      <p class="p-composer-section__hint">Encrypted with Phantom's configuration key and kept in the backend. Never sent to the interface again and never readable over MCP.</p>
    </header>

    <p v-if="stored?.has_secret" class="p-prov-secret">
      Set<span v-if="stored.secret_last4">, ends in <b>…{{ stored.secret_last4 }}</b></span>. Paste a new one to replace it.
      <PButton variant="ghost" size="sm" class="p-conn-danger" @click="emit('clearSecret')">Remove</PButton>
    </p>

    <PFormField :label="keyLabel">
      <PInput v-model="draft.secret" type="password" mono :placeholder="stored?.has_secret ? 'Leave empty to keep it' : 'Paste the key'" />
    </PFormField>
  </section>
</template>
