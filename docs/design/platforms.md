# Bug bounty platforms

Which platforms Phantom reads, and why the others are kept by hand.

## The rule

An adapter is written only for a platform that documents a researcher
API, used with the researcher's own credentials, for what that API
documents. Phantom never calls undocumented or private endpoints, never
reuses a browser session, and never scrapes a platform's pages. Each
adapter declares what it offers (its capabilities), and anything it
does not offer is refused plainly instead of being worked around.

## Platforms

| Platform | Researcher API | In Phantom |
|---|---|---|
| HackerOne | Documented Hacker API (`api.hackerone.com`, basic auth with an API username and token) | Adapter: programs, details, structured scopes, weaknesses, reward exclusions, your reports and their activity, Hacktivity, earnings |
| Bugcrowd | Documented Hacker API (`hacker-api.bugcrowd.com`, a token's username and password, read scopes `read:engagement_list` and `read:submissions`) | Adapter: engagements, details, scope, your submissions and their activity |
| Intigriti | Its official help center and API host document no API a researcher can use with their own credentials (evaluated December 2026) | Private engagement |
| YesWeHack | Its official documentation documents no supported hunter API (evaluated December 2026) | Private engagement |

A platform without a researcher API is still usable: record its program
as a private engagement, with its rules, a scope file and the
authorization record, and link its program page as the source.

## What would change this

When a platform publishes a researcher API, an adapter can be added for
what it documents, with fixture tests built from that documentation and
the same read-only guard as the others. Write operations stay out, as
described in [Report handoff](./report-handoff.md).
