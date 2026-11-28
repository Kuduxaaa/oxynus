"""
Agent interface control over MCP: ui_open, ui_highlight, ui_select and
ui_navigate reach only a window sharing context in the agent's
conversation, report the window's answer (delivered, declined, no
window, timeout), need `bridge.execute` and the read grant of what they
show, resolve objects in the conversation's vault only, validate their
arguments and leave audit rows.
"""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.agents.presets import RESEARCH_ASSISTANT
from app.core.agents.principal import Principal, PrincipalKind
from app.models import AgentAudit
from app.repositories import AgentRepository
from tests.annotations_support import seed_flows
from tests.bridge_support import BRIDGE, conversation, services, vault_of
from tests.notes_support import create as create_note
from tests.ui_support import ack, answered, call, mcp_agent, refused, share_window


def test_open_reaches_the_window_and_reports_its_answer(client: TestClient) -> None:
    """
    The action carries the resolved object, the agent and the
    conversation; done is delivered, declined is window_declined.
    """

    vault_id = vault_of(client)
    token, agent_id = mcp_agent(client)
    chat = conversation(client, vault_id, None, agent_id=agent_id)
    note = create_note(client, vault_id, title='Checklist', body='one\ntwo')

    with client.websocket_connect('/api/v1/ws') as socket:
        share_window(socket, vault_id, 'w1')

        action, result = answered(client, token, 'ui_open', socket, ack(), ref={'kind': 'note', 'id': note['id']})
        _declined, refused = answered(client, token, 'ui_navigate', socket, ack('declined', reason='switched_off'), target='reports', conversation_id=chat['id'])

    data = action['data']

    assert action['vault_id'] == vault_id and data['window'] == 'w1' and data['action'] == 'open'
    assert data['ref'] == {'kind': 'note', 'id': note['id'], 'label': 'Checklist'} and data['conversation_id'] == chat['id']
    assert data['agent']['id'] == agent_id and data['agent']['name'] == 'ui-agent'
    assert result['status'] == 'delivered' and result['window'] == 'w1' and result['action_id'] == data['action_id']
    assert refused['status'] == 'window_declined' and refused['reason'] == 'switched_off'


def test_highlight_select_and_timeout(client: TestClient) -> None:
    """
    Highlights carry their spec; selections their rows; an unanswered
    action ends as no_window with reason timeout.
    """

    vault_id = vault_of(client)
    token, agent_id = mcp_agent(client)
    conversation(client, vault_id, None, agent_id=agent_id)
    flows = seed_flows(client, vault_id, [{'path': '/a'}, {'path': '/b'}])

    client.app.state.container.bridge.state.ui.timeout = 0.3

    with client.websocket_connect('/api/v1/ws') as socket:
        share_window(socket, vault_id, 'w1', module='proxy')

        lit, found = answered(client, token, 'ui_highlight', socket, ack(found=True), ref={'kind': 'flow', 'id': flows[0]}, text='Authorization', part='request')
        picked, selected = answered(client, token, 'ui_select', socket, ack(matched=2), module='history', ids=[flows[1], flows[0], flows[1]])
        _silent, timed_out = answered(client, token, 'ui_navigate', socket, None, target='proxy/history')

    assert lit['data']['highlight'] == {'text': 'Authorization', 'occurrence': 1, 'part': 'request'} and found['found'] is True
    assert lit['data']['ref']['label'] == 'GET app.test/a'
    assert [ref['id'] for ref in picked['data']['refs']] == [flows[1], flows[0]] and selected['matched'] == 2
    assert timed_out['status'] == 'no_window' and timed_out['reason'] == 'timeout'


def test_only_windows_sharing_context_in_the_conversation(client: TestClient) -> None:
    """
    No live window, a window of another vault, or a conversation that
    stopped sharing: no_window, and nothing is sent. A named window must
    be one of the conversation's.
    """

    vault_id = vault_of(client)
    other_vault = vault_of(client, 'Other')
    token, agent_id = mcp_agent(client)
    chat = conversation(client, vault_id, None, agent_id=agent_id)

    assert call(client, token, 'ui_navigate', target='notes')['reason'] == 'no_window'

    with client.websocket_connect('/api/v1/ws') as socket:
        share_window(socket, other_vault, 'w9')

        elsewhere = call(client, token, 'ui_navigate', target='notes', conversation_id=chat['id'])

        principal = principal_of(client, agent_id)
        named = services(client, lambda bridge: bridge.ui.navigate(principal, 'notes', conversation_id=chat['id'], window='w9'))

    client.patch(f'{BRIDGE}/conversations/{chat["id"]}', json={'share_context': False})

    stopped = call(client, token, 'ui_navigate', target='notes', conversation_id=chat['id'])
    none_shared = call(client, token, 'ui_navigate', target='notes', vault_id=vault_id)

    assert elsewhere['status'] == 'no_window' and elsewhere['reason'] == 'no_window'
    assert named.window is None and named.reason == 'no_window'
    assert stopped['reason'] == 'not_shared' and none_shared['reason'] == 'no_conversation'


