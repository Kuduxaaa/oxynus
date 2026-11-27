"""
Version 1 of the REST API.
"""

from fastapi import APIRouter

from app.api.v1 import annotations, findings, payloads, proxy, realtime, scans, settings, signatures, system, vaults


api_router = APIRouter()

for module in (system, vaults, findings, scans, signatures, proxy, settings, realtime):
    api_router.include_router(module.router)

for router in payloads.routers:
    api_router.include_router(router)

for router in annotations.routers:
    api_router.include_router(router)
