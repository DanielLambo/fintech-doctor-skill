#!/usr/bin/env python3
"""Fintech Doctor by Blaze: render a diagnosis as a branded HTML or Markdown file.

Local, stdlib only, no network. The HTML output is a single self-contained file
with a Content-Security-Policy that blocks every external request (no web fonts,
scripts, images or trackers), so it is safe to email or attach to a ticket.

Usage:
    python3 render_report.py findings.json --format html --out report.html
    python3 render_report.py findings.json --format md   --out report.md

Input schema ("fintech-doctor/report@1"). Only the starred keys are required.

{
  "schema": "fintech-doctor/report@1",
* "patient": "example-wallet",
* "verdict": "PRIORITY REVIEW" | "COULD IMPROVE" | "OKAY",
  "summary": "Doctor's note: 2-3 plain sentences for a founder. No secrets or personal data.",
* "mode": "LIVE" | "SANDBOX",
  "stack": ["Next.js", "Prisma", "Stripe"],
  "scanned": {"files": 214, "date": "2026-11-19", "coverage": "complete"},
  "healthy": [{"text": "Amounts stored as integer cents", "where": "src/money.ts:12"}],
* "findings": [{
*     "n": 1,                      # position in the full sorted list
*     "tier": "red" | "orange" | "yellow" | "green",
*     "fd": "FD-09",               # catalog ID (FD-01..FD-72, FD-H1..FD-H10 or FD-E1..FD-E8)
*     "title": "Unlicensed money transmission",
*     "problem": "...", "where": ["src/api/transfer.ts:40"],
      "plain": "One sentence on what this means for the business, no jargon.",
*     "law": "...", "fix": "...",
      "owner": "founder" | "engineering" | "compliance" | "legal",
      "shown": true               # false = counted in the footer, not printed
  }],
  "couldnt_confirm": [{"text": "...", "reason": "..."}],
  "exposure": {"government": "...", "lawsuit": "...", "criminal": "...",
               "direct": "...", "known_unknown": "..."},
  "total_you_owe": {"items": "...", "total": "...", "completeness": "...",
                    "as_of": "...", "excluded": "..."},
  "prescription": [{"bucket": "TODAY" | "THIS WEEK" | "BEFORE YOU SCALE",
                    "action": "...", "fixes": [1, 3]}],
  "checklist": ["Pick a sponsor bank ..."],          # SANDBOX mode
  "sources": [{"title": "...", "url": "https://...", "checked": "2026-11-19"}]
}

Exit codes: 0 rendered, 2 invalid input.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
import base64

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def font_css() -> str:
    out = []
    for fam, w, name in (("Serif", 400, "source-serif-4-latin-400-normal"), ("Serif", 600, "source-serif-4-latin-600-normal"),
                         ("Sans", 400, "ibm-plex-sans-latin-400-normal"), ("Sans", 600, "ibm-plex-sans-latin-600-normal"),
                         ("Mono", 400, "ibm-plex-mono-latin-400-normal")):
        f = FONTS / f"{name}.woff2"
        if f.exists():
            out.append(f"@font-face{{font-family:'FD {fam}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(f.read_bytes()).decode()}) format('woff2')}}")
    return "".join(out)

def _version() -> str:
    """The one version, from the VERSION file at the repo root."""
    try:
        return (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


VERSION = _version()
CATALOG = VERSION.rsplit(".", 1)[0]
TIERS = {
    "red": ("🔴", "Legal review needed", "#B03A2E"),
    "orange": ("🟠", "Check this before launch", "#A85A12"),
    "yellow": ("🟡", "Fix this money risk", "#8A6A00"),
    "green": ("🟢", "Worth tidying up", "#3F6B4E"),
}
TIER_ORDER = ["red", "orange", "yellow", "green"]
VERDICTS = {"PRIORITY REVIEW", "COULD IMPROVE", "OKAY"}
MODES = {"LIVE", "SANDBOX"}
BUCKETS = ["TODAY", "THIS WEEK", "BEFORE YOU SCALE"]
FD_RE = re.compile(r"^FD-([HE]?\d{1,2})$")
URL_RE = re.compile(r"^https?://[^\s\"'<>]+$")


class InvalidReport(ValueError):
    pass


def _str(d: dict, key: str, required: bool = False) -> str:
    v = d.get(key, "")
    if v is None:
        v = ""
    if not isinstance(v, (str, int, float)):
        raise InvalidReport(f"'{key}' must be text")
    v = str(v).strip()
    if required and not v:
        raise InvalidReport(f"'{key}' is required")
    return v


def validate(r: dict) -> dict:
    if not isinstance(r, dict):
        raise InvalidReport("top level must be an object")
    if r.get("schema", "fintech-doctor/report@1") != "fintech-doctor/report@1":
        raise InvalidReport("unsupported schema")
    _str(r, "patient", True)
    if r.get("verdict") not in VERDICTS:
        raise InvalidReport(f"verdict must be one of {sorted(VERDICTS)}")
    if r.get("mode") not in MODES:
        raise InvalidReport("mode must be LIVE or SANDBOX")
    findings = r.get("findings")
    if not isinstance(findings, list):
        raise InvalidReport("findings must be a list")
    for f in findings:
        if not isinstance(f, dict):
            raise InvalidReport("each finding must be an object")
        if f.get("tier") not in TIERS:
            raise InvalidReport(f"finding tier must be one of {TIER_ORDER}")
        if not FD_RE.match(str(f.get("fd", ""))):
            raise InvalidReport(f"bad FD id: {f.get('fd')!r}")
        if not isinstance(f.get("n"), int):
            raise InvalidReport("finding 'n' must be an integer")
        for k in ("title", "problem", "law", "fix"):
            _str(f, k, True)
        where = f.get("where", [])
        if isinstance(where, str):
            f["where"] = [where]
        elif not isinstance(where, list):
            raise InvalidReport("'where' must be a list")
    for s in r.get("sources", []) or []:
        if not URL_RE.match(str(s.get("url", ""))):
            raise InvalidReport(f"source url must be http(s): {s.get('url')!r}")
    for p in r.get("prescription", []) or []:
        if p.get("bucket") not in BUCKETS:
            raise InvalidReport(f"prescription bucket must be one of {BUCKETS}")
    return r


def counts(r: dict) -> dict:
    c = {t: 0 for t in TIER_ORDER}
    for f in r["findings"]:
        c[f["tier"]] += 1
    return c


def e(s) -> str:
    return html.escape(str(s), quote=True)


def code_spans(s: str) -> str:
    """Escape, then turn `backticks` into <code>."""
    parts = str(s).split("`")
    out = []
    for i, p in enumerate(parts):
        out.append(f"<code>{e(p)}</code>" if i % 2 else e(p))
    return "".join(out)


CSS = """
:root{--cream:#F8F5EE;--paper:#FFFDF8;--ink:#22362B;--muted:#5C6B61;--red:#B03A2E;--rule:#D9D2C2}
*{box-sizing:border-box}
body{margin:0;background:var(--cream);color:var(--ink);font:16px/1.6 'FD Sans','Helvetica Neue',Arial,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:920px;margin:0 auto;padding:48px 32px 64px}
.serif,h1,h2,h3{font-family:'FD Serif',Charter,Georgia,serif;font-weight:600;letter-spacing:-.01em}
code,.mono{font-family:'FD Mono',ui-monospace,Menlo,monospace}
.kicker{font-size:13px;font-weight:600;color:var(--ink)}
.top{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--ink);padding-bottom:12px}
h1{font-size:44px;line-height:1.1;margin:28px 0 8px}
.meta{color:var(--muted);font-size:14px}
.meta span+span:before{content:"·";margin:0 8px}
.verdict{display:inline-block;margin-top:18px;padding:6px 14px;border:1.5px solid var(--red);color:var(--red);font-weight:700;letter-spacing:.12em;font-size:13px;text-transform:uppercase}
.verdict.ok{border-color:var(--ink);color:var(--ink)}
section{margin-top:44px}
h2{font-size:28px;margin:0 0 6px}
.sub{color:var(--muted);font-size:14px;margin:0 0 18px}
.vitals{display:grid;grid-template-columns:250px 1fr 40px;gap:10px 14px;align-items:center}
.bar{height:12px;background:#EAE4D6}
.bar i{display:block;height:100%}
.num{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
ul.healthy{list-style:none;padding:0;margin:0}
ul.healthy li{padding:10px 0;border-bottom:1px solid var(--rule);display:flex;justify-content:space-between;gap:16px}
ul.healthy li:before{content:"✔";margin-right:10px;color:var(--ink)}
ul.healthy li span:first-child{flex:1}
.where,code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px}
code{background:#EFE9DC;padding:1px 4px}
.finding{background:var(--paper);border:1px solid var(--rule);border-left:6px solid var(--t);padding:20px 24px;margin:0 0 16px;break-inside:avoid}
.fhead{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}
.fnum{font-family:Georgia,serif;font-size:22px}
.badge{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--t)}
.fd{margin-left:auto;font-family:ui-monospace,Menlo,monospace;font-size:13px;border:1px solid var(--ink);padding:1px 8px}
h3{font-size:21px;margin:6px 0 12px}
dl{display:grid;grid-template-columns:90px 1fr;gap:6px 16px;margin:0}
dt{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);padding-top:3px}
dd{margin:0}
table{width:100%;border-collapse:collapse}
td,th{text-align:left;padding:10px 12px;border-bottom:1px solid var(--rule);vertical-align:top}
th{width:190px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);font-weight:600}
.rx{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.rx div{background:var(--paper);border:1px solid var(--rule);padding:16px 18px}
.rx h4{margin:0 0 10px;font-size:12px;letter-spacing:.2em;text-transform:uppercase}
.rx ol{margin:0;padding-left:20px}
.rx li{margin-bottom:8px}
.fx{color:var(--muted);font-size:13px}
.check li{list-style:none;margin-left:-20px}
.check li:before{content:"☐ ";}
.notice{margin-top:44px;padding:16px 20px;border:1.5px solid var(--red);color:var(--red);font-weight:600}
footer{margin-top:48px;padding-top:14px;border-top:1px solid var(--ink);display:flex;justify-content:space-between;font-size:12px;color:var(--muted)}
.wordmark{letter-spacing:.5em;font-weight:700;color:var(--ink)}
.sources li{margin-bottom:6px;font-size:14px;word-break:break-word}
@media (max-width:700px){.vitals{grid-template-columns:130px 1fr 30px}.rx{grid-template-columns:1fr}dl{grid-template-columns:1fr}h1{font-size:34px}}
@media print{body{background:#fff}.wrap{padding:0}.finding,.rx div{background:#fff}section{break-inside:auto}a{color:inherit}}
"""


def render_html(r: dict) -> str:
    c = counts(r)
    shown = [f for f in r["findings"] if f.get("shown", True)]
    hidden = [f for f in r["findings"] if not f.get("shown", True)]
    has_red = c["red"] > 0
    sc = r.get("scanned") or {}
    meta = [f"Mode: {r['mode']}"]
    if r.get("stack"):
        meta.append(" · ".join(map(str, r["stack"][:6])))
    if sc:
        meta.append(f"{sc.get('files', '?')} files scanned · {sc.get('date', '')} · coverage {sc.get('coverage', 'unknown')}")
    maxc = max(1, max(c.values()))
    h = []
    a = h.append
    a("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">")
    a("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:\">")
    a("<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">")
    a("<meta name=\"referrer\" content=\"no-referrer\">")
    a(f"<title>Fintech Doctor · {e(r['patient'])}</title><style>{font_css()}{CSS}</style></head><body><main class=\"wrap\">")
    a("<div class=\"top\"><span class=\"kicker\">Fintech Doctor · Diagnosis</span><span class=\"kicker\">by Blaze</span></div>")
    a(f"<h1>{e(r['patient'])}</h1><div class=\"meta\">" + "".join(f"<span>{e(m)}</span>" for m in meta) + "</div>")
    a(f"<div class=\"verdict{' ok' if r['verdict'] == 'OKAY' else ''}\">{e(r['verdict'])}</div>")

    a(f"<section aria-labelledby=\"v\"><h2 id=\"v\">Vitals</h2><p class=\"sub\">{len(r['findings'])} verified findings · showing {len(shown)}</p><div class=\"vitals\">")
    for t in TIER_ORDER:
        icon, label, color = TIERS[t]
        pct = round(100 * c[t] / maxc)
        a(f"<div>{icon} {e(label)}</div><div class=\"bar\" role=\"img\" aria-label=\"{c[t]} findings\"><i style=\"width:{pct}%;background:{color}\"></i></div><div class=\"num\">{c[t]}</div>")
    a("</div></section>")

    a("<section aria-labelledby=\"hv\"><h2 id=\"hv\">Healthy vitals</h2><p class=\"sub\">What you did right, verified in the code</p>")
    if r.get("healthy"):
        a("<ul class=\"healthy\">" + "".join(
            f"<li><span>{code_spans(x.get('text', ''))}</span><span class=\"where\">{e(x.get('where', ''))}</span></li>" for x in r["healthy"]) + "</ul>")
    else:
        a("<p>Nothing positive verified yet; unexamined controls remain unknown.</p>")
    a("</section>")

    a("<section aria-labelledby=\"dx\"><h2 id=\"dx\">Diagnosis</h2><p class=\"sub\">Worst first · numbered by position in the full list</p>")
    for f in sorted(shown, key=lambda x: x["n"]):
        icon, label, color = TIERS[f["tier"]]
        where = ", ".join(map(str, f.get("where") or [])) or "—"
        a(f"<article class=\"finding\" style=\"--t:{color}\"><div class=\"fhead\"><span class=\"fnum\">#{f['n']}</span>"
          f"<span class=\"badge\">{icon} {e(label)}</span><span class=\"fd\">{e(f['fd'])}</span></div>"
          f"<h3>{e(f['title'])}</h3><dl>"
          f"<dt>Problem</dt><dd>{code_spans(f['problem'])}</dd>"
          + (f"<dt>Page</dt><dd class=\"where\">{e(f['page'])}</dd>" if f.get("page") else "")
          + f"<dt>Where</dt><dd class=\"where\">{e(where)}</dd>"
          f"<dt>Law</dt><dd>{code_spans(f['law'])}</dd>"
          f"<dt>Fix</dt><dd>{code_spans(f['fix'])}</dd>"
          + (f"<dt>Owner</dt><dd>{e(f['owner'])}</dd>" if f.get("owner") else "")
          + "</dl></article>")
    if hidden:
        hc = {t: sum(1 for f in hidden if f["tier"] == t) for t in TIER_ORDER}
        a("<p class=\"sub\">" + e(f"{len(hidden)} more findings not shown (" + " · ".join(f"{hc[t]} {TIERS[t][0]}" for t in TIER_ORDER if hc[t]) + "). Ask for the full report.") + "</p>")
    a("</section>")

    if r.get("couldnt_confirm"):
        a("<section><h2>Couldn't confirm</h2><p class=\"sub\">Suspicions, not findings</p><table>")
        for x in r["couldnt_confirm"]:
            a(f"<tr><td>{code_spans(x.get('text', ''))}</td><td class=\"fx\">{e(x.get('reason', ''))}</td></tr>")
        a("</table></section>")

    ex = r.get("exposure") or {}
    title = "Before launch: open questions" if r["mode"] == "SANDBOX" else "Exposure"
    a(f"<section><h2>{title}</h2><p class=\"sub\">Verified facts and unknowns, not a liability estimate</p><table>")
    for k, lbl in [("government", "Government fines"), ("lawsuit", "Lawsuit exposure"), ("criminal", "Criminal exposure"), ("direct", "Direct losses"), ("known_unknown", "Known / unknown")]:
        a(f"<tr><th scope=\"row\">{lbl}</th><td>{code_spans(ex.get(k) or 'Not quantified')}</td></tr>")
    a("</table></section>")

    ow = r.get("total_you_owe") or {}
    a("<section><h2>Total you owe</h2><p class=\"sub\">Confirmed outstanding obligations only</p><table>")
    for k, lbl in [("items", "Items"), ("total", "Total you owe"), ("completeness", "Completeness"), ("as_of", "As of / scope"), ("excluded", "Excluded")]:
        default = "Not established from available evidence" if k == "total" else "—"
        a(f"<tr><th scope=\"row\">{lbl}</th><td>{code_spans(ow.get(k) or default)}</td></tr>")
    a("</table></section>")

    if r["mode"] == "SANDBOX" and r.get("checklist"):
        a("<section><h2>Before you flip to live keys</h2><ul class=\"check\">" + "".join(f"<li>{code_spans(x)}</li>" for x in r["checklist"][:8]) + "</ul></section>")
    elif r.get("prescription"):
        a("<section><h2>Prescription</h2><p class=\"sub\">Next steps in order · nothing has been changed</p><div class=\"rx\">")
        i = 0
        for b in BUCKETS:
            steps = [p for p in r["prescription"] if p["bucket"] == b]
            if not steps:
                continue
            a(f"<div><h4>{e(b)}</h4><ol start=\"{i + 1}\">")
            for p in steps:
                i += 1
                fx = ", ".join(f"#{n}" for n in p.get("fixes", []))
                a(f"<li>{code_spans(p['action'])}" + (f" <span class=\"fx\">→ fixes {e(fx)}</span>" if fx else "") + "</li>")
            a("</ol></div>")
        a("</div></section>")

    if r.get("sources"):
        a("<section><h2>Sources checked</h2><ol class=\"sources\">" + "".join(
            f"<li>{e(s.get('title', s['url']))} — <span class=\"where\">{e(s['url'])}</span>" + (f" <span class=\"fx\">(checked {e(s['checked'])})</span>" if s.get("checked") else "") + "</li>"
            for s in r["sources"]) + "</ol></section>")

    if has_red:
        a("<div class=\"notice\" role=\"note\">⚖️ Not legal advice — talk to a fintech lawyer before launch.</div>")
    a(f"<footer><span>Engineering triage, not a legal opinion or a compliance clearance. Fintech Doctor v{VERSION} · FD catalog v{CATALOG}</span><span class=\"wordmark\">BLAZE</span></footer>")
    a("</main></body></html>")
    return "".join(h)


def render_md(r: dict) -> str:
    c = counts(r)
    out = [f"# Fintech Doctor · {r['patient']}", "", f"**Verdict:** {r['verdict']} · **Mode:** {r['mode']}"]
    if r.get("stack"):
        out.append(f"**Stack:** {' · '.join(map(str, r['stack']))}")
    out += ["", "## Vitals", ""] + [f"- {TIERS[t][0]} {TIERS[t][1]}: {c[t]}" for t in TIER_ORDER]
    out += ["", "## Healthy vitals", ""]
    out += [f"- ✔ {x.get('text', '')} (`{x.get('where', '')}`)" for x in r.get("healthy") or []] or ["Nothing positive verified yet; unexamined controls remain unknown."]
    out += ["", "## Diagnosis", ""]
    for f in sorted([f for f in r["findings"] if f.get("shown", True)], key=lambda x: x["n"]):
        icon, label, _ = TIERS[f["tier"]]
        out += [f"### #{f['n']} {icon} {label} · {f['fd']} {f['title']}", "",
                f"- **Problem:** {f['problem']}", f"- **Where:** {', '.join(map(str, f.get('where') or [])) or '—'}",
                f"- **Law:** {f['law']}", f"- **Fix:** {f['fix']}"] + ([f"- **Owner:** {f['owner']}"] if f.get("owner") else []) + [""]
    ex = r.get("exposure") or {}
    out += ["## Exposure", "", "| | |", "|---|---|"] + [f"| {lbl} | {ex.get(k) or 'Not quantified'} |" for k, lbl in [("government", "Government fines"), ("lawsuit", "Lawsuit exposure"), ("criminal", "Criminal exposure"), ("direct", "Direct losses"), ("known_unknown", "Known / unknown")]]
    ow = r.get("total_you_owe") or {}
    out += ["", "## Total you owe", "", f"{ow.get('total') or 'Not established from available evidence'}"]
    if r.get("prescription"):
        out += ["", "## Prescription", ""]
        i = 0
        for b in BUCKETS:
            steps = [p for p in r["prescription"] if p["bucket"] == b]
            if steps:
                out.append(f"**{b}**")
                for p in steps:
                    i += 1
                    fx = ", ".join(f"#{n}" for n in p.get("fixes", []))
                    out.append(f"{i}. {p['action']}" + (f" → fixes {fx}" if fx else ""))
    if r.get("sources"):
        out += ["", "## Sources checked", ""] + [f"- {s.get('title', s['url'])}: {s['url']}" + (f" (checked {s['checked']})" if s.get("checked") else "") for s in r["sources"]]
    if c["red"]:
        out += ["", "> ⚖️ Not legal advice — talk to a fintech lawyer before launch."]
    out += ["", "---", f"Fintech Doctor by Blaze™ v{VERSION} · FD catalog v{CATALOG} · Engineering triage, not a legal opinion."]
    return "\n".join(out) + "\n"


def _core():
    import importlib.util
    spec = importlib.util.spec_from_file_location("fd_core_r", Path(__file__).resolve().parent / "fdcore.py")
    core = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
    return core


def _scrub(obj):
    """Redact secrets and personal data from every string before rendering."""
    core = _core()

    def walk(x):
        if isinstance(x, str):
            return core.redact(x)
        if isinstance(x, list):
            return [walk(i) for i in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x
    return walk(obj)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--format", choices=["html", "md"], default="html")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        data = _scrub(json.loads(Path(a.input).read_text(encoding="utf-8")))
        validate(data)
        text = render_html(data) if a.format == "html" else render_md(data)
    except (OSError, ValueError) as exc:  # InvalidReport is a ValueError
        print(f"invalid report: {exc}", file=sys.stderr)
        return 2
    except (TypeError, AttributeError, KeyError, IndexError) as exc:
        print(f"invalid report: a field has the wrong type ({type(exc).__name__}); see the schema at the top of render_report.py", file=sys.stderr)
        return 2
    _core().write_private(a.out, text)
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
