/**
 * The "Connect Claude Code" steps with this machine's real values: the
 * backend reports its interpreter, the absolute path of
 * `backend/mcp_server.py` and its own address, so the registration is
 * one command the user copies, with nothing to type by hand. Built in
 * memory; a plaintext token passed in is never stored.
 */

import type { McpLauncher } from '@/api/settingsTypes'

export const SERVER_NAME = 'phantom'

export const TOKEN_PLACEHOLDER = '<token>'

export interface Alternate {
  label:   string
  command: string
}

export interface Step {
  key:        string
  title:      string
  text:       string
  command?:   string
  alternate?: Alternate
  optional?:  boolean
}

export interface StepOptions {
  token?:       string | null
  permissions?: boolean
  enabled?:     boolean
}

/**
 * Quote one argument for the user's shell: double quotes on Windows
 * (PowerShell and cmd), single quotes elsewhere; bare when safe.
 */
export function quote(argument: string, platform: string): string {
  if (/^[\w@%+=:,./\\-]+$/.test(argument)) {
    return argument
  }

  if (platform === 'win32') {
    return `"${argument.replace(/"/g, '\\"')}"`
  }

  return `'${argument.replace(/'/g, `'\\''`)}'`
}

/**
 * The command that registers the channel in Claude Code (user scope):
 * the stdio server with `--channel`, its base URL and token embedded.
 * The server name comes right after `add`: `--env` takes several
 * values, so a name placed after it would be read as one more variable.
 */
export function registerCommand(launcher: McpLauncher, token: string, permissions = false): string {
  const env = [`PHANTOM_URL=${launcher.base_url}`, `PHANTOM_MCP_TOKEN=${token}`]

  if (permissions) {
    env.push('PHANTOM_CHANNEL_PERMISSIONS=1')
  }

  const flags = env.map((pair) => `--env ${quote(pair, launcher.platform)}`).join(' ')
  const program = [launcher.python, launcher.script].map((part) => quote(part, launcher.platform)).join(' ')

  return `claude mcp add ${SERVER_NAME} --scope user --transport stdio ${flags} -- ${program} --channel`
}

/**
 * The same registration for a Claude Code on Windows when the backend
 * runs in WSL: `wsl.exe` starts the script in its distribution and
 * `WSLENV` carries the variables across.
 */
export function registerCommandViaWsl(launcher: McpLauncher, token: string, permissions = false): string {
  const names = ['PHANTOM_URL', 'PHANTOM_MCP_TOKEN', ...(permissions ? ['PHANTOM_CHANNEL_PERMISSIONS'] : [])]
  const env = [`PHANTOM_URL=${launcher.base_url}`, `PHANTOM_MCP_TOKEN=${token}`, ...(permissions ? ['PHANTOM_CHANNEL_PERMISSIONS=1'] : []), `WSLENV=${names.join(':')}`]
  const flags = env.map((pair) => `--env ${quote(pair, 'win32')}`).join(' ')
  const distro = launcher.wsl_distro && launcher.wsl_distro !== 'default' ? `-d ${quote(launcher.wsl_distro, 'win32')} ` : ''
  const program = [launcher.python, launcher.script].map((part) => quote(part, 'win32')).join(' ')

  return `claude mcp add ${SERVER_NAME} --scope user --transport stdio ${flags} -- wsl.exe ${distro}-e ${program} --channel`
}

/**
 * The Windows variant of a registration, when the backend runs in WSL.
 */
function viaWsl(launcher: McpLauncher, token: string, permissions = false): Alternate | undefined {
  return launcher.wsl_distro
    ? { label: 'Claude Code on Windows (Phantom runs in WSL):', command: registerCommandViaWsl(launcher, token, permissions) }
    : undefined
}

/**
 * Start Claude Code with the channel opted in for the session.
 */
export function launchCommand(): string {
  return `claude --dangerously-load-development-channels server:${SERVER_NAME}`
}

/**
 * Remove the registration (before registering a rotated token).
 */
export function removeCommand(): string {
  return `claude mcp remove ${SERVER_NAME} --scope user`
}

/**
 * Tools only, over HTTP, for clients and sessions without channels.
 */
export function toolsOnlyCommand(launcher: McpLauncher, token: string): string {
  return `claude mcp add --transport http ${SERVER_NAME} ${launcher.base_url}/mcp --header "Authorization: Bearer ${token}"`
}

/**
 * The numbered steps, in order.
 */
export function claudeCodeSteps(launcher: McpLauncher, options: StepOptions = {}): Step[] {
  const token = options.token || TOKEN_PLACEHOLDER
  const haveToken = Boolean(options.token)

  return [
    {
      key:   'switch',
      title: 'Turn MCP on',
      text:  options.enabled === false
        ? 'MCP is off: agents get 503 mcp_disabled. Turn it on with the switch above.'
        : 'MCP is on. The switch above turns every agent connection off at once.',
    },
    {
      key:   'token',
      title: 'Create a token',
      text:  haveToken
        ? 'Done: the command below already holds the token you just created.'
        : 'Create a token under Tokens: Read only to explore, Research assistant to reply and work tasks, plus testing.execute only if Claude may replay and scan. The commands then show it filled in.',
    },
    {
      key:     'register',
      title:   'Register Phantom in Claude Code',
      text:    'Run once in a terminal. The token is stored in Claude Code\'s user configuration (~/.claude.json); never paste it into chats or issues.',
      command: registerCommand(launcher, token),
      alternate: viaWsl(launcher, token),
    },
    {
      key:     'launch',
      title:   'Start Claude Code with the channel',
      text:    'Choose "I am using this for local development" in the warning: channels are a research preview and Phantom\'s is not on Anthropic\'s allowlist yet.',
      command: launchCommand(),
    },
    {
      key:   'write',
      title: 'Write from Phantom',
      text:  'Open the Agent page, start a conversation with the claude-code agent and write. The message arrives in the session as a channel event.',
    },
    {
      key:   'reply',
      title: 'Claude replies in Phantom',
      text:  'Claude answers with phantom_reply; the reply appears in the same conversation. All Phantom tools are available in the session too.',
    },
    {
      key:      'relay',
      title:    'Approve tool prompts from Phantom',
      text:     'Optional. Claude Code\'s local tool prompts (Bash, Write, ...) also appear as approval cards in the conversation. Whoever can use this Phantom can then approve commands on this machine. Remove the registration first, then run:',
      command:   registerCommand(launcher, token, true),
      alternate: viaWsl(launcher, token, true),
      optional:  true,
    },
    {
      key:     'verify',
      title:   'Check the connection',
      text:    'phantom should be listed as connected; External agents here shows claude-code online.',
      command: 'claude mcp list',
    },
    {
      key:     'rotate',
      title:   'After rotating or revoking the token',
      text:    'Remove the registration, then run the registration command again with the new token.',
      command: removeCommand(),
    },
    {
      key:      'tools',
      title:    'Tools only, without the channel',
      text:     'For clients or sessions without channels: the same tools over HTTP, no live messages.',
      command:  toolsOnlyCommand(launcher, token),
      optional: true,
    },
  ]
}
