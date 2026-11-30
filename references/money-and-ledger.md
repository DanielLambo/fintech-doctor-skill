# Money movement, ledgers and custody (FD-01–FD-31, FD-61, FD-63, FD-67, FD-70)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-01 · No double-entry ledger — 🟡
**Detect:** A mutable `balance` column updated in place (`balance: { increment }`, `UPDATE ... SET balance = balance - x`, `user.balance += amount`) with no append-only journal of paired debits and credits. Also look for balances that live only at a middleware provider, with no copy the company controls.
**Not a finding if:** Balances are derived from, or checked against, an append-only ledger (TigerBeetle, Formance, Modern Treasury Ledgers, Blnk, or a `ledger_entries` table with paired debit/credit rows written in one DB transaction). A cached balance column next to a real ledger is fine.
**Penalty:** No single statute. Without a journal you can't show whose money is whose, which is what a sponsor bank, an auditor, a state money-transmitter exam or a Reg E dispute will ask for. In CFPB v. Synapse (2025) the Bureau alleged Synapse failed to keep records that matched the partner banks' records; end users could not be matched to tens of millions of dollars.
**Fix:** Add an append-only double-entry ledger and write every balance change as paired entries inside one DB transaction. Treat the `balance` column as a cache.
**Playbook:** Rule 1 · Ledger.

### FD-02 · No daily reconciliation against the bank — 🟡 (🟠 if customer funds sit in a pooled FBO account)
**Detect:** No scheduled job compares the app's per-customer balances (or ledger totals) with the bank, FBO or processor statement. Look for cron/queue jobs named `reconcile`, `recon`, `settlement`, `statement`; a `breaks`/`mismatches` table; alerts on mismatches. Absence-type: trace from the ledger to wherever bank statements are ingested.
**Not a finding if:** A reconciliation job runs at least daily, mismatches land in a queue with an owner and an age, and aged breaks alert someone. Also not a finding if the sponsor bank keeps the per-customer subledger of record and the app only displays it.
**Penalty:** No single statute today. The FDIC proposed 12 CFR Part 375 (Oct 2024) to require banks holding custodial "FBO" accounts with transaction features to keep accurate beneficial-owner records and reconcile them daily. It was still a proposal when this reference was written: verify the current status before citing it. Sponsor-bank program agreements commonly require reconciliation already, and Synapse is what happens without it.
**Fix:** Reconcile every customer balance against the bank's records daily, put every mismatch in a queue with a named owner, and alert on any break older than one business day.
**Playbook:** Rule 1 · Ledger.

### FD-09 · Unlicensed money transmission — 🔴
**Detect:** The app holds user funds (a stored balance users can withdraw or send) or moves money between people: P2P, remittance, wallets, Rafiki/ILP outgoing payments, crypto custody. Trace where the money sits. If it's in the company's own bank or crypto account and is tracked in a `balance` column, the app is acting as the transmitter.
**Not a finding if:** A licensed partner holds the funds and is the transmitter of record: a sponsor bank through a BaaS (Unit, Synctera, Treasury Prime, Column, Increase, Lithic, Moov), Stripe Connect or Treasury, Dwolla, Wise Platform, Circle, Bridge, or an FBO account in the partner's name. Also not a finding if the app only initiates payments the user's own bank executes (pure Plaid/Open Banking pay-by-bank with no custody). Mention the partner's agreement terms as a checklist item.
**Penalty:** 18 USC 1960 — operating an unlicensed money transmitting business is a federal felony: fines and up to 5 years in prison. 31 USC 5330 / 31 CFR 1022.380 — failing to register with FinCEN as an MSB: up to $5,000 per violation, and each day is a separate violation. State money transmitter laws require a license in each state you serve, and each state sets its own penalties.
**Fix:** Move custody and transmission to a licensed partner (sponsor bank FBO or licensed processor) before real funds flow, then register with FinCEN if you're still an MSB.
**Bill:** GOV: $5,000 × days operating (low: 30 days). Criminal: yes.
**Playbook:** Rule 6 · The boring stuff.

