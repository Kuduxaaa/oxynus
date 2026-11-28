"""
Technology fingerprints from response headers: the table, versions as
written, cookie names only, one entry per technology.
"""

from app.core.assets.fingerprints import detect


def names(headers: list) -> dict:
    """
    {name: version} of what some headers show.
    """

    return {item.name: item.version for item in detect(headers)}


def test_server_products_and_versions() -> None:
    """
    Known products are named by the table with their version; the first
    unknown product is kept under its own name, later unknown tokens
    and operating system comments are not.
    """

    assert names([['Server', 'Apache/2.4.41 (Ubuntu)']]) == {'Apache HTTP Server': '2.4.41'}
    assert names([['server', 'Werkzeug/3.0.1 Python/3.12.1']]) == {'Werkzeug': '3.0.1', 'Python': '3.12.1'}
    assert names([['server', 'Microsoft-IIS/10.0']]) == {'Microsoft IIS': '10.0'}
    assert names([['server', 'ECS (dcb/7F84)']]) == {'ECS': None}
    assert detect([['server', 'ECS (dcb/7F84)']])[0].confidence < detect([['server', 'nginx']])[0].confidence


def test_powered_by_presence_and_cookies() -> None:
    """
    X-Powered-By, presence headers and cookie names show technologies;
    cookie values are never read.
    """

    found = names([
        ['X-Powered-By', 'PHP/8.2.1'],
        ['x-aspnet-version', '4.0.30319'],
        ['cf-ray', '8a1b2c3d4e5f-AMS'],
        ['set-cookie', 'JSESSIONID=nginx/9.9; Path=/'],
        ['set-cookie', 'laravel_session=eyJ; HttpOnly'],
    ])

    assert found == {'PHP': '8.2.1', 'ASP.NET': '4.0.30319', 'Cloudflare': None, 'Java Servlet': None, 'Laravel': None}


def test_one_entry_per_technology_prefers_a_version() -> None:
    """
    A technology seen twice is reported once, with the version when one
    of the sightings has it.
    """

    found = detect([['set-cookie', 'PHPSESSID=x'], ['x-powered-by', 'PHP/7.4.3'], ['set-cookie', '__cf_bm=1'], ['server', 'cloudflare']])

    assert [(item.name, item.version) for item in found] == [('PHP', '7.4.3'), ('Cloudflare', None)]
    assert detect([]) == [] and detect([['server']]) == []
