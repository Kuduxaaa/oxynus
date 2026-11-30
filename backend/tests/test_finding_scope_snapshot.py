"""
A finding keeps the vault scope in effect when it was recorded: the
policy version, the rules, and whether its URL was in scope then; a
later scope change does not rewrite it. Imported findings keep it too.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import target, vault_url


def test_findings_keep_the_scope_they_were_recorded_under(client: TestClient, vault: dict) -> None:
    host = target(client, vault['id'], '127.0.0.1')
    base = f'{vault_url(vault["id"])}/findings'

    inside = client.post(base, json={'target_id': host['id'], 'title': 'In', 'affected_url': 'http://127.0.0.1/a'}).json()
    outside = client.post(base, json={'target_id': host['id'], 'title': 'Out', 'affected_url': 'http://elsewhere.test/'}).json()
    bare = client.post(base, json={'target_id': host['id'], 'title': 'No URL'}).json()

    assert (inside['scope_in'], outside['scope_in'], bare['scope_in']) == (True, False, None)
    assert isinstance(inside['scope_version'], int) and '127.0.0.1' in inside['scope_rules']['in']

    client.patch(vault_url(vault['id']), json={'scope_rules': {'in': ['127.0.0.1', 'elsewhere.test'], 'out': []}})

    assert client.get(f'{base}/{outside["id"]}').json()['scope_in'] is False

    imported = client.post(f'{base}/import', json={'format': 'csv', 'content': 'title,target,affected_url\nLater,127.0.0.1,http://elsewhere.test/x\n', 'dry_run': False}).json()

    assert imported['created'] == 1

    later = {row['title']: row for row in client.get(base).json()}['Later']

    assert later['scope_in'] is True and later['scope_version'] > inside['scope_version']
