# Credit decisions and automated underwriting (FD-25–FD-26, FD-69)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-25 · FCRA / ECOA (credit and alternative data) — 🟠 (🔴 if obtained under false pretenses)
**Detect:** Pulling credit reports or scores, bank-data underwriting (Plaid Assets/Income), or "alternative data" used for eligibility, pricing, limits, or tenant/employment decisions. Check for a permissible-purpose record, consent capture, and adverse-action notices with specific principal reasons (and for an AI model, can it produce those reasons?).
**Not a finding if:** No credit or eligibility decisions are made, or a licensed lender partner makes the decision and sends the notices.
**Penalty:** FCRA 15 USC 1681n — willful violations: $100–$1,000 per consumer plus punitive damages and attorney fees. 1681q — obtaining reports under false pretenses: fine and up to 2 years. ECOA/Reg B (12 CFR 1002.9) — adverse-action notices need specific reasons, and the CFPB (Circular 2022-03) says "the model said no" isn't one. ECOA class actions up to the lesser of $500k or 1% of net worth, plus punitive damages up to $10k per individual.
**Fix:** Record permissible purpose and consent before each pull, and send adverse-action notices with the top specific reasons your model can actually explain.
**Bill:** LAWSUIT: $100–$1,000 × applicants affected. Criminal: only if false pretenses.
**Playbook:** Rule 7 · Explain the machine.

### FD-26 · AI / black-box credit decisions — 🟠
**Detect:** An LLM or ML model deciding approval, limits, or pricing using inputs that proxy for protected classes (ZIP, name, language, device). No disparate-impact testing. No explainable reasons.
**Not a finding if:** Decisions use documented, tested features and the model produces specific adverse-action reasons.
**Penalty:** ECOA/Reg B and the Fair Housing Act — disparate-impact liability, CFPB/DOJ settlements in the millions, and class actions (see FD-25 caps).
**Fix:** Remove proxy features, run disparate-impact tests before launch, and generate reason codes from the model.
**Bill:** LAWSUIT: see FD-25. GOV: settlement range $1M+.
**Playbook:** Rule 7 · Explain the machine.

### FD-69 · Lending without servicemember protections (MLA / SCRA) — 🟠
**Detect:** Any consumer credit flow — loans, cash advances with fees or tips, BNPL, credit lines — with no covered-borrower check before origination (DMDC MLA database query or a credit-bureau MLA flag), no MAPR calculation capped at 36% (application fees, membership fees and credit-insurance premiums count toward MAPR even when TILA excludes them from APR), a mandatory arbitration clause, or no path to reduce the rate to 6% on a servicemember's written SCRA request for pre-service debt.
**Not a finding if:** A licensed lending partner originates the credit and runs the covered-borrower check, and the program agreement says which side owns it; or the product carries no finance charge or fee at all (a genuinely free advance with tips defaulted to $0); or the loan is a residential mortgage or a purchase-money loan for the vehicle or item securing it (MLA-exempt — SCRA still applies).
**Penalty:** MLA (10 USC 987, 32 CFR 232): a loan that violates it is void from inception; private actions carry actual damages or $500 minimum per violation, punitive damages and attorney fees; arbitration clauses are unenforceable against covered borrowers; knowing violations are a criminal misdemeanor. SCRA (50 USC 3937) caps interest on pre-service obligations at 6% on written notice, DOJ-enforced. Historical lead: CFPB v. MoneyLion (sued 2022, settled 2025, $1.75M restitution — membership fees in the MAPR were the core dispute).
**Fix:** Query the DMDC database or a bureau MLA flag at origination and store the result with the application; compute MAPR with membership and ancillary fees included; block or re-price covered borrowers above 36%; drop arbitration for covered borrowers; build and test the SCRA rate-reduction path.
**Bill:** LAWSUIT: $500 minimum per violation, void loans, fee awards. GOV: restitution-scale (MoneyLion, 2025). Criminal: yes (knowing MLA violations).
**Playbook:** Rule 6 · The boring stuff.
