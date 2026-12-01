"""
The Bugcrowd adapter (`docs/guides/programs.md`): Bugcrowd's Hacker API
read with a researcher's API credentials, read-only.

Documented by Bugcrowd and followed here: the base URL with `/v1` in the
path, `Authorization: Token <username>:<password>`, offset paging
(`limit`, `offset`, `pagination.has_more`), the error codes of the
`errors` array (expired, revoked and invalid tokens, a disabled API, an
unverified identity, a missing token scope, a banned user), the
`Retry-After` of a rate limit, and the submission fields. Only the read
scopes are used (`read:engagement_list`, `read:submissions`); Phantom
never creates drafts or submissions (`docs/design/report-handoff.md`).

Engagement and scope attributes are not described in Bugcrowd's public
reference, so they are read defensively: names and links from the
fields present, and a target whose in-scope state is not stated is kept
as not in scope, never as permission.
"""

import asyncio

from typing import Any, Dict, Iterable, List, Optional, Set

import httpx

from app.core.bounty.activity import activities
from app.core.bounty.types import REFUSALS, ProgramPage, ProviderError, ProviderIdentity, ProviderProgram, ProviderReport, ProviderScope


BASE = 'https://hacker-api.bugcrowd.com/v1'

RETRIES = 3

MAX_WAIT = 30.0

MAX_PAGES = 50

PAGE = 100

ERRORS = {
    'invalid_token':           ('auth_failed', 'Bugcrowd refused the API credentials'),
    'token_expired':           ('token_expired', 'The Bugcrowd API token expired; create a new one'),
    'token_revoked':           ('token_revoked', 'The Bugcrowd API token was revoked; create a new one'),
    'hacker_api_disabled':     ('api_disabled', 'The Hacker API is disabled for this Bugcrowd account'),
    'identity_not_verified':   ('unverified', 'Bugcrowd needs this account to verify its identity before the API can be used'),
    'insufficient_scope':      ('no_scope', 'The Bugcrowd token lacks the scope this needs (read:engagement_list or read:submissions)'),
    'user_banned':             ('forbidden', 'Bugcrowd has banned this account'),
    'forbidden':               ('forbidden', 'This Bugcrowd account may not read that'),
    'submission_not_found':    ('not_found', 'Bugcrowd has no such submission for this account'),
}
"""
Bugcrowd's error codes and the stable codes Phantom keeps them as; each
access problem stays distinct.
"""

VISIBILITY = {'public': 'public', 'private': 'private', 'invite_only': 'invited', 'invited': 'invited'}

SUBMISSIONS = {'open': 'open', 'live': 'open', 'active': 'open', 'paused': 'paused', 'closed': 'closed', 'ended': 'closed', 'archived': 'closed'}


def text(attributes: Dict[str, Any], *names: str) -> Optional[str]:
    """
    The first of `names` that holds a non-empty string.
    """

    for name in names:
        value = attributes.get(name)

        if isinstance(value, str) and value.strip():
            return value.strip()

    return None


