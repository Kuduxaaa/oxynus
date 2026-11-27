"""
MCP annotation tool tests: the tools and their hints, agent provenance,
note redaction by the MCP policy and refusal of masked notes, flow_list
filters (tag, bookmarked, view_id), saved views and vault isolation, all
against the records the REST API serves.
"""

from typing import Any, List

from fastapi.testclient import TestClient
from mcp import Client

from app.mcp.realtime import resource_uris
from app.core.events import Event
from tests.annotations_support import annotate, seed_flows, tag, two_vaults, vault_url
from tests.test_mcp import tool, tool_error
from tests.test_mcp_redaction import set_policy


JWT = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U'


def test_annotation_tools_carry_hints(client: TestClient) -> None:
    """
    Reading tools are read-only, deleting tools destructive, setters
    idempotent.
    """

    async def listing() -> List[Any]:
        """
        List tools through the SDK client.
        """

        async with Client(client.app.state.mcp) as session:
            return (await session.list_tools()).tools

    tools = {item.name: item for item in client.portal.call(listing)}

    for name in ('tag_list', 'annotation_get', 'view_list', 'flow_list'):
        assert tools[name].annotations.read_only_hint is True

    for name in ('tag_delete', 'view_delete'):
        assert tools[name].annotations.destructive_hint is True

    for name in ('tag_update', 'annotation_set', 'annotation_batch', 'view_update'):
        assert tools[name].annotations.idempotent_hint is True

    assert tools['annotation_set'].input_schema['required'] == ['vault_id', 'kind', 'object_id']
    assert {'tag', 'bookmarked', 'view_id', 'hosts', 'methods', 'status_classes'} <= set(tools['flow_list'].input_schema['properties'])


def test_agent_annotations_match_rest_and_record_actor(client: TestClient, vault: dict) -> None:
    """
    Tags, annotations and batches an agent writes are the REST records,
    marked `actor: agent`; the user's next change records `user`.
    """

    flows = seed_flows(client, vault['id'], [{}, {}, {}])
    auth = tool(client, 'tag_create', vault_id=vault['id'], name='auth', color='violet')

    assert auth['color'] == 'violet'
    assert tool(client, 'tag_update', vault_id=vault['id'], tag_id=auth['id'], color='blue')['color'] == 'blue'

    single = tool(client, 'annotation_set', vault_id=vault['id'], kind='flow', object_id=flows[0], bookmarked=True, note='Agent: replay with admin cookie', tag_ids=[auth['id']])

    assert single['actor'] == 'agent' and single['note'] == 'Agent: replay with admin cookie' and single['redacted'] is True

    batch = tool(client, 'annotation_batch', vault_id=vault['id'], kind='flow', ids=flows[1:], add_tag_ids=[auth['id']])

    assert batch['affected'] == 2 and all(item['actor'] == 'agent' for item in batch['annotations'])

    rest = client.get(f'{vault_url(vault["id"])}/annotations', params={'kind': 'flow'}).json()

    assert {item['actor'] for item in rest} == {'agent'} and len(rest) == 3
    assert annotate(client, vault['id'], 'flow', flows[0], bookmarked=False)['actor'] == 'user'

    kept = tool(client, 'annotation_set', vault_id=vault['id'], kind='flow', object_id=flows[0], bookmarked=True)

    assert kept['note'] == 'Agent: replay with admin cookie' and kept['tag_ids'] == [auth['id']]

    read = tool(client, 'annotation_get', vault_id=vault['id'], tag_ids=[auth['id']])

    assert sorted(item['object_id'] for item in read['annotations']) == sorted(flows)
    assert tool(client, 'tag_list', vault_id=vault['id'])[0]['count'] == 3
    assert tool(client, 'tag_delete', vault_id=vault['id'], tag_id=auth['id']) == {'deleted': auth['id']}


def test_notes_are_redacted_for_agents_by_policy(client: TestClient, vault: dict) -> None:
    """
    A credential the user pasted into a note is masked in annotation_get,
    annotation_set and flow_get unless the policy reveals it; the stored
    note is untouched, and a note copied back with a placeholder is
    refused.
    """

    flow_id = seed_flows(client, vault['id'], [{}])[0]
    note = f'Session token: Bearer {JWT}'

    annotate(client, vault['id'], 'flow', flow_id, note=note)

    read = tool(client, 'annotation_get', vault_id=vault['id'], kind='flow', ids=[flow_id])
    masked = read['annotations'][0]['note']

    assert read['redacted'] is True and JWT not in masked and '••••' in masked
    assert JWT not in tool(client, 'flow_get', vault_id=vault['id'], flow_id=flow_id)['note']

    refused = tool_error(client, 'annotation_set', vault_id=vault['id'], kind='flow', object_id=flow_id, note=masked)

    assert refused['code'] == 'invalid_value' and refused['details'] == {'field': 'note'}
    assert tool(client, 'annotation_set', vault_id=vault['id'], kind='flow', object_id=flow_id, bookmarked=True)['bookmarked'] is True
    assert client.get(f'{vault_url(vault["id"])}/annotations/flow/{flow_id}').json()['note'] == note

    set_policy(client, mcp={'mode': 'reveal', 'allow_reveal_argument': False})

    revealed = tool(client, 'annotation_get', vault_id=vault['id'], kind='flow', ids=[flow_id])

    assert revealed['redacted'] is False and revealed['annotations'][0]['note'] == note


