"""
Intruder executor (`docs/guides/intruder.md`).

| Module | Concern |
|---|---|
| `runtime` | Running attacks, lifecycle decisions, restart recovery |
| `run` | One run: issuer, workers, stop semantics, outcome |
| `setup` | A run's inputs read before the first request |
| `prepare` | Rendering and checking one request |
| `checks` | Scope, Host header and agent guard of every destination |
| `payloads` | Payload values, collections read page by page |
| `sender` | Pooled clients, upstream TLS policy, retries, bounded bodies |
| `rows` | Result rows and matchers |
| `writer` | Batched result writes and throttled events |
| `rate` | Token buckets and the achieved rate |
| `outcome` | Recording how a run ended |
"""

from app.runtime.intruder.runtime import RESTART_REASON, IntruderRuntime


__all__ = [
    'RESTART_REASON',
    'IntruderRuntime',
]
