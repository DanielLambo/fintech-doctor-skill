# Review tools

Use the installed `fintech-doctor` command, or replace it with `python3 /path/to/fintech-doctor/scripts/fdcli.py`. The examples assume a project in `./wallet` and a separate, private `./review` directory. Use a **new output filename** for every export. These commands create owner-only files and refuse existing destinations, symlinks and destinations inside the project.

The CSV files are UTF-8. Open them as text columns. Fintech Doctor prefixes formula-like values with an apostrophe and redacts common sensitive patterns. Review the result before sharing. Human approval is a review step, not a digital signature.

## ACH fraud monitoring

```sh
fintech-doctor ach ./wallet --out ./review/ach.csv
```

Use this FD-66 checklist to prepare a discussion with a bank partner. First identify your role, payment flows and applicable rules. Then trace a sample transfer through authentication, monitoring, velocity limits, beneficiary changes and escalation. Document who reviewed the monitoring process, what changed, and when to revisit it.

Each row includes a review prompt and, where available, a possible file and line. A match can be an unused helper or comment. An empty location may mean the bank operates the control externally. Obtain actual operating evidence, such as a dated review log or a redacted escalation record. Confirm current applicability and timing with your bank and the [Nacha Operating Rules](https://www.nacha.org/rules).

## DORA provider inventory

```sh
fintech-doctor dora ./wallet --out ./review/providers.csv
```

This FD-E5 worksheet helps start the inventory for a DORA review. It looks for common vendors in source, configuration and documentation. A reference to an SDK does not prove a contractual relationship. Add providers visible only in procurement or cloud accounts and remove false matches. Split rows by entity, service and agreement where appropriate. Confirm provider identifiers, critical functions, subcontracting, data locations and exit arrangements with the contract owner.

Check scope against [Regulation (EU) 2022/2554, Article 28](https://eur-lex.europa.eu/eli/reg/2022/2554/oj/eng). Use the current [official register templates](https://eur-lex.europa.eu/eli/reg_impl/2024/2956/oj/eng) and competent authority instructions for reporting. This CSV omits regulatory tables and validation rules. Do not submit it as a filing.

Both worksheets scan the current project using the scanner's file limits. They exclude test paths, `.env` files and `.gitignore` from matches. A skipped entry or no eligible files produces an **incomplete draft** and exit code 2. Inspect `fintech-doctor scan ./wallet --verbose`. Complete coverage refers only to eligible inputs. Neither worksheet determines legal compliance.

## Bank questionnaires

1. Prepare a UTF-8 CSV with a unique `Question` header. For a first run, use [the example questions](../examples/questions.csv). Only the question text is imported into a new draft. Preserve your original workbook separately.
2. Create the internal draft. The tool uses the latest recorded snapshot, or runs a local scan if there is none. Check the source date. Record a fresh exam if the project changed. Incomplete or unknown coverage produces a draft with warnings and exit code 2.
3. Review every suggestion and evidence location. Enter a **Reviewed answer** and set **Approved** to **Yes** for each row you authorize. Save the reviewed CSV separately.
4. Run the final export. Any missing answer or approval blocks the whole export. Only the redacted question and reviewed answer are exported. Inspect the final file before sending it yourself.

```sh
fintech-doctor questionnaire ./wallet --input ./examples/questions.csv --out ./review/draft.csv
# After a human reviews the draft and saves reviewed.csv
fintech-doctor questionnaire ./wallet --input ./review/reviewed.csv --finalize --out ./review/answers.csv
```

Match confidence measures how the question maps to a control. An explicit FD ID takes priority. Keyword matches are weaker, especially when several topics appear. No confidence label establishes that a safeguard works. Unmapped questions require manual research. Risk acceptance alone cannot prove a control is in place.

Limit inputs to 800 KB, 2,000 rows and 4,000 characters per question or answer. Use the finalization command only with your own reviewed file. Never treat a third party's prefilled approval column as permission.

## Trust Center

Start with a text preview. Select only statements your organization can substantiate and policies it has approved for disclosure. Draft policies from the evidence pack need separate review. Replace the fictional selections below with your own.

```sh
fintech-doctor trust ./wallet --company "Example Pay" --practice access --policy privacy --framework soc2
# After approving the exact preview
fintech-doctor trust ./wallet --company "Example Pay" --practice access --policy privacy --framework soc2 --approve --out ./review/trust.html
```

Use `trust --help` to see the fixed choices. Repeat `--practice`, `--policy` and `--framework` as needed. The optional `--assessment` includes only the latest internal exam date and requires complete coverage and a recorded exam. The page names a team for inquiries. It contains no contact addresses, findings, internal paths, decisions, policy files, remote resources or certification badges. It is a standalone HTML file. Export does not host, publish or send it.

## Dashboard and decisions

![Demo dashboard showing open findings and review deadlines](priority-queue.png)

The overview separates open legal and pre-launch findings from accepted risks due for review. Choose 7, 14 or 30 days, including today and the final day. The queue uses the local date when the page was generated. Regenerate an old dashboard to refresh deadlines. Expired decisions return to review on the day after their deadline. An invalid saved deadline cannot keep a risk accepted.

Select a priority to filter findings or decisions. In Findings, use the filter chips, clear all, and sort by severity, owner or deadline. On a phone, select a row to reach the detail view and use **Back to list** to return to that row.

Default report names include a stable identifier derived from the resolved project directory. Regenerating a legacy default creates a distinct report and preserves the old file. Each explicit `--html` path is still your responsibility. Use unique destinations per client.

## Release check

```sh
fintech-doctor update --check
```

Only this explicit check requests the latest stable release from GitHub. It compares numeric versions, prints release information and leaves the installation alone. A network error returns 1. No automatic check runs during startup or scans.

Before updating a Git installation, review the release notes and check `git status` in the skill directory. Save local work first. For a clean checkout tracking main, `git pull --ff-only` follows development on main, which may be ahead of the latest release. For a pinned installation, use the reviewed release tag instead.
