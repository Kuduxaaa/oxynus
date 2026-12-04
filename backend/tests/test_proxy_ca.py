"""
The interception CA: its status (fingerprint, validity, renewal advice)
and regenerating it from the interface.
"""

import datetime

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from app.core.proxy.ca_store import ca_info


def old_ca(days: int = 3650, with_ski: bool = False) -> x509.Certificate:
    """
    A CA certificate like an older version made, without a Subject Key
    Identifier unless asked.
    """

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.datetime.now(datetime.timezone.utc)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'PhProxy CA')])
    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
    )

    if with_ski:
        builder = builder.add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)

    return builder.sign(key, hashes.SHA256())


def test_info_flags_a_ca_without_key_identifier_or_close_to_expiry() -> None:
    """
    A CA without a Subject Key Identifier, an expiring one and an expired
    one are flagged; a current one is not.
    """

    assert 'Subject Key Identifier' in (ca_info(old_ca()).renew or '')
    assert ca_info(old_ca(days=10, with_ski=True)).renew.startswith('Expires in')
    assert ca_info(old_ca(days=10, with_ski=True), now=datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=20)).renew == 'Expired'

    current = ca_info(old_ca(with_ski=True))

    assert current.renew is None
    assert current.has_key_identifier is True
    assert len(current.fingerprint.split(':')) == 32


def test_regenerate_replaces_the_ca_and_signs_new_sites_with_it(client: TestClient) -> None:
    """
    The current CA needs no renewal; regenerating changes the fingerprint
    and the downloadable certificate, and new site certificates chain to
    the new CA.
    """

    before = client.get('/api/v1/proxy/ca').json()

    assert before['renew'] is None
    assert before['subject'] == 'PhProxy CA'

    old_pem = client.get('/api/v1/proxy/ca.pem').content
    after = client.post('/api/v1/proxy/ca/regenerate')

    assert after.status_code == 200, after.text
    assert after.json()['fingerprint'] != before['fingerprint']
    assert client.get('/api/v1/proxy/ca').json()['fingerprint'] == after.json()['fingerprint']

    new_pem = client.get('/api/v1/proxy/ca.pem').content

    assert new_pem != old_pem

    ca = x509.load_pem_x509_certificate(new_pem)
    leaf_pem, _key = client.app.state.container.proxy.certs.generate_cert('example.com')
    leaf = x509.load_pem_x509_certificate(leaf_pem)

    leaf.verify_directly_issued_by(ca)


def test_regenerate_is_refused_to_agents(client: TestClient) -> None:
    """
    A request carrying an agent's credentials cannot replace the CA.
    """

    refused = client.post('/api/v1/proxy/ca/regenerate', headers={'Authorization': 'Bearer phx_agent'})

    assert refused.status_code in (401, 403)
