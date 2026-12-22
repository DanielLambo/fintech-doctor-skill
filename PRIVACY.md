# Privacy

Fintech Doctor is a compliance tool, so it holds itself to the rules it checks.

## What it reads
The project you point it at, on your machine, read-only. The scanner matches patterns line by line and keeps only the check ID, file path, line number and page route.

## What it writes, and where
| Output | Location | Contains |
|---|---|---|
| Scan digest | Your terminal | Check IDs, file:line, routes. Never source text: every location prints `[source omitted]`. |
| Exam history and decisions | `~/.fintech-doctor/` (or `$FINTECH_DOCTOR_HOME`), owner-only file permissions | Check IDs, locations, short finding summaries, your decisions and notes |
| Dashboard, HTML/MD report, evidence pack | A folder you choose (the terminal app uses `~/.fintech-doctor/`), never inside the project, owner-only files | The same, rendered, plus the AI's doctor's note and plain-English lines |
| Theme settings | `~/.fintech-doctor/<project>.theme.json` | Brand color, logo path, company display name |

Nothing is ever written inside the project being examined; the scripts refuse.

The review worksheets and questionnaire drafts are private CSVs. Drafts contain question text, control IDs and evidence locations. Finalized answers contain the questions and the reviewed responses. The optional Trust Center exports selected public statements and, on request, an internal exam date. Keep source questionnaires and answers free of personal data. Redaction can miss details. Review all exports before sharing. Delete exported files separately from exam history.

## Branding
To theme the dashboard it reads, from the project, only: web manifests, `theme-color` tags, Tailwind config, CSS custom properties, and a logo file in a standard location. The logo is embedded in the dashboard so it works offline; it is the company's own asset, and nothing else from the project is embedded. `--no-theme` turns this off.

## What it never keeps
Source code, secrets, or customer data. Every free-text field (problem, note, decision reason, report text) passes through a redactor before it's saved or rendered. It replaces emails, SSNs, card and account numbers, IBANs, phone numbers, API keys (Stripe, AWS, GitHub, Slack, OpenAI, Anthropic), JWTs, private keys and `password=`/`token=` values with placeholders. The redactor is a safety net; the skill's instructions already forbid quoting values.

## Network
Scans, exports and dashboards work offline. There is no telemetry. Only `fintech-doctor update --check` requests public release metadata from `api.github.com`. GitHub receives normal connection information such as IP address and a fixed user agent. The request contains no local version, project details, installation identifier or user credentials. The dashboard and reports carry a Content-Security-Policy of `default-src 'none'`, so even in a browser they can't load or send anything; fonts are embedded. Besides the skill's own scripts, the only subprocess is a local `git ls-files`, run with repo-level hooks and fsmonitor disabled.

## Your AI assistant
The skill runs inside your AI coding assistant, which reads files from your project to verify findings. That reading happens under your assistant provider's terms and your account's data settings, as it does for any coding task. The skill adds no other recipient.

## Deleting everything
`python3 scripts/progress.py forget <repo>` deletes that project's history and decisions. Deleting `~/.fintech-doctor/` removes all of it.
