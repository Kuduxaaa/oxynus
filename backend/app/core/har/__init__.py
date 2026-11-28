"""
HAR 1.2 import and export, as pure functions.

Building turns prepared exchanges into HAR entries and frames them into a
document that can be streamed; parsing checks a HAR file and turns each
valid entry into the values of a stored flow. Nothing here reads or
writes the database. `docs/guides/proxy/har.md` describes the mapping and its limits.
"""

from app.core.har.body import EntryError, HarBody
from app.core.har.document import entry_text, har_document, head, tail
from app.core.har.document_parse import HarDocument, check_size, load_document
from app.core.har.entry import HarExchange, build_entry, timestamp
from app.core.har.entry_parse import ImportedEntry, StoredBody, parse_entry
from app.core.har.websocket_parse import ImportedFrame, WsImportLimits


__all__ = [
    'EntryError',
    'HarBody',
    'HarDocument',
    'HarExchange',
    'ImportedEntry',
    'ImportedFrame',
    'StoredBody',
    'WsImportLimits',
    'build_entry',
    'check_size',
    'entry_text',
    'har_document',
    'head',
    'load_document',
    'parse_entry',
    'tail',
    'timestamp',
]
