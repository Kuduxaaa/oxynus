/**
 * Ready-to-copy client configurations for a token, shown once right after
 * the token is created or rotated. They are built in memory from the
 * plaintext and never stored.
 */

import { API_BASE } from '@/api/http'
import type { McpLauncher } from '@/api/settingsTypes'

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
 * Client configurations for one URL and token. Claude Code's live
 * channel has its own steps (`claudeCode.ts`); with the launch facts the
 * list also holds an `mcpServers` entry for clients that only launch a
 * command, with this machine's interpreter and path filled in.
 */
export function snippets(url: string, token: string, launcher?: McpLauncher | null): Snippet[] {
  const header = `Bearer ${token}`
  const list: Snippet[] = [
    {
      key:   'claude',
      label: 'Claude Code (tools only)',
      hint:  'Run once in a terminal. For the live channel, use Connect Claude Code below.',
      text:  `claude mcp add --transport http phantom ${url} --header "Authorization: ${header}"`,
    },
    {
      key:   'codex',
      label: 'Codex (config.toml)',
      hint:  'Add to ~/.codex/config.toml.',
      text:  `[mcp_servers.phantom]\nurl = "${url}"\nhttp_headers = { Authorization = "${header}" }`,
    },
    {
      key:   'json',
      label: 'Generic MCP client (JSON)',
      hint:  'For clients configured with an mcpServers object.',
      text:  JSON.stringify({ mcpServers: { phantom: { type: 'http', url, headers: { Authorization: header } } } }, null, 2),
    },
  ]

  if (launcher) {
    list.push({
      key:   'stdio',
      label: 'stdio bridge (JSON)',
      hint:  'For clients that can only launch a command. The client starts it; nothing to run by hand.',
      text:  JSON.stringify(stdioServer(launcher, token), null, 2),
    })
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
