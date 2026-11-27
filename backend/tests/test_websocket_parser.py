"""
The frame parser, permessage-deflate inflation and session limits, fed
raw RFC 6455 bytes in arbitrary chunks.
"""

import zlib

from typing import List

from app.core.proxy.capture_budget import MemoryBudget
from app.core.websocket import DeflateParams, Direction, FrameParser, Opcode, WsLimits, WsMessage, WsSessionCapture, negotiated
from tests.websocket_support import frame


MASK = b'\x01\x02\x03\x04'


def session(payload_bytes: int = 1024, max_frames: int = 100, max_bytes: int = 10_000, budget: MemoryBudget = None) -> tuple:
    """
    A session capture collecting its messages in a list.
    """

    messages: List[WsMessage] = []

    def deliver(message: WsMessage) -> bool:
        """
        Keep every message.
        """

        messages.append(message)

        return True

    capture = WsSessionCapture(WsLimits(payload_bytes, max_frames, max_bytes, budget), deliver)

    return capture, messages


def feed_bytewise(parser: FrameParser, data: bytes) -> None:
    """
    Feed one byte at a time, the hardest chunking.
    """

    for index in range(len(data)):
        parser.feed(data[index:index + 1])


def deflate(data: bytes, compressor=None) -> bytes:
    """
    Compress one message as permessage-deflate does (tail removed).
    """

    compressor = compressor or zlib.compressobj(wbits=-zlib.MAX_WBITS)
    out = compressor.compress(data) + compressor.flush(zlib.Z_SYNC_FLUSH)

    assert out.endswith(b'\x00\x00\xff\xff')

    return out[:-4]


def test_masked_fragments_with_interleaved_control_frames_and_long_lengths() -> None:
    """
    A fragmented masked text message with a ping between its fragments,
    a 16-bit and a 64-bit length frame, fed one byte at a time, comes out
    as messages in order with their metadata.
    """

    capture, messages = session(payload_bytes=100_000, max_bytes=1_000_000)
    parser = FrameParser(capture, Direction.CLIENT)
    medium = b'm' * 300
    large = b'L' * 70_000

    data = (
        frame(Opcode.TEXT, b'hel', fin=False, mask=MASK)
        + frame(Opcode.PING, b'are you there', mask=MASK)
        + frame(Opcode.CONTINUATION, b'lo', fin=True, mask=MASK)
        + frame(Opcode.BINARY, medium, mask=MASK)
        + frame(Opcode.BINARY, large, mask=MASK)
        + frame(Opcode.CLOSE, (4001).to_bytes(2, 'big') + b'bye', mask=MASK)
    )

    feed_bytewise(parser, data[:2000])
    parser.feed(data[2000:])

    assert [(item.seq, item.opcode) for item in messages] == [(1, Opcode.PING), (2, Opcode.TEXT), (3, Opcode.BINARY), (4, Opcode.BINARY), (5, Opcode.CLOSE)]
    assert messages[0].payload == b'are you there'
    assert messages[1].payload == b'hello' and messages[1].fragments == 2 and messages[1].masked
    assert messages[2].payload == medium and messages[3].payload == large and messages[3].size == 70_000
    assert (messages[4].close_code, messages[4].close_reason) == (4001, 'bye')
    assert capture.closed_by == Direction.CLIENT and capture.close_code == 4001
    assert capture.frames[Direction.CLIENT] == 6 and capture.error is None


def test_payload_limit_truncates_and_session_caps_bound_frames_and_bytes() -> None:
    """
    A payload keeps the body limit (size stays the wire length); past the
    session byte cap payloads are cut to nothing but still recorded; past
    the frame cap messages are only counted as dropped.
    """

    capture, messages = session(payload_bytes=10, max_frames=4, max_bytes=25)
    parser = FrameParser(capture, Direction.SERVER)

    for index in range(6):
        parser.feed(frame(Opcode.BINARY, bytes([index]) * 40))

    assert [len(item.payload) for item in messages] == [10, 10, 5, 0]
    assert all(item.truncated and item.size == 40 and not item.masked for item in messages)
    assert capture.recorded == 4 and capture.dropped == 2 and capture.kept == 25
    assert capture.wire_bytes[Direction.SERVER] == 240


