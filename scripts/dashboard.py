"""Fintech Doctor: render the company compliance dashboard (one self-contained HTML file).

All numbers are computed here in Python; the page's small script only handles
tabs, filters, search and the detail panel. The script is pinned by SHA-256 in
the Content-Security-Policy and the page makes no network requests.
"""
from __future__ import annotations

import base64
import colorsys
import hashlib
import html
import importlib.util
import json
import re
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("fd_core_dash", HERE / "fdcore.py")
core = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(core)


DARK_BG = (0x14, 0x17, 0x15)


def _lum(rgb) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def dark_accent(hx: str, fallback: str = "#8FBF9F") -> str:
    """Lift a brand colour until it clears 4.5:1 on the dark background, keeping its hue."""
    try:
        rgb = tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return fallback
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
    s = min(s, 0.60)
    for _ in range(40):
        cand = tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s))
        hi, lo = sorted((_lum(cand), _lum(DARK_BG)), reverse=True)
        if (hi + 0.05) / (lo + 0.05) >= 4.5:
            return "#" + "".join(f"{v:02X}" for v in cand)
        l = min(1.0, l + 0.025)
    return fallback


def nice(ts: str) -> str:
    try:
        d = datetime.strptime(ts[:10], "%Y-%m-%d")
        return f"{d.strftime('%b')} {d.day}"
    except ValueError:
        return ts[:10]


def md(text: str) -> str:
    """Tiny, safe markdown: escape first, then fences, inline code, numbered lists."""
    out, code, buf = [], False, []
    for line in html.escape(text).splitlines():
        if line.strip().startswith("```"):
            if code:
                out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
                buf = []
            code = not code
            continue
        if code:
            buf.append(line)
            continue
        line = re.sub(r"`([^`]+)`", r"<code>\1</code>", line)
        line = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", line)
        m = re.match(r"^\s*\d+\.\s+(.*)", line)
        out.append(f"<li>{m.group(1)}</li>" if m else (f"<p>{line}</p>" if line.strip() else ""))
    html_out = "".join(out)
    return re.sub(r"((?:<li>.*?</li>)+)", r"<ol>\1</ol>", html_out)


def build(company: str, hist: list[dict], decisions_raw: list[dict]) -> dict:
    cat, recs, fw = core.catalog(), core.recipes(), core.frameworks()
    today = date.today()
    decisions = core.active_decisions(decisions_raw, today)
    last = hist[-1]
    has_exam = "open" in last
    rule_of = lambda fd: cat.get(fd, {}).get("rule", "Other")

    findings = []
    for i, f in enumerate(sorted(last.get("detail", []), key=lambda d: (core.TIERS.index(d["tier"]) if d.get("tier") in core.TIERS else 9, d["fd"])), 1):
        fd = f["fd"]
        dec = decisions.get(fd)
        state = "open"
        if dec and not dec.get("expired") and dec["status"] in ("accepted", "na", "closed"):
            state = dec["status"]
        rec = recs.get(fd, {})
        findings.append({
            "n": i, "fd": fd, "tier": f.get("tier"), "tierLabel": core.TIER_LABEL.get(f.get("tier"), ""),
            "title": f.get("title") or cat.get(fd, {}).get("check", fd), "control": cat.get(fd, {}).get("control", ""),
            "problem": f.get("problem", ""), "page": f.get("page", "") or _page_from(f.get("where") or []),
            "where": f.get("where") or [], "law": f.get("law", ""), "fix": f.get("fix", ""), "plain": f.get("plain", ""), "owner": (f.get("owner") or "").lower(),
            "rule": rule_of(fd), "state": state, "decision": _dec_view(dec),
            "recipe": md(rec.get("steps", "")) if rec else "", "maps": core.framework_line(f.get("fd", ""), fw, standards_only=True), "done": rec.get("done", ""),
        })
    leads = [{"fd": fd, "control": cat.get(fd, {}).get("control", fd), "check": cat.get(fd, {}).get("check", fd),
              "tier": cat.get(fd, {}).get("tier", "green"), "rule": rule_of(fd), "locs": last.get("candidate_locs", {}).get(fd, [])[:3],
              "decision": _dec_view(decisions.get(fd))}
             for fd in sorted(last.get("candidates", {})) if fd not in {x["fd"] for x in findings}]

    # rule readiness
    rules = []
    for rid, title in core.RULES:
        ids = [fd for fd, c in cat.items() if c["rule"] == rid and not fd.startswith(("FD-H", "FD-E"))]
        if rid == "Other":
            touched = set(last.get("candidates", {})) | set(last.get("safeguard_locs", {})) | {f["fd"] for f in findings}
            ids = [fd for fd in ids if fd in touched]
            if not ids:
                continue
        checks = []
        for fd in ids:
            st, ev = core.control_status(fd, last, decisions)
            checks.append({"fd": fd, "control": cat[fd]["control"], "status": st, "label": core.STATUS_LABEL[st], "evidence": ev})
        rules.append({"id": rid, "title": title, "checks": checks,
                      "gaps": sum(c["status"] in ("gap", "expired") for c in checks),
                      "good": sum(c["status"] in ("verified", "closed", "na") for c in checks),
                      "seen": sum(c["status"] == "seen" for c in checks), "total": len(checks)})

    # evidence
    evidence, ev_good, ev_total = [], 0, 0
    for area in core.evidence_areas():
        rows = []
        for fd in area["controls"]:
            if fd not in cat:
                continue
            st, ev = core.control_status(fd, last, decisions)
            d = decisions.get(fd) or {}
            owner = d.get("owner") or next((x["owner"] for x in findings if x["fd"] == fd), "")
            rows.append({"fd": fd, "control": cat[fd]["control"], "status": st, "label": core.STATUS_LABEL[st], "evidence": ev, "owner": owner})
        good = sum(r["status"] in ("verified", "na", "closed") for r in rows)
        ev_good += good
        ev_total += len(rows)
        evidence.append({"area": area["area"], "asks": area["asks"], "policies": area["policies"], "rows": rows, "good": good, "total": len(rows)})

    dec_rows = [{"fd": fd, "control": cat.get(fd, {}).get("control", fd), **_dec_view(d)} for fd, d in sorted(decisions.items())]
    for row in dec_rows:
        if row["status"] == "accepted" and row["until"] and not row["expired"]:
            row["days"] = (core.review_date(row["until"]) - today).days
    ch = _changes(hist)
    urgent = lambda s: (s["verified"]["red"] + s["verified"]["orange"]) if s.get("verified") else None
    exp = lambda s: len(s.get("safeguards_expected", []))
    decided = {fd for fd, dd in decisions.items() if not dd.get("expired") and dd["status"] in ("accepted", "na", "closed")}

    def urgent_now(s, latest):
        if not s.get("verified"):
            return None
        if not latest:
            return urgent(s)
        return sum(1 for x in s.get("detail", []) if x.get("tier") in ("red", "orange") and x["fd"] not in decided)

    trend = [{"date": nice(s["ts"]), "urgent": urgent_now(s, s is hist[-1]), "safe": round(100 * len(s.get("safeguards_seen", [])) / exp(s)) if exp(s) else 0,
              "leads": sum(s.get("candidates", {}).values()), "premortem": s.get("premortem_open")} for s in hist[-12:]]
    open_f = [f for f in findings if f["state"] == "open"]
    head = {
        "open": sum(f["tier"] in ("red", "orange") for f in open_f), "legal": sum(f["tier"] == "red" for f in open_f),
        "money": sum(f["tier"] == "yellow" for f in open_f), "evidence": round(100 * ev_good / ev_total) if ev_total else 0,
        "expired": sum(1 for d in decisions.values() if d.get("expired")), "leads": len(leads), "hasExam": has_exam,
        "closed": ch["closed"] if ch else [], "new": ch["new"] if ch else [], "since": nice(ch["since"]) if ch else "",
    }
    pm = None
    if last.get("premortem_answers") or last.get("premortem_open") is not None:
        pm = {"open": last.get("premortem_open"), "answers": [{"q": q, "a": a} for q, a in zip(core.PREMORTEM, last.get("premortem_answers") or "")]}
    return {"coverageWarning": core.coverage_warning(last), "asOf": today.isoformat(),
            "company": company, "exams": len(hist), "first": nice(hist[0]["ts"]), "last": nice(last["ts"]),
            "platforms": last.get("platforms", []), "version": last.get("version", ""), "renderer": RENDERER, "head": head, "rules": rules,
            "findings": findings, "leads": leads, "evidence": evidence, "decisions": dec_rows, "trend": trend,
            "changes": ch and {**ch, "since": nice(ch["since"])}, "premortem": pm,
            "notes": [{"date": nice(h["ts"]), "text": h["summary"]} for h in reversed(hist) if h.get("summary")][:6],
            "falsePositives": sum(1 for d in decisions.values() if d.get("false_positive")),
            "frameworks": [{k: v for k, v in f.items() if k != "rows"} for f in core.framework_readiness(last, decisions, cat)]}


