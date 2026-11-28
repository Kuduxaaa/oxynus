"""
Intruder use cases (`docs/guides/intruder.md`), shared by REST and MCP.

| Module | Concern |
|---|---|
| `attack_service` | Drafts: create, read, change, delete, positions, estimate |
| `control` | Start, pause, resume, cancel with quota and policy checks |
| `result_service` | Result pages, single results, save to history |
| `result_export` | CSV and JSON lines exports under the export policy |
| `compiler` | Configurations compiled against the reachable collections |
| `flow_template` | Templates built from requests in history |
| `policy` | The user-only `intruder.agents` setting |
| `views` | API representations |
"""

from app.services.intruder.attack_service import EVENT, AttackService
from app.services.intruder.control import AttackControl
from app.services.intruder.facade import IntruderServices
from app.services.intruder.policy import AGENTS_SETTING, IntruderPolicyService
from app.services.intruder.result_export import AttackResultExport, ResultExport
from app.services.intruder.result_service import AttackResultService


__all__ = [
    'AGENTS_SETTING',
    'EVENT',
    'AttackControl',
    'AttackResultExport',
    'AttackResultService',
    'AttackService',
    'IntruderPolicyService',
    'IntruderServices',
    'ResultExport',
]
