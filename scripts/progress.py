#!/usr/bin/env python3
"""Fintech Doctor: exam history, decisions and the compliance dashboard.

Snapshots and decisions live OUTSIDE the project, in ~/.fintech-doctor/
(or $FINTECH_DOCTOR_HOME). Nothing leaves the machine. Local, stdlib only.

Usage:
    progress.py record <repo> [--exam exam.json] [--premortem YNDYYNNDYY|6] [--note "..."]
    progress.py decide <repo> FD-03 --status accepted|na|closed|reopen --reason "..." [--owner X] [--until 2027-01-31] [--fp]
    progress.py show   <repo> [--company "Acme"] [--html out.html]
    progress.py forget <repo>
    progress.py theme <repo> [--brand "#0A6CFF"] [--logo path/to/logo.svg] [--no-theme] [--reset]

--exam is the findings JSON the doctor writes (schema in render_report.py);
`healthy` items may carry an "fd" so they count as verified evidence.
--fp marks a decision as a false positive (status na), which feeds accuracy tracking.
Snapshots keep FD ids, locations (file:line and page), one-line text and counts.
Never source code, values or secrets.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"fd_{name}", HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


scan = _load("scan")
core = _load("fdcore")


def project_id(root: Path) -> str:
    return hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:10]


def store_for(root: Path) -> Path:
    base = Path(os.environ.get("FINTECH_DOCTOR_HOME", Path.home() / ".fintech-doctor")).resolve()
    if base == root or root in base.parents:
        raise SystemExit("refusing to store history inside the project being examined")
    digest = project_id(root)
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in root.name)[:40] or "project"
    return base / f"{safe}-{digest}.jsonl"


def report_slug(value: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in value.lower()).strip("-")[:40] or "project"


def dashboard_path(root: Path, company: str = "") -> Path:
    root = root.resolve()
    slug = report_slug(company or root.name)
    folder = Path(os.environ.get("FINTECH_DOCTOR_REPORTS", Path.home() / "fintech-doctor-reports"))
    return folder.absolute() / f"{slug}-{project_id(root)}-compliance.html"


def refresh_path(root: Path, config: dict) -> Path | None:
    """Recognize old shared report names without clobbering the old file."""
    if not isinstance(config, dict) or not isinstance(config.get("dashboard"), str):
        return None
    previous = Path(config["dashboard"])
    if not previous.is_absolute() or not previous.parent.is_dir() or previous.is_symlink():
        return None
    if "dashboard_project" in config:
        if config["dashboard_project"] != store_for(root).stem:
            return None
    else:
        company = config.get("company") or root.name
        legacy = {report_slug(name) + "-compliance.html" for name in (company, root.name)}
        if previous.name in legacy:
            previous = previous.with_name(dashboard_path(root, company).name)
    if previous.is_symlink():
        return None
    target = previous.resolve()
    return None if target == root or root in target.parents else target


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def append_jsonl(path: Path, obj: dict) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)  # owner-only
    with os.fdopen(fd, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, separators=(",", ":")) + "\n")


def parse_premortem(value):
    if value is None:
        return None, None
    v = str(value).strip().upper()
    if v.isdigit():
        n = int(v)
        if not 0 <= n <= 10:
            raise SystemExit("--premortem number must be 0..10")
        return n, None
    if not re.fullmatch(r"[YND]{10}", v):
        raise SystemExit("--premortem must be ten letters of Y/N/D or a number 0..10")
    return sum(c != "Y" for c in v), v


def _clip(s, n=220):
    s = core.redact(s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def snapshot(root: Path, exam: dict | None, premortem, note: str) -> dict:
    r = scan.scan(root, 3)
    routes = r.get("routes", {})
    found = {m["id"]: m["found_at"] for m in r["mitigations"] if m["found_at"]}
    expected = sorted({fd for sig in r["signals"] for fd in scan.EXPECT.get(sig, [])})

    def loc(h):
        where = h.split("  ", 1)[0]
        f = where.rsplit(":", 1)[0]
        return where + (f" → {routes[f]}" if f in routes else "")

    snap = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": scan.VERSION,
        "files": r["coverage"]["scanned_files"],
        "skipped_count": len(r["coverage"]["skipped"]),
        "coverage_complete": r["coverage"]["complete"],
        "signals": sorted(r["signals"]),
        "platforms": r["platforms"],
        "candidates": {},
        "candidate_locs": {},
        "safeguard_locs": found,
        "safeguards_expected": expected,
        "safeguards_seen": [f for f in expected if f in found],
    }
    for x in r["risks"]:
        snap["candidates"][x["id"]] = snap["candidates"].get(x["id"], 0) + x["count"]
        snap["candidate_locs"].setdefault(x["id"], []).extend(loc(h) for h in x["hits"])
    if exam:
        fs = [f for f in exam.get("findings", []) if isinstance(f, dict) and f.get("fd")]
        snap["verdict"] = exam.get("verdict")
        snap["verified"] = {t: sum(1 for f in fs if f.get("tier") == t) for t in core.TIERS}
        snap["open"] = sorted({f["fd"] for f in fs})
        snap["detail"] = [{
            "fd": f["fd"], "tier": f.get("tier"), "title": _clip(f.get("title"), 90),
            "problem": _clip(f.get("problem")), "page": _clip(f.get("page"), 80),
            "where": [_clip(w, 120) for w in (f.get("where") or [])][:3] if isinstance(f.get("where"), list) else [_clip(f.get("where"), 120)],
            "law": _clip(f.get("law"), 300), "fix": _clip(f.get("fix")), "owner": _clip(f.get("owner"), 20),
            "plain": _clip(f.get("plain"), 240),
        } for f in fs]
        if exam.get("summary"):
            snap["summary"] = _clip(exam.get("summary"), 700)
        snap["healthy"] = [{"fd": h.get("fd", ""), "text": _clip(h.get("text"), 140), "where": _clip(h.get("where"), 120)}
                           for h in exam.get("healthy", []) if isinstance(h, dict)]
    n, answers = parse_premortem(premortem)
    if n is not None:
        snap["premortem_open"] = n
    if answers:
        snap["premortem_answers"] = answers
    if note:
        snap["note"] = _clip(note, 200)
    return snap


def changes(hist: list[dict]):
    if len(hist) < 2:
        return None
    prev, last = hist[-2], hist[-1]
    if any(core.coverage_warning(s) for s in (prev, last)):
        return None
    verified = "open" in prev and "open" in last
    ids = lambda s: set(s.get("open") or []) if verified else set(s.get("candidates", {}))
    a, b = ids(prev), ids(last)
    return {"kind": "verified findings" if verified else "scan leads", "closed": sorted(a - b),
            "new": sorted(b - a), "still": sorted(a & b), "since": prev["ts"][:10]}


def text_summary(name: str, hist: list[dict], decisions: dict) -> str:
    first, last = hist[0], hist[-1]
    urgent = lambda s: (s["verified"]["red"] + s["verified"]["orange"]) if s.get("verified") else None
    rows = [f"FINTECH DOCTOR · {name}", f"{len(hist)} exam(s) · {first['ts'][:10]} → {last['ts'][:10]}", ""]

    warning = core.coverage_warning(last)
    if warning:
        rows.extend([warning, ""])

    def line(label, a, b, good_down=True):
        d = "" if warning or a is None or b is None or a == b else f"  {'down' if b < a else 'up'} {abs(b - a)} {'(better)' if (b < a) == good_down else '(worse)'}"
        rows.append(f"  {label:<26}{('—' if a is None else str(a)):>8}{('—' if b is None else str(b)):>8}{d}")

    rows.append(f"  {'':<26}{'first':>8}{'latest':>8}")
    line("open legal + pre-launch", urgent(first), urgent(last))
    line("safeguards seen", len(first.get("safeguards_seen", [])), len(last.get("safeguards_seen", [])), good_down=False)
    line("scan leads", sum(first.get("candidates", {}).values()), sum(last.get("candidates", {}).values()))
    line("pre-mortem open (of 10)", first.get("premortem_open"), last.get("premortem_open"))
    ch = changes(hist)
    if ch:
        rows += ["", f"  since {ch['since']} ({ch['kind']})", f"    closed  {' '.join(ch['closed']) or '—'}", f"    new     {' '.join(ch['new']) or '—'}"]
    if decisions:
        fp = [d for d in decisions.values() if d.get("false_positive")]
        exp = [d for d in decisions.values() if d.get("expired")]
        rows += ["", f"  decisions: {len(decisions)} active · {len(fp)} false positive(s) · {len(exp)} expired decision(s)"]
    rows += ["", "  Leads and verified findings, not a compliance score."]
    return "\n".join(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["record", "decide", "show", "forget", "theme"])
    ap.add_argument("root")
    ap.add_argument("fd", nargs="?")
    ap.add_argument("--exam", "--findings", dest="exam")
    ap.add_argument("--premortem")
    ap.add_argument("--note", default="")
    ap.add_argument("--status", choices=list(core.DECISIONS))
    ap.add_argument("--reason", default="")
    ap.add_argument("--owner", default="")
    ap.add_argument("--until")
    ap.add_argument("--fp", action="store_true", help="false positive (implies --status na)")
    ap.add_argument("--company", default="")
    ap.add_argument("--html", help="where to write the dashboard (default with --open/--serve: ~/fintech-doctor-reports/)")
    ap.add_argument("--open", action="store_true", help="open the dashboard in your default browser")
    ap.add_argument("--serve", action="store_true", help="also serve it at http://127.0.0.1:<port> (for remote machines / port forwarding)")
    ap.add_argument("--port", type=int, default=0, help="port for --serve (default: any free port)")
    ap.add_argument("--brand", help="theme accent color, e.g. #0A6CFF (overrides what's detected)")
    ap.add_argument("--logo", help="path to an SVG/PNG/WebP logo (overrides what's detected)")
    ap.add_argument("--no-theme", action="store_true", help="use the neutral house style")
    ap.add_argument("--reset", action="store_true", help="theme: forget overrides")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    path = store_for(root)
    dpath = path.with_suffix(".decisions.jsonl")
    if not a.html and (a.open or a.serve) and a.command == "show":
        a.html = str(dashboard_path(root, a.company))
    out = Path(a.html).expanduser().absolute() if a.html else None
    if out and out.is_symlink():
        print("refusing to overwrite a dashboard symlink", file=sys.stderr)
        return 2
    if out:
        out = out.resolve()
    if out and (out == root or root in out.parents):
        print("refusing to write the dashboard inside the project; pick another path", file=sys.stderr)
        return 2
    tpath = path.with_suffix(".theme.json")
    auto = False
    if a.command in ("record", "decide") and not out and tpath.exists():
        # Keep the dashboard current: rebuild it after every recorded exam or decision.
        try:
            out = refresh_path(root, json.loads(tpath.read_text(encoding="utf-8")))
            auto = out is not None
        except (OSError, ValueError):
            out = None
    if a.command == "theme":
        th_mod = _load("theme")
        cur = {} if a.reset or not tpath.exists() else json.loads(tpath.read_text(encoding="utf-8"))
        if a.brand:
            if not th_mod.parse_color(a.brand):
                print("unrecognized color; use #RRGGBB, rgb() or hsl()", file=sys.stderr)
                return 2
            cur["accent"] = a.brand
        if a.logo:
            cur["logo"] = str(Path(a.logo).expanduser().resolve())
        if a.no_theme:
            cur["off"] = True
        tpath.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        core.write_private(tpath, json.dumps(cur))
        got = th_mod.detect(root, cur)
        print(f"accent {got['accent']} from {got['source']}{' (darkened for contrast)' if got['adjusted'] else ''}; "
              f"logo: {got['logo_source'] or 'none'}")
        return 0
    if a.command == "forget":
        for p in (path, dpath, tpath):
            if p.exists():
                p.unlink()
        print("history and decisions deleted")
        return 0
    if a.command == "record":
        try:
            exam = core.normalize_exam(json.loads(Path(a.exam).read_text(encoding="utf-8"))) if a.exam else None
        except (OSError, ValueError) as exc:
            print(f"invalid exam file: {exc}", file=sys.stderr)
            return 2
        append_jsonl(path, snapshot(root, exam, a.premortem, a.note))
    if a.command == "decide":
        fd = (a.fd or "").upper()
        if not re.fullmatch(r"FD-[HE]?\d{1,2}", fd) or fd not in core.catalog():
            print(f"unknown check: {a.fd}", file=sys.stderr)
            return 2
        status = "na" if a.fp else a.status
        if not status:
            print("--status or --fp is required", file=sys.stderr)
            return 2
        if status in ("accepted", "na") and not a.reason and not a.fp:
            print("a reason is required for accepted risks and not-applicable decisions", file=sys.stderr)
            return 2
        if a.until:
            try:
                a.until = core.review_date(a.until).isoformat()
            except ValueError:
                print("--until must be YYYY-MM-DD", file=sys.stderr)
                return 2
        append_jsonl(dpath, {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "fd": fd, "status": status,
                             "reason": _clip(("False positive: " if a.fp else "") + a.reason, 240), "owner": _clip(a.owner, 30),
                             "until": a.until or "", "false_positive": bool(a.fp)})
        print(f"{fd}: {core.DECISIONS[status]} recorded")
    hist = read_jsonl(path)
    decisions = core.active_decisions(read_jsonl(dpath))
    if not hist:
        print("no exams yet; run: progress.py record <repo> [--exam exam.json]")
        return 0
    stored = {}
    if tpath.exists():
        try:
            stored = json.loads(tpath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            stored = {}
    company = a.company or stored.get("company") or root.name
    print(core.term_safe(text_summary(company, hist, decisions)).replace("\x00", ""))
    if out:
        dash = _load("dashboard")
        override = json.loads(tpath.read_text(encoding="utf-8")) if tpath.exists() else {}
        if a.no_theme:
            override = {"off": True}
        theme = _load("theme").detect(root, override)
        out.parent.mkdir(parents=True, exist_ok=True)
        core.write_private(out, dash.render(company, hist, read_jsonl(dpath), theme))
        try:  # remember the display name and where the dashboard lives, so later changes refresh it
            ov = json.loads(tpath.read_text(encoding="utf-8")) if tpath.exists() else {}
            want = {**ov, "dashboard_project": path.stem, "dashboard": str(out), **({"company": core.redact(a.company)[:80]} if a.company else {})}
            if want != ov:
                tpath.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                core.write_private(tpath, json.dumps(want))
        except (OSError, ValueError):
            pass
        if auto:
            print(f"dashboard updated: {out.as_uri()}  (refresh the tab)")
            return 0
        print(f"dashboard: {out}")
        print(f"open it:   {out.as_uri()}   (a single file: double-click it, drag it into any browser, or share it)")
        if a.open:
            import webbrowser
            if not webbrowser.open(out.as_uri()):
                print("couldn't open a browser here; open the file above yourself, or use --serve")
        if a.serve:
            return serve_file(out, a.port)
    return 0


def serve_file(path: Path, port: int = 0) -> int:
    """Serve one file on localhost only, until Ctrl-C. Every other path is a 404."""
    import http.server
    body = path.read_bytes()

    class One(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] not in ("/", "/index.html"):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self.do_GET()

        def log_message(self, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), One)
    print(f"serving:   http://127.0.0.1:{srv.server_address[1]}/   (this machine only; Ctrl-C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
