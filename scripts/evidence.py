#!/usr/bin/env python3
"""Fintech Doctor: build an evidence pack for a sponsor-bank review.

Writes an evidence index plus editable policy drafts, pre-filled from the latest
recorded exam, scan results and decisions. Output goes to a folder OUTSIDE the
project. Drafts are starting points to review with counsel, not finished policies.

Usage:
    evidence.py <repo> --out <folder> [--company "Acme Pay"] [--owner "Name, title"]

Run `progress.py record <repo> --exam exam.json` first so verified findings and
evidence are included; without it the pack uses scan results only.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"fde_{name}", HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


core = _load("fdcore")
progress = _load("progress")

DATA_TYPES = {"PII (gov IDs)": "government IDs and dates of birth", "bank data": "bank account data", "cards": "payment card data (tokenized)",
              "stored balances": "customer balances", "money movement": "payment and transfer records", "lending/credit": "credit and eligibility data",
              "health data": "health information"}
VENDORS = {"stripe": "Stripe", "plaid": "Plaid", "supabase": "Supabase", "cloudflare": "Cloudflare", "vercel-nextjs": "Vercel",
           "firebase": "Firebase", "aws": "AWS", "baas": "Sponsor bank / BaaS", "kyc": "KYC/sanctions vendor", "messaging": "Messaging provider",
           "llm": "AI model provider", "observability": "Analytics / error tracking", "auth": "Authentication provider"}


def fill(text: str, values: dict) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), text)


def build(root: Path, out: Path, company: str, owner: str) -> list[Path]:
    store = progress.store_for(root)
    hist = progress.read_jsonl(store)
    snap = hist[-1] if hist else progress.snapshot(root, None, None, "")
    decisions = core.active_decisions(progress.read_jsonl(store.with_suffix(".decisions.jsonl")))
    cat = core.catalog()
    today = date.today().isoformat()

    rows, gaps_by_fd = [], {}
    fw = core.frameworks()
    short = lambda fd: "; ".join(x for x in (("PCI " + fw[fd]["pci"]) if fw.get(fd, {}).get("pci") else "", ("SOC 2 " + fw[fd]["soc2"]) if fw.get(fd, {}).get("soc2") else "") if x) or "—"
    for area in core.evidence_areas():
        for fd in area["controls"]:
            st, ev = core.control_status(fd, snap, decisions)
            rows.append((area["area"], fd, cat[fd]["control"], core.STATUS_LABEL[st], ev or "", (decisions.get(fd) or {}).get("owner", "")))
            if st in ("gap", "expired", "lead"):
                gaps_by_fd[fd] = cat[fd]["check"]

    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    (out / "policies").mkdir(exist_ok=True)
    written = []

    idx = [f"# {company} evidence index", "",
           f"Prepared {today} by Fintech Doctor from {len(hist)} recorded exam(s). Grouped by the areas sponsor-bank due diligence covers (Interagency Guidance on Third-Party Relationships, June 2023). "
           "Statuses: In place (verified) has a checked location; Seen in code is a keyword match that still needs confirming; Needs evidence means supply a document or code.", ""]
    if core.coverage_warning(snap):
        idx += [core.coverage_warning(snap), ""]
    current = None
    for area, fd, control, label, ev, own in rows:
        if area != current:
            idx += ["", f"## {area}", "", "| Control | Check | Maps to | Status | Evidence | Owner |", "|---|---|---|---|---|---|"]
            current = area
        idx.append(f"| {core.md_cell(control)} | {fd} | {short(fd)} | {label} | {core.md_cell(ev)} | {core.md_cell(own)} |")
    idx += ["", "## Framework readiness", "", "Controls this tool can check in code, with evidence from recorded exams. Readiness, not certification.", "",
            "| Framework | Evidenced | Gaps | Who attests |", "|---|---|---|---|"]
    for f in core.framework_readiness(snap, decisions, cat):
        idx.append(f"| {f['name']}{'' if f['applies'] else ' (probably not in scope)'} | {f['good']} of {f['total']} | {f['gaps']} | {f['attest']} |")
    if decisions:
        idx += ["", "## Decisions on record", "", "| Check | Decision | Owner | Until | Reason |", "|---|---|---|---|---|"]
        for fd, d in sorted(decisions.items()):
            idx.append(f"| {fd} {cat.get(fd, {}).get('control', '')} | {core.DECISIONS[d['status']]}{' (expired)' if d.get('expired') else ''} | {core.md_cell(d.get('owner'))} | {core.md_cell(d.get('until'))} | {core.md_cell(d.get('reason'))} |")
    idx += ["", "*Engineering evidence only. Not a legal opinion or a certification.*"]
    p = out / "INDEX.md"
    core.write_private(p, "\n".join(idx) + "\n")
    written.append(p)

    platforms = snap.get("platforms", [])
    vendors = [VENDORS[p] for p in platforms if p in VENDORS]
    controls = [f"- {cat[fd]['control']} ({fd}): {ev}" for _, fd, _, label, ev, _ in rows if label.startswith("In place") and ev]
    seen = [f"- {cat[fd]['control']} ({fd}): {ev} (keyword match; confirm before relying on it)" for _, fd, _, label, ev, _ in rows if label.startswith("Seen") and ev]
    values = {
        "company": company, "date": today, "owner": owner or "____ (name and title)",
        "platforms": ", ".join(platforms) or "____", "vendors": ", ".join(vendors) or "____",
        "data_types": ", ".join(DATA_TYPES[s] for s in snap.get("signals", []) if s in DATA_TYPES) or "____",
        "controls": ("\n".join(dict.fromkeys(controls)) or "- None verified yet.") + ("\n\nDetected in code but not yet verified:\n" + "\n".join(dict.fromkeys(seen)) if seen else ""),
        "gaps": "\n".join(f"- {fd}: {c}" for fd, c in sorted(gaps_by_fd.items())) or "- None open in the latest exam.",
        "kyc_vendors": ", ".join(v for v in vendors if "KYC" in v) or "____ (name the KYC/CIP vendor)",
        "bank_split": "____ (list what the bank performs vs. what we perform: KYC, screening, monitoring, SARs, disputes)",
        "vendor_rows": "\n".join(f"| {v} | ____ | ____ | ____ | ____ | ____ |" for v in vendors) or "| ____ | | | | | |",
    }
    for tpl in sorted(TEMPLATES.glob("*.md")):
        p = out / "policies" / tpl.name
        core.write_private(p, fill(tpl.read_text(encoding="utf-8"), values))
        written.append(p)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root")
    ap.add_argument("--out", required=True)
    ap.add_argument("--company", default="")
    ap.add_argument("--owner", default="")
    a = ap.parse_args()
    root, out = Path(a.root).resolve(), Path(a.out).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    if out == root or root in out.parents:
        print("refusing to write the evidence pack inside the project; pick another folder", file=sys.stderr)
        return 2
    for p in build(root, out, a.company or root.name, a.owner):
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
