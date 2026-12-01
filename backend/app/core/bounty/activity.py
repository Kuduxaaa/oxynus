"""
A report's activity as the platform gives it (`docs/guides/programs.md`),
read on demand and never stored: when each event happened, its kind
(the platform's own type, kept as given) and a short text when there is
one. Platforms describe activities differently, so they are read
defensively from the fields present.
"""

from typing import Any, Dict, List, Optional


TEXT_FIELDS = ('message', 'body', 'state', 'substate', 'description', 'action', 'key')


def activity_of(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    One activity from a JSON:API item, None when it carries nothing.
    """

    if not isinstance(item, dict):
        return None

    attributes = item.get('attributes') if isinstance(item.get('attributes'), dict) else {}
    at = attributes.get('created_at') or attributes.get('updated_at') or attributes.get('timestamp')
    kind = str(item.get('type') or attributes.get('type') or attributes.get('key') or 'activity')
    detail = next((str(attributes[name]) for name in TEXT_FIELDS if isinstance(attributes.get(name), str) and attributes[name].strip()), None)

    if at is None and detail is None:
        return None

    return {'at': at, 'kind': kind, 'detail': (detail or '')[:500] or None}


def activities(items: List[Any]) -> List[Dict[str, Any]]:
    """
    The activities of a list, oldest first.
    """

    found = [entry for entry in (activity_of(item) for item in items) if entry is not None]

    return sorted(found, key=lambda entry: str(entry['at'] or ''))
