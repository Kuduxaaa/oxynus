"""
Render a payload collection as TXT, JSON or CSV.

Exports are written piece by piece: a head, one chunk per page of items,
and a tail, so a large collection is streamed rather than built in memory.
TXT joins the values with the chosen separator and is only lossless when
no value contains that separator; JSON and CSV always round-trip and are
accepted by the importer.
"""

import csv
import io
import json

from typing import Any, Dict, List, Literal


ExportFormat = Literal['txt', 'json', 'csv']

MEDIA_TYPES: Dict[str, str] = {
    'txt':  'text/plain; charset=utf-8',
    'json': 'application/json',
    'csv':  'text/csv; charset=utf-8',
}

CSV_COLUMNS = ('value', 'source', 'source_ref', 'actor', 'created_at')

EXPORT_SCHEMA = 'phantom.payload-collection'

EXPORT_VERSION = 1


class Renderer:
    """
    Writes one export format.

    Subclasses render the head, each chunk of items and the tail. Items
    are JSON records as `PayloadItemRead.model_dump(mode='json')` produces.
    """

    def head(self, collection: Dict[str, Any]) -> str:
        """
        Text before the first item.
        """

        return ''

    def chunk(self, items: List[Dict[str, Any]], first: bool) -> str:
        """
        Text of one page of items.

        Args:
            items: Item records in order.
            first: This is the first page.
        """

        raise NotImplementedError

    def tail(self) -> str:
        """
        Text after the last item.
        """

        return ''


class TextRenderer(Renderer):
    """
    Values joined by a separator.
    """

    def __init__(self, separator: str):
        self.separator = separator

    def chunk(self, items: List[Dict[str, Any]], first: bool) -> str:
        """
        Values of one page, preceded by a separator after the first page.
        """

        text = self.separator.join(item['value'] for item in items)

        return text if first else self.separator + text


class JsonRenderer(Renderer):
    """
    A JSON document with the collection's metadata and items.
    """

    def head(self, collection: Dict[str, Any]) -> str:
        """
        The opening of the document, up to the items array.
        """

        meta = {
            'schema':  EXPORT_SCHEMA,
            'version': EXPORT_VERSION,
            'collection': {
                key: collection.get(key)
                for key in ('uid', 'name', 'description', 'category', 'tags', 'item_count', 'created_at', 'updated_at')
            },
        }

        return json.dumps(meta, ensure_ascii=False)[:-1] + ',"items":['

    def chunk(self, items: List[Dict[str, Any]], first: bool) -> str:
        """
        Item objects of one page.
        """

        text = ','.join(json.dumps(self.record(item), ensure_ascii=False) for item in items)

        return text if first else ',' + text

    def tail(self) -> str:
        """
        Close the items array and the document.
        """

        return ']}'

    @staticmethod
    def record(item: Dict[str, Any]) -> Dict[str, Any]:
        """
        The exported form of one item.
        """

        return {
            'value':      item['value'],
            'source':     item['source'],
            'actor':      item['actor'],
            'created_at': item['created_at'],
        }


class CsvRenderer(Renderer):
    """
    One row per item, with a header row.
    """

    def head(self, collection: Dict[str, Any]) -> str:
        """
        The header row.
        """

        return self.rows([CSV_COLUMNS])

    def chunk(self, items: List[Dict[str, Any]], first: bool) -> str:
        """
        Rows of one page.
        """

        return self.rows([
            (item['value'], item['source']['kind'], item['source'].get('ref') or '', item['actor'], item['created_at'] or '')
            for item in items
        ])

    @staticmethod
    def rows(rows: List[Any]) -> str:
        """
        Encode rows as CSV text.
        """

        buffer = io.StringIO()
        csv.writer(buffer, lineterminator='\r\n').writerows(rows)

        return buffer.getvalue()


def renderer(format: ExportFormat, separator: str = '\n') -> Renderer:
    """
    The renderer of one format.

    Args:
        format: `txt`, `json` or `csv`.
        separator: Value separator for TXT.

    Returns:
        Renderer instance.
    """

    if format == 'json':
        return JsonRenderer()

    if format == 'csv':
        return CsvRenderer()

    return TextRenderer(separator)
