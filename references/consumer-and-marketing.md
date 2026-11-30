# Marketing claims, disputes, fees and consumer protection (FD-03–FD-28, FD-59, FD-62, FD-71, FD-72)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-03 · Marketing claims you can't back up — 🟠
**Detect:** User-facing copy (landing pages, app-store text, onboarding, push/email templates, ads in the repo, meta tags) making objective claims: "up to $X", "instant", "free", "no fees", "guaranteed", "approved in minutes", "pre-approved", "can't lose", "risk-free", "earn X%". For each, look for the data that proves it: a query, metric, config or doc showing what share of users actually get the advertised amount, speed or price.
**Not a finding if:** The claim is true for the typical customer, any limits sit right next to it in the same size type, and there is a record of the data behind it. Pure opinion ("the easiest app you'll use") is not an objective claim.
**Penalty:** FTC Act §5 (15 USC 45) bans deceptive claims judged from the view of a reasonable consumer, and the FTC's Advertising Substantiation policy requires a reasonable basis *before* a claim runs. For consumer-finance products the CFPB enforces the same idea as UDAAP (12 USC 5531, 5536). Historical leads: FTC v. Brigit ($18M, 2023: "up to $250" that few users got; "free" instant transfers that cost a fee); FTC v. Cleo AI ($17M, 2025); FTC v. Uber ($20M, 2017: earnings claims); California DFPI v. Yotta ($1M, 2026). Verify current figures before quoting.
**Fix:** Keep a claims register: every objective claim in the copy, the query that proves it, and the date checked. Rewrite any claim most users can't get.
**Playbook:** Rule 2 · Marketing.

### FD-10 · "FDIC insured" or "bank" misrepresentation — 🔴
**Detect:** Landing page, app store copy, onboarding, emails, and meta tags that say "FDIC insured", "your money is insured", "bank", "banking", "neobank", or "your new bank" when there is no charter. Also check for missing names: the FDIC's 2024 sign and advertising rule (12 CFR 328) requires naming the insured bank and saying deposits are insured only if the bank fails.
**Not a finding if:** The copy is accurate partner language: "Banking services provided by <Bank>, Member FDIC. <App> is a financial technology company, not a bank. FDIC insurance covers the failure of <Bank> only." Saying "not FDIC insured" is fine.
**Penalty:** 18 USC 709 — misusing the FDIC name or implying insurance is a federal crime (fine and up to 1 year). FDIC civil money penalties and cease-and-desist orders under 12 USC 1828(a)(4) and Part 328 Subpart B. Most states' banking codes make it unlawful to call yourself a "bank" without a charter.
**Fix:** Remove "bank" and "FDIC insured" claims, or replace them with the exact partner disclosure that names the bank and says the company isn't one.
**Bill:** GOV: low $10k, high $1M+ (FDIC CMPs scale with willfulness and duration). Criminal: yes.
**Playbook:** Rule 2 · Marketing.

### FD-15 · Fees and credit costs not disclosed up front (TILA, EWA, "free") — 🟠
**Detect:** Cash advance, BNPL, earned-wage access, "instant" transfers with an expedite fee, "tips", credit lines or installment plans. Check whether every fee is shown before the user commits, whether "free" or "no fees" copy coexists with paid options, whether tips are pre-selected, whether APR is disclosed, and whether state rate caps (often 36%) are applied.
**Not a finding if:** A licensed lender partner originates the credit and issues the disclosures, the app's copy matches them, tips default to $0, and every fee appears next to the action that triggers it.
**Penalty:** TILA/Reg Z (15 USC 1640): individual damages of twice the finance charge (min $200 / max $2,000 for most closed-end credit), class actions up to the lesser of $1M or 1% of net worth. Expedite fees and tips can count as finance charges. Loans above state usury caps can be void. EWA is unsettled federally, and several states and the NY AG treat fee/tip EWA as lending. "Free" claims with hidden fees are also FD-03. Historical lead: FTC v. Brigit (2023).
**Fix:** Show every fee and the APR before confirmation, default tips to $0, route credit through a licensed lender, and cap rates by state.
**Playbook:** Rule 2 · Marketing.

### FD-33 · UDAAP / dark patterns — 🟠
**Detect:** Fake scarcity or countdown timers, hidden or drip-priced fees, "tips" defaulted on, pre-checked add-ons, misleading APY/fee comparisons, confirmshaming, hard-to-find fee disclosures.
**Not a finding if:** Timers are real deadlines and fees are disclosed upfront next to the action.
**Penalty:** Dodd-Frank 12 USC 5531/5536 enforced under 5565. Civil penalties of about $7k/day, about $36k/day if reckless, and about $1.4M/day if knowing (inflation-adjusted), plus restitution. State UDAP laws stack on top.
**Fix:** Remove fake urgency, default tips to $0, and show every fee before the user confirms.
**Bill:** GOV: low tier-1 × 30 days, high tier-2 × days live.
**Playbook:** Rule 2 · Marketing.

