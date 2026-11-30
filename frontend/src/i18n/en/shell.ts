/**
 * English: the app shell. The navigation rail and its tooltips, the
 * sidebar frame, the vault switcher, the offline state, toasts and the
 * small shared pieces with text of their own (row confirmation, inline
 * editor, selection menu, filter lists).
 */

const shell = {
  skip: 'Skip to content',

  nav: {
    label:      'Primary navigation',
    home:       'Phantom home',
    vaults:     'Vaults',
    proxy:      'Proxy',
    targets:    'Targets',
    scans:      'Scans',
    findings:   'Findings',
    assets:     'Assets',
    programs:   'Programs',
    signatures: 'Signatures',
    skills:     'Skills',
    files:      'Files',
    payloads:   'Payloads',
    notes:      'Notes',
    reports:    'Reports',
    agent:      'Agent',
    workflows:  'Workflows',
    settings:   'Settings',
    planned:    '{label} · planned',
  },

  halt: {
    title:    'Emergency stop is on',
    since:    'since {time}',
    hint:     'No scan, attack, Repeater send or replay reaches a target. Capture goes on.',
    resume:   'Resume active work',
    resumed:  'Active work allowed again; paused attacks stay paused',
    stop:     'Stop all active work',
    stopSub:  'Cancel scans, pause attacks, cancel sends',
    stopped:  'Everything active was stopped',
  },

  shortcuts: {
    title:       'Keyboard shortcuts',
    description: 'Every key the interface answers to. Press ? anywhere outside a text field to open this.',
    filter:      'Filter shortcuts',
    none:        'No shortcut matches',
    goTo:        'Go to {page}',
    palette:     'Command palette',
    sidebar:     'Show or hide the sidebar',
    agent:       'Show or hide the agent panel',
    sheet:       'Keyboard shortcuts',
    escape:      'Close the palette, a menu or the inspector',
    move:        'Move through a list',
    open:        'Open the focused row',
    menu:        "Open the focused row's menu (or the Menu key)",
    rename:      'Rename the focused row',
    delete:      'Delete the focused row, confirmed in place',
    save:        'Save a note, report section or file',
    find:        'Find in a request or response',
    layout:      'History: detail below or beside the table',
    groups: {
      general:  'General',
      navigate: 'Pages (G, then the key)',
      lists:    'Lists and rows',
      editing:  'Editing',
    },
  },

  rail: {
    workspace: 'In this vault',
    library:   'Shared across vaults',
    settingsAttention: 'Settings · {state}',
    showSidebar: 'Show sidebar',
    hideSidebar: 'Hide sidebar',
    showAgent:   'Show agent panel',
    hideAgent:   'Hide agent panel',
    palette:     'Search and commands',
    proxyOff:    'Proxy stopped · click to capture',
    proxyHere:   'Capturing on {address} · click to stop',
    proxyOther:  'Capturing into another vault · click to capture here',
  },

  table: {
    loading: 'Loading',
    failed:  "Couldn't load this list",
  },

  channels: {
    actionStart: 'click to start capture into this vault',
    actionStop: 'click to stop capture',
    actionMove: 'click to capture into this vault instead',
    overview: 'Overview',
    home: 'Home',
    homeSub: 'Shared across vaults',
    research: 'Research',
    document: 'Document',
    library: 'Library',
    assist: 'Assist',
    planned: 'Planned',
    addVault: 'New vault',
    vaultMenu: 'Vault options',
    allVaults: 'All vaults',
    manage: 'Rename or delete in Vaults',
    proxyOn: 'Capturing here',
    proxyOffShort: 'Proxy stopped',
    proxyElsewhere: 'Capturing elsewhere',
    vaults: 'Vaults',
  },

  sidebar: {
    label:      'Sidebar',
    find:       'Find request, host, finding…',
    dragToShow: 'Drag to show sidebar',
    resize:     'Resize sidebar',
  },

  vaults: {
    none:   'No vault',
    title:  'Vaults',
    create: 'New vault',
    all:    'All vaults',
  },

  offline: {
    title: "Phantom can't reach its backend",
    hint:  '{error}. Start everything with python run.py from the project folder, or docker compose up.',
  },

  toast: {
    dismiss: 'Dismiss',
  },

  confirm: {
    keep: 'Keep',
  },

  prose: {
    hint: 'Ctrl+Enter to save · Esc to cancel',
  },

  composer: {
    close:  'Close',
    escape: '{key} to close',
    resize: 'Resize panel',
  },

  newVault: {
    title:       'New vault',
    description: 'A vault holds one program: its scope, targets, captured traffic, findings, notes and reports.',
    program:     'Program',
    name:        'Program name',
    platform:    'Platform',
    custom:      'Custom',
    domain:      'Target domain',
    domainHint:  "The program's primary domain.",
    url:         'Program URL',
    urlHint:     'Its page on the platform, if any.',
    scope:       'Scope',
    scopeHint:   'One host, {pattern}, IP or CIDR range per line. Exclusions win. Left empty, the target domain and its subdomains are in scope.',
    inScope:     'In scope',
    outOfScope:  'Out of scope',
    creating:    'Creating…',
    create:      'Create vault',
    created:     'Vault {name} created',
    failed:      'Cannot create the vault',
  },

  choice: {
    recommended: 'Recommended',
  },

  filter: {
    all: 'All',
  },

  selection: {
    copy:         'Copy selection',
    copied:       'Copied selection',
    decoder:      'Send to Decoder',
    agent:        'Ask the agent about this',
    addScope:     'Add {host} to scope',
    removeScope:  'Remove {host} from scope',
    exclude:      'Exclude from scope',
    maskedSecret: 'The selection contains a hidden secret. Reveal secrets first, then select again.',
  },
}

export type ShellMessages = typeof shell

export default shell
