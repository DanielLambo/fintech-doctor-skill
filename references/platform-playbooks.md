# Platform playbooks

One section per platform, keyed by the `## key` heading. Don't read this whole file: `scripts/fd.py --platform <keys>` prints only the sections the scanner detected. Each row is what "done right" looks like and the FD check it backs up. Summarized in our own words from public vendor docs and the open-source skills credited in `NOTICE.md`; vendor APIs change, so defer to a vendor's own skill for build-out details.

## stripe
| Check | Done right | FD |
|---|---|---|
| Card entry | Only Stripe-hosted surfaces (Checkout, Payment Element); the server never sees a PAN | FD-19 |
| Keys | No live keys in code, client or mobile; restricted keys (`rk_`) per service in a secrets manager | FD-35 |
| Webhooks | Signature verified on the raw body; events deduped by ID; fulfillment in the handler, not the success page | FD-18, FD-17 |
| Idempotency | Every money-moving request sends an idempotency key; retries reuse it | FD-17 |
| Subscriptions | Terms before payment, explicit consent, self-serve cancel (Customer Portal or `cancel_at_period_end`) | FD-14 |
| Connect funds | Stripe holding connected-account funds usually means you aren't the transmitter; Express/Custom put fraud and dispute liability on you; prefer Stripe-hosted onboarding | FD-09, FD-20 |
| Disputes | Chargeback/dispute webhooks feed your dispute cases | FD-04 |
| APIs | Checkout Sessions or PaymentIntents; never Charges, Tokens or Sources for new code | FD-61 |
| Tax | `automatic_tax` only with an active registration in that state (otherwise $0 is collected, no error); no mixing with manual `tax_rates` | FD-61 |
| Connect losses | Know who eats negative balances: `controller.losses.payments: 'application'` means the platform does; budget a reserve for it | FD-12, FD-31 |
| CSP | Pages loading Stripe.js send a CSP allowing Stripe domains only | FD-40 |

## cloudflare
| Check | Done right | FD |
|---|---|---|
| Secrets | `wrangler secret put`, never `[vars]` in a committed `wrangler.toml` | FD-35 |
| Abuse | Rate limiting on login, OTP, signup, transfer and AI routes; Turnstile on signup | FD-37, FD-07 |
| Data | D1/R2/KV holding PII is inventoried with retention rules | FD-13 |
| Logs | Workers logs and Logpush don't capture auth/payment request bodies | FD-20 |
| Headers | Security headers and CSP set at the edge | FD-40 |

## supabase
| Check | Done right | FD |
|---|---|---|
| RLS | Enabled on every user-data table with owner policies; no `using (true)` | FD-34 |
| Keys | `service_role` server-only, never `NEXT_PUBLIC_*`/`VITE_*` | FD-34, FD-35 |
| Money | `bigint` cents or `numeric`; balance changes inside one RPC transaction | FD-16, FD-17 |
| Sensitive columns | Vault/pgsodium or app-level encryption | FD-20 |
| Storage | Buckets with IDs or statements are private with signed URLs | FD-40 |

## plaid
| Check | Done right | FD |
|---|---|---|
| Tokens | `public_token` exchanged server-side; `access_token` never sent to the client and encrypted at rest | FD-20, FD-36 |
| Webhooks | `Plaid-Verification` JWT verified before acting | FD-18 |
| Data use | Privacy notice covers bank-data use; items removed (`/item/remove`) when the user leaves | FD-58, FD-13 |
| Credit decisions | Bank data used for eligibility or pricing triggers FCRA/ECOA duties and adverse-action reasons | FD-25 |
| Data-access rules | If you rely on the CFPB's Section 1033 open-banking rule, verify its current status first; it was under reconsideration in 2025 | FD-58 |

## vercel-nextjs
| Check | Done right | FD |
|---|---|---|
| Env vars | Secrets never in `NEXT_PUBLIC_*`; marked sensitive in Vercel | FD-35 |
| Auth | Every route handler and server action checks the session and scopes queries; middleware alone isn't enough | FD-34, FD-36 |
| Logs | No `console.log` of bodies or PII (runtime logs keep them) | FD-20 |
| Previews | Preview deployments protected, never wired to the production DB or live keys | FD-35, FD-40 |
| Third-party scripts | Analytics and replay load after consent | FD-43 |

## firebase
| Check | Done right | FD |
|---|---|---|
| Rules | No `allow read, write: if true`; owner checks, not just `request.auth != null` | FD-34 |
| Admin SDK | Server-only credentials | FD-35 |
| Abuse | App Check on callable functions; rate limits on sensitive callables | FD-37 |
| Money | Integer cents; balance updates in transactions | FD-16, FD-17 |

## auth
Clerk, Auth0, NextAuth/Auth.js, Supabase Auth, Firebase Auth.
| Check | Done right | FD |
|---|---|---|
| MFA | Required for staff/admin; step-up for payouts, payee changes and large transfers | FD-38 |
| Identity | Server derives the user from the session, never from the request body | FD-36 |
| Webhooks | Auth-provider webhooks (e.g. Svix signatures) verified | FD-18 |
| Deletion | Account deletion follows the retention policy (BSA records kept 5 years) | FD-13, FD-22 |

