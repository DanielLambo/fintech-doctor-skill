"""Offline review worksheets and a separately approved public overview."""
from __future__ import annotations

import argparse
import csv
import html
import importlib.util
import io
import os
import re
import stat
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("fd_progress", HERE / "progress.py")
progress = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(progress)
core, scan = progress.core, progress.scan


def clean(value):
    return " ".join(core.term_safe(core.redact(value)).split())


def cell(value):
    # Quoting alone doesn't stop spreadsheet programs from evaluating formulas.
    text = clean(value)
    if text.lstrip(" \ufeff").startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + text
    return text


def csv_text(rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    for row in rows:
        writer.writerow([cell(item) for item in row])
    return output.getvalue()


def save(root, path, text):
    # Only create new files. Resolve parents before testing containment.
    path = path.expanduser().absolute()
    parent = path.parent.resolve()
    if root == parent or root in parent.parents:
        raise ValueError("choose an output outside the examined project")
    if path.is_symlink():
        raise ValueError("refusing a symlink destination")
    data = text.encode("utf-8", errors="replace")
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(parent / path.name, flags, 0o600), "wb") as stream:
        stream.write(data)
    print("Created", clean(path))


# These are evidence prompts, not legal requirements or automatic findings.
ACH = [
    ("Role and scope", r"\b(?:ach|nacha|odfi|rdfi)\b|ach[_-]?(?:payment|debit|credit)",
     "Identify the bank, originator, sender and service providers. Confirm scope and current rules with the bank."),
    ("Account takeover", r"step.?up|re.?auth|\bmfa\b|webauthn|device.?risk",
     "Check authentication on new devices, credential resets and payment release."),
    ("Suspicious transactions", r"fraud.?score|transaction.?monitor|risk.?score|fraud.?rule|anomaly.?detect",
     "Trace an unusual entry to a documented decision, hold or alert before release."),
    ("Velocity and limits", r"velocity|daily.?limit|transfer.?limit|rolling.?limit",
     "Test split amounts and repeated transfers across the configured windows."),
    ("Beneficiary changes", r"(?:payee|beneficiary|recipient|bank.?account).?(?:chang|updat|verif)|cooling.?off",
     "Verify changes independently and test the first payment to a new account."),
    ("Escalation", r"fraud.?ops|alert.?queue|escalat|fraud.?case|incident.?response",
     "Trace an alert to a named reviewer, escalation path and bank notification process."),
    ("Monitoring review", r"(?:rule|fraud|monitoring|risk).?(?:review|tuning|assessment)|backtest",
     "Record the last review, false positives, missed events, remediation owner and next review."),
]

# Provider name is a lead only. Neither a contract nor a critical function can be inferred from an SDK.
VENDORS = [
    ("Stripe", r"\bstripe\b|@stripe/", "Payment processing"),
    ("Plaid", r"\bplaid\b|react-plaid-link", "Bank connectivity"),
    ("AWS", r"aws-sdk|boto3|AWS::|aws_s3|aws_iam|amazonaws\.com", "Cloud infrastructure"),
    ("Google Cloud", r"@google-cloud/|google\.cloud|googleapis\.com", "Cloud infrastructure"),
    ("Azure", r"@azure/|azure\.identity|azure\.com", "Cloud infrastructure"),
    ("Cloudflare", r"wrangler|@cloudflare/|cloudflare:workers", "Edge infrastructure"),
    ("Vercel", r"\bvercel\b", "Hosting"),
    ("Supabase", r"@supabase/|supabase\.", "Database and identity"),
    ("Firebase", r"\bfirebase\b|firestore", "Application backend"),
    ("Persona", r"withpersona|persona-sdk|persona\.com|\bpersona\b", "Identity verification"),
    ("Onfido", r"\bonfido\b", "Identity verification"),
    ("Auth0", r"\bauth0\b", "Access management"),
    ("Sentry", r"@sentry/|sentry_sdk|sentry\.io", "Error monitoring"),
    ("Datadog", r"\bdatadog\b", "Monitoring"),
    ("Twilio", r"\btwilio\b", "Messaging"),
    ("OpenAI", r"\bopenai\b", "AI processing"),
    ("Anthropic", r"\banthropic\b", "AI processing"),
]


