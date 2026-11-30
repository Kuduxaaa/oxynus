"""
Finding import requests and results (`docs/guides/findings.md`, "Import
and export").
"""

from typing import Annotated, List, Literal, Optional

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import Schema


MAX_IMPORT_BYTES = 5_000_000

MAX_IMPORT_ROWS = 5_000

ImportFormat = Literal['json', 'csv', 'sarif']

ExportFormat = Literal['json', 'csv', 'sarif']


class FindingImport(Schema):
    """
    A JSON, CSV or SARIF text to import. Rows name their target by
    identifier, or by the host of their URL, else `target_id` is used.
    `dry_run` (default true) previews without saving.
    """

    format:    ImportFormat
    content:   Annotated[str, StringConstraints(min_length=1, max_length=MAX_IMPORT_BYTES)]
    target_id: Optional[int] = None
    dry_run:   bool = True


class ImportRowError(BaseModel):
    row:    int
    reason: str


class ImportPreview(BaseModel):
    row:       int
    title:     str
    severity:  str
    target:    str
    existing:  bool = False


class FindingImportResult(BaseModel):
    """
    Outcome of an import or its dry run.

    Attributes:
        rows: Rows read.
        valid: Rows that describe a finding on a known target.
        created: Findings created (0 in a dry run).
        existing: Valid rows matching a finding already in the vault
            (same duplicate key); never created again.
        errors: Skipped rows with the reason (first 100).
        error_count: Every skipped row.
        preview: The first 50 valid rows.
    """

    rows:        int
    valid:       int
    created:     int
    existing:    int
    errors:      List[ImportRowError] = Field(default_factory=list)
    error_count: int = 0
    preview:     List[ImportPreview] = Field(default_factory=list)
    dry_run:     bool
