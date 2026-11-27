"""
The WebSocket MCP tools: paging, bounded payloads, the MCP redaction
policy (redaction before clipping, refused reveal) and vault isolation.
"""

import json

from fastapi.testclient import TestClient

from tests.test_mcp import tool, tool_error
from tests.test_mcp_redaction import set_policy
from tests.websocket_support import TOKEN, seed_session


def frames() -> list:
    """
    A session whose first message carries a bearer token.
    """

    return [
        {'direction': 'client', 'opcode': 1, 'payload': json.dumps({'op': 'auth', 'token': TOKEN}).encode()},
        {'direction': 'server', 'opcode': 1, 'payload': b'{"op":"welcome"}'},
        {'direction': 'client', 'opcode': 2, 'payload': b'\xff\x02'},
        {'direction': 'server', 'opcode': 1, 'payload': f'Authorization: Bearer {TOKEN} '.encode() * 50},
    ]


def test_list_is_paged_redacted_and_bounded(client: TestClient, vault: dict) -> None:
    """
    Frames come back in sequence pages with credentials masked and each
    payload cut to `max_payload_chars`.
    """

    flow_id = seed_session(client, vault['id'], frames())

    page = tool(client, 'ws_frames_list', vault_id=vault['id'], flow_id=flow_id, limit=2)
    rest = tool(client, 'ws_frames_list', vault_id=vault['id'], flow_id=flow_id, after_seq=page['next_after_seq'], max_payload_chars=40)
    servers = tool(client, 'ws_frames_list', vault_id=vault['id'], flow_id=flow_id, direction='server', opcodes=['text'])

    assert page['redacted'] is True and [item['seq'] for item in page['frames']] == [1, 2] and page['next_after_seq'] == 2
    assert TOKEN not in json.dumps(page) and json.loads(page['frames'][0]['payload']['content'])['op'] == 'auth'
    assert [item['seq'] for item in rest['frames']] == [3, 4] and rest['next_after_seq'] is None
    assert rest['frames'][1]['payload']['clipped'] and len(rest['frames'][1]['payload']['content']) == 40
    assert rest['frames'][0]['payload']['encoding'] == 'base64'
    assert [item['seq'] for item in servers['frames']] == [2, 4]


def test_get_masks_before_clipping_and_refuses_reveal(client: TestClient, vault: dict) -> None:
    """
    One frame is redacted as a whole before it is clipped, so no part of
    a secret leaks at the cut; `reveal_secrets` is refused until the user
    allows it, then returns the stored payload.
    """

    flow_id = seed_session(client, vault['id'], frames())

    clipped = tool(client, 'ws_frame_get', vault_id=vault['id'], flow_id=flow_id, seq=4, max_payload_chars=30)
    whole = tool(client, 'ws_frame_get', vault_id=vault['id'], flow_id=flow_id, seq=4)

    assert clipped['payload']['clipped'] and TOKEN[:8] not in clipped['payload']['content']
    assert TOKEN not in json.dumps(whole) and whole['redacted'] is True

    refused = tool_error(client, 'ws_frame_get', vault_id=vault['id'], flow_id=flow_id, seq=1, reveal_secrets=True)

    assert refused['code'] == 'permission_denied'

    set_policy(client, mcp={'mode': 'redact', 'allow_reveal_argument': True})
    revealed = tool(client, 'ws_frame_get', vault_id=vault['id'], flow_id=flow_id, seq=1, reveal_secrets=True)

    assert revealed['redacted'] is False and TOKEN in revealed['payload']['content']


def test_tools_are_isolated_per_vault_and_flow_list_filters_sessions(client: TestClient, vault: dict) -> None:
    """
    Another vault's session is not found; `flow_list kind=websocket`
    returns the session with its summary.
    """

    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': 'other.test'}).json()
    flow_id = seed_session(client, other['id'], frames())

    assert tool_error(client, 'ws_frames_list', vault_id=vault['id'], flow_id=flow_id)['code'] == 'not_found'
    assert tool_error(client, 'ws_frame_get', vault_id=vault['id'], flow_id=flow_id, seq=1)['code'] == 'not_found'

    listed = tool(client, 'flow_list', vault_id=other['id'], kind='websocket')

    assert [item['id'] for item in listed['flows']] == [flow_id]
    assert listed['flows'][0]['kind'] == 'websocket' and listed['flows'][0]['websocket']['client_frames'] == 2
