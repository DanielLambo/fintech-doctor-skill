# Security and infrastructure (FD-19–FD-41)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-19 · PCI-DSS (storing card data) — 🟠
**Detect:** Card number, CVV, or expiry in your DB, logs, analytics, or your own form posting to your own server. Raw PAN in request bodies.
**Not a finding if:** Card entry happens in processor-hosted fields (Stripe Elements/Checkout, Adyen Drop-in, Braintree Hosted Fields) and you store only tokens and last4.
**Penalty:** Card brand fines passed through by your acquirer: about $5,000–$100,000 per month of non-compliance, plus forensic audit costs and breach liability. Storing CVV after authorization is never allowed.
**Fix:** Switch to processor-hosted card fields, delete stored PAN/CVV, and purge them from logs and backups.
**Bill:** GOV-like (contractual): $5k–$100k × months.
**Playbook:** Rule 6 · The boring stuff.

### FD-20 · Sensitive data in plaintext or in logs — 🟠
**Detect:** Plaintext columns for SSN, tax ID, passport/driver's-license numbers, bank account and routing numbers, DOB, Plaid access tokens or health fields, with no field-level encryption or tokenization. Also `console.log`, logger, `print`, Sentry breadcrumbs or analytics events containing passwords, tokens, SSNs, card data, account numbers or full request bodies on auth and payment routes.
**Not a finding if:** Sensitive fields are encrypted at the application level or tokenized by a vault (keys held outside the DB), only last-4 is kept where possible, and logs are scrubbed (Sentry `beforeSend`, pino redact paths) with bodies not logged on sensitive routes.
**Penalty:** The Safeguards Rule requires encrypting customer information at rest and in transit (16 CFR 314.4(c)(3)). If unencrypted data on 500+ customers is acquired without authorization, the FTC must be notified within 30 days of discovery (314.4(j)). Most state breach laws exempt encrypted data, so plaintext turns a leak into a notifiable breach. Card data in logs is a PCI violation (FD-19). PHI in logs is FD-H7.
**Fix:** Encrypt or tokenize sensitive fields, keep only last-4, add redaction to the logger and error tracker, and purge existing logs.
**Playbook:** Rule 6 · The boring stuff.

### FD-22 · No audit log or record retention, or a log that can be rewritten — 🟡 (🟠 if money or KYC records can be edited without a trace)
**Detect:** No log of transactions, consent events, KYC results and admin actions; or a log the app itself can rewrite: audit rows in the same database role that serves requests with UPDATE/DELETE allowed, `updateMany`/`delete` calls on audit or ledger tables, logs only in a mutable app table, no hash chain or write-once storage, no retention policy.
**Not a finding if:** Audit events go to append-only storage the app can't modify (insert-only DB grants or triggers that reject UPDATE/DELETE, a hash-chained table, S3 Object Lock / WORM, a managed log service with retention locks), and retention matches the longest rule that applies.
**Penalty:** BSA requires 5-year retention (31 CFR 1010.430). Reg E requires 2 years (1005.13). PCI DSS protects audit logs from modification (Req. 10.3) and keeps at least 12 months. Without trustworthy records you can't defend chargebacks, disputes, audits or a bank exam.
**Fix:** Write append-only audit records for money, consent and admin actions to storage the app role can only insert into; add a hash of the previous row (or object lock) so tampering shows; set retention to the longest applicable rule.
**Bill:** LOSS: lost chargebacks or disputes.
**Playbook:** Rule 6 · The boring stuff.

