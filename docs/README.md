# Documentation map

Every page of the Phantom documentation, grouped the way the site's
sidebar is. The guides follow a research session in order: set up a vault,
capture traffic, investigate it, then document what you found. The
published site is at <https://kuduxaaa.github.io/phantom-framework/>.

## Introduction

| Page | Covers |
|---|---|
| [Getting started](getting-started.md) | Requirements, running with Docker or locally, connecting an agent, running the tests |
| [Why Phantom](why-phantom.md) | What published research on LLM-assisted penetration testing found, and the Phantom mechanism that answers each finding |
| [Concepts](concepts.md) | What Phantom is and who it is for; vaults, scope, research objects, evidence, provenance, redaction, agents; a research session end to end; our principles |
| [Architecture](architecture.md) | Processes, backend layers, the proxy, realtime events, MCP and the Agent Bridge, the interface, the stack |

## Capture

| Page | Covers |
|---|---|
| [Vaults and scope](guides/vaults.md) | Creating vaults, scope patterns and where scope is enforced, targets |
| [Proxy](guides/proxy/index.md) | Starting the proxy, browser and CA setup, listener and TLS settings, how it is built, security |
| [HTTP history](guides/proxy/history.md) | What a flow stores, display decoding, the message viewer, downloads, deletion, replay |
| [Protocols and Intercept](guides/proxy/protocols.md) | HTTP/1.x, CONNECT, WebSocket, the HTTP/2 and HTTP/3 gaps, upstream TLS, the full Intercept reference |
| [Capture and retention](guides/proxy/capture.md) | Capture filters, body and memory limits, retention, pruning, storage statistics |
| [HAR import and export](guides/proxy/har.md) | Streaming HAR 1.2 export under the redaction policy, import with preview |
| [WebSocket sessions](guides/proxy/websocket.md) | What is recorded per message, limits, frames API and export, MCP tools |

## Investigate

| Page | Covers |
|---|---|
| [Repeater](guides/repeater.md) | Persistent tabs per vault, drafts, sending through the replay path, revisions |
| [Intruder](guides/intruder.md) | Attacks from a captured request: positions, payload sources, attack modes, results |
| [Payload collections](guides/payloads.md) | Global and vault payload lists, provenance, import and export |
| [Comparer](guides/comparer.md) | Saved comparisons of flows by reference, Split, Unified and Bytes views |
| [Decoder](guides/decoder.md) | Offline encodings, compression, hashes, step chains and the token inspector |
| [Scans](guides/scans.md) | The crawler and signature engines, scan options, lifecycle, the signature library |

## Document

| Page | Covers |
|---|---|
| [Research notes](guides/notes.md) | Markdown notes per vault, folders, tags, `[[kind:id]]` references and backlinks, revisions, templates, export |
| [Annotations and tags](guides/annotations.md) | Tags, bookmarks and notes on flows, targets and findings; saved history views |
| [Findings](guides/findings.md) | Manual and engine-produced findings, triage states, evidence, connections |
| [Asset Intelligence](guides/assets.md) | Typed assets with canonical keys, observations, provenance, relations and imports |
| [Report Studio](guides/reports.md) | Reports built from findings and evidence by reference, review, snapshots, export |

## Agents and MCP

| Page | Covers |
|---|---|
| [MCP server](agents/mcp.md) | Connecting agents with a token, the stdio bridge, the tools and the safety model |
| [MCP resources and events](agents/mcp-realtime.md) | Read-only resources and change notifications |
| [Agent authentication](agents/authentication.md) | Personal access tokens, rotation and revocation, agent identity and status |
| [Agent permissions](agents/permissions.md) | Resources, actions, presets, enforcement, hard rules, audit |
| [Agent Bridge](agents/bridge.md) | Conversations, tasks and approvals for agents; components and phases |
| [Bridge protocol](agents/bridge-protocol.md) | Handshake, messages and delivery, streaming, tasks, approvals, events, errors |
| [Bridge routes](agents/bridge-routes.md) | Every Bridge route with its body and answer |
| [Model providers](agents/model-providers.md) | Cloud and local model providers: setup, sharing, grants, budgets and usage |
| [Evidence and evaluation](agents/ai-evaluation.md) | Evidence citations checked against the vault, and the fixtures that test injection and permissions |
| [Reference client](examples/bridge_client.py) | A small Bridge client: hello, events with resume, replies, tasks |

## Plugins

| Page | Covers |
|---|---|
| [Plugins](plugins/index.md) | Report formats, importers and body views from plugins; installing, using, the examples |
| [Manifest](plugins/manifest.md) | phantom-plugin.json, permissions, contributions, package rules |
| [Handler contracts](plugins/contracts.md) | What each handler gets and returns, the phantom_plugin helpers, testing |
| [Lifecycle](plugins/lifecycle.md) | Consent, updates and new permissions, pinning, failures, storage |
| [Security](plugins/security.md) | Process isolation, masking, limits, and what isolation does not cover |

## Files

Vault files are in design. These pages describe the planned model.

| Page | Covers |
|---|---|
| [Vault files](files/index.md) | Files as research objects: identity, folders, revisions, links |
| [File storage](files/storage.md) | The storage adapter and on-disk layout |
| [Markdown files and notes](files/markdown-notes.md) | How Markdown files and research notes share one model |

## Reference

| Page | Covers |
|---|---|
| [Data models](reference/models/index.md) | Every database model with fields, relationships and enums |
| [Signature authoring](reference/signatures/index.md) | Writing YAML signatures: requests, matchers, extractors, variables, attacks, examples |
| [Accessibility](reference/accessibility.md) | Keyboard, screen reader, contrast and motion support, how we test it, known gaps |
| [Data tables](reference/tables.md) | How every list behaves: virtualization, sorting, filters, loading, errors, empty states and confirmations |
| [License](reference/license.md) | PCL-1.0 in plain words: what is free, what needs a commercial license, MIT for earlier versions, third-party components |

## Design notes

Decisions and designs behind modules that are built or being built:
[agent workspace](design/agent-workspace.md),
[workspace context](design/workspace-context.md),
[Intruder](design/intruder.md), [Intruder payloads](design/intruder-payloads.md),
[annotations and views](design/research-annotations.md) and
[files](design/vault-files.md).

## Roadmap

[The roadmap](roadmap/index.md) is split by area:
[status](roadmap/status.md), the [verification log](roadmap/verification-log.md),
the generated [parity matrix](roadmap/parity-matrix.md), and milestones M0
to M9. The repository's [ROADMAP.md](../ROADMAP.md) is its index.
