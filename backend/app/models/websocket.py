"""
WebSocket sessions and their frames (`docs/guides/proxy/websocket.md`).

A WebSocket session is the upgrade flow (`ProxyFlow.kind = 'websocket'`)
plus one `WsSession` summary row and its `WsFrame` rows. Both cascade
from the flow, so deleting, pruning or clearing history removes them.
"""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    false,
)

from app.database import Base
from app.models.base import BaseModel


class WsSession(BaseModel):
    """
    Summary of one WebSocket session, kept up to date while it runs.

    Frame counts are recorded messages per direction; byte counts are the
    payload bytes seen on the wire per direction, recorded or not.
    `stored_bytes` is the payload bytes stored in `ws_frames`, which
    retention counts with body bytes. `dropped_frames` were relayed but
    not recorded (session caps, memory budget, write queue). `closed_by`
    names who sent the first close frame; `error` says why frame parsing
    stopped, if it did.
    """

    __tablename__ = 'ws_sessions'

    flow_id = Column(Integer, ForeignKey('proxy_flows.id', ondelete='CASCADE'), nullable=False, unique=True)

    client_frames = Column(Integer, default=0, server_default='0', nullable=False)
    server_frames = Column(Integer, default=0, server_default='0', nullable=False)
    client_bytes = Column(Integer, default=0, server_default='0', nullable=False)
    server_bytes = Column(Integer, default=0, server_default='0', nullable=False)
    stored_bytes = Column(Integer, default=0, server_default='0', nullable=False)
    dropped_frames = Column(Integer, default=0, server_default='0', nullable=False)

    extensions = Column(String(255), nullable=True)
    protocol = Column(String(255), nullable=True)

    opened_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    close_code = Column(Integer, nullable=True)
    close_reason = Column(Text, nullable=True)
    closed_by = Column(String(8), nullable=True)
    error = Column(Text, nullable=True)


class WsFrame(Base):
    """
    One WebSocket message of a session.

    A text or binary message is one row however many frames carried it
    (`fragments`); control frames are rows of their own. `payload` keeps
    at most the capture body limit (`truncated`), unmasked, and inflated
    when it was sent with permessage-deflate (`compressed`, `inflated`).
    `size` is the payload length, `wire_size` its length on the wire.
    Rows carry no created/updated stamps: `observed_at` is when the
    message was relayed.
    """

    __tablename__ = 'ws_frames'

    id = Column(Integer, primary_key=True)
    flow_id = Column(Integer, ForeignKey('proxy_flows.id', ondelete='CASCADE'), nullable=False)
    seq = Column(Integer, nullable=False)

    direction = Column(String(8), nullable=False)
    opcode = Column(SmallInteger, nullable=False)

    payload = Column(LargeBinary, nullable=True)
    size = Column(Integer, default=0, server_default='0', nullable=False)
    wire_size = Column(Integer, default=0, server_default='0', nullable=False)
    truncated = Column(Boolean, default=False, server_default=false(), nullable=False)

    masked = Column(Boolean, default=False, server_default=false(), nullable=False)
    compressed = Column(Boolean, default=False, server_default=false(), nullable=False)
    inflated = Column(Boolean, default=False, server_default=false(), nullable=False)
    fragments = Column(Integer, default=1, server_default='1', nullable=False)

    close_code = Column(Integer, nullable=True)
    close_reason = Column(Text, nullable=True)
    observed_at = Column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        UniqueConstraint('flow_id', 'seq', name='uq_ws_frame_flow_seq'),
        Index('ix_ws_frame_flow_direction', 'flow_id', 'direction', 'seq'),
    )
