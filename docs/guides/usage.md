# Usage

**Settings › Diagnostics › Usage** shows what this installation holds
and did over the last 7, 30, 90 or 365 days, per vault and in total:

| Column | |
|---|---|
| Exchanges | captured requests and responses in the vault |
| Traffic | their recorded request and response sizes |
| Files | the size of the vault's files |
| Findings | findings in the vault |
| Scans | scans started in the period |
| Requests sent | requests Phantom sent to targets in the period, as the engagement gate counted them |
| Model tokens | tokens used by model providers in the period, with the estimated cost in the totals |

The totals add the body store, where captured bodies are kept once
whichever vault captured them, and model tokens of conversations outside
a vault. Right click a row to open its vault. The page reads counts and
sizes only, nothing about targets or content; `GET /system/usage?days=30`
returns the same figures. Agents cannot read it.

To limit consumption rather than watch it, use the vault's engagement
rules (daily request budgets and test windows), `SCAN_CONCURRENCY`, agent
quotas and model token budgets; **Stop all active work** in the command
palette halts everything at once.
