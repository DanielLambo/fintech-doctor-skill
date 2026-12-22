# <img src="assets/fintech-doctor.svg" alt="" width="64" height="64" align="absmiddle"> Fintech Doctor · by Blaze

**Fintech compliance scanner for AI coding agents** — regulatory risk review for fintech codebases, including AI-built ones.

<img src="https://img.shields.io/badge/python-3.9%2B%2C%20stdlib%20only-3776AB?style=flat-square" alt="Python 3.9+, standard library only"> <img src="https://img.shields.io/badge/works%20with-Claude%20Code%20·%20Cursor%20·%20Codex%20·%20OpenCode-7C3AED?style=flat-square" alt="Works with Claude Code, Cursor, Codex and OpenCode"> <img src="https://img.shields.io/badge/checks-72%20%2B%20health%20%2B%20EU-2E7D32?style=flat-square" alt="72 checks plus health and EU catalogs"> <img src="https://img.shields.io/badge/read--only-never%20edits%20code-555?style=flat-square" alt="Read-only: never edits code"> <a href="https://github.com/DanielLambo/fintech-doctor-skill/actions/workflows/ci.yml"><img src="https://github.com/DanielLambo/fintech-doctor-skill/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>

[Install](#install) · [Use it](#use-it) · [Dashboard](#the-dashboard) · [Review tools](docs/review-tools.md) · [What it checks](#what-it-checks) · [Proof it works](#proof-it-works) · [Privacy](#private-by-design) · [License](#license)

Fintech Doctor reads your repository, finds where the code is likely to break financial regulation, and proves every finding with `file:line` evidence, the statute behind it, and a concrete fix.

![The Fintech Doctor dashboard in dark mode: a filterable findings list beside a detail pane showing the plain-English explanation, what's wrong, the file:line evidence and the governing law](docs/dashboard.png)

<sub>Example exam on a fictional company, from `examples/sample-findings.json`.</sub>

## Install

### Claude Code marketplace

Install from the publisher's GitHub marketplace in Claude Code 2.1.275 or later.

```text
/plugin install fintech-doctor --marketplace DanielLambo/fintech-doctor-skill
```

Alternatively, add the marketplace and install the plugin in two steps.

```text
/plugin marketplace add DanielLambo/fintech-doctor-skill
/plugin install fintech-doctor@fintech-doctor-skills
```

The scanner requires Python 3.9 or later. Use one installation method to avoid duplicate skills.

### Install with the Skills CLI

With Node.js and Python 3.9+ installed, run one of these commands in your project. The [Skills CLI](https://skills.sh/) installs the skill from this GitHub repository.

```bash
# Choose your agents interactively
npx skills add DanielLambo/fintech-doctor-skill --skill fintech-doctor

# Or target specific agents in one command
npx skills add DanielLambo/fintech-doctor-skill --skill fintech-doctor -a codex claude-code cursor
```

Keep only the agent names you use. Add `-g` for a user-wide installation. Restart your agent and ask it to **run the doctor**. The optional terminal command requires a separate `./install.sh` step from the skill folder.

### Install without Node.js

Paste this into your agent:

```text
Install Fintech Doctor for me by reading https://raw.githubusercontent.com/DanielLambo/fintech-doctor-skill/main/llms.txt
```

Or by hand (the folder name must be `fintech-doctor`):

```bash
git clone https://github.com/DanielLambo/fintech-doctor-skill.git \
  ~/.claude/skills/fintech-doctor
```

Built as an [Agent Skill](https://agentskills.io/): Claude Code uses `~/.claude/skills/`, Cursor `~/.cursor/skills/`, Codex `~/.codex/skills/`, OpenCode `~/.config/opencode/skills/`. Any other agent: point it at `SKILL.md` and ask it to run the doctor.

## Use it

Open your fintech project in your agent and say:

| Say | You get |
|---|---|
| `run the doctor` | Full exam: scan, verify in context, graded report |
| `is this legal?` | Pre-launch review, answered in founder terms |
| `dashboard` | The page above, built from your exam |
| `ACH fraud review` | Seven review prompts with possible evidence locations |
| `DORA vendor register` | Editable provider inventory for contract review |
| `draft answers to this questionnaire` | Private CSV with control matches, evidence and approval fields |
| `preview our Trust Center` | Selected public statements for approval before export |
| `evidence pack` | Sponsor-bank due-diligence folder, PCI DSS v4.0 / SOC 2 mapped, with six policy drafts |
| `how do I fix #2` | The fix recipe for one finding, in your file names |
| `premortem` | Ten evidence-backed questions on how this company dies |
| `accept this risk` | Logged decision with owner and review date; shows in the dashboard |

It triages first — real money? real personal data? live? A sandbox project gets a pre-launch checklist instead of findings. Check IDs (`FD-01`–`FD-72`, `FD-H*`, `FD-E*`) are stable and never renumbered.

**Large codebase or monorepo?** Point it at the folder that moves money — `run the doctor on apps/payments` — and each target gets its own exam. Tokens scale with findings, not repo size: the scanner is pure Python and free at any size, and the agent reads only ~30 lines around each candidate. `scan.py` exiting 2 means incomplete coverage: narrow the target and rerun.

## The dashboard

One self-contained HTML file in `~/fintech-doctor-reports/` — no server, no npm, no account. Styles, fonts and your logo are inlined under a strict hash-pinned CSP, so you can email it, hand it to counsel, or print it to PDF.

- Priority queue for open findings, expired decisions and acceptances due within 7, 14 or 30 days
- Coverage warnings, project-specific filenames, sortable findings and mobile detail navigation
- Findings with fixes and a plain-English line on what each means for the business
- A founder-facing doctor's note: what matters most, what to do this week
- PCI DSS v4.0 and SOC 2 readiness · pre-mortem score · accepted-risk log with owners
- Health sparkline across scans, so progress is visible
- ⚙ Settings panel — dark mode, default tab, density — saved in the viewer's browser
- Your brand colour and logo, picked up from the project automatically

## Without an agent

The scanner is a metal detector, not a verdict: pure Python, runs locally, zero tokens. The AI is only needed to verify candidates into findings.

```bash
python3 scripts/scan.py <repo>                  # candidate digest · --json · exit 2 = incomplete
python3 scripts/fd.py FD-09 --law               # what a check means, the statute, the fix
python3 scripts/evidence.py <repo> --out <dir>  # evidence pack + six policy drafts
python3 scripts/fdcli.py                        # interactive terminal app
./install.sh                                    # adds the `fintech-doctor` command
```

After installing, run `fintech-doctor demo` to scan the bundled risky wallet and open a dashboard with a fictional sample exam. The demo writes a temporary HTML file and leaves your project and exam history untouched. Use `fintech-doctor demo --no-open` on a headless machine.

Run `fintech-doctor --version` for the release or `fintech-doctor doctor` to check the installation path, Python version, check catalog and sample dashboard rendering.

## Review tools

Run these from a directory containing your `wallet` project. Keep exports outside it. The [review guide](docs/review-tools.md) explains evidence limits, approval and final export.

```sh
fintech-doctor ach wallet --out review/ach.csv
fintech-doctor dora wallet --out review/providers.csv
fintech-doctor questionnaire wallet --input questions.csv --out review/draft.csv
fintech-doctor trust wallet --company "Example Pay" --policy privacy
fintech-doctor update --check
```

The last command is an optional online release check. It never installs software. The Trust Center command previews the statements locally. No report is published.

A finished exam reads like [this one](examples/sample-report.md) — the same report the dashboard is built from.

## What it checks

| Area | Coverage |
|---|---|
| **US regulation** | Money transmission · sponsor banks · UDAAP · Reg E, Z, DD · ROSCA · FDIC claims · TILA & earned-wage access · OFAC · BSA/AML & tipping-off · ECOA & AI credit · FCRA · GLBA · PCI DSS · E-SIGN · state regimes |
| **EU regulation** | PSD2 SCA · GDPR (incl. erasure vs AML retention) · DORA · MiCA · AMLD · AI Act |
| **Engineering** | Ledger integrity · integer-cent money · idempotency · maker-checker · audit logs · webhook verification · secrets · rate limiting |
| **Platforms** | Stripe, Plaid, Supabase, Cloudflare, Vercel, Firebase, AWS, BaaS, KYC vendors, LLM integrations · HIPAA activates only on health signals |

## Proof it works

[**27 of 27**](evals/RESULTS.md) expected checks surfaced across 10 fixtures, plus tests enforcing the rules in [SECURITY.md](SECURITY.md) — offline scans, symlinks refused, secrets never printed, CSP hashes pinned. Both run in CI on Python 3.9 and 3.13. CI tracks new candidate IDs across three clean fixtures. The wallet raises three leads that a correct exam clears. Pricing and support raise none.

```bash
python3 -m unittest discover -s tests
python3 evals/scorecard.py              # the recall table
```

## Private by design

Offline by default, with no telemetry. Only an explicit `update --check` contacts GitHub. Secrets are redacted; personal data is named by field and location, never by value; source code is never stored. Nothing is written inside your project — history lives in `~/.fintech-doctor/` and `progress.py forget <repo>` deletes it. See [PRIVACY.md](PRIVACY.md).

## Not legal advice

Fintech Doctor produces **engineering triage**. It does not provide legal advice, create an attorney-client relationship, or certify compliance, and a clean scan does not mean you are compliant. Have a qualified fintech lawyer review any compliance decision before launch.

## License

Free to use, including commercially, on your own code and your clients'. You may not resell it as a compliance product or remove the attribution. [Free Use License v1.0](LICENSE) · [NOTICE.md](NOTICE.md) · [TRADEMARKS.md](TRADEMARKS.md) · [SECURITY.md](SECURITY.md)

© 2026 Daniel Lambo. Distributed by Blaze Group. **Fintech Doctor by Blaze™** · FD catalog v3.7
