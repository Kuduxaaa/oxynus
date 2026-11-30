"""
Captured request and response bodies, stored apart from the flows that
refer to them (`docs/guides/proxy/capture.md`).

A body is kept once per content: its SHA-256 is the key, so the same
script, image or answer captured a thousand times is stored once, and
flows point at it by hash (`ProxyFlow.request_sha`, `response_sha`).
Listing history reads flow rows without touching bodies; the integrity
check recomputes every hash; bodies no flow refers to any more are
removed (`repositories/flow_blobs.py`).
"""

from sqlalchemy import Column, DateTime, Integer, LargeBinary, String, func

from app.database import Base


class FlowBlob(Base):
    """
    One stored body.

    Attributes:
        sha256: Hex SHA-256 of `data`, the key.
        size: Bytes stored.
        data: The body as recorded (possibly truncated by the capture
            limit, possibly with its content coding).
        created_at: When it was first stored.
    """

    __tablename__ = 'flow_blobs'

    sha256 = Column(String(64), primary_key=True)
    size = Column(Integer, nullable=False)
    data = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
