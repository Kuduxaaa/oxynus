"""
Forward intercepting proxy handler, split by concern.

| Module | Concern |
|---|---|
| `proxy_handler` | `ProxyHandler`: session lifecycle and request dispatch |
| `base` | Shared configuration, logger and upstream TLS context lookup |
| `plain` | Absolute-form HTTP forwarding with aiohttp, upstream failure mapping |
| `plain_hold` | Intercept hold of a plain-path response |
| `connect` | CONNECT: upstream open, MITM TLS, refusal on TLS verification failure |
| `tunnel` | Exchange-by-exchange relay inside a tunnel |
| `tunnel_hold` | Intercept holds of tunnelled requests and responses |
| `bodies` | Body relay, read-ahead and sending of held bodies |
| `wire` | Header blocks, start lines, chunked/length relay, pipe, verbose log |
| `websocket` | Plain-path WebSocket relay (upstream handshake first, message-level capture) |
| `ws_capture` | WebSocket handshake recording, session capture, frame parsing of a tunnelled session |
| `capture_hooks` | Exchange capture and intercept plan/hold hooks |
"""

from app.core.proxy.handler.proxy_handler import ProxyHandler

__all__ = ['ProxyHandler']
