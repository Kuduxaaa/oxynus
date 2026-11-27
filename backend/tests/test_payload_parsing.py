"""
Unit tests of the payload core: separators and escapes, encoding
detection, TXT/CSV/JSON parsing, explicit transformations, cursors,
export rendering and the agent view of items.
"""

import codecs
import json

import pytest

from app.core.exceptions import InvalidValueError
from app.core.payloads import (
    CsvOptions,
    Cursor,
    TransformOptions,
    check_size,
    decode,
    parse,
    redact_item,
    renderer,
    resolve,
    split,
    transform,
    unescape,
)
from app.core.payloads.limits import MAX_IMPORT_BYTES, MAX_ITEM_LENGTH
from app.core.payloads.parsing import overlong


@pytest.mark.parametrize('typed, expected', [
    ('\\r\\n',     '\r\n'),
    ('\\t',        '\t'),
    ('\\0',        '\0'),
    ('\\\\',       '\\'),
    ('\\x1e',      '\x1e'),
    ('\\u2028',    ' '),
    ('||',         '||'),
    ('a\\tb',      'a\tb'),
])
def test_unescape_decodes_supported_sequences(typed: str, expected: str) -> None:
    """
    Custom delimiters accept the documented escape sequences; other
    characters stand for themselves.
    """

    assert unescape(typed) == expected


@pytest.mark.parametrize('typed', ['\\q', '\\x1', '\\u12', '\\'])
def test_unescape_refuses_unknown_or_unfinished_escapes(typed: str) -> None:
    """
    An unknown or cut-off escape is an error, never silently kept.
    """

    with pytest.raises(InvalidValueError):
        unescape(typed)


def test_resolve_presets_and_custom() -> None:
    """
    Presets map to their characters; custom needs a non-empty delimiter.
    """

    assert resolve('newline') == '\n'
    assert resolve('comma') == ','
    assert resolve('semicolon') == ';'
    assert resolve('tab') == '\t'
    assert resolve('null') == '\0'
    assert resolve('custom', '\\r\\n') == '\r\n'

    with pytest.raises(InvalidValueError):
        resolve('custom', None)

    with pytest.raises(InvalidValueError):
        resolve('custom', 'x' * 65)


def test_split_keeps_values_and_order_exactly() -> None:
    """
    Whitespace, empty values in the middle and duplicates survive a split;
    only one trailing separator is ignored.
    """

    assert split(' a \n\nb\n a \n', '\n') == [' a ', '', 'b', ' a ']
    assert split('a,b,,c,', ',') == ['a', 'b', '', 'c']
    assert split('', '\n') == []
    assert split('x', ';') == ['x']


def test_split_newline_accepts_windows_line_endings() -> None:
    """
    CRLF files give the same values as LF files with the newline preset,
    and an explicit \\r\\n delimiter splits on the pair only.
    """

    assert split('a\r\nb\r\n', '\n') == ['a', 'b']
    assert split('a\r\nb\nc', '\r\n') == ['a', 'b\nc']


def test_split_by_null_and_tab() -> None:
    """
    Null-byte and tab separated lists split as expected.
    """

    assert split('a\0b\0', '\0') == ['a', 'b']
    assert split('a\tb c', '\t') == ['a', 'b c']


def test_decode_detects_boms_utf8_and_falls_back_to_latin1() -> None:
    """
    Byte order marks select the codec, UTF-8 is tried next, and bytes that
    are not UTF-8 are read as Latin-1 without losing any byte.
    """

    assert decode(codecs.BOM_UTF8 + 'é'.encode()) == ('é', 'utf-8 (BOM)')
    assert decode(codecs.BOM_UTF16_LE + 'é\n'.encode('utf-16-le')) == ('é\n', 'utf-16-le (BOM)')
    assert decode('ok ✓'.encode()) == ('ok ✓', 'utf-8')

    text, encoding = decode(b'caf\xe9')

    assert (text, encoding) == ('café', 'latin-1')
    assert text.encode('latin-1') == b'caf\xe9'


def test_decode_with_explicit_encoding() -> None:
    """
    An explicit codec must exist and must decode the bytes.
    """

    assert decode(b'caf\xe9', 'cp1252') == ('café', 'cp1252')

    with pytest.raises(InvalidValueError):
        decode(b'x', 'no-such-codec')

    with pytest.raises(InvalidValueError):
        decode(b'\xff', 'utf-8')


def test_check_size_enforces_the_import_limit() -> None:
    """
    Content over the import limit is refused.
    """

    check_size(b'x' * MAX_IMPORT_BYTES)

    with pytest.raises(InvalidValueError) as error:
        check_size(b'x' * (MAX_IMPORT_BYTES + 1))

    assert error.value.details['limit'] == MAX_IMPORT_BYTES


def test_parse_csv_by_index_and_header_name() -> None:
    """
    CSV imports take one column, by index or header name, with quoting.
    """

    text = 'user,pass\r\nadmin,"a,b"\r\nroot,\r\nguest\r\n'

    assert parse(text, 'csv', ',', CsvOptions(column=1, header=True)) == ['a,b', '', '']
    assert parse(text, 'csv', ',', CsvOptions(column='user', header=True)) == ['admin', 'root', 'guest']
    assert parse(text, 'csv', ',', CsvOptions()) == ['user', 'admin', 'root', 'guest']
    assert parse('a;b\nc;d\n', 'csv', ';', CsvOptions(column=1)) == ['b', 'd']

    with pytest.raises(InvalidValueError):
        parse(text, 'csv', ',', CsvOptions(column='missing', header=True))

    with pytest.raises(InvalidValueError):
        parse(text, 'csv', ',', CsvOptions(column='user'))

    with pytest.raises(InvalidValueError):
        parse(text, 'csv', '||', CsvOptions())


