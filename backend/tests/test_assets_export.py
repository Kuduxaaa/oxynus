"""
Inventory exports: JSON and CSV of the filtered assets under the export
redaction policy, with formula-safe CSV cells.
"""

import csv
import io

from fastapi.testclient import TestClient

from tests.assets_support import assets_url, create, scoped_vault, shop_flows, sync
from tests.har_support import set_export
from tests.websocket_support import TOKEN


def test_json_export_follows_the_filter_and_redacts(client: TestClient) -> None:
    """
    The filter selects what is exported; credentials are masked under
    the default policy and kept when the policy reveals them.
    """

    vault_id = scoped_vault(client)
    shop_flows(client, vault_id)
    sync(client, vault_id)
    create(client, vault_id, type='domain', value='vault.shop.test', custom_fields={'auth': f'Bearer {TOKEN}'})

    response = client.get(f'{assets_url(vault_id)}/export', params={'type': 'subdomain'})
    document = response.json()

    assert response.status_code == 200 and response.headers['x-phantom-redacted'] == 'true'
    assert document['count'] == 2 == int(response.headers['x-phantom-entries']) and {item['type'] for item in document['assets']} == {'subdomain'}
    assert TOKEN not in response.text and 'attachment; filename="assets-' in response.headers['content-disposition']

    set_export(client, 'reveal')

    assert TOKEN in client.get(f'{assets_url(vault_id)}/export', params={'search': 'vault'}).text


def test_csv_export_is_formula_safe_and_ask_needs_a_choice(client: TestClient) -> None:
    """
    CSV has a header and one row per asset, a leading `=` is neutralised;
    an `ask` policy refuses until the request chooses.
    """

    vault_id = scoped_vault(client)
    create(client, vault_id, type='technology', value='=HYPERLINK("x")')
    response = client.get(f'{assets_url(vault_id)}/export', params={'format': 'csv'})
    rows = list(csv.reader(io.StringIO(response.text)))

    assert response.headers['content-type'].startswith('text/csv') and rows[0][:3] == ['id', 'type', 'value']
    assert rows[1][2].startswith("'=") and len(rows) == 2

    set_export(client, 'ask')

    assert client.get(f'{assets_url(vault_id)}/export').status_code == 409
    assert client.get(f'{assets_url(vault_id)}/export', params={'reveal': 'false'}).headers['x-phantom-redacted'] == 'true'
