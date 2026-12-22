# Fix recipes

One `## FD-xx` section per check. Search for the ID and read only that section. Recipes are patterns to adapt, not code to paste: name the user's own files and types when you explain one. The doctor never applies a recipe during a diagnosis. It shows the change, and edits only if the user asks.

Each recipe ends with **Done when**, the evidence that closes the finding on recheck.

## FD-01
1. Add an append-only `ledger_entries` table: `id, journal_id, account_id, amount_minor (bigint, signed), currency, created_at`, unique `(journal_id, account_id)`.
2. Write every money movement as one journal of entries that sum to zero, inside one DB transaction.
3. Derive balances from entries (or keep `balance` only as a cache updated in the same transaction).
4. Block updates and deletes on entries (DB permissions or a trigger).
```ts
await db.$transaction([
  db.ledgerEntry.create({ data: { journalId, accountId: from, amountMinor: -amt } }),
  db.ledgerEntry.create({ data: { journalId, accountId: to,   amountMinor:  amt } }),
]);
```
**Done when:** no code path writes `balance` directly; a test proves every journal sums to zero.

## FD-02
1. Ingest the bank/BaaS/processor statement daily (API or SFTP file).
2. Compare per-account ledger totals with the statement; write every difference to a `recon_breaks` table with `amount, detected_at, owner, status`.
3. Alert when a break is older than one business day; report open breaks weekly.
**Done when:** yesterday's reconciliation run and its open breaks can be shown on request.

## FD-03
1. List every objective claim in the copy (amounts, speed, "free", "guaranteed", rates).
2. For each, record the query or metric that proves it and the date checked (a `claims-register.md` is enough).
3. Rewrite any claim most users can't get ("up to $500" → "most members start at $50").
**Done when:** every claim in the UI has a register entry newer than its last copy change.

## FD-04
1. Create one `disputes` table with `channel` (app, chat, email, phone, bot) and `notice_at`.
2. Make every channel create a dispute: support tooling flags messages like "didn't make this payment" and opens a case instead of closing the ticket.
3. If a partner investigates, store the partner case ID and acknowledgment time.
**Done when:** a test sends a dispute through each channel and finds one case per message.

## FD-05
1. On create, compute `due_at` from `notice_at` (Reg E: 10 business days, or 45 days with provisional credit; Reg Z: acknowledge within 30 days, resolve within two billing cycles, max 90).
2. Auto-issue provisional credit when the investigation will pass day 10 (Reg E).
3. Send written results; correct confirmed errors within one business day.
4. Daily report: created vs sent to partner vs resolved vs past due.
**Done when:** the past-due count is zero, or each past-due item has an owner.

