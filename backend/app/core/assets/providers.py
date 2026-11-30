"""
Passive data providers (`docs/guides/assets.md`, "Passive providers"):
third-party records about names you are allowed to research, read
without touching the target.

- `crtsh`: certificate transparency logs at crt.sh; names on issued
  certificates for a domain and below it. No account.
- `securitytrails`: the SecurityTrails subdomain list for a domain; needs
  your API key.

Each adapter only builds the request and reads the answer; the service
sends it, attributes every result to the provider, and enforces the
daily quota. Pure functions.
"""

import json

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import quote


MAX_NAMES = 2_000


@dataclass(frozen=True)
class Provider:
    """
    One provider: its name, whether it needs a key, how to ask for a
    domain, and how to read the answer into host names.
    """

    name:        str
    title:       str
    needs_key:   bool
    daily_limit: int
    request:     Callable[[str, Optional[str]], Tuple[str, Dict[str, str]]]
    names:       Callable[[str, str], List[str]]


def clean(domain: str, candidates: List[str]) -> List[str]:
    """
    Lower-cased names at or below `domain`, wildcards stripped, each
    once, bounded.
    """

    found: List[str] = []
    seen = set()

    for candidate in candidates:
        for name in str(candidate).lower().split('\n'):
            name = name.strip().lstrip('*.').rstrip('.')

            if name and (name == domain or name.endswith(f'.{domain}')) and name not in seen and ' ' not in name:
                seen.add(name)
                found.append(name)

                if len(found) >= MAX_NAMES:
                    return found

    return found


def crtsh_request(domain: str, _key: Optional[str]) -> Tuple[str, Dict[str, str]]:
    return f'https://crt.sh/?q={quote("%." + domain)}&output=json', {'Accept': 'application/json'}


def crtsh_names(domain: str, body: str) -> List[str]:
    rows = json.loads(body or '[]')

    if not isinstance(rows, list):
        raise ValueError('crt.sh answered something other than a list')

    return clean(domain, [row.get('name_value') or row.get('common_name') or '' for row in rows if isinstance(row, dict)])


def securitytrails_request(domain: str, key: Optional[str]) -> Tuple[str, Dict[str, str]]:
    return f'https://api.securitytrails.com/v1/domain/{quote(domain)}/subdomains', {'Accept': 'application/json', 'APIKEY': key or ''}


def securitytrails_names(domain: str, body: str) -> List[str]:
    data = json.loads(body or '{}')

    if not isinstance(data, dict) or not isinstance(data.get('subdomains'), list):
        raise ValueError('SecurityTrails answered without a subdomain list')

    return clean(domain, [f'{label}.{domain}' for label in data['subdomains'] if isinstance(label, str)])


PROVIDERS: Dict[str, Provider] = {
    'crtsh': Provider('crtsh', 'Certificate transparency (crt.sh)', False, 50, crtsh_request, crtsh_names),
    'securitytrails': Provider('securitytrails', 'SecurityTrails', True, 50, securitytrails_request, securitytrails_names),
}
