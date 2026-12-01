"""
Signed plugins: a package signed by a trusted publisher installs as
signed by them; a signature over other bytes or from an untrusted key
is refused; with signatures required, unsigned packages are refused;
a signed plugin's update must come from the same publisher.
"""

import hashlib

from fastapi.testclient import TestClient

from app.core.plugins.signing import fingerprint, generate, sign, verify
from tests.agent_support import bearer, issue_token
from tests.plugins_support import API, manifest, package


def install(client: TestClient, data: bytes, signature: str = None):
    files = {'file': ('plugin.zip', data, 'application/zip')}

    if signature is not None:
        files['signature'] = ('plugin.zip.sig', signature.encode('ascii'), 'text/plain')

    return client.post(API, files=files)


def signed(data: bytes, private: str) -> str:
    return sign(private, hashlib.sha256(data).hexdigest())


def trust(client: TestClient, name: str, public: str) -> dict:
    response = client.post(f'{API}/publishers', json={'name': name, 'public_key': public})

    assert response.status_code == 201, response.text

    return response.json()


def test_the_signature_covers_the_exact_archive() -> None:
    private, public = generate()
    digest = hashlib.sha256(b'archive').hexdigest()
    signature = sign(private, digest)

    assert verify(public, signature, digest)
    assert not verify(public, signature, hashlib.sha256(b'archive!').hexdigest())
    assert not verify(generate()[1], signature, digest)
    assert not verify(public, 'not base64!', digest) and len(fingerprint(public)) == 16


def test_a_trusted_signature_installs_as_signed(client: TestClient) -> None:
    private, public = generate()
    publisher = trust(client, 'Acme Security', public)
    data = package()

    assert publisher['fingerprint'] == fingerprint(public)
    assert client.post(f'{API}/publishers', json={'name': 'Again', 'public_key': public}).status_code == 409

    tampered = install(client, package(source='def export(request):\n    return {"content": "x"}\n'), signed(data, private))

    assert tampered.status_code == 422 and 'does not match' in tampered.json()['error']['message']

    plugin = install(client, data, signed(data, private))

    assert plugin.status_code == 201, plugin.text
    assert plugin.json()['signed_by'] == 'Acme Security' and plugin.json()['signer_key'] == fingerprint(public)


def test_unsigned_packages_are_refused_when_signatures_are_required(client: TestClient) -> None:
    assert client.get(f'{API}/policy').json() == {'require_signed': False}
    assert install(client, package()).json()['signed_by'] is None

    client.put(f'{API}/policy', json={'require_signed': True})
    refused = install(client, package(manifest(id='other')))

    assert refused.status_code == 422 and 'Only signed plugins' in refused.json()['error']['message']


def test_an_update_must_come_from_the_same_publisher(client: TestClient) -> None:
    acme_private, acme_public = generate()
    other_private, other_public = generate()
    trust(client, 'Acme', acme_public)
    trust(client, 'Other', other_public)

    first = package()
    assert install(client, first, signed(first, acme_private)).status_code == 201

    update = package(manifest(version='1.1.0'))
    unsigned = install(client, update)
    hijack = install(client, update, signed(update, other_private))

    assert unsigned.status_code == 409 and 'same publisher' in unsigned.json()['error']['message']
    assert hijack.status_code == 409
    assert install(client, update, signed(update, acme_private)).json()['version'] == '1.1.0'


def test_removing_a_publisher_and_agents_are_refused(client: TestClient) -> None:
    _, public = generate()
    publisher = trust(client, 'Acme', public)
    token, _ = issue_token(client, preset='full_access')

    assert client.get(f'{API}/publishers', headers=bearer(token)).status_code == 403
    assert client.put(f'{API}/policy', json={'require_signed': False}, headers=bearer(token)).status_code == 403
    assert client.post(f'{API}/publishers', json={'name': 'x', 'public_key': 'AAAA' * 11}).status_code == 422
    assert client.delete(f'{API}/publishers/{publisher["id"]}').status_code == 204
    assert client.get(f'{API}/publishers').json() == []


def test_the_signing_script_makes_keys_and_signatures_phantom_accepts(client: TestClient, tmp_path) -> None:
    from scripts.plugin_sign import main

    key = tmp_path / 'publisher.key'
    archive = tmp_path / 'sample.zip'
    archive.write_bytes(package())

    assert main(['keygen', str(key)]) == 0 and main(['keygen', str(key)]) == 1
    assert main(['sign', str(archive), str(key)]) == 0

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    import base64

    seed = base64.b64decode(key.read_text().strip())
    public = base64.b64encode(Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
    trust(client, 'Me', public)

    response = install(client, archive.read_bytes(), (tmp_path / 'sample.zip.sig').read_text().strip())

    assert response.status_code == 201 and response.json()['signed_by'] == 'Me'
