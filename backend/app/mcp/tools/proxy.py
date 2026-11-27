"""
Proxy tools: listener control, settings, CA certificate, HTTP history and
replay.

The proxy is the one embedded in the backend; starting it here starts it
for the interface too, and captured flows appear in both.
"""

import base64

from pathlib import Path
from typing import Annotated, Any, Dict, List, Optional, Tuple

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from pydantic import Field

from app.mcp.toolkit import Toolkit
from app.mcp.tools.params import BodyChars, FlowId, VaultId
from app.repositories import FlowFilter
from app.schemas.proxy import (
    BodyPart,
    FlowDetail,
    HostSummary,
    MessageBody,
    ProxyListenSettings,
    ProxyListenUpdate,
    ProxyStatus,
    ReplayRequest,
)


BODY_CHARS = 20_000

BODY_BYTES = 64 * 1024

BODY_BYTES_MAX = 1024 * 1024


def clipped_body(body: Optional[MessageBody], limit: int) -> Optional[Dict[str, Any]]:
    """
    Serialise a display body, cutting long content.

    Base64 content is cut on a 4-character boundary so it stays decodable.

    Args:
        body: Body prepared for display, or None.
        limit: Maximum characters of content.

    Returns:
        The body with `clipped` and `content_chars` added, or None.
    """

    if body is None:
        return None

    data = body.model_dump(mode='json')
    length = len(body.content)
    cut = limit if body.encoding == 'utf-8' else limit - limit % 4

    data['content_chars'] = length
    data['clipped'] = length > cut

    if length > cut:
        data['content'] = body.content[:cut]

    return data


def clipped_flow(flow: FlowDetail, limit: int) -> Dict[str, Any]:
    """
    Serialise a flow with clipped bodies.

    Args:
        flow: Flow detail.
        limit: Maximum characters per body.

    Returns:
        JSON-compatible flow.
    """

    data = flow.model_dump(mode='json')

    data['request_body'] = clipped_body(flow.request_body, limit)
    data['response_body'] = clipped_body(flow.response_body, limit)

    return data


def certificate_info(path: str, download_url: str, include_pem: bool) -> Dict[str, Any]:
    """
    Describe the interception CA certificate (never its key).

    Args:
        path: PEM file of the CA certificate.
        download_url: API path serving the certificate.
        include_pem: Include the PEM text.

    Returns:
        Subject, validity, fingerprint and optionally the PEM.
    """

    pem = Path(path).read_bytes()
    certificate = x509.load_pem_x509_certificate(pem)

    info: Dict[str, Any] = {
        'download_url':       download_url,
        'subject':            certificate.subject.rfc4514_string(),
        'issuer':             certificate.issuer.rfc4514_string(),
        'serial_number':      format(certificate.serial_number, 'x'),
        'not_before':         certificate.not_valid_before_utc.isoformat(),
        'not_after':          certificate.not_valid_after_utc.isoformat(),
        'sha256_fingerprint': certificate.fingerprint(hashes.SHA256()).hex(':').upper(),
    }

    if include_pem:
        info['pem'] = pem.decode('ascii')

    return info


