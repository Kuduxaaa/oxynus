"""
Model provider adapters (`docs/agents/model-providers.md`, "Adapters").

One interface, independently replaceable implementations, all on `httpx`
with server-sent-event parsing and no vendor SDKs; every request goes
through the egress guard.

| Module | Concern |
|---|---|
| `types` | Internal messages, tools, requests and stream events |
| `sse` | Server-sent events parsing |
| `transport` | The guarded HTTP client (resolution, checks, no proxies, no redirects) |
| `base` | The adapter interface, streaming, credential-safe messages |
| `failures` | HTTP and network failures as stable error codes |
| `openai_compat` | OpenAI, DeepSeek, OpenAI-compatible, Ollama, LM Studio |
| `anthropic` | Anthropic Messages API |
| `gemini` | Google Gemini |
| `catalog` | Kinds, presets, which adapter serves a kind |
"""

from app.agents.providers.base import Adapter, ProviderConfig
from app.agents.providers.catalog import PRESETS, adapter_for, describe, preset_of


__all__ = ['Adapter', 'PRESETS', 'ProviderConfig', 'adapter_for', 'describe', 'preset_of']
