#!/usr/bin/env python3
"""fintech-doctor: one command for scanning, reviewing and tracking compliance.

    fintech-doctor [repo]                 interactive terminal app (default)
    fintech-doctor ach [repo] --out ../review.csv      ACH fraud monitoring checklist
    fintech-doctor dora [repo] --out ../vendors.csv    draft ICT provider register
    fintech-doctor questionnaire [repo] --input questions.csv --out ../review.csv
    fintech-doctor trust [repo] --company NAME --policy privacy    preview a public security overview
    fintech-doctor update --check                   check GitHub for a release (online)
    fintech-doctor demo [--no-open]       scan a fictional wallet and show its sample dashboard
    fintech-doctor doctor                 verify Python, catalog and dashboard rendering
    fintech-doctor --version              print the installed version
    fintech-doctor scan [repo]            scanner digest (no AI needed)
    fintech-doctor check FD-09 [--law]    what a check looks for, or its law and fix
    fintech-doctor status [repo]          text summary of recorded exams
    fintech-doctor dashboard [repo]       write the HTML dashboard and open it in your browser
    fintech-doctor serve [repo]           same, plus a localhost link (for remote machines / Codespaces)
    fintech-doctor decide <repo> FD-21 --status accepted --reason "..." [--owner X] [--until YYYY-MM-DD]
    fintech-doctor evidence [repo] --out <folder>
    fintech-doctor theme [repo] [--brand "#0A6CFF"] [--logo logo.svg] [--no-theme] [--reset]
    fintech-doctor forget [repo]

Only update --check contacts GitHub. The scanner gives leads; verified findings, plain-English
notes and fixes come from an exam your AI assistant runs with the skill.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"fdcli_{name}", HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(script: str, *args) -> int:
    return subprocess.call([sys.executable, str(HERE / script), *map(str, args)])


def _repo(arg: str | None) -> Path:
    return Path(arg or ".").resolve()


def dashboard_path(root: Path) -> Path:
    progress = _load("progress")
    company = _theme_override(progress.store_for(root)).get("company")
    return progress.dashboard_path(root, company)


# --------------------------------------------------------------------------
# Data for the terminal app
# --------------------------------------------------------------------------
def load_state(root: Path, company: str | None = None) -> dict:
    progress, dash, core = _load("progress"), _load("dashboard"), _load("fdcore")
    path = progress.store_for(root)
    hist = progress.read_jsonl(path)
    decisions_raw = progress.read_jsonl(path.with_suffix(".decisions.jsonl"))
    company = company or _theme_override(path).get("company") or root.name
    recs = core.recipes()
    unrecorded = not hist
    if unrecorded:  # no exam yet: scanner leads only, nothing written
        hist = [progress.snapshot(root, None, None, "")]
    d = dash.build(company, hist, decisions_raw)
    d["unrecorded"] = unrecorded
    for f in d["findings"]:
        f["recipe_text"] = recs.get(f["fd"], {}).get("steps", "")
    th = _load("theme").detect(root, _theme_override(path))
    d["accent"] = th["accent"]
    d["root"] = str(root)
    return d


def _theme_override(path: Path) -> dict:
    t = path.with_suffix(".theme.json")
    if t.exists():
        try:
            return json.loads(t.read_text(encoding="utf-8"))
        except ValueError:
            return {}
    return {}


TIER_OF_EMOJI = {"🔴": "red", "🟠": "orange", "🟡": "yellow", "🟢": "green"}


def items(d: dict, show_leads: bool, query: str, sev: str | None) -> list[dict]:
    out = []
    for f in d["findings"]:
        out.append({"kind": "finding", "fd": f["fd"], "tier": f["tier"], "title": f["title"], "state": f["state"], "f": f})
    if show_leads:
        for l in d["leads"]:
            raw = str(l.get("tier", ""))
            tier = raw if raw in ("red", "orange", "yellow", "green") else TIER_OF_EMOJI.get(raw[:1], "green")
            out.append({"kind": "lead", "fd": l["fd"], "tier": tier, "title": l["check"], "state": "lead", "f": l})
    q = query.lower().strip()
    if q:
        out = [i for i in out if q in (i["fd"] + " " + i["title"] + " " + " ".join(i["f"].get("where") or i["f"].get("locs") or [])).lower()]
    if sev:
        out = [i for i in out if i["tier"] == sev]
    return out


def detail_lines(it: dict, width: int) -> list[tuple[str, str]]:
    """(style, text) lines for the detail pane. style: h (heading), k (label), t (text), m (muted)."""
    f = it["f"]
    w = max(20, width)
    out: list[tuple[str, str]] = []

    def para(label, text, style="t"):
        if not text:
            return
        out.append(("k", label))
        for chunk in str(text).split("\n"):
            for line in textwrap.wrap(chunk, w) or [""]:
                out.append((style, line))
        out.append(("t", ""))

    if it["kind"] == "lead":
        out.append(("h", f"{it['fd']} · {f['check']}"))
        out.append(("t", ""))
        para("Status", "Scanner lead. Not verified yet: run an exam with your AI assistant to confirm or dismiss it.", "m")
        para("Where", "\n".join(f.get("locs") or []))
        return out
    label = {"red": "Legal review", "orange": "Before launch", "yellow": "Money risk", "green": "Tidy up"}.get(it["tier"], "")
    out.append(("h", f"{label} · {it['fd']}"))
    for line in textwrap.wrap(f["title"], w):
        out.append(("h", line))
    out.append(("t", ""))
    para("In plain English", f.get("plain"))
    para("What's wrong", f.get("problem"))
    where = ([f"Page {f['page']}"] if f.get("page") else []) + list(f.get("where") or [])
    para("Where", "\n".join(where))
    para("The law", f.get("law"))
    para("Maps to", f.get("maps"), "m")
    para("Fix", f.get("fix"))
    steps = re.sub(r"\*\*|`", "", f.get("recipe_text") or "")
    para("How to fix", steps)
    para("Closed when", f.get("done"))
    dec = f.get("decision")
    if dec:
        para("Decision", f"{dec.get('label', '')}{' · ' + dec['owner'] if dec.get('owner') else ''}"
                         f"{' · until ' + dec['until'] if dec.get('until') else ''}\n{dec.get('reason', '')}")
    return out


# --------------------------------------------------------------------------
# Terminal app
# --------------------------------------------------------------------------
HELP = [
    ("Tab / 1-4", "switch view: Overview, Findings, Frameworks, History"),
    ("↑ ↓  j k", "move"), ("PgUp PgDn", "scroll details"), ("/", "search"), ("f", "filter by severity"),
    ("l", "show or hide scanner leads"), ("a", "accept risk (asks reason, owner, until)"),
    ("x", "mark false positive"), ("n", "not applicable"), ("c", "mark closed"), ("r", "reopen"),
    ("s", "rescan (records a scan-only snapshot)"), ("o", "open the HTML dashboard"),
    ("?", "this help"), ("q", "quit"),
]
VIEWS = ["Overview", "Findings", "Frameworks", "History"]
SEV_CYCLE = [None, "red", "orange", "yellow", "green"]


def _xterm256(hexcolor: str) -> int:
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    q = lambda v: 0 if v < 48 else 1 if v < 115 else (v - 35) // 40
    return 16 + 36 * q(r) + 6 * q(g) + q(b)


class App:
    def __init__(self, scr, root: Path, company: str | None):
        import curses
        self.c = curses
        self.core = _load("fdcore")
        self.scr = scr
        self.root = root
        self.company = company
        self.view = 1
        self.sel = 0
        self.scroll = 0
        self.query = ""
        self.sev_i = 0
        self.show_leads = False
        self.flash = ""
        self.help = False
        self.reload()
        curses.curs_set(0)
        curses.use_default_colors()
        self._colors()

    def _colors(self):
        c = self.c
        if not c.has_colors():
            self.col = {k: 0 for k in ("accent", "red", "orange", "yellow", "green", "muted", "inv")}
            return
        accent = _xterm256(self.d["accent"]) if c.COLORS >= 256 else c.COLOR_BLUE
        pairs = {"accent": accent, "red": c.COLOR_RED, "orange": 208 if c.COLORS >= 256 else c.COLOR_YELLOW,
                 "yellow": c.COLOR_YELLOW, "green": c.COLOR_GREEN, "muted": 244 if c.COLORS >= 256 else c.COLOR_WHITE}
        self.col = {}
        for i, (k, v) in enumerate(pairs.items(), 1):
            c.init_pair(i, v, -1)
            self.col[k] = c.color_pair(i)
        c.init_pair(9, 255 if c.COLORS >= 256 else c.COLOR_WHITE, accent)
        self.col["inv"] = c.color_pair(9)

    def reload(self):
        self.d = load_state(self.root, self.company)

    # ---- drawing helpers
    def put(self, y, x, text, attr=0):
        text = self.core.term_safe(text).replace("\n", " ").replace("\t", " ")
        h, w = self.scr.getmaxyx()
        if 0 <= y < h and x < w:
            try:
                self.scr.addnstr(y, x, text, max(0, w - x - 1), attr)
            except self.c.error:
                pass

    def draw(self):
        c = self.c
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        d = self.d
        # header
        self.put(0, 1, f" {d['company']} compliance ", self.col["inv"] | c.A_BOLD)
        right = f"last exam {d['last']} · {d['exams']} exam{'s' if d['exams'] != 1 else ''}"
        if d.get("unrecorded"):
            right = "no exams recorded yet · scanner leads only"
        if d.get("coverageWarning"):
            right = "Coverage limited · run scan --verbose"
        self.put(0, max(2, w - len(right) - 2), right, self.col["muted"])
        x = 1
        for i, v in enumerate(VIEWS):
            label = f" {i + 1} {v} "
            self.put(1, x, label, (self.col["accent"] | c.A_BOLD | c.A_UNDERLINE) if i == self.view else self.col["muted"])
            x += len(label) + 1
        self.put(2, 0, "─" * (w - 1), self.col["accent"])
        body_h = h - 5
        [self.overview, self.findings, self.frameworks, self.history][self.view](3, body_h, w)
        # footer
        self.put(h - 2, 0, "─" * (w - 1), self.col["muted"])
        keys = "Tab views · ↑↓ move · / search · f severity · l leads · a accept · x false positive · s rescan · o dashboard · ? help · q quit"
        self.put(h - 1, 1, self.flash or keys, (self.col["accent"] | c.A_BOLD) if self.flash else self.col["muted"])
        if self.help:
            self.draw_help(h, w)
        self.scr.refresh()

    def draw_help(self, h, w):
        bw, bh = min(64, w - 4), len(HELP) + 4
        y0, x0 = max(1, (h - bh) // 2), max(1, (w - bw) // 2)
        for i in range(bh):
            self.put(y0 + i, x0, " " * bw, self.c.A_REVERSE)
        self.put(y0 + 1, x0 + 2, "Keys", self.c.A_REVERSE | self.c.A_BOLD)
        for i, (k, v) in enumerate(HELP):
            self.put(y0 + 2 + i, x0 + 2, f"{k:<12} {v}"[:bw - 4], self.c.A_REVERSE)

    def tier_attr(self, tier):
        return self.col.get({"red": "red", "orange": "orange", "yellow": "yellow"}.get(tier, "muted"), 0)

    def overview(self, y, hgt, w):
        c, d = self.c, self.d
        hd = d["head"]
        notes = d.get("notes") or []
        row = y + 1
        if notes:
            self.put(row, 2, f"Doctor's note · {notes[0]['date']}", self.col["accent"] | c.A_BOLD)
            row += 1
            for line in textwrap.wrap(notes[0]["text"], min(w - 6, 96))[:6]:
                self.put(row, 4, line)
                row += 1
            row += 1
        figs = [(str(hd["open"]), "open before launch", "red" if hd["open"] else "muted"),
                (str(hd["legal"]), "need legal review", "red" if hd["legal"] else "muted"),
                (f"{hd['evidence']}%", "evidence ready for a bank", "accent")]
        x = 2
        for big, label, col in figs:
            self.put(row, x, big, self.col[col] | c.A_BOLD)
            self.put(row, x + len(big) + 1, label, self.col["muted"])
            x += len(big) + len(label) + 6
        row += 2
        self.put(row, 2, "Readiness by playbook rule", c.A_BOLD)
        row += 1
        for r in d["rules"]:
            if row >= y + hgt - 1:
                break
            self.put(row, 2, f"{r['id']:<7}", self.col["muted"])
            self.put(row, 10, r["title"][:max(10, w - 52)])
            bx = max(40, w - 40)
            for i, ch in enumerate(r["checks"][:24]):
                st = ch["status"]
                attr = self.col["red"] if st in ("gap", "expired") else self.col["accent"] if st in ("verified", "closed") else self.col["muted"]
                self.put(row, bx + i, "█" if st in ("gap", "expired", "verified", "closed", "seen") else "░", attr)
            cnt = f"{r['good']}/{r['total']}" + (f" · {r['gaps']} gap{'s' if r['gaps'] != 1 else ''}" if r["gaps"] else "")
            self.put(row, w - 14, cnt, self.col["red"] if r["gaps"] else self.col["muted"])
            row += 1

    def findings(self, y, hgt, w):
        c = self.c
        lst = items(self.d, self.show_leads, self.query, SEV_CYCLE[self.sev_i])
        self.sel = min(self.sel, max(0, len(lst) - 1))
        lw = max(36, min(54, w // 2 - 2))
        filt = f"search: {self.query}  " if self.query else ""
        filt += f"severity: {SEV_CYCLE[self.sev_i] or 'all'}  leads: {'on' if self.show_leads else 'off'}  {len(lst)} shown"
        self.put(y, 2, filt, self.col["muted"])
        top = max(0, self.sel - (hgt - 3))
        for i, it in enumerate(lst[top:top + hgt - 2]):
            idx = top + i
            row = y + 1 + i
            mark = "▌" if idx == self.sel else " "
            self.put(row, 1, mark, self.col["accent"])
            self.put(row, 3, "●" if it["kind"] == "finding" else "○", self.tier_attr(it["tier"]))
            self.put(row, 5, it["fd"].ljust(7), self.col["muted"])
            tag = {"accepted": "accepted", "na": "n/a", "closed": "closed"}.get(it["state"], "")
            room = lw - 13 - (len(tag) + 1 if tag else 0)
            title = it["title"] if len(it["title"]) <= room else it["title"][:room - 1] + "…"
            attr = c.A_BOLD if idx == self.sel else 0
            if tag:
                attr |= self.col["muted"]
                self.put(row, lw - len(tag), tag, self.col["accent"])
            self.put(row, 13, title, attr)
        for i in range(hgt - 1):
            self.put(y + 1 + i, lw + 1, "│", self.col["muted"])
        if not lst:
            self.put(y + 2, 4, "Nothing here. Press l for scanner leads or clear the search with /.", self.col["muted"])
            return
        lines = detail_lines(lst[self.sel], w - lw - 6)
        self.scroll = max(0, min(self.scroll, len(lines) - (hgt - 2)))
        for i, (style, text) in enumerate(lines[self.scroll:self.scroll + hgt - 1]):
            attr = {"h": c.A_BOLD, "k": self.col["accent"] | c.A_BOLD, "m": self.col["muted"]}.get(style, 0)
            if style == "h" and i == 0 and lst[self.sel]["kind"] == "finding":
                attr = self.tier_attr(lst[self.sel]["tier"]) | c.A_BOLD
            self.put(y + 1 + i, lw + 3, text, attr)

    def frameworks(self, y, hgt, w):
        c = self.c
        row = y + 1
        self.put(row, 2, "Framework readiness: controls this tool can check in code, with evidence. Readiness, not certification.", self.col["muted"])
        row += 2
        for f in self.d.get("frameworks", []):
            name = f["name"] + ("" if f["applies"] else "  (probably not in scope)")
            self.put(row, 2, name, c.A_BOLD if f["applies"] else self.col["muted"])
            barw = 30
            fill = round(barw * f["good"] / f["total"]) if f["total"] else 0
            self.put(row + 1, 4, "█" * fill, self.col["accent"])
            self.put(row + 1, 4 + fill, "░" * (barw - fill), self.col["muted"])
            self.put(row + 1, 6 + barw, f"{f['good']} of {f['total']} evidenced", 0)
            if f["gaps"]:
                self.put(row + 1, 30 + barw, f"{f['gaps']} gap{'s' if f['gaps'] != 1 else ''}", self.col["red"] | c.A_BOLD)
            self.put(row + 2, 4, f["attest"], self.col["muted"])
            row += 4
        row += 1
        self.put(row, 2, "Evidence by due-diligence area", c.A_BOLD)
        row += 1
        for a in self.d["evidence"]:
            if row >= y + hgt:
                break
            self.put(row, 4, f"{a['good']}/{a['total']}".rjust(5), self.col["accent"])
            self.put(row, 11, a["area"])
            row += 1

    def history(self, y, hgt, w):
        c = self.c
        row = y + 1
        trend = self.d["trend"]
        self.put(row, 2, "Open legal + pre-launch issues per exam", c.A_BOLD)
        row += 1
        vals = [t["urgent"] for t in trend]
        top = max([v for v in vals if v is not None] or [1]) or 1
        bars = "▁▂▃▄▅▆▇█"
        x = 4
        for t in trend:
            v = t["urgent"]
            ch = "·" if v is None else bars[min(7, round(7 * v / top))]
            self.put(row, x, ch * 3, self.col["red"] if v else self.col["accent"])
            self.put(row + 1, x, t["date"][-6:].strip()[:5], self.col["muted"])
            x += 7
        row += 3
        self.put(row, 2, "Doctor's notes", c.A_BOLD)
        row += 1
        for n in self.d.get("notes") or []:
            if row >= y + hgt - 1:
                break
            self.put(row, 4, n["date"], self.col["accent"])
            for line in textwrap.wrap(n["text"], min(w - 18, 96))[:3]:
                self.put(row, 14, line)
                row += 1
            row += 1
        if not self.d.get("notes"):
            self.put(row, 4, "No notes yet. Ask your AI assistant for a dashboard after an exam; it writes one.", self.col["muted"])

    # ---- input
    def prompt(self, label: str) -> str:
        c = self.c
        h, w = self.scr.getmaxyx()
        self.put(h - 1, 0, " " * (w - 1))
        self.put(h - 1, 1, label, self.col["accent"] | c.A_BOLD)
        c.echo()
        c.curs_set(1)
        try:
            raw = self.scr.getstr(h - 1, len(label) + 2, 200)
        finally:
            c.noecho()
            c.curs_set(0)
        return raw.decode("utf-8", "ignore").strip()

    def current(self):
        lst = items(self.d, self.show_leads, self.query, SEV_CYCLE[self.sev_i])
        return lst[self.sel] if lst else None

    def decide(self, status: str, fp: bool = False):
        it = self.current()
        if not it:
            return
        args = ["decide", self.root, it["fd"]]
        if fp:
            args += ["--fp"]
        else:
            args += ["--status", status]
        if status in ("accepted", "na") or fp:
            reason = self.prompt(f"Reason for {it['fd']}:")
            if not reason:
                self.flash = "Cancelled: a reason is required."
                return
            args += ["--reason", reason]
        if status == "accepted":
            owner = self.prompt("Owner (name or role):")
            until = self.prompt("Review by (YYYY-MM-DD, blank for none):")
            if owner:
                args += ["--owner", owner]
            if until:
                args += ["--until", until]
        p = subprocess.run([sys.executable, str(HERE / "progress.py"), *map(str, args)], capture_output=True, text=True)
        lines = [l for l in (p.stdout + "\n" + p.stderr).splitlines() if it["fd"] in l or "reason" in l or "refus" in l]
        self.flash = lines[0].strip() if lines else ("Saved." if p.returncode == 0 else "Could not save that decision.")
        self.reload()

    def loop(self):
        c = self.c
        while True:
            self.draw()
            k = self.scr.get_wch()
            self.flash = ""
            if self.help:
                self.help = False
                continue
            if k in ("q", "Q"):
                return
            if k == "?":
                self.help = True
            elif k in ("\t", c.KEY_RIGHT) and self.view != 1 or k == "\t":
                self.view = (self.view + 1) % len(VIEWS)
            elif k == c.KEY_BTAB:
                self.view = (self.view - 1) % len(VIEWS)
            elif k in ("1", "2", "3", "4"):
                self.view = int(k) - 1
            elif k in (c.KEY_DOWN, "j"):
                self.sel += 1
                self.scroll = 0
            elif k in (c.KEY_UP, "k"):
                self.sel = max(0, self.sel - 1)
                self.scroll = 0
            elif k == c.KEY_NPAGE:
                self.scroll += 10
            elif k == c.KEY_PPAGE:
                self.scroll = max(0, self.scroll - 10)
            elif k == "/":
                self.view = 1
                self.query = self.prompt("Search:")
                self.sel = 0
            elif k == "f":
                self.sev_i = (self.sev_i + 1) % len(SEV_CYCLE)
                self.sel = 0
            elif k == "l":
                self.show_leads = not self.show_leads
                self.sel = 0
            elif k == "a" and self.view == 1:
                self.decide("accepted")
            elif k == "x" and self.view == 1:
                self.decide("na", fp=True)
            elif k == "n" and self.view == 1:
                self.decide("na")
            elif k == "c" and self.view == 1:
                self.decide("closed")
            elif k == "r" and self.view == 1:
                self.decide("reopen")
            elif k == "s":
                self.flash = "Scanning…"
                self.draw()
                p = subprocess.run([sys.executable, str(HERE / "progress.py"), "record", str(self.root)], capture_output=True, text=True)
                self.reload()
                self.flash = "Rescanned. Leads updated; verified findings need a new exam." if p.returncode == 0 else (p.stderr.strip()[:120] or "scan failed")
            elif k == "o":
                out = dashboard_path(self.root)
                p = subprocess.run([sys.executable, str(HERE / "progress.py"), "show", str(self.root), "--company",
                                    self.d["company"], "--html", str(out)], capture_output=True, text=True)
                if p.returncode == 0:
                    webbrowser.open(out.as_uri())
                    self.flash = f"Dashboard: {out}"
                else:
                    self.flash = (p.stderr.strip() or "could not write the dashboard")[:120]


def tui(root: Path, company: str | None) -> int:
    try:
        import curses
    except ImportError:
        print("The interactive app needs curses (on Windows: pip install windows-curses). Showing a summary instead.\n")
        return _run("progress.py", "show", root)
    if not sys.stdout.isatty():
        return _run("progress.py", "show", root)
    os.environ.setdefault("ESCDELAY", "25")
    curses.wrapper(lambda scr: App(scr, root, company).loop())
    return 0


def _sample_dashboard() -> str:
    # Never record sample data in the user's exam history.
    root = HERE.parent
    progress = _load("progress")
    sample = (root / "examples/sample-findings.json").read_text(encoding="utf-8")
    exam = progress.core.normalize_exam(json.loads(sample))
    snap = progress.snapshot(root / "evals/fixtures/risky-wallet", exam, None, "Demo")
    if not snap["coverage_complete"] or not snap["files"]:
        raise ValueError("incomplete or empty demo scan")
    return _load("dashboard").render("Acme Pay (fictional demo)", [snap], [])


def _utility(cmd, args):
    parser = argparse.ArgumentParser(prog=f"fintech-doctor {cmd}")
    if cmd == "demo":
        parser.add_argument("--no-open", action="store_true", help="only print the dashboard path")
    opts = parser.parse_args(args)
    try:
        if cmd == "demo":
            page = _sample_dashboard()
            out = Path(tempfile.mkdtemp(prefix="fintech-doctor-")) / "demo.html"
            _load("fdcore").write_private(out, page)
            print(f"Demo dashboard (risky-wallet scan + fictional sample exam): {out}")
            if not opts.no_open and not webbrowser.open(out.as_uri()):
                print("Open the file above in a browser.")
            return 0

        version = (HERE.parent / "VERSION").read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError("invalid VERSION file")
        print(f"fintech-doctor {version}")
        if cmd == "--version":
            return 0
        print(f"Installation: {HERE.parent}")
        print(f"Python: {sys.version.split()[0]} ({sys.executable})")
        if sys.version_info < (3, 9):
            raise ValueError("Python 3.9 or newer required")
        checks = _load("fd").entries()
        required = {f"FD-{n:02}" for n in range(1, 73)}
        required.update(f"FD-H{n}" for n in range(1, 11))
        required.update(f"FD-E{n}" for n in range(1, 9))
        if required - checks.keys():
            raise ValueError("missing checks: " + ", ".join(sorted(required - checks.keys())))
        print(f"Catalog: {len(checks)} checks")
        if "default-src 'none'" not in _sample_dashboard():
            raise ValueError("dashboard content security policy missing")
        print("Dashboard: sample rendered successfully")
        return 0
    except (OSError, ValueError, ImportError, KeyError, webbrowser.Error) as exc:
        print(f"{cmd} failed: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "update":
        return _load("update").main(argv[1:])
    if argv and argv[0] in ("ach", "dora", "questionnaire", "trust"):
        return _load("workbooks").main(argv)
    if argv and argv[0] in ("demo", "doctor", "--version"):
        return _utility(argv[0], argv[1:])
    cmds = {"scan", "check", "status", "dashboard", "serve", "decide", "evidence", "theme", "forget", "tui", "help", "-h", "--help"}
    if not argv or argv[0] not in cmds:
        company = None
        if "--company" in argv:
            i = argv.index("--company")
            company = argv[i + 1] if i + 1 < len(argv) else None
            argv = argv[:i] + argv[i + 2:]
        return tui(_repo(argv[0] if argv else None), company)
    cmd, rest = argv[0], argv[1:]
    if cmd in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    if cmd == "tui":
        return tui(_repo(rest[0] if rest else None), None)
    if cmd == "scan":
        return _run("scan.py", *(rest or ["."]))
    if cmd == "check":
        return _run("fd.py", *rest)
    if cmd == "status":
        return _run("progress.py", "show", *(rest or ["."]))
    if cmd in ("dashboard", "serve"):
        root = _repo(rest[0] if rest and not rest[0].startswith("-") else None)
        extra = rest[1:] if rest and not rest[0].startswith("-") else rest
        out = dashboard_path(root)
        return _run("progress.py", "show", root, "--html", out, "--serve" if cmd == "serve" else "--open", *extra)
    if cmd == "decide":
        return _run("progress.py", "decide", *rest)
    if cmd == "evidence":
        if not rest or rest[0].startswith("-"):
            rest = ["."] + rest
        return _run("evidence.py", *rest)
    if cmd == "theme":
        if not rest or rest[0].startswith("-"):
            rest = ["."] + rest
        return _run("progress.py", "theme", *rest)
    if cmd == "forget":
        return _run("progress.py", "forget", *(rest or ["."]))
    return 2


if __name__ == "__main__":
    sys.exit(main())
