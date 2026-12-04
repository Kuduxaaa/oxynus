"""
Upstream TLS policy shared by the proxy, replay and scans.

Upstream certificates are verified by default against the system CA store,
with hostname checking. When the system store is empty (some minimal
containers), the `certifi` bundle that ships with httpx is used instead.
An optional CA bundle file is trusted in addition, which is how a lab or
internal CA is added without turning verification off.

Verification is skipped only by deliberate configuration: a host listed in
`insecure_hosts` (exact host or `*.` suffix, see `patterns`), or the global
`allow_insecure` switch. The policy is immutable; a new policy replaces the
old one as a whole. SSL contexts are built once and shared, because loading
a CA store is comparatively slow.
"""

import logging
import os
import ssl

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Dict, Iterable, Optional, Tuple

from app.core.tls.patterns import first_match, normalize_pattern


logger = logging.getLogger('phantom.tls')

MAX_INSECURE_HOSTS = 500


ALPN = ['http/1.1']
"""
Upstream connections speak HTTP/1.1 unless they ask for HTTP/2: a
server that prefers HTTP/2 is asked for HTTP/1.1 by ALPN.
"""

ALPN_H2 = ['h2', 'http/1.1']
"""
What the proxy offers upstream of a CONNECT tunnel when HTTP/2 is on
(`docs/guides/proxy/protocols.md`, "HTTP/2").
"""


def insecure_context(http2: bool = False) -> ssl.SSLContext:
    """
    Client context that accepts any certificate.

    Args:
        http2: Offer HTTP/2 as well as HTTP/1.1 by ALPN.

    Returns:
        Shared context with hostname checking and verification disabled;
        the same object for every call with the same `http2`.
    """

    return _insecure_context(bool(http2))


@lru_cache(maxsize=2)
def _insecure_context(http2: bool) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    context.set_alpn_protocols(ALPN_H2 if http2 else ALPN)

    return context


@lru_cache(maxsize=16)
def _verified_context(ca_bundle: Optional[str], stamp: Optional[int], http2: bool = False) -> ssl.SSLContext:
    """
    Build a verifying client context.

    Args:
        ca_bundle: Extra PEM file of trusted CAs, or None.
        stamp: Modification time of the bundle, part of the cache key so an
            edited bundle is reloaded.
        http2: Offer HTTP/2 as well as HTTP/1.1 by ALPN.

    Returns:
        Context verifying certificates and host names.

    Raises:
        OSError: If the bundle cannot be read.
        ssl.SSLError: If the bundle holds no usable certificate.
    """

    context = ssl.create_default_context()
    context.set_alpn_protocols(ALPN_H2 if http2 else ALPN)

    if context.cert_store_stats().get('x509_ca', 0) == 0:
        _load_certifi(context)

    if ca_bundle:
        context.load_verify_locations(cafile=ca_bundle)

    return context


def _load_certifi(context: ssl.SSLContext) -> None:
    """
    Fall back to the certifi bundle when the system store is empty.

    Args:
        context: Context to extend.
    """

    try:
        import certifi

    except ImportError:
        logger.warning('The system CA store is empty and certifi is not installed; every upstream will fail verification')

        return

    context.load_verify_locations(cafile=certifi.where())


def verified_context(ca_bundle: Optional[str] = None, http2: bool = False) -> ssl.SSLContext:
    """
    Shared verifying client context.

    Args:
        ca_bundle: Extra PEM file of trusted CAs, or None.
        http2: Offer HTTP/2 as well as HTTP/1.1 by ALPN.

    Returns:
        Context verifying certificates and host names.

    Raises:
        OSError: If the bundle cannot be read.
        ssl.SSLError: If the bundle holds no usable certificate.
    """

    stamp = os.stat(ca_bundle).st_mtime_ns if ca_bundle else None

    return _verified_context(ca_bundle, stamp, bool(http2))


def check_ca_bundle(path: str) -> None:
    """
    Make sure a CA bundle can be loaded.

    Args:
        path: PEM file on the backend host.

    Raises:
        ValueError: If the file is missing or holds no CA certificate.
    """

    if not os.path.isfile(path):
        raise ValueError(f'CA bundle {path!r} is not a file on the backend host')

    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(cafile=path)

    except (OSError, ssl.SSLError) as error:
        raise ValueError(f'CA bundle {path!r} cannot be loaded: {getattr(error, "reason", None) or error}') from error

    if context.cert_store_stats().get('x509_ca', 0) == 0:
        raise ValueError(f'CA bundle {path!r} contains no CA certificate')


