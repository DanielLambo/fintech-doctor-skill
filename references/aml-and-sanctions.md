# AML, sanctions and onboarding controls (FD-06–FD-11)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-06 · No OFAC sanctions screening — 🟠 (🔴 if willful)
**Detect:** Look at signup/KYC and every outgoing transfer, payout, or crypto withdrawal. Is the name, address, country, or wallet address screened against the SDN list? Is there country blocking for comprehensively sanctioned jurisdictions (Cuba, Iran, North Korea, Syria, Crimea/DNR/LNR regions)?
**Not a finding if:** A KYC vendor with sanctions screening runs at onboarding and on transfers (ComplyAdvantage, Alloy, Persona with watchlists, Sardine, Middesk, Chainalysis/TRM/Elliptic for wallets), or the sponsor bank or processor contractually screens every transaction. Ongoing re-screening is still worth a checklist item.
**Penalty:** IEEPA (50 USC 1705) — civil penalty up to about $377,700 per violation or twice the transaction value, whichever is greater. Liability is strict, so intent doesn't matter. Willful violations are criminal: up to $1M and 20 years.
**Fix:** Screen users at signup and counterparties on every transfer through a sanctions API, block sanctioned jurisdictions by IP and address, and log the result of every screening.
**Bill:** GOV low $0 (no sanctioned party found yet), high $377,700 × an assumed 1–3 transactions. Note that the real exposure depends on whether a sanctioned person actually used the app.
**Playbook:** Rule 4 · AML grows with signups.

### FD-07 · BSA/AML program (KYC/CIP, monitoring) — 🟠 (🔴 if willful)
**Detect:** An MSB or money-moving app with no identity verification at onboarding, no transaction monitoring rules (velocity, structuring, high-risk corridors), no SAR workflow, no AML officer, and AI-template KYC that only checks "a name and DOB were entered".
**Not a finding if:** The sponsor bank or BaaS runs CIP/KYC and monitoring and the app passes data through correctly.
**Penalty:** 31 CFR 1022.210 requires MSBs to have a written AML program. BSA civil penalties (31 USC 5321) run per violation per day, and fintech settlements reach the millions (e.g., Wise $2.5M multistate 2024, Block/Cash App $80M multistate 2025). Willful violations are criminal (31 USC 5322).
**Fix:** Use a KYC/CIP vendor at onboarding, add monitoring rules with case management and a SAR workflow, and name a BSA officer.
**Bill:** GOV: low $50k, high $1M+ depending on volume.
**Playbook:** Rule 4 · AML grows with signups.

### FD-08 · Onboarding restrictions live in a document, not in code — 🟠
**Detect:** Restrictions from a sponsor bank, regulator, consent order or program agreement (no high-risk customers, no businesses in certain categories, supported states only, age minimums, transaction caps) that appear in docs, tickets, comments or config but are not enforced on the server during signup and transfers. Look for `docs/compliance`, `program`, `prohibited`, `restricted`, `high_risk`, `allowed_states`, TODOs, and client-only checks. Absence-type: trace signup → risk rating → account creation and show where the rule should be enforced.
**Not a finding if:** Each restriction is a server-side rule with a test that fails if a blocked applicant gets through.
**Penalty:** Breaching a regulator's requirement or a bank program agreement. Historical lead: FCA (UK) v. Starling Bank (Oct 2024, £28.96M) — after agreeing not to onboard high-risk customers, Starling opened over 54,000 accounts for 49,000 of them; its sanctions screening had also checked only a fraction of the list since 2017. US equivalents run through the sponsor bank's consent order and your contract with it.
**Fix:** Turn every onboarding restriction into a server-side policy with an owner and a test, and log every decision it makes.
**Playbook:** Rule 4 · AML grows with signups.

