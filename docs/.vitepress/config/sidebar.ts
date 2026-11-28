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
      { text: 'Getting started',   link: '/getting-started' },
      { text: 'Concepts',          link: '/concepts' },
      { text: 'Architecture',      link: '/architecture' },
      { text: 'Documentation map', link: '/README' },
    ],
  },
  {
    text      : 'Capture',
    collapsed : false,
    items     : [
      { text: 'Vaults and scope',        link: '/guides/vaults' },
      { text: 'Proxy',                   link: '/guides/proxy/' },
      { text: 'HTTP history',            link: '/guides/proxy/history' },
      { text: 'Protocols and Intercept', link: '/guides/proxy/protocols' },
      { text: 'Capture and retention',   link: '/guides/proxy/capture' },
      { text: 'HAR import and export',   link: '/guides/proxy/har' },
      { text: 'WebSocket sessions',      link: '/guides/proxy/websocket' },
    ],
  },
  {
    text      : 'Investigate',
    collapsed : false,
    items     : [
      { text: 'Repeater',            link: '/guides/repeater' },
      { text: 'Intruder',            link: '/guides/intruder' },
      { text: 'Payload collections', link: '/guides/payloads' },
      { text: 'Comparer',            link: '/guides/comparer' },
      { text: 'Decoder',             link: '/guides/decoder' },
      { text: 'Scans',               link: '/guides/scans' },
    ],
  },
  {
    text      : 'Document',
    collapsed : false,
    items     : [
      { text: 'Research notes',       link: '/guides/notes' },
      { text: 'Annotations and tags', link: '/guides/annotations' },
      { text: 'Findings',             link: '/guides/findings' },
      { text: 'Asset Intelligence',   link: '/guides/assets' },
      { text: 'Report Studio',        link: '/guides/reports' },
    ],
  },
  {
    text      : 'Agents and MCP',
    collapsed : false,
    items     : [
      { text: 'MCP server',               link: '/agents/mcp' },
      { text: 'Claude Code',              link: '/agents/claude-code' },
      { text: 'Claude Code: troubleshooting', link: '/agents/claude-code-troubleshooting' },
      { text: 'MCP resources and events', link: '/agents/mcp-realtime' },
      { text: 'Agent authentication',     link: '/agents/authentication' },
      { text: 'Agent permissions',        link: '/agents/permissions' },
      { text: 'Agent Bridge',             link: '/agents/bridge' },
      { text: 'Bridge protocol',          link: '/agents/bridge-protocol' },
      { text: 'Bridge routes',            link: '/agents/bridge-routes' },
      { text: 'Interface control',        link: '/agents/ui-control' },
      { text: 'Model providers',          link: '/agents/model-providers' },
    ],
  },
  {
    text      : 'Skills',
    collapsed : true,
    items     : [
      { text: 'Skills',         link: '/skills/' },
      { text: 'Skill format',   link: '/skills/format' },
      { text: 'Writing skills', link: '/skills/development' },
    ],
  },
  {
    text      : 'Files',
    collapsed : true,
    items     : [
      { text: 'Vault files',              link: '/files/' },
      { text: 'File storage',             link: '/files/storage' },
      { text: 'Markdown files and notes', link: '/files/markdown-notes' },
    ],
  },
  {
    text      : 'Reference',
    collapsed : false,
    items     : [
      {
        text      : 'Data models',
        link      : '/reference/models/',
        collapsed : true,
        items     : [
          { text: 'Vaults, targets, scans, findings', link: '/reference/models/workspace' },
          { text: 'Traffic and settings',             link: '/reference/models/traffic' },
          { text: 'Research objects',                 link: '/reference/models/research' },
          { text: 'Agents and system',                link: '/reference/models/agents' },
        ],
      },
      {
        text      : 'Signature authoring',
        link      : '/reference/signatures/',
        collapsed : true,
        items     : [
          { text: 'Requests',             link: '/reference/signatures/requests' },
          { text: 'Matchers',             link: '/reference/signatures/matchers' },
          { text: 'Extractors',           link: '/reference/signatures/extractors' },
          { text: 'Variables and DSL',    link: '/reference/signatures/variables' },
          { text: 'Payloads and attacks', link: '/reference/signatures/attacks' },
          { text: 'Examples',             link: '/reference/signatures/examples' },
        ],
      },
      { text: 'Accessibility', link: '/reference/accessibility' },
      { text: 'Localization',  link: '/reference/localization' },
      { text: 'License',       link: '/reference/license' },
      { text: 'Third-party attributions', link: '/reference/third-party-attributions' },
      { text: 'Support',       link: '/support' },
    ],
  },
  {
    text      : 'Design notes',
    collapsed : true,
    items     : [
      { text: 'Agent workspace',       link: '/design/agent-workspace' },
      { text: 'Workspace context',     link: '/design/workspace-context' },
      { text: 'Skills Engine',         link: '/design/skills-engine' },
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