def test_flow_list_filters_and_views_for_agents(client: TestClient, vault: dict) -> None:
    """
    flow_list takes tag, bookmarked, view_id and the plural filters, and
    summaries carry bookmarked and tag_ids; views round-trip through the
    view tools.
    """

    rows = [{'method': 'GET'}, {'method': 'POST', 'status_code': 403}, {'method': 'POST', 'status_code': 200}]
    first, second, third = seed_flows(client, vault['id'], rows)
    idor = tool(client, 'tag_create', vault_id=vault['id'], name='idor')

    tool(client, 'annotation_batch', vault_id=vault['id'], kind='flow', ids=[second, third], add_tag_ids=[idor['id']], bookmarked=True)
    tool(client, 'annotation_set', vault_id=vault['id'], kind='flow', object_id=third, bookmarked=False)

    tagged = tool(client, 'flow_list', vault_id=vault['id'], tag=[idor['id']])

    assert [flow['id'] for flow in tagged['flows']] == [third, second]
    assert tagged['flows'][1]['bookmarked'] is True and tagged['flows'][1]['tag_ids'] == [idor['id']]
    assert [flow['id'] for flow in tool(client, 'flow_list', vault_id=vault['id'], bookmarked=True)['flows']] == [second]
    assert [flow['id'] for flow in tool(client, 'flow_list', vault_id=vault['id'], methods=['GET', 'PUT'])['flows']] == [first]

    view = tool(client, 'view_create', vault_id=vault['id'], name='IDOR 4xx', query={'v': 1, 'tag_ids': [idor['id']], 'status_classes': [4]}, pinned=True)

    assert view['pinned'] is True and view['module'] == 'history'
    assert [flow['id'] for flow in tool(client, 'flow_list', vault_id=vault['id'], view_id=view['id'])['flows']] == [second]
    assert tool(client, 'view_update', vault_id=vault['id'], view_id=view['id'], query={'v': 1, 'methods': ['POST']})['query']['methods'] == ['POST']
    assert [flow['id'] for flow in tool(client, 'flow_list', vault_id=vault['id'], view_id=view['id'])['flows']] == [third, second]
    assert [item['id'] for item in tool(client, 'view_list', vault_id=vault['id'], module='history')] == [view['id']]
    assert tool_error(client, 'view_create', vault_id=vault['id'], name='Bad', query={'v': 9})['code'] == 'invalid_value'
    assert tool(client, 'view_delete', vault_id=vault['id'], view_id=view['id']) == {'deleted': view['id']}
    assert tool_error(client, 'flow_list', vault_id=vault['id'], view_id=view['id'])['code'] == 'not_found'


def test_agents_stay_inside_the_vault(client: TestClient) -> None:
    """
    Through MCP, vault A cannot read or change vault B's annotations, tags
    or views, nor use a vault B tag.
    """

    first, second = two_vaults(client)
    theirs = seed_flows(client, second, [{'host': 'b.test'}])[0]
    mine = seed_flows(client, first, [{'host': 'a.test'}])[0]
    secret = tag(client, second, 'secret')
    view = client.post(f'{vault_url(second)}/views', json={'name': 'B', 'query': {'v': 1}}).json()

    annotate(client, second, 'flow', theirs, note='b only', tag_ids=[secret['id']])

    assert tool(client, 'annotation_get', vault_id=first, kind='flow', ids=[theirs])['annotations'] == []
    assert tool(client, 'tag_list', vault_id=first) == []
    assert tool(client, 'view_list', vault_id=first) == []

    assert tool_error(client, 'annotation_set', vault_id=first, kind='flow', object_id=theirs, bookmarked=True)['code'] == 'not_found'
    assert tool_error(client, 'annotation_set', vault_id=first, kind='flow', object_id=mine, tag_ids=[secret['id']])['code'] == 'invalid_value'
    assert tool_error(client, 'annotation_batch', vault_id=first, kind='flow', ids=[theirs], bookmarked=True)['code'] == 'invalid_value'
    assert tool_error(client, 'tag_delete', vault_id=first, tag_id=secret['id'])['code'] == 'not_found'
    assert tool_error(client, 'view_delete', vault_id=first, view_id=view['id'])['code'] == 'not_found'
    assert tool_error(client, 'flow_list', vault_id=first, view_id=view['id'])['code'] == 'not_found'

    assert client.get(f'{vault_url(second)}/annotations/flow/{theirs}').json()['note'] == 'b only'


def test_annotation_events_refresh_the_flows_resource() -> None:
    """
    Flow annotation changes and tag deletions notify the recent flows
    resource; target annotations and tag renames do not.
    """

    flows = 'phantom://vault/3/flows/recent'

    assert flows in resource_uris(Event('annotation.updated', {'kind': 'flow', 'ids': [1]}, vault_id=3))
    assert flows in resource_uris(Event('tag.updated', {'action': 'deleted'}, vault_id=3))
    assert flows not in resource_uris(Event('annotation.updated', {'kind': 'target', 'ids': [1]}, vault_id=3))
    assert flows not in resource_uris(Event('tag.updated', {'action': 'updated'}, vault_id=3))
