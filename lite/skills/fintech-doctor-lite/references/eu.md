# EU module (FD-E0–FD-E8)

Optional module: load only when the scan reports the `EU users` signal (EUR, IBAN/SEPA, EU locales, GDPR/PSD2 terms) or the user says they serve EU customers. Same entry format as the other references. Dates below were checked in November 2026; re-check anything marked "pending".

## FD-E0 · Decide which regime applies first

- **Selling to EU residents at all** → GDPR applies (FD-E3), wherever the company sits (GDPR Art. 3(2)).
- **You are a payment or e-money institution, or a bank** → PSD2 SCA (FD-E1, FD-E2), Verification of Payee (FD-E4), DORA (FD-E5), AML (FD-E8) apply to you directly.
- **You sit on top of a licensed EU partner** (Stripe, Adyen, Swan, Treezor, Railsr) → most PSD2/DORA duties are the partner's; your job is to not break their SCA flow and to meet their contract. Findings become 🟡 "partner dependency" unless you bypass their controls.
- **Crypto services to EU clients** → MiCA (FD-E6).
- **AI deciding creditworthiness** → GDPR Art. 22 now, AI Act later (FD-E7).
- **Trading, investment advice, bank capital (MiFID II, Basel III)** → out of scope; say so and recommend specialist counsel.

Penalties: GDPR fines up to €20M or 4% of worldwide annual turnover, whichever is higher (Art. 83(5)). PSD2, DORA, MiCA and AML penalties are set by each member state's regulator; never quote a single EU number for them.

Coming: PSD3 and the Payment Services Regulation (PSR) replace PSD2 and the E-Money Directive. Final compromise texts were published in April 2026; Official Journal publication was expected in late 2026, with a transition period after that (pending). Flag it as "plan for", never as a current finding.

---

### FD-E1 · Payments or account access without strong customer authentication (PSD2 SCA) — 🟠
**Detect:** A PSP-facing flow (card payments, account login, payment initiation) where online payments or account access skip a second factor: card charges with 3-D Secure forced off (`request_three_d_secure: 'none'`-style flags, `off_session` on first charges), login with password only on an account-servicing app, exemption flags set without a fraud-rate basis.
**Not a finding if:** A licensed partner runs SCA (Stripe/Adyen hosted flows with 3DS on), or a valid exemption applies and is recorded: low-value (≤ €30 each, until €100 cumulative or five transactions since the last SCA), recurring payments of the same amount to the same payee after the first, trusted beneficiaries, or transaction risk analysis (TRA) within the PSP's own fraud rate.
**Penalty:** PSD2 Art. 97; RTS (EU) 2018/389. Payers can reclaim unauthorised payments and the PSP that skipped SCA carries the loss (PSD2 Art. 74(2)). Regulators set fines nationally.
**Fix:** Keep SCA on by default; apply exemptions only from the processor's risk engine and log which one was used. TRA limits for remote card payments: up to €100 at a fraud rate ≤ 0.13%, €250 at ≤ 0.06%, €500 at ≤ 0.01%. For credit transfers: €100 at ≤ 0.015%, €250 at ≤ 0.01%, €500 at ≤ 0.005% (RTS Annex).
**Playbook:** Rule 6 · The boring stuff.

### FD-E2 · SCA code not tied to the amount and payee (dynamic linking) — 🟡
**Detect:** A self-built payment authentication step (OTP, push approval) whose code or approval screen doesn't show and bind the exact amount and payee; codes reusable across payments; amount editable after approval.
**Not a finding if:** The processor's hosted 3DS or the bank partner's app performs authentication.
**Penalty:** RTS (EU) 2018/389 Art. 5. Same liability shift as FD-E1.
**Fix:** Show amount and payee on the approval screen, derive the code from both, and invalidate it if either changes.
**Playbook:** Rule 6 · The boring stuff.

### FD-E3 · EU personal data without a lawful basis, records or rights path (GDPR) — 🟠
**Detect:** EU users with no record of which lawful basis covers each use of their data (Art. 6), no way to answer access/deletion/portability requests within a month (Art. 12, 15–20), processors (KYC, email, analytics, LLM APIs) with no data processing agreement (Art. 28), and transfers to the US with no transfer mechanism (Art. 44–46, e.g. EU-US Data Privacy Framework certification or SCCs).
**Not a finding if:** A record of processing (Art. 30), DPAs with each vendor, a working request inbox with deadlines, and a transfer basis per vendor exist.
**Penalty:** GDPR Art. 83: up to €20M or 4% of worldwide annual turnover for basis, rights and transfer failures; up to €10M or 2% for record-keeping and processor failures.
**Fix:** Write a one-page record of processing, sign DPAs, wire a data-request queue with a 30-day clock, and pair with FD-64 so deletions don't destroy records AML law requires.

