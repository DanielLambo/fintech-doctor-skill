"""Fintech Doctor shared helpers: catalog, recipes, evidence map, decisions.

Local, stdlib only. Imported by progress.py and evidence.py.
"""
from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"
TIERS = ["red", "orange", "yellow", "green"]
TIER_LABEL = {"red": "Legal review", "orange": "Before launch", "yellow": "Money risk", "green": "Tidy up"}
RULES = [
    ("Rule 1", "Your ledger is a promise"),
    ("Rule 2", "Every marketing claim is a legal claim"),
    ("Rule 3", "Your partner's problem is your problem"),
    ("Rule 4", "AML has to grow as fast as signups"),
    ("Rule 5", "Never trap a customer"),
    ("Rule 6", "The boring stuff that blocks your launch"),
    ("Rule 7", "If a machine decides, you have to explain it"),
    ("Other", "Security, privacy and AI-built code"),
]
PREMORTEM = [
    "Balances match the bank's records", "Marketing claims have data behind them",
    "Survives a sponsor-bank consent order", "Alert capacity grows with signups",
    "Every dispute starts a clock", "Data exports are controlled and logged",
    "Licensed or covered in every state", "Automated decisions can be explained",
    "Customers get their money back in a shutdown", "Someone owns system disagreements",
]
DECISIONS = {"accepted": "Accepted risk", "na": "Not applicable", "closed": "Closed", "reopen": "Reopened"}


def catalog() -> dict[str, dict]:
    out = {}
    text = (REF / "catalog.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^\| (FD-[HE]?\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| [^|]+ \| ([^|]+) \|", text, re.M):
        rule = m.group(5).strip()
        tier = m.group(4)
        out[m.group(1)] = {
            "check": m.group(2).strip(), "control": m.group(3).strip(),
            "tier": next((t for t, e in zip(TIERS, "🔴🟠🟡🟢") if e in tier), "green"),
            "rule": rule.split(" · ")[0] if rule.startswith("Rule") else "Other",
        }
    return out


def frameworks() -> dict[str, dict]:
    """FD -> {"pci", "soc2", "glba", "other"} from framework-map.md."""
    out = {}
    for m in re.finditer(r"^\| (FD-[HE]?\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", (REF / "framework-map.md").read_text(encoding="utf-8"), re.M):
        vals = [v.strip() for v in m.groups()[1:]]
        out[m.group(1)] = {k: ("" if v == "—" else v) for k, v in zip(("pci", "soc2", "glba", "other"), vals)}
    return out


def framework_line(fd: str, fw: dict | None = None, standards_only: bool = False) -> str:
    f = (fw or frameworks()).get(fd)
    if not f:
        return ""
    parts = []
    if f["pci"]:
        parts.append(f"PCI DSS {f['pci']}")
    if f["soc2"]:
        parts.append(f"SOC 2 {f['soc2']}")
    if f["glba"]:
        parts.append(f"Safeguards {f['glba']}")
    if f["other"] and not standards_only:
        parts.append(f["other"])
    return " · ".join(parts)


FRAMEWORKS = (
    ("pci", "PCI DSS v4.0.1", "Only a Qualified Security Assessor or your SAQ attests PCI compliance.",
     {"cards"}),
    ("soc2", "SOC 2", "Only a licensed CPA firm issues a SOC 2 report.", None),
    ("glba", "GLBA Safeguards Rule", "The FTC or your sponsor bank decides whether the Safeguards program is adequate.",
     {"money movement", "stored balances", "bank data", "lending/credit", "investing/crypto"}),
)


def framework_readiness(snap: dict, decisions: dict, cat: dict | None = None) -> list[dict]:
    """Per framework: how many of the controls this tool can check have evidence.
    Readiness against requirements we can see in code, never a compliance attestation."""
    cat = cat or catalog()
    fw = frameworks()
    signals = set(snap.get("signals") or [])
    out = []
    for key, name, attest, needs in FRAMEWORKS:
        applies = needs is None or bool(signals & needs)
        ids = [fd for fd in cat if not fd.startswith(("FD-H", "FD-E")) and fw.get(fd, {}).get(key)]
        rows = []
        for fd in ids:
            st, ev = control_status(fd, snap, decisions)
            rows.append({"fd": fd, "control": cat[fd]["control"], "ref": fw[fd][key], "status": st})
        good = sum(r["status"] in ("verified", "closed", "na") for r in rows)
        gaps = sum(r["status"] in ("gap", "expired") for r in rows)
        out.append({"key": key, "name": name, "attest": attest, "applies": applies, "good": good,
                    "gaps": gaps, "total": len(rows), "pct": round(100 * good / len(rows)) if rows else 0, "rows": rows})
    return out


