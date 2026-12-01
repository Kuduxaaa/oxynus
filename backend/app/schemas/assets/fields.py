"""
Field types shared by the asset schemas.
"""

from typing import Annotated, Dict, List, Literal

from pydantic import AfterValidator, Field, StringConstraints

from app.core.assets.limits import MAX_BULK_IDS, MAX_CUSTOM_FIELDS, MAX_CUSTOM_KEY_CHARS, MAX_CUSTOM_VALUE_CHARS, MAX_VALUE_CHARS


TypeName = Literal[
    'domain', 'subdomain', 'ip', 'service', 'endpoint', 'parameter', 'api', 'technology',
    'certificate', 'websocket', 'email', 'repository', 'cloud_resource',
]

Review = Literal['discovered', 'accepted', 'ignored']

Scope = Literal['in', 'out', 'unknown']

Source = Literal['proxy_flow', 'scan', 'crawler', 'signature', 'finding', 'target', 'import', 'manual', 'agent']

Sort = Literal['last_seen', 'first_seen', 'value', 'confidence', 'observations']

ImportFormat = Literal['csv', 'json', 'openapi', 'graphql', 'dns', 'nmap']

ExportFormat = Literal['json', 'csv', 'cyclonedx']

AssetValue = Annotated[str, StringConstraints(min_length=1, max_length=MAX_VALUE_CHARS, strip_whitespace=True)]

AssetIds = Annotated[List[Annotated[int, Field(ge=1)]], Field(min_length=1, max_length=MAX_BULK_IDS)]


def _custom(fields: Dict[str, str]) -> Dict[str, str]:
    """
    Custom fields with trimmed, non-empty keys.

    Raises:
        ValueError: An empty key.
    """

    cleaned = {key.strip(): value for key, value in fields.items()}

    if any(not key for key in cleaned):
        raise ValueError('Custom field names cannot be empty')

    return cleaned


CustomFields = Annotated[
    Dict[
        Annotated[str, StringConstraints(max_length=MAX_CUSTOM_KEY_CHARS)],
        Annotated[str, StringConstraints(max_length=MAX_CUSTOM_VALUE_CHARS)],
    ],
    Field(max_length=MAX_CUSTOM_FIELDS),
    AfterValidator(_custom),
]