class BugcrowdProvider:
    """
    The Bugcrowd adapter.

    Args:
        username: The API token's username (its id).
        token: The API token's password (its secret).
        transport: Replaces the network, for fixture tests.
    """

    name = 'bugcrowd'

    capabilities = ('account', 'programs', 'program_details', 'scopes', 'reports', 'report_activity')

    def __init__(self, username: str, token: str, transport: Optional[httpx.AsyncBaseTransport] = None, sleep=asyncio.sleep):
        self._client = httpx.AsyncClient(
            base_url  = BASE,
            headers   = {'Accept': 'application/json', 'Authorization': f'Token {username}:{token}', 'User-Agent': 'Phantom research workstation'},
            timeout   = 20.0,
            transport = transport,
            trust_env = False,
        )
        self._username = username
        self._sleep = sleep
        self.drift: Set[str] = set()
        self.partial: Optional[ProviderError] = None

    async def close(self) -> None:
        await self._client.aclose()

    @staticmethod
    def refusal(response: httpx.Response) -> ProviderError:
        """
        The error a refused answer stands for, from its `errors` codes.
        """

        try:
            errors = response.json().get('errors') or []
        except (ValueError, AttributeError):
            errors = []

        codes = [str(item.get('code')) for item in errors if isinstance(item, dict)]

        for code in codes:
            if code in ERRORS:
                stable, message = ERRORS[code]

                return ProviderError(stable, message, response.status_code)

        if response.status_code == 401:
            return ProviderError('auth_failed', 'Bugcrowd refused the API credentials', 401)

        if response.status_code == 403:
            return ProviderError('forbidden', 'This Bugcrowd account may not read that', 403)

        if response.status_code == 404:
            return ProviderError('not_found', 'Bugcrowd has no such engagement for this account', 404)

        return ProviderError('unavailable', f'Bugcrowd answered {response.status_code}', response.status_code)

    async def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        One GET with retries on rate limits, as JSON.

        Raises:
            ProviderError: The call failed.
        """

        for attempt in range(RETRIES + 1):
            try:
                response = await self._client.get(path, params=params)
            except httpx.HTTPError as error:
                raise ProviderError('unavailable', f'Bugcrowd could not be reached: {error.__class__.__name__}') from error

            if response.status_code == 429:
                if attempt < RETRIES:
                    try:
                        wait = min(float(response.headers.get('Retry-After', '2')), MAX_WAIT)
                    except ValueError:
                        wait = 2.0

                    await self._sleep(wait)
                    continue

                raise ProviderError('rate_limited', 'Bugcrowd is rate limiting this account; try again later', 429)

            if response.status_code >= 400:
                raise self.refusal(response)

            try:
                data = response.json()
            except ValueError as error:
                raise ProviderError('bad_response', 'Bugcrowd answered with something that is not JSON') from error

            if not isinstance(data, dict):
                raise ProviderError('api_changed', 'Bugcrowd answered with something Phantom does not read; its API may have changed')

            return data

        raise ProviderError('rate_limited', 'Bugcrowd is rate limiting this account; try again later', 429)

    @staticmethod
    def items(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        The `data` list of an answer.

        Raises:
            ProviderError: `api_changed` when the answer has none.
        """

        if not isinstance(data.get('data'), list):
            raise ProviderError('api_changed', 'Bugcrowd answered without the list of items Phantom reads; its API may have changed')

        return [item for item in data['data'] if isinstance(item, dict)]

    async def pages(self, path: str, params: Optional[Dict[str, Any]] = None) -> Iterable[List[Dict[str, Any]]]:
        """
        Every page of a list, by offset, until `pagination.has_more` is
        false (at most MAX_PAGES).
        """

        found: List[List[Dict[str, Any]]] = []
        offset = 0

        for _ in range(MAX_PAGES):
            data = await self.get(path, {**(params or {}), 'limit': PAGE, 'offset': offset})
            batch = self.items(data)
            found.append(batch)
            pagination = data.get('pagination') or {}

            if not pagination.get('has_more') or not batch:
                break

            offset += len(batch)

        return found

    async def identity(self) -> ProviderIdentity:
        """
        Check the credentials by listing one engagement.
        """

        self.items(await self.get('/engagements', {'limit': 1}))

        return ProviderIdentity(username=self._username)

    async def programs(self, page: Optional[str] = None) -> ProgramPage:
        offset = int(page or 0)
        data = await self.get('/engagements', {'limit': PAGE, 'offset': offset})
        batch = self.items(data)
        more = bool((data.get('pagination') or {}).get('has_more')) and bool(batch)

        return ProgramPage(programs=tuple(self.engagement(item) for item in batch), next_page=str(offset + len(batch)) if more else None)

    async def all_programs(self) -> List[ProviderProgram]:
        """
        Every engagement; a later page that fails leaves the ones read so
        far and the failure in `partial`.
        """

        found: List[ProviderProgram] = []
        page: Optional[str] = None
        self.partial = None

        for _ in range(MAX_PAGES):
            try:
                result = await self.programs(page)

            except ProviderError as error:
                if not found or error.code in REFUSALS:
                    raise

                self.partial = error

                break

            found.extend(result.programs)
            page = result.next_page

            if not page:
                break

        return found

    def engagement(self, item: Dict[str, Any]) -> ProviderProgram:
        attributes = item.get('attributes')

        if not isinstance(attributes, dict) or item.get('id') is None:
            raise ProviderError('api_changed', 'A Bugcrowd engagement came without an id or attributes; its API may have changed')

        ident = str(item['id'])
        slug = text(attributes, 'code', 'slug', 'handle')
        visibility = text(attributes, 'visibility', 'access_type', 'access')
        state = text(attributes, 'state', 'status')

        for field, value, known in (('visibility', visibility, VISIBILITY), ('state', state, SUBMISSIONS)):
            if value is not None and value.lower() not in known:
                self.drift.add(f'{field}={value}')

        link = text(attributes, 'url', 'brief_url') or (text(item.get('links') or {}, 'html') if isinstance(item.get('links'), dict) else None)

        return ProviderProgram(
            provider_id     = ident,
            handle          = ident,
            name            = ' '.join((text(attributes, 'name', 'title') or slug or ident).split()),
            url             = link if link and link.startswith('https://') else f'https://bugcrowd.com/engagements/{slug or ident}',
            visibility      = VISIBILITY.get((visibility or '').lower(), 'unknown'),
            submissions     = SUBMISSIONS.get((state or '').lower(), 'unknown'),
            offers_bounties = attributes.get('offers_rewards') if isinstance(attributes.get('offers_rewards'), bool) else None,
            currency        = text(attributes, 'currency'),
            policy          = text(attributes, 'brief', 'description', 'policy'),
            started_at      = text(attributes, 'starts_at', 'started_at', 'created_at'),
            facts           = {},
            raw             = {key: value for key, value in attributes.items() if key not in ('brief', 'description', 'policy')},
        )

    async def program(self, handle: str) -> ProviderProgram:
        data = await self.get(f'/engagements/{handle}')
        item = data.get('data')

        if not isinstance(item, dict):
            raise ProviderError('api_changed', 'Bugcrowd answered an engagement without its data; its API may have changed')

        return self.engagement(item)

    async def scopes(self, handle: str) -> List[ProviderScope]:
        """
        The engagement's targets. A target group's in-scope state applies
        to its targets; a target whose state is not stated anywhere is
        kept as not in scope, with a note.
        """

        data = await self.get(f'/engagements/{handle}/scope')
        groups = self.items(data) + [item for item in data.get('included') or [] if isinstance(item, dict)]
        found: List[ProviderScope] = []
        seen: Set[str] = set()

        for group in groups:
            attributes = group.get('attributes') if isinstance(group.get('attributes'), dict) else {}
            group_scope = attributes.get('in_scope') if isinstance(attributes.get('in_scope'), bool) else None
            targets = attributes.get('targets') if isinstance(attributes.get('targets'), list) else None

            for target in targets if targets is not None else [group]:
                found.extend(self.target(target, group_scope, seen))

        return found

    def target(self, item: Any, group_scope: Optional[bool], seen: Set[str]) -> List[ProviderScope]:
        if not isinstance(item, dict):
            return []

        attributes = item.get('attributes') if isinstance(item.get('attributes'), dict) else item
        identifier = text(attributes, 'uri', 'url', 'name', 'target')

        if not identifier:
            return []

        ident = str(item.get('id') or identifier)

        if ident in seen:
            return []

        seen.add(ident)
        stated = attributes.get('in_scope') if isinstance(attributes.get('in_scope'), bool) else group_scope
        note = text(attributes, 'description', 'instructions')

        return [ProviderScope(
            provider_id  = ident,
            asset_type   = (text(attributes, 'category', 'type') or 'OTHER').upper(),
            identifier   = identifier,
            in_scope     = bool(stated),
            bounty       = None,
            instruction  = note if stated is not None else ' '.join(filter(None, ['Bugcrowd did not say whether this target is in scope.', note])),
            max_severity = None,
            updated_at   = text(attributes, 'updated_at'),
        )]

    async def report_activity(self, ident: str) -> Dict[str, Any]:
        """
        A submission's details and activity (`include=activities`).
        """

        data = await self.get(f'/submissions/{ident}', {'include': 'activities'})
        item = data.get('data') if isinstance(data.get('data'), dict) else {}
        attributes = item.get('attributes') if isinstance(item.get('attributes'), dict) else {}
        included = [entry for entry in data.get('included') or [] if isinstance(entry, dict) and 'activit' in str(entry.get('type') or '')]

        return {'state': attributes.get('state'), 'severity': attributes.get('severity'), 'activities': activities(included)}

    async def reports(self) -> List[ProviderReport]:
        """
        The researcher's submissions with their state as Bugcrowd gives it.
        """

        found: List[ProviderReport] = []

        for batch in await self.pages('/submissions', {'sort': '-created_at'}):
            for item in batch:
                attributes = item.get('attributes') if isinstance(item.get('attributes'), dict) else item
                ident = str(item.get('id') or attributes.get('id') or '')

                if not ident:
                    raise ProviderError('bad_response', 'A Bugcrowd submission came without an id')

                engagement = attributes.get('engagement_id')

                found.append(ProviderReport(
                    provider_id    = ident,
                    title          = str(attributes.get('title') or f'Submission {ident}'),
                    state          = str(attributes.get('state') or 'unknown'),
                    url            = f'https://bugcrowd.com/submissions/{ident}',
                    program_handle = str(engagement) if engagement is not None else None,
                    severity       = attributes.get('severity'),
                    created_at     = attributes.get('created_at'),
                    closed_at      = None,
                    raw            = dict(attributes),
                ))

        return found
