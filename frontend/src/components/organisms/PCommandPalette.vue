<script setup lang="ts">
/**
 * Command palette (Ctrl/Cmd+K).
 *
 * Every entry does something real: navigate, open a creation dialog,
 * control the proxy, switch vault, or jump to a target, finding or
 * signature from the active vault. Arrow keys move the highlight, Enter
 * runs it, Escape closes.
 */
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PIcon from '../atoms/PIcon.vue'
import PKbd from '../atoms/PKbd.vue'
import type { IconName } from '../icons/icon-paths'
import { useFindingsStore } from '@/stores/findings'
import { useProxyStore } from '@/stores/proxy'
import { useTargetsStore } from '@/stores/targets'
import { useTemplatesStore } from '@/stores/templates'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'

interface Command {
  id: string
  group: 'Navigate' | 'Actions' | 'Vaults' | 'Jump to'
  label: string
  icon: IconName
  kbd?: string
  sub?: string
  run: () => void | Promise<void>
}

const ui = useUiStore()
const router = useRouter()
const vaults = useVaultsStore()
const targets = useTargetsStore()
const findings = useFindingsStore()
const templates = useTemplatesStore()
const proxy = useProxyStore()

const query = ref<string>('')
const cursor = ref<number>(0)
const inputRef = ref<HTMLInputElement | null>(null)
const resultsRef = ref<HTMLElement | null>(null)

watch(
  () => ui.paletteOpen,
  (open) => {
    if (!open) {
      return
    }

    query.value = ''
    cursor.value = 0

    void nextTick(() => inputRef.value?.focus())
  },
)

watch(query, () => (cursor.value = 0))

function nav(path: string): () => void {
  return () => {
    void router.push(path)
  }
}

const commands = computed<Command[]>(() => {
  const hasVault = vaults.activeId !== null

  const list: Command[] = [
    { id: 'go-vaults', group: 'Navigate', label: 'Go to Vaults', kbd: 'G V', icon: 'vault', run: nav('/') },
    { id: 'go-targets', group: 'Navigate', label: 'Go to Targets', kbd: 'G T', icon: 'target', run: nav('/targets') },
    { id: 'go-findings', group: 'Navigate', label: 'Go to Findings', kbd: 'G F', icon: 'bug', run: nav('/findings') },
    { id: 'go-scans', group: 'Navigate', label: 'Go to Scans', kbd: 'G S', icon: 'scan', run: nav('/scans') },
    { id: 'go-sigs', group: 'Navigate', label: 'Go to Signatures', kbd: 'G I', icon: 'signature', run: nav('/signatures') },
    { id: 'go-proxy', group: 'Navigate', label: 'Go to Proxy', kbd: 'G P', icon: 'proxy', run: nav('/proxy') },
    { id: 'new-vault', group: 'Actions', label: 'Create vault…', icon: 'vault', run: () => ui.open('vault') },
    { id: 'new-sig', group: 'Actions', label: 'Create new signature…', icon: 'plus', run: () => ui.open('signature') },
  ]

  if (hasVault) {
    list.push(
      { id: 'new-target', group: 'Actions', label: 'Add new target…', icon: 'plus', run: () => ui.open('target') },
      { id: 'new-scan', group: 'Actions', label: 'Run new scan…', icon: 'play', run: () => ui.open('scan') },
      { id: 'new-finding', group: 'Actions', label: 'Record a finding…', icon: 'bug', run: () => ui.open('finding') },
      {
        id: 'proxy-toggle',
        group: 'Actions',
        label: proxy.capturingHere ? 'Stop proxy capture' : 'Start proxy capture',
        icon: proxy.capturingHere ? 'pause' : 'play',
        run: async () => {
          try {
            await proxy.togglePause()
          } catch (error) {
            ui.fail(error)
          }
        },
      },
    )
  }

  for (const vault of vaults.items) {
    if (vault.id !== vaults.activeId) {
      list.push({
        id: `vault-${vault.id}`,
        group: 'Vaults',
        label: `Switch to ${vault.name}`,
        sub: vault.target_domain,
        icon: 'vault',
        run: () => vaults.setActive(vault.id),
      })
    }
  }

  if (query.value.trim()) {
    for (const target of targets.items) {
      list.push({
        id: `target-${target.id}`,
        group: 'Jump to',
        label: target.identifier,
        sub: `target · ${target.findings_count} findings`,
        icon: 'target',
        run: () => {
          targets.setActive(target.id)
          void router.push('/targets')
        },
      })
    }

    for (const finding of findings.items) {
      list.push({
        id: `finding-${finding.id}`,
        group: 'Jump to',
        label: finding.title,
        sub: `finding · ${finding.severity.toLowerCase()}`,
        icon: 'bug',
        run: () => {
          findings.inspect(finding.id)
          void router.push('/findings')
        },
      })
    }

    for (const template of templates.items) {
      list.push({
        id: `sig-${template.pk}`,
        group: 'Jump to',
        label: template.signature_id,
        sub: `signature · v${template.version}`,
        icon: 'signature',
        run: () => {
          void templates.setActive(template.id)
          void router.push('/signatures')
        },
      })
    }
  }

  return list
})

const matches = computed<Command[]>(() => {
  const q = query.value.toLowerCase().trim()

  if (!q) {
    return commands.value
  }

  return commands.value.filter((c) => `${c.label} ${c.group} ${c.sub ?? ''}`.toLowerCase().includes(q)).slice(0, 60)
})

