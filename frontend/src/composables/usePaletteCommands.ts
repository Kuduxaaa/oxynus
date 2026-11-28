/**
 * The command palette's catalogue and search: navigation, creation
 * actions, the agent's commands, proxy control, vault switching and jumps to targets,
 * findings, signatures and tags of the active vault, filtered by the
 * query and grouped in display order.
 */

import { computed, type Ref } from 'vue'
import { useRouter } from 'vue-router'
import type { IconName } from '@/components/icons/icon-paths'
import { useAgentCommands } from '@/composables/useAgentCommands'
import { useDetailLayout } from '@/composables/useDetailLayout'
import { useAnnotationsStore } from '@/stores/annotations'
import { useDecoderStore } from '@/stores/decoder'
import { useFindingsStore } from '@/stores/findings'
import { useProxyStore } from '@/stores/proxy'
import { useTargetsStore } from '@/stores/targets'
import { useTemplatesStore } from '@/stores/templates'
import { useUiStore } from '@/stores/ui'
import { useVaultsStore } from '@/stores/vaults'
import { tagPath } from '@/utils/tagPage'

export interface Command {
  id: string
  group: 'Navigate' | 'Actions' | 'Vaults' | 'Jump to'
  label: string
  icon: IconName
  kbd?: string
  sub?: string
  run: () => void | Promise<void>
}

export function usePaletteCommands(query: Ref<string>) {
  const ui = useUiStore()
  const router = useRouter()
  const decoder = useDecoderStore()
  const vaults = useVaultsStore()
  const targets = useTargetsStore()
  const findings = useFindingsStore()
  const templates = useTemplatesStore()
  const proxy = useProxyStore()
  const annotations = useAnnotationsStore()
  const agentCommands = useAgentCommands()
  const historyLayout = useDetailLayout('history')

  function openDecoder(): void {
    decoder.focus()
    void router.push({ path: '/proxy', query: { tool: 'decoder' } })
  }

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
      { id: 'go-decoder', group: 'Navigate', label: 'Open Decoder', sub: 'Offline encoding and JWT inspection', icon: 'decoder', run: openDecoder },
      { id: 'go-payloads', group: 'Navigate', label: 'Go to Payloads', kbd: 'G L', icon: 'payload', run: nav('/payloads') },
      { id: 'go-notes', group: 'Navigate', label: 'Go to Notes', kbd: 'G N', icon: 'note', run: nav('/notes') },
      { id: 'go-reports', group: 'Navigate', label: 'Go to Reports', kbd: 'G R', icon: 'report', run: nav('/reports') },
      { id: 'go-settings', group: 'Navigate', label: 'Go to Settings', kbd: 'G ,', icon: 'settings', run: nav('/settings') },
      { id: 'go-proxy', group: 'Navigate', label: 'Go to Proxy', kbd: 'G P', icon: 'proxy', run: nav('/proxy') },
      ...agentCommands.value,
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
        {
          id:    'history-layout',
          group: 'Actions',
          label: historyLayout.chosen.value === 'bottom' ? 'History: show request detail beside the table' : 'History: show request detail below the table',
          sub:   'Proxy history layout',
          kbd:   'Alt L',
          icon:  historyLayout.chosen.value === 'bottom' ? 'inspector' : 'panel-bottom',
          run:   historyLayout.toggle,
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

      for (const tag of annotations.tags) {
        list.push({
          id:    `tag-${tag.id}`,
          group: 'Jump to',
          label: `Tag: ${tag.name}`,
          sub:   `tag · ${tag.count} tagged`,
          icon:  'tag',
          run:   nav(tagPath(tag.id)),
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

  return { matches, grouped, ordered }
}