def locations(root, prompts):
    patterns = [(name, re.compile(pattern, re.I)) for name, pattern, _ in prompts]
    coverage = {"examined": 0, "scanned_files": 0, "excluded_files": 0, "excluded_directories": 0, "skipped": []}
    found = {}
    for path, ext, text in scan.iter_files(root, coverage):
        rel = path.relative_to(root).as_posix()
        if scan.is_test(rel) or ext == ".env" or path.name == ".gitignore":
            continue
        coverage["examined"] += 1
        # Prefer a code or configuration reference to prose, then sort by path.
        for name, pattern in patterns:
            match = pattern.search(text)
            if match:
                rank = (ext in {".md", ".mdx"}, rel, text.count("\n", 0, match.start()) + 1)
                if name not in found or rank < found[name]:
                    found[name] = rank
    refs = {key: f"{path}:{line}" for key, (_, path, line) in found.items()}
    return refs, coverage


def worksheet(root, kind):
    refs, coverage = locations(root, ACH if kind == "ach" else VENDORS)
    missed = len(coverage["skipped"])
    complete = coverage["examined"] > 0 and not missed
    scope = "No skipped entries" if complete else f"Incomplete scan ({missed} skipped)"
    scope += f" · {coverage['examined']} eligible files"
    if kind == "ach":
        rows = [["FD-66 review area", "Scanner lead", "Location", "Manual verification", "Owner",
                 "Reviewed on", "Decision", "Next review", "Coverage", "Reference to verify"]]
        for name, _, prompt in ACH:
            rows.append([name, "Possible evidence" if name in refs else "Needs evidence", refs.get(name),
                         prompt, "", "", "", "", scope, "https://www.nacha.org/rules"])
        print("ACH review draft. Confirm applicability and current rules with your bank. Matches are unverified.")
    else:
        rows = [["Possible provider", "Possible ICT service", "Location", "Review status", "Financial entity",
                 "Provider legal name", "Identifier type", "Identifier", "Contract reference", "Start date",
                 "End date", "Service country", "Data locations", "Subcontractors", "Supported function",
                 "Critical or important", "Rationale", "Exit plan", "Owner", "Last review", "Coverage"]]
        for name, _, function in VENDORS:
            if name in refs:
                rows.append([name, function, refs[name], "Confirm relationship"] + [""] * (len(rows[0]) - 5) + [scope])
        # Manual inventory is always required, even with zero detectable providers.
        rows.append(["", "", "", "Add off-repo providers"] + [""] * (len(rows[0]) - 5) + [scope])
        print(f"{len(refs)} possible providers. FD-E5 working inventory only. Verify contracts and "
              "complete the applicable official DORA templates separately.")
    if not complete:
        print(scope + ". Inspect scan --verbose before relying on this worksheet.", file=sys.stderr)
    return csv_text(rows), 0 if complete else 2


# Exact FD references take precedence. Topic mapping is a suggestion, never a yes/no verdict.
TOPICS = {
    "FD-01": r"double.entry|\bledger\b",
    "FD-02": r"reconcil",
    "FD-06": r"sanctions?|\bofac\b",
    "FD-07": r"\b(?:kyc|aml)\b|identity verification",
    "FD-12": r"vendor|third.party|exit plan",
    "FD-18": r"webhooks?",
    "FD-20": r"encrypt|at rest|in transit|sensitive data",
    "FD-21": r"redact|\bllms?\b",
    "FD-22": r"audit (?:log|trail)",
    "FD-32": r"incident response|security program|security polic",
    "FD-34": r"access control|authori[sz]ation|least privilege",
    "FD-35": r"secrets?|api keys?",
    "FD-38": r"\b(?:mfa|2fa)\b|multi.factor|two.factor",
    "FD-39": r"backups?|recovery|restore",
    "FD-58": r"privacy (?:notice|polic)",
    "FD-64": r"retention|delet",
    "FD-66": r"fraud|takeover",
}


CSV_LIMIT = 800_000


def questions(path):
    if path.is_symlink():
        raise ValueError("refusing a symlink input")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("expected a regular CSV file")
        data = stream.read(CSV_LIMIT + 1)
    if len(data) > CSV_LIMIT:
        raise ValueError("CSV exceeds 800 KB")
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = [col.strip().lower() for col in next(reader, [])]
    if "question" not in header or len(set(header)) != len(header):
        raise ValueError("CSV needs a Question column and unique headers")
    rows = []
    for values in reader:
        if not values:
            continue
        if len(values) != len(header):
            raise ValueError(f"wrong number of columns near line {reader.line_num}")
        row = dict(zip(header, values))
        if len(rows) >= 2000 or len(row["question"]) > 4000 or len(row.get("reviewed answer", "")) > 4000:
            raise ValueError("limit each batch to 2000 rows and each question or answer to 4000 characters")
        if not clean(row["question"]):
            raise ValueError(f"empty question near line {reader.line_num}")
        rows.append(row)
    if not rows:
        raise ValueError("empty questionnaire")
    return rows


