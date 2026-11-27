"""
Annotated flows and pruning, and the storage statistics of a vault.
"""

from fastapi.testclient import TestClient

from app.models import FlowSource
from tests.annotations_support import annotate, count_rows, seed_flows, tag, two_vaults, vault_url
from tests.capture_support import days_ago, prune, stored_flows


def annotated_vault(client: TestClient) -> tuple:
    """
    A vault with six flows, the three oldest bookmarked, noted and tagged.

    Returns:
        (vault id, flow ids).
    """

    vault_id, _ = two_vaults(client)
    ids = seed_flows(client, vault_id, [{'response_body': b'x' * 10} for _ in range(6)])
    label = tag(client, vault_id, 'keep')

    annotate(client, vault_id, 'flow', ids[0], bookmarked=True)
    annotate(client, vault_id, 'flow', ids[1], note='login bypass')
    annotate(client, vault_id, 'flow', ids[2], tag_ids=[label['id']])

    return vault_id, ids


def test_annotated_flows_are_kept_by_default(client: TestClient) -> None:
    """
    Bookmarked, noted and tagged flows count towards the limits but are
    never deleted unless included.
    """

    vault_id, ids = annotated_vault(client)

    result = prune(client, vault_id, limits={'max_flows': 1})

    assert result['deleted'] == 3 and result['annotated_kept'] == 3 and result['remaining_flows'] == 3
    assert [flow.id for flow in stored_flows(client, vault_id)] == ids[:3]
    assert count_rows(client, 'annotations') == 3


def test_included_annotated_flows_go_with_their_annotations(client: TestClient) -> None:
    """
    With include_annotated, annotated flows are pruned like any other and
    their annotations and tag links are deleted in the same transaction;
    the tag itself stays.
    """

    vault_id, ids = annotated_vault(client)

    preview = prune(client, vault_id, dry_run=True, limits={'max_flows': 2, 'include_annotated': True})

    assert preview['deleted'] == 4 and preview['annotated_kept'] == 0
    assert count_rows(client, 'annotations') == 3

    prune(client, vault_id, limits={'max_flows': 2, 'include_annotated': True})

    assert [flow.id for flow in stored_flows(client, vault_id)] == ids[4:]
    assert count_rows(client, 'annotations') == 0 and count_rows(client, 'annotation_tags') == 0
    assert count_rows(client, 'tags') == 1


def test_stats_describe_the_stored_history(client: TestClient) -> None:
    """
    Flow count, body bytes per side, time range, sources and annotated
    flows; an empty vault reports zeros; an unknown vault is 404.
    """

    vault_id, empty_id = two_vaults(client)

    seed_flows(client, vault_id, [
        {'source': FlowSource.PROXY, 'request_body': b'q' * 5, 'response_body': b'r' * 20, 'created_at': days_ago(3)},
        {'source': FlowSource.REPLAY, 'response_body': b'r' * 7, 'created_at': days_ago(2)},
        {'source': FlowSource.IMPORT, 'created_at': days_ago(1)},
    ])

    flow_id = stored_flows(client, vault_id)[0].id
    annotate(client, vault_id, 'flow', flow_id, bookmarked=True)

    stats = client.get(f'{vault_url(vault_id)}/flows/stats').json()

    assert stats['flows'] == 3 and stats['annotated'] == 1
    assert stats['request_body_bytes'] == 5 and stats['response_body_bytes'] == 27 and stats['body_bytes'] == 32
    assert stats['by_source'] == {'proxy': 1, 'replay': 1, 'import': 1}
    assert stats['oldest_at'] < stats['newest_at']
    assert stats['skipped_by_filter'] == 0 and stats['skipped_by_reason'] == {}

    empty = client.get(f'{vault_url(empty_id)}/flows/stats').json()

    assert empty['flows'] == 0 and empty['body_bytes'] == 0 and empty['oldest_at'] is None and empty['by_source'] == {}
    assert client.get(f'{vault_url(9999)}/flows/stats').status_code == 404
