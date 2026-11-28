"""
Local personal access tokens (`docs/agents/authentication.md`).

A token reads `phm_pat_<lookup>_<secret>`: `lookup` is 12 random base32
characters that identify the row, `secret` is 32 random bytes in
base64url. Only the lookup and `HMAC-SHA256(pepper, secret)` are stored;
the pepper is derived with HKDF from the configuration key, so a copy of
the database alone cannot be used to test guesses.

Verification compares digests with `hmac.compare_digest`, and computes a
digest against a dummy value when the lookup does not exist, so timing
does not reveal which lookups exist. These are not OAuth tokens and are
never called that.
"""

import base64
import hashlib
import hmac
import secrets

from dataclasses import dataclass
from typing import Optional

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


PREFIX = 'phm_pat_'

LOOKUP_ALPHABET = 'abcdefghijklmnopqrstuvwxyz234567'

LOOKUP_LENGTH = 12

SECRET_BYTES = 32

SECRET_LENGTH = 43

PEPPER_INFO = b'phantom-pat'

DUMMY_DIGEST = '0' * 64


@dataclass(frozen=True)
class IssuedToken:
    """
    A freshly generated token; `plaintext` is shown to the user once.

    Attributes:
        lookup: Row identifier, stored.
        digest: Keyed hash of the secret, stored.
        plaintext: The complete token, never stored.
    """

    lookup:    str
    digest:    str
    plaintext: str

    @property
    def label(self) -> str:
        """
        Non-secret form for logs and lists.
        """

        return label(self.lookup)


@dataclass(frozen=True)
class PresentedToken:
    """
    A token as a client presented it, split into its parts.

    Attributes:
        lookup: Row identifier.
        secret: Secret part.
    """

    lookup: str
    secret: str


def label(lookup: str) -> str:
    """
    The non-secret prefix shown in lists and logs.
    """

    return f'{PREFIX}{lookup}…'


def derive_pepper(config_key: bytes) -> bytes:
    """
    The HMAC key for token digests, derived from the configuration key.

    Args:
        config_key: Fernet key (urlsafe base64 text as bytes).

    Returns:
        32-byte pepper.
    """

    material = base64.urlsafe_b64decode(config_key.strip())

    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=PEPPER_INFO).derive(material)


def digest(pepper: bytes, secret: str) -> str:
    """
    Keyed hash of a token secret.
    """

    return hmac.new(pepper, secret.encode('ascii', errors='replace'), hashlib.sha256).hexdigest()


def issue(pepper: bytes) -> IssuedToken:
    """
    Generate a new token.

    Args:
        pepper: HMAC key from `derive_pepper`.

    Returns:
        The token parts and its plaintext.
    """

    lookup = ''.join(secrets.choice(LOOKUP_ALPHABET) for _ in range(LOOKUP_LENGTH))
    secret = base64.urlsafe_b64encode(secrets.token_bytes(SECRET_BYTES)).rstrip(b'=').decode('ascii')

    return IssuedToken(lookup=lookup, digest=digest(pepper, secret), plaintext=f'{PREFIX}{lookup}_{secret}')


def parse(value: Optional[str]) -> Optional[PresentedToken]:
    """
    Split a presented token, or None when it is not a Phantom token.

    Args:
        value: Bearer credential from the request.

    Returns:
        The parts, or None for anything malformed.
    """

    if not value or not value.startswith(PREFIX):
        return None

    body = value[len(PREFIX):]
    lookup, separator, secret = body[:LOOKUP_LENGTH], body[LOOKUP_LENGTH:LOOKUP_LENGTH + 1], body[LOOKUP_LENGTH + 1:]

    if separator != '_' or len(secret) != SECRET_LENGTH or any(char not in LOOKUP_ALPHABET for char in lookup):
        return None

    return PresentedToken(lookup=lookup, secret=secret)


def verify(pepper: bytes, stored: Optional[str], secret: str) -> bool:
    """
    Compare a secret with a stored digest in constant time.

    When no row matched the lookup (`stored` None) a digest is still
    computed and compared, so a miss takes as long as a wrong secret.

    Args:
        pepper: HMAC key.
        stored: Stored digest, or None on a lookup miss.
        secret: Presented secret.

    Returns:
        True only for a stored digest that matches.
    """

    computed = digest(pepper, secret)
    matched = hmac.compare_digest(computed, stored if stored is not None else DUMMY_DIGEST)

    return matched and stored is not None
