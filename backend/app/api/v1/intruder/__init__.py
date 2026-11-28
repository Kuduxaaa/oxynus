"""
Intruder endpoints (`docs/guides/intruder.md`): attacks and their results.
"""

from typing import Tuple

from fastapi import APIRouter

from app.api.v1.intruder import attacks, results


routers: Tuple[APIRouter, ...] = (
    attacks.router,
    results.router,
)