def test_memory_budget_cuts_payloads_and_is_returned() -> None:
    """
    Payload bytes are reserved from the shared budget; a payload the
    budget cannot hold is cut and counted, and releasing returns it all.
    """

    budget = MemoryBudget(15)
    capture, messages = session(payload_bytes=10, budget=budget)
    parser = FrameParser(capture, Direction.SERVER)

    parser.feed(frame(Opcode.TEXT, b'a' * 10) + frame(Opcode.TEXT, b'b' * 10))

    assert [item.payload for item in messages] == [b'a' * 10, b'b' * 5]
    assert messages[1].truncated and budget.used == 15 and budget.truncations == 1

    for item in messages:
        item.release()

    assert budget.used == 0


def test_permessage_deflate_with_context_takeover_and_without() -> None:
    """
    Compressed messages are inflated per direction, keeping the shared
    window unless the sender resets it per message.
    """

    params = negotiated([('Sec-WebSocket-Extensions', 'permessage-deflate; client_no_context_takeover')])

    assert params == DeflateParams(client_no_context_takeover=True, server_no_context_takeover=False)

    capture, messages = session()
    server = FrameParser(capture, Direction.SERVER, params)
    client = FrameParser(capture, Direction.CLIENT, params)
    shared = zlib.compressobj(wbits=-zlib.MAX_WBITS)

    first = deflate(b'{"hello": "world"}', shared)
    second = deflate(b'{"hello": "world"} again', shared)

    server.feed(frame(Opcode.TEXT, first[:3], fin=False, rsv1=True) + frame(Opcode.CONTINUATION, first[3:]))
    server.feed(frame(Opcode.TEXT, second, rsv1=True))
    client.feed(frame(Opcode.TEXT, deflate(b'one'), rsv1=True, mask=MASK))
    client.feed(frame(Opcode.TEXT, deflate(b'two'), rsv1=True, mask=MASK))

    assert [item.payload for item in messages] == [b'{"hello": "world"}', b'{"hello": "world"} again', b'one', b'two']
    assert all(item.compressed and item.inflated for item in messages)
    assert messages[1].wire_size == len(second) and messages[1].size == len(b'{"hello": "world"} again')


def test_compressed_payload_without_negotiation_is_kept_as_sent() -> None:
    """
    RSV1 without a negotiated extension cannot be inflated: the bytes are
    kept as sent and flagged compressed, not inflated.
    """

    capture, messages = session()
    parser = FrameParser(capture, Direction.SERVER)
    data = deflate(b'payload')

    parser.feed(frame(Opcode.TEXT, data, rsv1=True))

    assert messages[0].payload == data and messages[0].compressed and not messages[0].inflated


def test_protocol_errors_stop_recording_without_raising() -> None:
    """
    A reserved opcode or a continuation without a message stops the
    session's recording with a reason; feeding more is harmless.
    """

    capture, messages = session()
    parser = FrameParser(capture, Direction.CLIENT)

    parser.feed(frame(Opcode.TEXT, b'ok', mask=MASK) + bytes([0x83, 0x80]) + MASK)
    parser.feed(frame(Opcode.TEXT, b'ignored', mask=MASK))

    assert [item.payload for item in messages] == [b'ok']
    assert parser.failed and not capture.active and 'reserved opcode 3' in capture.error

    other, _ = session()
    broken = FrameParser(other, Direction.SERVER)
    broken.feed(frame(Opcode.CONTINUATION, b'x'))

    assert 'continuation frame without a message' in other.error


def test_unfinished_message_is_released_when_the_stream_ends() -> None:
    """
    A message cut off by the end of the stream is not recorded and its
    memory is returned.
    """

    budget = MemoryBudget(1000)
    capture, messages = session(budget=budget)
    parser = FrameParser(capture, Direction.SERVER)

    parser.feed(frame(Opcode.TEXT, b'partial', fin=False))
    parser.feed(frame(Opcode.CONTINUATION, b'more')[:4])
    parser.finish()

    assert messages == [] and budget.used == 0 and capture.kept == 0
