"""
Repeater endpoints (`docs/guides/repeater.md`): tabs and their sends.
"""

from typing import Tuple

from fastapi import APIRouter

from app.api.v1.repeater import sends, tabs


routers: Tuple[APIRouter, ...] = (
    tabs.router,
    sends.router,
)
