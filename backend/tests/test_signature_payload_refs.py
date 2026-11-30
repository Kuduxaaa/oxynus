"""
Signatures refer to payload library collections with `collection:<id>`:
references are found and replaced with values, a scan reads its own
vault's and global collections only, and a signature whose reference
cannot be resolved is skipped instead of run with an empty list.
"""

from fastapi.testclient import TestClient

from app.core.signatures.payload_refs import collection_refs, resolve
from app.runtime.scan_runner import RunState
from tests.payloads_support import append, create


def signature(*refs: str) -> dict:
    return {
        'id':       'probe',
        'requests': [{'method': 'GET', 'path': ['{{BaseURL}}/?q={{a}}'], 'attack': 'pitchfork', 'payloads': {f'p{index}': ref for index, ref in enumerate(refs)} | {'inline': ['x']}}],
    }


def test_references_are_found_and_replaced() -> None:
    definition = signature('collection:4', ' collection:9 ')

    assert collection_refs(definition) == {4, 9}

    resolved = resolve(definition, {4: ['a', 'b'], 9: ['c']})

    assert resolved['requests'][0]['payloads'] == {'p0': ['a', 'b'], 'p1': ['c'], 'inline': ['x']}
    assert definition['requests'][0]['payloads']['p0'] == 'collection:4'
    assert collection_refs(signature()) == set()


def test_a_scan_reaches_only_its_vault_and_global_collections(client: TestClient, vault: dict) -> None:
    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': 'other.test'}).json()

    own = create(client, 'Own words', vault['id'])
    shared = create(client, 'Shared words')
    foreign = create(client, 'Foreign words', other['id'])

    append(client, own, ['admin', 'root'], vault['id'])
    append(client, shared, ['guest'])
    append(client, foreign, ['secret'], other['id'])

    runner = client.app.state.container.runner
    state = RunState(scan_id=0, vault_id=vault['id'])

    async def prepare(definition: dict):
        async with client.app.state.container.session_factory() as session:
            return await runner._resolve_payload_refs(session, 'probe', definition, state, {})

    resolved = client.portal.call(prepare, signature(f'collection:{own["id"]}', f'collection:{shared["id"]}'))

    assert resolved['requests'][0]['payloads'] == {'p0': ['admin', 'root'], 'p1': ['guest'], 'inline': ['x']}
    assert client.portal.call(prepare, signature(f'collection:{foreign["id"]}')) is None
    assert client.portal.call(prepare, signature('collection:99999')) is None
    assert any('Skipping signature probe' in line['text'] for line in state.log)
