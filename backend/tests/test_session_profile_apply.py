"""
Applying a session profile: headers replaced case-insensitively, the
cookie jar scoped by domain (subdomains unless host-only) and path, jar
cookies replacing request cookies of the same name, one Cookie header.
"""

from app.core.sessions.profile import JarCookie, ProfileValues, apply_profile, domain_matches, matching_cookies, path_matches


JAR = (
    JarCookie('session', 'jar-admin', 'example.com'),
    JarCookie('csrf', 'abc', 'api.example.com', host_only=True),
    JarCookie('scoped', '1', 'example.com', path='/admin'),
    JarCookie('other', 'x', 'elsewhere.test'),
)


def test_domains_and_paths_match_like_a_browser() -> None:
    assert domain_matches('example.com', 'api.example.com', False) and domain_matches('.example.com', 'example.com', False)
    assert not domain_matches('example.com', 'badexample.com', False)
    assert not domain_matches('api.example.com', 'v2.api.example.com', True)
    assert path_matches('/admin', '/admin/users?x=1') and path_matches('/', '/anything')
    assert not path_matches('/admin', '/administrator')
    assert [cookie.name for cookie in matching_cookies(JAR, 'api.example.com', '/admin/x')] == ['scoped', 'session', 'csrf']


def test_headers_are_replaced_and_cookies_merged() -> None:
    values = ProfileValues(headers=(('authorization', 'Bearer profile'), ('X-Api-Key', 'k')), cookies=JAR)
    request = [('Host', 'api.example.com'), ('Authorization', 'Bearer old'), ('Cookie', 'session=old; theme=dark'), ('Accept', '*/*')]

    applied = apply_profile(request, 'api.example.com', '/v1/me', values)

    assert ('Authorization', 'Bearer old') not in applied and ('authorization', 'Bearer profile') in applied and ('X-Api-Key', 'k') in applied
    assert [value for name, value in applied if name == 'Cookie'] == ['theme=dark; session=jar-admin; csrf=abc']
    assert ('Accept', '*/*') in applied and ('Host', 'api.example.com') in applied


def test_no_profile_or_no_matching_cookie_leaves_the_request() -> None:
    request = [('Host', 'a.test'), ('Cookie', 'k=v')]

    assert apply_profile(request, 'a.test', '/', None) == request
    assert apply_profile(request, 'a.test', '/', ProfileValues(cookies=JAR)) == [('Host', 'a.test'), ('Cookie', 'k=v')]
