"""
Template repository bundles (`docs/guides/signatures.md`, "Template
repositories").

A bundle is one JSON document served over HTTPS:

    {"name": "...", "version": "...", "templates": [{"path": "xss/a.yaml", "content": "id: ..."}]}

Its SHA-256 pins it: an update is a different digest, reviewed before
anything changes. Templates are YAML compiled by Phantom's own
compiler, never code: a template that does not compile, or uses fields
Phantom does not support, is listed as invalid and never installed.
Pure functions; nothing here sends a request.
"""

import hashlib
import json

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.core.signatures.compiler import compile_signature


MAX_BYTES = 5 * 1024 * 1024

MAX_TEMPLATES = 1_000

MAX_TEMPLATE_BYTES = 200 * 1024


class BundleError(ValueError):
    """
    The document is not a usable bundle.
    """


@dataclass
class Bundle:
    name:      str
    version:   str
    sha256:    str
    templates: Dict[str, str]


@dataclass
class Review:
    """
    What approving a bundle would change: templates added, changed and
    removed (by path), templates that do not compile, and ids already
    used by a signature this repository does not manage.
    """

    added:     List[Dict[str, Any]] = field(default_factory=list)
    changed:   List[Dict[str, Any]] = field(default_factory=list)
    removed:   List[Dict[str, Any]] = field(default_factory=list)
    unchanged: int = 0
    invalid:   List[Dict[str, Any]] = field(default_factory=list)
    conflicts: List[Dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> Dict[str, Any]:
        return {
            'added': self.added, 'changed': self.changed, 'removed': self.removed, 'unchanged': self.unchanged,
            'invalid': self.invalid, 'conflicts': self.conflicts,
        }


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_bundle(data: bytes) -> Bundle:
    """
    Read and bound a bundle.

    Raises:
        BundleError: Too large, not JSON, or not shaped as a bundle.
    """

    if len(data) > MAX_BYTES:
        raise BundleError(f'The bundle is larger than {MAX_BYTES // (1024 * 1024)} MB')

    try:
        document = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as error:
        raise BundleError('The bundle is not UTF-8 JSON') from error

    if not isinstance(document, dict) or not isinstance(document.get('templates'), list):
        raise BundleError('A bundle is an object with a "templates" list')

    if len(document['templates']) > MAX_TEMPLATES:
        raise BundleError(f'A bundle holds at most {MAX_TEMPLATES} templates')

    templates: Dict[str, str] = {}

    for item in document['templates']:
        if not isinstance(item, dict) or not isinstance(item.get('path'), str) or not isinstance(item.get('content'), str):
            raise BundleError('Each template needs a "path" and a "content" string')

        path = item['path'].strip().lstrip('/')

        if not path or '..' in path.split('/') or len(path) > 300:
            raise BundleError(f'Template path {item["path"]!r} is not allowed')

        if len(item['content'].encode('utf-8')) > MAX_TEMPLATE_BYTES:
            raise BundleError(f'Template {path} is larger than {MAX_TEMPLATE_BYTES // 1024} KB')

        templates[path] = item['content']

    return Bundle(name=str(document.get('name') or '')[:120], version=str(document.get('version') or '')[:50], sha256=digest(data), templates=templates)


def template_id(content: str) -> Optional[str]:
    compiled = compile_signature(content)

    return str(compiled.definition['id']) if compiled.definition and compiled.definition.get('id') else None


def review(bundle: Bundle, installed: Dict[str, str], taken: Dict[str, str]) -> Review:
    """
    Compare a bundle with what this repository installed.

    Args:
        bundle: The fetched bundle.
        installed: Path to template of the signatures this repository
            manages.
        taken: Signature id to path for ids used elsewhere (a path of ''
            when the signature is not this repository's).
    """

    result = Review()

    for path, content in sorted(bundle.templates.items()):
        compiled = compile_signature(content)

        if not compiled.is_valid:
            result.invalid.append({'path': path, 'errors': compiled.errors[:5]})
            continue

        identifier = str(compiled.definition['id'])
        owner = taken.get(identifier)

        if owner is not None and owner != path:
            result.conflicts.append({'path': path, 'id': identifier})
            continue

        if path not in installed:
            result.added.append({'path': path, 'id': identifier, 'name': compiled.definition.get('name'), 'severity': compiled.definition.get('severity')})
        elif installed[path] != content:
            result.changed.append({'path': path, 'id': identifier, 'name': compiled.definition.get('name'), 'severity': compiled.definition.get('severity')})
        else:
            result.unchanged += 1

    for path in sorted(set(installed) - set(bundle.templates)):
        result.removed.append({'path': path, 'id': template_id(installed[path])})

    return result
