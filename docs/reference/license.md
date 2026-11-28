# License

Phantom Framework is **source-available** under the
[Phantom Community License 1.0](../../LICENSE) (PCL-1.0,
SPDX `LicenseRef-PCL-1.0`), effective 2026-11-28. In short: **free for
individual researchers, licensed for business.** The source is public, and
everyone runs the same software: no license keys, no activation, no
telemetry, no locked features.

This page summarises the license in plain words. The
[license text](../../LICENSE) is what counts.

## What is free

| Use | Section |
|---|---|
| Personal use: learning, experiments, personal tools, testing systems you own or may test | §3.1 |
| Individual security research, including publishing write-ups, talks, videos and proofs of concept, also when they earn you revenue | §3.2 |
| Individual bug bounty hunting, including the rewards | §3.3 |
| Students, teachers at accredited institutions, free courses, published academic research | §3.4 |
| CTFs and similar competitions, including prizes | §3.5 |
| Reading, auditing and modifying the code for those purposes | §3.6 |
| Contributing to Phantom | §3.7 |
| Free, non-commercial forks under the same license, with a different name | §8 |
| Evaluation by an organization: one period of up to 30 days, non-production, not on client work | §3.9 |

Your research data, notes, findings, reports and exports are yours, even
when you use them commercially (§8.5). Templates, skills, agents and
integrations you write against Phantom's documented interfaces are your
own work, under any license you choose (§8.4).

## What needs a commercial license

- Use by companies and other organizations, including internal security
  teams. Non-profits, government bodies and open-source foundations are
  organizations too; no-cost or discounted licenses are considered on
  request.
- Paid penetration testing, consulting and assessments, also by a
  freelancer, and fixed or hourly engagements arranged through a bug
  bounty platform.
- Bug bounty work done through a company.
- Selling training, courses or workshops that use or teach Phantom.
- Commercial deployments, integrating Phantom into a commercial product,
  and distributing it as part of a commercial offering.

Selling Phantom, offering it as a paid hosted service, and building a
commercial competing product from its code are not allowed without
explicit written permission (§5).

See [Commercial license](../../COMMERCIAL_LICENSE.md) for tiers and how
to ask. Contact: imkuduxaaa@gmail.com.

## Common questions

**I used Phantom under MIT. Does that change?** No. Every commit up to and
including `c1138dd` (2026-11-28) was released under the MIT License and
remains MIT for everyone, including for commercial use (§12).

**I work in security. Can I hunt bugs in the evening?** Yes. Personal use
on your own time is free, even if your day job is security (§6.1).

**I broke the license by accident.** Fix it within 30 days of notice and
the license is restored; for unlicensed commercial use, a commercial
license covering the past period also cures it (§14).

**Which law applies?** The laws of Georgia (the country), with the courts
of Tbilisi. The license applies worldwide (§18).

**Is it open source?** Not in the OSI sense, because commercial use is
restricted. Phantom's dependencies are open source and keep their own
licenses.

More in the [Licensing FAQ](../../LICENSING_FAQ.md).

## Third-party components

Libraries, fonts (SIL Open Font License), icons (Lucide ISC, Feather MIT),
the generated shadcn-vue components (MIT) and ten detection templates by
other authors (MIT, listed in
[backend/templates/LICENSE](../../backend/templates/LICENSE)) keep their
own licenses. PCL-1.0 does not restrict them. The full list is in
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md); the interface
ships the font and icon license texts under `/licenses/`.

## Contributing

Contributions need a signed [Contributor License Agreement](../../CLA.md).
You keep your copyright. See [CONTRIBUTING.md](../../CONTRIBUTING.md).

The license text was prepared without review by legal counsel and may be
revised in a later version; a revision never applies to a copy you already
have unless you choose it (§20).
