"""
Upstream TLS policy from CLI arguments.

Shared by `ph proxy` and `ph scan`: certificates are verified unless
`--insecure`, `--insecure-host` or `--ca-bundle` say otherwise.
"""

from typing import Optional

from app.core.tls import UpstreamTLSPolicy


def tls_policy(args, display) -> Optional[UpstreamTLSPolicy]:
    """
    Build the upstream TLS policy requested on the command line.

    Args:
        args: Parsed CLI arguments with `insecure`, `insecure_host` and
            `ca_bundle`.
        display: Display used to report invalid options and exceptions.

    Returns:
        The policy, or None when an option is invalid (already reported).
    """

    try:
        policy = UpstreamTLSPolicy.build(
            allow_insecure = getattr(args, 'insecure', False),
            insecure_hosts = getattr(args, 'insecure_host', None) or [],
            ca_bundle      = getattr(args, 'ca_bundle', None),
        )

    except ValueError as error:
        display.error(str(error))

        return None

    if policy.allow_insecure:
        display.warn('upstream TLS certificates are not verified (--insecure)')

    elif policy.insecure_hosts:
        display.warn(f'upstream TLS is not verified for: {", ".join(policy.insecure_hosts)}')

    return policy