### FD-16 · Floating-point money — 🟡
**Detect:** `Float`, `Double`, `REAL`, or `FLOAT` columns for amounts. `parseFloat`/`Number()` on amounts. JS number arithmetic on currency. `toFixed(2)` used as rounding. `Math.round(x * 100)` scattered around.
**Not a finding if:** Amounts are stored as integer minor units (`BigInt`/`Int` cents) or `Decimal`/`NUMERIC(19,4)`, and math uses a decimal library (decimal.js, big.js, dinero.js, `Prisma.Decimal`). Display-only formatting of an already-correct value is fine.
**Penalty:** Rounding drift breaks reconciliation, and disclosed amounts stop matching charged amounts, which creates Reg E error claims (12 CFR 1005.11) and Remittance Rule accuracy problems (1005.31). You owe restitution to every affected user.
**Fix:** Store integer cents (or `Decimal`) and do all money math in a decimal library. Convert to float only for display.
**Bill:** LOSS: small per transaction but on every one. LAWSUIT: overlaps with FD-04 if disclosed and charged amounts differ.
**Playbook:** Rule 6 · The boring stuff.

### FD-17 · No idempotency / race conditions — 🟡
**Detect:** POST handlers that move money with no idempotency key, no unique constraint on a request ID, no `SELECT ... FOR UPDATE`, no serializable transaction, and a balance check done separately from the debit (check-then-act). Double-clicking the submit button sends twice. Retried jobs re-pay.
**Not a finding if:** An idempotency key is enforced by a unique index, the debit is atomic (`UPDATE ... SET balance = balance - x WHERE balance >= x` or a row lock), and the processor call passes an idempotency key.
**Penalty:** Direct loss on every duplicate and every overdraft, plus a Reg E error claim each time (12 CFR 1005.11).
**Fix:** Require an `Idempotency-Key` per money request with a unique index, debit atomically inside a locked transaction, and pass idempotency keys to the processor.
**Bill:** LOSS: average transfer × duplicate rate (assume 0.1–1%).
**Playbook:** Rule 1 · Ledger.

### FD-18 · Unverified webhooks — 🟡
**Detect:** Webhook routes (Stripe, Plaid, Rafiki, Circle, KYC vendors) that act on the body without verifying a signature. Watch for `JSON.parse(body)` with no `constructEvent`/HMAC check, or a parsed JSON body where the signature check needs the raw body.
**Not a finding if:** Signature verification runs on the raw body with a constant-time compare and secrets kept server-side, and replays are rejected (timestamp tolerance or event ID dedupe).
**Penalty:** An attacker POSTs `payment_succeeded` and credits themselves. The loss is whatever amount they type in. Rafiki webhooks also drive incoming payment state.
**Fix:** Verify the provider signature on the raw body before parsing, dedupe on event ID, and re-fetch the object from the provider API before crediting.
**Bill:** LOSS: uncapped.
**Playbook:** Rule 1 · Ledger.

### FD-27 · Remittance Transfer Rule (Reg E Subpart B) — 🟠
**Detect:** Consumer transfers to recipients abroad (cross-border ILP/Rafiki, FX corridors, wallet-to-foreign-wallet). Check for a pre-payment disclosure (exchange rate, fees, taxes, amount received), a receipt with the date funds will be available and error and cancellation rights, a 30-minute cancellation window, and the error-resolution process (12 CFR 1005.33).
**Not a finding if:** The provider made 500 or fewer remittance transfers in both the previous and the current calendar year (the normal-course-of-business safe harbor), or a licensed partner is the remittance provider of record and issues the disclosures. Keep this one in mind for anything built on Rafiki/ILP.
**Penalty:** EFTA damages as in FD-04 (class actions up to the lesser of $500k or 1% of net worth), refunds of fees and amounts, and CFPB enforcement with civil penalties under 12 USC 5565 (about $7k/day, $36k/day reckless, $1.4M/day knowing).
**Fix:** Show a pre-payment disclosure with the exact received amount, send a compliant receipt, enforce a 30-minute cancellation window, and route errors through a 90-day error-resolution flow.
**Bill:** LAWSUIT: as FD-04 for international transfers. GOV: tier-1 CFPB penalty × days.

