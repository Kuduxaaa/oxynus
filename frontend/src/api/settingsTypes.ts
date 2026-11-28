/**
 * Workstation settings transfer types: the MCP and export redaction
 * policies.
 */

export type McpRedactionMode = 'redact' | 'reveal'
export type ExportRedactionMode = 'redact' | 'reveal' | 'ask'

export interface RedactionSettings {
  mcp:    { mode: McpRedactionMode; allow_reveal_argument: boolean }
  export: { mode: ExportRedactionMode }
}

export interface RedactionSettingsInput {
  mcp?:    RedactionSettings['mcp']
  export?: RedactionSettings['export']
}

/**
 * How a local agent launches `backend/mcp_server.py` on this machine, as
 * the backend reports it.
 */
export interface McpLauncher {
  python:      string
  script:      string
  base_url:    string
  platform:    string
  container:   boolean
  wsl_distro?: string | null
}

/**
 * The MCP server switch (user only) with this machine's launch facts.
 */
export interface McpSwitch {
  enabled:  boolean
  launcher: McpLauncher
}
