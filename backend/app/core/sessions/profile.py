"""
Applying a session profile to an outgoing request
(`docs/guides/session-profiles.md`).

A profile holds headers (an `Authorization` bearer, an API key) and a
cookie jar whose cookies are scoped by domain and path, as a browser
scopes them. Applying it to a request:

- replaces every request header of the same name (case-insensitive)
  with the profile's, and adds the rest;
- merges the jar's cookies that match the target host and path into the
  `Cookie` header: a profile cookie replaces a request cookie of the
  same name, other request cookies are kept, and there is one `Cookie`
  header afterwards.

Domain matching follows RFC 6265: a cookie for `example.com` (or
`.example.com`) also matches its subdomains; a host-only cookie
(`host_only`) matches its exact host only. Path matching is by path
prefix on segment boundaries. Pure functions.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple


HeaderPair = Tuple[str, str]


@dataclass(frozen=True)
class JarCookie:
    name:      str
    value:     str
    domain:    str
    path:      str = '/'
    host_only: bool = False


@dataclass(frozen=True)
class ProfileValues:
    headers: Sequence[HeaderPair] = field(default_factory=tuple)
    cookies: Sequence[JarCookie] = field(default_factory=tuple)


def domain_matches(cookie_domain: str, host: str, host_only: bool) -> bool:
    domain = cookie_domain.lower().lstrip('.')
    target = host.lower().strip('[]')

    if host_only or not domain:
        return target == domain

    return target == domain or target.endswith(f'.{domain}')


def path_matches(cookie_path: str, request_path: str) -> bool:
    base = cookie_path or '/'
    path = request_path.split('?', 1)[0] or '/'

    if path == base or base == '/':
        return True

    return path.startswith(base if base.endswith('/') else f'{base}/')


def matching_cookies(cookies: Sequence[JarCookie], host: str, path: str) -> List[JarCookie]:
    """
    The jar's cookies a request to `host` and `path` carries, longest
    path first as browsers send them.
    """

    found = [cookie for cookie in cookies if domain_matches(cookie.domain, host, cookie.host_only) and path_matches(cookie.path, path)]

    return sorted(found, key=lambda cookie: len(cookie.path or '/'), reverse=True)


def parse_cookie_header(value: str) -> List[Tuple[str, str]]:
    pairs: List[Tuple[str, str]] = []

    for part in value.split(';'):
        name, sep, rest = part.strip().partition('=')

        if name:
            pairs.append((name, rest if sep else ''))

    return pairs


def apply_profile(headers: Sequence[HeaderPair], host: str, path: str, values: Optional[ProfileValues]) -> List[HeaderPair]:
    """
    The request headers with the profile applied (see the module).
    """

    if values is None:
        return list(headers)

    replaced = {name.lower() for name, _ in values.headers}
    result: List[HeaderPair] = [(name, value) for name, value in headers if name.lower() not in replaced and name.lower() != 'cookie']
    result.extend((name, value) for name, value in values.headers if name.lower() != 'cookie')

    existing: List[Tuple[str, str]] = []

    for name, value in headers:
        if name.lower() == 'cookie' and 'cookie' not in replaced:
            existing.extend(parse_cookie_header(value))

    for name, value in values.headers:
        if name.lower() == 'cookie':
            existing.extend(parse_cookie_header(value))

    jar = matching_cookies(values.cookies, host, path)
    names = {cookie.name for cookie in jar}
    merged = [(name, value) for name, value in existing if name not in names] + [(cookie.name, cookie.value) for cookie in jar]

    if merged:
        result.append(('Cookie', '; '.join(f'{name}={value}' for name, value in merged)))

    return result
