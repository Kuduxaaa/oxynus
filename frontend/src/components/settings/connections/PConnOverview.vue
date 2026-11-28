<script setup lang="ts">
/**
 * Connections overview: the MCP server switch, the development-mode
 * banner, counts from the backend, the call to action while no token
 * exists, and the Connect Claude Code steps.
 */

import { computed } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import { useConnectionsStore } from '@/stores/connections'
import PConnClaudeCode from './PConnClaudeCode.vue'
import PConnMcpSwitch from './PConnMcpSwitch.vue'
import './connections.css'

const emit = defineEmits<{ go: [section: string, create?: boolean] }>()

const connections = useConnectionsStore()

const stats = computed(() => {
  const status = connections.status

  return status
    ? [
        { label: 'Active tokens',       value: status.tokens_active,  sub: `${status.tokens_total} in total`, section: 'tokens' },
        { label: 'Agents online',       value: status.agents_online,  sub: `${status.agents_total} known`,    section: 'agents' },
        { label: 'Open streams',        value: status.open_streams,   sub: 'subscriptions/listen',            section: 'agents' },
        { label: 'Operations, 24 hours', value: status.audit_last_24h, sub: 'audited agent calls',             section: 'activity' },
      ]
    : []
})
</script>

<template>
  <div class="p-conn-page">
    <header class="p-conn-head">
      <div>
        <h2>Overview</h2>
        <p>External agents reach Phantom over MCP with a token you issue. What each token may do is set by its grants; a few user-only rules no grant can override.</p>
      </div>
    </header>

    <PConnMcpSwitch />

    <div v-if="connections.status?.dev_mode" class="p-overview__dev" role="alert">
      <PIcon name="eye" :size="16" />
      <div>
        <strong>Development mode: MCP needs no token</strong>
        <span>The backend runs with <code class="p-conn-mono">PHANTOM_MCP_AUTH=dev</code>. Every MCP request acts with every grant on every vault; only the hard user-only rules still apply. Unset it and restart the backend to require tokens.</span>
      </div>
    </div>

    <div v-if="connections.status && connections.status.tokens_total === 0 && !connections.status.dev_mode" class="p-overview__cta">
      <div>
        <strong>MCP now requires a token</strong>
        <span>MCP clients you connected before (Claude Code, Codex, the stdio bridge) now get <code class="p-conn-mono">401</code>. Create a token: its result shows the command or configuration for each client, filled in.</span>
      </div>
      <PButton variant="accent" size="md" @click="emit('go', 'tokens', true)">Create a token</PButton>
    </div>

    <div class="p-overview__stats">
      <button v-for="stat in stats" :key="stat.label" type="button" class="p-overview__stat" @click="emit('go', stat.section)">
        <span>{{ stat.label }}</span>
        <strong>{{ stat.value }}</strong>
        <small>{{ stat.sub }}</small>
      </button>
    </div>

    <div class="p-conn-card">
      <div class="p-conn-meta">
        <span>Authentication <b>{{ connections.status?.auth_mode === 'dev' ? 'development mode' : 'personal access tokens' }}</b></span>
        <span>Endpoints <b class="p-conn-mono">{{ connections.status?.mcp_paths.join(', ') }}</b></span>
        <span>Metadata <b class="p-conn-mono">/.well-known/oauth-protected-resource</b></span>
      </div>
    </div>

    <PConnClaudeCode @create="emit('go', 'tokens', true)" />
  </div>
</template>

<style scoped>
.p-overview__dev,
.p-overview__cta {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  border-radius: var(--r-3);
}

.p-overview__dev {
  align-items: flex-start;
  background: var(--sev-medium-bg);
  box-shadow: inset 0 0 0 1px var(--sev-medium-bd);
  color: var(--warn);
}

.p-overview__cta {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px var(--accent-strong);
}

.p-overview__dev div,
.p-overview__cta div {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.p-overview__dev strong,
.p-overview__cta strong {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--fg);
}

.p-overview__dev span,
.p-overview__cta span {
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg-muted);
}

.p-overview__stats {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}

.p-overview__stat {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 16px;
  border-radius: var(--r-3);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px var(--line);
  text-align: left;
  transition: box-shadow var(--dur-fast) var(--ease);
}

.p-overview__stat:hover {
  box-shadow: inset 0 0 0 1px var(--line-strong);
}

.p-overview__stat:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}

.p-overview__stat span {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: var(--tracking-label);
  text-transform: uppercase;
  color: var(--fg-faint);
}

.p-overview__stat strong {
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 700;
  letter-spacing: var(--tracking-tighter);
}

.p-overview__stat small {
  font-size: 11.5px;
  color: var(--fg-faint);
}
</style>
