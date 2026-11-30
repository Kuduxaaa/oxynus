"""
Asset change history: a known host that resolves to a new address, and
a service whose product or version changes, are recorded in the asset's
history with what they were before.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import vault_url


def nmap(address: str, product: str) -> str:
    return f"""<?xml version="1.0"?>
<nmaprun><host><status state="up"/><address addr="{address}" addrtype="ipv4"/>
<ports><port protocol="tcp" portid="443"><state state="open"/><service name="https" product="nginx" version="{product}"/></port></ports>
</host></nmaprun>"""


def history(client: TestClient, vault_id: int, kind: str, value: str) -> list:
    base = f'{vault_url(vault_id)}/assets'
    rows = client.get(base, params={'type': kind, 'search': value, 'review': ['discovered', 'accepted', 'ignored']}).json()['items']
    row = next(item for item in rows if item['value'].startswith(value))

    return client.get(f'{base}/{row["id"]}').json()['history']


def imported(client: TestClient, vault_id: int, format: str, content: str) -> None:
    response = client.post(f'{vault_url(vault_id)}/assets/import', json={'format': format, 'content': content, 'dry_run': False})

    assert response.status_code == 200, response.text


def test_dns_and_service_changes_are_recorded(client: TestClient, vault: dict) -> None:
    imported(client, vault['id'], 'dns', 'api.acme.test. IN A 10.0.0.5\n')
    imported(client, vault['id'], 'dns', 'api.acme.test. IN A 10.0.0.9\n')

    changes = [event['details'] for event in history(client, vault['id'], 'subdomain', 'api.acme.test') if event['kind'] == 'changed']

    assert changes and changes[0]['field'] == 'resolves_to' and changes[0]['current'] == '10.0.0.9'

    imported(client, vault['id'], 'nmap', nmap('10.0.0.5', '1.24'))
    imported(client, vault['id'], 'nmap', nmap('10.0.0.5', '1.25'))

    service = [event['details'] for event in history(client, vault['id'], 'service', '10.0.0.5:443') if event['kind'] == 'changed']

    assert service and (service[0]['previous'], service[0]['current']) == ('nginx 1.24', 'nginx 1.25')
