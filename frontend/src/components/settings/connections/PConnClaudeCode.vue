<script setup lang="ts">
/**
 * Connect Claude Code: numbered steps with this machine's real commands
 * (interpreter, script path, backend address) and copy buttons. With a
 * just-issued token the commands hold it; otherwise they show a
 * placeholder and point at creating a token. When the backend runs in
 * WSL the user first says where Claude Code runs (Windows or WSL), and
 * only that side's commands are shown; the choice is remembered as an
 * interface preference. Nothing else is stored.
 */

import { useLocalStorage } from '@vueuse/core'
import { computed, onMounted } from 'vue'
import PButton from '@/components/atoms/PButton.vue'
import PIcon from '@/components/atoms/PIcon.vue'
import PSegmented from '@/components/atoms/PSegmented.vue'
import { useMcpSwitchStore } from '@/stores/mcpSwitch'
import { useUiStore } from '@/stores/ui'
import { browserOnWindows, claudeCodeSteps, needsSide } from '@/utils/connections/claudeCode'
import './connections.css'

interface Props {
  token?:   string | null
  rotated?: boolean
}

const props = withDefaults(defineProps<Props>(), { token: null, rotated: false })

const emit = defineEmits<{ create: [] }>()

const mcp = useMcpSwitchStore()
const ui = useUiStore()

type Side = 'windows' | 'wsl'

const SIDES: { value: Side; label: string }[] = [
  { value: 'windows', label: 'Windows (PowerShell, cmd)' },
  { value: 'wsl',     label: 'WSL (Linux shell)' },
]

const launcher = computed(() => mcp.state?.launcher ?? null)
const side = useLocalStorage<Side>('phantom.claudeCode.side', browserOnWindows() ? 'windows' : 'wsl')
const choose = computed<boolean>(() => needsSide(launcher.value))

const steps = computed(() => launcher.value
  ? claudeCodeSteps(launcher.value, { token: props.token, enabled: mcp.state?.enabled, windows: side.value === 'windows' })
  : [])

/**
 * Copy a command and say so.
 */
async function copy(text: string, what: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)
    ui.notify(`Copied ${what}`)
  } catch {
    ui.notify('Copy failed; select the text and copy it by hand', 'danger')
  }
}

onMounted(() => {
  if (!mcp.state) {
    void mcp.load()
  }
})
</script>

<template>
  <section class="p-conn-card p-claude">
    <header class="p-claude__head">
      <div>
        <h3>Connect Claude Code</h3>
        <p>Messages you write on the Agent page arrive in a running Claude Code session; Claude replies into the same conversation and has every Phantom tool. Channels are a Claude Code research preview: a claude.ai login or Console API key, Claude Code up to date, and on Team or Enterprise an admin who enabled channels.</p>
      </div>
      <PButton v-if="!token" variant="secondary" size="sm" @click="emit('create')">Create a token</PButton>
    </header>

    <p v-if="rotated" class="p-claude__note" role="status">The token was rotated: run steps 3 and 4 again, then restart Claude Code with the channel.</p>
    <p v-if="launcher?.container" class="p-claude__note" role="status">The backend runs in a container, so the paths below are the container's. Run the channel from a checkout on this machine with its own Python, or use the tools-only command.</p>

    <div v-if="choose" class="p-claude__side">
      <div>
        <strong>Where do you run Claude Code?</strong>
        <span>Phantom runs in WSL ({{ launcher?.wsl_distro }}). Claude Code starts the registered command on its own side, so the commands below are for the side you pick.</span>
      </div>
      <PSegmented v-model="side" :options="SIDES" label="Where Claude Code runs" />
    </div>

    <ol class="p-claude__steps">
      <li v-for="(step, index) in steps" :key="step.key" :class="{ 'is-optional': step.optional }">
        <span class="p-claude__num" aria-hidden="true">{{ index + 1 }}</span>
        <div class="p-claude__body">
          <strong>{{ step.title }}<em v-if="step.optional"> optional</em></strong>
          <span>{{ step.text }}</span>
          <div v-if="step.command" class="p-claude__command">
            <pre class="p-conn-mono">{{ step.command }}</pre>
            <PButton variant="secondary" size="sm" :aria-label="`Copy: ${step.title}`" @click="copy(step.command ?? '', step.title.toLowerCase())">
              <template #icon><PIcon name="copy" :size="13" /></template>
              Copy
            </PButton>
          </div>
        </div>
      </li>
    </ol>

    <p class="p-claude__foot">Never paste the token into chats or issues; rotate it here if it was exposed. Troubleshooting: docs/agents/claude-code.md.</p>
  </section>
</template>

<style scoped>
.p-claude__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.p-claude__head h3 {
  margin: 0 0 4px;
  font-size: 14px;
  font-weight: 600;
}

.p-claude__head p,
.p-claude__foot {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg-muted);
  max-width: 640px;
}

.p-claude__note {
  margin: 0;
  padding: 8px 12px;
  border-radius: var(--r-2);
  background: var(--accent-soft);
  font-size: 12.5px;
  color: var(--fg);
}

.p-claude__steps {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.p-claude__steps li {
  display: flex;
  gap: 12px;
}

.p-claude__num {
  flex-shrink: 0;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line-strong);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--fg-muted);
}

.p-claude__body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.p-claude__body strong {
  font-size: 13px;
  font-weight: 600;
}

.p-claude__body em {
  font-style: normal;
  font-weight: 500;
  font-size: 11.5px;
  color: var(--fg-faint);
}

.p-claude__body > span {
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--fg-muted);
}

.p-claude__side {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 20px;
  padding: 12px 14px;
  border-radius: var(--r-3);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
}

.p-claude__side > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1 1 260px;
}

.p-claude__side strong {
  font-size: 13px;
  font-weight: 600;
}

.p-claude__side span {
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--fg-muted);
}

.p-claude__command {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 2px;
}

.p-claude__command pre {
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 8px 10px;
  border-radius: var(--r-2);
  background: var(--bg-sunken);
  box-shadow: inset 0 0 0 1px var(--line);
  font-size: 12px;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-all;
  color: var(--fg);
}
</style>
