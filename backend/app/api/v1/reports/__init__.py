"""
Report Studio endpoints (`docs/guides/reports.md`).

`/reports/templates` is registered before `/reports/{report_id}`, and
`/sections/order` before `/sections/{section_id}`.
"""

from typing import Tuple

from fastapi import APIRouter

from app.api.v1.reports import render, reports, review, sections


routers: Tuple[APIRouter, ...] = (
    reports.router,
    sections.router,
    review.router,
    render.router,
)