### FD-04 · Disputes don't reach a case from every channel — 🟠
**Detect:** For consumer accounts or cards: list every way a customer can say "I didn't make this payment" (in-app button, chat, email, support ticket, phone notes, AI support bot) and check that each one creates the same dispute record. Look for support/chat handlers that close tickets containing "unauthorized", "dispute", "didn't make", "fraud", "refund" without creating a dispute. If a partner bank or processor investigates, check that the handoff is recorded and acknowledged (a stored partner case ID).
**Not a finding if:** Every channel funnels into one dispute/case object, and partner handoffs store an acknowledgment.
**Penalty:** Regulation E (12 CFR 1005.11) treats an oral or written notice of error as valid notice, so a complaint in chat can start the legal clock even if the code never notices. For credit cards, Regulation Z billing-error rules apply (12 CFR 1026.13). Historical lead: CFPB v. Apple and Goldman Sachs (Oct 2024, $89M+ combined) — the CFPB found tens of thousands of disputes were never sent from Apple to Goldman.
**Fix:** Route every channel into one `disputes` table with a partner handoff record, and auto-flag support messages that read like a dispute.
**Playbook:** Rule 5 · Never trap a customer.

### FD-05 · No dispute deadlines, provisional credit or results — 🟠
**Detect:** The dispute record has no timestamps for notice received, no deadline computed from it, no provisional-credit step, no written-result step, and no report of disputes past due.
**Not a finding if:** The account is business-only, or a sponsor bank or processor runs disputes end to end and the app only routes customers there (record which one).
**Penalty:** Reg E (12 CFR 1005.11(c)): investigate within 10 business days, or up to 45 calendar days if you provisionally credit the customer within 10 business days (longer windows apply to new accounts, point-of-sale and foreign transactions); report results within 3 business days of finishing; correct errors within 1 business day. Reg Z (12 CFR 1026.13): acknowledge a billing-error notice within 30 days and resolve it within two complete billing cycles, never more than 90 days. Private suits under EFTA 15 USC 1693m (actual damages plus $100–$1,000 individually; class actions up to the lesser of $500,000 or 1% of net worth), treble damages for bad-faith withholding of provisional credit (1693f(e)), plus CFPB civil penalties. Verify current amounts.
**Fix:** Store notice time, compute the deadline per rule, automate provisional credit, send written results, and review a daily count of disputes created vs. sent to the partner vs. resolved vs. past due.
**Playbook:** Rule 5 · Never trap a customer.

