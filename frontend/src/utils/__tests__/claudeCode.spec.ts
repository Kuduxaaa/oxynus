import { describe, expect, it } from 'vitest'
import type { McpLauncher } from '@/api/settingsTypes'
import {
  claudeCodeSteps, launchCommand, quote, registerCommand, needsSide, registerCommandViaWsl, registration, removeCommand, toolsOnlyCommand, TOKEN_PLACEHOLDER,
} from '../connections/claudeCode'

const LINUX: McpLauncher = {
  python:    '/home/me/venv/bin/python3',
  script:    '/home/me/phantom framework/backend/mcp_server.py',
  base_url:  'http://127.0.0.1:8000',
  platform:  'linux',
  container: false,
}

const WINDOWS: McpLauncher = {
  python:    String.raw`C:\Users\Me\AppData\Local\Programs\Python\Python312\python.exe`,
  script:    String.raw`C:\Users\Me\Projects\phantom framework\backend\mcp_server.py`,
  base_url:  'http://127.0.0.1:8000',
  platform:  'win32',
  container: false,
}

const TOKEN = 'phm_pat_abcdefghijkl_secret'

describe('Claude Code channel commands', () => {
  it('registers the channel with everything embedded, quoted for the shell', () => {
    expect(registerCommand(LINUX, TOKEN)).toBe(
      'claude mcp add phantom --scope user --transport stdio --env PHANTOM_URL=http://127.0.0.1:8000 '
      + `--env PHANTOM_MCP_TOKEN=${TOKEN} -- /home/me/venv/bin/python3 '/home/me/phantom framework/backend/mcp_server.py' --channel`,
    )
    expect(registerCommand(WINDOWS, TOKEN)).toContain(
      String.raw`-- C:\Users\Me\AppData\Local\Programs\Python\Python312\python.exe "C:\Users\Me\Projects\phantom framework\backend\mcp_server.py" --channel`,
    )
    expect(registerCommand(LINUX, TOKEN, true)).toContain('--env PHANTOM_CHANNEL_PERMISSIONS=1 --')
    expect(registerCommand(LINUX, TOKEN)).not.toContain('PHANTOM_CHANNEL_PERMISSIONS')
  })

  it('names the server before the variadic --env options', () => {
    for (const command of [registerCommand(LINUX, TOKEN), registerCommandViaWsl({ ...LINUX, wsl_distro: 'Ubuntu' }, TOKEN)]) {
      expect(command.startsWith('claude mcp add phantom ')).toBe(true)
      expect(command.slice(command.indexOf('--env'), command.indexOf(' -- '))).not.toMatch(/ phantom\b/)
    }
  })

  it('shows only the command for the chosen side when the backend is in WSL', () => {
    const wsl = { ...LINUX, wsl_distro: 'Ubuntu' }
    const key = (steps: ReturnType<typeof claudeCodeSteps>, name: string) => steps.find((step) => step.key === name)!.command

    expect(key(claudeCodeSteps(wsl, { token: TOKEN, windows: true }), 'register')).toBe(registerCommandViaWsl(wsl, TOKEN))
    expect(key(claudeCodeSteps(wsl, { token: TOKEN, windows: true }), 'relay')).toBe(registerCommandViaWsl(wsl, TOKEN, true))
    expect(key(claudeCodeSteps(wsl, { token: TOKEN, windows: false }), 'register')).toBe(registerCommand(wsl, TOKEN))
    expect(registration(LINUX, TOKEN, false, true)).toEqual({ command: registerCommand(LINUX, TOKEN) })
    expect(needsSide(wsl)).toBe(true)
    expect(needsSide(LINUX)).toBe(false)
    expect(needsSide(null)).toBe(false)
  })

  it('offers the wsl.exe variant when the backend runs in WSL', () => {
    const wsl = { ...LINUX, wsl_distro: 'Ubuntu-24.04' }

    expect(registerCommandViaWsl(wsl, TOKEN)).toBe(
      'claude mcp add phantom --scope user --transport stdio --env PHANTOM_URL=http://127.0.0.1:8000 '
      + `--env PHANTOM_MCP_TOKEN=${TOKEN} --env WSLENV=PHANTOM_URL:PHANTOM_MCP_TOKEN -- wsl.exe -d Ubuntu-24.04 -e `
      + '/home/me/venv/bin/python3 "/home/me/phantom framework/backend/mcp_server.py" --channel',
    )
    expect(registerCommandViaWsl(wsl, TOKEN, true)).toContain('WSLENV=PHANTOM_URL:PHANTOM_MCP_TOKEN:PHANTOM_CHANNEL_PERMISSIONS')
    expect(registerCommandViaWsl({ ...LINUX, wsl_distro: 'default' }, TOKEN)).toContain('-- wsl.exe -e ')
  })

  it('quotes only what needs it', () => {
    expect(quote('/usr/bin/python3', 'linux')).toBe('/usr/bin/python3')
    expect(quote("it's here", 'linux')).toBe(String.raw`'it'\''s here'`)
    expect(quote('a b', 'win32')).toBe('"a b"')
  })

  it('launches, removes and falls back to tools only', () => {
    expect(launchCommand()).toBe('claude --dangerously-load-development-channels server:phantom')
    expect(removeCommand()).toBe('claude mcp remove phantom --scope user')
    expect(toolsOnlyCommand(LINUX, TOKEN)).toBe(`claude mcp add --transport http phantom http://127.0.0.1:8000/mcp --header "Authorization: Bearer ${TOKEN}"`)
  })

  it('numbers the steps and fills in the token when there is one', () => {
    const steps = claudeCodeSteps(LINUX, { token: TOKEN, enabled: true })

    expect(steps.map((step) => step.key)).toEqual(['switch', 'token', 'remove', 'register', 'verify', 'launch', 'write', 'relay', 'rotate', 'tools'])
    expect(steps[2].command).toBe(removeCommand())
    expect(steps[3].command).toContain(TOKEN)
    expect(steps[4].command).toBe('claude mcp get phantom')
    expect(steps[5].command).toBe(launchCommand())
    expect(steps.filter((step) => step.optional).map((step) => step.key)).toEqual(['relay', 'tools'])

    const empty = claudeCodeSteps(LINUX, { enabled: false })

    expect(empty[0].text).toContain('mcp_disabled')
    expect(empty[3].command).toContain(TOKEN_PLACEHOLDER)
  })
})
