/**
 * Ready-to-copy client configurations for a token, shown once right after
 * the token is created or rotated. They are built in memory from the
 * plaintext and never stored.
 */

import { API_BASE } from '@/api/http'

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
 * Client configurations for one URL and token.
 */
export function snippets(url: string, token: string): Snippet[] {
  const header = `Bearer ${token}`

  return [
    {
      key:   'claude',
      label: 'Claude Code',
      hint:  'Run once in a terminal.',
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
    {
      key:   'stdio',
      label: 'stdio bridge',
      hint:  'For clients that can only launch a command; run from the repository root.',
      text:  `PHANTOM_MCP_TOKEN=${token} PHANTOM_MCP_URL=${url} python backend/mcp_server.py`,
    },
  ]
}
