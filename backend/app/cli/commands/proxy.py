"""
CLI handler for the ph-proxy subcommand.

Starts the forward intercepting proxy. Upstream TLS certificates are
verified unless `--insecure`, `--insecure-host` or `--ca-bundle` say
otherwise.
"""

from app.cli.tls import tls_policy


def handle(args, display):
    """
    Start ph-proxy with the given CLI arguments.

    Args:
        args: Parsed CLI arguments.
        display: Terminal display.

    Returns:
        Exit code: 0 after a clean shutdown, 2 for invalid TLS options.
    """

    policy = tls_policy(args, display)

    if policy is None:
        return 2

    display.info(f'Starting ph-proxy on {args.host}:{args.port}')

    if args.verbose:
        display.info('Verbose mode: showing full request/response headers')

    from app.core.proxy.server import run

    run(port=args.port, verbose=args.verbose, host=args.host, tls=policy)

    return 0
