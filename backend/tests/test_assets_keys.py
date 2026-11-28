"""
Canonical keys: hosts (IDNA, IPv6, trailing dots), registrable domains,
path templates and typed values written by a person.
"""

import pytest

from app.core.assets.drafts import bounded_key
from app.core.assets.graph import Walk, group_of
from app.core.assets.hosts import canonical_host, host_type, registrable_domain
from app.core.assets.limits import MAX_KEY_CHARS
from app.core.assets.paths import normalize_path, parameter_names, template_path
from app.core.assets.scoring import combined_confidence, scope_state
from app.core.assets.types import AssetType, ScopeState
from app.core.assets.values import parse_value
from app.core.scope import ScopePolicy
from app.schemas.assets.fields import TypeName


def test_hosts_are_canonical() -> None:
    """
    Names are lower-case punycode without a trailing dot; addresses are
    compressed, IPv4-mapped IPv6 reads as IPv4; junk is refused.
    """

    assert canonical_host('API.Example.COM.') == 'api.example.com'
    assert canonical_host('bücher.example') == 'xn--bcher-kva.example'
    assert canonical_host('[2001:DB8:0:0:0:0:0:1]') == '2001:db8::1'
    assert canonical_host('::ffff:10.0.0.5') == '10.0.0.5'
    assert canonical_host('bad host') is None and canonical_host('') is None and canonical_host('-x-.test') is None


def test_registrable_domains_and_host_types() -> None:
    """
    `co.uk`-style suffixes and hosting suffixes keep one more label;
    addresses have no domain.
    """

    assert registrable_domain('a.b.example.com') == 'example.com'
    assert registrable_domain('shop.example.co.uk') == 'example.co.uk'
    assert registrable_domain('me.github.io') == 'me.github.io'
    assert registrable_domain('bucket.s3.amazonaws.com') == 'bucket.s3.amazonaws.com'
    assert host_type('example.com') == (AssetType.DOMAIN, None)
    assert host_type('api.example.com') == (AssetType.SUBDOMAIN, 'example.com')
    assert host_type('10.0.0.1') == (AssetType.IP, None) and host_type('2001:db8::1') == (AssetType.IP, None)


@pytest.mark.parametrize(('path', 'template'), [
    ('/users/12/orders', '/users/{id}/orders'),
    ('/orders/3fa85f64-5717-4562-b3fc-2c963f66afa6', '/orders/{id}'),
    ('/files/d41d8cd98f00b204e9800998ecf8427e', '/files/{id}'),
    ('/v1/tunnels/tunnel_ext6_6afc9bfba4e081919c82e30e3cf171fa/poll', '/v1/tunnels/{id}/poll'),
    ('/reset/aB3dE5gH7jK9mN1pQ3sT', '/reset/{id}'),
    ('/api/v2/oauth2/index.html', '/api/v2/oauth2/index.html'),
    ('//a/./b/../c/?q=1#x', '/a/c'),
    ('', '/'),
])
def test_path_templates(path: str, template: str) -> None:
    """
    Numbers, UUIDs, hashes and long tokens become `{id}`; route names
    stay; paths are normalized first.
    """

    assert template_path(path) == template


def test_normalized_paths_and_parameter_names() -> None:
    """
    Normalizing keeps identifiers; query names are read without values.
    """

    assert normalize_path('/users/12/') == '/users/12'
    assert parameter_names('a=1&b=2&a=3&=x&c', 10) == ['a', 'b', 'c'] and parameter_names('a&b&c', 2) == ['a', 'b']


