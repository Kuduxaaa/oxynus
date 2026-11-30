"""
Per-engagement data policy: a vault keeps its history for its own number
of days (annotated flows and finding evidence stay), secure deletion
overwrites stored contents before removing them, the policy is user
only, and retention never removes evidence flows.
"""


from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import update

from app.core.files.storage import SECURE_MARKER, shred
from app.models import ProxyFlow
from tests.agent_support import issue_token
from tests.annotations_support import seed_flows, target, vault_url


def age(client: TestClient, ids: list, days: int) -> None:
    async def run() -> None:
        async with client.app.state.container.session_factory() as session:
            await session.execute(update(ProxyFlow).where(ProxyFlow.id.in_(ids)).values(created_at=datetime.now(timezone.utc) - timedelta(days=days)))
            await session.commit()

    client.portal.call(run)


def test_vault_retention_keeps_evidence(client: TestClient, vault: dict) -> None:
    host = target(client, vault['id'], '127.0.0.1')
    flows = seed_flows(client, vault['id'], [{'host': '127.0.0.1', 'path': f'/p{index}'} for index in range(3)])
    finding = client.post(f'{vault_url(vault["id"])}/findings', json={'title': 'Evidence', 'severity': 'low', 'target_id': host['id']}).json()

    client.post(f'{vault_url(vault["id"])}/findings/{finding["id"]}/requests', json={'flow_id': flows[0]})
    age(client, flows[:2], 40)

    saved = client.put(f'{vault_url(vault["id"])}/data-policy', json={'flow_days': 30, 'secure_delete': True})

    assert saved.status_code == 200, saved.text
    assert client.get(f'{vault_url(vault["id"])}/data-policy').json() == {'flow_days': 30, 'secure_delete': True}

    remaining = {flow_id for flow_id in flows if client.get(f'{vault_url(vault["id"])}/flows/{flow_id}').status_code == 200}

    assert remaining == {flows[0], flows[2]}

    storage = client.app.state.container.files.storage

    assert storage.secure(vault['id']) and (storage.vault_dir(vault['id']) / SECURE_MARKER).exists()

    client.put(f'{vault_url(vault["id"])}/data-policy', json={})

    assert not storage.secure(vault['id'])

    token, _ = issue_token(client, preset='full_access')

    assert client.put(f'{vault_url(vault["id"])}/data-policy', json={'flow_days': 1}, headers={'Authorization': f'Bearer {token}'}).status_code in (401, 403)


def test_shred_overwrites_before_removing(tmp_path: Path) -> None:
    path = tmp_path / 'secret.bin'
    path.write_bytes(b'A' * 5000)
    seen = []

    original = open

    def spy(file, mode='r', *args, **kwargs):
        handle = original(file, mode, *args, **kwargs)

        if 'r+' in mode:
            seen.append(file)

        return handle

    import builtins

    builtins.open = spy

    try:
        shred(path)
    finally:
        builtins.open = original

    assert seen == [path] and not path.exists()
