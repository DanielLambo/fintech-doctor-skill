# Fintech Doctor check catalog

Every finding carries one FD ID. Search the reference file named in the table for the ID and read only that entry, not the whole file. IDs are stable: never renumber them, because the Blaze article, past reports and customer backlogs cite them. New checks get the next free number.

Tier legend: 🔴 legal review needed · 🟠 check before launch · 🟡 money bug · 🟢 tidy up.

| ID | Check | Control | Default tier | Reference | Playbook rule |
|---|---|---|---|---|---|
| FD-01 | No double-entry ledger | Double-entry ledger | 🟡 | `money-and-ledger.md` | Rule 1 · Ledger |
| FD-02 | No daily reconciliation against the bank | Daily bank reconciliation | 🟡 (🟠 if customer funds sit in a pooled FBO account) | `money-and-ledger.md` | Rule 1 · Ledger |
| FD-03 | Marketing claims you can't back up | Claims backed by data | 🟠 | `consumer-and-marketing.md` | Rule 2 · Marketing |
| FD-04 | Disputes don't reach a case from every channel | Every channel opens a dispute | 🟠 | `consumer-and-marketing.md` | Rule 5 · Never trap a customer |
| FD-05 | No dispute deadlines, provisional credit or results | Dispute deadlines and provisional credit | 🟠 | `consumer-and-marketing.md` | Rule 5 · Never trap a customer |
| FD-06 | No OFAC sanctions screening | Sanctions screening | 🟠 (🔴 if willful) | `aml-and-sanctions.md` | Rule 4 · AML grows with signups |
| FD-07 | BSA/AML program (KYC/CIP, monitoring) | AML/KYC program that scales | 🟠 (🔴 if willful) | `aml-and-sanctions.md` | Rule 4 · AML grows with signups |
| FD-08 | Onboarding restrictions live in a document, not in code | Restrictions enforced in code | 🟠 | `aml-and-sanctions.md` | Rule 4 · AML grows with signups |
| FD-09 | Unlicensed money transmission | Licensed or bank-covered money movement | 🔴 | `money-and-ledger.md` | Rule 6 · The boring stuff |
| FD-10 | "FDIC insured" or "bank" misrepresentation | Accurate FDIC and bank wording | 🔴 | `consumer-and-marketing.md` | Rule 2 · Marketing |
| FD-11 | SAR "tipping off" | Neutral copy on flagged accounts | 🔴 | `aml-and-sanctions.md` | Rule 4 · AML grows with signups |
| FD-12 | No partner oversight or exit plan | Partner oversight and exit plan | 🟠 | `partners-and-vendors.md` | Rule 3 · Your partner's problem is your problem |
| FD-13 | Customer data outlives the partnership | Partner data deletion terms | 🟠 | `partners-and-vendors.md` | Rule 3 · Your partner's problem is your problem |
| FD-14 | ROSCA | Cancel as easy as signup | negative option / hard-to-cancel subscriptions — 🟠 | `consumer-and-marketing.md` | Rule 5 · Never trap a customer |
| FD-15 | Fees and credit costs not disclosed up front (TILA, EWA, "free") | Fees disclosed up front | 🟠 | `consumer-and-marketing.md` | Rule 2 · Marketing |
| FD-16 | Floating-point money | Integer or decimal money | 🟡 | `money-and-ledger.md` | Rule 6 · The boring stuff |
| FD-17 | No idempotency / race conditions | Idempotent, atomic money moves | 🟡 | `money-and-ledger.md` | Rule 1 · Ledger |
| FD-18 | Unverified webhooks | Verified webhooks | 🟡 | `money-and-ledger.md` | Rule 1 · Ledger |
| FD-19 | PCI-DSS (storing card data) | No card data on your servers | 🟠 | `security.md` | Rule 6 · The boring stuff |
| FD-20 | Sensitive data in plaintext or in logs | Sensitive data encrypted, kept out of logs | 🟠 | `security.md` | Rule 6 · The boring stuff |
| FD-21 | Customer data sent to AI or third-party APIs without controls | Redaction before AI and vendor calls | 🟠 if personal or financial data is sent / 🟢 otherwise | `partners-and-vendors.md` | Rule 6 · The boring stuff |
| FD-22 | No audit log or record retention, or a log that can be rewritten | Tamper-evident audit log and retention | 🟡 (🟠 if money or KYC records can be edited without a trace) | `security.md` | Rule 6 · The boring stuff |
| FD-23 | No age check (COPPA, CARD Act, minors) | Age rules enforced | 🟠 | `privacy.md` | Rule 6 · The boring stuff |
| FD-24 | E-SIGN Act consent / contract validity | E-SIGN consent recorded | 🟠 (financial apps) / 🟢 (others) | `consumer-and-marketing.md` | Rule 6 · The boring stuff |
| FD-25 | FCRA / ECOA (credit and alternative data) | Specific adverse-action reasons | 🟠 (🔴 if obtained under false pretenses) | `credit-and-ai-decisions.md` | Rule 7 · Explain the machine |
| FD-26 | AI / black-box credit decisions | Fair-lending testing | 🟠 | `credit-and-ai-decisions.md` | Rule 7 · Explain the machine |
| FD-27 | Remittance Transfer Rule (Reg E Subpart B) | Remittance disclosures | 🟠 | `money-and-ledger.md` | — |
| FD-28 | Unregistered securities / investment advice | No unregistered yield or advice | 🟠 | `consumer-and-marketing.md` | — |
| FD-29 | Unclaimed property (escheat) | Dormant-balance handling | 🟠 | `money-and-ledger.md` | — |
| FD-30 | Card network kill switch | Card-network risk controls | 🟡 | `money-and-ledger.md` | — |
| FD-31 | No wind-down plan: customers can't get their money back if you shut down | Wind-down plan | 🟠 (if you hold or track customer funds) | `money-and-ledger.md` | Rule 1 · Ledger |
| FD-32 | No written security program or incident response plan (GLBA Safeguards) | Written security program | 🟠 | `security.md` | Rule 6 · The boring stuff |
| FD-33 | UDAAP / dark patterns | No dark patterns | 🟠 | `consumer-and-marketing.md` | Rule 2 · Marketing |
| FD-34 | Broken object-level auth / Supabase RLS off | Per-user access control | 🟠 | `security.md` | — |
| FD-35 | Hardcoded or exposed secrets | Secrets out of code | 🟡 (🟠 if they unlock PII or money) | `security.md` | — |
| FD-36 | Trusting client-side state | Server-side trust decisions | 🟡 | `security.md` | — |
| FD-37 | Missing rate limiting | Rate limits | 🟡 | `security.md` | — |
| FD-38 | Missing MFA | MFA | 🟠 (financial or health apps) / 🟢 (others) | `security.md` | — |
| FD-39 | No backups / failover | Backups | 🟢 | `security.md` | — |
| FD-40 | Insecure defaults | Secure defaults | 🟢/🟡 | `security.md` | — |
| FD-41 | SEC cyber disclosure / Reg S-P | SEC disclosure duties (if registered) | 🟠 (only if it applies) | `security.md` | — |
| FD-42 | GDPR | No pre-consent third-party loads | third-party CDN / font leaks — 🟠 (only with EU/UK users) | `privacy.md` | — |
| FD-43 | CIPA | Consent for session replay | session replay without consent — 🟠 | `privacy.md` | — |
| FD-44 | BIPA | Biometric consent | biometrics without written release — 🟠 | `privacy.md` | — |
| FD-45 | CCPA/CPRA (no opt-out) | Do-not-sell opt-out | 🟠 | `privacy.md` | — |
| FD-46 | TCPA | SMS consent and STOP | automated SMS without consent — 🟠 | `privacy.md` | — |
| FD-47 | CAN-SPAM | Email unsubscribe | no unsubscribe — 🟠 | `privacy.md` | — |
| FD-48 | ADA / accessibility | Accessible UI | 🟠 | `privacy.md` | — |
| FD-49 | Cross-border bleed | Geo limits match licenses | 🟠 | `privacy.md` | — |
| FD-50 | Hallucinated / slopsquatted dependencies | Vetted dependencies | 🟡 (🟠 if the package runs in a money or PII path) | `ai-built-code.md` | — |
| FD-51 | GPL / copyleft code pulled in silently | License-clean code | 🟢 (🟡 if distributed) | `ai-built-code.md` | — |
| FD-52 | Prompt injection with real permissions | Scoped AI tools | 🟡 (🟠 if it can move money or read others' PII) | `ai-built-code.md` | — |
| FD-53 | Agentic "god mode" | Reviewed agent permissions | 🟡 | `ai-built-code.md` | — |
| FD-54 | Shadow AI exfiltration | No customer data in AI tools | 🟢 | `ai-built-code.md` | — |
| FD-55 | "Local correctness" / duplicated logic | One source of truth for money logic | 🟢 (🟡 if duplicated in money paths) | `ai-built-code.md` | — |
| FD-56 | Testing coverage collapse | Tests on the money path | 🟢 (🟡 if money paths are untested) | `ai-built-code.md` | — |
| FD-57 | The 90-day refactoring wall | Maintainable structure | 🟢 | `ai-built-code.md` | — |
| FD-58 | No GLBA privacy notice or sharing opt-out (Reg P) | Privacy notice and opt-out | 🟠 | `privacy.md` | Rule 6 · The boring stuff |
| FD-59 | Interest or yield advertised without the required APY terms (Reg DD) | Compliant APY advertising | 🟠 | `consumer-and-marketing.md` | Rule 2 · Marketing |
| FD-60 | Personal data over-exposed in a page or API response | Minimal data in pages and APIs | 🟠 | `security.md` | Rule 6 · The boring stuff |
| FD-61 | Non-standard or legacy payment integration | Current hosted payment flow | 🟡 (🟠 if card data or secret keys reach the client) | `money-and-ledger.md` | Rule 6 · The boring stuff |
| FD-62 | State-specific rules not handled for this product | State rules handled | 🟠 | `consumer-and-marketing.md` | Rule 6 · The boring stuff |
| FD-63 | One person can create and approve the same money movement (no maker-checker) | Maker-checker on money moves | 🟠 | `money-and-ledger.md` | Rule 1 · Ledger |
| FD-64 | Account deletion destroys records the law says to keep (or keeps everything forever) | Retention that matches the law | 🟠 | `privacy.md` | — |
| FD-65 | Business customers onboarded without identifying their owners (KYB) | Business owners identified (KYB) | 🟠 | `aml-and-sanctions.md` | Rule 4 · AML grows with signups |
| FD-66 | Account takeover can drain money: no limits, no step-up on risky changes | Takeover-resistant money movement | 🟠 | `aml-and-sanctions.md` | Rule 4 · AML grows with signups |
| FD-67 | No Reg E receipts or periodic statements for consumer accounts | Reg E statements and receipts | 🟡 (🟠 if you are the account holder of record) | `money-and-ledger.md` | Rule 5 · Never trap a customer |
| FD-68 | Bank-data access with no consent record or way to revoke it | Bank-data consent and revocation | 🟡 | `privacy.md` | — |
| FD-69 | Lending without servicemember protections (MLA/SCRA) | Covered-borrower check and 36% MAPR cap | 🟠 | `credit-and-ai-decisions.md` | Rule 6 · The boring stuff |
| FD-70 | Stablecoin issued, or yield paid on one, without permitted-issuer status (GENIUS Act) | Permitted issuer or regulated partner for dollar tokens | 🔴 | `money-and-ledger.md` | Rule 6 · The boring stuff |
| FD-71 | In-house collections with no conduct limits (UDAAP / Reg F) | Capped, logged, cease-aware collections | 🟠 | `consumer-and-marketing.md` | Rule 5 · Never trap a customer |
| FD-72 | Loan repayment requires auto-debit enrollment (Reg E compulsory use) | Autopay optional, with a real alternative | 🟠 | `consumer-and-marketing.md` | Rule 5 · Never trap a customer |
| FD-H1 | No BAA with vendors that touch PHI | BAAs with PHI vendors | 🟠 | `hipaa.md` | — |
| FD-H2 | PHI to ad/analytics pixels | No PHI in ad pixels | 🟠 | `hipaa.md` | — |
| FD-H3 | PHI sent to LLM APIs | No PHI to LLMs without a BAA | 🟠 | `hipaa.md` | — |
| FD-H4 | Weak access control on PHI | PHI access control | 🟠 | `hipaa.md` | — |
| FD-H5 | No audit logs for PHI access | PHI audit logs | 🟠 | `hipaa.md` | — |
| FD-H6 | No encryption in transit or at rest | PHI encryption | 🟠 | `hipaa.md` | — |
| FD-H7 | PHI in logs or error trackers | No PHI in logs | 🟠 | `hipaa.md` | — |
| FD-H8 | No breach notification process | Breach notification process | 🟠 | `hipaa.md` | — |
| FD-H9 | Selling, sharing, or knowingly disclosing PHI | No sale of PHI | 🔴 | `hipaa.md` | — |
| FD-H10 | Consumer health apps: FTC HBNR + state health-privacy laws | Health breach notice (FTC HBNR) | 🟠 | `hipaa.md` | — |
| FD-E1 | Payments or account access without strong customer authentication (PSD2 SCA) | SCA on EU payments and logins | 🟠 | `eu.md` | Rule 6 · The boring stuff |
| FD-E2 | SCA code not tied to the amount and payee (dynamic linking) | Dynamic linking | 🟡 | `eu.md` | Rule 6 · The boring stuff |
| FD-E3 | EU personal data without a lawful basis, records or rights path (GDPR) | GDPR basis, records and rights | 🟠 | `eu.md` | — |
| FD-E4 | SEPA transfers without Verification of Payee | Verification of Payee | 🟡 | `eu.md` | Rule 1 · Ledger |
| FD-E5 | No ICT incident process or third-party register (DORA) | DORA incident and vendor register | 🟠 | `eu.md` | Rule 3 · Your partner's problem is your problem |
| FD-E6 | Crypto services to EU clients without MiCA authorisation | MiCA authorisation | 🔴 | `eu.md` | Rule 6 · The boring stuff |
| FD-E7 | AI credit decisions for EU consumers without human review or explanation | Human review of EU credit AI | 🟡 (🟠 if fully automated declines) | `eu.md` | Rule 7 · Explain the machine |
| FD-E8 | EU AML gaps: EU sanctions lists, PEPs, CDD refresh | EU sanctions, PEP and CDD refresh | 🟠 | `eu.md` | Rule 4 · AML grows with signups |

## Pre-mortem question → checks

| # | Question | Checks |
|---|---|---|
| 1 | Could we prove right now that every customer's balance matches our bank's records? | FD-01, FD-02 |
| 2 | Which line of our marketing would a regulator read aloud first? | FD-03, FD-10, FD-15, FD-33, FD-59 |
| 3 | If our sponsor bank got a consent order tomorrow, what breaks? | FD-12, FD-13 |
| 4 | Does our alert backlog grow when signups double? | FD-06, FD-07, FD-08 |
| 5 | When a customer says "I didn't make this payment," which system starts the clock? | FD-04, FD-05 |
| 6 | Who could export customer data yesterday, and would we know if they had? | FD-20, FD-22, FD-34, FD-38 |
| 7 | Are we live in any state without our own license or a bank's cover? | FD-09 |
| 8 | Could we explain any automated decision in plain words to the person it affected? | FD-25, FD-26 |
| 9 | If we shut down tomorrow, how does every customer get their money back? | FD-31 |
| 10 | Whose job is it to notice when two of our systems disagree? | FD-02, FD-32 |
