"""
Storage of the interception root CA.

The CA lives in one directory (`~/.ph-proxy` by default): `ca.pem` is the
public certificate users install in their browser, `ca-key.pem` the private
key. The key is written atomically with mode 0600 and the directory is kept
at 0700 on POSIX; an existing key or directory with wider permissions is
tightened when loaded. Only `ca.pem` is ever served or exported.

The key is not encrypted at rest. Encrypting it with a key held by the same
process (an environment variable or a file next to it) would not protect it
from anyone who can read the CA directory, and would break the standalone
proxy (`make proxy`), which runs without the workstation's settings. Protection
therefore relies on file permissions; see `app.core.secure_files` for the
Windows behaviour.

`ca_info` describes the CA for the interface: its fingerprint, validity
and whether it should be replaced (created by an older version without a
Subject Key Identifier, which strict verifiers reject, or close to
expiry). `write_ca` replaces both files when the user regenerates it.
"""

import base64
import datetime
import hashlib
import logging
import os

from dataclasses import dataclass
from typing import Optional, Tuple

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from app.core.secure_files import PRIVATE_FILE_MODE, ensure_private_dir, tighten, write_private_file


logger = logging.getLogger('ph-proxy.certs')

CA_DIR = os.path.join(os.path.expanduser('~'), '.ph-proxy')

CA_CERT_FILE = 'ca.pem'
CA_KEY_FILE  = 'ca-key.pem'

CA_VALIDITY_DAYS = 3650

RENEW_BEFORE = datetime.timedelta(days=30)

CLOCK_SKEW = datetime.timedelta(days=1)
"""
Certificates start a day early, so a client whose clock is behind (a
phone, a VM, WSL) does not refuse a certificate issued a moment ago.
"""


def load_or_create_ca(ca_dir: str) -> Tuple[rsa.RSAPrivateKey, x509.Certificate]:
    """
    Load the CA from a directory, creating it on first use.

    Args:
        ca_dir: CA directory.

    Returns:
        CA private key and certificate.
    """

    ensure_private_dir(ca_dir)

    cert_path = os.path.join(ca_dir, CA_CERT_FILE)
    key_path = os.path.join(ca_dir, CA_KEY_FILE)

    if os.path.exists(cert_path) and os.path.exists(key_path):
        logger.info('Loading CA from %s', ca_dir)
        tighten(key_path, PRIVATE_FILE_MODE)

        with open(key_path, 'rb') as handle:
            key = serialization.load_pem_private_key(handle.read(), password=None)

        with open(cert_path, 'rb') as handle:
            cert = x509.load_pem_x509_certificate(handle.read())

        return key, cert

    logger.info('Generating new CA in %s', ca_dir)

    key, cert = generate_ca()
    write_ca(ca_dir, key, cert)

    return key, cert


def write_ca(ca_dir: str, key: rsa.RSAPrivateKey, cert: x509.Certificate) -> None:
    """
    Write a CA's private key (0600, atomically) and public certificate.

    Args:
        ca_dir: CA directory.
        key: Private key.
        cert: Certificate.
    """

    ensure_private_dir(ca_dir)

    write_private_file(os.path.join(ca_dir, CA_KEY_FILE), key.private_bytes(
        encoding             = serialization.Encoding.PEM,
        format               = serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm = serialization.NoEncryption(),
    ))

    temporary = os.path.join(ca_dir, f'{CA_CERT_FILE}.tmp')

    with open(temporary, 'wb') as handle:
        handle.write(cert.public_bytes(serialization.Encoding.PEM))

    os.replace(temporary, os.path.join(ca_dir, CA_CERT_FILE))


@dataclass(frozen=True)
class CaInfo:
    """
    What the interface shows about the CA.

    Attributes:
        subject: Common name.
        fingerprint: SHA-256 of the certificate, colon-separated hex.
        not_before: Start of validity.
        not_after: End of validity.
        has_key_identifier: The certificate carries a Subject Key
            Identifier.
        renew: Why the CA should be regenerated, or None.
    """

    subject:            str
    fingerprint:        str
    not_before:         datetime.datetime
    not_after:          datetime.datetime
    has_key_identifier: bool
    renew:              Optional[str]


def ca_info(cert: x509.Certificate, now: Optional[datetime.datetime] = None) -> CaInfo:
    """
    Describe a CA certificate and whether it should be replaced.
    """

    now = now or datetime.datetime.now(datetime.timezone.utc)

    try:
        cert.extensions.get_extension_for_class(x509.SubjectKeyIdentifier)
        has_ski = True

    except x509.ExtensionNotFound:
        has_ski = False

    names = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    expires = cert.not_valid_after_utc
    renew = None

    if not has_ski:
        renew = 'Created by an older version without a Subject Key Identifier; strict clients (Python 3.13 and later) refuse its certificates'

    elif expires <= now:
        renew = 'Expired'

    elif expires - now <= RENEW_BEFORE:
        renew = f'Expires in {(expires - now).days} days'

    return CaInfo(
        subject            = str(names[0].value) if names else '',
        fingerprint        = cert.fingerprint(hashes.SHA256()).hex(':').upper(),
        not_before         = cert.not_valid_before_utc,
        not_after          = expires,
        has_key_identifier = has_ski,
        renew              = renew,
    )


def generate_ca() -> Tuple[rsa.RSAPrivateKey, x509.Certificate]:
    """
    Generate a new self-signed root CA.

    Returns:
        Private key and certificate, valid for ten years.
    """

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    now = datetime.datetime.now(datetime.timezone.utc)

    name = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, 'PhProxy CA'),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'Phantom Framework'),
    ])

    usage = x509.KeyUsage(
        digital_signature  = True,
        key_cert_sign      = True,
        crl_sign           = True,
        content_commitment = False,
        key_encipherment   = False,
        data_encipherment  = False,
        key_agreement      = False,
        encipher_only      = False,
        decipher_only      = False,
    )

    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - CLOCK_SKEW)
        .not_valid_after(now + datetime.timedelta(days=CA_VALIDITY_DAYS))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(usage, critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(key, hashes.SHA256())
    )

    return key, cert


LEAF_KEY_FILE = 'leaf-key.pem'


def load_or_create_leaf_key(ca_dir: str) -> rsa.RSAPrivateKey:
    """
    The one private key of every per-host certificate, created once and
    kept next to the CA (owner-only). One key makes the certificates
    cheap to issue and gives them a single public key fingerprint, which
    Phantom's research browser accepts by pin (`spki_pin`) instead of a
    CA installed in the system.

    Args:
        ca_dir: The CA directory.

    Returns:
        The leaf key.
    """

    path = os.path.join(ca_dir, LEAF_KEY_FILE)

    if os.path.exists(path):
        tighten(path, PRIVATE_FILE_MODE)

        with open(path, 'rb') as handle:
            return serialization.load_pem_private_key(handle.read(), password=None)

    ensure_private_dir(ca_dir)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    write_private_file(path, key.private_bytes(
        encoding             = serialization.Encoding.PEM,
        format               = serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm = serialization.NoEncryption(),
    ))

    return key


def spki_pin(key: rsa.RSAPrivateKey) -> str:
    """
    Base64 SHA-256 of a key's SubjectPublicKeyInfo, as Chrome's
    `--ignore-certificate-errors-spki-list` takes it.
    """

    info = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)

    return base64.b64encode(hashlib.sha256(info).digest()).decode('ascii')
