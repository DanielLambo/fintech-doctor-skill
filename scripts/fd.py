#!/usr/bin/env python3
"""Fintech Doctor by Blaze: print only the reference text you need.

Loading whole reference files wastes context. This prints just the requested
FD entries and platform sections. Local, stdlib only, read-only.

Usage:
    python3 fd.py FD-03 FD-09                  # those check entries
    python3 fd.py FD-03 --platform stripe,plaid
    python3 fd.py --platform list              # available platform keys
    python3 fd.py --full FD-09                 # include historical leads
    python3 fd.py --recipe FD-16 FD-60         # how to fix, and what closes it
    python3 fd.py --states                     # dated state rules registry
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"
CHECK_FILES = ["money-and-ledger.md", "consumer-and-marketing.md", "aml-and-sanctions.md",
               "partners-and-vendors.md", "credit-and-ai-decisions.md", "security.md",
               "privacy.md", "ai-built-code.md", "hipaa.md", "eu.md"]
ID_RE = re.compile(r"^FD-[HE]?\d{1,2}$")


def entries() -> dict[str, str]:
    out = {}
    for name in CHECK_FILES:
        text = (REF / name).read_text(encoding="utf-8")
        for block in re.split(r"(?m)^(?=### )", text)[1:]:
            m = re.match(r"### (FD-[HE]?\d+) · ", block)
            if m:
                out[m.group(1)] = block.strip()
    return out


def platforms() -> dict[str, str]:
    text = (REF / "platform-playbooks.md").read_text(encoding="utf-8")
    out = {}
    for block in re.split(r"(?m)^(?=## )", text)[1:]:
        key = block.split("\n", 1)[0][3:].strip()
        out[key] = block.strip()
    return out


VERIFY_DROP = ("**Bill:**", "**Playbook:**", "**Penalty:**", "**Fix:**")
LAW_DROP = ("**Bill:**", "**Playbook:**", "**Detect:**", "**Not a finding if:**")


def compact(block: str, stage: str = "verify") -> str:
    """Two-pass loading. verify: header, Detect and guards (enough to confirm or dismiss).
    law: header, Penalty and Fix, fetched only for findings that survived verification."""
    keep = []
    drop = LAW_DROP if stage == "law" else VERIFY_DROP
    for line in block.splitlines():
        if line.startswith(drop):
            continue
        if line.startswith("**Penalty:**"):
            cut = line.find("Historical lead")
            if cut > 0:
                line = line[:cut].rstrip()
            line = re.sub(r"\s*Verify (the )?current [^.]*\.", "", line)
        keep.append(line)
    return "\n".join(keep)


def framework_lines() -> dict[str, str]:
    out = {}
    for line in (REF / "framework-map.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (FD-[HE]?\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
        if m:
            labels = ("PCI DSS ", "SOC 2 ", "Safeguards ", "")
            parts = [l + v.strip() for l, v in zip(labels, m.groups()[1:]) if v.strip() != "—"]
            out[m.group(1)] = " · ".join(parts)
    return out


def sections(name: str) -> dict[str, str]:
    text = (REF / name).read_text(encoding="utf-8")
    return {b.split("\n", 1)[0][3:].strip(): b.strip() for b in re.split(r"(?m)^(?=## )", text)[1:]}


def normalize(fid: str) -> str:
    fid = fid.upper().strip(",")
    m = re.match(r"^FD-(H?)(\d+)$", fid)
    if m and not m.group(1):
        fid = f"FD-{int(m.group(2)):02d}"
    return fid


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--platform", default="")
    ap.add_argument("--full", action="store_true", help="keep historical leads, Bill and Playbook lines")
    ap.add_argument("--law", action="store_true", help="print law and fix (Penalty, Fix) for confirmed findings instead of Detect/guards")
    ap.add_argument("--maps", action="store_true", help="add PCI DSS / SOC 2 / Safeguards mapping")
    ap.add_argument("--recipe", nargs="+", default=[], metavar="ID", help="fix recipes for these checks")
    ap.add_argument("--states", action="store_true", help="print the dated state rules registry")
    a = ap.parse_args()
    if not (a.ids or a.platform or a.recipe or a.states):
        ap.error("give FD ids, --platform, --recipe or --states")
    status = 0
    ents = entries()
    maps = framework_lines()
    for raw in a.ids:
        fid = normalize(raw)
        if not ID_RE.match(fid) or fid not in ents:
            print(f"[unknown check {raw}]", file=sys.stderr)
            status = 2
            continue
        block = ents[fid] if a.full else compact(ents[fid], "law" if a.law else "verify")
        fw = maps.get(fid)
        if fw and (a.maps or a.full):
            block += f"\n**Maps to:** {fw}"
        print(block + "\n")
    if a.platform:
        plats = platforms()
        if a.platform == "list":
            print(" ".join(k for k in plats if k != "handoffs"))
            return status
        for key in [k.strip().lower() for k in a.platform.split(",") if k.strip()]:
            if key not in plats:
                print(f"[unknown platform {key}]", file=sys.stderr)
                status = 2
                continue
            print(plats[key] + "\n")
    if a.recipe:
        recs = sections("recipes.md")
        for raw in a.recipe:
            fid = normalize(raw)
            if fid in recs:
                print(recs[fid] + "\n")
            elif fid in ents:
                # No hand-written recipe: derive one from the entry so "how do I fix" always has an answer.
                blk = ents[fid]
                fix = re.search(r"^\*\*Fix:\*\* (.+)$", blk, re.M)
                guard = re.search(r"^\*\*Not a finding if:\*\* (.+)$", blk, re.M)
                print(f"## {fid}\n{fix.group(1) if fix else 'See the entry.'}\n**Done when:** {guard.group(1) if guard else 'the Detect condition no longer holds.'}\n")
            else:
                print(f"[unknown check {raw}]", file=sys.stderr)
                status = 2
    if a.states:
        print((REF / "state-rules.md").read_text(encoding="utf-8"))
    return status


if __name__ == "__main__":
    sys.exit(main())
