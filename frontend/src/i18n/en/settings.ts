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
