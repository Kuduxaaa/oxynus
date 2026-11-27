"""
permessage-deflate (RFC 7692) for captured messages.

Browsers usually negotiate permessage-deflate, so the payloads relayed in
a tunnel are compressed. The proxy relays them untouched; for the record
it inflates a copy, per direction, with the same context rules the peers
use: the shared window is kept across messages unless the
`<sender>_no_context_takeover` parameter was negotiated.

Inflation is bounded: a message that inflates past `MAX_INFLATED_BYTES`
stops the inflater of its direction for the rest of the session (its
context is lost), and later compressed messages are kept as sent.
"""

import zlib

from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

from app.core.websocket.limits import INFLATE_CHUNK, MAX_INFLATED_BYTES
from app.core.websocket.opcodes import Direction


TAIL = b'\x00\x00\xff\xff'


class InflateError(ValueError):
    """
    Raised when a compressed message cannot be inflated.
    """


@dataclass(frozen=True)
class DeflateParams:
    """
    Negotiated permessage-deflate parameters.

    Attributes:
        client_no_context_takeover: The client resets its context after
            every message.
        server_no_context_takeover: The server resets its context after
            every message.
    """

    client_no_context_takeover: bool = False
    server_no_context_takeover: bool = False

    def resets(self, direction: Direction) -> bool:
        """
        Whether the sender of a direction resets its context per message.
        """

        if direction == Direction.CLIENT:
            return self.client_no_context_takeover

        return self.server_no_context_takeover


def negotiated(headers: List[Tuple[str, str]]) -> Optional[DeflateParams]:
    """
    permessage-deflate parameters accepted in a 101 response.

    Args:
        headers: Response headers of the handshake.

    Returns:
        DeflateParams, or None when the server did not accept the
        extension.
    """

    for name, value in headers:
        if name.lower() != 'sec-websocket-extensions':
            continue

        for offer in value.split(','):
            parts = [part.strip().lower() for part in offer.split(';')]

            if parts[0] != 'permessage-deflate':
                continue

            options = {part.split('=', 1)[0].strip() for part in parts[1:]}

            return DeflateParams(
                client_no_context_takeover = 'client_no_context_takeover' in options,
                server_no_context_takeover = 'server_no_context_takeover' in options,
            )

    return None


class Inflater:
    """
    Inflates the compressed messages of one direction.

    Attributes:
        resets: Start a new context for every message.
        failed: Inflation stopped for good.
    """

    def __init__(self, resets: bool):
        self.resets = resets
        self.failed = False
        self._inflater = zlib.decompressobj(-zlib.MAX_WBITS)
        self._produced = 0

    def feed(self, data: bytes) -> Iterator[bytes]:
        """
        Inflate the next compressed bytes of the current message.

        Args:
            data: Compressed payload bytes (unmasked).

        Yields:
            Inflated pieces of at most `INFLATE_CHUNK` bytes.

        Raises:
            InflateError: The data is not valid deflate, or the message
                inflates past `MAX_INFLATED_BYTES`.
        """

        pending = data

        while True:
            try:
                piece = self._inflater.decompress(pending, INFLATE_CHUNK)

            except zlib.error as error:
                self.failed = True

                raise InflateError(f'permessage-deflate payload is invalid: {error}') from error

            pending = self._inflater.unconsumed_tail
            self._produced += len(piece)

            if self._produced > MAX_INFLATED_BYTES:
                self.failed = True

                raise InflateError(f'a message inflates past {MAX_INFLATED_BYTES:,} bytes')

            if piece:
                yield piece

            if not pending and len(piece) < INFLATE_CHUNK:
                break

    def end(self) -> Iterator[bytes]:
        """
        Finish the current message (the sender removed the deflate tail).

        Yields:
            The last inflated pieces.

        Raises:
            InflateError: As for `feed`.
        """

        yield from self.feed(TAIL)

        self._produced = 0

        if self.resets:
            self._inflater = zlib.decompressobj(-zlib.MAX_WBITS)
