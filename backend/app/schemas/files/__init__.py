"""
Vault file schemas (`docs/files/index.md`).
"""

from app.schemas.files.file import (
    FileCreate,
    FileDuplicate,
    FilePage,
    FilePreview,
    FileRead,
    FileTextRead,
    FileTextWrite,
    FileUpdate,
)
from app.schemas.files.storage import FileBrief, FileRevisionRead, FileVerify, StorageLimits, StorageStats


__all__ = [
    'FileBrief',
    'FileCreate',
    'FileDuplicate',
    'FilePage',
    'FilePreview',
    'FileRead',
    'FileRevisionRead',
    'FileTextRead',
    'FileTextWrite',
    'FileUpdate',
    'FileVerify',
    'StorageLimits',
    'StorageStats',
]
