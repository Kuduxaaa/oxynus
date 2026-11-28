<script setup lang="ts">
/**
 * The issued token, shown once: the plaintext with a copy button, then
 * what to do with it for the chosen client. Claude Code gets its
 * numbered live-channel steps holding this token; an MCP client gets
 * the MCP URL (editable, since the backend may also be reached
 * directly) and ready-to-copy configurations; a custom Bridge client
 * gets the Bridge address and the reference client. The other clients'
 * setups stay one click away. Nothing here is stored; closing the
 * composer drops the plaintext for good.
 */

import { computed, ref } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PInput from '@/components/atoms/PInput.vue'
import type { TokenIssued } from '@/api/connectionsTypes'
import type { BridgeClient } from '@/composables/useAiComposer'
import { useMcpSwitchStore } from '@/stores/mcpSwitch'
import { useUiStore } from '@/stores/ui'
import { mcpUrl, snippets } from '@/utils/connections/snippets'
import PConnClaudeCode from './PConnClaudeCode.vue'
import '../ai/ai.css'
import './connections.css'

interface Props {
  issued:  TokenIssued
  rotated: boolean
  client?: BridgeClient
}

const props = withDefaults(defineProps<Props>(), { client: 'claude_code' })

const ui = useUiStore()
const mcp = useMcpSwitchStore()

const url = ref<string>(mcpUrl(window.location.origin))
const others = ref<boolean>(false)

const bridgeUrl = computed<string>(() => url.value.trim().replace(/\/mcp$/, '').replace(/\/api\/v1$/, ''))
const bridgeCommand = computed<string>(() => `PHANTOM_TOKEN=${props.issued.plaintext} python docs/examples/bridge_client.py --url ${bridgeUrl.value}`)

const direct = computed<boolean>(() => props.client === 'mcp' || props.client === 'codex')
const configs = computed(() => snippets(url.value.trim(), props.issued.plaintext, mcp.state?.launcher, props.client))

/**
 * Copy text to the clipboard and say so.
 */
async function copy(text: string, what: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)
    ui.notify(`Copied ${what}`)
  } catch {
    ui.notify('Copy failed; select the text and copy it by hand', 'danger')
  }
}
</script>

<template>
  <section class="p-composer-section">
    <div class="p-token-result__once" role="status">
      <PIcon name="lock" :size="16" />
      <div>
        <strong>{{ rotated ? 'New secret for' : 'Token for' }} {{ issued.token.name }}. Copy it now: it is shown only once.</strong>
        <span v-if="rotated">The previous secret is already revoked; update every client that used it.</span>
        <span v-else>Phantom keeps only a keyed hash. If you lose it, rotate the token.</span>
      </div>
    </div>

    <div class="p-token-result__secret">
      <code class="p-conn-mono" aria-label="Token">{{ issued.plaintext }}</code>
      <PButton variant="accent" size="md" @click="copy(issued.plaintext, 'the token')">
        <template #icon><PIcon name="copy" :size="14" /></template>
        Copy token
      </PButton>
    </div>
  </section>

  <section v-if="client === 'claude_code'" class="p-composer-section">
    <PConnClaudeCode :token="issued.plaintext" :rotated="rotated" />
  </section>

  <section v-if="client === 'custom'" class="p-composer-section">
    <header class="p-composer-section__head">
      <h3 class="p-composer-section__title">Connect your Bridge client</h3>
      <p class="p-composer-section__hint">Send the token as <code class="p-conn-mono">Authorization: Bearer</code> to <code class="p-conn-mono">{{ bridgeUrl }}/api/v1/bridge</code> and start with <code class="p-conn-mono">POST /hello</code>. The protocol is in docs/agent-protocol.md; the reference client runs as is:</p>
    </header>

    <article class="p-token-result__config">
      <header>
        <div><strong>Reference client</strong><span>From a Phantom checkout, with httpx installed.</span></div>
        <PButton variant="secondary" size="sm" aria-label="Copy the reference client command" @click="copy(bridgeCommand, 'the command')">
          <template #icon><PIcon name="copy" :size="13" /></template>
          Copy
        </PButton>
      </header>
      <pre class="p-conn-mono">{{ bridgeCommand }}</pre>
    </article>
  </section>

  <section class="p-composer-section">
    <header class="p-composer-section__head p-ai-split-head">
      <div>
        <h3 class="p-composer-section__title">{{ client === 'codex' ? 'Add it to Codex' : client === 'mcp' ? 'Add it to your MCP client' : 'Other MCP clients' }}</h3>
        <p class="p-composer-section__hint">Uses the address this interface reaches the API on. The backend also serves <code class="p-conn-mono">/mcp</code> directly on its own port.</p>
      </div>
      <PButton v-if="!direct" variant="ghost" size="sm" :aria-expanded="others" @click="others = !others">{{ others ? 'Hide' : 'Show' }}</PButton>
    </header>

    <template v-if="direct || others">
      <label class="p-token-result__url">
        <span>MCP URL</span>
        <PInput v-model="url" mono size="sm" />
      </label>

      <article v-for="(config, index) in configs" :key="config.key" class="p-token-result__config">
        <header>
          <div>
            <strong><span v-if="direct && configs.length > 1" class="p-token-result__num">{{ index + 1 }}</span>{{ config.label }}</strong>
            <span>{{ config.hint }}</span>
          </div>
          <PButton variant="secondary" size="sm" :aria-label="`Copy ${config.label} configuration`" @click="copy(config.text, `the ${config.label} configuration`)">
            <template #icon><PIcon name="copy" :size="13" /></template>
            Copy
          </PButton>
        </header>
        <pre class="p-conn-mono">{{ config.text }}</pre>
      </article>
    </template>
  </section>
</template>

<style scoped>
.p-token-result__once {
  display: flex;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--r-2);
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
  color: var(--accent);
}

.p-token-result__once div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.p-token-result__once strong {
  font-size: 13px;
  font-weight: 600;
  color: var(--fg);
}

.p-token-result__once span {
  font-size: 12px;
  color: var(--fg-muted);
}

.p-token-result__secret {
  display: flex;
  align-items: center;
  gap: 10px;
}

.p-token-result__secret code {
  flex: 1;
  min-width: 0;
  padding: 10px 12px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 12.5px;
  word-break: break-all;
  user-select: all;
}

.p-token-result__url {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: var(--fg-subtle);
}

.p-token-result__url > :last-child {
  flex: 1;
}

.p-token-result__config {
  border-radius: var(--r-2);
  box-shadow: inset 0 0 0 1px var(--line);
  overflow: hidden;
}

.p-token-result__config header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 10px 8px 12px;
  background: var(--surface-2);
}

.p-token-result__config header div {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.p-token-result__config strong {
  font-size: 12.5px;
  font-weight: 600;
}

.p-token-result__config span {
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-token-result__num {
  display: inline-grid;
  place-items: center;
  width: 18px;
  height: 18px;
  margin-right: 8px;
  border-radius: 50%;
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 10.5px;
  color: var(--fg-muted);
}

.p-token-result__config pre {
  margin: 0;
  padding: 10px 12px;
  background: var(--bg-sunken);
  white-space: pre-wrap;
  word-break: break-all;
  line-height: 1.55;
  color: var(--fg-muted);
}
</style>
