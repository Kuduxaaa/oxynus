<script setup lang="ts">
/**
 * What AI agents connected over MCP receive from captured data, and
 * whether they may ask to reveal secrets for a single call. Saved on the
 * backend as soon as it changes; agents cannot change it themselves.
 */

import { computed } from 'vue'
import PChoiceList, { type Choice } from '@/components/molecules/PChoiceList.vue'
import PToggle from '@/components/atoms/PToggle.vue'
import PSettingsCard from '@/components/proxy/settings/PSettingsCard.vue'
import type { McpRedactionMode } from '@/api/types'
import { useRedactionStore } from '@/stores/redaction'

const TEXT = [
  'Agents connected over MCP read history, intercepted messages, findings and scan logs.',
  'Only you can change what they see; an agent cannot widen its own access.',
].join(' ')

const CHOICES: Choice<McpRedactionMode>[] = [
  { value: 'redact', title: 'Mask secrets', text: 'Credentials, cookies and tokens reach agents as typed placeholders. Agents can still replay with them; the originals are restored on send.', recommended: true },
  { value: 'reveal', title: 'Share as captured', text: 'Agents receive captured values unchanged, including live credentials.', caution: true },
]

const redaction = useRedactionStore()

const mode = computed<McpRedactionMode>({
  get: () => redaction.policy?.mcp.mode ?? 'redact',
  set: (value) => {
    if (redaction.policy) {
      void redaction.save(
        { mcp: { ...redaction.policy.mcp, mode: value } },
        value === 'redact' ? 'Agents now receive masked secrets' : 'Agents now receive captured secrets',
      )
    }
  },
})

const allowReveal = computed<boolean>({
  get: () => redaction.policy?.mcp.allow_reveal_argument ?? false,
  set: (value) => {
    if (redaction.policy) {
      void redaction.save(
        { mcp: { ...redaction.policy.mcp, allow_reveal_argument: value } },
        value ? 'Agents may ask to reveal secrets per call' : 'Agents can no longer ask to reveal secrets',
      )
    }
  },
})
</script>

<template>
  <PSettingsCard icon="layers" title="AI agents (MCP)" :text="TEXT">
    <PChoiceList v-model="mode" :choices="CHOICES" label="What agents receive" :disabled="redaction.saving" />

    <div v-if="mode === 'redact'" class="p-agents__reveal">
      <div>
        <strong>Let agents ask to reveal for one call</strong>
        <span>Tools that return captured data accept <code>reveal_secrets: true</code>. Off by default.</span>
      </div>
      <PToggle v-model="allowReveal" :disabled="redaction.saving" aria-label="Let agents ask to reveal for one call" />
    </div>
  </PSettingsCard>
</template>

<style scoped>
.p-agents__reveal {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 4px 2px 0;
}

.p-agents__reveal div {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.p-agents__reveal strong {
  font-size: 13px;
  font-weight: 600;
}

.p-agents__reveal span {
  font-size: 12px;
  line-height: 1.5;
  color: var(--fg-faint);
}

.p-agents__reveal code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--fg-muted);
}
</style>
