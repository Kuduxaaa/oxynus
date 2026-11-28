"""
The proxy answers requests aimed at itself and never forwards them, so a
browser opening the proxy's own address cannot start a loop.
"""

from pathlib import Path

from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.handler.own_page import is_own_target, own_response, own_url_target


SETTINGS = ProxySettings(host='127.0.0.1', port=8080)


def test_recognises_the_proxy_itself() -> None:
    """
    The listening port on loopback names or the bound address, and the
    name `phantom`, are the proxy; other ports and hosts are not.
    """

    assert is_own_target('127.0.0.1', 8080, SETTINGS)
    assert is_own_target('localhost', 8080, SETTINGS)
    assert is_own_target('[::1]', 8080, SETTINGS)
    assert is_own_target('phantom', 80, SETTINGS)
    assert not is_own_target('127.0.0.1', 8000, SETTINGS)
    assert not is_own_target('example.com', 8080, SETTINGS)
    assert is_own_target('127.0.0.1', 9090, ProxySettings(host='0.0.0.0', port=9090))


def test_finds_the_path_of_a_request_to_itself() -> None:
    """
    Absolute URLs to the proxy give their path; others give None.
    """

    assert own_url_target('http://127.0.0.1:8080/favicon.ico', SETTINGS) == '/favicon.ico'
    assert own_url_target('http://phantom/', SETTINGS) == '/'
    assert own_url_target('http://127.0.0.1:8000/api/v1/health', SETTINGS) is None
    assert own_url_target('http://example.com/', SETTINGS) is None
    assert own_url_target(None, SETTINGS) is None


def test_serves_the_page_the_ca_and_a_404(tmp_path: Path) -> None:
    """
    `/` is the page, `/ca.pem` the CA certificate as a download, anything
    else a 404; none of them is forwarded.
    """

    certs = CertManager(str(tmp_path))

    page = own_response('/', SETTINGS, certs)
    ca = own_response('/ca.pem', SETTINGS, certs)
    missing = own_response('/favicon.ico', SETTINGS, certs)

    assert page.status == 200 and 'Phantom' in page.text and '127.0.0.1:8080' in page.text
    assert ca.status == 200 and ca.body.startswith(b'-----BEGIN CERTIFICATE-----')
    assert 'phantom-ca.pem' in ca.headers['Content-Disposition']
    assert missing.status == 404