## FD-06
1. Screen name, DOB, address and country at signup, and counterparties on every payout, through a sanctions API (or the partner's screening, confirmed in the contract).
2. Re-screen existing customers when the list updates.
3. Store result, vendor case ID and timestamp; block and escalate on a hit.
**Done when:** a test user from the published SDN list is blocked in staging.

## FD-07
1. Name a BSA/AML owner; write a short program (CIP/KYC, monitoring rules, SAR workflow, training).
2. Monitoring rules with case management; track alerts per analyst monthly.
3. Plan staffing against signup growth.
**Done when:** alert backlog and age are reported monthly and stay flat as signups grow.

## FD-08
1. Turn each restriction (states, business types, risk levels, age, limits) into a server-side policy function used by signup and transfers.
2. Log every decision with the rule that fired.
3. Add a test per restriction that fails if a blocked applicant gets through.
**Done when:** each documented restriction has a matching test.

## FD-09
1. Map where funds sit. If in your own account, move custody to a sponsor bank FBO or licensed processor before real money flows.
2. Get the partner agreement reviewed: who is the transmitter of record, who runs KYC, disputes and complaints.
3. Register with FinCEN if you remain an MSB; plan state licensing only with counsel.
**Done when:** the partner agreement names the licensed party and your code never holds funds in your own account.

## FD-10
Replace "bank", "FDIC insured" and "your money is insured" with: "<App> is a financial technology company, not a bank. Banking services provided by <Bank>, Member FDIC. FDIC insurance covers the failure of <Bank> only." Get the bank's sign-off on every page that mentions insurance.
**Done when:** no unqualified "bank" or insurance claim remains in UI or app-store copy.

## FD-12
1. Put each partner behind an interface (`BankProvider`, `KycProvider`) so calls aren't scattered.
2. Keep your own ledger copy; never rely on middleware as the only record.
3. Write a dated exit plan: second partner, migration steps, customer comms, owner.
4. Re-review each partner yearly and when it makes the news (consent orders, breaches).
**Done when:** the exit plan has a date and owner, and partner calls go through one module.

## FD-13
1. Keep a data map: partner → fields sent → retention → deletion contact.
2. Add deletion and breach-notice terms to contracts.
3. On offboarding, request deletion and store the confirmation.
**Done when:** every configured vendor appears in the data map, and offboarded ones have deletion confirmations.

## FD-14
1. Show renewal terms and price next to the pay button; require an unchecked consent box.
2. Self-serve cancel in the same medium as signup (e.g. Stripe Customer Portal or `cancel_at_period_end`).
3. California consumers: annual reminder with product, amount, frequency and how to cancel (see `--states`).
**Done when:** cancel takes no more steps than signup, tested end to end.

## FD-15
Show every fee and the APR before confirmation, default tips to $0, and keep "free" off any feature that has a paid speed or tier. Route credit through a licensed lender with Reg Z disclosures.
**Done when:** the confirm screen shows the total cost, and "free" copy matches the fee table.

## FD-16
Store amounts as integer minor units (`BigInt` cents) or `Decimal(19,4)`. Do math in a decimal library (decimal.js, dinero.js, Python `Decimal`). Convert to float only for display. Migrate existing columns with a checked conversion script.
**Done when:** no money column is float/real/double and no `parseFloat` touches amounts.

## FD-17
1. Require an `Idempotency-Key` header on money endpoints; store it with a unique index.
2. Debit atomically (`UPDATE … SET balance = balance - x WHERE balance >= x` or a row lock in one transaction).
3. Pass idempotency keys to the processor.
**Done when:** a double-submit test creates one transaction.

## FD-18
Verify the provider's signature on the raw body before parsing (`stripe.webhooks.constructEvent`, Plaid JWT, Twilio signature), reject stale timestamps, dedupe on event ID, and re-fetch the object from the provider before crediting.
**Done when:** a forged or replayed webhook test is rejected.

## FD-19
Use processor-hosted fields (Checkout, Payment Element, Drop-in, Hosted Fields); store only tokens and last-4; delete stored PAN/CVV and purge logs and backups.
**Done when:** no card number or CVV field exists in schemas, logs or request handlers.

## FD-20
Encrypt sensitive columns at the application layer or tokenize them in a vault (keys outside the DB); keep last-4 where possible; add redaction to logger and error tracker (`beforeSend`, redact paths).
**Done when:** SSN, account and routing columns are encrypted and a log search finds none.

## FD-21
Wrap every model or vendor call in a `redact()` that strips SSNs, account numbers, DOB and names unless strictly needed; use zero/short-retention enterprise terms; add the vendor to the inventory; keep fraud/AML flags out of prompts.
**Done when:** a test prompt containing an SSN reaches the provider redacted.

## FD-22
Write append-only audit records for balance changes, admin actions, consent and KYC results (`who, what, when, before, after`); retain per the longest rule (BSA: 5 years).
**Done when:** you can answer "who changed this balance and when" from the log.

## FD-23
Collect DOB with a neutral age screen; enforce the product minimum on the server; route under-13 data through verifiable parental consent; credit cards under 21 need independent income or a 21+ cosigner.
**Done when:** a test signup under the minimum age is rejected server-side.

## FD-24
Replace "by using this site you agree" with an explicit action (unchecked box or "I agree" button); store user, timestamp, IP and terms version; add the E-SIGN consent step before delivering required disclosures electronically.
**Done when:** every account has a stored acceptance record with the terms version.

## FD-25
Generate the top specific reasons for each decline from the model's inputs (reason codes), send adverse-action notices with them, record permissible purpose and consent before pulling reports.
**Done when:** every decline in the last week has stored, specific reasons.

## FD-26
Remove proxy inputs (zip code, school-level default rates, language, device); run disparate-impact testing before each release and yearly; document every input's business justification.
**Done when:** a dated fair-lending test report exists for the current model version.

## FD-31
Send the bank a daily per-customer balance file; write a wind-down runbook (who decides, how funds return, customer comms); test it yearly.
**Done when:** the runbook has an owner and last-tested date.

## FD-32
Write a 2–5 page security program (owner, risk assessment, access, MFA, encryption, vendors, incident response with FTC 30-day / state deadlines); turn on every control it lists.
**Done when:** the program is dated, owned, and its controls match the code.

## FD-34
Scope every query by the session user (`where: { id, userId: session.user.id }`) or enable RLS with owner policies; keep service keys server-only.
**Done when:** a test requesting another user's ID returns 404.

## FD-35
Rotate the exposed key now; move secrets to a secrets manager or the platform's secret store (`wrangler secret put`, Vercel sensitive vars); use restricted keys; add a pre-commit secret scanner.
**Done when:** the secret scanner passes on full git history.

## FD-58
Deliver the privacy notice (yours or the bank's) during onboarding and log it; offer and honor an opt-out before sharing outside GLBA exceptions; keep ad pixels off logged-in pages.
**Done when:** every account has a logged notice delivery.

## FD-59
Show rates as APY with conditions (minimum balance, rate period, fees) right next to the number; pull the rate from the bank's live feed; get bank approval on the copy.
**Done when:** every rate on the page matches the bank's current APY and shows its conditions.

## FD-60
Return explicit field allowlists from every endpoint (`select`, DTOs, serializers); mask sensitive values to last-4 on screen; require step-up auth to reveal a full value on the owner's own record.
**Done when:** no endpoint returns a raw user/account record, and no page renders a full SSN or account number.

## FD-61
Move to the processor's current hosted flow (e.g. Stripe Checkout or Payment Element with PaymentIntents); look up prices server-side by ID; add idempotency keys to charges.
**Done when:** no legacy charge/token calls remain and amounts come from the server.

## FD-62
Read `state-rules.md` for your product type. Register where required (e.g. DFPI CCFPL via NMLS) or geo-block the state; add state flows (California annual auto-renewal reminder).
**Done when:** each applicable registry entry is marked handled with evidence.

## FD-63
Create an `approvals` table (action, amount, initiator_id, approver_id, decided_at); route payouts, refunds, manual adjustments and limit changes through it; in the executor, refuse when `approver_id` is null or equals `initiator_id`; split admin roles so no one holds both.
**Done when:** a single admin can't move money alone, and a test proves self-approval is rejected.

## FD-64
Tag regulated tables with `legal_basis` and `retain_until`; change cascades from users to transactions/KYC to `Restrict`; on a deletion request anonymize profile data and keep regulated rows; schedule a purge job for expired rows; tell the user what was kept and why.
**Done when:** deleting a test user leaves transactions and KYC with a retain-until date and removes or anonymizes everything else.

## FD-65
Add a KYB step for `business_type: company` accounts: collect legal name, EIN, address, each owner at 25%+ and one control person; verify via the processor or a KYB vendor; screen owners (FD-06); store `owners_verified_at`.
**Done when:** a test business account can't move money until owners are verified.

## FD-66
Put per-user limits and velocity checks in the payout service; require step-up auth and a hold before a new payout destination is used; email/SMS the old contact on any change; alert on new-device or new-payee bursts.
**Done when:** a test shows a changed payout account can't receive funds until the hold passes and the old email got a notice.

## FD-67
Build a monthly statement job from the ledger with each transfer's date, amount, type and counterparty, fees, opening/closing balance and the error-resolution address; quarterly when there's no activity; or record that the bank sends them.
**Done when:** a sample statement contains every 1005.9(b) field, or the program agreement names the bank as sender.

## FD-68
Store `{scope, purpose, consented_at, disclosure_version}` per linked account; add a linked-accounts screen with disconnect; on disconnect call the aggregator's revoke endpoint and delete stored transactions/balances.
**Done when:** disconnecting a test account removes its token at the aggregator and its data locally.

## FD-69
1. Query the DMDC MLA database or a credit-bureau MLA flag at origination; store the result and date with the application.
2. Compute MAPR with application, membership and ancillary fees included; block or re-price covered borrowers above 36%.
3. Add an SCRA path: written request → rate drops to 6% on pre-service debt, with a test.
**Done when:** every application stores a covered-borrower result, and a test covered borrower above 36% MAPR is declined or re-priced.

## FD-70
1. Remove or gate any code path that mints or issues a dollar-pegged token; route dollar balances through a permitted issuer or regulated partner.
2. Strip interest, yield or rewards tied to holding a stablecoin balance.
3. Put the launch plan against the GENIUS Act effective dates with counsel.
**Done when:** no code path mints a dollar token and no yield accrues on stablecoin balances, or the permitted-issuer approval is on file and matches the code.

## FD-71
1. Add an outreach ledger per debtor: every call, SMS and email with channel and timestamp; cap contacts per rolling 7 days.
2. Enforce quiet hours (8am–9pm, consumer's local time) in the scheduler, not the template.
3. Wire "stop contacting me" to a hard stop across channels; have counsel read each dunning template.
**Done when:** a test account 30 days past due gets at most the configured contacts, none outside quiet hours, and a cease request stops outreach the same day.

## FD-72
1. Make autopay an unchecked option with a manual-payment alternative in the same flow.
2. Store the consumer's signed autopay authorization; notify before debits of varying amounts; honor revocation server-side.
**Done when:** a loan completes in staging without autopay enrollment, and revoking autopay stops the next scheduled debit.