### FD-11 · SAR "tipping off" — 🔴
**Detect:** User-facing strings (toasts, emails, support macros, AI support-bot prompts) that tell a user their account or transaction was flagged as suspicious, is under AML or fraud investigation, or was reported to FinCEN or authorities. Grep UI copy and LLM system prompts for "suspicious activity", "flagged", "reported", "money laundering", "under review".
**Not a finding if:** The copy is neutral and says nothing about suspicion or reporting ("We need a bit more information to complete this transfer", "This transfer couldn't be completed"). Generic fraud alerts sent to the account owner about a third party ("Was this you?") are fine.
**Penalty:** 31 USC 5318(g)(2) prohibits disclosing a SAR or the fact one was filed. Violations bring BSA civil penalties (31 USC 5321) and criminal penalties (31 USC 5322: up to $250k and 5 years, or $500k and 10 years as part of a pattern).
**Fix:** Replace the copy with neutral language that doesn't mention monitoring, flagging, or reporting, and keep the internal flag reason in admin-only fields.
**Bill:** GOV: low $25k, high $250k per message template. Criminal: yes.
**Playbook:** Rule 4 · AML grows with signups.

### FD-65 · Business customers onboarded without identifying their owners (KYB) — 🟠
**Detect:** Business or legal-entity accounts (EIN/tax ID, `company_name`, `business_type`, Connect `business_type: 'company'`) where onboarding verifies only the person signing up: no collection of each 25%+ owner and one controlling person, no verification of the business itself (registration, address), no re-check when ownership changes.
**Not a finding if:** A KYB vendor or the processor's hosted onboarding collects and verifies owners and the business (Stripe Connect onboarding with `owners_provided`, Middesk, Persona/Alloy KYB, the sponsor bank's own KYB), or the product has no business customers.
**Penalty:** FinCEN's CDD Rule (31 CFR 1010.230) requires covered institutions (banks, broker-dealers, mutual funds, futures firms) to identify and verify each 25%+ owner and one control person of a legal-entity customer. Fintechs on a sponsor bank inherit it through the program agreement; money services businesses carry risk-based customer due diligence under their AML program (31 CFR 1022.210). Since 13 February 2026, FinCEN exceptive relief lets covered institutions verify owners at the customer's first account opening rather than every new account; FinCEN proposed further CDD amendments on 12 November 2026 (pending). US companies no longer report beneficial owners to FinCEN under the Corporate Transparency Act, so there's no government database to lean on: you collect it.
**Fix:** Add a KYB step for business accounts that collects owners at 25%+ and a control person, verifies the business and those people, screens them (FD-06), and re-asks when the customer reports an ownership change.
**Playbook:** Rule 4 · AML grows with signups.

### FD-66 · Account takeover can drain money: no limits, no step-up on risky changes — 🟠
**Detect:** Payout, withdrawal or send routes with no per-user amount or velocity limits; changing the payout bank account, email, phone, password or MFA without re-authentication, a cooling-off delay or a notice to the old contact; first payouts from a new device or to a new destination released instantly; no alerting on bursts of failed logins or new-payee sends.
**Not a finding if:** Limits and velocity rules exist server-side (or in the processor/bank, e.g. Stripe Radar rules, Unit/Treasury Prime limits), sensitive changes require step-up auth plus a notice to the previous contact, and new destinations get a hold or lower limit.
**Penalty:** Reg E caps consumer liability for unauthorized transfers ($50 if reported within 2 business days, $500 within 60 days; 12 CFR 1005.6), so the provider absorbs most account-takeover losses on consumer accounts. Nacha's fraud-monitoring rules require every non-consumer ACH originator and third-party sender or service provider to have risk-based processes to identify fraudulent entries (phase 2, all volumes, from 22 June 2026). FFIEC's 2021 authentication guidance shapes what sponsor banks expect.
**Fix:** Add per-user daily/weekly limits and velocity rules on the server, require step-up auth and a 24–72h hold for payout-destination changes, notify the old email/phone on any contact change, and alert on new-device or new-payee bursts.
**Playbook:** Rule 4 · AML grows with signups.
