import type { DefaultTheme } from 'vitepress'

/**
 * Sidebar groups, in the order of a research session: set up a vault,
 * capture traffic, investigate it, document what was found, then the
 * agent interfaces, the reference, design notes and the roadmap. Long or
 * secondary groups start collapsed so the guides stay in view.
 */
export const sidebar: DefaultTheme.Sidebar = [
  {
    text  : 'Introduction',
    items : [
      { text: 'Getting started',   link: '/en/getting-started' },
      { text: 'Concepts',          link: '/en/concepts' },
      { text: 'Architecture',      link: '/en/architecture' },
      { text: 'Documentation map', link: '/en/README' },
    ],
  },
  {
    text      : 'Capture',
    collapsed : false,
    items     : [
      { text: 'Vaults and scope',        link: '/en/guides/vaults' },
      { text: 'Proxy',                   link: '/en/guides/proxy/' },
      { text: 'HTTP history',            link: '/en/guides/proxy/history' },
      { text: 'Protocols and Intercept', link: '/en/guides/proxy/protocols' },
      { text: 'Capture and retention',   link: '/en/guides/proxy/capture' },
      { text: 'HAR import and export',   link: '/en/guides/proxy/har' },
      { text: 'WebSocket sessions',      link: '/en/guides/proxy/websocket' },
    ],
  },
  {
    text      : 'Investigate',
    collapsed : false,
    items     : [
      { text: 'Repeater',            link: '/en/guides/repeater' },
      { text: 'Intruder',            link: '/en/guides/intruder' },
      { text: 'Payload collections', link: '/en/guides/payloads' },
      { text: 'Comparer',            link: '/en/guides/comparer' },
      { text: 'Decoder',             link: '/en/guides/decoder' },
      { text: 'Sequencer',           link: '/en/guides/sequencer' },
      { text: 'Collections',         link: '/en/guides/collections' },
      { text: 'Scans',               link: '/en/guides/scans' },
    ],
  },
  {
    text      : 'Document',
    collapsed : false,
    items     : [
      { text: 'Research notes',       link: '/en/guides/notes' },
      { text: 'Annotations and tags', link: '/en/guides/annotations' },
      { text: 'Findings',             link: '/en/guides/findings' },
      { text: 'Asset Intelligence',   link: '/en/guides/assets' },
      { text: 'Report Studio',        link: '/en/guides/reports' },
    ],
  },
  {
    text      : 'Agents and MCP',
    collapsed : false,
    items     : [
      { text: 'MCP server',               link: '/en/agents/mcp' },
      { text: 'Claude Code',              link: '/en/agents/claude-code' },
      { text: 'Claude Code: troubleshooting', link: '/en/agents/claude-code-troubleshooting' },
      { text: 'MCP resources and events', link: '/en/agents/mcp-realtime' },
      { text: 'Agent authentication',     link: '/en/agents/authentication' },
      { text: 'Agent permissions',        link: '/en/agents/permissions' },
      { text: 'Agent Bridge',             link: '/en/agents/bridge' },
      { text: 'Bridge protocol',          link: '/en/agents/bridge-protocol' },
      { text: 'Bridge routes',            link: '/en/agents/bridge-routes' },
      { text: 'Interface control',        link: '/en/agents/ui-control' },
      { text: 'Model providers',          link: '/en/agents/model-providers' },
    ],
  },
  {
    text      : 'Skills',
    collapsed : true,
    items     : [
      { text: 'Skills',         link: '/en/skills/' },
      { text: 'Skill format',   link: '/en/skills/format' },
      { text: 'Writing skills', link: '/en/skills/development' },
    ],
  },
  {
    text      : 'Files',
    collapsed : true,
    items     : [
      { text: 'Vault files',              link: '/en/files/' },
      { text: 'File storage',             link: '/en/files/storage' },
      { text: 'Markdown files and notes', link: '/en/files/markdown-notes' },
    ],
  },
  {
    text      : 'Reference',
    collapsed : false,
    items     : [
      {
        text      : 'Data models',
        link      : '/en/reference/models/',
        collapsed : true,
        items     : [
          { text: 'Vaults, targets, scans, findings', link: '/en/reference/models/workspace' },
          { text: 'Traffic and settings',             link: '/en/reference/models/traffic' },
          { text: 'Research objects',                 link: '/en/reference/models/research' },
          { text: 'Agents and system',                link: '/en/reference/models/agents' },
        ],
      },
      {
        text      : 'Signature authoring',
        link      : '/en/reference/signatures/',
        collapsed : true,
        items     : [
          { text: 'Requests',             link: '/en/reference/signatures/requests' },
          { text: 'Matchers',             link: '/en/reference/signatures/matchers' },
          { text: 'Extractors',           link: '/en/reference/signatures/extractors' },
          { text: 'Variables and DSL',    link: '/en/reference/signatures/variables' },
          { text: 'Payloads and attacks', link: '/en/reference/signatures/attacks' },
          { text: 'Examples',             link: '/en/reference/signatures/examples' },
        ],
      },
      { text: 'Accessibility', link: '/en/reference/accessibility' },
      { text: 'Localization',  link: '/en/reference/localization' },
      { text: 'Diagnostics',   link: '/en/reference/diagnostics' },
      { text: 'Threat model',  link: '/en/reference/threat-model' },
      { text: 'Access token',  link: '/en/reference/access' },
      { text: 'Data and backups', link: '/en/reference/backup' },
      { text: 'API conventions', link: '/en/reference/api-conventions' },
      { text: 'License',       link: '/en/reference/license' },
      { text: 'Third-party attributions', link: '/en/reference/third-party-attributions' },
      { text: 'Support',       link: '/en/support' },
    ],
  },
  {
    text      : 'Design notes',
    collapsed : true,
    items     : [
      { text: 'Agent workspace',       link: '/en/design/agent-workspace' },
      { text: 'Workspace context',     link: '/en/design/workspace-context' },
      { text: 'Skills Engine',         link: '/en/design/skills-engine' },
      { text: 'Intruder',              link: '/en/design/intruder' },
      { text: 'Intruder payloads',     link: '/en/design/intruder-payloads' },
      { text: 'Annotations and views', link: '/en/design/research-annotations' },
      { text: 'Files',                 link: '/en/design/vault-files' },
    ],
  },
  {
    text      : 'Roadmap',
    collapsed : true,
    items     : [
      { text: 'Overview',                link: '/en/roadmap/' },
      { text: 'Status',                  link: '/en/roadmap/status' },
      { text: 'Verification log',        link: '/en/roadmap/verification-log' },
      { text: 'Parity matrix',           link: '/en/roadmap/parity-matrix' },
      { text: 'Product direction',       link: '/en/roadmap/product-direction' },
      { text: 'Definition of done',      link: '/en/roadmap/definition-of-done' },
      { text: 'Quality gates',           link: '/en/roadmap/quality-gates' },
      { text: 'References',              link: '/en/roadmap/references' },
      { text: 'M0 Core integrity',       link: '/en/roadmap/m0-core-integrity' },
      { text: 'M1 Proxy and HTTP',       link: '/en/roadmap/m1-proxy-http-workspace' },
      { text: 'M2 Research utilities',   link: '/en/roadmap/m2-research-utilities' },
      { text: 'M3 Scanner and assets',   link: '/en/roadmap/m3-scanner-assets' },
      { text: 'M4 Bounty integrations',  link: '/en/roadmap/m4-bounty-integrations' },
      { text: 'M5 Evidence and reports', link: '/en/roadmap/m5-evidence-reporting' },
      { text: 'M6 Workflows',            link: '/en/roadmap/m6-workflows-extensibility' },
      { text: 'M7 AI research',          link: '/en/roadmap/m7-ai-research' },
      { text: 'M8 Enterprise',           link: '/en/roadmap/m8-enterprise' },
      { text: 'M9 Distribution',         link: '/en/roadmap/m9-distribution' },
    ],
  },
]