def _page_from(where: list) -> str:
    for w in where:
        if "→" in w:
            return w.split("→", 1)[1].strip()
    return ""


def _dec_view(d):
    if not d:
        return None
    return {"status": d["status"], "label": core.DECISIONS.get(d["status"], d["status"]) + (" (expired)" if d.get("expired") else ""),
            "reason": d.get("reason", ""), "owner": d.get("owner", ""), "until": d.get("until", ""),
            "expired": bool(d.get("expired")), "fp": bool(d.get("false_positive")), "date": nice(d.get("ts", ""))}


def _changes(hist):
    if len(hist) < 2:
        return None
    prev, last = hist[-2], hist[-1]
    if any(core.coverage_warning(s) for s in (prev, last)):
        return None
    verified = "open" in prev and "open" in last
    ids = lambda s: set(s.get("open") or []) if verified else set(s.get("candidates", {}))
    a, b = ids(prev), ids(last)
    return {"kind": "verified findings" if verified else "scan leads", "closed": sorted(a - b), "new": sorted(b - a),
            "still": sorted(a & b), "since": prev["ts"][:10]}


FONT_FILES = (("Serif", 400, "source-serif-4-latin-400-normal"), ("Serif", 600, "source-serif-4-latin-600-normal"),
              ("Sans", 400, "ibm-plex-sans-latin-400-normal"), ("Sans", 500, "ibm-plex-sans-latin-500-normal"),
              ("Sans", 600, "ibm-plex-sans-latin-600-normal"), ("Mono", 400, "ibm-plex-mono-latin-400-normal"))


