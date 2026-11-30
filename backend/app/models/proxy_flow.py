import enum

from sqlalchemy import (
    Boolean,
    Column,
    Enum as SaEnum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    LargeBinary,
    String,
    Text,
    false,
)

from sqlalchemy.orm import relationship, backref

from app.models.base import BaseModel


class FlowSource(str, enum.Enum):
    """
    How a flow entered the history.

    PROXY flows were captured by the intercepting proxy; REPLAY flows were
    sent from the workstation's replay tool; IMPORT flows were read from a
    HAR file (`docs/guides/proxy/har.md`); INTRUDER flows are attack results a user
    saved to history (`docs/guides/intruder.md`); SCAN flows are requests a
    scan sent, recorded when the scan asks for it (`docs/guides/scans.md`).
    """

    PROXY    = 'proxy'
    REPLAY   = 'replay'
    IMPORT   = 'import'
    INTRUDER = 'intruder'
    SCAN     = 'scan'


class FlowKind(str, enum.Enum):
    """
    What a flow recorded.

    HTTP flows are request/response exchanges; WEBSOCKET flows are the
    upgrade handshake of a WebSocket session, whose messages are stored in
    `ws_frames` with a summary in `ws_sessions` (`docs/guides/proxy/websocket.md`).
    Stored as the value, so the column needs no database enum type.
    """

    HTTP      = 'http'
    WEBSOCKET = 'websocket'


class ProxyFlow(BaseModel):
    """
    One HTTP request/response exchange in a vault's history.

    Bodies are stored as raw bytes, truncated to the configured body limit;
    the `*_truncated` flags record when that happened. Headers are stored as
    ordered lists of [name, value] pairs so duplicates (Set-Cookie) survive.
    `intercepted` and `edited` record that a side of the exchange was held in
    intercept and edited before it was sent; the stored messages are always
    the ones that were actually sent. `import_batch` names the HAR import
    an imported flow came from. Retention prunes by `created_at` per vault
    (`ix_flow_vault_created`, `docs/guides/proxy/capture.md`). `kind` is 'websocket' for
    the handshake of a WebSocket session; its frames go with the flow
    (ON DELETE CASCADE).
    """

    __tablename__ = 'proxy_flows'

    vault_id = Column(Integer, ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False, index=True)
    vault = relationship('Vault', backref=backref('proxy_flows', cascade='all, delete-orphan', passive_deletes=True))

    source = Column(SaEnum(FlowSource), default=FlowSource.PROXY, nullable=False)

    method = Column(String(16), nullable=False)
    scheme = Column(String(8), nullable=False)
    host = Column(String(255), nullable=False, index=True)
    port = Column(Integer, nullable=False)
    path = Column(Text, nullable=False)
    query = Column(Text, nullable=True)
    http_version = Column(String(16), nullable=True)

    request_headers = Column(JSON, default=lambda: [])
    request_body = Column(LargeBinary, nullable=True)
    request_size = Column(Integer, default=0)
    request_truncated = Column(Boolean, default=False)

    status_code = Column(Integer, nullable=True, index=True)
    response_headers = Column(JSON, default=lambda: [])
    response_body = Column(LargeBinary, nullable=True)
    response_size = Column(Integer, default=0)
    response_truncated = Column(Boolean, default=False)
    mime_type = Column(String(255), nullable=True)

    duration_ms = Column(Integer, nullable=True)
    in_scope = Column(Boolean, default=False, nullable=False, index=True)
    error = Column(Text, nullable=True)

    intercepted = Column(Boolean, default=False, server_default=false(), nullable=False)
    edited = Column(Boolean, default=False, server_default=false(), nullable=False)

    import_batch = Column(String(32), nullable=True)
    session_label = Column(String(64), nullable=True)

    kind = Column(String(16), default=FlowKind.HTTP.value, server_default=FlowKind.HTTP.value, nullable=False)

    __table_args__ = (
        Index('ix_flow_vault_id_desc', 'vault_id', 'id'),
        Index('ix_flow_vault_created', 'vault_id', 'created_at'),
        Index('ix_flow_vault_label', 'vault_id', 'session_label'),
    )

    def __repr__(self) -> str:
        """
        Text representation of a flow.
        """

        return f'<ProxyFlow {self.method} {self.scheme}://{self.host}{self.path} -> {self.status_code}>'

    @property
    def url(self) -> str:
        """
        Full request URL.

        Returns:
            Absolute URL including non-default port and query string.
        """

        default_port = 443 if self.scheme == 'https' else 80
        netloc = self.host if self.port == default_port else f'{self.host}:{self.port}'
        query = f'?{self.query}' if self.query else ''

        return f'{self.scheme}://{netloc}{self.path}{query}'