### FD-14 · ROSCA — negative option / hard-to-cancel subscriptions — 🟠
**Detect:** Paid subscriptions or trials that auto-renew with no clear terms before billing, no express consent to the recurring charge, or cancellation that needs a call or email or is harder than signup.
**Not a finding if:** Terms are shown next to the pay button, consent is explicit, and online cancellation (a billing portal) is as easy as signup.
**Penalty:** ROSCA (15 USC 8403), enforced as an FTC rule violation — up to about $53,088 per violation, plus refunds (the FTC's Amazon Prime case settled for $2.5B in 2025). State auto-renewal laws (CA ARL) add more. Note: the FTC's 2024 "click-to-cancel" rule was vacated by the 8th Circuit in 2025, but ROSCA itself still applies. California's Automatic Renewal Law (amended by AB 2863, effective July 1, 2025) adds express consent, same-medium cancellation and an annual reminder for California consumers (FD-62).
**Fix:** Show renewal terms and price before payment, get an explicit checkbox, and add a one-click online cancel.
**Bill:** GOV: $53k × an assumed 1–10 violations. LOSS: refunds.
**Playbook:** Rule 5 · Never trap a customer.

### FD-24 · E-SIGN Act consent / contract validity — 🟠 (financial apps) / 🟢 (others)
**Detect:** For financial apps that deliver legally required disclosures (Reg E, TILA, privacy notices) electronically: check for E-SIGN consumer consent (15 USC 7001(c): a disclosure plus an affirmative consent that shows the user can access electronic records). For all apps, check whether terms acceptance is a plain checkbox with no stored record (user, timestamp, IP, terms version).
**Not a finding if:** The consent and acceptance events are logged immutably with the version.
**Penalty:** Disclosures not validly delivered count as not delivered, so every downstream Reg E/TILA disclosure violation follows. Clickwrap without proof is unenforceable, so arbitration clauses and class waivers fail (which inflates every LAWSUIT number above).
**Fix:** Add an E-SIGN consent step before delivering disclosures electronically, and log every acceptance with user, timestamp, IP, and document version.
**Bill:** Multiplier on FD-04/FD-27/FD-15. No standalone figure.
**Playbook:** Rule 6 · The boring stuff.

### FD-28 · Unregistered securities / investment advice — 🟠
**Detect:** "Earn X% APY", "guaranteed yield", interest on crypto, staking-as-a-service, pooled returns, robo-portfolio picks, "we recommend buying".
**Not a finding if:** Deposits sit at a bank partner paying disclosed interest under its own program, or a registered broker-dealer/RIA (e.g., DriveWealth or Alpaca as broker) carries the accounts and the app does no personalized recommending, with the disclosures in place.
**Penalty:** Securities Act §5 and Exchange Act enforcement. BlockFi paid $100M combined to the SEC and states for an unregistered crypto lending product. Giving personalized advice without registering as an adviser (Investment Advisers Act / state law) is a separate violation, with disgorgement and penalties.
**Fix:** Remove yield and return promises, and route investing through a registered broker/adviser with their disclosures, with no personalized picks.
**Bill:** GOV: low $100k, high scales with AUM (BlockFi: $100M).

### FD-59 · Interest or yield advertised without the required APY terms (Reg DD) — 🟠
**Detect:** Copy advertising a rate on a deposit or savings product ("earn 4.5%", "high-yield", "APY") without stating it as an APY, without the conditions that change it (minimum balance, how long the rate lasts, fees that could reduce earnings), or with a rate that doesn't match the bank partner's current rate.
**Not a finding if:** The rate is shown as an APY with its conditions right next to it, pulled from the bank partner's current rate, and the copy was approved by the bank. Investment yields are FD-28, not this check.
**Penalty:** Truth in Savings / Regulation DD advertising rules (12 CFR 1030.8) apply to the bank's deposit accounts, and sponsor banks require fintech marketing of those accounts to follow them. Misleading rate claims are also UDAAP (12 USC 5531, 5536) and FTC Act §5. FDIC Part 328 governs any insurance claim made next to the rate (FD-10).
**Fix:** State the rate as an APY with its conditions, pull it from the bank's live rate, and get the bank's approval on the copy.
**Playbook:** Rule 2 · Marketing.

### FD-62 · State-specific rules not handled for this product — 🟠
**Detect:** The product type triggers state rules beyond federal law, and nothing in the code, config or docs handles them: earned-wage access / income-based advances, debt settlement, student debt relief, education financing or income-share agreements offered to California residents; auto-renewing subscriptions sold to California consumers; regulated features offered in states the company hasn't cleared. Run `scripts/fd.py --states` for the dated registry.
**Not a finding if:** The registry's rules for this product are handled (registration on file, state-specific flows such as California's annual auto-renewal reminder) or the product geo-blocks the state.
**Penalty:** Depends on the state and rule; see the registry. Each entry carries an as-of date. Verify the current status before citing it, because state rules change faster than federal ones.
**Fix:** Check the registry entries for your product type, register or geo-block where required, and add state-specific flows (for example California's annual subscription reminder).
**Playbook:** Rule 6 · The boring stuff.

### FD-71 · In-house collections with no conduct limits (UDAAP / Reg F) — 🟠
**Detect:** Dunning and collections code: overdue jobs that call, text or email, past-due escalation sequences, charge-off handling, collection scripts and templates. Look for a contact-frequency cap (Reg F presumes more than 7 calls in 7 days, or a call within 7 days of a conversation, is harassment), quiet hours (no calls before 8am or after 9pm in the consumer's local time), code that honors "stop contacting me", and template copy that threatens what the company won't do (jail, suits it won't file, calls to employers).
**Not a finding if:** Outreach is counted and capped per account per channel, quiet hours use the consumer's local time, a cease request stops non-required messages the same day, and every dunning template states only actions the company actually takes. Reg F binds third-party debt collectors; a first-party creditor isn't covered by it directly, but the CFPB reaches the same conduct through UDAAP, so matching Reg F is the working safe harbor.
**Penalty:** FDCPA/Reg F (15 USC 1692, 12 CFR 1006) for third-party collection: actual damages plus statutory damages up to $1,000 per action, class actions up to the lesser of $500,000 or 1% of net worth. First-party conduct: UDAAP (12 USC 5531). Historical leads: CFPB v. Freedom Stores and CFPB v. DriveTime (2014–2015) — both first-party, both brought as UDAAP.
**Fix:** Keep one outreach ledger per debtor: count contacts per channel over a rolling 7 days, enforce local quiet hours in the scheduler, wire cease requests to a hard stop, and have counsel read each dunning template once.
**Playbook:** Rule 5 · Never trap a customer.

### FD-72 · Loan repayment requires auto-debit enrollment (Reg E compulsory use) — 🟠
**Detect:** A loan, advance or BNPL signup that cannot complete without authorizing recurring ACH or card debits: autopay flags that default on and can't be turned off, "required" next to auto-debit enrollment, server-side validation that rejects applications without a payment mandate. Also preauthorized debits of varying amounts with no advance notice and no revocation path.
**Not a finding if:** Autopay is one option beside a real alternative in the same flow (manual payment, per-installment charge with consent each time), or the incentive is a rate discount for choosing autopay rather than a requirement, or the credit is an overdraft plan (the rule's own exception, 12 CFR 1005.10(e)(1)).
**Penalty:** EFTA §913 / Reg E (12 CFR 1005.10(e)): no one may condition an extension of credit on repayment by preauthorized electronic fund transfer. The CFPB restated this for fintech lenders in its compulsory-use FAQ (January 2025). EFTA civil liability (15 USC 1693m): actual damages plus $100–$1,000 statutory per individual action; class actions up to the lesser of $500,000 or 1% of net worth.
**Fix:** Make autopay opt-in with a working alternative in the same screen, store the signed authorization, send notice before debits of varying amounts, and honor revocation in code.
**Playbook:** Rule 5 · Never trap a customer.
