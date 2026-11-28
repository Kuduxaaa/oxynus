# Phantom Framework — Commercial License

*Public source. Free for researchers. Licensed for business.*

Phantom Framework's source is public under the
[Phantom Community License 1.0](LICENSE) (PCL-1.0). Individuals, students,
teachers and bug bounty hunters use it for free. Companies and other
organizations that use it for business, and anyone who sells services
performed with it, need a commercial license. This page explains who that
is, what a commercial license covers, and how to get one.

Licensor: **Nika Kudukhashvili** · Contact: **imkuduxaaa@gmail.com**

---

## 1. Who needs a commercial license

You need one if any of these is true (PCL-1.0 §4):

| Situation | Example |
|---|---|
| A company or other organization uses Phantom | An internal AppSec team tests the company's own web app. A SOC uses Phantom during investigations. |
| You are paid to perform security services with Phantom | A penetration-testing firm, a consultancy, an independent consultant or a freelancer paid by a client, including fixed or hourly engagements arranged through a bug bounty platform. |
| Bug bounty work is done through a company | A team collects bounty rewards into a company account. |
| You sell training with Phantom | A bootcamp, a training company, or an individual selling courses or workshops in which Phantom is used or taught. |
| You deploy Phantom for an organization's personnel | IT installs Phantom on the security team's workstations. |
| You integrate Phantom, or part of its code, into a commercial product or service | A vendor embeds Phantom's proxy in its product. |
| You distribute Phantom as part of a commercial offering | A pre-built appliance or a paid distribution that includes Phantom. |
| You want to do something PCL prohibits without written authorization | Offering Phantom as a hosted service, reselling it, building a commercial product from its code (PCL-1.0 §5). These need explicit terms in the agreement. |

Non-profits, government bodies and open-source foundations are
organizations too. Ask: the Licensor will consider a no-cost or discounted
license for them (PCL-1.0 §6.5, §6.8, §6.9).

An organization may **evaluate** Phantom internally for one period of up
to 30 days, on non-production systems and test targets, and not on client
work, before deciding (PCL-1.0 §3.9). Longer trials can be agreed in
writing.

You do **not** need a commercial license for personal use, individual
security research (including publishing write-ups, talks and videos),
individual bug bounty hunting (including rewards), education and academic
use, CTFs, contributing to Phantom, or non-commercial forks. See the
[Licensing FAQ](LICENSING_FAQ.md).

Not sure? Write to imkuduxaaa@gmail.com. A short description of how you
plan to use Phantom is enough.

---

## 2. What a commercial license covers

Prices are quoted on request. Each agreement states its scope; the tiers
below describe the usual shapes.

| Tier | For | Scope |
|---|---|---|
| Professional | Independent consultants and freelancers | One named person; paid client engagements |
| Team | Organizations using Phantom internally | Per named user or per organization up to an agreed number of users; internal use only |
| Services | Pentest and consulting firms, MSSPs | Per consultant; use on client engagements; deliverables to clients |
| Enterprise | Larger organizations | Organization-wide or site license; affiliates; negotiated terms |
| OEM / Embedding | Vendors integrating Phantom code into a product | Distribution rights for the integrated product; branding terms |
| Hosted | Running Phantom as a service for others | Hosted-service rights that PCL-1.0 §5(b) otherwise prohibits; multi-tenant terms |
| Education / Non-profit | Institutions, NGOs, government and foundations outside the free categories | Discounted or no-cost, on request |

Every agreement states:

- **Who is licensed**: named users, the organization, and which affiliates.
- **Which versions**: the versions covered during the term.
- **Where it may run**: on the licensee's own machines and infrastructure;
  hosted rights only if the tier includes them.
- **Client work**: consultants may use Phantom on client engagements and
  hand clients the results. Clients do not need their own license to
  receive reports.
- **Modifications**: licensees may modify Phantom for internal use.
  Distribution of modifications only as the tier allows.
- **Support, warranty and indemnity**: whatever the agreement says. PCL-1.0
  itself gives none.

---

## 3. What a commercial license does not change

- **Same software.** Commercial licensees run the same code as everyone
  else. No features are locked, unlocked or reserved for paying users.
- **No telemetry.** Phantom does not phone home. No usage data is
  collected to enforce licensing, and none is needed.
- **No activation or license keys.** Phantom never checks a license
  server. Compliance is contractual: you tell us how you use it, and the
  agreement records it.
- **Local-first stays local-first.** Your vaults, traffic and findings
  stay on your machines. The Licensor does not receive or process your
  research data under a commercial license, so the license is not a data
  processing agreement.
- **Third-party components** keep their own licenses (see
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)). A commercial license
  from Phantom does not and cannot change them.
- **Older MIT versions** remain MIT for everyone. Every commit up to and
  including `c1138dd` (2026-11-28) was released under the MIT License. A
  commercial license is not needed for those versions, and it does not
  limit them.

---

## 4. How to request a commercial license

1. Email **imkuduxaaa@gmail.com**.
2. Include: organization name and country; the tier you think fits;
   number of users or consultants; whether you need client-engagement,
   embedding or hosted rights; and the Phantom version you use.
3. You receive an order form or agreement with the price and terms.

If you used Phantom commercially without a license, you can still put it
right: a commercial license covering the past period, obtained within 30
days of notice, cures it (PCL-1.0 §14.3).

---

## 5. Procurement notes

| Topic | Answer |
|---|---|
| Licensor | Nika Kudukhashvili, Georgia. Address and tax details are on the order form. |
| Governing law | Georgia (the country); courts of Tbilisi (PCL-1.0 §18). The agreement may set its own terms. |
| Software bill of materials | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) lists every dependency and its license. A per-release SBOM can be provided on request. |
| Security questionnaire | Phantom runs on the licensee's infrastructure. The Licensor hosts nothing, receives no customer data and has no access to installations. |
| Data protection | No personal data is processed by the Licensor through the software, so no DPA is needed for the license itself. |
| Export controls | Phantom is dual-use security software. Licensees are responsible for export and sanctions compliance in their jurisdiction. |
| Source code access | The source is public. No escrow is needed. |
| What happens on expiry | Use reverts to PCL-1.0 rights only. |

---

Questions: imkuduxaaa@gmail.com