## aws
| Check | Done right | FD |
|---|---|---|
| S3 | Block Public Access on; no `public-read` ACLs on buckets with customer data; SSE-KMS | FD-40, FD-20 |
| Secrets | Secrets Manager or SecureString parameters; no access keys in code | FD-35 |
| Audit | CloudTrail on and retained | FD-22 |
| Databases | Encryption at rest and point-in-time recovery | FD-20, FD-39 |

## baas
Unit, Column, Treasury Prime, Synctera, Increase, Lithic, Marqeta, Stripe Treasury, any sponsor bank.
| Check | Done right | FD |
|---|---|---|
| Custody | Funds held in the bank's name (FBO); bank is holder of record | FD-09 |
| Reconciliation | Your ledger reconciled daily against the bank or BaaS report | FD-01, FD-02 |
| Split of duties | Written down: who runs KYC/OFAC, monitoring and Reg E disputes; handoffs recorded | FD-04, FD-06, FD-07 |
| Marketing | Copy approved by the bank; disclosure names the bank (FDIC Part 328) | FD-10, FD-03, FD-59 |
| Exit | Your own ledger copy, a second-bank plan, and a per-customer balance file the bank receives | FD-12, FD-31 |
| Restrictions | Program limits enforced in code | FD-08 |

## kyc
Persona, Alloy, Socure, Onfido, Jumio, Sardine, Middesk, ComplyAdvantage, Chainalysis/TRM.
| Check | Done right | FD |
|---|---|---|
| Screening | At onboarding and on every transfer/payout, rerun when lists update | FD-06 |
| Records | Result, vendor case ID and timestamp stored and kept 5 years | FD-22 |
| Biometrics | Vendor collects selfies/ID under its own consent and retention; you don't store templates | FD-44 |
| Contract | DPA, retention and deletion terms | FD-13, FD-21 |
| Declines | KYC failures used to deny credit need adverse-action handling | FD-25 |

## messaging
Twilio, Vonage, SendGrid, Resend, Postmark, Mailgun.
| Check | Done right | FD |
|---|---|---|
| SMS | Marketing texts only with stored written consent; STOP honored | FD-46 |
| Email | One-click unsubscribe and a postal address on marketing email | FD-47 |
| Content | No SSNs or full account numbers in messages; OTP sends rate-limited | FD-20, FD-37 |
| Tipping-off | Templates never mention monitoring, flags or reports | FD-11 |
| Webhooks | `X-Twilio-Signature` (or the provider's signature) verified | FD-18 |

## llm
OpenAI, Anthropic, Google Gemini, Vercel AI SDK, LangChain.
| Check | Done right | FD |
|---|---|---|
| Data | Personal data redacted before calls; zero/short retention terms; provider in the vendor inventory | FD-21 |
| Tools | Scoped to the signed-in user, read-only by default; money actions need confirmation | FD-52 |
| AML | Fraud/AML flags never in prompt context | FD-11 |
| Decisions | Model output never the sole basis for credit decisions without explainable reasons | FD-25, FD-26 |
| Promises | Support bots answer fee and dispute questions from approved copy | FD-03 |

## observability
Sentry, PostHog, Segment, Mixpanel, Amplitude, Datadog, LogRocket, FullStory.
| Check | Done right | FD |
|---|---|---|
| Error tracking | Sentry `sendDefaultPii` off; `beforeSend` scrubs bodies | FD-20 |
| Replay | Off, or opt-in with inputs masked | FD-43 |
| Events | Internal IDs only; no SSNs, account numbers or balances in properties | FD-20, FD-45 |
| Ad pixels | Not on logged-in financial pages; sharing for ads honors opt-outs | FD-45, FD-58 |

## orm
Prisma, Drizzle, TypeORM, Sequelize, SQLAlchemy, raw SQL.
| Check | Done right | FD |
|---|---|---|
| Money | `BigInt` cents or `Decimal`; never `Float` | FD-16 |
| Transactions | Balance changes in one transaction with locks or serializable isolation; unique idempotency key | FD-17 |
| Ledger | Append-only entries; no update/delete paths | FD-01 |
| Scoping | Every query filtered by the session user | FD-34 |
| PII | Field-level encryption on sensitive columns | FD-20 |

## handoffs
Hand off only with the user's OK. Never copy these skills' content.
- **Stripe** `stripe/ai` (stripe-best-practices): integration build-outs.
- **Supabase** `supabase/agent-skills`: Postgres and Supabase specifics.
- **Vercel** `vercel-labs/agent-skills`: Next.js and deployment patterns.
- **Cloudflare** `cloudflare/skills`: Workers and edge configuration.
- **Trail of Bits** `trailofbits/skills`: deep static analysis (CodeQL, Semgrep). CC BY-SA, so it's handoff only.
- Sentry, PostHog and Auth0 also publish official skills for their own products.
