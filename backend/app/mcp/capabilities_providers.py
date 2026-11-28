"""
Capability manifest entries of the model providers
(`docs/agents/model-providers.md`).

Provider management is user-only and has no MCP tools on purpose: an
agent can never configure a provider, read its credential or change its
grants. Provider function calling has no entry of its own: it runs the
MCP tools listed everywhere else, through the same wrapper.
"""

from app.mcp.capabilities import Capability


PROVIDERS = (
    Capability(
        name   = 'Model providers',
        rest   = (
            'GET /connections/providers',
            'GET /connections/providers/catalog',
            'POST /connections/providers',
            'GET /connections/providers/{provider_id}',
            'PATCH /connections/providers/{provider_id}',
            'DELETE /connections/providers/{provider_id}',
            'PUT /connections/providers/{provider_id}/secret',
            'DELETE /connections/providers/{provider_id}/secret',
            'PUT /connections/providers/{provider_id}/grants',
            'POST /connections/providers/{provider_id}/test',
            'GET /connections/providers/{provider_id}/models',
            'POST /connections/providers/discover',
        ),
        gui    = (
            'providersApi.list', 'providersApi.catalog', 'providersApi.create', 'providersApi.get',
            'providersApi.update', 'providersApi.remove', 'providersApi.setSecret', 'providersApi.clearSecret',
            'providersApi.grants', 'providersApi.test', 'providersApi.models', 'providersApi.discover',
        ),
        tests  = ('test_provider_api.py', 'test_provider_egress.py', 'test_provider_secrets.py', 'test_provider_adapters.py', 'providers.spec.ts'),
        policy = 'User only: refused with Authorization or MCP headers and inside agent calls; credentials never returned; egress guard on every request',
        notes  = (
            ('mcp', 'deliberately absent: agents can never configure providers, read credentials or change provider grants'),
            ('gui', 'Settings > AI & Agents > Add connection > Standard AI: presets, local host:port confirmation, credential, models listed before saving, test, grants and allowed-without-asking (select all)'),
        ),
    ),
    Capability(
        name   = 'Provider conversations and usage',
        rest   = (
            'POST /connections/providers/{provider_id}/preview',
            'GET /connections/providers/usage',
        ),
        gui    = ('providersApi.preview', 'providersApi.usage'),
        tests  = ('test_provider_runtime.py', 'test_provider_functions.py', 'test_provider_api.py'),
        policy = 'User only; sharing confirmed before the first message; sensitive references need approval; actual tokens and estimated cost kept apart',
        notes  = (
            ('mcp', 'deliberately absent: providers call the MCP tools themselves through the same wrapper (transport provider)'),
            ('gui', 'Agent page and panel: what will be shared, provider model picker; Settings > AI & Agents > Activity > Model usage'),
        ),
    ),
)
