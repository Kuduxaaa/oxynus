"""
Recording one WebSocket session within its limits.

A relay (the frame parser of a tunnel, or the message relay of the plain
path) opens a `MessageDraft` per message and feeds it payload bytes; the
session decides what is kept:

- each payload keeps at most `payload_bytes` (the capture body limit);
- the session stores at most `max_bytes` payload bytes in total; later
  payloads are cut (flagged truncated) but their metadata is kept;
- the session records at most `max_frames` messages; later ones are
  only counted as dropped;
- every kept byte is reserved from the shared capture memory budget
  until the writer has stored it.

Finished messages are handed to `deliver`, which must not block and
returns False when it cannot take the message (it is then dropped). The
relay itself is never slowed down or changed.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Dict, Optional

from app.core.proxy.capture_budget import MemoryBudget
from app.core.websocket.buffer import PayloadBuffer
from app.core.websocket.message import WsMessage, close_payload, parse_close
from app.core.websocket.opcodes import Direction, Opcode


Deliver = Callable[[WsMessage], bool]


@dataclass(frozen=True)
class WsLimits:
    """
    Bounds of one session.

    Attributes:
        payload_bytes: Bytes kept per message.
        max_frames: Messages recorded per session.
        max_bytes: Payload bytes stored per session.
        budget: Shared capture memory budget, if any.
    """

    payload_bytes: int
    max_frames:    int
    max_bytes:     int
    budget:        Optional[MemoryBudget] = None


class MessageDraft:
    """
    A message being relayed.

    Attributes:
        direction: Sender.
        opcode: Message opcode.
        masked: Frames were masked.
        compressed: Sent with permessage-deflate.
        inflated: Payload bytes fed so far were inflated.
        recording: The message will be stored (within the frame cap).
        size: Payload bytes seen (inflated when inflated).
        wire_size: Payload bytes on the wire.
        fragments: Frames seen.
        cut: Data was discarded.
    """

    def __init__(
        self,
        session:    'WsSessionCapture',
        direction:  Direction,
        opcode:     int,
        masked:     bool,
        compressed: bool,
    ):
        self.session = session
        self.direction = direction
        self.opcode = opcode
        self.masked = masked
        self.compressed = compressed
        self.inflated = compressed
        self.recording = session.accepting
        self.size = 0
        self.wire_size = 0
        self.fragments = 0
        self.cut = False
        self.buffer: Optional[PayloadBuffer] = None

        if self.recording:
            self.buffer = PayloadBuffer(session.limits.payload_bytes, session.limits.budget)

    @property
    def wants(self) -> bool:
        """
        Whether more payload bytes would be kept.
        """

        return self.buffer is not None and not self.buffer.full and self.session.room > 0

    def frame(self, wire_bytes: int) -> None:
        """
        Count one frame of the message.

        Args:
            wire_bytes: Its payload length on the wire.
        """

        self.fragments += 1
        self.wire_size += wire_bytes
        self.session.wire(self.direction, wire_bytes)

    def feed(self, data: bytes) -> None:
        """
        Add payload bytes (unmasked; inflated when compressed).

        Args:
            data: Payload chunk.
        """

        self.size += len(data)

        if self.buffer is None:
            return

        kept = self.buffer.feed(data, self.session.room)
        self.session.kept += kept

    def skip(self, count: int) -> None:
        """
        Count payload bytes that are not kept.

        Args:
            count: Bytes skipped.
        """

        self.size += count

        if self.buffer is not None and count:
            self.buffer.truncated = True

    def end(self) -> None:
        """
        Finish the message and hand it to the session.
        """

        self.session.finish(self)

    def discard(self) -> None:
        """
        Abandon the message (the stream ended inside it).
        """

        if self.buffer is not None:
            self.session.kept -= self.buffer.kept
            self.buffer.release()
            self.buffer = None


class WsSessionCapture:
    """
    Counters, limits and the message sequence of one session.

    Attributes:
        limits: Session bounds.
        active: Messages are still recorded.
        recorded: Messages handed to `deliver`.
        dropped: Messages seen but not recorded.
        kept: Payload bytes kept (pending or stored).
        frames: Frames seen per direction.
        wire_bytes: Payload bytes on the wire per direction.
        extensions: Negotiated `Sec-WebSocket-Extensions`.
        protocol: Negotiated subprotocol.
        opened_at: When the upgrade completed.
        closed_at: When the relay ended.
        close_code: Code of the first close frame.
        close_reason: Reason of the first close frame.
        closed_by: Who sent the first close frame.
        error: Why frame parsing stopped, if it did.
    """

    def __init__(
        self,
        limits:     WsLimits,
        deliver:    Deliver,
        extensions: Optional[str] = None,
        protocol:   Optional[str] = None,
    ):
        self.limits = limits
        self.active = True
        self.recorded = 0
        self.dropped = 0
        self.kept = 0
        self.frames: Dict[Direction, int] = {Direction.CLIENT: 0, Direction.SERVER: 0}
        self.wire_bytes: Dict[Direction, int] = {Direction.CLIENT: 0, Direction.SERVER: 0}
        self.extensions = extensions
        self.protocol = protocol
        self.opened_at = datetime.now(timezone.utc)
        self.closed_at: Optional[datetime] = None
        self.close_code: Optional[int] = None
        self.close_reason: Optional[str] = None
        self.closed_by: Optional[Direction] = None
        self.error: Optional[str] = None
        self.on_close: Callable[[], None] = lambda: None

        self._deliver = deliver
        self._seq = 0

    @property
    def accepting(self) -> bool:
        """
        Whether a new message would be recorded.
        """

        return self.active and self.recorded < self.limits.max_frames

    @property
    def room(self) -> int:
        """
        Payload bytes the session may still keep.
        """

        return self.limits.max_bytes - self.kept

    def begin(self, direction: Direction, opcode: int, masked: bool, compressed: bool = False) -> MessageDraft:
        """
        Start a message.

        Args:
            direction: Sender.
            opcode: Opcode of its first frame.
            masked: Frames are masked.
            compressed: Sent with permessage-deflate.

        Returns:
            MessageDraft to feed.
        """

        return MessageDraft(self, direction, opcode, masked, compressed)

    def wire(self, direction: Direction, size: int) -> None:
        """
        Count one frame on the wire.
        """

        self.frames[direction] += 1
        self.wire_bytes[direction] += size

    def finish(self, draft: MessageDraft) -> None:
        """
        Record a finished message, or count it as dropped.

        Args:
            draft: The finished draft.
        """

        payload = draft.buffer.value() if draft.buffer is not None else b''
        code, reason = parse_close(payload) if draft.opcode == Opcode.CLOSE else (None, None)

        if draft.opcode == Opcode.CLOSE and self.closed_by is None:
            self.closed_by = draft.direction
            self.close_code = code
            self.close_reason = reason

        if draft.buffer is None or not self.accepting:
            draft.discard()
            self.dropped += 1

            return

        self._seq += 1

        message = WsMessage(
            seq          = self._seq,
            direction    = draft.direction,
            opcode       = draft.opcode,
            payload      = payload,
            size         = draft.size,
            wire_size    = draft.wire_size,
            truncated    = draft.buffer.truncated or draft.cut or draft.buffer.kept < draft.size,
            masked       = draft.masked,
            compressed   = draft.compressed,
            inflated     = draft.compressed and draft.inflated,
            fragments    = max(draft.fragments, 1),
            close_code   = code,
            close_reason = reason,
            release      = draft.buffer.release,
        )

        if not self._deliver(message):
            draft.discard()
            self.dropped += 1

            return

        self.recorded += 1

    def record(self, direction: Direction, opcode: int, payload: bytes, masked: bool) -> None:
        """
        Record a whole message at once (the plain path's message relay).

        Args:
            direction: Sender.
            opcode: Opcode.
            payload: Whole payload.
            masked: Frames were masked.
        """

        if not self.active:
            return

        draft = self.begin(direction, opcode, masked)
        draft.frame(len(payload))
        draft.feed(payload)
        draft.end()

    def record_close(self, direction: Direction, code: Optional[int], reason: Optional[str], masked: bool) -> None:
        """
        Record a close frame known by its code and reason.
        """

        self.record(direction, Opcode.CLOSE, close_payload(code, reason), masked)

    def fail(self, error: str) -> None:
        """
        Stop recording because the stream cannot be parsed.

        Args:
            error: What went wrong.
        """

        if self.error is None:
            self.error = error[:500]

        self.active = False

    def stop(self) -> None:
        """
        Stop recording (the handshake was not recorded).
        """

        self.active = False

    def close(self) -> None:
        """
        Mark the relay as ended; safe to call twice.
        """

        if self.closed_at is not None:
            return

        self.closed_at = datetime.now(timezone.utc)
        self.on_close()

