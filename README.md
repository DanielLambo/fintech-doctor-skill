# 🩺 Fintech Doctor · by Blaze

**Fintech compliance scanner for AI coding agents** — regulatory risk review for fintech codebases, including AI-built ones.

Fintech Doctor reads your repository, finds where the code is likely to break financial regulation, and proves every finding with `file:line` evidence, the statute behind it, and a concrete fix. Read-only by design: it never edits code unless you ask.

![The Fintech Doctor dashboard in dark mode: a filterable findings list beside a detail pane showing the plain-English explanation, what's wrong, the file:line evidence and the governing law](docs/dashboard.png)

<sub>Example exam on a fictional company, from `examples/sample-findings.json`.</sub>

## Install

Paste this into your agent — Claude Code, Cursor, Codex or OpenCode — and it installs itself:

```text
Install Fintech Doctor for me by reading https://raw.githubusercontent.com/DanielLambo/fintech-doctor-skill/main/llms.txt
```

Or by hand (Python 3.9+, standard library only — the folder name must be `fintech-doctor`):

```bash
git clone https://github.com/DanielLambo/fintech-doctor-skill.git \
  ~/.claude/skills/fintech-doctor
```

Built as an [Agent Skill](https://agentskills.io/). Claude Code triggers it automatically; for other agents, clone into their skill directory, or just point them at `SKILL.md` and ask them to run the doctor.

| Agent | Skill directory |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Cursor | `~/.cursor/skills/` |
| OpenAI Codex | `~/.codex/skills/` |
| OpenCode | `~/.config/opencode/skills/` |

## Use when

- `run the doctor` — full exam: scan, verify in context, graded report
- `is this legal?` / `will I get fined for this?` — pre-launch review in founder terms
- `dashboard` — the page above, built from your exam
- `evidence pack` — sponsor-bank due-diligence folder, PCI DSS v4.0 / SOC 2 mapped
- `how do I fix #2` · `full report` · `premortem` · `accept this risk`

It triages first — real money? real personal data? live? A sandbox project gets a pre-launch checklist instead of findings. Checks carry stable IDs (`FD-01`–`FD-68`, `FD-H*` health, `FD-E*` EU) that are never renumbered.

## Large codebases & monorepos

Point the exam at the folder that actually moves money, not the repo root:

```
run the doctor on apps/payments
```

Each target gets its own exam and dashboard, so a monorepo becomes a series of small, focused reviews. Tokens scale with findings, not repo size: the scanner is pure Python and free at any size, and the agent only reads ~30 lines of context around each candidate it verifies. If `scan.py` exits 2, coverage was incomplete — narrow the target and run again.

## The dashboard

One self-contained HTML file in `~/fintech-doctor-reports/` — no server, no npm, no account. Styles, fonts and your logo are inlined under a strict hash-pinned CSP. Email it, hand it to counsel, print it to PDF.

Findings with fixes and plain-English business impact · a founder-facing doctor's note · PCI DSS v4.0 and SOC 2 readiness · pre-mortem · accepted-risk decisions with owners · a health sparkline across scans · a ⚙ settings panel (dark mode, default tab, density — saved in the viewer's browser). Brand colour and logo are picked up from your project automatically.

## Without an agent

The scanner is a metal detector, not a verdict: pure Python, runs locally, zero tokens at any repo size. The AI is only needed to verify candidates into findings.

```bash
python3 scripts/scan.py <repo>                  # candidate digest · --json · exit 2 = incomplete
python3 scripts/fd.py FD-09 --law               # what a check means, the statute, the fix
python3 scripts/evidence.py <repo> --out <dir>  # evidence pack + six policy drafts
python3 scripts/fdcli.py                        # interactive terminal app
```

## Coverage

**US:** money transmission · sponsor banks · UDAAP · Reg E, Z and DD · ROSCA · FDIC claims · TILA and earned-wage access · OFAC · BSA/AML and tipping-off · ECOA and AI credit · FCRA · GLBA · PCI DSS · E-SIGN · state regimes.

**EU:** PSD2 SCA · GDPR, including erasure against AML retention · DORA · MiCA · AMLD · the AI Act.

**Engineering & platforms:** ledger integrity · integer-cent money · idempotency · maker-checker · audit logs · webhook verification · secrets · rate limiting — across Stripe, Plaid, Supabase, Cloudflare, Vercel, Firebase, AWS, BaaS, KYC vendors and LLM integrations. HIPAA activates only on health signals.

## Private by design

No network calls, no telemetry. Secrets are redacted; personal data is named by field and location, never by value; source code is never stored. Nothing is written inside your project — history lives in `~/.fintech-doctor/` and `progress.py forget <repo>` deletes it. See [PRIVACY.md](PRIVACY.md).

## Not legal advice

Fintech Doctor produces **engineering triage**. It does not provide legal advice, create an attorney-client relationship, or certify compliance, and a clean scan does not mean you are compliant. Have a qualified fintech lawyer review any compliance decision before launch.

## License

Free to use, including commercially, on your own code and your clients'. You may not resell it as a compliance product or remove the attribution. [Free Use License v1.0](LICENSE) · [NOTICE.md](NOTICE.md) · [TRADEMARKS.md](TRADEMARKS.md) · [SECURITY.md](SECURITY.md)

© 2026 Daniel Lambo. Distributed by Blaze Group. **Fintech Doctor by Blaze™** · FD catalog v3.6
