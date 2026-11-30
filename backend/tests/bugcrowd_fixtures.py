"""
A stand-in for Bugcrowd's Hacker API, built from its documented
behaviour: `/v1` paths, `Authorization: Token <username>:<password>`,
`limit`/`offset` paging with `pagination.has_more`, the `errors` codes,
`Retry-After` on 429, and submission fields. It records every method it
receives, so tests can prove the adapter only reads.
"""

from typing import Any, Dict, List, Optional

import httpx


def engagement(ident: str, name: str, code: str, state: str = 'live', visibility: str = 'public', rewards: Optional[bool] = True) -> Dict[str, Any]:
    attributes: Dict[str, Any] = {'name': name, 'code': code, 'state': state, 'visibility': visibility, 'brief': f'# {name}\n\nTest only your own accounts.'}

    if rewards is not None:
        attributes['offers_rewards'] = rewards

    return {'id': ident, 'type': 'engagement', 'attributes': attributes}


def group(ident: str, in_scope: Optional[bool], targets: List[Dict[str, Any]]) -> Dict[str, Any]:
    attributes: Dict[str, Any] = {'name': f'Group {ident}', 'targets': targets}

    if in_scope is not None:
        attributes['in_scope'] = in_scope

    return {'id': ident, 'type': 'target_group', 'attributes': attributes}


def target(ident: str, name: str, category: str = 'website', in_scope: Optional[bool] = None) -> Dict[str, Any]:
    item: Dict[str, Any] = {'id': ident, 'name': name, 'category': category}

    if in_scope is not None:
        item['in_scope'] = in_scope

    return item


def submission(ident: str, engagement_id: str, title: str, state: str = 'new', severity: str = 'p3_moderate') -> Dict[str, Any]:
    return {
        'id': ident, 'type': 'submission',
        'attributes': {'id': ident, 'engagement_id': engagement_id, 'title': title, 'state': state, 'severity': severity, 'needs_action': False, 'last_activity_at': '2026-11-01T10:00:00Z'},
    }


class BugcrowdFixture:
    """
    Serves engagements, scopes and submissions; can answer with an error
    code, rate limit, or fail one offset on demand.
    """

    def __init__(self, engagements: List[Dict[str, Any]], scopes: Dict[str, List[Dict[str, Any]]], submissions: Optional[List[Dict[str, Any]]] = None, page: int = 100):
        self.engagements = engagements
        self.scopes = scopes
        self.submissions = submissions or []
        self.page = page
        self.methods: List[str] = []
        self.auth: Optional[str] = None
        self.error: Optional[tuple] = None
        self.limited = 0
        self.fail_offset: Optional[int] = None

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def listing(self, rows: List[Dict[str, Any]], request: httpx.Request) -> httpx.Response:
        limit = min(int(request.url.params.get('limit', self.page)), self.page)
        offset = int(request.url.params.get('offset', '0'))

        if self.fail_offset is not None and offset == self.fail_offset:
            return httpx.Response(502, text='bad gateway')

        chunk = rows[offset:offset + limit]

        return httpx.Response(200, json={'data': chunk, 'pagination': {'offset': offset, 'limit': limit, 'total_count': len(rows), 'has_more': offset + limit < len(rows)}})

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.methods.append(request.method)
        self.auth = request.headers.get('authorization')

        if self.error:
            status, code = self.error

            return httpx.Response(status, json={'errors': [{'status': str(status), 'code': code, 'detail': code}]})

        if self.limited:
            self.limited -= 1

            return httpx.Response(429, headers={'Retry-After': '1'}, text='Retry later')

        path = request.url.path.removeprefix('/v1')

        if path == '/engagements':
            return self.listing(self.engagements, request)

        if path.startswith('/engagements/') and path.endswith('/scope'):
            ident = path.split('/')[2]

            return httpx.Response(200, json={'data': self.scopes.get(ident, [])})

        if path.startswith('/engagements/'):
            ident = path.split('/')[2]
            found = next((item for item in self.engagements if item['id'] == ident), None)

            return httpx.Response(200, json={'data': found}) if found else httpx.Response(404, json={'errors': [{'status': '404', 'code': 'not_found'}]})

        if path == '/submissions':
            return self.listing(self.submissions, request)

        return httpx.Response(404, json={'errors': [{'status': '404', 'code': 'not_found'}]})
