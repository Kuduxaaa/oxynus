# Phantom Licensing FAQ

*Public source. Free for researchers. Licensed for business.*

Short version: **people pay nothing, businesses pay.** If you use Phantom
as an individual (to learn, research, hunt bugs or teach), it's free. If a
company uses it, or you're paid to deliver security services with it, you
need a [commercial license](COMMERCIAL_LICENSE.md).

Phantom Framework is source-available under the
[Phantom Community License 1.0](LICENSE) (PCL-1.0) from 2026-11-28.
Section numbers below refer to it. If an answer here differs from the
license text, the license text controls.

---

## The change from MIT

**I used Phantom under MIT before the change. What happens to that?**
Nothing. Every commit up to and including `c1138dd`
(`c1138dd92e1b9a44cb9aebad1c03b8a0bfad0f14`, 2026-11-28) was released
under the MIT License and stays MIT for everyone, forever, including for
commercial use (§12). PCL-1.0 applies only from the commit that replaced
the MIT text in `LICENSE`. The original MIT text is kept in the appendix
of [LICENSE](LICENSE).

**Can I keep using or forking that MIT version commercially?**
Yes. Those rights cannot be taken back, and the license doesn't try to.
Later changes are under PCL-1.0.

**Was this license reviewed by a lawyer?**
No. The text was prepared without review by legal counsel. It may be
revised in a later version (§20); a revision never applies to a copy you
already have unless you choose it.

---

## Free uses

**I'm a bug bounty hunter. Do I need to pay?**
No. Individual bug bounty hunting is free, including the rewards you earn
(§3.3). Your reports and findings are yours (§8.5).

**I'm a student. Can I use Phantom for coursework, my thesis or a CTF?**
Yes, free (§3.4, §3.5).

**I teach a security course at a university. Can I use Phantom in class?**
Yes. Teaching at or for an accredited institution, and free courses or
workshops, are free (§3.4(b)).

**Our university lab uses Phantom for research we will publish. Is that
free?**
Yes (§3.4(c)). If the lab does a paid assessment for a company, or
sponsored research the company owns, that work needs a commercial license
(§6.4).

**I write blog posts, give talks and make videos about my research. Free?**
Yes, even if the content earns ad, sponsorship or book revenue (§3.2).
Selling a course, training or workshop in which Phantom is used or taught
is different: that needs a commercial license (§6.4).

**Can I fork Phantom to build a personal tool?**
Yes. Modify it however you like for personal or other permitted purposes.
If you publish your fork, it stays under PCL-1.0, it must be free, it must
say what you changed, and it must use a different name and logo (§8.2,
§10).

**Can I write my own templates, skills, plugins or MCP agents for
Phantom?**
Yes, and they're yours. Work that only talks to Phantom through its
documented interfaces and contains no Phantom code is not covered by PCL;
license it however you want, even commercially (§8.4).

**Can I contribute pull requests?**
Yes, please. Contributions need a signed
[Contributor License Agreement](CLA.md), which lets Phantom ship your work
under both the community and the commercial license. You keep your
copyright (§9). See [CONTRIBUTING.md](CONTRIBUTING.md).

**I'm an open-source maintainer. Can I use Phantom to test my project?**
Yes, as an individual (§6.8). You can't copy Phantom's code into an
MIT- or GPL-licensed project, because PCL code can't be relicensed.

**I work in security. Can I use Phantom for bug bounty at night?**
Yes. Personal use on your own time is free (§6.1). Your employment
contract may have its own rules about side work, and PCL doesn't override
them.

---

## Uses that need a commercial license

**I'm an independent pentester and a client pays me. Free?**
No. Being paid to deliver testing is a professional service, even for a
one-person business. You need a commercial license (§6.2). Bug bounty
rewards are different: they're paid per vulnerability through a program,
and they're free.

**What about paid pentests arranged through a bug bounty platform?**
If you're paid for a defined engagement (fixed, hourly, per test, or as a
paid researcher pool) rather than per accepted vulnerability, it's a paid
service and needs a commercial license (§1.9, §6.2).

**We hunt bounties as a team through our company.**
Bounty work done through a company or other organization is organization
use and needs a commercial license (§6.3).

**Our company's security team wants to use Phantom. Free?**
No. Use by a company, including internal teams, needs a commercial license
(§4(b)).

**Can we try it at work first?**
Yes. An organization may evaluate Phantom internally for one period of up
to 30 days, on non-production systems and test targets, and not on client
work (§3.9). Longer trials can be agreed in writing.

**We're a non-profit / NGO / open-source foundation. Do we pay?**
Organizations need a commercial license, but write to
imkuduxaaa@gmail.com: the Licensor will consider a no-cost or discounted
license (§6.5, §6.8).

**We're a government agency.**
Same: a commercial license, with no-cost or discounted terms considered
on request (§6.9). Government employees using Phantom on their own time
are individuals and are free.

**Can I sell a fork, or host Phantom and charge for access?**
Not without explicit written permission. Selling Phantom, paid hosting,
and commercial competing products built from its code are prohibited by
default (§5). Some can be arranged under a commercial license (Hosted or
OEM tiers).

**Can I embed Phantom's proxy in my commercial product?**
Only with a commercial (OEM) license (§4(e)).

---

## How it works

**Is there a license key, activation or telemetry?**
No. Phantom never phones home and has no locked features. The license is
enforced by contract and copyright, not by software (§16).

**Do commercial users get a different version?**
No. Same code for everyone.

**Who owns the data and reports I create with Phantom?**
You do. PCL doesn't restrict your output (§8.5).

**What about the libraries, fonts and icons inside Phantom?**
They keep their own open-source licenses (MIT, BSD, Apache-2.0, ISC, OFL
and others). PCL doesn't apply to them (§11). See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**Are all built-in detection templates under PCL?**
No. Ten templates by other authors (GochaOqradze, Sy3Omda, with the XSS
polyglot credited to Brute Logic) stay under the MIT License. They are
listed in [backend/templates/LICENSE](backend/templates/LICENSE). The rest
of that directory is under PCL-1.0.

**If skills or content adapted from CC BY 4.0 material ship with Phantom,
are they restricted too?**
No. CC BY material stays under CC BY 4.0, and Phantom can't add
restrictions to it. You can reuse that material under CC BY's terms, with
attribution.

**What if I break the license by accident?**
Fix it within 30 days of notice and your license is restored (first
violation). If the only problem was commercial use without a license,
getting one that covers the past period also fixes it (§14).

**Which law applies?**
The laws of Georgia (the country), with the courts of Tbilisi (§18). The
license applies to users worldwide.

**Is this "open source"?**
Not in the OSI sense. Commercial use is restricted, so it's
**source-available**: the code is public and free for individuals, but it
isn't an OSI-approved license. Phantom's dependencies are open source.

---

Questions: imkuduxaaa@gmail.com
