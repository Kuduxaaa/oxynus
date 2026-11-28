"""
Technology fingerprints from response headers.

A small, explicit table: each rule names a header, a pattern on its
value and the technology it shows, with a confidence. Versions are read
only from what the header says (`nginx/1.25.3`, `PHP/8.2.1`), never
guessed. Cookie rules look at `Set-Cookie` names only; their values are
never read. The first `Server` product, when the table does not know
it, is still recorded under its own name with a lower confidence; later
unknown tokens (operating systems, comments) are ignored.
"""

import re

from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Technology:
    """
    One technology a response shows.

    Attributes:
        name: Display name.
        version: Version as written in the header, if any.
        confidence: 0 to 1.
        evidence: The header that showed it (name only).
    """

    name:       str
    version:    Optional[str]
    confidence: float
    evidence:   str


PRODUCT = re.compile(r'([A-Za-z][A-Za-z0-9._+-]{0,40})(?:/([0-9][A-Za-z0-9._-]{0,20}))?')

SERVER_NAMES = {
    'nginx':             'nginx',
    'openresty':         'OpenResty',
    'apache':            'Apache HTTP Server',
    'microsoft-iis':     'Microsoft IIS',
    'cloudflare':        'Cloudflare',
    'litespeed':         'LiteSpeed',
    'caddy':             'Caddy',
    'envoy':             'Envoy',
    'kestrel':           'Kestrel',
    'jetty':             'Jetty',
    'gunicorn':          'Gunicorn',
    'uvicorn':           'Uvicorn',
    'werkzeug':          'Werkzeug',
    'python':            'Python',
    'simplehttp':        'Python SimpleHTTP',
    'tornadoserver':     'Tornado',
    'cowboy':            'Cowboy',
    'phusion_passenger': 'Phusion Passenger',
    'amazons3':          'Amazon S3',
    'awselb':            'AWS Elastic Load Balancing',
    'gws':               'Google Web Server',
    'esf':               'Google ESF',
    'proxygen-bolt':     'Proxygen',
    'akamaighost':       'Akamai',
    'varnish':           'Varnish',
    'tengine':           'Tengine',
    'express':           'Express',
    'cloudfront':        'Amazon CloudFront',
    'vercel':            'Vercel',
    'netlify':           'Netlify',
}

POWERED_BY = (
    (re.compile(r'\bphp/?([0-9][0-9.]*)?', re.I), 'PHP'),
    (re.compile(r'\basp\.net\b', re.I), 'ASP.NET'),
    (re.compile(r'\bexpress\b', re.I), 'Express'),
    (re.compile(r'\bnext\.js\s*([0-9][0-9.]*)?', re.I), 'Next.js'),
    (re.compile(r'\bnuxt', re.I), 'Nuxt'),
    (re.compile(r'\bservlet/?([0-9][0-9.]*)?', re.I), 'Java Servlet'),
    (re.compile(r'\bjsp/?([0-9][0-9.]*)?', re.I), 'JSP'),
    (re.compile(r'\bplesk', re.I), 'Plesk'),
    (re.compile(r'\bwordpress\b', re.I), 'WordPress'),
)

PRESENCE: Tuple[Tuple[str, str, float], ...] = (
    ('x-aspnet-version', 'ASP.NET', 0.95),
    ('x-aspnetmvc-version', 'ASP.NET MVC', 0.95),
    ('x-drupal-cache', 'Drupal', 0.9),
    ('x-drupal-dynamic-cache', 'Drupal', 0.9),
    ('x-varnish', 'Varnish', 0.9),
    ('cf-ray', 'Cloudflare', 0.95),
    ('x-amz-cf-id', 'Amazon CloudFront', 0.95),
    ('x-shopify-stage', 'Shopify', 0.95),
    ('x-vercel-id', 'Vercel', 0.95),
    ('x-nf-request-id', 'Netlify', 0.95),
    ('x-nextjs-cache', 'Next.js', 0.9),
    ('x-github-request-id', 'GitHub Pages', 0.8),
    ('x-akamai-transformed', 'Akamai', 0.9),
    ('x-fastly-request-id', 'Fastly', 0.9),
)
"""
Headers whose presence alone shows a technology; versions come from the
value only for the `*-version` headers.
"""

