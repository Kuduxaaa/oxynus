/**
 * English: the "Connect Claude Code" card and its numbered steps. The
 * commands themselves are built in `utils/connections/claudeCode.ts`
 * and never translated.
 */

const claudeCode = {
  title:       'Connect Claude Code',
  intro:       'Messages you write on the Agent page arrive in a running Claude Code session; Claude replies into the same conversation and has every Phantom tool. Channels are a Claude Code research preview: a claude.ai login or Console API key, Claude Code up to date, and on Team or Enterprise an admin who enabled channels.',
  createToken: 'Create a token',
  rotated:     'The token was rotated: run steps 3 and 4 again, then restart Claude Code with the channel.',
  container:   "The backend runs in a container, so the paths below are the container's. Run the channel from a checkout on this machine with its own Python, or use the tools-only command.",
  sideTitle:   'Where do you run Claude Code?',
  sideText:    'Phantom runs in WSL ({distro}). Claude Code starts the registered command on its own side, so the commands below are for the side you pick.',
  sideLabel:   'Where Claude Code runs',
  sideWindows: 'Windows (PowerShell, cmd)',
  sideWsl:     'WSL (Linux shell)',
  optional:    'optional',
  copyAria:    'Copy: {title}',
  foot:        'Never paste the token into chats or issues; rotate it here if it was exposed. Troubleshooting: docs/agents/claude-code.md.',

  steps: {
    switch: {
      title:   'Turn MCP on',
      textOff: 'MCP is off: agents get 503 mcp_disabled. Turn it on with the switch above.',
      textOn:  'MCP is on. The switch above turns every agent connection off at once.',
    },

    token: {
      title:    'Create a token',
      textDone: 'Done: the command below already holds the token you just created.',
      textNew:  'Add connection → Bridge → Claude Code: Research assistant to reply and work tasks, Full access only if Claude may replay and scan. The commands then show the token filled in.',
    },

    remove: {
      title: 'Remove an earlier registration',
      text:  'Claude Code refuses a second phantom entry ("already exists"). On a first setup this only says that none was found; that is fine.',
    },

    register: {
      title: 'Register Phantom in Claude Code',
      text:  'Run once in the terminal you start Claude Code from. The token is stored in Claude Code’s user configuration (~/.claude.json); never paste it into chats or issues.',
    },

    verify: {
      title: 'Check the registration',
      text:  'Status should read Connected and Command should be the one above. "Connection closed" means the command cannot start on this side: check where Claude Code runs (the choice above).',
    },

    launch: {
      title: 'Start Claude Code with the channel',
      text:  'Choose "I am using this for local development" in the warning: channels are a research preview and Phantom’s is not on Anthropic’s allowlist yet.',
    },

    write: {
      title: 'Write from Phantom',
      text:  'Open the Agent page or panel, pick this connection and write. The message arrives in the session as a channel event; Claude answers with phantom_reply in the same conversation and has every Phantom tool.',
    },

    relay: {
      title: 'Approve tool prompts from Phantom',
      text:  'Optional. Claude Code’s local tool prompts (Bash, Write, ...) also appear as approval cards in the conversation. Whoever can use this Phantom can then approve commands on this machine. Run step 3, then this instead of step 4:',
    },

    rotate: {
      title: 'After rotating or revoking the token',
      text:  'Run steps 3 and 4 again with the new token, then restart Claude Code with the channel.',
    },

    tools: {
      title: 'Tools only, without the channel',
      text:  'For clients or sessions without channels: the same tools over HTTP, no live messages. Run step 3 first.',
    },
  },
}

export default claudeCode
