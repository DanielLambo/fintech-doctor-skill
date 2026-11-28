# 🩺 Fintech Doctor · by Blaze

**A read-only compliance doctor for fintech codebases — including AI-built ones.**

Fintech Doctor is a [Claude Code](https://claude.com/claude-code) skill that reads your repository, finds the places where your code is likely to break financial regulation, and proves each one with a `file:line` citation, the statute behind it, and a concrete fix. It never edits your code unless you ask.

It is built for the person shipping a payments app, a wallet, a neobank, a lending product or an earned-wage-access feature who needs to know what a sponsor bank, a regulator or a plaintiff's lawyer would find first.

```text
||==========================================================================
||    🩺  F I N T E C H   D O C T O R                       by  B L A Z E
||    Patient :: acme-pay   Verdict :: ▓▓ PRIORITY REVIEW ▓▓   Mode :: LIVE
||    Stack   :: stripe, plaid, supabase   ·   412 files · coverage complete
||==========================================================================
||  📊 VITALS   🔴 1   🟠 3   🟡 2   🟢 1              showing top 5 of 7
||  💚 HEALTHY  ✔ Amounts stored as integer cents        src/money.ts:12
||==========================================================================
||  #1  🔴  LEGAL REVIEW NEEDED  ·  FD-09 Unlicensed money transmission
||      Problem | User-to-user transfers settle from your own pooled account
||      Where   | api/signup.ts:12 → api/transfer.ts:40, no sponsor bank
||      Law     | 31 U.S.C. § 5330; state MTL regimes
||      Fix     | Route settlement through a licensed partner  Owner | Founder
||==========================================================================
```

---

## Why this exists

Compliance tooling is usually either a $40k audit or a linter that shouts about `eval()`. Neither tells a founder that their "FDIC insured" footer is a UDAAP problem, that their Stripe success page is fulfilling orders before the webhook confirms payment, or that their GDPR erasure endpoint is quietly deleting records that AML law requires them to keep for five years.

Fintech Doctor sits in between. It is a careful first pass that a non-lawyer can act on and a lawyer can review.

**Three properties make it usable on a real company's code:**

| Property | What it means |
|---|---|
| **Evidence or it isn't a finding** | Every finding carries the exact `file:line`, or the traced path for a missing control (`api/signup.ts:12 → api/transfer.ts:40, no screening`). No "consider reviewing your AML posture." |
| **Private by design** | No network calls, no telemetry. Secrets are redacted on sight. Nothing is written inside your project. History stays in `~/.fintech-doctor/`. |
| **Honest about uncertainty** | Dollar amounts default to "Not quantified". Hypothetical penalties are never summed. Criminal exposure is always "requires legal review", never a verdict. |

---

## Install

**Prerequisites:** Claude Code, and Python 3.9+ (standard library only — no `pip install`, no `npm`, no build step).

Clone into your Claude Code skills directory. Note the destination folder is `fintech-doctor`, matching the skill's name:

```bash
git clone https://github.com/DanielLambo/fintech-doctor-skill.git \
  ~/.claude/skills/fintech-doctor
```

To install it for a single project instead of globally:

```bash
git clone https://github.com/DanielLambo/fintech-doctor-skill.git \
  .claude/skills/fintech-doctor
```

Verify it registered:

```bash
python3 ~/.claude/skills/fintech-doctor/scripts/scan.py --help
```

---

## Usage

### The main path: ask Claude

Open Claude Code in the repository you want examined and say any of:

```
run the doctor
is this legal?
compliance check before we launch
will I get fined for this?
```

The skill triages first — it asks whether real money moves, whether real personal data is involved, whether you are live, and whether you want the dashboard. Answer honestly; a sandbox project gets a launch checklist instead of findings, which keeps the noise down.

Then it scans, verifies each candidate by reading the surrounding code, grades what it confirmed, and prints the report block above.

### Follow-ups it understands

| Say this | What you get |
|---|---|
| `full report` | Every finding, not just the top 5, plus unconfirmed leads |
| `how do I fix #2` | Step-by-step remediation and the evidence that closes it |
| `dashboard` | The interactive HTML dashboard (below) |
| `evidence pack` | A sponsor-bank due-diligence folder with PCI DSS / SOC 2 mappings |
| `premortem` | The ten ways this product most plausibly fails |
| `accept this risk` / `false positive` | Records the decision so it stops resurfacing |
| `make it look like us` | Picks up your brand colour and logo for the dashboard |

### Without Claude: the scanner alone

The scanner is a metal detector, not a verdict — it lists candidates to read, and it runs standalone:

```bash
python3 scripts/scan.py /path/to/your/repo
```

```text
FINTECH DOCTOR scan v3.6.0 · platform-misconfig · 5 files · coverage complete
candidates are places to read, not findings · source text never printed
platforms: stripe, cloudflare, supabase, plaid, vercel-nextjs, aws
signals: investing/crypto
candidates:
  FD-20 error tracker sending default PII ×1 · src/sentry.client.config.ts:2
  FD-28 yield / investment claims ×1 · src/app/page.tsx:1 → /
  FD-35 secret-looking names in committed wrangler vars ×1 · wrangler.toml:3
  FD-59 rate / APY advertising — stated as APY with conditions? ×1 · src/app/page.tsx:1
  FD-40 public S3 / storage ACL ×1 · infra/storage.yml:5
hygiene: test files: 0 vs source files: 2 | lockfile committed: NO
next: python3 scripts/fd.py FD-20 FD-28 FD-35 FD-59 FD-40 --platform stripe,...
```

Useful flags: `--json` for machine-readable output, `--fail-on-candidates` to exit non-zero in CI.

Exit code `2` means coverage was incomplete — never treat that run as clean.

Look up any check on its own:

```bash
python3 scripts/fd.py FD-09 --law        # the statute and the fix
python3 scripts/fd.py FD-16 --recipe     # how to fix it, and what closes it
python3 scripts/fd.py --states           # dated registry of state-specific rules
python3 scripts/fd.py --platform list    # supported platform keys
```

---

## The dashboard

Say `dashboard` and the skill writes **one self-contained HTML file** to `~/fintech-doctor-reports/` and opens it in your browser.

No server, no npm, no build. Everything — CSS, JavaScript, fonts, your logo — is inlined, under a strict Content-Security-Policy with the script pinned to a SHA-256 hash. You can double-click it, email it, or hand it to counsel. It prints cleanly to PDF.

**What's on it:** findings with their fixes and plain-English business impact · a founder-facing doctor's note · pre-mortem · PCI DSS and SOC 2 readiness · recorded risk decisions and their owners · a history sparkline showing whether you are getting healthier across scans.

Drive it directly if you prefer:

```bash
python3 scripts/progress.py show /path/to/repo --company "Acme Pay" --open
```

On a remote machine or Codespace where no browser is available, add `--serve` for a `127.0.0.1` link you can port-forward. It serves that single file and 404s every other path.

```bash
python3 scripts/progress.py show /path/to/repo --serve
```

---

## The evidence pack

When a sponsor bank, processor or auditor asks what your controls are:

```bash
python3 scripts/evidence.py /path/to/repo --out ~/acme-evidence --company "Acme Pay"
```

You get an evidence index organised by due-diligence area with PCI DSS v4.0 and SOC 2 control mappings, plus six pre-filled policy drafts: AML program, dispute procedure, security program, vendor management, claims register and wind-down plan.

**These are drafts to review with counsel, not finished policies.** Run `progress.py record` first so verified findings are included.

---

## Terminal app

```bash
python3 scripts/fdcli.py            # interactive browser for recorded exams
python3 scripts/fdcli.py scan       # scanner digest, no AI needed
python3 scripts/fdcli.py dashboard  # write and open the dashboard
python3 scripts/fdcli.py status     # text summary of recorded exams
```

---

## Coverage

Checks carry stable IDs — `FD-01`–`FD-68` for the core catalog, `FD-H1`–`FD-H10` for health, `FD-E*` for EU. IDs are never renumbered, so a finding you triaged last quarter is still the same finding today.

**United States.** Money transmission and licensing · sponsor-bank arrangements · UDAAP · Regulation E (errors and disputes), Z (credit), DD (deposits) · ROSCA and negative-option billing · FDIC insurance claims · TILA and earned-wage access · OFAC sanctions screening · BSA/AML, SARs and tipping-off · ECOA and AI-driven credit decisions · FCRA · GLBA · PCI DSS · E-SIGN · state-specific regimes.

**European Union.** PSD2 strong customer authentication and its exemptions · GDPR, including erasure against AML retention · DORA · MiCA · AMLD · the AI Act.

**Engineering.** Ledger integrity and integer-cent money handling · idempotency · maker-checker separation of duties · tamper-evident audit logs · data retention · webhook verification · secret handling · rate limiting and account-takeover controls.

**Platforms.** Stripe · Plaid · Supabase · Cloudflare · Vercel · Firebase · AWS · BaaS providers · KYC vendors · LLM integrations.

**Optional.** HIPAA checks activate only when health signals appear in the code.

---

## Privacy

The scripts run entirely on your machine. They make **no network calls** and send **no telemetry**.

- Secrets are redacted to `[redacted]` before anything is written or printed.
- Personal data is described by field name and location, never by value.
- Source code is never stored. Snapshots keep only check IDs, locations, one-line summaries and counts.
- Nothing is written inside your project. History lives in `~/.fintech-doctor/`, reports in `~/fintech-doctor-reports/`.
- `python3 scripts/progress.py forget <repo>` deletes the history for a project.

Override locations with `FINTECH_DOCTOR_HOME` and `FINTECH_DOCTOR_REPORTS`. Full detail in [PRIVACY.md](PRIVACY.md).

---

## Not legal advice

Fintech Doctor produces **engineering triage**. It does not provide legal advice, does not create an attorney-client relationship, and does not certify compliance with any law, regulation or standard. A clean scan does not mean you are compliant.

Have a qualified fintech lawyer review any compliance decision before you launch.

---

## License

Free to use — including commercially, on your own code and your clients' code. You may not resell or redistribute it as a compliance product, and you may not remove the attribution. See the [Free Use License v1.0](LICENSE).

Third-party credits and their licenses: [NOTICE.md](NOTICE.md) · Trademark use: [TRADEMARKS.md](TRADEMARKS.md) · Security reporting: [SECURITY.md](SECURITY.md)

© 2026 Daniel Lambo. Distributed by Blaze Group.

**Fintech Doctor by Blaze™** · FD catalog v3.6
