/**
 * English: the first-run onboarding (`/welcome`): the step rail, each
 * step's heading and lead, the footer actions and the summary.
 */

const welcome = {
  tagline:  'Your research workstation, on this machine.',
  progress: 'Setup steps',
  stepOf:   'Step {current} of {total}',
  done:     'Done',
  current:  'Current step',

  steps: {
    language: 'Language',
    theme:    'Theme',
    vault:    'First vault',
    agent:    'Connect an agent',
    done:     'Ready',
  },

  mode: {
    preview: 'Preview. Setup is not marked as finished; a vault or token is created only when you confirm it.',
    again:   'Running setup again. Your vaults, notes and connections stay as they are.',
  },

  language: {
    title: 'Choose your language',
    lead:  'Menus, labels and messages follow it at once. Requests, payloads, code and your own notes are never translated.',
  },

  theme: {
    title: 'Pick a theme',
    lead:  'Kuro is the black ground Phantom is drawn on; Shiro is warm paper for bright rooms. System follows your operating system.',
  },

  vault: {
    title:        'Create your first vault',
    lead:         'A vault holds one program: its scope, targets, captured traffic, findings, notes and reports. Everything you do in Phantom happens inside one.',
    leadOptional: 'You already have vaults, so this step is optional. Fill in a program to add one more, or skip it.',
    scopeShow:    'Add scope rules now',
    scopeHide:    'Leave scope rules for later',
    scopeHint:    'Without rules, the target domain and its subdomains are in scope.',
    created:      'Vault {name} is ready',
    createdText:  'It is now the active vault. Scope, targets and the proxy are on its pages.',
  },

  agent: {
    title:      'Connect an agent',
    lead:       'Let Claude Code, Codex or another MCP client work beside you with a token you control. It reaches Phantom only through MCP and the Bridge, with the permissions you pick.',
    later:      'Optional. Skip it and set it up any time in Settings → AI & Agents.',
    loading:    'Loading permissions…',
    loadFailed: 'Cannot load the permission model: {error}',
    issued:     'The token is shown only here. Copy it and finish the client steps, then continue.',
  },

  summary: {
    title:         'Phantom is ready',
    lead:          'Here is what you set up. All of it can be changed later in Settings.',
    language:      'Language',
    theme:         'Theme',
    vault:         'Vault',
    agent:         'Agent',
    vaultNone:     'None yet',
    vaultExisting: '{count} existing vault | {count} existing vaults',
    agentLater:    'Later, in Settings → AI & Agents',
    agentToken:    '{name} · {client}',
    previewNote:   'Preview: Open Phantom does not mark setup as finished.',
    failed:        'Cannot finish setup: {error}',
  },

  actions: {
    createVault: 'Create vault',
    skipVault:   'Skip',
    later:       'Later',
    createToken: 'Create token',
    open:        'Open Phantom',
    opening:     'Opening…',
    creating:    'Creating…',
  },

  keys: {
    enter: '{key} to continue',
    back:  '{key} to go back',
  },
}

export type WelcomeMessages = typeof welcome

export default welcome
