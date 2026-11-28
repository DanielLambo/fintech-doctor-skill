# Third-party notices

Fintech Doctor by Blaze is original work. It summarizes, in its own words, public guidance from the projects below, and it adapts their structure and methods. To be safe, and because it's the right thing to do, we credit each one and reproduce its license.

| Project | What we used | License |
|---|---|---|
| Stripe, `stripe/ai` (`stripe-best-practices` skill) | Integration and security defaults summarized in `references/platform-playbooks.md` (restricted keys, webhook verification, hosted card entry, CSP, Connect liability) and FD-61 scanner checks (full-access `sk_` keys, success-page fulfillment, `automatic_tax` without registration, legacy Charges/Tokens/Sources) | MIT |
| timwukp, `agent-skills-best-practice` (`fsi-compliance-checker`) | The eval structure (`evals/`) and the PCI DSS v4.0 requirement numbering used in `references/framework-map.md` | MIT |
| Standards Project Contributors, `williamzujkowski/standards` (`fintech-compliance`) | PCI DSS / SOC 2 checklist ideas and the SOC 2 control mappings cross-checked for `references/framework-map.md` | MIT |
| Raman Navarych, `rnavarych/alpha-engineer` (`domain-fintech:regulatory-compliance`) | Topic coverage for the EU module (`references/eu.md`: PSD2 SCA and exemptions, GDPR erasure vs AML retention, sanctions lists and PEP screening) and the maker-checker check (FD-63). Rewritten and re-verified against primary sources; their PSD2 TRA table had the fraud-rate thresholds reversed, ours follows the RTS Annex | MIT |
| VoltAgent, `VoltAgent/awesome-claude-code-subagents` (`fintech-engineer`) | Topic checklist that pointed to four gaps: business KYB (FD-65), account-takeover limits (FD-66), Reg E statements (FD-67), tamper-evident audit logs and bank-data consent (FD-22, FD-68). Checks written from primary sources; no text copied | MIT |
| IBM Plex Sans, IBM Plex Mono (IBM) and Source Serif 4 (Adobe) | Fonts embedded in the dashboard and HTML report (`assets/fonts/`); license texts ship beside the files | SIL OFL 1.1 |
| Cloudflare, `cloudflare/skills` | Platform facts (secrets, rate limiting, Turnstile) summarized in `references/platform-playbooks.md`; no files copied | Apache-2.0 |

**Referenced only (handoffs, no content copied):** Supabase `supabase/agent-skills`, Vercel `vercel-labs/agent-skills`, and the official Sentry, PostHog and Auth0 skills. The per-platform rows in `references/platform-playbooks.md` are our own summaries of public vendor documentation.

**Not included:** Trail of Bits' `trailofbits/skills` is licensed CC BY-SA 4.0. Copying from it would require this skill to carry the same license, so we don't copy from it. `references/platform-playbooks.md` only tells the agent to hand off to those skills when the user has them installed.

Fintech Doctor builds on Daniel Lambo's original Compliance Doctor (`DanielLambo/Fintech_Doctor`).

---

## MIT License: Stripe

Copyright (c) 2024–2025 Stripe

## MIT License: timwukp

Copyright (c) 2026 timwukp

## MIT License: Raman Navarych

Copyright (c) 2026 Raman Navarych

## MIT License: VoltAgent

Copyright (c) 2025 VoltAgent

## MIT License: Standards Project Contributors

Copyright (c) 2025 Standards Project Contributors

The following text applies to each of the five MIT-licensed projects above:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Apache License 2.0: Cloudflare

Cloudflare's skills are licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0). No Cloudflare files are redistributed here; platform facts are described in our own words.