def register(toolkit: Toolkit) -> None:
    """
    Register the proxy, history and replay tools.

    Args:
        toolkit: Tool registry bound to the runtime.
    """

    runtime = toolkit.container.proxy

    @toolkit.tool('proxy_status', read_only=True)
    async def proxy_status() -> ProxyStatus:
        """
        Current state of the intercepting proxy.

        Returns:
            {running, host, port (what a browser should use), bind_host,
            bind_port, vault_id (capture vault), ca_cert_url, error,
            intercepting, held}.
        """

        return runtime.status()

    @toolkit.tool('proxy_start', idempotent=True)
    async def proxy_start(vault_id: Annotated[int, Field(description='Vault that receives captured traffic.')]) -> ProxyStatus:
        """
        Start the proxy listener capturing into a vault (or switch the vault if it already runs).

        Traffic is captured for every host; flows are flagged in_scope by the
        vault scope. Fails with "unavailable" when the port cannot be bound.

        Returns:
            New proxy status.
        """

        return await runtime.start(vault_id)

    @toolkit.tool('proxy_stop', idempotent=True)
    async def proxy_stop() -> ProxyStatus:
        """
        Stop the proxy listener. History is kept; held intercept messages are forwarded unchanged.

        Returns:
            New proxy status.
        """

        return await runtime.stop()

    @toolkit.tool('proxy_set_vault', idempotent=True)
    async def proxy_set_vault(vault_id: Annotated[int, Field(description='Vault that receives future captured traffic.')]) -> ProxyStatus:
        """
        Route future captured traffic to another vault (the active capture vault).

        Returns:
            New proxy status.
        """

        return await runtime.set_vault(vault_id)

    @toolkit.tool('proxy_settings_get', read_only=True)
    async def proxy_settings_get() -> ProxyListenSettings:
        """
        Listener address and the local interfaces it may bind to.

        Returns:
            {host, port, configurable, exposed, interfaces [{address, label}],
            advertise_host, advertise_port}.
        """

        return runtime.listen_settings()

    @toolkit.tool('proxy_settings_update', idempotent=True)
    async def proxy_settings_update(
        host: Annotated[str, Field(description='One of the interface addresses from proxy_settings_get, e.g. "127.0.0.1".')],
        port: Annotated[int, Field(ge=1, le=65535, description='TCP port.')],
    ) -> ProxyListenSettings:
        """
        Change the listener address; a running proxy moves to it at once.

        Binding to 0.0.0.0 or a LAN address exposes the MITM proxy to other
        machines (`exposed` in the result); only do that when the user asks.
        Fails with "invalid_state" when the deployment fixes the address.

        Returns:
            New listener settings.
        """

        payload = ProxyListenUpdate.model_validate({'host': host, 'port': port})

        return await runtime.configure(payload.host, payload.port)

    @toolkit.tool('proxy_ca_certificate', read_only=True)
    async def proxy_ca_certificate(
        include_pem: Annotated[bool, Field(description='Include the PEM text of the certificate.')] = False,
    ) -> Dict[str, Any]:
        """
        The interception CA certificate that clients must trust to have HTTPS inspected.

        Only the public certificate is returned, never the private key.

        Returns:
            {download_url, subject, issuer, serial_number, not_before,
            not_after, sha256_fingerprint, pem?}.
        """

        return certificate_info(runtime.certs.ca_cert_path, runtime.status().ca_cert_url, include_pem)

    @toolkit.tool('flow_list', read_only=True)
    async def flow_list(
        vault_id:     VaultId,
        before_id:    Annotated[Optional[int], Field(description='Cursor: only flows with a smaller id (use next_before_id).')] = None,
        in_scope:     Annotated[Optional[bool], Field(description='Only in-scope (true) or out-of-scope (false) flows.')] = None,
        host:         Annotated[Optional[str], Field(description='Exact host.', max_length=255)] = None,
        method:       Annotated[Optional[str], Field(description='HTTP method, e.g. "POST".', max_length=16)] = None,
        status_class: Annotated[Optional[int], Field(ge=1, le=5, description='Status class: 2 = 2xx, 4 = 4xx, ...')] = None,
        search:       Annotated[Optional[str], Field(description='Substring of host, path or query.', max_length=255)] = None,
        limit:        Annotated[int, Field(ge=1, le=1000, description='Page size.')] = 50,
    ) -> Dict[str, Any]:
        """
        Page through the vault's HTTP history (proxy captures and replays), newest first.

        Pass next_before_id back as before_id to get the next page; it is
        null on the last page.

        Returns:
            {flows: [FlowSummary {id, source, method, scheme, host, port, path,
            query, status_code, response_size, mime_type, duration_ms,
            in_scope, error, intercepted, edited, created_at}], next_before_id}.
        """

        criteria = FlowFilter(
            before_id    = before_id,
            in_scope     = in_scope,
            host         = host,
            method       = method,
            status_class = status_class,
            search       = search,
            limit        = limit,
        )

        async with toolkit.services() as services:
            flows = await services.proxy.history(vault_id, criteria)

        return {
            'flows':          flows,
            'next_before_id': flows[-1].id if len(flows) == limit else None,
        }

    @toolkit.tool('flow_hosts', read_only=True)
    async def flow_hosts(vault_id: VaultId) -> List[HostSummary]:
        """
        Hosts seen in the vault's HTTP history with request counts.

        Returns:
            [{host, in_scope, count}].
        """

        async with toolkit.services() as services:
            return await services.proxy.hosts(vault_id)

    @toolkit.tool('flow_get', read_only=True)
    async def flow_get(vault_id: VaultId, flow_id: FlowId, max_body_chars: BodyChars = BODY_CHARS) -> Dict[str, Any]:
        """
        Full request and response of one flow, with bodies prepared for reading.

        Bodies have content codings (gzip, br, ...) removed for display:
        `content` is UTF-8 text or base64 (`encoding`), `decoded` tells whether
        a coding was removed, `truncated` whether storage kept only the start,
        `clipped` whether this answer cut the content. The exact stored bytes
        (raw, still encoded) are available from flow_body.

        Returns:
            FlowDetail: summary fields plus url, http_version,
            request_headers / response_headers ([[name, value]]),
            request_body / response_body.
        """

        async with toolkit.services() as services:
            flow = await services.proxy.get(vault_id, flow_id)

        return clipped_flow(flow, max_body_chars)

    @toolkit.tool('flow_body', read_only=True)
    async def flow_body(
        vault_id:  VaultId,
        flow_id:   FlowId,
        part:      Annotated[BodyPart, Field(description='"request" or "response".')],
        decoded:   Annotated[bool, Field(description='Remove content codings first; false returns the raw stored bytes.')] = False,
        offset:    Annotated[int, Field(ge=0, description='First byte to return.')] = 0,
        max_bytes: Annotated[int, Field(ge=1, le=BODY_BYTES_MAX, description='Maximum bytes to return (up to 1 MiB).')] = BODY_BYTES,
    ) -> Dict[str, Any]:
        """
        Exact bytes of a stored body as base64, in slices.

        Use for binary content or when flow_get clipped a body. Request the
        next slice with offset = offset + length while `more` is true.

        Returns:
            {flow_id, part, decoded, media_type, filename, total_bytes, offset,
            length, more, data (base64)}.
        """

        async with toolkit.services() as services:
            body = await services.proxy.body(vault_id, flow_id, part, decoded)

        chunk = body.data[offset:offset + max_bytes]

        return {
            'flow_id':     flow_id,
            'part':        part,
            'decoded':     decoded,
            'media_type':  body.media_type,
            'filename':    body.filename,
            'total_bytes': len(body.data),
            'offset':      offset,
            'length':      len(chunk),
            'more':        offset + len(chunk) < len(body.data),
            'data':        base64.b64encode(chunk).decode('ascii'),
        }

    @toolkit.tool('flow_replay', open_world=True)
    async def flow_replay(
        vault_id:       VaultId,
        method:         Annotated[str, Field(description='HTTP method, e.g. "GET".')],
        url:            Annotated[str, Field(description='Absolute URL; the host must be in the vault scope.')],
        headers:        Annotated[Optional[List[Tuple[str, str]]], Field(description='Ordered [[name, value]] pairs; Content-Length is recomputed.')] = None,
        body:           Annotated[Optional[str], Field(description='Request body as UTF-8 text.')] = None,
        timeout:        Annotated[int, Field(ge=1, le=300, description='Seconds to wait for the response.')] = 30,
        max_body_chars: BodyChars = BODY_CHARS,
    ) -> Dict[str, Any]:
        """
        Send an HTTP request (the Repeater) and record it in the vault's history.

        Copy method, URL, headers and body from flow_get to resend a captured
        request, changed or not. Redirects are not followed and TLS
        certificates are not verified. Network failures are reported in the
        flow's `error` field, not as a tool error. Fails with "out_of_scope"
        when the host is outside the vault scope.

        Returns:
            The recorded flow, like flow_get (source "replay").
        """

        payload = ReplayRequest.model_validate({
            'method':  method,
            'url':     url,
            'headers': headers or [],
            'body':    body,
            'timeout': timeout,
        })

        async with toolkit.services() as services:
            flow = await services.proxy.replay(vault_id, payload)

        return clipped_flow(flow, max_body_chars)

    @toolkit.tool('flow_clear', destructive=True)
    async def flow_clear(vault_id: VaultId) -> Dict[str, Any]:
        """
        Delete the whole HTTP history of a vault. Confirm with the user first.

        Returns:
            {deleted: number of flows}.
        """

        async with toolkit.services() as services:
            return {'deleted': await services.proxy.clear(vault_id)}
