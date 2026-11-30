"""
Bug bounty provider integrations (`docs/guides/programs.md`).

A provider adapter reads what a researcher's own account may read
through the platform's official API: the account, its programs, their
details and structured scopes. Adapters never write to a platform and
never submit reports. Everything they return is normalised into the
types of `app.core.bounty.types`, keeping the provider's identifiers,
links and raw fields.
"""
