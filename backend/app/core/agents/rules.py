"""
The rules no grant can override (`docs/agents/permissions.md`).

They are enforced in the services through `in_agent_call`, whatever the
token's grants; this list is what the interface shows next to the grant
matrix.
"""

HARD_RULES = (
    'Change settings, the redaction and export policies or the Intruder agent policy',
    "Change a vault's scope (reading it is allowed)",
    'Delete or clear captured HTTP history, or prune it for real',
    'Finalise, reopen or export a report',
    'Create, change, rotate or revoke tokens, grants or connections',
    'Submit anything to an external program or platform',
)
