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
