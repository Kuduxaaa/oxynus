"""
Receiver of captured WebSocket sessions.

A sink that also implements `open_websocket` records WebSocket frames: the
proxy hands it the finished handshake exchange (instead of `submit`) and
gets back the session capture it feeds while relaying. A sink without it
receives only the handshake, through `submit`.
"""

from typing import Optional, Protocol

from app.core.proxy.capture import CapturedExchange
from app.core.websocket import WsSessionCapture


class WebSocketSink(Protocol):
    """
    Receiver of WebSocket sessions.
    """

    def open_websocket(
        self,
        exchange:   CapturedExchange,
        extensions: Optional[str],
        protocol:   Optional[str],
    ) -> Optional[WsSessionCapture]:
        """
        Accept a finished handshake without blocking and start a session.

        Args:
            exchange: The upgrade exchange (status 101).
            extensions: Negotiated `Sec-WebSocket-Extensions`.
            protocol: Negotiated subprotocol.

        Returns:
            The session to feed, or None when frames are not recorded.
        """
