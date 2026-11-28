"""
The parents an asset implies.

An endpoint typed by hand or imported still lives on a host, and a
subdomain under its domain: `with_parents` returns the asset with those
parents and the edges to them, so manual and imported assets join the
same graph as observed ones.
"""

from app.core.assets.drafts import AssetDraft, Evidence
from app.core.assets.keys import domain_draft, endpoint_draft, host_draft, service_draft
from app.core.assets.types import AssetType, RelationKind


PARENT_EDGES = {
    AssetType.SERVICE:   RelationKind.SERVES,
    AssetType.ENDPOINT:  RelationKind.EXPOSES,
    AssetType.WEBSOCKET: RelationKind.EXPOSES,
    AssetType.API:       RelationKind.EXPOSES,
}


def with_parents(draft: AssetDraft) -> Evidence:
    """
    The draft, its host and domain, and the edges between them.

    Args:
        draft: Any asset draft.

    Returns:
        Evidence whose first asset is the draft itself.
    """

    evidence = Evidence()
    evidence.add(draft)

    if draft.type == AssetType.PARAMETER:
        endpoint = parent_endpoint(draft)

        if endpoint is not None:
            evidence.link(evidence.add(endpoint), RelationKind.HAS_PARAMETER, draft, draft.confidence)
            draft = endpoint

    host = None

    if draft.type in (AssetType.DOMAIN, AssetType.SUBDOMAIN, AssetType.IP):
        host = draft

    elif draft.host and draft.type in PARENT_EDGES:
        host = evidence.add(host_draft(draft.host, draft.confidence) or draft)

        if host is not draft:
            evidence.link(host, PARENT_EDGES[draft.type], draft, draft.confidence)

        if draft.type in (AssetType.ENDPOINT, AssetType.API) and 'port' in draft.attributes:
            service = evidence.add(service_draft(draft.host, int(draft.attributes['port']), str(draft.attributes.get('scheme', 'https')), draft.confidence))
            evidence.link(host, RelationKind.SERVES, service, draft.confidence)

    if host is not None and host.type == AssetType.SUBDOMAIN:
        domain = domain_draft(host.key, host.confidence)

        if domain is not None:
            evidence.link(evidence.add(domain), RelationKind.CONTAINS, host, host.confidence)

    return evidence


def parent_endpoint(draft: AssetDraft) -> AssetDraft | None:
    """
    The endpoint a parameter draft belongs to, rebuilt from its key.
    """

    key = str(draft.attributes.get('endpoint') or '')
    method, _, url = key.partition(' ')
    scheme, _, rest = url.partition('://')
    authority, slash, path = rest.partition('/')
    host, _, port = authority.rpartition(':')

    if not (method and scheme and host and port.isdigit()):
        return None

    return endpoint_draft(method, scheme, host.strip('[]'), int(port), slash + path, draft.confidence, templated=True)