### FD-E4 · SEPA transfers without Verification of Payee — 🟡
**Detect:** A PSP that sends euro credit transfers (standard or instant) without checking the payee name against the IBAN before the payer authorises, or that hides the match/no-match result.
**Not a finding if:** You aren't the PSP (a licensed partner sends the transfer and runs VoP), or VoP runs and the result is shown before confirmation.
**Penalty:** Instant Payments Regulation (EU) 2024/886, amending the SEPA Regulation; VoP applied to euro-area PSPs from 9 October 2025. A PSP that fails to offer it is liable for the resulting misdirected payment. PSR will extend VoP further (pending).
**Fix:** Call the partner's VoP endpoint, show the result (match, close match with the real name, no match), and let the payer cancel.
**Playbook:** Rule 1 · Ledger.

### FD-E5 · No ICT incident process or third-party register (DORA) — 🟠
**Detect:** A regulated EU financial entity (payment/e-money institution, bank, CASP, investment firm) with no way to classify and report major ICT incidents, no register of ICT third-party providers (cloud, KYC, core banking), and no exit plan for critical ones.
**Not a finding if:** The company isn't a DORA financial entity (a pure software vendor to one is covered only through contracts), or the incident playbook, register and exit plans exist.
**Penalty:** Digital Operational Resilience Act, Regulation (EU) 2022/2554, applying since 17 January 2025: ICT risk framework (Art. 5–16), incident reporting (Art. 17–23), third-party register (Art. 28(3)). Fines set nationally.
**Fix:** Keep a vendor register (FD-12 inventory plus criticality and exit plan), an incident severity matrix with reporting clocks, and yearly resilience tests.
**Playbook:** Rule 3 · Your partner's problem is your problem.

### FD-E6 · Crypto services to EU clients without MiCA authorisation — 🔴
**Detect:** Custody, exchange, transfer or trading of crypto-assets offered to EU residents (EU locales, EUR on-ramps, EU KYC countries) by an entity with no CASP authorisation and no authorised partner doing the regulated part.
**Not a finding if:** An authorised CASP provides the service under its own licence and you only refer clients, or EU residents are geo-blocked (FD-49).
**Penalty:** Markets in Crypto-Assets Regulation, (EU) 2023/1114. The transitional period ended EU-wide on 1 July 2026; since then unauthorised firms must stop serving EU clients. Fines and orders are set nationally. Requires legal review.
**Fix:** Geo-block EU residents until a CASP licence or authorised partner is in place.
**Playbook:** Rule 6 · The boring stuff.

### FD-E7 · AI credit decisions for EU consumers without human review or explanation — 🟡 (🟠 if fully automated declines)
**Detect:** A model or LLM that approves, declines or prices credit for EU consumers with no human review path, no explanation, or no way to contest.
**Not a finding if:** A human makes or can override the decision, the applicant is told the main reasons and can contest, and model inputs are documented (pair with FD-25, FD-26).
**Penalty:** GDPR Art. 22 (solely automated decisions with legal or similar effect) applies now. Under the AI Act, creditworthiness scoring of natural persons is high-risk (Annex III); the Digital Omnibus on AI moved those obligations from 2 August 2026 to 2 December 2027. The Consumer Credit Directive (EU) 2023/2225, applying from 20 November 2026 as transposed by each member state, adds a right to human intervention in automated creditworthiness assessments.
**Fix:** Route declines through human review or an appeal, give specific reasons, and log model version and inputs per decision.
**Playbook:** Rule 7 · Explain the machine.

### FD-E8 · EU AML gaps: EU sanctions lists, PEPs, CDD refresh — 🟠
**Detect:** Screening only against OFAC (no EU consolidated list, no UN or UK HMT list for UK users), no PEP screening including family and close associates, CDD never refreshed, matches auto-cleared with no second reviewer.
**Not a finding if:** A KYC vendor screens EU, UN and UK lists plus PEPs at onboarding and on list updates, matches go to a second reviewer, and refresh dates are stored.
**Penalty:** Today: AMLD4/5 as transposed by each member state, plus EU restrictive-measures regulations. From 10 July 2027 the AML Regulation, (EU) 2024/1624, applies directly: refresh customer data at least yearly for high-risk customers and every five years for others, keep records five years. Fines set nationally; AMLA supervises the largest cross-border firms.
**Fix:** Add the EU consolidated list and PEP screening to the KYC vendor config, rescreen on list updates, store `next_review_at` per customer, and require a second reviewer on matches.
**Playbook:** Rule 4 · AML grows with signups.
