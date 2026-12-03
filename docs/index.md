---
layout: home
title: Phantom Framework
titleTemplate: ":title · Documentation"

hero:
  name: Phantom Framework
  text: In umbris vigemus.
  tagline: A local-first security research workstation. Capture traffic, investigate it, keep the evidence and write the report in one vault, with scope enforced for people and AI agents alike.
  actions:
    - theme: brand
      text: Get started
      link: /en/getting-started
    - theme: alt
      text: Why Phantom
      link: /en/why-phantom
    - theme: alt
      text: Concepts
      link: /en/concepts
    - theme: alt
      text: Architecture
      link: /en/architecture

pillars:
  - title: Proxy suite
    status: available
    link: /en/guides/proxy/
    body: An embedded MITM proxy captures into the active vault. History, Intercept with filter rules, Repeater, Intruder, Comparer, Decoder, HAR and WebSocket sessions share one message viewer.
  - title: Research notebook
    status: available
    link: /en/guides/notes
    body: Markdown notes per vault with folders, tags, templates and autosaved revisions. References such as [[flow:12]] resolve to live objects and show up as backlinks.
  - title: Findings and scans
    status: available
    link: /en/guides/findings
    body: Findings with triage states, proof of concept and evidence, recorded by hand, by agents or by signature scans that stay inside the vault's scope.
  - title: Report Studio
    status: available
    link: /en/guides/reports
    body: Reports built from chosen findings and evidence by reference, with ordered sections, review, snapshots and Markdown or printable HTML export. Platform formats and DOCX are planned.
  - title: Asset Intelligence
    status: partial
    note: Backend available, interface in progress
    link: /en/guides/assets
    body: Typed assets per vault with canonical keys, observations, provenance and relations, synced from flows, targets, scans and findings, with CSV, JSON and OpenAPI imports.
  - title: MCP and agents
    status: partial
    note: MCP available, Bridge backend only
    link: /en/agents/mcp
    body: The backend serves an MCP endpoint whose tools cover what the interface does, behind personal access tokens and per-capability grants. The Agent Bridge backend is in place; its interface is in design.

principles:
  - title: Scope enforced in the backend
    body: Vault scope is checked on target creation, scan start, replay, every engine request and every agent call.
  - title: One service layer
    body: The interface, REST and MCP call the same services. A generated parity matrix keeps them aligned.
  - title: Local and redacted
    body: Everything runs on your machine and listens on 127.0.0.1. Secrets are masked in every view, export and agent result.
  - title: Nothing simulated
    body: No mock or placeholder behaviour. What the docs describe is backed by tests and commit references.
---