def suggest(question, snap, catalog):
    explicit = set(re.findall(r"\bFD-[EH]?[0-9]{1,2}\b", question.upper()))
    ids = sorted(explicit or {fd for fd, pattern in TOPICS.items() if re.search(pattern, question, re.I)})
    if not ids or len(ids) > 6 or any(fd not in catalog for fd in ids):
        return ["", "Manual review needed. No reliable control match.", "Unmapped", ""]
    suggestions, refs = [], []
    for fd in ids:
        status, where = core.control_status(fd, snap, {})
        if status == "verified" and where:
            message = "Our latest internal exam recorded supporting evidence. Confirm its scope before answering."
        elif status == "gap":
            message = "Our latest internal exam identified a gap. Confirm remediation status with the owner."
        elif status == "seen":
            message = "We found a possible safeguard in code. Its operational use needs confirmation."
        else:
            message = "We cannot confirm this from the available evidence. Request a current record from the owner."
            where = ", ".join(snap.get("candidate_locs", {}).get(fd, [])[:2])
        suggestions.append(f"{fd} {catalog[fd]['control']}. {message}")
        if where:
            refs.append(f"{fd} {where[:500]}")
    confidence = "High (explicit ID)" if explicit else ("Low (multiple topics)" if len(ids) > 1 else "Medium (keyword only)")
    return [", ".join(ids), " ".join(suggestions), confidence, " | ".join(refs)]


def questionnaire(root, args):
    source = questions(args.input)
    if args.finalize:
        rows = [["Question", "Answer"]]
        for index, row in enumerate(source, 1):
            answer = clean(row.get("reviewed answer", ""))
            if not answer or row.get("approved", "").strip().lower() != "yes":
                raise ValueError(f"question {index} needs a Reviewed answer and Approved=yes")
            rows.append([row["question"], answer])
        return csv_text(rows), 0
    hist = progress.read_jsonl(progress.store_for(root))
    snap = hist[-1] if hist else progress.snapshot(root, None, None, "")
    warning = core.coverage_warning(snap)
    origin = ("Recorded exam" if "open" in snap else "Scan only") + " " + snap["ts"][:10]
    catalog = core.catalog()
    rows = [["Question", "Controls", "Suggested response for review", "Match confidence",
             "Internal evidence", "Source", "Coverage", "Reviewed answer", "Approved"]]
    for row in source:
        question = clean(row["question"])
        rows.append([question, *suggest(question, snap, catalog), origin, warning or "Complete", "", "No"])
    draft = csv_text(rows)
    if len(draft.encode("utf-8", errors="replace")) > CSV_LIMIT:
        raise ValueError("draft exceeds 800 KB. Split the questionnaire into smaller batches")
    print("Internal draft. Review every answer before sharing.")
    if warning:
        print(warning, file=sys.stderr)
    return draft, 2 if warning else 0


# Public content is a closed vocabulary. No repo text, logo, locations, exam
# descriptions, draft policy text, user names or decisions enter this page.
PRACTICES = {
    "access": "We review access to sensitive systems.",
    "encryption": "We encrypt sensitive data in storage and in transit.",
    "recovery": "We test recovery from backups.",
    "incidents": "We maintain an incident response process.",
    "vendors": "We assess third-party service providers.",
    "monitoring": "We monitor payment activity for signs of fraud.",
}
POLICIES = {
    "security": "Information security", "privacy": "Privacy", "retention": "Data retention",
    "incidents": "Incident response", "continuity": "Business continuity", "access": "Access control",
}
FRAMEWORKS = {"soc2": "SOC 2", "pci": "PCI DSS", "dora": "DORA"}
CONTACTS = {"security": "Security team", "support": "Customer support", "privacy": "Privacy team"}


def public_sections(root, args):
    company = args.company.strip()
    if (not re.fullmatch(r"[\w][\w &'.,()–-]{0,69}", company)
            or company != clean(company) or re.search(r"certified|compliant|attested", company, re.I)):
        raise ValueError("use a short public company name without paths, contact data or claims")
    sections = []
    if args.assessment:
        hist = progress.read_jsonl(progress.store_for(root))
        if not hist or "open" not in hist[-1] or core.coverage_warning(hist[-1]):
            raise ValueError("assessment date requires a complete, recorded exam as the latest snapshot")
        day = core.review_date(hist[-1]["ts"][:10])
        sections.append(("Last internal assessment", [day.isoformat()]))
    for name, choices, keys in (("Security practices", PRACTICES, args.practice),
                                ("Policies available on request", POLICIES, args.policy),
                                ("Frameworks used for internal review", FRAMEWORKS, args.framework)):
        if keys:
            sections.append((name, [choices[k] for k in dict.fromkeys(keys)]))
    if not sections:
        raise ValueError("select a practice, policy, framework or assessment date to review")
    sections.append(("Questions", [f"Ask for our {CONTACTS[args.contact]} through your usual company contact."]))
    return company, sections


