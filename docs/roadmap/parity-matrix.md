# 3. Feature parity matrix (maintain in the repository)

State of the working tree at the commits in the Verification log. `Yes` is backed by tests named there; `No` means not available in that interface. A generated, machine-checked version of this matrix is in progress.

| Capability | GUI | CLI | REST | MCP | Tests | Policy |
|---|---|---|---|---|---|---|
| Vault list / details | Yes | No | Yes | Yes | Yes | Required |
| Scope and policy review | Yes | No | Yes | Yes | Yes | Enforced on backend |
| Proxy lifecycle and settings | Yes | Standalone `ph proxy` | Yes | Yes | Yes | Loopback default |
| Capture inspection | Yes | No | Yes | Yes (not redacted yet) | Yes | Required |
| Intercept | Yes | No | Yes | Yes | Yes | Required |
| Manual request workspace (replay) | Yes | No | Yes | Yes | Yes | Scope-checked |
| Signature validation | Yes | Yes | Yes | Yes | Yes | Required |
| Scan job lifecycle | Yes | Standalone `ph scan` | Yes | Yes | Yes | Scope-checked |
| Asset inventory | No | No | No | No | No | Schema only |
| Findings and evidence | Yes | No | Yes | Yes | Yes | Required |
| Bounty program read sync | Planned | Planned | Planned | Planned | Planned | Required |
| Report drafting | Planned | Planned | Planned | Planned | Planned | Required |
| External report submission | Planned | Optional | Planned | Human handoff | Planned | Explicit approval |

Parity means coherent data, behavior and contracts for permitted operations, not identical unrestricted access from every interface.
