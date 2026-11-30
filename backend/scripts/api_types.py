"""
Generate or check the interface's API contract types.

Run from the backend directory:

    python -m scripts.api_types            rewrite frontend/src/api/generated/schema.ts
    python -m scripts.api_types --check    exit 1 if it is stale

The file is generated from the OpenAPI document of `/api/v1`: one
TypeScript type per component schema. The interface's own types are
checked against it at compile time (`frontend/src/api/contract.ts`), so
a change to a response shape that the interface does not follow fails
the type check instead of failing at run time.
"""

import argparse
import re
import sys

from pathlib import Path
from typing import Any, Dict, List

from app.config import Settings
from app.main import create_app


TARGET = Path(__file__).resolve().parents[2] / 'frontend' / 'src' / 'api' / 'generated' / 'schema.ts'

HEADER = """/**
 * API contract of /api/v1, generated from the backend's OpenAPI document.
 * Do not edit: run `python -m scripts.api_types` in backend/ after a
 * schema change. CI fails when this file is stale.
 */

/* eslint-disable */
"""


def type_name(name: str) -> str:
    """
    A TypeScript name for a schema name (`Foo-Input` becomes `Foo_Input`).
    """

    return re.sub(r'[^A-Za-z0-9_]', '_', name)


def literal(value: Any) -> str:
    if isinstance(value, bool):
        return 'true' if value else 'false'

    if value is None:
        return 'null'

    if isinstance(value, (int, float)):
        return repr(value)

    return "'" + str(value).replace('\\', '\\\\').replace("'", "\\'") + "'"


def render(schema: Dict[str, Any], indent: int = 0) -> str:
    """
    The TypeScript type of a JSON schema.
    """

    if '$ref' in schema:
        return type_name(schema['$ref'].rsplit('/', 1)[-1])

    if 'const' in schema:
        return literal(schema['const'])

    if 'enum' in schema:
        return ' | '.join(literal(value) for value in schema['enum'])

    for key, joiner in (('anyOf', ' | '), ('oneOf', ' | '), ('allOf', ' & ')):
        if key in schema:
            parts: List[str] = []

            for item in schema[key]:
                part = render(item, indent)

                if part not in parts:
                    parts.append(part)

            return joiner.join(f'({part})' if ' ' in part and joiner == ' & ' else part for part in parts)

    kind = schema.get('type')

    if isinstance(kind, list):
        return ' | '.join(render({**schema, 'type': item}, indent) for item in kind)

    if kind in ('integer', 'number'):
        return 'number'

    if kind == 'string':
        return 'string'

    if kind == 'boolean':
        return 'boolean'

    if kind == 'null':
        return 'null'

    if kind == 'array':
        item = render(schema.get('items') or {}, indent)

        return f'({item})[]' if ' ' in item else f'{item}[]'

    if kind == 'object' or 'properties' in schema:
        return object_type(schema, indent)

    return 'unknown'


def object_type(schema: Dict[str, Any], indent: int) -> str:
    """
    An object type: its properties, optional unless required, or a record.
    """

    properties = schema.get('properties') or {}
    extra = schema.get('additionalProperties')

    if not properties:
        if isinstance(extra, dict) and extra:
            return f'Record<string, {render(extra, indent)}>'

        return 'Record<string, unknown>'

    required = set(schema.get('required') or [])
    pad = '  ' * (indent + 1)
    lines = ['{']

    for name, value in properties.items():
        key = name if re.match(r'^[A-Za-z_$][A-Za-z0-9_$]*$', name) else literal(name)
        lines.append(f'{pad}{key}{"" if name in required else "?"}: {render(value, indent + 1)}')

    lines.append('  ' * indent + '}')

    return '\n'.join(lines)


def generate() -> str:
    """
    The contract file for the current application.
    """

    spec = create_app(Settings()).openapi()
    schemas = spec.get('components', {}).get('schemas', {})
    blocks = [HEADER]

    for name in sorted(schemas):
        schema = schemas[name]
        body = render(schema)
        keyword = 'interface' if body.startswith('{') else 'type'
        blocks.append(f'export interface {type_name(name)} {body}\n' if keyword == 'interface' else f'export type {type_name(name)} = {body}\n')

    return '\n'.join(blocks)


def main() -> int:
    """
    Write the contract, or check that it is current.

    Returns:
        Process exit code.
    """

    parser = argparse.ArgumentParser(description='Generate the interface API contract types.')
    parser.add_argument('--check', action='store_true', help='fail instead of writing when the file is stale')

    options = parser.parse_args()
    content = generate()

    if options.check:
        current = TARGET.read_text(encoding='utf-8') if TARGET.exists() else ''

        if current != content:
            print(f'api_types: {TARGET} is stale; run python -m scripts.api_types', file=sys.stderr)

            return 1

        return 0

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(content, encoding='utf-8', newline='\n')
    print(f'api_types: wrote {TARGET} ({content.count("export ")} types)')

    return 0


if __name__ == '__main__':
    sys.exit(main())
