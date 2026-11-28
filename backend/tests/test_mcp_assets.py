"""
The asset MCP tools: agents read the inventory redacted, propose assets
into the review queue, sync and preview imports; review, custom fields,
applying imports and deletion stay with the user.
"""

import json

import pytest

from fastapi.testclient import TestClient

from app.core.exceptions import PermissionDeniedError
from app.core.redaction import agent_call
from app.schemas.assets import AssetUpdate, BulkReview, ImportRequest
from app.services.assets import AssetServices
from tests.assets_support import assets_url, by_key, detail, scoped_vault, shop_flows, sync
from tests.comparer_support import call
from tests.test_mcp import EXPECTED_TOOLS, tool, tool_error
from tests.websocket_support import TOKEN


def test_agents_read_the_inventory_redacted(client: TestClient) -> None:
    """
    list, search, get and graph mask a credential in an endpoint path
    and custom fields; the stored values are unchanged.
    """

    vault_id = scoped_vault(client)
    shop_flows(client, vault_id)
    call(client, 'POST', assets_url(vault_id), 201, type='endpoint', value='GET https://api.shop.test/hook?x=1', custom_fields={'auth': f'Bearer {TOKEN}'})
    call(client, 'POST', assets_url(vault_id), 201, type='endpoint', value=f'GET https://api.shop.test/reset/{TOKEN}')
    synced = tool(client, 'asset_sync', vault_id=vault_id)

    listed = tool(client, 'asset_list', vault_id=vault_id, types=['endpoint'])
    found = tool(client, 'asset_search', vault_id=vault_id, query='hook')
    hook = found['items'][0]
    fetched = tool(client, 'asset_get', vault_id=vault_id, asset_id=hook['id'])
    domain = by_key(client, vault_id)['domain shop.test']['id']
    graph = tool(client, 'asset_graph', vault_id=vault_id, focus=domain, depth=2)
    outputs = json.dumps([listed, found, fetched, graph])

    assert synced['flows_read'] == 7 and listed['redacted'] is True and graph['redacted'] is True
    assert TOKEN not in outputs and listed['total'] == 6 and found['total'] == 1
    assert fetched['custom_fields']['auth'] != f'Bearer {TOKEN}' and fetched['links']['flows'] == 0
    assert TOKEN in detail(client, vault_id, hook['id'])['custom_fields']['auth']


def test_agents_propose_but_never_decide(client: TestClient) -> None:
    """
    asset_create stores `discovered` with actor and source `agent` and
    keeps the review of an existing asset; review, custom fields and
    deletion are refused for agents and not exposed as tools.
    """

    vault_id = scoped_vault(client)
    proposed = tool(client, 'asset_create', vault_id=vault_id, type='subdomain', value='staging.shop.test')
    accepted = call(client, 'POST', assets_url(vault_id), 201, type='subdomain', value='www.shop.test')
    again = tool(client, 'asset_create', vault_id=vault_id, type='subdomain', value='WWW.shop.test.')
    invalid = tool_error(client, 'asset_create', vault_id=vault_id, type='service', value='no-port')

    assert proposed['review'] == 'discovered' and proposed['actor'] == 'agent' and proposed['sources']['agent']['count'] == 1
    assert again['id'] == accepted['id'] and again['review'] == 'accepted' and set(again['sources']) == {'manual', 'agent'}
    assert invalid['code'] == 'invalid_value'
    assert {name for name in EXPECTED_TOOLS if name.startswith('asset_')} == {
        'asset_list', 'asset_search', 'asset_get', 'asset_create', 'asset_graph', 'asset_sync', 'asset_import_preview',
    }


def test_agents_preview_imports_and_annotate(client: TestClient) -> None:
    """
    The import preview saves nothing; annotation_set takes kind `asset`.
    """

    vault_id = scoped_vault(client)
    preview = tool(client, 'asset_import_preview', vault_id=vault_id, format='csv', content='type,value\nsubdomain,admin.shop.test\n')
    sync(client, vault_id)
    asset = call(client, 'POST', assets_url(vault_id), 201, type='domain', value='shop.test')
    note = tool(client, 'annotation_set', vault_id=vault_id, kind='asset', object_id=asset['id'], note='Agent: main domain')

    assert preview['dry_run'] is True and preview['assets'] == 2 and by_key(client, vault_id).keys() == {'domain shop.test'}
    assert note['note'] == 'Agent: main domain' and detail(client, vault_id, asset['id'])['note'] == 'Agent: main domain'


def test_review_fields_imports_and_deletion_are_user_only(client: TestClient) -> None:
    """
    Inside an agent call the services refuse review, custom fields,
    bulk review, applying an import and deletion.
    """

    vault_id = scoped_vault(client)
    asset = call(client, 'POST', assets_url(vault_id), 201, type='domain', value='shop.test')

    async def as_agent(action: str) -> None:
        """
        Run one forbidden action as an agent would.
        """

        async with client.app.state.container.session_factory() as session:
            services = AssetServices(session, client.app.state.container.bus)

            with agent_call():
                if action == 'review':
                    await services.inventory.update(vault_id, asset['id'], AssetUpdate(review='ignored'))

                elif action == 'fields':
                    await services.inventory.update(vault_id, asset['id'], AssetUpdate(custom_fields={'a': 'b'}))

                elif action == 'bulk':
                    await services.inventory.review(vault_id, BulkReview(ids=[asset['id']], review='accepted'))

                elif action == 'import':
                    await services.imports.run(vault_id, ImportRequest(format='csv', content='type,value\ndomain,x.test\n', dry_run=False))

                else:
                    await services.inventory.delete(vault_id, asset['id'])

    for action in ('review', 'fields', 'bulk', 'import', 'delete'):
        with pytest.raises(PermissionDeniedError):
            client.portal.call(as_agent, action)

    assert detail(client, vault_id, asset['id'])['review'] == 'accepted'
