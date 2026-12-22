# Search guide

What to look for in the code when no scanner is available. Search without regard to case, and try the project's own naming style. A hit is a lead to read. A missing safeguard counts only after you trace the path it should be on.

## Signals: which areas apply

| Signal | Words that suggest it | Look for these safeguards |
|---|---|---|
| Money movement | payout, withdraw, transfer, send money, P2P, remittance, outgoing payment, wallet address | FD-01, FD-02, FD-04, FD-05, FD-06, FD-07, FD-09, FD-16, FD-17, FD-22, FD-31, FD-63, FD-64, FD-66, FD-67 |
| Stored balances | balance | FD-01, FD-02, FD-16, FD-31 |
| Cards | Stripe, Adyen, Braintree, Square, card number | FD-18, FD-19, FD-61 |
| Bank data | Plaid, MX, Finicity, Teller, routing number, account number | FD-13, FD-20, FD-58, FD-68 |
| Lending or credit | cash advance, BNPL, earned wage, APR, loan, credit score | FD-15, FD-25, FD-26, FD-69, FD-71, FD-72 |
| Investing or crypto | APY, brokerage, portfolio, staking, USDC, stablecoin | FD-28, FD-59, FD-70 |
| Government IDs | SSN, passport, driver's license, tax ID, date of birth | FD-13, FD-20, FD-23, FD-32, FD-58 |
| Health data | patient, diagnosis, prescription, EHR, FHIR, HIPAA | FD-H1 to FD-H10 |
| AI features | OpenAI, Anthropic, Gemini, LangChain, AI SDK | FD-21, FD-26, FD-52, FD-53 |
| Email or SMS | Resend, SendGrid, Postmark, Twilio, Vonage | FD-46, FD-47 |
| Subscriptions | auto-renew, recurring, free trial | FD-14, FD-62 |
| Business customers | EIN, legal entity, company name, KYB | FD-65 |
| EU users | GDPR, PSD2, IBAN, SEPA, EUR, MiCA, European locales | FD-E1 to FD-E8 |
| Accounts and login | Clerk, Auth0, NextAuth, Supabase Auth, Firebase Auth | FD-34, FD-37, FD-38 |

## Leads: code and copy worth reading

| FD | Look for |
|---|---|
| FD-01 | A balance column changed in place, by increment, decrement or direct write |
| FD-03, FD-10 | "Up to $", "instant", "guaranteed", "no fees", "risk free"; "FDIC", "your bank", "neobank" |
| FD-04 | "I didn't make this payment" text that lands in a support inbox, not a dispute case |
| FD-08 | Prohibited states, countries or business types listed only in a document |
| FD-11 | Customer messages mentioning suspicious activity, AML review or reports to authorities |
| FD-14 | Subscription creation, then check whether cancelling online is as easy |
| FD-15 | Cash advance, BNPL, earned wage or APR wording without the cost beside it |
| FD-16 | Money parsed or stored as a float or double, or rounded to two decimals in code |
| FD-17 | Transfers and payouts with no idempotency key, transaction or row lock |
| FD-18 | Webhook handlers that act before checking a signature |
| FD-19 | Card number or CVV fields in a schema, form or API route |
| FD-20 | Plaintext identity or account columns; log lines that include tokens, passwords or request bodies |
| FD-21 | Customer or transaction data in the same file as an AI call, with no redaction |
| FD-22 | Audit, ledger or journal rows that the app updates or deletes |
| FD-24 | "By using this site you agree", with no recorded action |
| FD-25, FD-26 | Credit reports, underwriting or model decisions; ZIP code, school, name or device used as inputs |
| FD-28, FD-59 | "Earn X%", "guaranteed return", "passive income", rates not stated as APY |
| FD-33 | Countdown timers, "only N left", "act now" |
| FD-34 | Records loaded by an ID from the request with no owner check; row-level security off; service-role keys |
| FD-35 | Live payment keys, cloud keys, private keys, or secrets under a public client prefix |
| FD-36 | Role, price, balance or user ID taken from the request body |
| FD-40 | Public storage buckets |
| FD-42, FD-43, FD-44 | Third-party fonts and CDNs; session replay tools; face, voice or fingerprint capture |
| FD-48 | Images with no alternative text |
| FD-53 | Agents set to skip permission prompts or auto-approve |
| FD-60 | Whole user or account records returned from an API; full SSN or account number shown on a page |
| FD-61 | Legacy Stripe Charges, Tokens or Sources; orders fulfilled on the success page; automatic tax with no registration |
| FD-62 | Earned wage access, debt settlement or income-share products |
| FD-63 | Admin balance adjustments, refunds or payouts one person can approve alone |
| FD-64 | Cascading or hard deletes that reach money or KYC records |
| FD-66 | Payout account, email or phone changes with no step-up check or hold |
| FD-70 | Minting or holding stablecoins, or paying yield on them |
| FD-71, FD-72 | Collections messages with no frequency cap or quiet hours; loans that require autopay |
| FD-E1 | 3-D Secure or strong authentication turned off or skipped |
| FD-H2 | Ad or analytics pixels on pages that show health or financial data |

## Safeguards: what good looks like

| FD | Evidence that it exists |
|---|---|
| FD-01, FD-02 | Ledger or journal entries; a scheduled reconciliation job with a queue for mismatches |
| FD-05 | Dispute deadlines and provisional credit in code |
| FD-06, FD-07 | Sanctions screening and identity checks on the onboarding and payout paths |
| FD-09 | A licensed partner, sponsor bank or processor that holds the funds |
| FD-12, FD-13 | A swappable provider layer, an exit plan, and data deletion terms |
| FD-16, FD-17 | Integer minor units or decimals; idempotency keys and atomic writes |
| FD-29, FD-31 | Dormant-balance handling; a per-customer balance export and wind-down plan |
| FD-32, FD-39 | A written security program and incident plan; tested backups |
| FD-34, FD-37, FD-38 | Ownership checks, rate limits and multi-factor login |
| FD-45, FD-58 | Do Not Sell and browser privacy-signal handling; a privacy notice with opt-out |
| FD-65 to FD-68 | Business owners collected; limits and holds; statements; recorded bank-data consent |

A safeguard that exists somewhere isn't proof. Check that it runs on the path that needs it.