def recipes() -> dict[str, dict]:
    text = (REF / "recipes.md").read_text(encoding="utf-8")
    out = {}
    for block in re.split(r"(?m)^(?=## )", text)[1:]:
        head, _, body = block.partition("\n")
        fid = head[3:].strip()
        done = ""
        m = re.search(r"\*\*Done when:\*\*\s*(.+)", body)
        if m:
            done = m.group(1).strip()
            body = body[:m.start()]
        out[fid] = {"steps": body.strip(), "done": done}
    return out


def evidence_areas() -> list[dict]:
    text = (REF / "evidence-map.md").read_text(encoding="utf-8")
    areas = []
    for m in re.finditer(r"^\| ([^|]+) \| (FD[^|]+) \| ([^|]+) \| ([^|]+) \|", text, re.M):
        areas.append({"area": m.group(1).strip(), "controls": re.findall(r"FD-[HE]?\d+", m.group(2)),
                      "asks": m.group(3).strip(), "policies": re.findall(r"`([^`]+)`", m.group(4))})
    return areas


def review_date(value: str) -> date:
    # Older Python versions do not accept compact ISO dates. Some stored
    # decisions were written by newer versions which do.
    if not isinstance(value, str):
        raise ValueError("invalid review date")
    if re.fullmatch(r"[0-9]{8}", value):
        value = f"{value[:4]}-{value[4:6]}-{value[6:]}"
    # Python 3.11+ also accepted ISO week dates on input.
    week = re.fullmatch(r"([0-9]{4})-?W([0-9]{2})(?:-?([1-7]))?", value)
    if week:
        return date.fromisocalendar(int(week[1]), int(week[2]), int(week[3] or 1))
    return date.fromisoformat(value)


def coverage_warning(snapshot: dict) -> str:
    if snapshot.get("coverage_complete") is True:
        return ""
    if snapshot.get("coverage_complete") is None:
        return "Coverage unknown for this older snapshot. Run a fresh scan."
    count = snapshot.get("skipped_count", "unknown")
    return (f"Incomplete scan · {snapshot.get('files', 0)} files scanned · skipped entries: {count}. "
            "Run fintech-doctor scan <repo> --verbose to inspect skipped paths. "
            "Resolve unreadable files or narrow the target, then record a new exam.")


def active_decisions(decisions: list[dict], today: date | None = None) -> dict[str, dict]:
    """Latest decision per check; 'reopen' clears it; expired accepted risks are flagged."""
    today = today or date.today()
    out: dict[str, dict] = {}
    for d in decisions:
        if d.get("status") == "reopen":
            out.pop(d["fd"], None)
        else:
            out[d["fd"]] = dict(d)
    for d in out.values():
        until = d.get("until")
        d["expired"] = False
        if until is not None and until != "":
            try:
                deadline = review_date(until)
            except ValueError:
                # An unreadable date must never silently extend a decision.
                d.update(expired=True, until="Invalid date")
            else:
                d.update(until=deadline.isoformat(), expired=deadline < today)
    return out


def control_status(fd: str, snap: dict, decisions: dict[str, dict]) -> tuple[str, str]:
    """(status, evidence) for one control in one snapshot."""
    d = decisions.get(fd)
    if d and not d.get("expired"):
        return d["status"], d.get("reason", "")
    if d and d.get("expired"):
        return "expired", f"decision expired {d.get('until')}"
    detail = {x["fd"]: x for x in snap.get("detail", [])}
    if fd in detail:
        where = detail[fd].get("where") or []
        return "gap", ", ".join(where[:2])
    healthy = [h for h in snap.get("healthy", []) if h.get("fd") == fd]
    if healthy:
        return "verified", healthy[0].get("where", "")
    locs = snap.get("safeguard_locs", {})
    if fd in locs:
        return "seen", locs[fd]
    if fd in snap.get("candidates", {}):
        return ("checked" if "open" in snap else "lead"), ""
    return "unknown", ""