def test_parse_json_arrays_and_exports() -> None:
    """
    JSON imports accept arrays of strings and scalars, objects with a
    value, and Phantom's own export document.
    """

    assert parse('["a", " b ", "", 1, true, null]', 'json', '\n') == ['a', ' b ', '', '1', 'true', '']
    assert parse('[{"value": "x"}, "y"]', 'json', '\n') == ['x', 'y']
    assert parse(json.dumps({'items': [{'value': 'p1'}, {'value': 'p2'}]}), 'json', '\n') == ['p1', 'p2']

    for bad in ('{"a": 1}', '[{"nope": 1}]', '[[1]]', '{broken'):
        with pytest.raises(InvalidValueError):
            parse(bad, 'json', '\n')


def test_transform_is_off_by_default_and_reports_statistics() -> None:
    """
    Without options nothing changes, but empties and duplicates are counted.
    """

    values = ['a', ' a', '', 'a', 'b', '']
    result = transform(values, TransformOptions())

    assert result.values == values
    assert (result.parsed, result.empties, result.duplicates, result.trimmed) == (6, 2, 2, 0)


def test_transform_options_keep_order_and_first_occurrence() -> None:
    """
    Trim, drop empty and dedupe each change only what they name, and the
    remaining order is the original one.
    """

    values = [' b', 'a ', '', 'b', '  ', 'a', 'c']

    assert transform(values, TransformOptions(trim=True)).values == ['b', 'a', '', 'b', '', 'a', 'c']
    assert transform(values, TransformOptions(drop_empty=True)).values == [' b', 'a ', 'b', '  ', 'a', 'c']
    assert transform(values, TransformOptions(dedupe=True)).values == [' b', 'a ', '', 'b', '  ', 'a', 'c']

    combined = transform(values, TransformOptions(trim=True, drop_empty=True, dedupe=True))

    assert combined.values == ['b', 'a', 'c']
    assert (combined.dropped_empty, combined.dropped_duplicates, combined.trimmed) == (2, 2, 3)


def test_transform_dedupes_against_known_values() -> None:
    """
    Values already present (the collection's) count as duplicates.
    """

    seen = set()
    transform(['x'], TransformOptions(), seen)

    assert transform(['x', 'y'], TransformOptions(dedupe=True), seen).values == ['y']


def test_overlong_finds_values_over_the_item_limit() -> None:
    """
    The item length limit is checked per value.
    """

    assert overlong(['a', 'b' * (MAX_ITEM_LENGTH + 1), 'c' * MAX_ITEM_LENGTH]) == [1]


def test_cursor_round_trip_and_tampering() -> None:
    """
    Cursors are opaque and validated.
    """

    cursor = Cursor(position=2048, id=7, index=200)

    assert Cursor.decode(cursor.encode()) == cursor

    for bad in ('', 'not-base64!', 'MToy', Cursor(1, 0, 0).encode()):
        with pytest.raises(InvalidValueError):
            Cursor.decode(bad)


def items(*values: str) -> list:
    """
    Item records as the export renderers receive them.
    """

    return [
        {'value': value, 'source': {'kind': 'manual', 'ref': None}, 'actor': 'user', 'created_at': '2026-01-01T00:00:00Z'}
        for value in values
    ]


def render(format: str, pages: list, separator: str = '\n') -> str:
    """
    Render an export over several pages.
    """

    writer = renderer(format, separator)
    text = writer.head({'name': 'n', 'uid': 'u', 'tags': []})

    for index, page in enumerate(pages):
        text += writer.chunk(page, index == 0)

    return text + writer.tail()


def test_export_renderers_round_trip_over_pages() -> None:
    """
    TXT joins with the separator across page boundaries; JSON and CSV
    exports parse back to the same values.
    """

    pages = [items('a', ' b,"'), items('', 'c\nd')]

    assert render('txt', pages, ';') == 'a; b,";;c\nd'

    exported = json.loads(render('json', pages))

    assert exported['schema'] == 'phantom.payload-collection'
    assert parse(render('json', pages), 'json', '\n') == ['a', ' b,"', '', 'c\nd']
    assert parse(render('csv', pages), 'csv', ',', CsvOptions(column='value', header=True)) == ['a', ' b,"', '', 'c\nd']


def test_redact_item_masks_captured_values_whole_and_tokens_elsewhere() -> None:
    """
    Items from captured traffic are masked whole; other items only have
    credential formats masked; the input record is not changed.
    """

    jwt = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U'
    captured = {'value': 'sessionid-abc', 'source': {'kind': 'flow', 'flow_id': 1}}
    typed = {'value': f"' OR 1=1 -- {jwt}", 'source': {'kind': 'manual'}}
    plain = {'value': '<script>alert(1)</script>', 'source': {'kind': 'import'}}

    assert redact_item(captured)['value'] == '•••••••• (captured, 13 chars)'
    assert captured['value'] == 'sessionid-abc'
    assert jwt not in redact_item(typed)['value']
    assert redact_item(typed)['value'].startswith("' OR 1=1 -- ")
    assert redact_item(plain)['value'] == '<script>alert(1)</script>'
