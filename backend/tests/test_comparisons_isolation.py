"""
Comparisons stay inside their vault: other vaults' comparisons are not
found, their flows cannot be placed, and deleting a vault removes its
comparisons.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import API, two_vaults
from tests.comparer_support import call, comparisons_url, save, two_flows
from tests.notes_support import create as create_note


def test_comparisons_and_flows_of_other_vaults_are_not_reachable(client: TestClient) -> None:
    """
    A comparison of vault A is 404 under vault B for every route, and a
    flow of vault A cannot be placed in vault B.
    """

    first, second = two_vaults(client)
    left, right = two_flows(client, first, host='a.test')
    created = save(client, first, title='A only', left_flow_id=left, right_flow_id=right)
    url = f'{comparisons_url(second)}/{created["id"]}'

    call(client, 'GET', url, 404)
    call(client, 'PATCH', url, 404, title='taken')
    call(client, 'DELETE', url, 404)

    foreign = save(client, second, 404, title='steal', left_flow_id=left)
    working = call(client, 'PUT', f'{comparisons_url(second)}/working', 404, right_flow_id=right)

    assert foreign['error']['code'] == 'not_found' and working['error']['code'] == 'not_found'
    assert call(client, 'GET', comparisons_url(second)) == [] and call(client, 'GET', f'{comparisons_url(second)}/working') is None
    assert call(client, 'GET', f'{comparisons_url(first)}/{created["id"]}')['title'] == 'A only'


def test_working_comparisons_are_per_vault_and_deleted_with_it(client: TestClient) -> None:
    """
    Each vault has its own working comparison; deleting a vault removes
    its comparisons, and an unknown vault is 404.
    """

    first, second = two_vaults(client)
    one = call(client, 'PUT', f'{comparisons_url(first)}/working', options={'view': 'bytes'})
    two = call(client, 'PUT', f'{comparisons_url(second)}/working', options={'view': 'unified'})

    assert one['id'] != two['id'] and one['options']['view'] == 'bytes' and two['options']['view'] == 'unified'

    save(client, first, title='kept with A')
    call(client, 'DELETE', f'{API}/vaults/{first}', 204)

    call(client, 'GET', comparisons_url(first), 404)
    call(client, 'GET', f'{comparisons_url(first)}/{one["id"]}', 404)


def test_notes_reference_comparisons_of_their_vault_only(client: TestClient) -> None:
    """
    `[[comparison:id]]` resolves to the saved title (or the working
    comparison) in the note's vault and reads as missing from another
    vault or after deletion.
    """

    first, second = two_vaults(client)
    saved = save(client, first, title='Status flip')
    working = call(client, 'PUT', f'{comparisons_url(first)}/working', options={'view': 'unified'})
    body = f'[[comparison:{saved["id"]}]] [[comparison:{working["id"]}]]'

    here = create_note(client, first, title='Here', body=body)
    there = create_note(client, second, title='There', body=body)

    call(client, 'DELETE', f'{comparisons_url(first)}/{saved["id"]}', 204)

    later = call(client, 'GET', f'{API}/vaults/{first}/notes/{here["id"]}')

    assert [(link['label'], link['exists']) for link in here['links']] == [('Status flip', True), ('Working comparison', True)]
    assert [link['exists'] for link in there['links']] == [False, False]
    assert [link['exists'] for link in later['links']] == [False, True]
