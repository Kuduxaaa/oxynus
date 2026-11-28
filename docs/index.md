---
layout: home
title: Phantom Framework
titleTemplate: ":title · Documentation"

hero:
  name: Phantom Framework
  text: In umbris vigemus.
  tagline: A local-first security research workstation, and a framework for how security research is done.
  actions:
    - theme: brand
      text: Get started
      link: /getting-started
    - theme: alt
      text: Architecture
      link: /research-framework
    - theme: alt
      text: GitHub
      link: https://github.com/Kuduxaaa/phantom-framework

pillars:
  - title: Proxy suite
    status: available
    link: /PhProxy_Guide
    body: An embedded MITM proxy captures into the active vault. History, Intercept with filter rules, Repeater, Intruder, Comparer, Decoder, HAR and WebSocket sessions share one message viewer.
  - title: Research notebook
    status: available
    link: /notes
    body: Markdown notes per vault with folders, tags, templates and autosaved revisions. References such as [[flow:12]] resolve to live objects and show up as backlinks.
  - title: Report Studio
    status: available
    link: /reports
    body: Reports built from chosen findings and evidence by reference, with ordered sections, review, snapshots and Markdown or printable HTML export. Platform formats and DOCX are planned.
  - title: Asset Intelligence
    status: partial
    note: Backend available, interface in progress
    link: /assets
    body: Typed assets per vault with canonical keys, observations, provenance and relations, synced from flows, targets, scans and findings, with CSV, JSON and OpenAPI imports.
  - title: MCP and agents
    status: partial
    note: MCP available, Bridge phase A shipped
    link: /mcp
    body: The backend serves an MCP endpoint whose tools cover what the interface does, behind personal access tokens and per-capability grants. The Agent Bridge protocol, tasks and workspace are in design.
  - title: Local-first and redaction
    status: available
    link: /capture
    body: Everything runs on your machine and listens on 127.0.0.1. Secrets are masked in every view, log and copy, and MCP results pass a user-owned redaction policy.

principles:
  - title: Scope enforced in the backend
    body: Vault scope is checked on target creation, scan start, replay, every engine request and every MCP call.
  - title: One service layer
    body: The interface, REST and MCP call the same services. A generated parity matrix keeps them aligned.
  - title: Nothing simulated
    body: No mock or placeholder behaviour. What the docs describe is backed by tests and commit references.
---