def _version() -> str:
    """The one version, from the VERSION file at the repo root."""
    try:
        return (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


RENDERER = _version()


def font_css() -> str:
    """Embed the OFL fonts so the page renders the same everywhere with no network."""
    out = []
    for fam, w, name in FONT_FILES:
        f = HERE.parent / "assets" / "fonts" / f"{name}.woff2"
        if f.exists():
            b = base64.b64encode(f.read_bytes()).decode()
            out.append(f"@font-face{{font-family:'FD {fam}';font-weight:{w};font-style:normal;font-display:swap;src:url(data:font/woff2;base64,{b}) format('woff2')}}")
    return "".join(out)


CSS = """
:root{--accent:#1F3328;--accent-soft:#E2E4DC;--bg:#F7F4EC;--card:#FFFDF7;--ink:#1F3328;--soft:#5B675F;--mute:#646D66;--chk:#848C84;--seen:#5F7568;--line:#DCD5C4;--faint:#EEE8DB;--red:#A63A2C;--amber:#8C6413;
--serif:'FD Serif',Charter,'Iowan Old Style',Georgia,serif;--sans:'FD Sans','Helvetica Neue',Arial,sans-serif;--mono:'FD Mono',ui-monospace,Menlo,monospace}
html[data-theme=dark]{--accent:#8FBF9F;--accent-soft:#2A3330;--bg:#141715;--card:#1C201D;--ink:#E8E6DD;--soft:#A8B0A8;--mute:#99A099;--chk:#6B736C;--seen:#9FB5A6;--line:#2E332F;--faint:#222723;--red:#E8897A;--amber:#D9A441}
html[data-theme=dark] img[alt$="logo"]{filter:brightness(0) invert(1);opacity:.9}
html[data-compact="1"] .row{padding:7px 8px}
html[data-compact="1"] .rmeta{display:none}
html[data-compact="1"] .figs b{font-size:30px}
.copybtn{float:right;margin-left:10px;background:none;border:1px solid var(--line);border-radius:4px;color:var(--soft);cursor:pointer;padding:2px 9px;line-height:1.5;font-size:12px;font-family:inherit}
.copybtn:hover{color:var(--ink);border-color:var(--ink)}
.cfgbtn{margin-left:10px;align-self:center;background:none;border:1px solid var(--line);border-radius:4px;color:var(--soft);cursor:pointer;padding:2px 8px;line-height:1.5;font-size:13px}
.cfgbtn:hover,.cfgbtn[aria-expanded=true]{color:var(--ink);border-color:var(--chk)}
.cfg{position:fixed;right:20px;bottom:20px;z-index:11;background:var(--card);border:1px solid var(--line);box-shadow:0 8px 30px rgba(0,0,0,.18);padding:16px 20px;font-size:13.5px;display:none;min-width:290px}
.cfg.on{display:block}.cfg h4{margin:0 0 10px;font-size:13px}
.cfg label{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:5px 0}
.cfg select{background:var(--card);border:1px solid var(--line);border-radius:3px;padding:2px 4px}
.cfg .foot{margin-top:10px;padding-top:9px;border-top:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;color:var(--mute);font-size:12px}
.cfg .foot button{background:none;border:none;color:var(--accent);cursor:pointer;padding:0;font-size:12px;text-decoration:underline}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.6 var(--sans);font-feature-settings:"kern","liga";-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
button,input,select{font:inherit;color:inherit}
b,strong{font-weight:600}
.num,.figs b,.cols b,.rc,.pm b,table td.n{font-variant-numeric:tabular-nums lining-nums}
.wrap{max-width:1060px;margin:0 auto;padding:36px 32px 72px}
.top{display:flex;justify-content:space-between;align-items:center;padding-bottom:12px;border-bottom:2px solid var(--accent);font-size:13px}.top .brand{display:flex;align-items:center;gap:10px}.top img{height:24px;width:auto;max-width:140px;display:block}
.top .k{font-weight:600}.top .k:last-child{font-weight:400;color:var(--soft)}
h1{font:600 40px/1.1 var(--serif);margin:30px 0 10px;letter-spacing:-.015em}
h2{font:600 21px/1.3 var(--serif);margin:0 0 4px;letter-spacing:-.005em}
.lede{font:400 19px/1.5 var(--serif);max-width:700px;margin:0;color:var(--ink)}
.lede em{font-style:normal;color:var(--red)}
.meta{color:var(--soft);font-size:13px;margin-top:10px}
nav{display:flex;gap:2px;margin:34px 0 0;border-bottom:1px solid var(--line);overflow-x:auto;position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 94%,transparent);backdrop-filter:blur(6px)}
.skip{position:absolute;left:-9999px}.skip:focus{left:16px;top:12px;z-index:9;background:var(--ink);color:#fff;padding:8px 12px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.kbd{font:400 11.5px var(--mono);border:1px solid var(--chk);border-bottom-width:2px;border-radius:3px;padding:0 5px;color:var(--soft);background:var(--card)}
.keys{position:fixed;right:20px;bottom:20px;z-index:10;background:var(--card);border:1px solid var(--line);box-shadow:0 8px 30px rgba(0,0,0,.12);padding:16px 20px;font-size:13.5px;display:none;min-width:260px}.keys.on{display:block}.keys h4{margin:0 0 8px;font-size:13px}.keys div{display:flex;justify-content:space-between;gap:16px;padding:3px 0}
.row[data-open]{cursor:pointer}.row[data-open]:hover .rtitle{text-decoration:underline;text-underline-offset:3px}
nav button{background:none;border:0;border-bottom:3px solid transparent;margin-bottom:-1px;padding:13px 16px 12px;cursor:pointer;color:var(--soft);white-space:nowrap;font-size:14px;font-weight:500}
nav button:hover{color:var(--ink)}
nav button[aria-selected=true]{color:var(--ink);border-color:var(--accent)}
nav button small{color:var(--mute);font-weight:400;margin-left:5px;font-size:12.5px;font-variant-numeric:tabular-nums}
.panel{display:none;padding-top:30px}.panel.on{display:block}
.figs{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin-bottom:38px}
.figs div{padding:18px 22px 20px 0}.figs div+div{padding-left:22px;border-left:1px solid var(--line)}
.figs .k{font-size:13px;font-weight:500;color:var(--soft)}
.figs b{display:block;font:600 44px/1 var(--serif);margin:8px 0 6px;letter-spacing:-.02em}
.figs .red b{color:var(--red)}.figs span{color:var(--soft);font-size:13px}
.sub{color:var(--soft);font-size:13.5px;margin:0 0 16px}
.rules button{display:grid;grid-template-columns:64px 1fr 220px 150px;gap:16px;align-items:center;width:100%;background:none;border:0;border-top:1px solid var(--line);padding:13px 6px;text-align:left;cursor:pointer}
.rules button:last-child{border-bottom:1px solid var(--line)}
.rules button:hover{background:var(--card)}
.rid{font-size:13px;color:var(--mute);font-variant-numeric:tabular-nums}
.rt{font:400 16.5px/1.35 var(--serif)}
.track{display:flex;gap:3px}.track i{flex:1;max-width:22px;height:10px;background:transparent;box-shadow:inset 0 0 0 1px var(--chk)}
.track i.gap,.track i.expired{background:var(--red)}.track i.lead{box-shadow:inset 0 0 0 2px var(--red);background:none}
.track i.gap,.track i.expired,.track i.verified,.track i.closed,.track i.seen,.track i.checked,.track i.na,.track i.accepted{box-shadow:none}.track i.verified,.track i.closed{background:var(--accent)}.track i.seen{background:var(--seen)}.track i.checked,.track i.na,.track i.accepted{background:var(--chk)}
.rc{font-size:13px;color:var(--soft);text-align:right}.rc b{color:var(--red)}
.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--soft);margin-top:12px}
.legend i{display:inline-block;width:12px;height:10px;margin-right:6px;vertical-align:-1px;box-shadow:inset 0 0 0 1px var(--chk)}
.two{display:grid;grid-template-columns:1.4fr 1fr;gap:40px;margin-top:42px}
.list{list-style:none;margin:0;padding:0}
.row{display:grid;grid-template-columns:96px 1fr auto;gap:16px;padding:13px 8px;border-top:1px solid var(--line);cursor:pointer;align-items:baseline}
.row:hover,.row.sel{background:var(--card)}.row.sel{box-shadow:inset 2px 0 0 var(--accent)}.row:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.sev{font-size:12.5px;font-weight:600;white-space:nowrap}
.sev::before{content:"";display:inline-block;width:3px;height:11px;margin-right:7px;vertical-align:-1px;background:currentColor}
.sev.red{color:var(--red)}.sev.orange{color:var(--amber)}.sev.yellow{color:var(--ink)}.sev.green,.sev.muted{color:var(--soft)}
.rtitle{font-weight:500}.rmeta{display:block;font-size:12.5px;color:var(--soft);margin-top:3px}
.fd{font:400 12px var(--mono);color:var(--mute)}
.tag{font-size:12px;border:1px solid var(--line);border-radius:2px;padding:1px 7px;color:var(--soft);white-space:nowrap;text-transform:capitalize}
.tools{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:16px;font-size:13.5px}
.tools input[type=search]{flex:1;min-width:200px;border:1px solid var(--line);border-radius:2px;background:var(--card);padding:7px 10px}
.tools input[type=search]:focus,.tools select:focus{outline:none;border-color:var(--ink)}
.tools label{display:flex;gap:6px;align-items:center;color:var(--soft)}.tools select{border:1px solid var(--line);border-radius:2px;background:var(--card);padding:7px 8px}
.seg{display:flex;border:1px solid var(--line);border-radius:2px;overflow:hidden}.seg button{background:var(--card);border:0;padding:6px 12px;cursor:pointer;font-size:13px;color:var(--soft)}
.seg button+button{border-left:1px solid var(--line)}.seg button[aria-pressed=true]{background:var(--accent);color:#fff}
html[data-theme=dark] .seg button[aria-pressed=true]{color:#141715}
.split{display:grid;grid-template-columns:1fr 1fr;gap:30px;align-items:start}
.detail{position:sticky;top:16px;background:var(--card);border:1px solid var(--line);padding:24px 26px;min-height:200px}
.detail h3{font:600 22px/1.3 var(--serif);margin:8px 0 16px;letter-spacing:-.01em}
.detail h4{font-size:12.5px;font-weight:600;color:var(--soft);margin:20px 0 4px}
.detail p{margin:0}.detail .body{white-space:pre-line}.detail .body ol,.detail .body pre{white-space:normal}.detail .body pre{white-space:pre}.detail ol{margin:4px 0 0;padding-left:20px}.detail li{margin-bottom:4px}
.detail .maps{font-size:13px;color:var(--soft)}
.detail pre{background:var(--faint);padding:10px 12px;overflow:auto;font-size:12.5px;margin:8px 0}
code{font:400 12.5px var(--mono);background:var(--faint);padding:1px 4px;border-radius:2px}
.cmd{display:block;font:400 12px/1.5 var(--mono);background:var(--faint);padding:8px 10px;margin-top:6px;word-break:break-all}
.empty{color:var(--soft);padding:24px 0}
.area{border-top:1px solid var(--line)}.area:last-child{border-bottom:1px solid var(--line)}
.area summary{display:grid;grid-template-columns:1fr 160px 70px;gap:16px;align-items:center;padding:15px 6px;cursor:pointer;list-style:none}
.area summary:hover{background:var(--card)}
.area summary::-webkit-details-marker{display:none}
.bar{height:6px;background:var(--faint);box-shadow:inset 0 0 0 1px var(--line)}.bar i{display:block;height:100%;background:var(--accent)}
.at{font:400 16.5px var(--serif)}.asks{display:block;font-size:12.5px;color:var(--soft);margin-top:2px}
table{width:100%;border-collapse:collapse;font-size:13.5px;margin:2px 0 16px}
td,th{padding:9px 8px;border-top:1px solid var(--faint);text-align:left;vertical-align:top}
th{font-size:12.5px;color:var(--soft);font-weight:600;border-top:0;border-bottom:1px solid var(--line)}
.st{font-size:12.5px;white-space:nowrap}.st.gap,.st.expired{color:var(--red);font-weight:600}.st.verified,.st.closed{font-weight:600}.st.unknown,.st.lead,.st.checked{color:var(--soft)}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:26px}.cols div{border-top:1px solid var(--ink);padding-top:10px}
.cols b{display:block;font:600 30px var(--serif)}.ids{font:400 12px var(--mono);color:var(--mute);word-spacing:4px}
svg text{font:400 11px var(--sans);fill:var(--soft)}
.pm{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}
.pm div{border:1px solid var(--line);background:var(--card);padding:10px 12px;font-size:12.5px;line-height:1.4}
.pm b{display:block;font:600 16px var(--serif);margin-bottom:4px}.pm .N{border-color:var(--red)}.pm .N b{color:var(--red)}.pm .D{border-style:dashed}
footer{margin-top:14px;padding-top:12px;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:16px;font-size:12.5px;color:var(--mute)}
.fwh{margin-top:44px}.fw{display:grid;grid-template-columns:repeat(3,1fr);gap:26px}.fw>div{border-top:2px solid var(--accent);padding-top:10px;display:flex;flex-direction:column;gap:6px}.fw>div.off{opacity:.55}.fwn{font-weight:500}.fw b.num{font:600 30px var(--serif)}.fw .rc b{color:var(--red);font-weight:600}.fw b small{font:400 14px var(--sans);color:var(--soft)}.fw .na{font-size:12.5px;color:var(--soft)}.fw .att{font-size:12px;color:var(--mute)}
.note{margin:0 0 34px;padding:20px 24px 18px;background:var(--card);border:1px solid var(--line);border-left:3px solid var(--accent)}.note{background:linear-gradient(90deg,var(--accent-soft),var(--card) 55%)}
.note figcaption{font-size:13px;font-weight:600}.note figcaption span{font-weight:400;color:var(--soft)}
.note blockquote{margin:8px 0 10px;font:400 18px/1.55 var(--serif);max-width:780px}.note .by{margin:0;font-size:12px;color:var(--mute)}
.notes{list-style:none;padding:0;margin:0}.notes li{display:grid;grid-template-columns:90px 1fr;gap:16px;padding:12px 0;border-top:1px solid var(--line)}.notes span{font-size:13px;color:var(--soft)}.notes p{margin:0;font:400 15.5px/1.55 var(--serif)}
.priv{margin:56px 0 0;padding:14px 16px;border:1px solid var(--line);background:var(--card);font-size:13px;color:var(--soft);max-width:760px}.priv b{color:var(--ink)}
@media (max-width:820px){.wrap{padding:24px 18px 56px}h1{font-size:32px}.split,.two{grid-template-columns:1fr}.detail{position:static}.rules button{grid-template-columns:1fr;gap:4px}.rc{text-align:left}.figs{grid-template-columns:repeat(3,1fr)}.figs div{padding:12px 8px 12px 0}.figs div+div{padding-left:10px}.figs b{font-size:30px}.figs span{font-size:12px}nav .hint{display:none!important}.cols,.fw{grid-template-columns:1fr}.pm{grid-template-columns:repeat(2,1fr)}.area summary{grid-template-columns:1fr}}
.coverage{border-left:4px solid var(--red);background:var(--card);padding:12px 16px;margin:16px 0;overflow-wrap:anywhere}
.queue-head,.results,#chips{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.queue-head,.results{margin-bottom:12px;color:var(--soft);font-size:13px}
.queue-head h2{margin:0 auto 0 0;color:var(--ink)}
.queue-head select,.results select,.results button,.back{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:6px 10px;cursor:pointer}
.queue{grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:1px;background:var(--line)}
.queue button{border:0;background:var(--bg);text-align:left;position:relative;padding:15px 16px 10px}
.queue button:enabled{cursor:pointer}.queue button:enabled:hover{background:var(--card)}
.queue button span:last-child{position:absolute;right:16px;color:var(--accent);width:10px;height:10px;border-right:2px solid;border-top:2px solid;transform:rotate(45deg);bottom:26px}
.queue button:disabled span:last-child{display:none}.queue button:disabled b{color:var(--mute)}
.queue .orange b{color:var(--amber)}.queue .expired b{color:var(--red)}
.results button{max-width:100%;overflow-wrap:anywhere;color:var(--accent)}
#clear{border:0;background:none;text-decoration:underline}
#count{margin-right:auto;font-variant-numeric:tabular-nums}
.decision-table{overflow:auto}.decision-table td{overflow-wrap:anywhere}
.panel,.detail,.row{scroll-margin-top:65px}.detail{top:64px}.row,.detail,.split>*,.two>*,.tools select{min-width:0;overflow-wrap:anywhere}
.tools select,.tools label{max-width:100%}.back{display:none}
@media(max-width:820px){
 .queue{grid-template-columns:repeat(2,minmax(0,1fr))}.queue button{padding:10px}
 .tools{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
 .tools input[type=search],.tools .seg,.tools .sub{grid-column:1/-1}
 .tools .sub{margin:0;grid-row:5}.tools label:last-child{grid-column:1/-1}
 .tools label:last-child select{flex:1}.tools select{width:100%}
 .seg{flex-wrap:wrap}.seg button{flex:auto;padding:10px 7px}
 .row{grid-template-columns:1fr auto;gap:6px}.row>span:nth-child(2){grid-row:2;grid-column:1/-1}
 .row .tag{white-space:normal}.detail{padding:16px}.back{display:inline-block;margin:0 0 14px}
 .split,.two{grid-template-columns:minmax(0,1fr)}.tools select{white-space:normal}
 .panel{overflow-wrap:anywhere}.panel table{display:block;overflow:auto}
}
@media print{.results,.back,.queue-head label,nav,.tools,.cfg,.cfgbtn,.copybtn{display:none}html[data-theme=dark]{--accent:#1F3328;--accent-soft:#E2E4DC;--bg:#FFF;--card:#FFF;--ink:#1F3328;--soft:#5B675F;--mute:#646D66;--chk:#848C84;--seen:#5F7568;--line:#DCD5C4;--faint:#EEE8DB;--red:#A63A2C;--amber:#8C6413}.panel{display:block!important;break-before:page}.detail{position:static}body{background:#fff}}
"""

BOOT = r"""
(function(){try{var c=JSON.parse(localStorage.getItem(%KEY%)||'{}');
var t=c.theme||'system';
if(t==='system')t=(window.matchMedia&&window.matchMedia('(prefers-color-scheme:dark)').matches)?'dark':'light';
var r=document.documentElement;r.setAttribute('data-theme',t);r.setAttribute('data-compact',c.compact?'1':'0');}catch(e){}})();
"""

JS = r"""
(function(){
var D=JSON.parse(document.getElementById('data').textContent);
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function $(s){return document.querySelector(s);}
var tabs=[].slice.call(document.querySelectorAll('nav button[data-tab]'));
var cur='overview';
function show(id,fd,push){if(!document.getElementById('tab-'+id))id='overview';cur=id;
 tabs.forEach(function(b){var on=b.dataset.tab===id;b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1;document.getElementById('tab-'+b.dataset.tab).classList.toggle('on',on);});
 var h='#'+id+(fd?'/'+fd:'');
 if(location.hash!==h){try{history[push?'pushState':'replaceState'](null,'',h);}catch(e){}}}
tabs.forEach(function(b,i){b.addEventListener('click',function(){show(b.dataset.tab,null,true);});
 b.addEventListener('keydown',function(e){var k=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!k)return;e.preventDefault();var n=tabs[(i+k+tabs.length)%tabs.length];n.focus();show(n.dataset.tab,null,true);});});
var CFGK=D.cfgKey||'fd.cfg';
var CFGD={theme:'system',tab:'overview',leads:false,compact:false};
var CFG={};for(var _k in CFGD)CFG[_k]=CFGD[_k];
try{var _raw=localStorage.getItem(CFGK);if(_raw){var _p=JSON.parse(_raw);
 if(_p&&typeof _p==='object'){for(var _j in CFGD)if(typeof _p[_j]===typeof CFGD[_j])CFG[_j]=_p[_j];}}}catch(e){}
if(!document.getElementById('tab-'+CFG.tab))CFG.tab=CFGD.tab;
function saveCfg(){try{localStorage.setItem(CFGK,JSON.stringify(CFG));}catch(e){}}
var MQ=window.matchMedia?window.matchMedia('(prefers-color-scheme:dark)'):null;
function applyCfg(){
 var th=CFG.theme==='system'?((MQ&&MQ.matches)?'dark':'light'):CFG.theme;
 document.documentElement.setAttribute('data-theme',th);
 document.documentElement.setAttribute('data-compact',CFG.compact?'1':'0');}
if(MQ&&MQ.addEventListener)MQ.addEventListener('change',function(){if(CFG.theme==='system')applyCfg();});
applyCfg();
function defaults(){return {sev:'all',owner:'all',rule:'all',q:'',leads:false,open:false};}
var F=defaults();
F.leads=!!CFG.leads;
var list=$('#flist'),det=$('#fdetail');
function sevClass(t){return ['red','orange','yellow','green'].indexOf(t)>=0?t:'';}
function rows(){
 var items=D.findings.map(function(f){return {k:'f',f:f};});
 if(F.leads||!D.head.hasExam)items=items.concat(D.leads.map(function(l){return {k:'l',f:l};}));
 var key=$('#sort').value;
 return items.filter(function(it){var f=it.f;
  if(F.open&&f.state!=='open')return false;
  if(F.sev==='lead'&&it.k!=='l')return false;
  if(F.sev!=='all'&&F.sev!=='lead'&&f.tier!==F.sev)return false;
  if(F.owner!=='all'&&(f.owner||'')!==F.owner)return false;
  if(F.rule!=='all'&&f.rule!==F.rule)return false;
  if(F.q){var hay=[f.fd,f.title,f.control,f.check,f.problem,f.page,(f.where||[]).join(' '),(f.locs||[]).join(' ')].join(' ').toLowerCase();if(hay.indexOf(F.q)<0)return false;}
  return true;
 }).sort(function(a,b){
  if(key==='owner')return (a.f.owner||'\uffff').localeCompare(b.f.owner||'\uffff');
  if(key==='until')return ((a.f.decision||{}).until||'9999-99-99').localeCompare((b.f.decision||{}).until||'9999-99-99');
  if(a.k!==b.k)return a.k==='f'?-1:1;
  var rank=['red','orange','yellow','green'];
  return rank.indexOf(a.f.tier)-rank.indexOf(b.f.tier);
 });
}
function syncFilters(){
 $('#q').value=F.q;$('#owner').value=F.owner;$('#rule').value=F.rule;
 if(lt)lt.checked=F.leads;
 document.querySelectorAll('#sev button').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.v===F.sev);});
}
function chips(n){
 var total=D.findings.length+((F.leads||!D.head.hasExam)?D.leads.length:0);
 $('#count').textContent=n+' of '+total+' results';
 var box=$('#chips');box.replaceChildren();
 function chip(k,label){
  var b=el('button',null,label+' ×');
  b.setAttribute('aria-label','Remove '+label);
  b.onclick=function(){F[k]=defaults()[k];syncFilters();render();(box.firstElementChild||$('#q')).focus();};
  box.appendChild(b);
 }
 if(F.open)chip('open','Open only');
 if(F.sev!=='all')chip('sev',$('#sev [aria-pressed=true]').textContent);
 if(F.owner!=='all')chip('owner',F.owner);
 if(F.rule!=='all')chip('rule',F.rule);
 if(F.q)chip('q',F.q);
 if(F.leads&&lt)chip('leads','Include leads');
 $('#clear').hidden=!box.childElementCount;
}
$('.skip').onclick=function(e){e.preventDefault();focusPanel('findings');};
$('#clear').onclick=function(){F=defaults();syncFilters();render();$('#q').focus();};
$('#sort').onchange=render;
function focusPanel(name){
 show(name,null,true);
 var panel=$('#tab-'+name);
 panel.focus({preventScroll:true});panel.scrollIntoView({block:'start'});
}
function decisionMatches(d,mode){
 if(mode==='all')return true;
 if(mode==='expired')return d.expired;
 return d.days!=null&&d.days<=Number(mode);
}
var dueFilter=$('#due-filter'),days=$('#window');
function filterDecisions(){
 var count=0;
 document.querySelectorAll('[data-decision]').forEach(function(row,i){
  row.hidden=!decisionMatches(D.decisions[i],dueFilter.value);
  if(!row.hidden)count++;
 });
 $('#decision-count').textContent=count+' of '+D.decisions.length+' decisions';
}
if(dueFilter){dueFilter.onchange=filterDecisions;filterDecisions();}
days.onchange=function(){
 var due=$('[data-priority="due"]');
 var count=D.decisions.filter(function(d){return decisionMatches(d,days.value);}).length;
 due.querySelector('b').textContent=count;due.disabled=!count;
};
document.querySelectorAll('[data-priority]').forEach(function(b){
 b.onclick=function(){
  var key=b.dataset.priority;
  if(key==='due'||key==='expired'){
   dueFilter.value=key==='due'?days.value:'expired';
   filterDecisions();focusPanel('decisions');return;
  }
  F=defaults();F.sev=key;F.open=key!=='lead';
  syncFilters();render();focusPanel('findings');
 };
});
function render(){
 list.innerHTML='';var r=rows();chips(r.length);
 if(!r.length){list.appendChild(el('li','empty','Nothing matches these filters.'));det.innerHTML='';det.appendChild(el('p','empty','Try a different filter or clear your search.'));return;}
 r.forEach(function(it,i){var f=it.f,li=el('li','row');li.tabIndex=0;
  var s=el('span','sev '+(it.k==='l'?'muted':sevClass(f.tier)),it.k==='l'?'Scan lead':f.tierLabel);
  var mid=el('span');var rt=el('span','rtitle');rich(rt,it.k==='l'?f.control:f.title);mid.appendChild(rt);
  var meta=[f.fd];if(f.page)meta.push(f.page);else if(it.k==='l'&&f.locs[0])meta.push(f.locs[0]);if(f.state&&f.state!=='open')meta.push((f.decision||{}).label||f.state);
  if(f.decision&&f.decision.until)meta.push('Review '+f.decision.until);
  mid.appendChild(el('span','rmeta',meta.join('  ·  ')));
  li.appendChild(s);li.appendChild(mid);li.appendChild(el('span','tag',it.k==='l'?'unverified':(f.owner||'unassigned')));
  li.setAttribute('role','button');li.dataset.fd=f.fd;li.addEventListener('click',function(){pick(it,li,true);});li.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(it,li,true);}});
  list.appendChild(li);});
 var want=[].filter.call(list.children,function(c){return c.dataset&&c.dataset.fd===picked;})[0]||list.children[0];
 if(want&&want.dataset.fd)pick(r[[].indexOf.call(list.children,want)],want,false);}
function openFinding(fd){F=defaults();syncFilters();
 if(!D.findings.some(function(f){return f.fd===fd;})&&D.leads.some(function(l){return l.fd===fd;})){F.leads=true;var lt=$('#leads');if(lt)lt.checked=true;}
 picked=fd;show('findings',fd,true);render();var li=list.querySelector('[data-fd="'+fd+'"]');if(li){li.focus({preventScroll:true});li.scrollIntoView({block:'nearest'});}}
function route(){var h=(location.hash||'').slice(1).split('/');var tab=h[0]||CFG.tab;
 if(tab==='findings'&&/^FD-[HE]?\d+$/.test(h[1]||'')){openFinding(h[1]);return;}
 show(document.getElementById('tab-'+tab)?tab:'overview',null,false);}
window.addEventListener('popstate',route);
function rich(b,text){String(text).split('`').forEach(function(p,i){b.appendChild(i%2?el('code',null,p):document.createTextNode(p));});}
function sec(h,body,isHtml){var w=el('div');w.appendChild(el('h4',null,h));var b=el('div','body');if(isHtml)b.innerHTML=body;else rich(b,body);w.appendChild(b);return w;}
var picked=null;
function pick(it,li,user){[].forEach.call(list.children,function(c){c.classList.remove('sel');c.removeAttribute('aria-current');});li.classList.add('sel');li.setAttribute('aria-current','true');picked=it.f.fd;
 if(user){show('findings',it.f.fd,false);}
 var f=it.f;det.innerHTML='';
 var cp=el('button','copybtn','\u29c9 Copy');cp.type='button';cp.title='Copy this finding as text, for a ticket or message';
 cp.addEventListener('click',function(){
  var t=[f.fd+' \u00b7 '+String(it.k==='l'?f.check:f.title)+' ['+(it.k==='l'?'Scan lead (unverified)':f.tierLabel)+']'];
  if(f.plain)t.push('In plain English: '+f.plain);if(f.problem)t.push('What\'s wrong: '+f.problem);
  var w=(f.page?['Page '+f.page]:[]).concat(f.where||f.locs||[]);if(w.length)t.push('Where: '+w.join(' \u00b7 '));
  if(f.law)t.push('The law: '+f.law);if(f.fix)t.push('Fix: '+f.fix);if(f.done)t.push('Closed when: '+f.done);
  var txt=t.join('\n').replace(/`/g,'');
  function ok(y){cp.textContent=y?'Copied \u2713':'Copy failed';setTimeout(function(){cp.textContent='\u29c9 Copy';},1600);}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(function(){ok(true);},function(){ok(false);});}
  else{var ta=document.createElement('textarea');ta.value=txt;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();var r=false;try{r=document.execCommand('copy');}catch(e){}document.body.removeChild(ta);ok(r);}});
 var back=el('button','back','← Back to list');
 back.onclick=function(){li.focus();li.scrollIntoView({block:'center'});};
 det.appendChild(back);det.appendChild(cp);
 det.appendChild(el('span','sev '+(it.k==='l'?'muted':sevClass(f.tier)),(it.k==='l'?'Scan lead':f.tierLabel)+'  ·  '+f.fd));
 det.appendChild(el('h3',null,it.k==='l'?f.check:f.title));
 if(it.k==='l'){det.appendChild(sec('Status','The scanner flagged this location. The doctor hasn\'t verified it yet. Run a full exam to confirm or dismiss it.'));
  if(f.locs.length)det.appendChild(sec('Where',f.locs.join('\n')));}
 else{if(f.plain)det.appendChild(sec('In plain English',f.plain));
  if(f.problem)det.appendChild(sec('What\'s wrong',f.problem));
  if(f.page||f.where.length)det.appendChild(sec('Where',(f.page?('Page '+f.page+'\n'):'')+f.where.join('\n')));
  if(f.law)det.appendChild(sec('The law',f.law));
  if(f.maps){var m=sec('Maps to',f.maps);m.className='maps';det.appendChild(m);}
  if(f.fix)det.appendChild(sec('Fix',f.fix));
  if(f.recipe)det.appendChild(sec('How to fix',f.recipe,true));
  if(f.done)det.appendChild(sec('Closed when',f.done));}
 var d=f.decision;
 if(d){det.appendChild(sec('Decision',d.label+(d.owner?' · '+d.owner:'')+(d.until?' · until '+d.until:'')+(d.reason?'\n'+d.reason:'')));}
 var c=el('div');c.appendChild(el('h4',null,'Record a decision'));
 c.appendChild(el('code','cmd','progress.py decide <repo> '+f.fd+' --status accepted --reason "..." --owner you --until YYYY-MM-DD'));
 c.appendChild(el('code','cmd','progress.py decide <repo> '+f.fd+' --fp --reason "why it\'s wrong"'));det.appendChild(c);
 if(user&&window.innerWidth<=820){back.focus({preventScroll:true});det.scrollIntoView({block:'start'});}
}
[].forEach.call(document.querySelectorAll('#sev button'),function(b){b.addEventListener('click',function(){F.sev=b.dataset.v;[].forEach.call(b.parentNode.children,function(x){x.setAttribute('aria-pressed',x===b);});render();});});
$('#q').addEventListener('input',function(e){F.q=e.target.value.trim().toLowerCase();render();});
$('#owner').addEventListener('change',function(e){F.owner=e.target.value;render();});
$('#rule').addEventListener('change',function(e){F.rule=e.target.value;render();});
var lt=$('#leads');if(lt){lt.checked=F.leads;lt.addEventListener('change',function(e){F.leads=e.target.checked;render();});}
var cfgBox=$('#cfg'),cfgBtn=$('#cfgbtn');
function cfgOpen(on){if(!cfgBox)return;cfgBox.classList.toggle('on',on);cfgBtn.setAttribute('aria-expanded',on?'true':'false');
 if(on)cfgBox.querySelector('select,input').focus();}
function syncCfgUI(){if(!cfgBox)return;$('#c-theme').value=CFG.theme;$('#c-tab').value=CFG.tab;
 $('#c-leads').checked=!!CFG.leads;$('#c-compact').checked=!!CFG.compact;}
if(cfgBtn){cfgBtn.addEventListener('click',function(){cfgOpen(!cfgBox.classList.contains('on'));});
 $('#c-theme').addEventListener('change',function(e){CFG.theme=e.target.value;applyCfg();saveCfg();});
 $('#c-tab').addEventListener('change',function(e){CFG.tab=e.target.value;saveCfg();});
 $('#c-leads').addEventListener('change',function(e){CFG.leads=e.target.checked;saveCfg();
  F.leads=CFG.leads;if(lt)lt.checked=CFG.leads;render();});
 $('#c-compact').addEventListener('change',function(e){CFG.compact=e.target.checked;applyCfg();saveCfg();});
 $('#c-reset').addEventListener('click',function(){for(var k in CFGD)CFG[k]=CFGD[k];
  try{localStorage.removeItem(CFGK);}catch(e){}applyCfg();syncCfgUI();
  F.leads=CFG.leads;if(lt)lt.checked=CFG.leads;render();});
 syncCfgUI();}
[].forEach.call(document.querySelectorAll('[data-rule]'),function(b){b.addEventListener('click',function(){F=defaults();F.rule=b.dataset.rule;F.leads=D.leads.some(function(l){return l.rule===F.rule;});syncFilters();render();focusPanel('findings');});});
[].forEach.call(document.querySelectorAll('[data-open]'),function(b){b.tabIndex=0;b.setAttribute('role','link');
 b.addEventListener('click',function(){openFinding(b.dataset.open);});b.addEventListener('keydown',function(e){if(e.key==='Enter')openFinding(b.dataset.open);});});
var keys=$('#keys');
document.addEventListener('keydown',function(e){var tag=(e.target.tagName||'').toLowerCase();
 if(e.key==='Escape'){keys.classList.remove('on');cfgOpen(false);if(tag==='input')e.target.blur();return;}
 if(tag==='input'||tag==='select'||tag==='textarea'||e.metaKey||e.ctrlKey||e.altKey)return;
 if(e.key==='?'){keys.classList.toggle('on');return;}
 if(e.key==='g'){cfgOpen(!cfgBox.classList.contains('on'));return;}
 if(/^[1-5]$/.test(e.key)){var b=tabs[+e.key-1];if(b){show(b.dataset.tab,null,true);b.focus();}return;}
 if(e.key==='/'){e.preventDefault();show('findings',null,true);$('#q').focus();return;}
 if((e.key==='j'||e.key==='k')&&cur==='findings'){var items=[].filter.call(list.children,function(c){return c.dataset&&c.dataset.fd;});
  var i=items.indexOf(list.querySelector('.sel'));var n=items[Math.max(0,Math.min(items.length-1,i+(e.key==='j'?1:-1)))];if(n){n.click();if(window.innerWidth>820)n.focus();}}});
render();
route();window.scrollTo(0,0);
})();
"""


def render(company: str, hist: list[dict], decisions_raw: list[dict], theme: dict | None = None) -> str:
    d = build(company, hist, decisions_raw)
    e = lambda s: html.escape(str(s), quote=True)
    hd = d["head"]
    cfg_key = "fd.cfg." + (re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-") or "dashboard")
    d["cfgKey"] = cfg_key
    js = JS.strip()
    sha = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    # Runs in <head> so a saved dark theme is applied before the first paint, with no flash.
    boot = (BOOT.strip().replace("%KEY%", json.dumps(cfg_key)))
    bsha = base64.b64encode(hashlib.sha256(boot.encode()).digest()).decode()
    # Escape every markup character so nothing in the data can start or end a tag (OWASP JSON-in-HTML).
    data = (json.dumps(d, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))

    if d["coverageWarning"]:
        s = "Coverage is limited. Review the scan before relying on these results."
    elif hd["hasExam"]:
        s = f"<em>{hd['open']} issue{'s' if hd['open'] != 1 else ''}</em> to resolve before launch" if hd["open"] else "Nothing blocking launch in the last exam"
        if hd["legal"]:
            s += f", {hd['legal']} needing legal review"
        s += "."
    else:
        s = f"{hd['leads']} scan lead{'s' if hd['leads'] != 1 else ''} waiting for a full exam."
    if hd["closed"]:
        s += f" {len(hd['closed'])} closed since {e(hd['since'])}."
    if not d["coverageWarning"]:
        s += f" Evidence is {hd['evidence']}% ready for a bank review."
    if hd["expired"]:
        s += f" <em>{hd['expired']} decision{'s have' if hd['expired'] != 1 else ' has'} expired.</em>"

    owners = sorted({f["owner"] for f in d["findings"] if f["owner"]})
    rules_present = [r for r in d["rules"]]
    th = theme or {}
    theme_css = ""
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", th.get("accent") or "") and re.fullmatch(r"#[0-9A-Fa-f]{6}", th.get("accent_soft") or ""):
        theme_css = (f":root{{--accent:{th['accent']};--accent-soft:{th['accent_soft']}}}"
                     f"html[data-theme=dark]{{--accent:{dark_accent(th['accent'])}}}")
    if not str(th.get("logo") or "").startswith(("data:image/svg+xml;base64,", "data:image/png;base64,", "data:image/webp;base64,")):
        th = {**th, "logo": None}
    o = []
    a = o.append
    a('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">')
    a(f"<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; script-src 'sha256-{sha}' 'sha256-{bsha}'\">")
    a('<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">')
    a(f"<title>{e(company)} · Compliance</title><style>{font_css()}{CSS}{theme_css}</style>")
    a(f"<script>{boot}</script></head><body><div class=\"wrap\">")
    logo = f'<img src="{e(th["logo"])}" alt="{e(company)} logo">' if th.get("logo") else ""
    a(f'<div class="top"><span class="brand">{logo}<span class="k">Compliance</span></span><span class="k">Last exam {e(d["last"])}</span></div>')
    a(f"<h1>{e(company)} compliance</h1><p class=\"lede\">{s}</p>")
    a(f'<div class="meta">{d["exams"]} exam{"s" if d["exams"] != 1 else ""} since {e(d["first"])} · {e(", ".join(d["platforms"]) or "no platforms detected")}</div>')
    if d["coverageWarning"]:
        a(f'<div class="coverage" role="alert">{e(d["coverageWarning"])}</div>')
    n_open = sum(f["state"] == "open" for f in d["findings"])
    a('<a class="skip" href="#findings">Skip to findings</a><nav role="tablist" aria-label="Dashboard sections">'
      '<button data-tab="overview" role="tab" id="t-overview" aria-controls="tab-overview" aria-selected="true">Overview</button>'
      f'<button data-tab="findings" role="tab" id="t-findings" aria-controls="tab-findings" aria-selected="false" tabindex="-1">Findings<small>{n_open if hd["hasExam"] else len(d["leads"])}</small></button>'
      f'<button data-tab="evidence" role="tab" id="t-evidence" aria-controls="tab-evidence" aria-selected="false" tabindex="-1">Evidence<small>{hd["evidence"]}%</small></button>'
      f'<button data-tab="decisions" role="tab" id="t-decisions" aria-controls="tab-decisions" aria-selected="false" tabindex="-1">Decisions<small>{len(d["decisions"])}</small></button>'
      '<button data-tab="history" role="tab" id="t-history" aria-controls="tab-history" aria-selected="false" tabindex="-1">History</button>'
      '<span class="hint" style="margin-left:auto;align-self:center;font-size:12.5px;color:var(--soft);white-space:nowrap">Press <span class="kbd">?</span> for shortcuts</span>'
      '<button class="cfgbtn" id="cfgbtn" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="cfg" title="Settings (g)">\u2699 Settings</button></nav>'
      '<div class="keys" id="keys" role="dialog" aria-label="Keyboard shortcuts"><h4>Keyboard shortcuts</h4>'
      + "".join(f'<div><span>{x}</span><span class="kbd">{k}</span></div>' for k, x in
                [("1–5", "Switch tab"), ("/", "Search findings"), ("j / k", "Next / previous finding"), ("← →", "Move between tabs"), ("g", "Settings"), ("Esc", "Close this")]) + '</div>'
      '<div class="cfg" id="cfg" role="dialog" aria-label="Dashboard settings"><h4>Settings</h4>'
      '<label for="c-theme">Appearance<select id="c-theme">'
      '<option value="system">Match system</option><option value="light">Light</option><option value="dark">Dark</option>'
      '</select></label>'
      '<label for="c-tab">Open on<select id="c-tab">'
      '<option value="overview">Overview</option><option value="findings">Findings</option>'
      '<option value="evidence">Evidence</option><option value="decisions">Decisions</option>'
      '<option value="history">History</option></select></label>'
      '<label for="c-leads">Show unverified scan leads<input type="checkbox" id="c-leads"></label>'
      '<label for="c-compact">Compact rows<input type="checkbox" id="c-compact"></label>'
      '<div class="foot"><span>Saved in this browser only</span><button type="button" id="c-reset">Reset</button></div>'
      '</div>')

    # overview
    a('<section id="tab-overview" class="panel on" role="tabpanel" aria-labelledby="t-overview" tabindex="0">')
    a('<div class="queue-head"><h2>Needs attention</h2>'
      f'<span>As of {d["asOf"]}</span><label>Review window <select id="window">'
      '<option value="7">7 days</option><option value="14" selected>14 days</option>'
      '<option value="30">30 days</option></select></label></div>')
    priorities = ([("red", "Legal review", hd["legal"]), ("orange", "Before launch", hd["open"] - hd["legal"])]
                  if hd["hasExam"] else [("lead", "Unverified leads", hd["leads"])])
    priorities += [("due", "Acceptances due", sum(r.get("days", 99) <= 14 for r in d["decisions"])),
                   ("expired", "Expired decisions", hd["expired"])]
    a('<div class="figs queue">')
    for key, label, count in priorities:
        a(f'<button data-priority="{key}" class="{key}"{"" if count else " disabled"}>'
          f'<span class="k">{label}</span><b>{count}</b><span aria-hidden="true"></span></button>')
    a('</div>')
    if d.get("notes") and hist[-1].get("summary"):
        n0 = d["notes"][0]
        a(f'<figure class="note"><figcaption>Doctor\'s note <span>· {e(n0["date"])}</span></figcaption><blockquote>{e(n0["text"])}</blockquote>'
          '<p class="by">Written by the AI that ran the exam, from verified findings. Check it against the findings before you rely on it.</p></figure>')
    a('<h2>Readiness by playbook rule</h2><p class="sub">One block per check. Select a rule to see its findings.</p><div class="rules">')
    for r in rules_present:
        segs = "".join(f'<i class="{c["status"]}" title="{e(c["fd"])} · {e(c["control"])} · {e(c["label"])}"></i>' for c in r["checks"])
        cnt = (f'<b>{r["gaps"]} gap{"s" if r["gaps"] != 1 else ""}</b> · ' if r["gaps"] else "") + f'{r["good"]} of {r["total"]} done'
        a(f'<button data-rule="{e(r["id"])}"><span class="rid">{e(r["id"])}</span><span class="rt">{e(r["title"])}</span>'
          f'<span class="track" aria-hidden="true">{segs}</span><span class="rc">{cnt}</span></button>')
    a('</div><div class="legend"><span><i style="background:var(--red);box-shadow:none"></i>Gap</span><span><i style="box-shadow:inset 0 0 0 1.5px var(--red);background:none"></i>Scan lead</span>'
      '<span><i style="background:var(--accent);box-shadow:none"></i>Verified</span><span><i style="background:var(--seen);box-shadow:none"></i>Seen in code</span>'
      '<span><i style="background:var(--chk);box-shadow:none"></i>Checked / decided</span><span><i></i>Needs evidence</span></div>')
    fws = d.get("frameworks") or []
    if fws:
        a('<h2 class="fwh">Framework readiness</h2><p class="sub">Controls this tool can check in code, with evidence from your exams. '
          'Readiness, not certification.</p><div class="fw">')
        for f in fws:
            gap = f' · <b>{f["gaps"]} gap{"s" if f["gaps"] != 1 else ""}</b>' if f["gaps"] else ""
            note = "" if f["applies"] else '<span class="na">Probably not in scope for this product</span>'
            a(f'<div class="{"" if f["applies"] else "off"}"><span class="fwn">{e(f["name"])}</span>'
              f'<b class="num">{f["good"]}<small> of {f["total"]}</small></b>'
              f'<span class="bar"><i style="width:{f["pct"]}%"></i></span>'
              f'<span class="rc" style="text-align:left">controls evidenced{gap}</span>{note}'
              f'<span class="att">{e(f["attest"])}</span></div>')
        a('</div>')
    top = [f for f in d["findings"] if f["state"] == "open"][:3]
    a('<div class="two"><div><h2>Do next</h2><p class="sub">Most urgent open items from the last exam.</p><ul class="list">')
    if top:
        for f in top:
            a(f'<li class="row" data-open="{e(f["fd"])}"><span class="sev {e(f["tier"] if f["tier"] in ("red", "orange", "yellow", "green") else "")}">{e(f["tierLabel"])}</span>'
              f'<span><span class="rtitle">{e(f["title"])}</span><span class="rmeta">{e(f["fd"])}{("  ·  " + e(f["page"])) if f["page"] else ""}</span></span><span class="tag">{e(f["owner"] or "unassigned")}</span></li>')
    elif hd["hasExam"]:
        a('<li class="empty">No open items in this exam.</li>')
    else:
        a('<li class="empty">No verified findings yet. Run a full exam and record it with <code>--exam</code>.</li>')
    a("</ul></div><div><h2>Since last exam</h2>")
    if d["changes"]:
        c = d["changes"]
        a(f'<p class="sub">Compared with {e(c["since"])} on {e(c["kind"])}.</p><div class="cols" style="grid-template-columns:1fr 1fr">'
          f'<div><span class="k">Closed</span><b>{len(c["closed"])}</b><span class="ids">{e(" ".join(c["closed"]) or "—")}</span></div>'
          f'<div><span class="k">New</span><b>{len(c["new"])}</b><span class="ids">{e(" ".join(c["new"]) or "—")}</span></div></div>')
    elif len(hist) > 1:
        a('<p class="sub">A scan has limited coverage. Compare two complete snapshots to confirm changes.</p>')
    else:
        a('<p class="sub">Record a second exam to see what changed.</p>')
    a("</div></div></section>")

    # findings
    a('<section id="tab-findings" class="panel" role="tabpanel" aria-labelledby="t-findings" tabindex="0"><div class="tools"><input id="q" type="search" placeholder="Search checks, pages, files…" aria-label="Search findings">'
      '<div class="seg" id="sev" role="group" aria-label="Severity">'
      '<button data-v="all" aria-pressed="true">All</button><button data-v="red" aria-pressed="false">Legal</button>'
      '<button data-v="orange" aria-pressed="false">Before launch</button><button data-v="yellow" aria-pressed="false">Money</button>'
      '<button data-v="green" aria-pressed="false">Tidy</button>' + ('' if hd["hasExam"] else '<button data-v="lead" aria-pressed="false">Leads</button>') + '</div>'
      '<select id="owner" aria-label="Owner"><option value="all">Any owner</option>' + "".join(f'<option value="{e(x)}">{e(x.capitalize())}</option>' for x in owners) + '</select>'
      '<select id="rule" aria-label="Playbook rule"><option value="all">Any rule</option>' + "".join(f'<option value="{e(r["id"])}">{e(r["id"])} · {e(r["title"])}</option>' for r in rules_present) + '</select>'
      + (f'<label class="sub" style="margin:0"><input id="leads" type="checkbox"> include {len(d["leads"])} unverified scan leads</label>' if hd["hasExam"] and d["leads"] else "")
      + '<label>Sort <select id="sort"><option value="severity">Severity</option><option value="owner">Owner</option>'
      '<option value="until">Review deadline</option></select></label></div>'
      '<div class="results"><span id="count" role="status" aria-atomic="true"></span><div id="chips"></div>'
      '<button id="clear" hidden>Clear all filters</button></div>'
      '<div class="split"><ul class="list" id="flist"></ul><aside class="detail" id="fdetail" aria-label="Selected finding" tabindex="-1"></aside></div></section>')

    # evidence
    a('<section id="tab-evidence" class="panel" role="tabpanel" aria-labelledby="t-evidence" tabindex="0"><h2>Evidence for a bank review</h2><p class="sub">Grouped the way sponsor-bank due diligence asks for it (2023 interagency third-party guidance). '
      'Generate editable policy drafts with <code>evidence.py &lt;repo&gt; --out &lt;folder&gt;</code>.</p>')
    for ar in d["evidence"]:
        pct = round(100 * ar["good"] / ar["total"]) if ar["total"] else 0
        a(f'<details class="area"><summary><span><span class="at">{e(ar["area"])}</span><span class="asks">{e(ar["asks"])}</span></span>'
          f'<span class="bar" aria-label="{pct}% in place"><i style="width:{pct}%"></i></span><span class="rc">{ar["good"]}/{ar["total"]}</span></summary><table>'
          '<tr><th>Control</th><th>Status</th><th>Evidence</th><th>Owner</th></tr>')
        for r in ar["rows"]:
            a(f'<tr><td><span class="fd">{e(r["fd"])}</span> {e(r["control"])}</td><td class="st {e(r["status"])}">{e(r["label"])}</td>'
              f'<td class="fd">{e(r["evidence"] or "—")}</td><td>{e(r["owner"] or "—")}</td></tr>')
        a(f'</table><p class="sub">Policy draft: {e(", ".join(ar["policies"]))}</p></details>')
    a("</section>")

    # decisions
    a('<section id="tab-decisions" class="panel" role="tabpanel" aria-labelledby="t-decisions" tabindex="0"><h2>Decisions</h2><p class="sub">Accepted risks, not-applicable calls and false positives, each with an owner and reason. Banks like seeing these written down.</p>')
    if d["decisions"]:
        a('<div class="results"><label>Show <select id="due-filter"><option value="all">All decisions</option>'
          '<option value="expired">Expired decisions</option>'
          + "".join(f'<option value="{n}">Acceptances due within {n} days</option>' for n in (7, 14, 30))
          + '</select></label><span role="status" id="decision-count"></span></div>')
        a('<div class="decision-table"><table><tr><th>Check</th><th>Decision</th><th>Owner</th><th>Until</th><th>Reason</th></tr>')
        for r in d["decisions"]:
            a(f'<tr data-decision="{e(r["fd"])}"><td><span class="fd">{e(r["fd"])}</span> {e(r["control"])}</td><td class="st {"expired" if r["expired"] else ""}">{e(r["label"])}</td>'
              f'<td>{e(r["owner"] or "—")}</td><td>{e(r["until"] or "—")}</td><td>{e(r["reason"] or "—")}</td></tr>')
        a("</table></div>")
        if d["falsePositives"]:
            a(f'<p class="sub">{d["falsePositives"]} false positive{"s" if d["falsePositives"] != 1 else ""} logged. These tell you which checks need tuning.</p>')
    else:
        a('<p class="empty">No decisions yet. From a finding, use <code>progress.py decide</code> to accept a risk, mark it not applicable, or flag a false positive.</p>')
    a("</section>")

    # history
    a('<section id="tab-history" class="panel" role="tabpanel" aria-labelledby="t-history" tabindex="0"><h2>Trend</h2><p class="sub"><span style="color:#B03A2E">●</span> open legal + pre-launch issues &nbsp; ○ share of expected safeguards seen. Hover a point for values.</p>')
    a(_chart(d["trend"]))
    if d["notes"] and (len(d["notes"]) > 1 or not hist[-1].get("summary")):
        a('<h2 style="margin-top:36px">Doctor\'s notes</h2><p class="sub">What each exam concluded, newest first.</p><ol class="notes">'
          + "".join(f'<li><span>{e(n["date"])}</span><p>{e(n["text"])}</p></li>' for n in d["notes"]) + '</ol>')
    if d["premortem"]:
        pm = d["premortem"]
        a(f'<h2 style="margin-top:34px">Pre-mortem</h2><p class="sub">{e(pm["open"])} of 10 still open. Don\'t know counts as no.</p>')
        if pm["answers"]:
            a('<div class="pm">' + "".join(f'<div class="{e(x["a"])}"><b>{i} · {"Yes" if x["a"] == "Y" else "No" if x["a"] == "N" else "Don’t know"}</b>{e(x["q"])}</div>'
                                        for i, x in enumerate(pm["answers"], 1)) + "</div>")
    a("</section>")

    a('<p class="priv"><b>Private by design.</b> This page was built on your computer. It holds check IDs, file locations and your team\'s notes, never source code, secrets or customer data, and it makes no network requests. History stays in <code>~/.fintech-doctor</code> on this machine until you run <code>progress.py forget</code>.</p>')
    a(f'<p class="sub" style="margin-top:18px">Updated {e(datetime.now().strftime("%b %d, %Y %H:%M"))}. This page rebuilds itself whenever a fix is rechecked, '
      'a decision is recorded or a new exam runs; just refresh the tab.</p>')
    a('<footer><span>Engineering triage: leads and verified findings, not a legal opinion or a compliance certification.</span>'
      f'<span>{("Theme: " + e(th["source"]) + " · ") if th.get("source") not in (None, "default") else ""}Fintech Doctor v{e(d["renderer"])}</span></footer></div>')
    a(f'<script type="application/json" id="data">{data}</script><script>{js}</script></body></html>')
    return "".join(o)


def _chart(trend):
    W, H, L, R, B = 680, 190, 30, 44, 26
    n = len(trend)
    xs = [L + (i * (W - L - R) / (n - 1) if n > 1 else (W - L - R) / 2) for i in range(n)]
    umax = max([t["urgent"] for t in trend if t["urgent"] is not None] + [1])
    yu = lambda v: 12 + (H - B - 12) * (1 - v / umax)
    ys = lambda v: 12 + (H - B - 12) * (1 - v / 100)
    g = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Trend">']
    for f in (0, .5, 1):
        y = 12 + (H - B - 12) * f
        g.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#EDE7DA"/>')
    g.append(f'<text x="0" y="16" style="fill:#B03A2E">{umax}</text><text x="0" y="{H - B:.0f}" style="fill:#B03A2E">0</text>')
    g.append(f'<text x="{W}" y="16" text-anchor="end">100%</text><text x="{W}" y="{H - B:.0f}" text-anchor="end">0%</text>')
    g.append('<polyline fill="none" stroke="#22362B" stroke-width="1.6" points="' + " ".join(f"{x:.1f},{ys(t['safe']):.1f}" for x, t in zip(xs, trend)) + '"/>')
    pts = [(x, t) for x, t in zip(xs, trend) if t["urgent"] is not None]
    if pts:
        g.append('<polyline fill="none" stroke="#B03A2E" stroke-width="2" points="' + " ".join(f"{x:.1f},{yu(t['urgent']):.1f}" for x, t in pts) + '"/>')
    for x, t in zip(xs, trend):
        tip = html.escape(f"{t['date']} · open legal + pre-launch: {'—' if t['urgent'] is None else t['urgent']} · safeguards seen: {t['safe']}% · scan leads: {t['leads']}")
        if t["urgent"] is not None:
            g.append(f'<circle cx="{x:.1f}" cy="{yu(t["urgent"]):.1f}" r="4.5" fill="#B03A2E"><title>{tip}</title></circle>')
        g.append(f'<circle cx="{x:.1f}" cy="{ys(t["safe"]):.1f}" r="4" fill="#F8F5EE" stroke="#22362B" stroke-width="1.5"><title>{tip}</title></circle>')
        g.append(f'<text x="{x:.1f}" y="{H - 6}" text-anchor="middle">{html.escape(t["date"])}</text>')
    g.append("</svg>")
    return "".join(g)
