"""
Report Studio use cases (`docs/guides/reports.md`), shared by REST and MCP.

| Module | Concern |
|---|---|
| `access` | Repositories, ownership checks, the final-report lock, actor and events |
| `resolver` | The report resolved now: live findings, evidence, notes, labels |
| `builder` | Sections of a new report from a template and chosen findings |
| `report_service` | Templates, list, read, create, change, delete |
| `section_service` | Add, change, remove, reorder and refresh sections |
| `render_service` | Validation, previews and exports under the export policy |
| `review_service` | Comments, status lifecycle and snapshots |
| `views` | API representations |
| `facade` | The services of one unit of work |
"""

from app.services.reports.access import DELETED_EVENT, EVENT
from app.services.reports.facade import ReportServices
from app.services.reports.render_service import ReportExport


__all__ = ['DELETED_EVENT', 'EVENT', 'ReportExport', 'ReportServices']
