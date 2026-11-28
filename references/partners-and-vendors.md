# Partners, vendors and the data they hold (FD-12–FD-21)

Entry format: **Tier** · **Detect** (what to read and trace) · **Not a finding if** (false-positive guards) · **Penalty** (legal context and historical leads) · **Fix** · **Bill** (research lead only; `exposure.md` overrides it) · **Playbook** (the matching rule in the Blaze Synapse post-mortem, when there is one).

Dollar figures are historical leads, many inflation-adjusted every year. Never quote one in a report without verifying it against a current authoritative source (see `exposure.md`).

### FD-12 · No partner oversight or exit plan — 🟠
**Detect:** One sponsor bank, BaaS middleware, KYC vendor or processor with no provider interface (SDK calls scattered across the codebase), no second provider, no stored copy of the ledger of record outside the middleware, and no migration or exit runbook. Check `docs/` for partner due-diligence notes (SOC 2 reports reviewed, audit findings, consent orders) and how recently they were updated.
**Not a finding if:** Partner calls go through an interface you could repoint, you hold your own ledger copy, and there is a dated exit plan with an owner. A second live partner (as Mercury had with Choice before leaving Evolve) is strong evidence.
**Penalty:** Banks must manage third-party risk under the Interagency Guidance on Third-Party Relationships (Fed, FDIC, OCC, June 2023) and push those duties to you by contract. Non-bank financial institutions must oversee their own service providers under the GLBA Safeguards Rule (16 CFR 314.4(f)): choose capable providers, require safeguards by contract, and reassess them periodically. Historical lead: NYDFS v. Paxos (Aug 2025, $26.5M penalty plus $22M compliance investment) for insufficient due diligence on its partner Binance.
**Fix:** Put each partner behind an interface, keep your own ledger copy, write a dated exit plan, and re-review every partner yearly and whenever one makes the news.
**Playbook:** Rule 3 · Your partner's problem is your problem.

### FD-13 · Customer data outlives the partnership — 🟠
**Detect:** Personal data (name, DOB, SSN/EIN, bank details, ID images) sent to banks, KYC vendors, analytics or AI providers with no data inventory, no retention period, no deletion request on offboarding, and old providers still configured. Check env/config for vendors no longer in use and whether any offboarding job requests deletion.
**Not a finding if:** A data map lists what each partner holds, contracts set deletion terms, and offboarding records a deletion request and confirmation.
**Penalty:** The Safeguards Rule requires disposing of customer information no later than two years after it was last used for the customer, with limited exceptions (16 CFR 314.4(c)(6)), and requires oversight of providers that hold it (314.4(f)). A partner's breach of your customers' data still triggers state breach-notice duties and customer harm. Historical lead: the 2024 LockBit breach at Evolve Bank exposed 7.6M+ people, including customers of Wise, which had stopped working with Evolve the year before.
**Fix:** Keep a per-partner data map, add deletion and breach-notice terms to every contract, and request and record deletion when a partnership ends.
**Playbook:** Rule 3 · Your partner's problem is your problem.

### FD-21 · Customer data sent to AI or third-party APIs without controls — 🟠 if personal or financial data is sent / 🟢 otherwise
**Detect:** Calls to LLM APIs (OpenAI, Anthropic, Google, AI SDK wrappers) or "free" enrichment/OCR/geolocation APIs that include names, SSNs, account numbers, transactions, balances, ID images or support transcripts. Check for redaction before the call, the provider's data-retention and training settings, a DPA or contract, and whether AML/fraud flags reach the prompt (that is also FD-11).
**Not a finding if:** Data is minimized or redacted before sending, the provider is under contract with retention limits and no training on your data, and the integration is in your vendor inventory.
**Penalty:** Under the Safeguards Rule an AI provider that receives customer information is your service provider: you must select it carefully, bind it by contract and reassess it (16 CFR 314.4(f)). GDPR Art. 28 processor terms apply for EU users; HIPAA BAAs for PHI (FD-H3). A leak through the provider is your breach.
**Fix:** Redact before every model call, use enterprise terms with zero or short retention, add the provider to the vendor inventory, and keep AML/fraud signals out of prompts.
**Playbook:** Rule 6 · The boring stuff.