STATUS_LABEL = {
    "gap": "Gap", "lead": "Scan lead", "checked": "Checked", "verified": "In place (verified)",
    "seen": "Seen in code", "accepted": "Accepted risk", "expired": "Decision expired",
    "na": "Not applicable", "closed": "Closed", "unknown": "Needs evidence",
}


# --------------------------------------------------------------------------
# Privacy: nothing Fintech Doctor stores or renders may carry secrets or
# personal data. Free text (problems, notes, reasons) passes through redact()
# before it is written to history, a dashboard, a report or an evidence pack.
# --------------------------------------------------------------------------
_REDACT = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), "[private key]"),
    (re.compile(r"\b[a-z][a-z0-9+.-]{1,15}://[^\s/:@]+:[^\s/@]+@", re.I), "[url with credentials]@"),
    (re.compile(r"\bhttps://hooks\.slack\.com/services/\S+"), "[webhook url]"),
    (re.compile(r"\b(sk|rk|pk)_(live|test)_[A-Za-z0-9]{8,}", re.I), "[api key]"),
    (re.compile(r"\bwhsec_[A-Za-z0-9]{16,}"), "[webhook secret]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"), "[api key]"),
    (re.compile(r"\b(AC|SK)[0-9a-f]{32}\b"), "[api key]"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-~+/]{16,}=*"), "Bearer [token]"),
    (re.compile(r"\b(AKIA|ASIA)[A-Z0-9]{16}\b"), "[api key]"),
    (re.compile(r"\b(ghp|gho|ghs|github_pat|xox[abprs]|sk-ant|sk-proj|sk)-?[A-Za-z0-9_\-]{20,}"), "[api key]"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"), "[token]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[email]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[ssn]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b"), "[iban]"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[number]"),
    (re.compile(r"(?<![\w:])\+?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"), "[phone]"),
    (re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*\S+"), r"\1=[redacted]"),
]


_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def term_safe(text) -> str:
    """Drop terminal control characters (ESC sequences, C1) from anything shown in a terminal."""
    return _CTRL.sub("", str(text or ""))


def redact(text) -> str:
    s = str(text or "")
    for rx, rep in _REDACT:
        s = rx.sub(rep, s)
    return s


def write_private(path, text: str) -> None:
    """Write owner-only (0600) and refuse to follow a symlink planted at the destination."""
    path = Path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(path, 0o600)


def md_cell(text) -> str:
    """Make a value safe inside a Markdown table cell."""
    return re.sub(r"\s+", " ", str(text or "")).replace("|", "\\|").strip() or "—"


class BadExam(ValueError):
    pass


def _s(v, n=2000) -> str:
    if isinstance(v, (str, int, float)) and not isinstance(v, bool):
        return str(v)[:n]
    return ""


def normalize_exam(obj) -> dict:
    """Coerce an AI-written exam JSON into the shape the tools expect, dropping anything malformed.
    Never trusts types: every field becomes a bounded string or a list of them."""
    if not isinstance(obj, dict):
        raise BadExam("exam must be a JSON object")
    known = catalog()
    findings = []
    for f in obj.get("findings") if isinstance(obj.get("findings"), list) else []:
        if not isinstance(f, dict):
            continue
        fd = _s(f.get("fd"), 10).upper()
        if fd not in known:
            continue
        where = f.get("where")
        where = [_s(w, 300) for w in where if _s(w)] if isinstance(where, list) else ([_s(where, 300)] if _s(where) else [])
        tier = _s(f.get("tier"), 10).lower()
        findings.append({"fd": fd, "tier": tier if tier in TIERS else known[fd].get("tier", "orange"),
                         "where": where[:5], **{k: _s(f.get(k)) for k in ("title", "problem", "law", "fix", "owner", "plain", "page")}})
    healthy = [{"fd": _s(h.get("fd"), 10).upper() if _s(h.get("fd"), 10).upper() in known else "",
                "text": _s(h.get("text"), 300), "where": _s(h.get("where"), 300)}
               for h in (obj.get("healthy") if isinstance(obj.get("healthy"), list) else []) if isinstance(h, dict) and _s(h.get("text"))]
    verdict = _s(obj.get("verdict"), 30)
    return {"verdict": verdict if verdict in ("PRIORITY REVIEW", "COULD IMPROVE", "OKAY") else "",
            "summary": _s(obj.get("summary"), 1500), "findings": findings, "healthy": healthy}

