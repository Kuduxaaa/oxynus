"""
Version 1 of the REST API.
"""

from fastapi import APIRouter

from app.api.v1 import findings, proxy, realtime, scans, signatures, system, vaults


api_router = APIRouter()

for module in (system, vaults, findings, scans, signatures, proxy, realtime):
    api_router.include_router(module.router)
