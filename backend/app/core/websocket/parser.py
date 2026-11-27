"""
Incremental RFC 6455 frame parser for one direction of a relay.

The tunnel relays the bytes of an upgraded connection untouched and hands
a copy of each chunk to `feed`. The parser frames them, unmasks only the
bytes it keeps (or must inflate), joins fragmented messages, inflates
permessage-deflate payloads and reports each message to the session.
Control frames may arrive between the fragments of a data message.

A stream that breaks the framing rules stops the parser (and the
session's recording) with an error; the relay is not affected.
"""

import logging

from dataclasses import dataclass
from typing import Optional

from app.core.websocket.deflate import DeflateParams, Inflater, InflateError
from app.core.websocket.message import is_control
from app.core.websocket.opcodes import Direction, Opcode
from app.core.websocket.session import MessageDraft, WsSessionCapture


KNOWN_OPCODES = frozenset(int(code) for code in Opcode)

logger = logging.getLogger('ph-proxy.websocket')


class FrameError(ValueError):
    """
    Raised when the stream breaks the framing rules.
    """


@dataclass(frozen=True)
class FrameHead:
    """
    A parsed frame header.

    Attributes:
        fin: Last frame of its message.
        rsv1: The compression bit of the first frame.
        opcode: Frame opcode.
        mask: Masking key, None when unmasked.
        length: Payload length.
    """

    fin:    bool
    rsv1:   bool
    opcode: int
    mask:   Optional[bytes]
    length: int


def header_size(header: bytes) -> int:
    """
    Length of a frame header, once its first two bytes are known.

    Args:
        header: Header bytes read so far.

    Returns:
        Total header length in bytes.
    """

    if len(header) < 2:
        return 2

    marker = header[1] & 0x7F
    extended = 2 if marker == 126 else 8 if marker == 127 else 0

    return 2 + extended + (4 if header[1] & 0x80 else 0)


def parse_head(header: bytes) -> FrameHead:
    """
    Decode a complete frame header.

    Args:
        header: Exactly `header_size(header)` bytes.

    Returns:
        FrameHead.
    """

    marker = header[1] & 0x7F
    position = 2
    length = marker

    if marker == 126:
        length = int.from_bytes(header[2:4], 'big')
        position = 4

    elif marker == 127:
        length = int.from_bytes(header[2:10], 'big')
        position = 10

    masked = bool(header[1] & 0x80)

    return FrameHead(
        fin    = bool(header[0] & 0x80),
        rsv1   = bool(header[0] & 0x40),
        opcode = header[0] & 0x0F,
        mask   = bytes(header[position:position + 4]) if masked else None,
        length = length,
    )


