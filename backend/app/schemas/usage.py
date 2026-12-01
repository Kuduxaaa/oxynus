"""
Workspace usage (`docs/guides/usage.md`).
"""

from typing import List

from pydantic import BaseModel


class VaultUsage(BaseModel):
    """
    One vault: what it holds (flows, recorded traffic bytes, file bytes,
    findings) and what it did in the period (scans, requests sent to
    targets, model tokens and estimated cost).
    """

    vault_id:       int
    name:           str
    flows:          int
    traffic_bytes:  int
    file_bytes:     int
    findings:       int
    scans:          int
    requests_sent:  int
    model_tokens:   int
    estimated_cost: float


class UsageRead(BaseModel):
    """
    Usage over the last `days` days, per vault and in total.
    `body_store_bytes` is the shared body store (bodies are kept once
    whichever vault captured them); `unassigned_tokens` are model tokens
    of conversations outside a vault.
    """

    days:              int
    vaults:            List[VaultUsage]
    body_store_bytes:  int
    flows:             int
    file_bytes:        int
    requests_sent:     int
    model_tokens:      int
    estimated_cost:    float
    unassigned_tokens: int
