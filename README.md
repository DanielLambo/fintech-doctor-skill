# 🩺 Fintech Doctor · by Blaze

**Fintech compliance scanner for Claude Code** — regulatory risk review for fintech codebases, including AI-built ones.

It reads your repository, finds where your code is likely to break financial regulation, and proves each finding with a `file:line` citation, the statute behind it, and a concrete fix. It never edits your code unless you ask.

Two outputs: a triage report in your terminal, and **a dashboard you can hand to a sponsor bank, an investor or your lawyer.**

```text
||==========================================================================
||    🩺  F I N T E C H   D O C T O R                       by  B L A Z E
||    Patient :: acme-pay   Verdict :: ▓▓ PRIORITY REVIEW ▓▓   Mode :: LIVE
||  📊 VITALS   🔴 1   🟠 3   🟡 2   🟢 1              showing top 5 of 7
||  💚 HEALTHY  ✔ Amounts are integer cents              src/money.ts:12
||==========================================================================
||  #1  🔴  LEGAL REVIEW NEEDED  ·  FD-09 Unlicensed money transmission
||      Problem | User-to-user transfers settle from your own pooled account
||      Where   | api/signup.ts:12 → api/transfer.ts:40, no sponsor bank
||      Law     | 31 U.S.C. § 5330; state MTL regimes
||      Fix     | Route settlement through a licensed partner  Owner | Founder
||==========================================================================
```

---

## Install

**Prerequisites:** Claude Code, and Python 3.9+ (standard library only — nothing to install).

The destination folder must be `fintech-doctor`, matching the skill's name:

```bash
git clone https://github.com/DanielLambo/fintech-doctor-skill.git \
  ~/.claude/skills/fintech-doctor
```

Use `.claude/skills/` instead for a single project.

---

## Usage

Open Claude Code in the repository you want examined and say any of:

```
run the doctor          is this legal?
dashboard               will I get fined for this?
```

It triages first — does real money move, is real personal data involved, are you live. A sandbox project gets a pre-launch checklist instead of findings. Then it scans, reads the surrounding code, and grades only what it confirmed.

| Say this | What you get |
|---|---|
| `dashboard` | The interactive HTML dashboard (below) |
| `full report` | Every finding, not just the top 5, plus unconfirmed leads |
| `how do I fix #2` | Step-by-step remediation and the evidence that closes it |
| `evidence pack` | A sponsor-bank due-diligence folder, PCI DSS / SOC 2 mapped |
| `accept this risk` | Records the decision so it stops resurfacing |

---

## 📊 The dashboard

![The Fintech Doctor dashboard in dark mode: a filterable findings list beside a detail pane showing the plain-English explanation, what's wrong, the file:line evidence and the governing law](docs/dashboard.png)

<sub>Example exam on a fictional company, from `examples/sample-findings.json`.</sub>

Say `dashboard` and you get **one self-contained HTML file** in `~/fintech-doctor-reports/`, opened in your browser.

No server, no npm, no build, no account. CSS, JavaScript, fonts and your logo are inlined, under a strict CSP with the script pinned to a SHA-256 hash. Double-click it, email it, or hand it to counsel. It prints cleanly to PDF.

- **Findings** — each with its fix, owner, the governing law, and a jargon-free line on what it means for the business
- **Doctor's note** — two or three plain sentences for a founder: what to do this week
- **Readiness** — PCI DSS v4.0 and SOC 2 coverage, to answer a bank's questionnaire
- **Pre-mortem** — the ten most plausible failure paths for your product
- **Decisions** — risks you accepted or ruled out, with owner and review date
- **History** — a sparkline showing whether you are getting healthier across scans
- **Settings** (⚙ or `g`) — light/dark/system theme, default tab, scan-lead visibility and row density, remembered per browser

```bash
python3 scripts/progress.py show <repo> --company "Acme Pay" --open
python3 scripts/progress.py show <repo> --serve     # localhost link, for remote boxes
```

`--serve` binds `127.0.0.1` and 404s every other path — for Codespaces or an SSH box with no browser. Branding is picked up from your project; override with `progress.py theme <repo> --brand "#0A6CFF"`.

---

## 📁 Evidence pack

When a bank, processor or auditor asks what your controls are:

```bash
python3 scripts/evidence.py <repo> --out ~/acme-evidence --company "Acme Pay"
```

An evidence index by due-diligence area with PCI DSS v4.0 and SOC 2 mappings, plus six pre-filled policy drafts: AML program, dispute procedure, security program, vendor management, claims register and wind-down plan. **Drafts to review with counsel, not finished policies.**

---

## Without Claude: the scanner

The scanner is a metal detector, not a verdict. It lists candidates to read, and runs standalone:

```bash
python3 scripts/scan.py <repo>        # --json, or --fail-on-candidates for CI
```

```text
FINTECH DOCTOR scan v3.6.0 · risky-wallet · 11 files · coverage complete
candidates are places to read, not findings · source text never printed
platforms: stripe, vercel-nextjs, baas, llm, orm
candidates:
  FD-09 money movement — who holds the funds? ×1 · api/transfer/route.ts:1
  FD-10 FDIC / 'bank' claims ×1 · src/app/landing/page.tsx:5 → /landing
```

Exit code `2` means coverage was incomplete — never treat that run as clean.

```bash
python3 scripts/fd.py FD-09 --law       # the statute and the fix
python3 scripts/fd.py FD-16 --recipe    # how to fix it, and what closes it
python3 scripts/fdcli.py                # interactive terminal app
```

---

## Coverage

Stable IDs — `FD-01`–`FD-68` core, `FD-H*` health, `FD-E*` EU — never renumbered, so a finding you triaged last quarter is still the same finding today.

**US:** money transmission · sponsor banks · UDAAP · Reg E, Z and DD · ROSCA · FDIC claims · TILA and earned-wage access · OFAC · BSA/AML and tipping-off · ECOA and AI credit · FCRA · GLBA · PCI DSS · E-SIGN · state regimes.

**EU:** PSD2 strong customer authentication · GDPR, including erasure against AML retention · DORA · MiCA · AMLD · the AI Act.

**Engineering:** ledger integrity and integer-cent money · idempotency · maker-checker · tamper-evident audit logs · webhook verification · secret handling · rate limiting.

**Platforms:** Stripe · Plaid · Supabase · Cloudflare · Vercel · Firebase · AWS · BaaS · KYC vendors · LLM. HIPAA activates only on health signals.

---

## Privacy

Everything runs on your machine. **No network calls, no telemetry.** Secrets are redacted; personal data is described by field name and location, never by value. Source code is never stored — snapshots keep only check IDs, locations and counts. Nothing is written inside your project: history lives in `~/.fintech-doctor/`, reports in `~/fintech-doctor-reports/`, and `progress.py forget <repo>` deletes it. See [PRIVACY.md](PRIVACY.md).

## Not legal advice

Fintech Doctor produces **engineering triage**. It does not provide legal advice, create an attorney-client relationship, or certify compliance, and a clean scan does not mean you are compliant. Have a qualified fintech lawyer review any compliance decision before you launch.

## License

Free to use, including commercially, on your own code and your clients'. You may not resell it as a compliance product or remove the attribution. See the [Free Use License v1.0](LICENSE) · [NOTICE.md](NOTICE.md) · [TRADEMARKS.md](TRADEMARKS.md) · [SECURITY.md](SECURITY.md)

© 2026 Daniel Lambo. Distributed by Blaze Group. **Fintech Doctor by Blaze™** · FD catalog v3.6