const grouped = computed<Record<string, Command[]>>(() => {
  const acc: Record<string, Command[]> = {}

  for (const c of matches.value) {
    ;(acc[c.group] ??= []).push(c)
  }

  return acc
})

const ordered = computed<Command[]>(() => Object.values(grouped.value).flat())

async function run(cmd: Command | undefined): Promise<void> {
  if (!cmd) {
    return
  }

  ui.closePalette()
  await cmd.run()
}

async function onKeydown(event: KeyboardEvent): Promise<void> {
  if (event.key === 'Escape') {
    ui.closePalette()

    return
  }

  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()

    const size = ordered.value.length || 1
    cursor.value = (cursor.value + (event.key === 'ArrowDown' ? 1 : -1) + size) % size

    await nextTick()
    resultsRef.value?.querySelector('.is-active')?.scrollIntoView({ block: 'nearest' })

    return
  }

  if (event.key === 'Enter') {
    event.preventDefault()
    await run(ordered.value[cursor.value])
  }
}
</script>

<template>
  <Teleport to="body">
    <Transition name="p-palette">
      <div v-if="ui.paletteOpen" class="p-palette" @click.self="ui.closePalette()">
      <div class="p-palette__panel" @click.stop>
        <div class="p-palette__search">
          <PIcon name="search" :size="14" />
          <input
            ref="inputRef"
            v-model="query"
            class="p-palette__input"
            placeholder="Search or run a command…"
            @keydown="onKeydown"
          />
          <PKbd>esc</PKbd>
        </div>

        <div ref="resultsRef" class="p-palette__results">
          <template v-for="(items, group) in grouped" :key="group">
            <div class="p-palette__group">
              <div class="label p-palette__group-label">{{ group }}</div>
              <button
                v-for="cmd in items"
                :key="cmd.id"
                type="button"
                class="p-palette__row"
                :class="{ 'is-active': ordered[cursor]?.id === cmd.id }"
                @mousemove="cursor = ordered.indexOf(cmd)"
                @click="run(cmd)"
              >
                <PIcon :name="cmd.icon" :size="14" class="p-palette__row-icon" />
                <span class="p-palette__row-label">{{ cmd.label }}</span>
                <span v-if="cmd.sub" class="p-palette__row-sub">{{ cmd.sub }}</span>
                <span v-if="cmd.kbd" class="p-palette__row-kbds">
                  <PKbd v-for="(k, i) in cmd.kbd.split(' ')" :key="i">{{ k }}</PKbd>
                </span>
              </button>
            </div>
          </template>

          <div v-if="!matches.length" class="p-palette__empty">
            No commands match "{{ query }}"
          </div>
        </div>

        <footer class="p-palette__footer">
          <span class="p-palette__hint"><PKbd>↑</PKbd><PKbd>↓</PKbd> navigate</span>
          <span class="p-palette__hint"><PKbd>↵</PKbd> select</span>
          <span class="p-palette__spacer" />
          <span>{{ matches.length }} results</span>
        </footer>
      </div>
    </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.p-palette {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: var(--overlay);
  backdrop-filter: var(--overlay-blur);
  -webkit-backdrop-filter: var(--overlay-blur);
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: min(15vh, 120px);
}

.p-palette__panel {
  width: 620px;
  max-width: calc(100vw - 32px);
  max-height: 70vh;
  background: var(--floating);
  border-radius: 16px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: var(--shadow-floating);
}

.p-palette-enter-active {
  transition: opacity 200ms var(--ease-out);
}

.p-palette-leave-active {
  transition: opacity 140ms var(--ease);
}

.p-palette-enter-active .p-palette__panel {
  transition: transform 240ms var(--ease-out);
}

.p-palette-leave-active .p-palette__panel {
  transition: transform 140ms var(--ease);
}

.p-palette-enter-from,
.p-palette-leave-to {
  opacity: 0;
}

.p-palette-enter-from .p-palette__panel {
  transform: translateY(-8px) scale(0.97);
}

.p-palette-leave-to .p-palette__panel {
  transform: scale(0.98);
}

.p-palette__search {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 54px;
  padding: 0 18px;
  border-bottom: 1px solid var(--line);
  color: var(--fg-subtle);
}

.p-palette__input {
  flex: 1;
  border: 0;
  background: transparent;
  outline: none;
  font-size: 15px;
  color: var(--fg);
}

.p-palette__results {
  overflow-y: auto;
  flex: 1;
  padding: 6px 0;
}

.p-palette__group {
  padding: 6px 0;
}

.p-palette__group-label {
  padding: 4px 16px;
}

.p-palette__row {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 8px 16px;
  color: var(--fg);
  text-align: left;
  background: transparent;
}

.p-palette__row:hover,
.p-palette__row.is-active {
  background: var(--hover);
}

.p-palette__row-icon {
  color: var(--fg-muted);
}

.p-palette__row-label {
  flex: 1;
  font-size: var(--t-md);
}

.p-palette__row-sub {
  font-size: var(--t-xs);
  color: var(--fg-subtle);
}

.p-palette__row-kbds {
  display: inline-flex;
  gap: 3px;
}

.p-palette__empty {
  padding: var(--s-9) var(--s-7);
  text-align: center;
  color: var(--fg-subtle);
  font-size: var(--t-sm);
}

.p-palette__footer {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 8px 16px;
  border-top: 1px solid var(--line);
  font-size: var(--t-xs);
  color: var(--fg-subtle);
}

.p-palette__hint {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.p-palette__spacer {
  flex: 1;
}
</style>
