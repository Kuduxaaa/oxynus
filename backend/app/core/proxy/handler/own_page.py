"""
The proxy's own address.

A request aimed at the proxy itself (its listening port on a loopback or
the bound address, or the name `phantom`) must never be forwarded: the
proxy would send it to itself again and again until every connection
times out. This happens when a browser opens `http://127.0.0.1:8080/`
directly, through the proxy or not, for example to fetch the CA
certificate. Such requests are answered here instead, like a built-in
page: `/` explains what the address is and, opened as `http://phantom/`
through the proxy, checks whether the browser trusts the CA (by fetching
`https://phantom/ca-check`, `own_tls`); `/ca.pem` downloads the CA
certificate to trust, anything else is a short 404. Nothing is captured.
"""

from typing import Optional
from urllib.parse import urlsplit

from aiohttp import web

from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings


OWN_NAME = 'phantom'

LOOPBACK = frozenset({'localhost', '127.0.0.1', '::1'})

WILDCARD = frozenset({'0.0.0.0', '::', ''})

CA_PATHS = frozenset({'/ca.pem', '/cert', '/ca', '/api/v1/proxy/ca.pem'})

PAGE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Phantom proxy</title>
<style>
body {{ font: 15px/1.6 system-ui, sans-serif; background: #111; color: #ddd; max-width: 560px; margin: 12vh auto; padding: 0 24px; }}
h1 {{ font-size: 20px; color: #fff; margin: 0 0 8px; }}
a {{ color: #e5533d; }}
code {{ background: #222; padding: 1px 6px; border-radius: 5px; }}
.check {{ padding: 10px 14px; border-radius: 8px; background: #1a1a1a; }}
.ok {{ color: #7fd48a; }}
.no {{ color: #f0a35e; }}
</style></head>
<body>
<h1>This is Phantom's proxy</h1>
<p>It listens on <code>{address}</code> and forwards your browser's traffic; it does not serve pages of its own.</p>
<p><a href="/ca.pem">Download the CA certificate</a> and trust it in your browser or system to read HTTPS traffic.</p>
<p id="ca" class="check">Open <code>http://phantom/</code> with this browser's proxy set to Phantom to check whether it trusts the CA.</p>
<script>
if (location.hostname === 'phantom') {{
  var line = document.getElementById('ca');
  line.textContent = 'Checking whether this browser trusts the CA…';
  fetch('https://phantom/ca-check', {{ cache: 'no-store' }})
    .then(function (answer) {{ return answer.json(); }})
    .then(function () {{ line.textContent = 'This browser trusts Phantom’s CA: HTTPS traffic can be read.'; line.className = 'check ok'; }})
    .catch(function () {{ line.textContent = 'This browser does not trust Phantom’s CA yet. Download it above, trust it, then reload this page.'; line.className = 'check no'; }});
}}
</script>
</body>
</html>
"""


def is_own_target(host: Optional[str], port: Optional[int], settings: ProxySettings) -> bool:
    """
    Whether a request target is the proxy itself.

    Args:
        host: Target host, without brackets.
        port: Target port.
        settings: The listener's settings.

    Returns:
        True for the name `phantom`, or for the listening port on a
        loopback name or the bound address.
    """

    name = (host or '').strip('[]').lower()

    if name == OWN_NAME:
        return True

    if port != settings.port:
        return False

    bound = settings.host.strip('[]').lower()

    return name in LOOPBACK or name == bound or (bound in WILDCARD and name in LOOPBACK)


def own_url_target(url: Optional[str], settings: ProxySettings) -> Optional[str]:
    """
    The path of a plain request aimed at the proxy itself, or None.

    Args:
        url: Absolute target URL of the request.
        settings: The listener's settings.

    Returns:
        The request path when the target is the proxy, else None.
    """

    if not url:
        return None

    parts = urlsplit(url)

    try:
        port = parts.port or (443 if parts.scheme == 'https' else 80)

    except ValueError:
        return None

    return (parts.path or '/') if is_own_target(parts.hostname, port, settings) else None


def own_response(path: str, settings: ProxySettings, certs: CertManager) -> web.Response:
    """
    Answer a request aimed at the proxy itself.

    Args:
        path: Request path.
        settings: The listener's settings, for the address shown.
        certs: Holds the CA certificate.

    Returns:
        The page, the CA certificate, or a 404.
    """

    if path in CA_PATHS:
        with open(certs.ca_cert_path, 'rb') as handle:
            body = handle.read()

        return web.Response(
            body         = body,
            content_type = 'application/x-x509-ca-cert',
            headers      = {'Content-Disposition': 'attachment; filename="phantom-ca.pem"'},
        )

    if path == '/':
        return web.Response(text=PAGE.format(address=f'{settings.host}:{settings.port}'), content_type='text/html')

    return web.Response(status=404, text='Not found. This is Phantom\'s proxy; open / for the CA certificate.\n')
