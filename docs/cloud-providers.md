# Cloud and local model providers

Status: **design** (Phase D).

Phantom can talk to a model provider directly, stream its answers into a
conversation and run the functions it asks for, through the same
capability registry and permission checks as every other agent. Provider
use is optional and only happens after the user configures a provider.

## Adapters

One interface, independently replaceable implementations
(`agents/providers/`), all on `httpx` with server-sent-event parsing and no
vendor SDKs:

| Adapter | Providers |
|---|---|
| `openai_compat` | OpenAI, DeepSeek, any OpenAI-compatible endpoint, Ollama, LM Studio |
| `anthropic` | Anthropic Messages API |
| `gemini` | Google Gemini |

Each adapter reports what it can do (streaming, function calling, images,
JSON mode), lists models, tests the connection, and streams events in one
internal format: text delta, tool call, usage, done, or an error with a
code: `auth`, `rate_limit`, `unavailable`, `invalid_model`,
`context_exceeded`, `interrupted`.

## Configuration

Settings → Connections → AI Providers: provider, display name, API base
URL, credential, model (with model discovery), context limit, maximum
output tokens, timeout, optional pricing for cost estimates, connection
test.

## Secrets

Credentials are encrypted with the existing configuration key
(`~/.phantom/config.key`, 0600, or `PHANTOM_CONFIG_KEY`) and stored in the
`system_configs` table that was built for encrypted values. This works
headless and in Docker, where an operating-system keychain usually does
not exist; a keychain-backed store can be added behind the same interface.

API responses show only that a credential is set and its last four
characters. No MCP tool, resource or capability can read provider
credentials; a test asserts it.

## Egress guard

Custom endpoints are validated before every request:

- a provider is either **remote** (the default) or **local**, chosen by the
  user per provider. Ollama and LM Studio presets are local, pointing at
  their usual addresses (`http://127.0.0.1:11434`, `http://127.0.0.1:1234`).
- **Remote** providers: `https` only; every resolved address must be
  public, so loopback, private, link-local (including cloud metadata
  addresses), carrier-grade NAT, multicast and unspecified addresses are
  refused.
- **Local** providers: `http` or `https` to exactly the host and port the
  user authorised (a loopback or private-network address they typed and
  confirmed). The authorisation is bound to that host and port: a redirect,
  a DNS answer pointing elsewhere or any other port is refused. Link-local
  and cloud metadata addresses are refused even for local providers.
- Phantom's own API and proxy ports are always refused;
- redirects are not followed, environment proxies are ignored and provider
  traffic never goes through Phantom's own interception proxy;
- addresses are resolved again for each request, against DNS rebinding.

## What is shared

- Context sent to a provider is minimal and redacted with the MCP
  redaction policy.
- Before the first message of a conversation the user sees what will be
  shared: the attached references, and which of them are marked sensitive.
- Sensitive attachments need approval; binary and unsupported files are
  never sent.
- Tool results go back to the model as data marked untrusted.

## Function calling

The model sees the capabilities allowed for that conversation (a subset of
the provider agent's grants). Each call runs through the capability
registry under a provider principal, with the same vault check, grant
check, redaction and audit as MCP. Anything other than reading waits for
the user's approval unless the user allowed that capability without asking.

## Failures and usage

Authentication failures, rate limits (with `Retry-After`), provider
downtime, invalid models, context exhaustion and interrupted streams end
the turn with a clear message and a retry action; nothing is retried
silently beyond one bounded retry for transient network errors.
Cancellation stops the stream at once.

Usage per call (input and output tokens) is recorded as reported by the
provider. Costs are **estimated** from the pricing the user configured and
shown separately from actual usage. A per-conversation and per-day token
budget stops a conversation before it is exceeded.