### FD-29 · Unclaimed property (escheat) — 🟠
**Detect:** User balances that can sit forever with no dormancy tracking, no last-activity timestamp, no owner outreach, and no escheat reporting.
**Not a finding if:** A sponsor bank holds and escheats the funds, or a dormancy job and state reporting exist.
**Penalty:** State unclaimed property laws — after 3–5 years of inactivity balances belong to the state. Audits bring back-reporting plus interest (often around 12%/yr) and penalties (up to 25–50% of the amount in some states, e.g., Delaware).
**Fix:** Track last owner-initiated activity, send dormancy notices, and report and remit to the owner's state on its schedule.
**Bill:** GOV: dormant balances × (1 + 25% penalty). Usually small for young apps, so mention it, don't lead with it.

### FD-30 · Card network kill switch — 🟡
**Detect:** High-risk business types (crypto, gambling-adjacent, cash-like P2P, adult, nutraceuticals) on Stripe or a standard processor. Card-funded wallet top-ups. No fraud controls (3DS, Radar rules, velocity limits) on card funding.
**Not a finding if:** The business type is allowed under the processor's terms and fraud controls are on.
**Penalty:** Network monitoring programs (Visa VAMP, Mastercard ECM) bring fines of roughly $1,000s to $100k+/month. The MATCH/TMF list bars you from card processing for about 5 years. Processors (Stripe included) can freeze funds and hold reserves for 90–180 days.
**Fix:** Check the processor's restricted-business list against your model, turn on 3DS and Radar/velocity rules, and track your chargeback ratio monthly (keep it under 0.9%).
**Bill:** LOSS: frozen funds = your monthly volume × hold period.

### FD-31 · No wind-down plan: customers can't get their money back if you shut down — 🟠 (if you hold or track customer funds)
**Detect:** No way to export per-customer balances in a format the bank or a trustee could use, no documented wind-down or failover runbook, and no customer-communication plan. Check `docs/`, runbooks, and whether any job produces a beneficial-owner balance file for the bank.
**Not a finding if:** The sponsor bank holds the per-customer subledger of record, or the app produces a daily per-customer balance file the bank receives, plus a dated wind-down plan with an owner.
**Penalty:** No direct statute for most fintechs. This is the Synapse failure mode: more than 100,000 people were cut off from their money for months because nobody could say who was owed what. The FDIC's proposed Part 375 (Oct 2024; verify status) would require banks to be able to identify beneficial owners and balances in custodial accounts, so expect sponsor banks to demand this from you.
**Fix:** Send the bank a daily per-customer balance file, write a wind-down runbook (who decides, how funds return, how customers are told), and test it once a year.
**Playbook:** Rule 1 · Ledger.

### FD-61 · Non-standard or legacy payment integration — 🟡 (🟠 if card data or secret keys reach the client)
**Detect:** Legacy or discouraged payment APIs (Stripe `charges.create`, `tokens.create`, Sources; hand-rolled card forms that post to your server), payment amounts or prices computed on the client and charged as sent, secret keys used from client code, unknown or self-built "gateways" that store card or bank details, and no idempotency on charge calls. From Stripe's own best-practices skill: a full-access `sk_` key where a restricted `rk_` key would do; order fulfillment on the success page instead of in a verified webhook for `checkout.session.completed` and `checkout.session.async_payment_succeeded`; `automatic_tax` turned on with no active registration in the customer's state (Stripe then collects $0 tax, silently); webhook handlers that skip signature verification.
**Not a finding if:** Payments run through the processor's current hosted flow (Stripe Checkout or Payment Element with PaymentIntents, Adyen Drop-in, Braintree Hosted Fields), amounts are looked up server-side by ID, and keys stay on the server. A legacy API that still works is 🟢 unless it forces you to touch card data.
**Penalty:** No single statute: the risks are PCI scope (FD-19), card-network rules and processor terms (FD-30), lost authentication features such as 3-D Secure, and price tampering (FD-36). Processors can freeze funds or terminate accounts that violate their terms.
**Fix:** Move to the processor's current hosted flow, look up prices server-side, and add idempotency keys to every charge. Swap `sk_` for a minimum-permission `rk_` key, fulfill only from the signed webhook (gated on `payment_status`), and confirm tax registrations under Dashboard → Tax before relying on `automatic_tax`.
**Playbook:** Rule 6 · The boring stuff.

