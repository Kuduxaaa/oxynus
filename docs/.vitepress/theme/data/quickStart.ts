/**
 * One line of the quick start console. `cmd` starts a command and shows a
 * prompt, `cont` continues the previous command; both are copied. `note`
 * lines are comments shown for context only.
 */
export interface ConsoleLine {
  kind : 'cmd' | 'cont' | 'note'
  text : string
}

/**
 * One tab of the quick start console.
 */
export interface ConsoleTab {
  label : string
  note  : string
  lines : ConsoleLine[]
}

/**
 * Commands as documented in the repository README.
 */
export const quickStart: ConsoleTab[] = [
  {
    label : 'Docker',
    note  : 'Interface on 127.0.0.1:3000, proxy on 127.0.0.1:8080',
    lines : [
      { kind: 'note', text: '# postgres, backend and nginx frontend, loopback only' },
      { kind: 'cmd',  text: 'docker compose up --build' },
    ],
  },
  {
    label : 'Local',
    note  : 'API on :8000, interface on :5173, migrations applied first',
    lines : [
      { kind: 'cmd',  text: 'pip install -r backend/requirements.txt' },
      { kind: 'cmd',  text: 'python run.py' },
      { kind: 'note', text: '# ports, --no-frontend, --no-backend, --no-reload' },
      { kind: 'cmd',  text: 'python run.py --help' },
    ],
  },
  {
    label : 'MCP',
    note  : 'Token-scoped agents use the same services as the interface',
    lines : [
      { kind: 'note', text: '# create a token in Settings → Connections' },
      { kind: 'cmd',  text: 'claude mcp add --transport http phantom http://127.0.0.1:8000/mcp \\' },
      { kind: 'cont', text: '  --header "Authorization: Bearer phm_pat_…"' },
      { kind: 'note', text: '# Docker: http://127.0.0.1:3000/api/v1/mcp' },
    ],
  },
]
