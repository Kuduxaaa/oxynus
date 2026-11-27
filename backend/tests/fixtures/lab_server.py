"""
Intentionally vulnerable HTTP server used by end-to-end tests.

Reflects the `q` query parameter into HTML without escaping, and redirects
`/redirect?to=<url>` anywhere (an open redirect).
"""

import sys

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse


class LabHandler(BaseHTTPRequestHandler):
    """
    Serves one page with a link to a reflecting search endpoint.
    """

    def do_GET(self) -> None:
        """
        Respond to GET requests.
        """

        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == '/redirect' and 'to' in query:
            self.send_response(302)
            self.send_header('Location', query['to'][0])
            self.end_headers()

            return

        body = '<html><body><a href="/search?q=test">search</a>'

        if 'q' in query:
            body += f'<div>Results for {query["q"][0]}</div>'

        body += '</body></html>'

        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args) -> None:
        """
        Silence request logging.
        """


if __name__ == '__main__':
    HTTPServer(('127.0.0.1', int(sys.argv[1])), LabHandler).serve_forever()
