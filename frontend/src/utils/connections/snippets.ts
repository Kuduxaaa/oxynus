/**
 * Ready-to-copy client configurations for a token, shown once right after
 * the token is created or rotated. They are built in memory from the
 * plaintext and never stored.
 */

import { API_BASE } from '@/api/http'
import type { McpLauncher } from '@/api/settingsTypes'
import type { BridgeClient } from '@/composables/useAiComposer'
import { t } from '@/i18n'

export interface Snippet {
  key:   string
  label: string
  hint:  string
  text:  string
}

/**
 * The MCP endpoint URL the browser reaches the API on: the API origin
 * with `/mcp`, or `<API prefix>/mcp` when the API is served under a
 * relative prefix through the interface's origin (dev proxy, Docker).
 */
export function mcpUrl(origin: string, apiBase: string = API_BASE): string {
  if (/^https?:\/\//.test(apiBase)) {
    return `${new URL(apiBase).origin}/mcp`
  }

  return `${origin.replace(/\/$/, '')}${apiBase.replace(/\/$/, '')}/mcp`
}

/**
 * Client configurations for one URL and token, for the chosen client:
 * Codex gets its config.toml entry only; another MCP client gets the
 * generic entries (with the launch facts, also an `mcpServers` entry for
 * clients that only launch a command); Claude Code's commands live in its
 * own steps (`claudeCode.ts`), so it sees the other clients' entries as
 * extras.
 */
export function snippets(url: string, token: string, launcher?: McpLauncher | null, client: BridgeClient = 'mcp'): Snippet[] {
  const header = `Bearer ${token}`
  const list: Snippet[] = [
    {
      key:   'codex',
      label: t('connections.snippets.codex'),
      hint:  t('connections.snippets.codexHint'),
      text:  `[mcp_servers.phantom]\nurl = "${url}"\nhttp_headers = { Authorization = "${header}" }`,
    },
    {
      key:   'json',
      label: t('connections.snippets.json'),
      hint:  t('connections.snippets.jsonHint'),
      text:  JSON.stringify({ mcpServers: { phantom: { type: 'http', url, headers: { Authorization: header } } } }, null, 2),
    },
  ]

  if (launcher) {
    list.push({
      key:   'stdio',
      label: t('connections.snippets.stdio'),
      hint:  t('connections.snippets.stdioHint'),
      text:  JSON.stringify(stdioServer(launcher, token), null, 2),
    })
  }

  if (client === 'codex') {
    return list.filter((item) => item.key === 'codex')
  }

  if (client === 'mcp') {
    return list.filter((item) => item.key !== 'codex')
  }

  return list
}

/**
 * An `mcpServers` entry that launches the plain stdio bridge.
 */
export function stdioServer(launcher: McpLauncher, token: string): Record<string, unknown> {
  return {
    mcpServers: {
      phantom: {
        command: launcher.python,
        args:    [launcher.script],
        env:     { PHANTOM_URL: launcher.base_url, PHANTOM_MCP_TOKEN: token },
      },
    },
  }
}
