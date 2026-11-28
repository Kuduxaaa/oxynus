/**
 * The "Connect Claude Code" steps with this machine's real values: the
 * backend reports its interpreter, the absolute path of
 * `backend/mcp_server.py` and its own address, so the registration is
 * one command the user copies, with nothing to type by hand. Built in
 * memory; a plaintext token passed in is never stored. Step titles and
 * texts follow the interface language; commands are never translated.
 */

import type { McpLauncher } from '@/api/settingsTypes'
import { t } from '@/i18n'

export const SERVER_NAME = 'phantom'

const STEPS = 'connections.claudeCode.steps'

export const TOKEN_PLACEHOLDER = '<token>'

export interface Step {
  key:       string
  title:     string
  text:      string
  command?:  string
  optional?: boolean
}

export interface StepOptions {
  token?:       string | null
  permissions?: boolean
  enabled?:     boolean
  windows?:     boolean
}

export interface Registration {
  command: string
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
 * The one registration for where Claude Code runs. Claude Code launches
 * the command on its own side: with the backend in WSL, a Claude Code on
 * Windows needs the `wsl.exe` command (a Linux path cannot start from
 * Windows) and one inside WSL the plain command. Without WSL there is
 * only the plain command.
 */
export function registration(launcher: McpLauncher, token: string, permissions = false, windows = false): Registration {
  return launcher.wsl_distro && windows
    ? { command: registerCommandViaWsl(launcher, token, permissions) }
    : { command: registerCommand(launcher, token, permissions) }
}

/**
 * Whether the user must say where Claude Code runs: only when the
 * backend runs in WSL, where both sides are possible.
 */
export function needsSide(launcher: McpLauncher | null): boolean {
  return Boolean(launcher?.wsl_distro)
}

/**
 * Whether this browser runs on Windows, where a Claude Code started
 * from PowerShell or cmd launches the registered command.
 */
export function browserOnWindows(): boolean {
  return typeof navigator !== 'undefined' && /win/i.test(navigator.platform || navigator.userAgent)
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
  const register = registration(launcher, token, false, options.windows)
  const relay = registration(launcher, token, true, options.windows)

  return [
    {
      key:   'switch',
      title: t(`${STEPS}.switch.title`),
      text:  options.enabled === false ? t(`${STEPS}.switch.textOff`) : t(`${STEPS}.switch.textOn`),
    },
    {
      key:   'token',
      title: t(`${STEPS}.token.title`),
      text:  haveToken ? t(`${STEPS}.token.textDone`) : t(`${STEPS}.token.textNew`),
    },
    {
      key:     'remove',
      title:   t(`${STEPS}.remove.title`),
      text:    t(`${STEPS}.remove.text`),
      command: removeCommand(),
    },
    {
      key:     'register',
      title:   t(`${STEPS}.register.title`),
      text:    t(`${STEPS}.register.text`),
      command: register.command,
    },
    {
      key:     'verify',
      title:   t(`${STEPS}.verify.title`),
      text:    t(`${STEPS}.verify.text`),
      command: `claude mcp get ${SERVER_NAME}`,
    },
    {
      key:     'launch',
      title:   t(`${STEPS}.launch.title`),
      text:    t(`${STEPS}.launch.text`),
      command: launchCommand(),
    },
    {
      key:   'write',
      title: t(`${STEPS}.write.title`),
      text:  t(`${STEPS}.write.text`),
    },
    {
      key:      'relay',
      title:    t(`${STEPS}.relay.title`),
      text:     t(`${STEPS}.relay.text`),
      command:  relay.command,
      optional: true,
    },
    {
      key:   'rotate',
      title: t(`${STEPS}.rotate.title`),
      text:  t(`${STEPS}.rotate.text`),
    },
    {
      key:      'tools',
      title:    t(`${STEPS}.tools.title`),
      text:     t(`${STEPS}.tools.text`),
      command:  toolsOnlyCommand(launcher, token),
      optional: true,
    },
  ]
}
