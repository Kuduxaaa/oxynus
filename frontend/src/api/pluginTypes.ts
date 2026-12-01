/**
 * Plugins (`docs/plugins/index.md`).
 */

export type PluginPermissionId = 'reports.read' | 'flows.import' | 'bodies.read' | 'findings.send'

export type PluginKind = 'report_format' | 'importer' | 'renderer' | 'service_adapter'

export type PluginDisabledReason = 'new' | 'user' | 'permissions' | 'failures'

export interface PluginPermission {
  id:          PluginPermissionId
  description: string
  granted:     boolean
}

export interface PluginContribution {
  plugin:      string
  plugin_name: string
  kind:        PluginKind
  id:          string
  label:       string
  extension:   string | null
  media_type:  string | null
  extensions:  string[]
  media_types: string[]
  auth?:       string | null
}

export interface Plugin {
  id:               number
  plugin_id:        string
  name:             string
  version:          string
  previous_version: string | null
  description:      string
  author:           string
  license:          string
  homepage:         string | null
  sdk:              number
  digest:           string
  size:             number
  enabled:          boolean
  disabled_reason:  PluginDisabledReason | null
  pinned:           boolean
  permissions:      PluginPermission[]
  contributions:    PluginContribution[]
  failures:         number
  last_error:       string | null
  last_error_at:    string | null
  last_used_at:     string | null
  installed_at:     string
  updated_at:       string
  signed_by?:       string | null
  signer_key?:      string | null
}

export interface PluginPublisher {
  id:          number
  name:        string
  fingerprint: string
  public_key:  string
  added_at:    string
}

export interface CatalogEntry {
  id:                string
  name:              string
  version:           string
  description:       string
  license:           string
  source:            string
  publisher:         string
  security:          string
  permissions:       PluginPermissionId[]
  package:           string
  sha256:            string
  signature:         string | null
  signed_by:         string | null
  installed_version: string | null
}

export interface PluginCatalog {
  id:         number
  name:       string
  url:        string
  fetched_at: string | null
  error:      string | null
  entries:    CatalogEntry[]
}

export interface PluginPolicy {
  require_signed: boolean
}

export interface PluginRender {
  text:   string
  masked: boolean
}