def principal_of(client: TestClient, public_id: str) -> Principal:
    """
    A research assistant principal attributed to a registry agent.
    """

    async def lookup() -> int:
        """
        The registry id of the agent.
        """

        async with client.app.state.container.session_factory() as session:
            return (await AgentRepository(session).by_public_id(public_id)).id

    return Principal(PrincipalKind.AGENT, RESEARCH_ASSISTANT, None, client.portal.call(lookup))


def test_grants_and_vault_isolation(client: TestClient) -> None:
    """
    Without bridge.execute (Read only) the tools are refused; without the
    object's read grant too; objects of another vault and another
    agent's conversation are not found.
    """

    vault_id = vault_of(client)
    other_vault = vault_of(client, 'Other')
    reader, reader_id = mcp_agent(client, 'read_only', name='reader')
    notes_blind, blind_id = mcp_agent(client, grants={'bridge': ['read', 'execute'], 'reports': ['read']}, name='blind')
    token, agent_id = mcp_agent(client)

    for agent in (reader_id, blind_id, agent_id):
        conversation(client, vault_id, None, agent_id=agent)

    foreign = create_note(client, other_vault, title='Elsewhere')
    mine = create_note(client, vault_id, title='Mine')
    theirs = conversation(client, vault_id, None, agent_id=reader_id)

    no_execute = call(client, reader, 'ui_open', ref={'kind': 'note', 'id': mine['id']})
    blind = call(client, notes_blind, 'ui_open', ref={'kind': 'note', 'id': mine['id']})
    navigate_blind = call(client, notes_blind, 'ui_navigate', target='notes')
    missing = call(client, token, 'ui_open', ref={'kind': 'note', 'id': foreign['id']})
    intruding = call(client, token, 'ui_open', ref={'kind': 'note', 'id': mine['id']}, conversation_id=theirs['id'])

    assert no_execute['error']['code'] == 'permission_denied' and no_execute['error']['details']['action'] == 'execute'
    assert blind['error']['details']['resource'] == 'notes' and navigate_blind['error']['details']['resource'] == 'notes'
    assert missing['error']['code'] == 'not_found' and intruding['error']['code'] == 'not_found'


def test_arguments_are_validated(client: TestClient) -> None:
    """
    Unknown kinds, a highlight without (or with both) targets, text in a
    finding, a page outside the allow-list and unselectable modules are
    refused before anything is sent.
    """

    vault_id = vault_of(client)
    token, agent_id = mcp_agent(client)
    conversation(client, vault_id, None, agent_id=agent_id)
    note = create_note(client, vault_id, title='N')

    cases = [
        refused(client, token, 'ui_open', ref={'kind': 'tag', 'id': 1}),
        refused(client, token, 'ui_highlight', ref={'kind': 'note', 'id': note['id']}),
        refused(client, token, 'ui_highlight', ref={'kind': 'note', 'id': note['id']}, text='x', line_start=2),
        refused(client, token, 'ui_highlight', ref={'kind': 'note', 'id': note['id']}, line_start=4, line_end=2),
        refused(client, token, 'ui_highlight', ref={'kind': 'note', 'id': note['id']}, text='x', part='response'),
        refused(client, token, 'ui_highlight', ref={'kind': 'finding', 'id': 1}, text='x'),
        refused(client, token, 'ui_navigate', target='settings/tokens'),
        refused(client, token, 'ui_select', module='notes', ids=[1]),
        refused(client, token, 'ui_select', module='history', ids=[]),
    ]

    assert all(cases), cases
    assert client.app.state.container.bridge.state.ui.pending('none') is None


def test_calls_are_audited(client: TestClient) -> None:
    """
    Every call leaves one audit row with its outcome and grant.
    """

    vault_id = vault_of(client)
    token, agent_id = mcp_agent(client, name='audited')
    reader, _reader_id = mcp_agent(client, 'read_only', name='audited-reader')
    conversation(client, vault_id, None, agent_id=agent_id)

    call(client, token, 'ui_navigate', target='notes', vault_id=vault_id)
    call(client, reader, 'ui_navigate', target='notes', vault_id=vault_id)

    async def rows():
        """
        The audit rows of the navigation tool.
        """

        async with client.app.state.container.session_factory() as session:
            return (await session.execute(select(AgentAudit.outcome, AgentAudit.resource, AgentAudit.action, AgentAudit.vault_id).where(AgentAudit.operation == 'ui_navigate'))).all()

    found = sorted(tuple(row) for row in client.portal.call(rows))

    assert found == [('denied', 'bridge', 'execute', None), ('ok', 'bridge', 'execute', vault_id)]
