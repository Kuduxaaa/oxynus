/**
 * English: the command palette, its groups and the generic commands
 * (navigation, creation, proxy control, vault switching, jumps).
 */

const palette = {
  label:       'Command palette',
  placeholder: 'Search or run a command…',
  input:       'Search or run a command',
  results:     'Commands',
  empty:       'No commands match "{query}"',
  navigate:    'navigate',
  select:      'select',
  count:       '{count} results',

  groups: {
    navigate: 'Navigate',
    actions:  'Actions',
    vaults:   'Vaults',
    jump:     'Jump to',
  },

  go: {
    vaults:     'Go to Vaults',
    targets:    'Go to Targets',
    findings:   'Go to Findings',
    scans:      'Go to Scans',
    signatures: 'Go to Signatures',
    skills:     'Go to Skills',
    files:      'Go to Files',
    payloads:   'Go to Payloads',
    notes:      'Go to Notes',
    reports:    'Go to Reports',
    settings:   'Go to Settings',
    proxy:      'Go to Proxy',
    decoder:    'Open Decoder',
    decoderSub: 'Offline encoding and JWT inspection',
  },

  actions: {
    newVault:      'Create vault…',
    sampleVault:   'Create the sample lab vault',
    newSignature:  'Create new signature…',
    newTarget:     'Add new target…',
    newScan:       'Run new scan…',
    newFinding:    'Record a finding…',
    stopCapture:   'Stop proxy capture',
    startCapture:  'Start proxy capture',
    detailBeside:  'History: show request detail beside the table',
    detailBelow:   'History: show request detail below the table',
    historyLayout: 'Proxy history layout',
    switchVault:   'Switch to {name}',
  },

  jump: {
    target:    'target · {count} findings',
    finding:   'finding · {severity}',
    tag:       'Tag: {name}',
    tagSub:    'tag · {count} tagged',
    signature: 'signature · v{version}',
  },
}

export type PaletteMessages = typeof palette

export default palette