### FD-32 · No written security program or incident response plan (GLBA Safeguards) — 🟠
**Detect:** A financial product collecting customer financial information with no written information security program, no designated "qualified individual", no risk assessment, no MFA for anyone accessing customer data (16 CFR 314.4(c)(5)), no encryption, no written incident response plan (314.4(h)) and no security contact (`SECURITY.md`, `security.txt`). Look for `SECURITY.md`, `docs/security` or a policy repo.
**Not a finding if:** A written program exists (even a short one), the controls it lists are actually on, and an incident response plan names deadlines and an on-call owner.
**Penalty:** FTC enforcement under GLBA and the FTC Act, typically consent orders with about 20 years of mandated security assessments. Since May 2024, 314.4(j) requires notifying the FTC within 30 days of discovering a breach of unencrypted data affecting 500+ customers. Missed notification deadlines stack: FTC 30 days, state laws often 30–60 days, GDPR 72 hours, HIPAA 60 days. GLBA's pretexting provisions (15 USC 6821–6823) carry criminal penalties.
**Fix:** Write a 2–5 page security program (owner, risk assessment, access controls, MFA, encryption, vendor oversight, incident response with deadlines and on-call), and turn on every control it lists.
**Playbook:** Rule 6 · The boring stuff.

### FD-34 · Broken object-level auth / Supabase RLS off — 🟠
**Detect:** Routes that load a record by an ID from the URL or body (`params.id`, `req.params.accountId`, `searchParams.get('id')`) without scoping the query to the signed-in user (`where: { id, userId: session.user.id }`) or checking ownership after loading. With Supabase, look for tables without `ENABLE ROW LEVEL SECURITY`, policies like `using (true)`, the `service_role` key used in client code or `NEXT_PUBLIC_*`, and `anon` grants on sensitive tables. Firebase: rules with `allow read, write: if true` or only `request.auth != null`. Try the mental test "change 123 to 124 in the URL". Would it return someone else's data?
**Not a finding if:** Every query is scoped by the authenticated principal, or RLS is on with owner policies and only the anon key reaches the browser.
**Penalty:** This is the most common real-world leak in vibe-coded apps. It triggers state breach-notification laws in all 50 states (per-state AG penalties, often up to $500k–$750k per breach, e.g., NY SHIELD up to $250k). For financial apps, the FTC Safeguards Rule requires notifying the FTC within 30 days if 500+ customers are affected (16 CFR 314.4(j)). Under CCPA, consumers can sue for $100–$750 each per incident (Cal. Civ. Code 1798.150).
**Fix:** Scope every query by `session.user.id` (or turn on RLS with `auth.uid() = user_id` policies), and keep `service_role` server-only.
**Bill:** LAWSUIT: $100–$750 × users (CCPA, CA users only. Assume 12% of users are in CA if unknown). GOV: state AG $10k–$250k.

### FD-35 · Hardcoded or exposed secrets — 🟡 (🟠 if they unlock PII or money)
**Detect:** Live keys in source (`sk_live_`, `rk_live_`, `AKIA…`, private keys, `ghp_`, `xox*`, `sk-ant-`, `service_role` JWTs), secrets in `NEXT_PUBLIC_*`/`VITE_*`/`EXPO_PUBLIC_*` (these ship to the browser), `.env` files tracked by git, or secrets in git history. **Never print values.** Redact to the first 4 characters + `…`.
**Not a finding if:** The value is a publishable key (`pk_`) or a documented test key, or the value is a placeholder.
**Penalty:** Scraper bots find keys pushed to public repos within minutes. Exposure means drained Stripe balances, cloud bills, or full DB dumps, and a breach of any PII behind the key (see FD-34 penalties).
**Fix:** Rotate the key now, move it to server-only env vars or a secrets manager, and purge it from git history.
**Bill:** LOSS: whatever the key unlocks (Stripe balance, cloud spend cap).

### FD-36 · Trusting client-side state — 🟡
**Detect:** The server reads `role`, `isAdmin`, `plan`, `price`, `balance`, or `userId` from the request body or from client-set cookies/localStorage instead of from the session or DB. Price or amount is computed on the client and charged as-is. Admin checks happen only in React.
**Not a finding if:** The server re-derives identity, role, plan, and price from trusted sources.
**Penalty:** Users edit the JSON payload to become admin, pay $0, or move money as another user. Losses are uncapped.
**Fix:** Derive identity and privileges from the server session, and look up prices server-side by ID.
**Bill:** LOSS: uncapped.