### FD-63 · One person can create and approve the same money movement (no maker-checker) — 🟠
**Detect:** Admin or ops routes that issue payouts, refunds, manual balance adjustments, limit increases or account unfreezes in a single step: no approval record, no check that the approver differs from the initiator (`approved_by` missing, or never compared with `created_by`), one "admin" role that can do all of it, no log of break-glass access.
**Not a finding if:** Money-moving admin actions need a second person (approval row with `approver_id != initiator_id` enforced in code, not just in the UI), or the action can only be taken in the partner bank's console under its own dual control.
**Penalty:** No single statute for private startups. Sponsor banks require dual control in program agreements, examiners test it as an internal control (FFIEC), public companies need it for SOX §404, and the direct risk is insider fraud and fat-finger losses that the ledger can't explain.
**Fix:** Add an approvals table (action, amount, initiator, approver, timestamps), enforce `approver != initiator` server-side before execution, split roles so no one holds both, and alert on self-approval attempts.
**Playbook:** Rule 1 · Ledger.

### FD-67 · No Reg E receipts or periodic statements for consumer accounts — 🟡 (🟠 if you are the account holder of record)
**Detect:** A consumer account that moves money electronically (wallet, debit/prepaid, P2P, payroll card) with no statement generation: nothing monthly for months with transfers and at least quarterly otherwise, or statements missing the required items (amount, date, type and counterparty of each transfer, fees, opening and closing balances, and the address/phone for reporting errors).
**Not a finding if:** The sponsor bank or program manager issues statements (confirm in the program agreement), or a prepaid account uses the Reg E alternative: balance by phone, 12 months of history online and 24 months on written request (12 CFR 1005.18(c)).
**Penalty:** 12 CFR 1005.9 (receipts and periodic statements); 12 CFR 1005.18 for prepaid. Electronic Fund Transfer Act civil liability (15 USC 1693m): actual damages plus statutory damages of $100–$1,000 per individual action; class actions up to the lesser of $500,000 or 1% of net worth. Statements also start the 60-day clock for error disputes (FD-05).
**Fix:** Generate monthly statements from the ledger (FD-01) with the required fields and error-resolution notice, or document that the bank sends them; for prepaid, expose 12 months of history and a balance line.
**Playbook:** Rule 5 · Never trap a customer.

### FD-70 · Stablecoin issued, or yield paid on one, without permitted-issuer status (GENIUS Act) — 🔴
**Detect:** Code that mints, issues or redeems a dollar-pegged token: contract deployment and mint functions, a liabilities ledger for your own token, marketing that calls the token a stablecoin. Also interest, yield or rewards paid on customers' stablecoin balances, and custody or distribution of third-party stablecoins as a core service.
**Not a finding if:** The app only lets users hold or pay with an established third-party stablecoin (USDC, USDT, PYUSD) through a licensed partner and pays nothing on the balance; or the issuer holds permitted payment stablecoin issuer status (federal- or state-qualified) and the code matches the approval's scope.
**Penalty:** GENIUS Act (2025): only permitted payment stablecoin issuers may issue payment stablecoins in the US, reserves must be identifiable and 1:1 in defined assets, issuers are BSA financial institutions, and paying holders interest or yield on the coin is banned. Takes effect the earlier of January 18, 2027 or 120 days after final implementing rules; from July 2028 US digital-asset service providers may not offer non-permitted stablecoins at all. Penalty amounts sit in rulemaking — verify current status before quoting any figure. Issuing today still triggers the FD-09 money-transmission and FD-28 securities analysis, and MiCA (FD-E6) governs EU users.
**Fix:** Don't mint. Use a permitted issuer or regulated partner for dollar tokens, remove any yield tied to holding the coin (rewards on the balance are the banned pattern), and put the launch plan against the Act's effective dates with counsel.
**Playbook:** Rule 6 · The boring stuff.
