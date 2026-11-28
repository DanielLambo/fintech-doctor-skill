# Fintech Doctor · example-wallet (fictional)

**Verdict:** PRIORITY REVIEW · **Mode:** LIVE
**Stack:** Next.js · Prisma · Postgres · Stripe · Plaid · OpenAI

## Vitals

- 🔴 Legal review needed: 1
- 🟠 Check this before launch: 4
- 🟡 Fix this money risk: 2
- 🟢 Worth tidying up: 1

## Healthy vitals

- ✔ Card entry uses Stripe Payment Element; no card numbers reach the server (`src/app/checkout/page.tsx:31`)
- ✔ Every Prisma query in `/api/accounts` is scoped by `session.user.id` (`src/app/api/accounts/route.ts:18`)
- ✔ Stripe webhook verifies the signature on the raw body before acting (`src/app/api/webhooks/stripe/route.ts:9`)

## Diagnosis

### #1 🔴 Legal review needed · FD-09 Unlicensed money transmission

- **Problem:** Users hold a withdrawable `balance` and send money to each other, and the funds sit in the company's own operating account.
- **Where:** prisma/schema.prisma:22, src/app/api/transfer/route.ts:40
- **Law:** 18 U.S.C. § 1960 (unlicensed money transmitting business) and state money transmitter laws; FinCEN MSB registration (31 CFR 1022.380). Applicability depends on who holds the funds; requires legal review.
- **Fix:** Move custody to a sponsor bank FBO account or a licensed processor before real funds flow.
- **Owner:** founder

### #2 🟠 Check this before launch · FD-03 Marketing claims you can't back up

- **Problem:** Landing page says "Get up to $500 instantly"; the advance logic caps new users at $50 and no data shows how many reach $500.
- **Where:** src/app/page.tsx:14, src/lib/advance.ts:7
- **Law:** FTC Act § 5 (15 U.S.C. § 45) deception and the FTC substantiation policy; CFPA UDAAP (12 U.S.C. §§ 5531, 5536). Amounts unverified.
- **Fix:** Advertise what most users get, or add a claims register with the query that proves "up to $500".
- **Owner:** founder

### #3 🟠 Check this before launch · FD-04 Disputes don't reach a case from every channel

- **Problem:** The in-app button creates a `Dispute`, but the support inbox handler closes tickets that say "unauthorized" without creating one.
- **Where:** src/app/api/disputes/route.ts:12, src/lib/support/inbox.ts:58
- **Law:** Regulation E, 12 CFR 1005.11: oral or written notice of error starts the investigation clock.
- **Fix:** Route every channel into the `disputes` table and auto-flag support messages that read like a dispute.
- **Owner:** engineering

### #4 🟠 Check this before launch · FD-21 Customer data sent to AI or third-party APIs without controls

- **Problem:** The support bot sends full transaction history and the user's date of birth to the LLM with no redaction.
- **Where:** src/lib/ai/support.ts:22
- **Law:** GLBA Safeguards Rule, 16 CFR 314.4(f): the AI provider is a service provider you must vet, bind by contract and reassess.
- **Fix:** Redact before the call, use zero-retention enterprise terms, and add the provider to the vendor inventory.
- **Owner:** engineering

### #5 🟠 Check this before launch · FD-60 Personal data over-exposed in a page or API response

- **Problem:** The settings page renders the full SSN, and `/api/me` returns the whole user record to the browser.
- **Where:** src/app/settings/page.tsx:5, src/app/api/me/route.ts:4
- **Law:** GLBA Safeguards Rule access controls (16 CFR 314.4(c)(1)); unauthorized acquisition can trigger state breach notices.
- **Fix:** Mask to last-4 on screen and return an explicit field allowlist from `/api/me`.
- **Owner:** engineering

## Exposure

| | |
|---|---|
| Government fines | Not quantified; licensing status and transfer volume unconfirmed |
| Lawsuit exposure | Not quantified; number of affected disputes unknown |
| Criminal exposure | Requires legal review — #1 |
| Direct losses | Rounding drift on every transfer; amount unknown |
| Known / unknown | Known: funds held in company account (`src/lib/bank.ts:9`). Unknown: states served, users, days live. |

## Total you owe

Not established from available evidence

## Prescription

**TODAY**
1. Pause live transfers until a licensed partner holds the funds. → fixes #1
2. Change "up to $500 instantly" to the amount most new users actually get. → fixes #2
**THIS WEEK**
3. Send every support message that mentions an unauthorized charge into the dispute flow. → fixes #3
4. Redact personal data before LLM calls; mask SSNs and allowlist fields in `/api/me`. → fixes #4, #5
**BEFORE YOU SCALE**
5. Move money to integer cents and add a daily reconciliation job. → fixes #6, #7

## Sources checked

- 18 U.S.C. § 1960 (Cornell LII): https://www.law.cornell.edu/uscode/text/18/1960 (checked 2026-11-19)
- 12 CFR 1005.11 (CFPB Regulation E): https://www.consumerfinance.gov/rules-policy/regulations/1005/11/ (checked 2026-11-19)

> ⚖️ Not legal advice — talk to a fintech lawyer before launch.

---
Fintech Doctor by Blaze™ v3.6.0 · FD catalog v3.6 · Engineering triage, not a legal opinion.