### FD-37 · Missing rate limiting — 🟡
**Detect:** No rate limiting on login, OTP/SMS send, password reset, signup, transfer, or LLM endpoints.
**Not a finding if:** A middleware or edge limiter (Upstash, Cloudflare, express-rate-limit) covers these routes.
**Penalty:** Credential stuffing and account takeovers. SMS-pumping fraud (toll fraud) bills you per text. LLM-cost abuse. Takeovers of financial accounts also raise Reg E unauthorized-transfer liability (FD-04).
**Fix:** Add per-IP and per-account limits to auth, OTP, money, and AI routes.
**Bill:** LOSS: SMS pumping is commonly $1k–$50k per incident.

### FD-38 · Missing MFA — 🟠 (financial or health apps) / 🟢 (others)
**Detect:** Username and password only for users, and especially for admin dashboards, with no TOTP, passkeys, or SMS second factor on login or on sensitive actions (new payee, large transfer, changing payout bank).
**Not a finding if:** MFA is enforced for staff/admin access and offered or required for users on high-risk actions.
**Penalty:** GLBA Safeguards requires MFA for anyone accessing customer information systems (16 CFR 314.4(c)(5)). Account takeovers create Reg E liability. HIPAA requires reasonable access controls (45 CFR 164.312(d)).
**Fix:** Enforce MFA for all admin/staff access, and require step-up auth for payouts, payee changes, and large transfers.
**Bill:** Folded into FD-32/FD-04.

### FD-39 · No backups / failover — 🟢
**Detect:** No point-in-time recovery, a single region, no restore test, no runbook.
**Penalty:** SLA penalties, churn, and lost transaction records. Financial record retention is required (BSA: 5 years, 31 CFR 1010.430).
**Fix:** Turn on PITR, test one restore, and write a one-page runbook.
**Bill:** None direct.

### FD-40 · Insecure defaults — 🟢/🟡
**Detect:** CORS `*` on authenticated APIs, cookies without `HttpOnly`/`Secure`/`SameSite`, no CSRF protection on cookie-auth POSTs, missing security headers, debug mode in prod, open admin routes, public storage buckets.
**Fix:** Lock CORS to your origins, set secure cookie flags, close public buckets, and turn off debug.
**Bill:** None direct, unless it enables FD-34 or FD-36.

### FD-41 · SEC cyber disclosure / Reg S-P — 🟠 (only if it applies)
**Detect:** Only for public companies (Form 8-K Item 1.05: material cyber incidents within 4 business days) or SEC registrants such as broker-dealers and RIAs (Reg S-P as amended 2024: written incident response program and customer notice within 30 days, compliance from Dec 2025 for large entities and Jun 2026 for smaller ones). Most startups: not applicable, so skip.
**Penalty:** SEC enforcement. Penalties in disclosure cases have ranged from about $1M to $35M (e.g., Altaba $35M).
**Fix:** If you're a registrant, write the incident response program and the 30-day notice workflow.
**Bill:** GOV: $1M–$35M range only if a registrant.

### FD-60 · Personal data over-exposed in a page or API response — 🟠
**Detect:** API routes that return a whole user, account or customer object (`res.json(user)`, `Response.json(account)`, `return jsonify(customer)`) instead of a selected set of fields, and pages that render full sensitive values (`{user.ssn}`, `{account.accountNumber}`, `{profile.dateOfBirth}`) instead of masked ones. Report the page or endpoint (the scanner maps files to routes), not just the file. Absence-type: trace the query (`findUnique` with no `select`) to the response.
**Not a finding if:** Responses go through an explicit field allowlist (`select`, a DTO or serializer), sensitive values are masked to last-4 on screen, and full values are only shown after step-up auth on the owner's own record.
**Penalty:** Over-exposure is how most account-data leaks start (OWASP API Security: excessive data exposure). For financial apps it is a Safeguards Rule access-control failure (16 CFR 314.4(c)(1)), and any unauthorized acquisition can trigger state breach notices and the FTC 30-day notice for 500+ customers (314.4(j)). Showing other users' data is FD-34.
**Fix:** Return an explicit allowlist of fields from every endpoint, mask sensitive values to last-4 in the UI, and require step-up auth to reveal a full value.
**Playbook:** Rule 6 · The boring stuff.
