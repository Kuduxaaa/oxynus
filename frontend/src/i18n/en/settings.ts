/**
 * English: the Settings page. Its sidebar, section headers, the Privacy
 * cards (downloads, Intruder) and Appearance (theme and language). The
 * AI & Agents module and its connections have their own areas.
 */

const settings = {
  title:  'Settings',
  footer: 'Saved on the backend',
  nav:    'Settings sections',

  groups: {
    general: 'General',
    ai:      'Intelligence',
  },

  sections: {
    diagnostics:   'Diagnostics',
    diagnosticsSub: 'Database, storage, workers',
    plugins:       'Plugins',
    pluginsSub:    'Formats, importers, views',
    privacy:       'Privacy',
    privacySub:    'Secrets, exports, Intruder',
    appearance:    'Appearance',
    appearanceSub: 'Theme, language',
    ai:            'AI & Agents',
    aiSub:         'Models, bridges, access',
    proxy:         'Proxy & TLS',
    proxySub:      'Listener, CA, upstream · in Proxy',
  },

  aiTabs: {
    overview:    'Overview',
    connections: 'Connections',
    access:      'Access',
    activity:    'Activity',
  },

  diagnostics: {
    title:    'Diagnostics',
    lead:     'The state of every part of this workstation, read from it just now. Copy the report into a bug report when something is wrong.',
    checking: 'Checking…',
    unknown:  'Not checked',
    again:    'Check again',
    copy:     'Copy report',
    copied:   'Diagnostics report copied',
    failed:   'Diagnostics could not be read: {reason}',
    yes:      'yes',
    no:       'no',
    state: {
      ok:   'Everything works',
      warn: 'Works, with warnings',
      fail: 'Something needs attention',
    },
    badge: {
      ok:   'ok',
      warn: 'warning',
      fail: 'failing',
      off:  'off',
    },
    checks: {
      database:   'Database',
      migrations: 'Schema migrations',
      storage:    'File storage',
      disk:       'Disk space',
      scans:      'Scan workers',
      background: 'Background tasks',
      proxy:      'Proxy listener',
      safety:     'Emergency stop',
    },
  },

  privacy: {
    title:     'Privacy',
    lead:      'Phantom masks captured credentials on screen. Here you decide what AI agents, downloads and exports receive.',
    loadError: 'Could not load the redaction policies: {error}',
    retry:     'Retry',
    loading:   'Loading',
  },

  exports: {
    title:      'Downloads and exports',
    text:       'Files leave the workstation: attached to reports, shared with a team, uploaded. Decide whether captured credentials go with them.',
    label:      'What downloads contain',
    redact:     'Mask secrets',
    redactText: 'Downloads always have credentials masked. Compressed bodies are saved decoded so they can be masked.',
    ask:        'Ask every time',
    askText:    'Each download offers a masked copy or the bytes as captured.',
    reveal:     'As captured',
    revealText: 'Downloads are the stored bytes, credentials included. A masked copy is still offered.',
    savedRedact: 'Downloads now mask secrets',
    savedAsk:    'Downloads now ask each time',
    savedReveal: 'Downloads now keep captured secrets',
  },

  approvals: {
    title:       'Agent approvals',
    text:        'Decide whether an agent may start a scan or an Intruder attack on its own, or must ask you first. An approval lets that agent start that one operation against that host, once, within an hour.',
    label:       'When an agent starts active testing',
    ask:         'Ask me each time',
    askText:     'The agent is told to wait; the request appears here and in notifications.',
    allowed:     'Let agents start',
    allowedText: 'Agents start scans and attacks within the scope, the engagement rules and their quotas.',
    waiting:     'Waiting for you',
    none:        'No requests are waiting.',
    recent:      'Recent decisions',
    agent:       'An agent',
    scan:        'Scan {host}',
    attack:      'Intruder attack against {host}',
    approve:     'Approve once',
    deny:        'Deny',
    approved:    'Approved: the agent may start it once within an hour',
    denied:      'Denied',
    status: { pending: 'waiting', approved: 'approved', denied: 'denied', used: 'started', expired: 'lapsed' },
  },

  intruder: {
    title:       'Agents and Intruder',
    text:        'Agents can build Intruder attacks over MCP. Decide whether they may also send them; agent attacks are capped at {requests} requests and {rate} per second, inside the vault scope.',
    label:       'What agents may do with Intruder',
    allowed:     'Run attacks',
    allowedText: 'Agents create, estimate, start, pause and cancel attacks within the agent quotas.',
    preview:     'Plan only',
    previewText: 'Agents create and estimate attacks; only you can start them.',
    savedAllow:  'Agents may run Intruder attacks',
    savedPlan:   'Agents may only plan Intruder attacks',
  },

  plugins: {
    title:       'Plugins',
    lead:        'Report formats, importers and body views written by others. A plugin runs in its own process, gets only what you send it, and runs only after you grant what it asks for.',
    install:     'Install plugin',
    installing:  'Installing…',
    choose:      'Plugin package (.zip)',
    empty:       'No plugins yet. Install a package (.zip); the repository has examples in plugins/examples.',
    isolation:   'Each call runs in a separate Python process with none of Phantom’s data, keys or settings, under a time limit. It still runs as your user and can reach the network, so install only plugins you trust.',
    enable:      'Grant and enable',
    enableAgain: 'Enable again',
    disable:     'Disable',
    pin:         'Pin to this version',
    unpin:       'Allow updates',
    uninstall:   'Uninstall',
    enabled:     'Enabled',
    pinned:      'Pinned',
    asks:        'It asks to',
    adds:        'Adds',
    from:        'updated from {version}',
    by:          'by {author}',
    lastError:   'Last error',
    digest:      'Package SHA-256',
    reasons: {
      new:         'Waiting for your consent',
      user:        'Disabled',
      permissions: 'This version asks for more; review and enable it again',
      failures:    'Disabled after failing {count} times in a row',
    },
    kinds: {
      report_format: 'Report format',
      importer:      'Importer',
      renderer:      'Body view',
    },
  },

  appearance: {
    title: 'Appearance',
    lead:  'Interface preferences for this device. They stay in this browser and never reach the backend.',
  },

  theme: {
    title:      'Theme',
    text:       'How Phantom looks on this device. System follows your operating system and switches with it.',
    dark:       'Dark',
    darkText:   'Kuro, black ground',
    light:      'Light',
    lightText:  'Shiro, warm paper',
    system:     'System',
    systemText: 'Matches the OS setting',
  },

  language: {
    title:   'Language',
    text:    'The language of menus, labels and messages. Requests, payloads, code and your own notes are never translated.',
    label:   'Interface language',
    en:      'Interface in English',
    ru:      'Interface in Russian',
    changed: 'Interface language: English',
  },

  setup: {
    title:  'First-run setup',
    text:   'Walk through language, theme, a vault and an agent connection again. Nothing you already have is changed.',
    action: 'Run setup again',
  },
}

export type SettingsMessages = typeof settings

export default settings