def test_typed_values_build_canonical_keys() -> None:
    """
    Host types follow the host; services, endpoints, parameters, APIs,
    certificates, e-mail and repositories have one key each; invalid
    values are refused with a reason.
    """

    assert parse_value(AssetType.SUBDOMAIN, 'https://Example.com/x').identity == (AssetType.DOMAIN, 'example.com')
    assert parse_value(AssetType.IP, '2001:DB8::1').identity == (AssetType.IP, '2001:db8::1')
    assert parse_value(AssetType.DOMAIN, 'api.example.com:8443').identity == (AssetType.SUBDOMAIN, 'api.example.com')
    assert parse_value(AssetType.SERVICE, 'db.example.com:5432/postgres').key == 'db.example.com:5432/postgres'
    assert parse_value(AssetType.SERVICE, 'https://[::1]:8443').key == '[::1]:8443/https'
    assert parse_value(AssetType.ENDPOINT, 'post https://a.test/users/{userId}').key == 'POST https://a.test:443/users/{id}'
    assert parse_value(AssetType.ENDPOINT, 'https://a.test/users/5').key == parse_value(AssetType.ENDPOINT, 'GET https://a.test/users/6').key
    assert parse_value(AssetType.PARAMETER, 'https://a.test/search#q').key == 'GET https://a.test:443/search#query:q'
    assert parse_value(AssetType.CERTIFICATE, 'AB:' * 31 + 'AB').key == 'ab' * 32
    assert parse_value(AssetType.EMAIL, 'Sec@Example.COM').key == 'sec@example.com'
    assert parse_value(AssetType.REPOSITORY, 'https://github.com/Owner/Repo.git').key == 'github.com/owner/repo'
    assert parse_value(AssetType.TECHNOLOGY, 'Ruby on Rails').key == 'ruby-on-rails'

    for kind, value in ((AssetType.DOMAIN, 'not a host'), (AssetType.SERVICE, 'a.test'), (AssetType.CERTIFICATE, 'abc'), (AssetType.ENDPOINT, 'ftp://a.test/')):
        with pytest.raises(ValueError):
            parse_value(kind, value)


def test_long_keys_stay_unique_and_bounded() -> None:
    """
    Keys past the column keep their start and end in a hash.
    """

    first, second = bounded_key('x' * 600), bounded_key('x' * 599 + 'y')

    assert len(first) <= MAX_KEY_CHARS and first != second and bounded_key('short') == 'short'


def test_scope_state_and_confidence() -> None:
    """
    In, out (excluded or not included), unknown (no rules or no host);
    confidence combines independent sources.
    """

    policy = ScopePolicy.from_rules({'in': ['*.a.test', '10.0.0.0/8'], 'out': ['dev.a.test']})
    open_policy = ScopePolicy.from_rules({'in': [], 'out': ['bad.test']})

    assert scope_state(policy, 'api.a.test') == ScopeState.IN and scope_state(policy, '10.1.2.3') == ScopeState.IN
    assert scope_state(policy, 'dev.a.test') == ScopeState.OUT and scope_state(policy, 'b.test') == ScopeState.OUT
    assert scope_state(policy, None) == ScopeState.UNKNOWN and scope_state(open_policy, 'x.test') == ScopeState.UNKNOWN
    assert scope_state(open_policy, 'bad.test') == ScopeState.OUT
    assert combined_confidence([0.6, 0.6]) == 0.84 and combined_confidence([1.0, 0.2]) == 1.0 and combined_confidence([]) == 0.0


def test_graph_walk_is_bounded_and_grouped() -> None:
    """
    A walk takes one level per step in edge order and stops at its budget.
    """

    walk = Walk.start(1)
    walk.step([(1, 3), (2, 1), (5, 6), (1, None)], budget=10)

    assert walk.asset_ids == [1, 3, 2] and walk.frontier == [3, 2] and walk.depth_reached == 1

    walk.step([(3, 4), (2, 7), (2, 8)], budget=4)

    assert walk.asset_ids == [1, 3, 2, 7] and walk.truncated is True and walk.frontier == []
    assert group_of('subdomain', 'api.a.co.uk') == 'a.co.uk' and group_of('technology', None) == 'technology'


def test_schema_type_names_match_the_model() -> None:
    """
    The API's type names are exactly the model's.
    """

    assert set(TypeName.__args__) == {kind.value for kind in AssetType}
