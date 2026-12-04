"""
Upstream proxy for research traffic.

Reading the settings is open to anyone who may use the proxy (the
password is never returned); saving and testing them is for the user
alone, because they decide where every research request goes.
"""

from fastapi import APIRouter

from app.api.deps import ContainerDep
from app.api.v1.connections.guard import UserOnly
from app.core.exceptions import ServiceUnavailableError
from app.runtime.upstream_proxy import UpstreamProxyRuntime
from app.schemas.upstream_proxy import UpstreamProxySettings, UpstreamProxyTestResult, UpstreamProxyUpdate


router = APIRouter(tags=['proxy'])


def runtime(container: ContainerDep) -> UpstreamProxyRuntime:
    upstream = container.proxy.upstream

    if upstream is None:
        raise ServiceUnavailableError('The upstream proxy is not available in this process')

    return upstream


@router.get('/proxy/upstream', response_model=UpstreamProxySettings)
async def get_upstream(container: ContainerDep) -> UpstreamProxySettings:
    """
    The upstream proxy settings in effect, without the password.
    """

    return runtime(container).settings()


@router.put('/proxy/upstream', response_model=UpstreamProxySettings, dependencies=UserOnly)
async def set_upstream(payload: UpstreamProxyUpdate, container: ContainerDep) -> UpstreamProxySettings:
    """
    Replace the upstream proxy settings; new connections use them.
    """

    return await runtime(container).configure(payload)


@router.post('/proxy/upstream/test', response_model=UpstreamProxyTestResult, dependencies=UserOnly)
async def test_upstream(container: ContainerDep) -> UpstreamProxyTestResult:
    """
    Open a tunnel to example.com:443 through the saved proxy, then close it.
    """

    return await runtime(container).test()
