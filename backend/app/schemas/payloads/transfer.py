"""
Payload import and export schemas.
"""

from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator

from app.core.payloads.limits import MAX_IMPORT_BYTES, MAX_PREVIEW_ITEMS, MAX_SOURCE_REF_LENGTH
from app.core.payloads.parsing import ImportFormat
from app.core.payloads.separators import MAX_DELIMITER_LENGTH, SeparatorName
from app.schemas.payloads.collection import CollectionRead
from app.schemas.payloads.fields import RawSchema


BASE64_LIMIT = (MAX_IMPORT_BYTES + 2) // 3 * 4 + 4

ImportOrigin = Literal['file', 'clipboard', 'manual']


class ImportRequest(RawSchema):
    """
    Content to import, and how to read it.

    Send text as `content` (pasted or typed), or a file's bytes as
    `content_base64` so the encoding can be detected. `separator` splits
    TXT content (default newline) and delimits CSV fields (default comma);
    `custom` uses `delimiter`, which accepts escape sequences such as
    `\\r\\n`, `\\t`, `\\0`, `\\xHH` and `\\uHHHH`. Values are kept exactly as
    read unless `trim`, `drop_empty` or `dedupe` is set; `dedupe` also
    skips values the collection already holds.
    """

    content:        Optional[str] = Field(default=None, max_length=MAX_IMPORT_BYTES)
    content_base64: Optional[str] = Field(default=None, max_length=BASE64_LIMIT)
    format:         ImportFormat = 'txt'
    separator:      Optional[SeparatorName] = None
    delimiter:      Optional[str] = Field(default=None, max_length=MAX_DELIMITER_LENGTH)
    encoding:       str = Field(default='auto', min_length=1, max_length=32)
    csv_column:     Union[int, str, None] = None
    csv_header:     bool = False
    trim:           bool = False
    drop_empty:     bool = False
    dedupe:         bool = False
    origin:         ImportOrigin = 'file'
    filename:       Optional[str] = Field(default=None, max_length=MAX_SOURCE_REF_LENGTH)

    @model_validator(mode='after')
    def one_content(self) -> 'ImportRequest':
        """
        Exactly one of `content` and `content_base64` is given.
        """

        if (self.content is None) == (self.content_base64 is None):
            raise ValueError('Send either "content" or "content_base64"')

        return self


class ImportPreviewRequest(ImportRequest):
    """
    An import to parse without saving.

    With `collection_id`, the preview also counts values the collection
    already holds and checks that the result fits its item limit.
    """

    collection_id: Optional[int] = Field(default=None, ge=1)
    preview_items: int = Field(default=50, ge=1, le=MAX_PREVIEW_ITEMS)


class ImportTarget(ImportRequest):
    """
    An import into a collection: appended, or replacing its items.
    """

    mode: Literal['append', 'replace'] = 'append'


class ImportPreview(BaseModel):
    """
    What an import would store.

    `parsed` counts values before the options, `count` after them;
    `empties` and `duplicates` are counted whether or not the options
    remove them. `too_long` values exceed the item length limit and make
    the import fail; `fits` is false when the result would exceed the
    collection's item limit.
    """

    format:              ImportFormat
    encoding:            str
    bytes:               int
    parsed:              int
    count:               int
    empties:             int
    duplicates:          int
    existing_duplicates: int
    trimmed:             int
    too_long:            int
    first_too_long:      Optional[int] = None
    items:               List[str]
    truncated:           bool
    fits:                bool
    item_limit:          int


class ImportResult(BaseModel):
    """
    Outcome of an import.
    """

    imported:           int
    skipped_empty:      int
    skipped_duplicates: int
    replaced:           int
    encoding:           str
    collection:         CollectionRead
