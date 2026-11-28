"""
OpenAPI (3.x) and Swagger (2.0) descriptions, JSON or YAML, as an `api`
asset and its endpoints.

The base URL is the first absolute `servers[].url` (3.x) or `schemes`,
`host` and `basePath` (2.0); a description without one needs the
`base_url` the researcher gives. Every operation becomes an endpoint
(`METHOD base/path`, each `{param}` written `{id}`), `described` by the
API and `exposed` by its host; parameter names are kept on the
endpoint. YAML is read with aliases refused, so a small file cannot
expand into a large one.
"""

import json

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import yaml

from app.core.assets.drafts import AssetDraft, Evidence
from app.core.assets.keys import api_draft, endpoint_draft
from app.core.assets.limits import MAX_IMPORT_ROWS, MAX_PARAMETERS_PER_ENDPOINT
from app.core.assets.structure import with_parents
from app.core.assets.types import RelationKind
from app.core.assets.values import split_url


METHODS = ('get', 'put', 'post', 'delete', 'options', 'head', 'patch', 'trace')


class NoAliasLoader(yaml.SafeLoader):
    """
    A safe YAML loader that refuses anchors and aliases.
    """

    def compose_node(self, parent: Any, index: Any) -> Any:
        """
        Refuse an alias before it is resolved.

        Raises:
            yaml.YAMLError: The document uses an alias.
        """

        if self.check_event(yaml.AliasEvent):
            raise yaml.YAMLError('YAML aliases are not accepted')

        return super().compose_node(parent, index)


@dataclass
class ParsedApi:
    """
    What a description holds.

    Attributes:
        api: The API asset.
        evidence: The API, its endpoints, hosts and edges.
        endpoints: Endpoint drafts, in document order.
        version: The description's own version (`info.version`).
    """

    api:       AssetDraft
    evidence:  Evidence
    endpoints: List[AssetDraft]
    version:   Optional[str]


def load(content: str) -> Dict[str, Any]:
    """
    The document as data, JSON first, then YAML.

    Raises:
        ValueError: Neither JSON nor YAML, or not an object.
    """

    try:
        data = json.loads(content)

    except json.JSONDecodeError:
        try:
            data = yaml.load(content, Loader=NoAliasLoader)

        except yaml.YAMLError as error:
            raise ValueError(f'Not valid JSON or YAML: {str(error).splitlines()[0][:160]}') from error

    if not isinstance(data, dict):
        raise ValueError('An OpenAPI description is an object')

    return data


def base_url(document: Dict[str, Any], given: Optional[str]) -> str:
    """
    The absolute base URL of the API.

    Raises:
        ValueError: None in the description and none given.
    """

    if given:
        return given

    for server in document.get('servers') or []:
        url = str(server.get('url') or '') if isinstance(server, dict) else ''

        if url.startswith(('http://', 'https://')) and '{' not in url:
            return url

    if document.get('host'):
        schemes = document.get('schemes') or ['https']

        return f'{schemes[0]}://{document["host"]}{document.get("basePath") or ""}'

    raise ValueError('The description has no absolute server URL; give base_url')


def parameter_list(*groups: Any) -> List[str]:
    """
    Parameter names of a path and an operation, each once.
    """

    names: List[str] = []

    for group in groups:
        for parameter in group if isinstance(group, list) else []:
            name = parameter.get('name') if isinstance(parameter, dict) else None

            if name and str(name)[:128] not in names and len(names) < MAX_PARAMETERS_PER_ENDPOINT:
                names.append(str(name)[:128])

    return names


def parse_openapi(content: str, given_base: Optional[str] = None) -> ParsedApi:
    """
    An API asset and its endpoints from a description.

    Raises:
        ValueError: Not a description, no base URL, or too many
            operations.
    """

    document = load(content)

    if not (document.get('openapi') or document.get('swagger')) or not isinstance(document.get('paths'), dict):
        raise ValueError('Not an OpenAPI or Swagger description (no "openapi"/"swagger" field or "paths")')

    scheme, host, port, base, _query = split_url(base_url(document, given_base))
    info = document.get('info') if isinstance(document.get('info'), dict) else {}
    api = api_draft('openapi', scheme, host, port, base, str(info.get('title') or '') or None)
    evidence = with_parents(api)
    endpoints: List[AssetDraft] = []
    prefix = base.rstrip('/')

    for path, item in document['paths'].items():
        if not isinstance(item, dict):
            continue

        for method in METHODS:
            operation = item.get(method)

            if not isinstance(operation, dict):
                continue

            if len(endpoints) >= MAX_IMPORT_ROWS:
                raise ValueError(f'At most {MAX_IMPORT_ROWS} operations per import')

            endpoint = endpoint_draft(method, scheme, host, port, f'{prefix}/{str(path).lstrip("/")}', templated=True)
            endpoint.attributes['parameters'] = parameter_list(item.get('parameters'), operation.get('parameters'))

            if operation.get('operationId'):
                endpoint.attributes['operation_id'] = str(operation['operationId'])[:128]

            evidence.merge(with_parents(endpoint))
            evidence.link(api, RelationKind.DESCRIBES, endpoint)
            endpoints.append(endpoint)

    version = str(info.get('version'))[:40] if info.get('version') else None

    if version:
        api.attributes['version'] = version

    return ParsedApi(api, evidence, endpoints, version)
