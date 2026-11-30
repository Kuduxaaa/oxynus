"""
Differences between two scope snapshots of a program: items added,
removed, and changed (submission acceptance, bounty eligibility,
instructions, maximum severity or the identifier), matched by the
provider's item id.
"""

from typing import Any, Dict, List


FIELDS = ('identifier', 'asset_type', 'in_scope', 'bounty', 'instruction', 'max_severity')


def scope_diff(before: List[Dict[str, Any]], after: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    `{added, removed, changed: [{provider_id, identifier, fields: {name: [old, new]}}], widened}`.

    `widened` is true when the change lets more be tested: an item added
    in scope, or an item that became accepted for submissions.
    """

    old = {str(item.get('provider_id')): item for item in before}
    new = {str(item.get('provider_id')): item for item in after}

    added = [new[key] for key in new if key not in old]
    removed = [old[key] for key in old if key not in new]
    changed = []

    for key in new:
        if key not in old:
            continue

        fields = {name: [old[key].get(name), new[key].get(name)] for name in FIELDS if old[key].get(name) != new[key].get(name)}

        if fields:
            changed.append({'provider_id': key, 'identifier': new[key].get('identifier'), 'fields': fields})

    widened = any(item.get('in_scope') for item in added) or any(change['fields'].get('in_scope') == [False, True] for change in changed)

    return {'added': added, 'removed': removed, 'changed': changed, 'widened': widened}
