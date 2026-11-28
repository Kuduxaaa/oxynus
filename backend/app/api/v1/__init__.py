"""
Version 1 of the REST API.
"""

from fastapi import APIRouter

from app.api.v1 import annotations, assets, bridge, capture, comparisons, connections, files, findings, flow_delete, har, intruder, notes, payloads, proxy, realtime, repeater, reports, scans, settings, signatures, skills, system, vaults, websocket


api_router = APIRouter()

for module in (system, vaults, findings, scans, signatures, har, capture, flow_delete, websocket, proxy, comparisons, settings, realtime):
    api_router.include_router(module.router)

for router in payloads.routers:
    api_router.include_router(router)

for router in annotations.routers:
    api_router.include_router(router)

for router in intruder.routers:
    api_router.include_router(router)

for router in repeater.routers:
    api_router.include_router(router)

for router in notes.routers:
    api_router.include_router(router)

for router in files.routers:
    api_router.include_router(router)

for router in reports.routers:
    api_router.include_router(router)

for router in assets.routers:
    api_router.include_router(router)

for router in connections.routers:
    api_router.include_router(router)

for router in bridge.routers:
    api_router.include_router(router)

for router in skills.routers:
    api_router.include_router(router)
