# Security

A compliance tool that leaks data would be a bad joke. These are hard rules; `tests/test_security.py` enforces the ones code can.

## Threat model

Fintech Doctor reads repositories it didn't write. Assume the repo is hostile: planted symlinks, crafted file names, malicious git config, prompt-injection comments, and images that are really secrets. Assume the AI-written exam JSON can be malformed or contain markup.

| Threat | Control |
|---|---|
| Symlinks pointing outside the project (`logo.svg → ~/.aws/credentials`) | Every read uses `O_NOFOLLOW` (an explicit link check on Windows); symlinked directories are never entered |
| Fake images carrying secrets | Logos are embedded only if the bytes really are SVG, PNG or WebP (magic bytes / root element), up to 150 KB |
| Scripted SVG | SVGs with scripts, event handlers, entities, `foreignObject` or external links are refused; logos render through `<img>`, which never runs script, under a CSP |
| Repo git config running commands (`core.fsmonitor`, hooks) | `git ls-files` runs with `core.fsmonitor=false`, hooks pointed at `/dev/null`, no system config and no prompts |
| File names with terminal escape sequences | Control characters are stripped from all terminal output (scanner, status, interactive app) |
| FIFOs, devices, huge or binary files | Non-blocking opens, regular files only, 800 KB cap, invalid UTF-8 skipped and reported as incomplete coverage |
| HTML/JS injection through findings, notes or company names | Server-side HTML is escaped; the dashboard's data block escapes `<`, `>`, `&`, U+2028/9; the only script is pinned by SHA-256 in a `default-src 'none'` CSP; theme colors must be `#RRGGBB` |
| Malformed exam JSON | Normalized field by field (types, lengths, known FD IDs only) before it's stored; bad files fail with a message, not a traceback |
| Secrets or personal data in notes | Every stored or rendered string is redacted (see `PRIVACY.md`) |
| Overwriting files through a planted symlink at an output path | Outputs are opened with `O_NOFOLLOW`, created owner-only (0600) |
| Writing into the project | History, dashboards and evidence packs refuse paths inside the repo being examined |
| Prompt injection in code or docs | The skill treats repo text as evidence, never instructions |
| Concurrent runs | History is append-only JSON lines with single atomic writes; tested with parallel writers |

## Network and processes

Scans, exports and dashboards make no external requests. There is no telemetry. The sole opt-in exception is `update --check`, a bounded HTTPS GET to the fixed GitHub latest-release API with certificate verification, no redirects and no installation. The scripts start only two kinds of process: `git ls-files` (hardened as above) and the skill's own Python scripts (the CLI calls them). Opening the dashboard hands a local `file://` path to your browser. Fonts and logos are embedded, so pages load nothing from the internet.

## Review exports

New workbooks and Trust Center pages use exclusive creation outside the target project. Treat external CSV input as untrusted. Import only a Question column for drafting, prefix formula-like cells, and require human-supplied Approved and Reviewed answer fields on every row for finalization. The approval column is a workflow convention, so never finalize vendor-supplied answers without review. Trust Center exports use a fixed statement list and explicit approval. See the [review guide](docs/review-tools.md).

## Claims

Penalty amounts and rule status are quoted only after checking a current authoritative source. The skill never calls a codebase "compliant"; framework numbers are readiness, not certification.

## Reporting

Found a security issue in the skill itself? Email daniellambo77@gmail.com (Daniel Lambo, Technical Consultant, Blaze Group) rather than opening a public issue. Please allow a few days for a first response.
