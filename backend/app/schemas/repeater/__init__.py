"""
Repeater schemas (`docs/guides/repeater.md`).
"""

from app.schemas.repeater.fields import TabSettings, TabSettingsUpdate
from app.schemas.repeater.sends import CancelResult, SendPage, SendRead, SendRequest, SendSummary, SendUpdate
from app.schemas.repeater.tabs import SendResult, TabCreate, TabRead, TabReorder, TabSummary, TabUpdate


__all__ = [
    'CancelResult',
    'SendPage',
    'SendRead',
    'SendRequest',
    'SendResult',
    'SendSummary',
    'SendUpdate',
    'TabCreate',
    'TabRead',
    'TabReorder',
    'TabSettings',
    'TabSettingsUpdate',
    'TabSummary',
    'TabUpdate',
]
