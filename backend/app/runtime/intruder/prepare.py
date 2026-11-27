"""
Building and checking one request before it is sent.

The payloads are rendered into the template, the bytes parsed as an
HTTP request (Content-Length updated when the option is on) and the
destination and Host header checked. Anything that fails here becomes a
result with an error; the request is not sent.
"""

from typing import Optional, Tuple

from app.core.intruder import RequestError, build_request, parse_request, render
from app.runtime.intruder.checks import Destinations
from app.runtime.intruder.payloads import Resolved
from app.runtime.intruder.rows import Attempted
from app.runtime.intruder.setup import RunSetup


def prepare(setup: RunSetup, resolved: Resolved, destinations: Destinations) -> Tuple[Attempted, Optional[str]]:
    """
    Render and check one request.

    Args:
        setup: The run's inputs.
        resolved: Its payloads.
        destinations: The run's destination checks.

    Returns:
        (Attempted, refusal reason or None).
    """

    fallback = Attempted('', setup.plan.endpoint.origin)

    if resolved.error is not None:
        return fallback, resolved.error

    try:
        raw = parse_request(render(setup.plan.template, resolved.values))
        request = build_request(raw, setup.plan.endpoint, setup.plan.options.update_content_length)

    except RequestError as error:
        return fallback, f'Invalid request: {error}'

    return Attempted(request.method, request.url, request), destinations.request(request)
