"""
A minimal local SMTP server for tests: it accepts one message at a time
over plain SMTP (EHLO, MAIL, RCPT, DATA, QUIT) and keeps what it got.
"""

import socketserver
import threading

from typing import Any, Dict, List


class Mailbox:
    """
    The server and the messages it received.
    """

    def __init__(self) -> None:
        self.messages: List[Dict[str, Any]] = []
        owner = self

        class Handler(socketserver.StreamRequestHandler):
            def reply(self, line: str) -> None:
                self.wfile.write((line + '\r\n').encode('ascii'))

            def handle(self) -> None:
                self.reply('220 test ESMTP')
                sender, recipients = '', []

                while True:
                    line = self.rfile.readline().decode('utf-8', 'replace').rstrip('\r\n')

                    if not line:
                        return

                    verb = line.split(' ', 1)[0].upper()

                    if verb in ('EHLO', 'HELO'):
                        self.reply('250 test')
                    elif verb == 'MAIL':
                        sender = line.split(':', 1)[1].strip()
                        self.reply('250 OK')
                    elif verb == 'RCPT':
                        recipients.append(line.split(':', 1)[1].strip().strip('<>'))
                        self.reply('250 OK')
                    elif verb == 'DATA':
                        self.reply('354 go ahead')
                        data = []

                        while True:
                            chunk = self.rfile.readline().decode('utf-8', 'replace')

                            if chunk in ('.\r\n', '.\n', ''):
                                break

                            data.append(chunk)

                        owner.messages.append({'from': sender, 'to': recipients, 'data': ''.join(data)})
                        self.reply('250 queued')
                    elif verb == 'QUIT':
                        self.reply('221 bye')
                        return
                    else:
                        self.reply('250 OK')

        self.server = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.server.block_on_close = False
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
