"""
Live TLS certificates (`docs/guides/assets.md`, "Collect certificates").

One TLS handshake to a service, with the name as SNI and verification
off so expired, self-signed and mismatched certificates are read too;
nothing is sent after the handshake. The certificate becomes an asset
keyed by its SHA-256 fingerprint, with its subject, issuer, validity and
the names it covers (SANs). The service `uses` it; the names it covers
join the inventory as hosts the certificate `describes`, so a
certificate for `*.example.com, admin.example.com` reveals
`admin.example.com`.
"""

import asyncio
import hashlib
import ssl

from dataclasses import dataclass, field
from typing import List, Optional

from cryptography import x509
from cryptography.x509.oid import NameOID

from app.core.assets.drafts import AssetDraft, Evidence
from app.core.assets.keys import host_draft, service_draft
from app.core.assets.structure import with_parents
from app.core.assets.types import AssetType, RelationKind


TIMEOUT = 6.0

MAX_NAMES = 100


@dataclass
class Certificate:
    """
    What a certificate says.

    Attributes:
        fingerprint: SHA-256 of the DER bytes, lower-case hex.
        subject: Common name of the subject.
        issuer: Common name (or organisation) of the issuer.
        not_before: Start of validity, ISO 8601.
        not_after: End of validity, ISO 8601.
        names: DNS names it covers.
        self_signed: Issuer and subject are the same.
    """

    fingerprint: str
    subject:     str
    issuer:      str
    not_before:  str
    not_after:   str
    names:       List[str] = field(default_factory=list)
    self_signed: bool = False


def first(name: x509.Name, *oids) -> str:
    for oid in oids:
        values = name.get_attributes_for_oid(oid)

        if values:
            return str(values[0].value)

    return ''


def read(der: bytes) -> Certificate:
    """
    The facts of a DER certificate.
    """

    cert = x509.load_der_x509_certificate(der)

    try:
        names = [str(item) for item in cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)]

    except x509.ExtensionNotFound:
        names = []

    subject = first(cert.subject, NameOID.COMMON_NAME)

    return Certificate(
        fingerprint = hashlib.sha256(der).hexdigest(),
        subject     = subject,
        issuer      = first(cert.issuer, NameOID.COMMON_NAME, NameOID.ORGANIZATION_NAME),
        not_before  = cert.not_valid_before_utc.isoformat(),
        not_after   = cert.not_valid_after_utc.isoformat(),
        names       = sorted({name.lower() for name in names + ([subject] if subject and '.' in subject else [])})[:MAX_NAMES],
        self_signed = cert.issuer == cert.subject,
    )


async def fetch(address: str, port: int, server_name: Optional[str]) -> Optional[Certificate]:
    """
    The certificate a service presents, or None when no TLS handshake
    completes.
    """

    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(address, port, ssl=context, server_hostname=server_name), timeout=TIMEOUT)

    except (OSError, TimeoutError, ssl.SSLError):
        return None

    try:
        der = writer.get_extra_info('ssl_object').getpeercert(binary_form=True)

        return read(der) if der else None

    finally:
        writer.close()


def certificate_evidence(host: str, port: int, certificate: Certificate) -> Evidence:
    """
    The certificate, the service presenting it and the names it covers.
    """

    evidence = Evidence()
    origin = host_draft(host)

    if origin is None:
        return evidence

    origin = evidence.add(origin)
    service = evidence.add(service_draft(origin.key, port, 'https'))
    evidence.link(origin, RelationKind.SERVES, service)

    draft = evidence.add(AssetDraft(
        AssetType.CERTIFICATE, certificate.fingerprint, f'{certificate.subject or certificate.fingerprint[:16]} · {certificate.issuer}'.strip(' ·'),
        attributes = {
            'subject':     certificate.subject,
            'issuer':      certificate.issuer,
            'not_before':  certificate.not_before,
            'not_after':   certificate.not_after,
            'names':       certificate.names,
            'self_signed': certificate.self_signed,
        },
    ))
    evidence.link(service, RelationKind.USES, draft)

    for name in certificate.names:
        if name.startswith('*.'):
            name = name[2:]

        named = host_draft(name)

        if named is None:
            continue

        evidence.merge(with_parents(named))
        evidence.link(draft, RelationKind.DESCRIBES, evidence.add(named), 0.8)

    return evidence
