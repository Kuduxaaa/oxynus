"""
Local HTTPS servers for upstream TLS verification tests.

`tls_server()` serves either a self-signed certificate (fails verification
with "self-signed certificate") or a certificate issued by a throwaway CA
whose `ca.pem` can be trusted through a CA bundle.
"""

import datetime
import ipaddress
import ssl
import tempfile
import threading

from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Iterator, List, Optional

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from app.core.proxy.certs import CertManager


BODY = b'secure ok'


class OkHandler(BaseHTTPRequestHandler):
    """
    Answers every GET and POST with 200 and records the path.
    """

    protocol_version = 'HTTP/1.1'

    def _respond(self) -> None:
        """
        Record the request and answer it.
        """

        length = int(self.headers.get('Content-Length') or 0)

        if length:
            self.rfile.read(length)

        self.server.received.append(self.path)

        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(BODY)))
        self.end_headers()
        self.wfile.write(BODY)

    do_GET = _respond
    do_POST = _respond

    def log_message(self, *_args) -> None:
        """
        Keep test output quiet.
        """


@dataclass
class TLSServer:
    """
    A running HTTPS server.

    Attributes:
        url: Base URL (`https://127.0.0.1:<port>`).
        port: TCP port.
        received: Paths of requests that reached the server.
        ca_file: CA that issued the certificate, None when self-signed.
    """

    url:      str
    port:     int
    received: List[str] = field(default_factory=list)
    ca_file:  Optional[str] = None


def self_signed_context(directory: Path) -> ssl.SSLContext:
    """
    Server context with a self-signed certificate for 127.0.0.1.

    Args:
        directory: Where the PEM files are written.

    Returns:
        Server SSL context.
    """

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, '127.0.0.1')])
    now = datetime.datetime.now(datetime.timezone.utc)

    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False)
        .sign(key, hashes.SHA256())
    )

    cert_path = directory / 'self.pem'
    key_path = directory / 'self-key.pem'

    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(
        encoding             = serialization.Encoding.PEM,
        format               = serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm = serialization.NoEncryption(),
    ))

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(str(cert_path), str(key_path))

    return context


@contextmanager
def tls_server(issued_by_ca: bool = False) -> Iterator[TLSServer]:
    """
    Run an HTTPS server on 127.0.0.1.

    Args:
        issued_by_ca: Use a certificate from a throwaway CA instead of a
            self-signed one.

    Yields:
        TLSServer.
    """

    with tempfile.TemporaryDirectory() as directory:
        ca_file: Optional[str] = None

        if issued_by_ca:
            certs = CertManager(str(Path(directory) / 'ca'))
            context = certs.get_context('127.0.0.1')
            ca_file = certs.ca_cert_path

        else:
            context = self_signed_context(Path(directory))

        server = ThreadingHTTPServer(('127.0.0.1', 0), OkHandler)
        server.received = []
        server.socket = context.wrap_socket(server.socket, server_side=True)

        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        port = server.server_address[1]

        try:
            yield TLSServer(f'https://127.0.0.1:{port}', port, server.received, ca_file)

        finally:
            server.shutdown()
            server.server_close()
