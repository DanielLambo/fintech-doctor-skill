# Privacy and communications (FD-23–FD-49)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-23 · No age check (COPPA, CARD Act, minors) — 🟠
**Detect:** Signup collects no date of birth, or allows ages that the product can't legally serve: under 13 with no parental-consent flow; credit cards or credit lines offered under 21 with no independent-income or cosigner check; accounts for minors outside a sponsor bank's custodial or teen program.
**Not a finding if:** Signup enforces the minimum age for the product on the server (most fintech requires 18+ for KYC anyway) and any minors' path runs through a documented parental-consent or custodial program.
**Penalty:** COPPA (15 USC 6501; 16 CFR 312), enforced by the FTC, requires verifiable parental consent before collecting personal information from children under 13; civil penalties are per violation (verify the current inflation-adjusted amount). The CARD Act bars opening a credit card account for a consumer under 21 without proof of independent ability to pay or a cosigner who is at least 21 (15 USC 1637(c)(8); 12 CFR 1026.51(b)). Contracts with minors are generally voidable.
**Fix:** Collect DOB with a neutral age screen, enforce product minimums server-side, and route any minors' feature through parental consent or a custodial program.
**Playbook:** Rule 6 · The boring stuff.

### FD-42 · GDPR — third-party CDN / font leaks — 🟠 (only with EU/UK users)
**Detect:** `fonts.googleapis.com`, `fonts.gstatic.com`, `cdnjs`, `unpkg`, `jsdelivr`, Typekit, or embedded third-party widgets loaded before consent. Analytics loaded without consent. No privacy policy or lawful-basis notice.
**Not a finding if:** There are no EU/UK users, fonts are self-hosted (`next/font/google` downloads at build and self-hosts, so it's fine), or loading waits for consent.
**Penalty:** GDPR Art. 83 — up to €20M or 4% of global annual revenue. In 2022 a Munich court (LG München I, 3 O 17493/20) awarded €100 per visitor for Google Fonts IP leakage, which set off waves of demand letters.
**Fix:** Self-host fonts and assets, and gate analytics and third-party embeds behind a consent banner.
**Bill:** LAWSUIT: €100 × EU visitors (assume 5% of users if unknown). GOV: rarely maxed for small apps.

### FD-43 · CIPA — session replay without consent — 🟠
**Detect:** Hotjar, FullStory, LogRocket, Microsoft Clarity, PostHog/Sentry session replay, Mouseflow, or rrweb running for all visitors without opt-in consent. Chat widgets that record. "Keystroke" capture on forms.
**Not a finding if:** Replay loads only after explicit consent, or replay is off, or inputs are fully masked *and* there are no California users (still risky).
**Penalty:** California Invasion of Privacy Act, Cal. Penal Code 631/637.2 — $5,000 per violation (plaintiffs argue per session) in private suits. This is a very active class-action area.
**Fix:** Load session replay only after explicit opt-in, mask all inputs, and disclose it in the privacy policy.
**Bill:** LAWSUIT: $5,000 × CA sessions (assume CA = 12% of users, 1 session each).

### FD-44 · BIPA — biometrics without written release — 🟠
**Detect:** Face/fingerprint templates processed server-side, selfie liveness/face match done in-house, voiceprints. Note: device-native Face ID/Touch ID through `LocalAuthentication` or `BiometricPrompt` never gives you the biometric. That's generally not BIPA, so check whether the template leaves the device.
**Not a finding if:** Only on-device OS biometrics are used, or a KYC vendor collects the biometric under its own BIPA consent and retention schedule and you never receive it.
**Penalty:** Illinois BIPA (740 ILCS 14/20) — $1,000 per negligent violation, $5,000 per intentional or reckless one. After the 2024 amendment, that's one violation per person per collection method, not per scan. Texas (CUBI) and Washington have their own laws, enforced by the AG.
**Fix:** Get a written release before collecting, publish a retention and destruction schedule, and prefer on-device biometrics.
**Bill:** LAWSUIT: $1,000–$5,000 × IL users (assume 4% of users).

### FD-45 · CCPA/CPRA (no opt-out) — 🟠
**Detect:** Ad pixels or data sharing (Meta Pixel, TikTok, Google Ads, data brokers) with no "Do Not Sell or Share My Personal Information" link, no Global Privacy Control handling, and no privacy policy listing categories. Applies if the business has more than $25M revenue (2025: about $26.6M), handles data on 100k+ consumers, or makes 50%+ of revenue from selling or sharing data.
**Not a finding if:** Below the thresholds (say so and drop it to a checklist item), or opt-out and GPC are honored. Note: GLBA-covered *financial* data is exempt, but marketing and web data are not.
**Penalty:** Cal. Civ. Code 1798.155/1798.199.90 — $2,500 per violation, $7,500 if intentional or involving minors (about $2,663/$7,988 after the 2025 adjustment). Sephora paid $1.2M over GPC alone.
**Fix:** Add the "Do Not Sell or Share" link, honor the `Sec-GPC` header, and list data categories and recipients in the policy.
**Bill:** GOV: $2,500 × CA users affected (cap the estimate at realistic settlement scale).

### FD-46 · TCPA — automated SMS without consent — 🟠
**Detect:** Marketing or promotional texts sent through Twilio etc. without stored prior express written consent (checkbox + disclosure + timestamp). No STOP handling. Texts sent to numbers imported from elsewhere.
**Not a finding if:** Only transactional or OTP texts are sent (informational texts need lighter consent), or written consent is stored and STOP is honored.
**Penalty:** TCPA (47 USC 227(b)(3)) — $500 per text, trebled to $1,500 if willful or knowing, with no cap. This is a class-action magnet.
**Fix:** Capture and store express written consent with a timestamp and the disclosure text, honor STOP/HELP, and keep marketing texts separate from OTP.
**Bill:** LAWSUIT: $500–$1,500 × marketing texts sent (assume 4 per user per month).

### FD-47 · CAN-SPAM — no unsubscribe — 🟠
**Detect:** Marketing emails without a working unsubscribe link, no `List-Unsubscribe` header, no physical postal address, misleading subject or from lines. Note: Gmail and Yahoo have required one-click unsubscribe for bulk senders since 2024.
**Not a finding if:** Emails are purely transactional (receipts, OTP, statements).
**Penalty:** CAN-SPAM (15 USC 7706) — up to about $53,088 per email.
**Fix:** Add a one-click unsubscribe (link + `List-Unsubscribe-Post`) and a postal address, and process opt-outs within 10 business days.
**Bill:** GOV: low $53k × 1, high $53k × emails sent (cap the estimate at $1M for small apps; FTC settlements are far below the theoretical max).

### FD-48 · ADA / accessibility — 🟠
**Detect:** Images without `alt`, clickable `<div>`s without role or keyboard support, inputs without labels, low contrast, focus outlines removed, modals that trap focus, CAPTCHAs without alternatives.
**Not a finding if:** It's a minor issue. Report only systemic patterns as findings.
**Penalty:** ADA Title III suits (thousands per year, mostly settled for about $5,000–$20,000+ plus plaintiff's attorney fees). California's Unruh Act adds $4,000 per visit. The DOJ's 2024 Title II rule sets WCAG 2.1 AA for public entities.
**Fix:** Run axe or Lighthouse, then add alt text, labels, keyboard handlers, and visible focus. Target WCAG 2.1 AA.
**Bill:** LAWSUIT: $5k–$25k per suit (assume 1).

### FD-49 · Cross-border bleed — 🟠
**Detect:** Global signup with no geo restrictions while the app offers regulated features (payments, lending, investing, crypto) licensed for only one country. No localization of required disclosures. Data stored outside the region with no transfer mechanism (GDPR Ch. V).
**Not a finding if:** Signup is restricted to supported jurisdictions.
**Penalty:** Foreign regulators' cease-and-desist orders and local licensing violations. GDPR transfer fines (Meta: €1.2B).
**Fix:** Geo-restrict regulated features to licensed jurisdictions, and localize disclosures and data residency where you expand.
**Bill:** GOV: unquantified. Note it.

### FD-58 · No GLBA privacy notice or sharing opt-out (Reg P) — 🟠
**Detect:** A consumer financial product (accounts, cards, loans, money movement, bank-data aggregation) with no privacy notice delivered at account opening, no record that it was delivered, and data shared with non-affiliated third parties (ad pixels on logged-in pages, data brokers, marketing partners) without an opt-out. Look for a privacy page, a notice step in onboarding, and a stored acknowledgment.
**Not a finding if:** The bank partner's notice covers the product and is delivered in onboarding, or your own notice is delivered and logged, and any sharing outside the GLBA exceptions offers an opt-out that is honored.
**Penalty:** GLBA privacy provisions (15 USC 6801–6809) and Regulation P (12 CFR 1016): an initial privacy notice when the customer relationship starts, annual notices unless an exception applies, and an opt-out before sharing nonpublic personal information with non-affiliated third parties outside the exceptions. Enforced by the CFPB and FTC; state laws (e.g. CCPA for non-GLBA data) stack on top.
**Fix:** Deliver the privacy notice during onboarding and log it, stop or gate third-party sharing behind an honored opt-out, and keep ad pixels off logged-in financial pages.
**Playbook:** Rule 6 · The boring stuff.

### FD-64 · Account deletion destroys records the law says to keep (or keeps everything forever) — 🟠
**Detect:** "Delete my account" or data-request handlers that hard-delete transactions, KYC files or audit logs (`DELETE FROM transactions`, `onDelete: Cascade` from users to transactions/kyc, `deleteMany` on ledger tables); or the opposite, no deletion path and no retention end date for anything.
**Not a finding if:** Regulated records (transactions, KYC/CIP, SAR-related, disputes) are kept for the required period with a legal-basis label and an expiry date, everything else is deleted or anonymized on request, and the user is told what was kept and why.
**Penalty:** US: BSA record-keeping generally five years (31 CFR 1010.430; CIP records five years after the account closes, 31 CFR 1020.220); Reg E error records two years (12 CFR 1005.13). CCPA deletion has an exception for legal obligations (Cal. Civ. Code 1798.105(d)). EU: GDPR Art. 17(3)(b) lets you keep data a legal obligation requires; EU AML law requires five years. Deleting too much breaks AML law; keeping too much breaks privacy law.
**Fix:** Split regulated from non-regulated data, put a `retain_until` and `legal_basis` on regulated rows, anonymize the rest on request, and run a scheduled purge when `retain_until` passes.

### FD-68 · Bank-data access with no consent record or way to revoke it — 🟡
**Detect:** Plaid/MX/Finicity/Teller tokens stored with no record of what the user agreed to (scope, purpose, date, disclosure version), no screen to see and disconnect linked accounts, access tokens never removed (`/item/remove` or equivalent) after disconnect or account closure, and bank data reused for marketing or model training beyond what the user asked for.
**Not a finding if:** Each connection stores scope, purpose and consent time; users can disconnect in-app; disconnect calls the aggregator's revoke endpoint and deletes stored data; use is limited to the requested product.
**Penalty:** GLBA privacy and Reg P limits on reuse and sharing (FD-58); aggregator contract terms (e.g. Plaid's developer policy) require honoring disconnects; UDAAP if the disclosure says less than you do. The CFPB's Section 1033 rule would add consent, purpose-limit and revocation duties, but its compliance dates were stayed by a federal court on 29 October 2025 and the CFPB is rewriting it: treat it as "plan for", not a current violation.
**Fix:** Store a consent record per connection, add a "linked accounts" screen with disconnect, call the revoke endpoint and purge data on disconnect, and keep use to the stated purpose.
