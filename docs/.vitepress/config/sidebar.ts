import type { DefaultTheme } from 'vitepress'

/**
 * Sidebar groups, built from the current file layout of docs/.
 *
 * Links point at the files where they live today; the later content
 * restructure only has to update this list. Groups that are long or
 * secondary start collapsed so the primary reference stays in view.
 */
export const sidebar: DefaultTheme.Sidebar = [
  {
    text  : 'Getting started',
    items : [
      { text: 'Introduction',      link: '/getting-started' },
      { text: 'Documentation map', link: '/README' },
    ],
  },
  {
    text      : 'Proxy',
    collapsed : false,
    items     : [
      { text: 'Intercepting proxy',    link: '/PhProxy_Guide' },
      { text: 'Protocol support',      link: '/proxy-protocols' },
      { text: 'Capture and retention', link: '/capture' },
      { text: 'HAR import and export', link: '/har' },
      { text: 'WebSocket sessions',    link: '/websocket' },
      { text: 'Repeater',              link: '/repeater' },
      { text: 'Intruder',              link: '/intruder' },
      { text: 'Comparer',              link: '/comparer' },
      { text: 'Decoder',               link: '/decoder' },
    ],
  },
  {
    text      : 'Research',
    collapsed : false,
    items     : [
      { text: 'Research framework',  link: '/research-framework' },
      { text: 'Research notes',      link: '/notes' },
      { text: 'Annotations',         link: '/annotations' },
      { text: 'Payload collections', link: '/payloads' },
      { text: 'Asset Intelligence',  link: '/assets' },
      { text: 'Report Studio',       link: '/reports' },
      { text: 'Data models',         link: '/models' },
    ],
  },
  {
    text      : 'Agents & MCP',
    collapsed : false,
    items     : [
      { text: 'MCP server',               link: '/mcp' },
      { text: 'MCP resources and events', link: '/mcp-realtime' },
      { text: 'Agent Bridge',             link: '/agent-bridge' },
      { text: 'Bridge protocol',          link: '/agent-protocol' },
      { text: 'Bridge routes',            link: '/agent-protocol-routes' },
      { text: 'Agent authentication',     link: '/agent-authentication' },
      { text: 'Agent permissions',        link: '/agent-permissions' },
      { text: 'Model providers',          link: '/cloud-providers' },
    ],
  },
  {
    text      : 'Files',
    collapsed : false,
    items     : [
      { text: 'Vault files',              link: '/vault-files' },
      { text: 'File storage',             link: '/file-storage' },
      { text: 'Markdown files and notes', link: '/file-notes-integration' },
    ],
  },
  {
    text      : 'Reference',
    collapsed : false,
    items     : [
      { text: 'Template development', link: '/Template_Development_Guide' },
      { text: 'Accessibility',        link: '/accessibility' },
    ],
  },
  {
    text      : 'Design',
    collapsed : true,
    items     : [
      { text: 'Agent workspace',       link: '/design/agent-workspace' },
      { text: 'Workspace context',     link: '/design/workspace-context' },
      { text: 'Intruder',              link: '/design/intruder' },
      { text: 'Intruder payloads',     link: '/design/intruder-payloads' },
      { text: 'Annotations and views', link: '/design/research-annotations' },
      { text: 'Files',                 link: '/design/vault-files' },
    ],
  },
  {
    text      : 'Roadmap',
    collapsed : true,
    items     : [
      { text: 'Overview',                link: '/roadmap/' },
      { text: 'Status',                  link: '/roadmap/status' },
      { text: 'Verification log',        link: '/roadmap/verification-log' },
      { text: 'Parity matrix',           link: '/roadmap/parity-matrix' },
      { text: 'Product direction',       link: '/roadmap/product-direction' },
      { text: 'Definition of done',      link: '/roadmap/definition-of-done' },
      { text: 'Quality gates',           link: '/roadmap/quality-gates' },
      { text: 'References',              link: '/roadmap/references' },
      { text: 'M0 Core integrity',       link: '/roadmap/m0-core-integrity' },
      { text: 'M1 Proxy and HTTP',       link: '/roadmap/m1-proxy-http-workspace' },
      { text: 'M2 Research utilities',   link: '/roadmap/m2-research-utilities' },
      { text: 'M3 Scanner and assets',   link: '/roadmap/m3-scanner-assets' },
      { text: 'M4 Bounty integrations',  link: '/roadmap/m4-bounty-integrations' },
      { text: 'M5 Evidence and reports', link: '/roadmap/m5-evidence-reporting' },
      { text: 'M6 Workflows',            link: '/roadmap/m6-workflows-extensibility' },
      { text: 'M7 AI research',          link: '/roadmap/m7-ai-research' },
      { text: 'M8 Enterprise',           link: '/roadmap/m8-enterprise' },
      { text: 'M9 Distribution',         link: '/roadmap/m9-distribution' },
    ],
  },
]
