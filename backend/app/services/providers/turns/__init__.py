"""
Running a provider turn.

| Module | Concern |
|---|---|
| `framing` | The system framing, bounded history, references, the provider principal |
| `tools` | The registry as functions; calls through the MCP wrapper |
| `bridge_ops` | The turn's Bridge steps (task, stream, messages, approvals) |
| `rounds` | Streaming one model round, the one transient retry |
| `calls` | One function call: approval gating, execution, results |
| `turn` | The turn: checks, rounds, usage, failures |
"""
