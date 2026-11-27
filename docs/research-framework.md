# Phantom as a Research Framework

> Burp gives you tools for research. Phantom gives you the structure of
> research itself.

This document records the architectural philosophy Phantom is built
towards. It is Phantom's own proposal, not an existing industry standard.

## The idea

Laravel's strength is not that PHP can talk to a database. It is that it
gives developers a standardised methodology for building software. Phantom
should do the same for security researchers: turn widely shared good
practice into one coherent system, so that "Framework" is a description,
not just part of the name.

## Research Abstraction Layer (RAL)

Phantom's own concept: a layer that models security research the way an
application framework models an application.

| Laravel        | Phantom                    |
| -------------- | -------------------------- |
| Application    | Vault                      |
| Eloquent ORM   | Research Object Model      |
| Models         | Assets, Targets, Findings  |
| Relationships  | Asset Graph                |
| Middleware     | Scope & Policy Engine      |
| Validation     | Evidence Validation        |
| Events         | Research Events            |
| Queues & Jobs  | Background Tasks           |
| PHPUnit        | Security Test Cases        |
| Artisan        | Phantom CLI                |
| Packages       | Phantom Plugins            |
| Scheduler      | Continuous Monitoring      |

## The research lifecycle

Phantom should guide this process naturally, without forcing it.

| #  | Stage      | Question                                         |
| -- | ---------- | ------------------------------------------------ |
| 01 | Scope      | What am I authorised to research?                |
| 02 | Discovery  | What exists?                                     |
| 03 | Mapping    | How is everything connected?                     |
| 04 | Hypothesis | What security problem might exist?               |
| 05 | Testing    | How do I test the hypothesis safely?             |
| 06 | Validation | Does the problem really exist?                   |
| 07 | Evidence   | What proves the finding?                         |
| 08 | Impact     | What is the real-world impact?                   |
| 09 | Reporting  | How do I describe the result?                    |
| 10 | Retesting  | Has the problem been fixed?                      |

## Everything is an object

Every element of research is a connected object in the Phantom Research
Object Model. A request captured by the proxy is not just HTTP text: it has
provenance, an owning asset, a research context, the tests run against it
and the evidence linked to it.

The GUI, CLI, DSL, plugins and MCP all work against this same object model.

## Phantom's own standards

- **Research-as-Code** — research is described declaratively and versioned.
- **Evidence-first** — a finding without evidence is only a hypothesis.
- **Scope-first** — authorisation is the basis of every relevant action.
- **Reproducibility** — research results must be verifiable.
- **Research Memory** — knowledge once gained must not be lost.
- **Extensibility** — researchers can build their own modules and workflows.
- **Human & AI interoperability** — people and AI work in the same research
  context, each with the appropriate permissions.

## How current work maps onto it

What exists today is the foundation the model will grow from:

- **Vault** — the application context; scope is enforced on the backend
  (Scope & Policy Engine, first form).
- **Targets, Findings, Proxy flows** — the first research objects; flows
  already carry provenance (captured, replayed, intercepted, edited).
- **Realtime event bus** — the start of Research Events.
- **Scan runner** — the start of Background Tasks.
- **Signatures (YAML DSL)** — the start of Security Test Cases and
  Research-as-Code.
- **MCP with full REST parity** — Human & AI interoperability, sharing one
  context and one scope.
- **Shared redaction service** — permission-aware views of the same data.

The ROADMAP tracks the concrete steps from here to the full object model.
