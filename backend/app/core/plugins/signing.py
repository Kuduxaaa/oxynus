"""
Signed plugin packages (`docs/plugins/signing.md`).

A publisher signs the SHA-256 digest of a package archive with an
Ed25519 key and ships the signature next to the zip (`<package>.sig`,
base64). The user decides which publishers to trust by adding their
public keys; a package is "signed by" a publisher only when its
signature verifies against that publisher's key over the exact archive
being installed. The signed message carries a fixed context so a
signature made for anything else cannot be replayed as a plugin
signature. `python -m scripts.plugin_sign` makes keys and signatures.
"""

import base64
import binascii
import hashlib

from typing import Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


CONTEXT = b'phantom-plugin-signature-v1\n'
MAX_SIGNATURE = 200


class SigningError(ValueError):
    """
    A key or signature is malformed; the message says why.
    """


def message(digest: str) -> bytes:
    """
    What is signed: the context and the archive's hex digest.
    """

    return CONTEXT + digest.lower().encode('ascii')


def _raw(text: str, size: int, what: str) -> bytes:
    try:
        raw = base64.b64decode(text.strip(), validate=True)

    except (binascii.Error, ValueError):
        raise SigningError(f'The {what} is not base64') from None

    if len(raw) != size:
        raise SigningError(f'The {what} must be {size} bytes')

    return raw


def public_key(text: str) -> Ed25519PublicKey:
    """
    A publisher key from its base64 form.

    Raises:
        SigningError: Not a 32-byte Ed25519 public key.
    """

    return Ed25519PublicKey.from_public_bytes(_raw(text, 32, 'public key'))


def fingerprint(text: str) -> str:
    """
    A short, stable name for a public key: 16 hex characters of its
    SHA-256, shown so a key can be compared with the publisher's.
    """

    return hashlib.sha256(_raw(text, 32, 'public key')).hexdigest()[:16]


def verify(public: str, signature: str, digest: str) -> bool:
    """
    Whether a signature is the publisher's over this archive digest.
    """

    try:
        public_key(public).verify(_raw(signature, 64, 'signature'), message(digest))

    except (SigningError, InvalidSignature):
        return False

    return True


def generate() -> Tuple[str, str]:
    """
    A new key pair as base64: (private seed, public key).
    """

    private = Ed25519PrivateKey.generate()
    seed = private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

    return base64.b64encode(seed).decode('ascii'), base64.b64encode(public).decode('ascii')


def sign(private: str, digest: str) -> str:
    """
    The base64 signature of an archive digest with a private seed.
    """

    key = Ed25519PrivateKey.from_private_bytes(_raw(private, 32, 'private key'))

    return base64.b64encode(key.sign(message(digest))).decode('ascii')


def signature_text(data: Optional[bytes]) -> Optional[str]:
    """
    The signature file's text, or None when there is none.

    Raises:
        SigningError: The file is too large or not text.
    """

    if not data:
        return None

    if len(data) > MAX_SIGNATURE:
        raise SigningError('A signature file holds one base64 signature')

    try:
        return data.decode('ascii').strip()

    except UnicodeDecodeError:
        raise SigningError('The signature file is not text') from None