def unmask(data: bytes, key: bytes, offset: int) -> bytes:
    """
    XOR a payload chunk with its masking key.

    Args:
        data: Masked bytes.
        key: Four-byte masking key.
        offset: Position of `data` within the frame payload.

    Returns:
        Unmasked bytes.
    """

    if not data:
        return data

    shift = offset % 4
    rotated = key[shift:] + key[:shift]
    pattern = (rotated * (len(data) // 4 + 1))[:len(data)]

    return (int.from_bytes(data, 'big') ^ int.from_bytes(pattern, 'big')).to_bytes(len(data), 'big')


class FrameParser:
    """
    Frames, unmasks and joins the messages of one direction.

    Attributes:
        direction: Sender of the bytes fed.
        failed: Parsing stopped.
    """

    def __init__(self, session: WsSessionCapture, direction: Direction, deflate: Optional[DeflateParams] = None):
        self.session = session
        self.direction = direction
        self.failed = False
        self.inflater = Inflater(deflate.resets(direction)) if deflate is not None else None

        self._header = bytearray()
        self._head: Optional[FrameHead] = None
        self._remaining = 0
        self._offset = 0
        self._message: Optional[MessageDraft] = None
        self._draft: Optional[MessageDraft] = None

    def feed(self, data: bytes) -> None:
        """
        Parse the next relayed bytes; never raises.

        Args:
            data: Bytes as relayed.
        """

        if self.failed or not self.session.active or not data:
            return

        try:
            self._consume(bytes(data))

        except FrameError as error:
            self.failed = True
            self.session.fail(f'{self.direction.value} stream: {error}')

        except Exception:
            logger.exception('WebSocket frame parser failed')
            self.failed = True
            self.session.fail(f'{self.direction.value} stream: parser error')

    def finish(self) -> None:
        """
        The stream ended: abandon a message cut off in the middle.
        """

        for draft in {id(item): item for item in (self._draft, self._message) if item is not None}.values():
            draft.discard()

        self._draft = None
        self._message = None

    def _consume(self, data: bytes) -> None:
        """
        Walk through a chunk, frame by frame.
        """

        position = 0

        while position < len(data):
            if self._head is None:
                position = self._read_header(data, position)

                if self._head is None:
                    return

                self._start_frame()

                if self._remaining == 0:
                    self._end_frame()

                continue

            take = min(self._remaining, len(data) - position)

            self._payload(data[position:position + take])

            position += take
            self._remaining -= take

            if self._remaining == 0:
                self._end_frame()

    def _read_header(self, data: bytes, position: int) -> int:
        """
        Collect header bytes; sets `_head` once complete.

        Returns:
            Position after the bytes taken.
        """

        while len(self._header) < header_size(self._header):
            take = min(header_size(self._header) - len(self._header), len(data) - position)

            if take <= 0:
                return position

            self._header += data[position:position + take]
            position += take

        self._head = parse_head(bytes(self._header))
        self._header = bytearray()

        return position

    def _start_frame(self) -> None:
        """
        Check a new frame and find the message it belongs to.

        Raises:
            FrameError: Reserved opcode, invalid control frame or broken
                fragmentation.
        """

        head = self._head

        if head.opcode not in KNOWN_OPCODES:
            raise FrameError(f'reserved opcode {head.opcode}')

        if is_control(head.opcode):
            if not head.fin or head.length > 125:
                raise FrameError('control frames must be single frames of at most 125 bytes')

            draft = self.session.begin(self.direction, head.opcode, head.mask is not None)

        elif head.opcode == Opcode.CONTINUATION:
            if self._message is None:
                raise FrameError('continuation frame without a message')

            draft = self._message

        else:
            if self._message is not None:
                raise FrameError('new message inside a fragmented one')

            draft = self.session.begin(self.direction, head.opcode, head.mask is not None, head.rsv1)
            draft.inflated = head.rsv1 and self.inflater is not None and not self.inflater.failed
            self._message = draft

        draft.frame(head.length)

        self._draft = draft
        self._remaining = head.length
        self._offset = 0

    def _payload(self, chunk: bytes) -> None:
        """
        Handle payload bytes of the current frame.
        """

        draft = self._draft
        head = self._head
        inflating = draft.compressed and draft.inflated
        lost = inflating and self.inflater.failed

        if lost or (not inflating and not draft.wants):
            draft.skip(len(chunk))
            self._offset += len(chunk)

            return

        plain = unmask(chunk, head.mask, self._offset) if head.mask else chunk
        self._offset += len(chunk)

        if inflating:
            self._inflate(draft, plain, last=False)

            return

        draft.feed(plain)

    def _inflate(self, draft: MessageDraft, data: bytes, last: bool) -> None:
        """
        Inflate compressed payload bytes into a draft.
        """

        try:
            pieces = self.inflater.end() if last else self.inflater.feed(data)

            for piece in pieces:
                draft.feed(piece)

        except InflateError:
            draft.cut = True
            draft.inflated = draft.size > 0

    def _end_frame(self) -> None:
        """
        Finish the current frame and, with its last frame, its message.
        """

        head = self._head
        draft = self._draft

        self._head = None
        self._draft = None

        if is_control(head.opcode):
            draft.end()

            return

        if not head.fin:
            return

        if draft.compressed and draft.inflated and not self.inflater.failed:
            self._inflate(draft, b'', last=True)

        self._message = None
        draft.end()