COOKIES: Tuple[Tuple[re.Pattern, str, float], ...] = (
    (re.compile(r'^PHPSESSID$'), 'PHP', 0.7),
    (re.compile(r'^JSESSIONID$'), 'Java Servlet', 0.7),
    (re.compile(r'^ASP\.NET_SessionId$|^\.AspNetCore\.'), 'ASP.NET', 0.8),
    (re.compile(r'^laravel_session$'), 'Laravel', 0.85),
    (re.compile(r'^ci_session$'), 'CodeIgniter', 0.8),
    (re.compile(r'^csrftoken$|^django_language$'), 'Django', 0.6),
    (re.compile(r'^connect\.sid$'), 'Express', 0.7),
    (re.compile(r'^_rails_session$|^_session_id$'), 'Ruby on Rails', 0.6),
    (re.compile(r'^rack\.session$'), 'Rack', 0.7),
    (re.compile(r'^wordpress_|^wp-settings-'), 'WordPress', 0.85),
    (re.compile(r'^__cf_bm$|^__cfduid$|^cf_clearance$'), 'Cloudflare', 0.9),
    (re.compile(r'^AWSALB(CORS)?$|^AWSELB$'), 'AWS Elastic Load Balancing', 0.9),
    (re.compile(r'^SERVERID$'), 'HAProxy', 0.4),
)


def server_products(value: str) -> List[Technology]:
    """
    The products of a `Server` header (`Werkzeug/3.0 Python/3.12`).
    """

    found: List[Technology] = []

    for index, match in enumerate(PRODUCT.finditer(value[:200])):
        token, version = match.group(1), match.group(2)
        known = SERVER_NAMES.get(token.lower())

        if known is None and index > 0:
            continue

        found.append(Technology(known or token, version, 0.9 if known else 0.5, 'server'))

        if len(found) >= 4:
            break

    return found


def powered_by(value: str) -> List[Technology]:
    """
    The technologies of an `X-Powered-By` header.
    """

    found = []

    for pattern, name in POWERED_BY:
        match = pattern.search(value[:200])

        if match:
            version = match.group(1) if match.groups() else None
            found.append(Technology(name, version, 0.9, 'x-powered-by'))

    return found


def cookie_name(header: str) -> str:
    """
    The cookie name of a `Set-Cookie` value.
    """

    return header.split('=', 1)[0].strip()


def detect(headers: Iterable[Sequence[str]]) -> List[Technology]:
    """
    Every technology a response's headers show, each name once (the
    entry with a version and the highest confidence wins).

    Args:
        headers: (name, value) pairs as captured.

    Returns:
        Technologies in first-seen order.
    """

    found: List[Technology] = []

    for pair in headers or []:
        if len(pair) < 2:
            continue

        name, value = str(pair[0]).lower(), str(pair[1])

        if name == 'server':
            found += server_products(value)

        elif name == 'x-powered-by':
            found += powered_by(value)

        elif name == 'set-cookie':
            cookie = cookie_name(value)
            found += [Technology(tech, None, confidence, 'set-cookie') for pattern, tech, confidence in COOKIES if pattern.search(cookie)]

        for header, tech, confidence in PRESENCE:
            if name == header:
                version = value.strip()[:20] if header.endswith('-version') else None
                found.append(Technology(tech, version or None, confidence, header))

    return merged(found)


def merged(found: List[Technology]) -> List[Technology]:
    """
    One entry per technology name.
    """

    best: dict = {}

    for item in found:
        current = best.get(item.name.lower())

        if current is None or (item.version and not current.version) or (bool(item.version) == bool(current.version) and item.confidence > current.confidence):
            best[item.name.lower()] = item

    return list(best.values())
