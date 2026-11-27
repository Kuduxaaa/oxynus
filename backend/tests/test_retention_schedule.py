"""
The retention policy setting and its scheduled enforcement: defaults,
validation, persistence, a run driven directly and the periodic task.
"""

import time

import pytest

from fastapi.testclient import TestClient

from app.config import Settings
from app.runtime import retention as retention_module
from tests.annotations_support import seed_flows, two_vaults
from tests.capture_support import API, days_ago, stored_flows
from tests.test_proxy_intercept import wait_until
from tests.test_proxy_settings import build_client


def test_policy_defaults_validation_and_persistence(settings: Settings) -> None:
    """
    Retention is off with no limits by default; values are bounded; a
    saved policy is loaded when the backend starts again.
    """

    with build_client(settings) as client:
        assert client.get(f'{API}/proxy/retention').json() == {
            'policy': {
                'max_flows':         None,
                'max_body_bytes':    None,
                'max_age_days':      None,
                'include_annotated': False,
                'enabled':           False,
                'interval_minutes':  10,
            },
            'last_run': None,
        }

        assert client.put(f'{API}/proxy/retention', json={'interval_minutes': 0}).status_code == 422
        assert client.put(f'{API}/proxy/retention', json={'max_flows': -5}).status_code == 422
        assert client.put(f'{API}/proxy/retention', json={'keep': True}).status_code == 422

        saved = client.put(f'{API}/proxy/retention', json={'enabled': True, 'max_age_days': 14, 'interval_minutes': 30})

        assert saved.status_code == 200

    with build_client(settings, create_schema=False) as client:
        policy = client.get(f'{API}/proxy/retention').json()['policy']

        assert policy['enabled'] is True and policy['max_age_days'] == 14 and policy['interval_minutes'] == 30


def test_scheduled_run_prunes_every_vault(client: TestClient) -> None:
    """
    One run applies the saved limits to each vault separately and records
    its outcome.
    """

    first, second = two_vaults(client)
    seed_flows(client, first, [{'response_body': b'x' * 4} for _ in range(5)])
    seed_flows(client, second, [{'created_at': days_ago(90)}, {}, {}])

    client.put(f'{API}/proxy/retention', json={'enabled': True, 'max_flows': 2, 'max_age_days': 30})

    run = client.portal.call(client.app.state.container.proxy.retention.run_once)

    assert run.vaults == 2 and run.deleted == 4 and run.bytes == 12 and run.error is None
    assert len(stored_flows(client, first)) == 2 and len(stored_flows(client, second)) == 2

    last = client.get(f'{API}/proxy/retention').json()['last_run']

    assert last['deleted'] == 4 and last['vaults'] == 2


def test_periodic_task_runs_only_while_enabled(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    With a short interval the background task prunes on its own once the
    policy is enabled, and not before.
    """

    monkeypatch.setattr(retention_module, 'MINUTE', 0.05)

    vault_id, _ = two_vaults(client)
    seed_flows(client, vault_id, [{} for _ in range(4)])

    client.put(f'{API}/proxy/retention', json={'enabled': False, 'max_flows': 1, 'interval_minutes': 1})
    time.sleep(0.4)

    assert len(stored_flows(client, vault_id)) == 4

    client.put(f'{API}/proxy/retention', json={'enabled': True, 'max_flows': 1, 'interval_minutes': 1})

    wait_until(lambda: len(stored_flows(client, vault_id)) == 1)

    assert client.get(f'{API}/proxy/retention').json()['last_run']['vaults'] == 2
