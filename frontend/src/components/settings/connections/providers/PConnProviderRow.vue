<script setup lang="ts">
/**
 * One provider in the list: name, local or remote with its address,
 * default model, the last test result (with its reason when it failed),
 * credential state and grants, with Test, Edit, enable or disable and
 * Remove (a second click confirms in place).
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import type { Preset } from '@/api/connectionsTypes'
import type { Provider } from '@/api/providerTypes'
import { relative } from '@/utils/connections/expiry'
import { summarize } from '@/utils/connections/grants'
import { failureText, testLine } from '@/utils/connections/providers'
import '../connections.css'
import './providers.css'

interface Props {
  provider: Provider
  presets:  Preset[]
  busy:     boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{ test: []; edit: []; remove: []; enable: [value: boolean] }>()

const confirming = ref<boolean>(false)

const status = computed(() => testLine(props.provider.last_test))
const address = computed<string>(() => (props.provider.mode === 'local' ? `${props.provider.local_host}:${props.provider.local_port}` : new URL(props.provider.base_url).host))
const failure = computed<string | null>(() => (props.provider.last_test.ok === false ? props.provider.last_test.message ?? failureText(props.provider.last_test.code) : null))

/**
 * First click asks, second click removes.
 */
function remove(): void {
  if (!confirming.value) {
    confirming.value = true

    return
  }

  confirming.value = false
  emit('remove')
}
</script>

<template>
  <article class="p-prov-row" :class="{ 'is-off': !provider.enabled }">
    <div class="p-prov-row__main">
      <div class="p-prov-row__title">
        <strong>{{ provider.display_name }}</strong>
        <span class="p-prov-badge" :class="`is-${provider.mode}`">{{ provider.mode }}</span>
        <span class="p-prov-test" :class="`is-${status.tone}`">{{ status.text }}<template v-if="provider.last_test.at"> · {{ relative(provider.last_test.at) }}</template></span>
      </div>

      <div class="p-conn-meta">
        <span class="p-conn-mono">{{ address }}</span>
        <span>Model <b class="p-conn-mono">{{ provider.model ?? 'not chosen' }}</b></span>
        <span>{{ provider.has_secret ? `Key …${provider.secret_last4 ?? ''}` : 'No key' }}</span>
        <span><b>{{ summarize(provider.grants, presets) }}</b>{{ provider.auto_approve.length ? ` · ${provider.auto_approve.length} without asking` : '' }}</span>
        <span v-if="provider.budget_daily_tokens">{{ provider.budget_daily_tokens.toLocaleString() }} tokens a day</span>
      </div>

      <p v-if="failure" class="p-conn-error" role="status">{{ failure }}</p>
    </div>

    <div class="p-conn-actions">
      <template v-if="confirming">
        <span class="p-conn-meta" role="alert">Remove it? Its conversations stay, its key is deleted.</span>
        <PButton variant="ghost" size="sm" @click="confirming = false">Keep</PButton>
        <PButton variant="secondary" size="sm" class="p-conn-danger" :disabled="busy" @click="remove">Remove</PButton>
      </template>

      <template v-else>
        <PToggle :model-value="provider.enabled" :aria-label="provider.enabled ? 'Disable provider' : 'Enable provider'" @update:model-value="(value: boolean) => emit('enable', value)" />
        <PButton variant="secondary" size="sm" :disabled="busy" @click="emit('test')">{{ busy ? 'Testing…' : 'Test' }}</PButton>
        <PButton variant="ghost" size="sm" :disabled="busy" @click="emit('edit')">Edit</PButton>
        <PButton variant="ghost" size="sm" class="p-conn-danger" :disabled="busy" @click="remove">Remove</PButton>
      </template>
    </div>
  </article>
</template>