def trust_page(company, sections):
    title = html.escape(company)
    parts = [f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title} · Security and trust</title>
<style>
body{{background:#f8f6ee;color:#20362c;font:16px/1.6 system-ui,sans-serif;margin:0}}
main{{max-width:760px;margin:auto;padding:6vw;overflow-wrap:anywhere}}
header{{border-top:3px solid;padding-top:16px;font-weight:600}}
h1,h2{{font-family:Georgia,serif;line-height:1.15}}h1{{font-size:clamp(34px,6vw,60px)}}
section{{border-top:1px solid #c7cec4;padding:14px 0;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(225px,100%),1fr))}}
h2{{font-size:21px;margin:8px 0}}ul{{padding:0 0 0 20px;margin:6px 0}}li{{margin-bottom:8px}}
footer{{border-top:1px solid;padding-top:16px;font-size:14px;color:#43564c}}
</style></head><body><main><header>{title}</header><h1>Security and trust</h1>"""]
    for heading, entries in sections:
        items = "".join(f"<li>{html.escape(item)}</li>" for item in entries)
        parts.append(f"<section><h2>{html.escape(heading)}</h2><ul>{items}</ul></section>")
    parts.append("<footer>Company-provided statements. This overview provides no independent assurance "
                 "or certification. Prepared with Fintech Doctor by Blaze.</footer></main></body></html>")
    return "\n".join(parts)


def trust(root, args):
    company, sections = public_sections(root, args)
    if not args.approve:
        print(f"Private preview for {company}")
        for title, entries in sections:
            print(title)
            for entry in entries:
                print("  -", entry)
        print("Confirm these statements and permission to share. Repeat with --approve --out FILE to export.")
        return 2 if args.out else 0
    if not args.out:
        raise ValueError("--approve requires --out FILE")
    save(root, args.out, trust_page(company, sections))
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog="fintech-doctor")
    commands = parser.add_subparsers(dest="kind", required=True)
    for name, purpose in (
        ("ach", "Create an ACH fraud-monitoring evidence checklist."),
        ("dora", "Draft a vendor inventory for DORA review. This is not a regulatory filing."),
        ("questionnaire", "Draft a private CSV or export human-reviewed answers only."),
        ("trust", "Preview public statements locally. Approve explicitly before export."),
    ):
        sub = commands.add_parser(name, description=purpose, allow_abbrev=False)
        sub.add_argument("repo", nargs="?", type=Path, default=Path.cwd())
        sub.add_argument("--out", required=name != "trust", type=Path, help="new file outside the project")
        if name == "questionnaire":
            sub.add_argument("--input", required=True, type=Path, help="UTF-8 CSV with a Question column")
            sub.add_argument("--finalize", action="store_true",
                             help="export reviewed answers only when every row has Approved=yes")
        if name == "trust":
            sub.add_argument("--company", required=True, help="public organization name")
            sub.add_argument("--practice", action="append", choices=PRACTICES, help="repeat for each verified practice")
            sub.add_argument("--policy", action="append", choices=POLICIES, help="repeat for each approved policy")
            sub.add_argument("--framework", action="append", choices=FRAMEWORKS)
            sub.add_argument("--assessment", action="store_true", help="include latest internal exam date")
            sub.add_argument("--contact", choices=CONTACTS, default="security")
            sub.add_argument("--approve", action="store_true", help="attest to the selected public statements")
    args = parser.parse_args(argv)
    try:
        root = args.repo.expanduser().resolve()
        if not root.is_dir():
            raise ValueError("expected a project directory")
        if args.kind == "trust":
            return trust(root, args)
        if args.kind == "questionnaire":
            text, status = questionnaire(root, args)
        else:
            text, status = worksheet(root, args.kind)
        save(root, args.out, text)
        return status
    except FileExistsError:
        print("Refusing to overwrite an existing file. Choose a new output path.", file=sys.stderr)
    except (OSError, UnicodeError, csv.Error, RuntimeError):
        print("Check file permissions, CSV format and UTF-8 encoding.", file=sys.stderr)
    except ValueError as exc:
        print(clean(exc), file=sys.stderr)
    return 1