@dataclass(frozen=True)
class UpstreamTLSPolicy:
    """
    How upstream TLS certificates are checked.

    Attributes:
        allow_insecure: Skip verification for every host.
        insecure_hosts: Canonical patterns of hosts that skip verification.
        ca_bundle: Extra trusted CA file, in addition to the system store.
    """

    allow_insecure: bool            = False
    insecure_hosts: Tuple[str, ...] = field(default_factory=tuple)
    ca_bundle:      Optional[str]   = None

    @classmethod
    def build(
        cls,
        allow_insecure: bool = False,
        insecure_hosts: Iterable[str] = (),
        ca_bundle:      Optional[str] = None,
    ) -> 'UpstreamTLSPolicy':
        """
        Validate and normalize a policy.

        Args:
            allow_insecure: Skip verification for every host.
            insecure_hosts: Exact hosts or `*.` suffix patterns.
            ca_bundle: Extra trusted CA file.

        Returns:
            Policy with canonical, de-duplicated patterns.

        Raises:
            ValueError: On an invalid pattern, too many patterns or an
                unusable CA bundle.
        """

        patterns: list = []

        for pattern in insecure_hosts:
            canonical = normalize_pattern(pattern)

            if canonical not in patterns:
                patterns.append(canonical)

        if len(patterns) > MAX_INSECURE_HOSTS:
            raise ValueError(f'At most {MAX_INSECURE_HOSTS} insecure hosts are allowed')

        bundle = ca_bundle.strip() if ca_bundle and ca_bundle.strip() else None

        if bundle is not None:
            check_ca_bundle(bundle)

        return cls(allow_insecure=bool(allow_insecure), insecure_hosts=tuple(patterns), ca_bundle=bundle)

    @classmethod
    def from_value(cls, value: Any) -> 'UpstreamTLSPolicy':
        """
        Policy from a stored setting value.

        A stored value that no longer validates (for example a CA bundle
        that was deleted) keeps verification on: unusable patterns and the
        bundle are dropped with a warning, `allow_insecure` is kept only
        when it is literally true.

        Args:
            value: JSON value saved under `proxy.tls`, or None.

        Returns:
            The policy; the default (verify everything) for no value.
        """

        if not isinstance(value, dict):
            return cls()

        patterns = []

        for pattern in value.get('insecure_hosts') or []:
            try:
                patterns.append(normalize_pattern(pattern))

            except ValueError:
                logger.warning('Ignoring invalid saved TLS exception %r', pattern)

        bundle = value.get('ca_bundle') if isinstance(value.get('ca_bundle'), str) else None

        if bundle:
            try:
                check_ca_bundle(bundle)

            except ValueError as error:
                logger.warning('Ignoring saved CA bundle: %s', error)
                bundle = None

        return cls(
            allow_insecure = value.get('allow_insecure') is True,
            insecure_hosts = tuple(dict.fromkeys(patterns))[:MAX_INSECURE_HOSTS],
            ca_bundle      = bundle or None,
        )

    def to_value(self) -> Dict[str, Any]:
        """
        Value stored under the `proxy.tls` setting.

        Returns:
            JSON-serialisable dictionary.
        """

        return {
            'allow_insecure': self.allow_insecure,
            'insecure_hosts': list(self.insecure_hosts),
            'ca_bundle':      self.ca_bundle,
        }

    def exception_for(self, host: str) -> Optional[str]:
        """
        Why verification is skipped for a host.

        Args:
            host: Upstream host.

        Returns:
            `'allow_insecure'`, the matching pattern, or None when the host
            is verified.
        """

        if self.allow_insecure:
            return 'allow_insecure'

        return first_match(self.insecure_hosts, host)

    def verifies(self, host: str) -> bool:
        """
        Whether the certificate of a host is verified.

        Args:
            host: Upstream host.

        Returns:
            True unless an exception covers the host.
        """

        return self.exception_for(host) is None

    def context(self, host: str, http2: bool = False) -> ssl.SSLContext:
        """
        Client SSL context for a connection to a host.

        Args:
            host: Upstream host.
            http2: Offer HTTP/2 as well as HTTP/1.1 by ALPN.

        Returns:
            The shared verifying context, or the insecure one for a host
            with an exception. A CA bundle that became unreadable falls
            back to the system store only.
        """

        if not self.verifies(host):
            return insecure_context(http2)

        return self.verifying_context(http2)

    def verifying_context(self, http2: bool = False) -> ssl.SSLContext:
        """
        The verifying context of this policy, whatever the host.

        Returns:
            System store plus the CA bundle; the system store only when the
            bundle became unreadable.
        """

        try:
            return verified_context(self.ca_bundle, http2)

        except (OSError, ssl.SSLError):
            logger.warning('CA bundle %s cannot be loaded; verifying with the system store only', self.ca_bundle)

            return verified_context(None, http2)


DEFAULT_POLICY = UpstreamTLSPolicy()
