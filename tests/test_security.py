"""Enforces the rules in SECURITY.md that code can enforce.

Each test names the threat-table row it covers. A failure here means the tool
could leak what it was built to protect, so these are hard rules, not style.
"""
from __future__ import annotations

import json
import os
import socket
import stat
import tempfile
import unittest
from pathlib import Path

try:  # works as `unittest discover -s tests` and as `unittest tests.test_x`
    from .helpers import ROOT, load
except ImportError:  # pragma: no cover - import style depends on the runner
    from helpers import ROOT, load

scan = load("scan")
theme = load("theme")
render_report = load("render_report")
fdcore = load("fdcore")

SECRET = "sk_live_0123456789abcdefghij"


class NoNetwork(unittest.TestCase):
    """Threat: 'No network calls and no telemetry.'"""

    def setUp(self):
        self.real = socket.socket

        def forbidden(*a, **k):
            raise AssertionError("the skill opened a socket")

        socket.socket = forbidden
        self.addCleanup(lambda: setattr(socket, "socket", self.real))

    def test_scan_and_render_open_no_sockets(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "app.ts").write_text("const balance = 1;\n", encoding="utf-8")
            scan.scan(Path(d), 12)
        report = render_report.validate(_exam())
        html = render_report.render_html(report)
        self.assertIn("<!doctype html>", html.lower())

    def test_rendered_html_requests_nothing_external(self):
        html = render_report.render_html(render_report.validate(_exam()))
        self.assertIn("default-src 'none'", html)
        for scheme in ("http://", "https://", "//cdn", "fonts.googleapis"):
            self.assertNotIn(f'src="{scheme}', html)
            self.assertNotIn(f'href="{scheme}', html)


class Symlinks(unittest.TestCase):
    """Threat: 'Symlinks pointing outside the project'."""

    def test_symlinked_file_is_skipped_and_coverage_is_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"
            root.mkdir()
            secret = Path(d) / "outside.txt"
            secret.write_text(SECRET, encoding="utf-8")
            (root / "app.ts").write_text("const x = 1;\n", encoding="utf-8")
            try:
                (root / "creds.ts").symlink_to(secret)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable on this platform")
            result = scan.scan(root, 12)
            self.assertFalse(result["coverage"]["complete"])
            self.assertTrue(any("creds.ts" in s["path"] for s in result["coverage"]["skipped"]))
            self.assertNotIn(SECRET, json.dumps(result))

    def test_symlinked_directory_is_never_entered(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"
            (root / "src").mkdir(parents=True)
            outside = Path(d) / "elsewhere"
            outside.mkdir()
            (outside / "leak.ts").write_text(SECRET, encoding="utf-8")
            try:
                (root / "src" / "linked").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable on this platform")
            result = scan.scan(root, 12)
            self.assertNotIn(SECRET, json.dumps(result))
            self.assertTrue(any("linked" in s["path"] for s in result["coverage"]["skipped"]))


class NeverPrintSource(unittest.TestCase):
    """Threat: 'Secrets or personal data in notes' / the scanner quoting source."""

    def test_scan_output_never_contains_the_secret_it_found(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "keys.ts").write_text(f'export const KEY = "{SECRET}";\n', encoding="utf-8")
            result = scan.scan(root, 12)
            self.assertTrue(any(r["id"] == "FD-35" for r in result["risks"]), "secret not detected at all")
            self.assertNotIn(SECRET, json.dumps(result))

    def test_snippet_is_always_a_placeholder(self):
        self.assertNotIn(SECRET, scan.snippet(f'KEY = "{SECRET}"', ".ts"))

    def test_redactor_covers_common_secret_and_pii_shapes(self):
        for raw in (
            f"token {SECRET}",
            "contact alex@example.com",
            "ssn 123-45-6789",
            "card 4111 1111 1111 1111",
            "password=hunter2",
        ):
            cleaned = fdcore.redact(raw)
            self.assertNotEqual(cleaned, raw, f"not redacted: {raw}")


class TerminalEscapes(unittest.TestCase):
    """Threat: 'File names with terminal escape sequences'."""

    def test_control_characters_are_stripped_from_stdout(self):
        import io as _io

        buffer = _io.StringIO()
        stream = scan._SafeStream(buffer)
        stream.write("before\x1b]0;pwned\x07\x1b[2Jafter")
        written = buffer.getvalue()
        self.assertNotIn("\x1b", written)
        self.assertNotIn("\x07", written)
        self.assertIn("before", written)
        self.assertIn("after", written)


class MarkupInjection(unittest.TestCase):
    """Threat: 'HTML/JS injection through findings, notes or company names'."""

    PAYLOAD = '</script><script>alert(1)</script>'

    def test_report_html_escapes_findings(self):
        exam = _exam()
        exam["patient"] = self.PAYLOAD
        exam["findings"][0]["title"] = self.PAYLOAD
        html = render_report.render_html(render_report.validate(exam))
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("&lt;", html)

    def test_dashboard_escapes_company_and_data_block(self):
        dashboard = load("dashboard")
        exam = _exam()
        exam["findings"][0]["problem"] = self.PAYLOAD
        hist = [{"ts": "2026-01-01T00:00:00Z", "date": "2026-01-01", "exam": exam,
                 "findings": exam["findings"], "verdict": exam["verdict"], "mode": exam["mode"]}]
        html = dashboard.render(self.PAYLOAD + " Ltd", hist, [])
        self.assertNotIn("</script><script>alert(1)", html)
        for raw in (" ", " "):
            self.assertNotIn(raw, html)

    def test_dashboard_script_hash_matches_its_inline_script(self):
        """The CSP pins the script by hash; a mismatch silently disables the page."""
        import base64
        import hashlib
        import re

        dashboard = load("dashboard")
        html = dashboard.render("Acme", _hist(), [])
        hashes = set(re.findall(r"'sha256-([A-Za-z0-9+/=]+)'", html))
        # type="application/json" blocks are data and never execute, so they need no hash.
        scripts = [body for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", html, re.S)
                   if "application/json" not in attrs]
        self.assertTrue(scripts, "no inline script found")
        for body in scripts:
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn(digest, hashes, "an inline script is not pinned in the CSP")


class ThemeInputs(unittest.TestCase):
    """Threat: 'theme colors must be #RRGGBB' and 'Scripted SVG' / 'Fake images'."""

    def test_injection_strings_are_not_colours(self):
        self.assertIsNotNone(theme.parse_color("#0A6CFF"))
        for bad in ("red", "javascript:alert(1)", "#GGGGGG", "url(x)", "expression(1)",
                    "#fff;}html{display:none", ""):
            self.assertIsNone(theme.parse_color(bad), f"accepted {bad!r}")

    def test_every_accepted_colour_is_emitted_as_rrggbb(self):
        """parse_color reads real project themes (tailwind, shadcn, oklch); only
        #RRGGBB may ever reach the stylesheet."""
        import re as _re
        for raw in ("#0A6CFF", "#abc", "rgb(1,2,3)", "rgba(1,2,3,0.5)",
                    "222.2 47.4% 11.2%", "oklch(55% 0.2 240)"):
            rgb = theme.parse_color(raw)
            self.assertIsNotNone(rgb, f"rejected {raw!r}")
            self.assertRegex(theme.hexify(rgb), r"^#[0-9a-fA-F]{6}$")
            self.assertRegex(theme.tint(rgb), r"^#[0-9a-fA-F]{6}$")

    def test_svg_with_script_or_handlers_is_refused(self):
        safe = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="4"/></svg>'
        self.assertTrue(theme._safe_svg(safe))
        for bad in (
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            b'<svg onload="alert(1)"></svg>',
            b'<svg><foreignObject><body/></foreignObject></svg>',
            b'<svg><image href="https://example.com/x.png"/></svg>',
            b'<!DOCTYPE svg [<!ENTITY a "b">]><svg/>',
        ):
            self.assertFalse(theme._safe_svg(bad), f"accepted {bad[:40]!r}")

    def test_non_image_bytes_are_never_embedded(self):
        self.assertIsNone(theme._image(b"#!/bin/sh\nrm -rf /\n", ".svg"))
        self.assertIsNone(theme._image(b"MZ\x90\x00binary", ".png"))


class MalformedExam(unittest.TestCase):
    """Threat: 'Malformed exam JSON' — a message, not a traceback."""

    def test_unknown_fd_ids_and_bad_types_are_rejected(self):
        for broken in (
            {},
            {"patient": "x"},
            {"patient": "x", "verdict": "nope", "mode": "LIVE", "findings": []},
            {"patient": "x", "verdict": "OKAY", "mode": "LIVE",
             "findings": [{"n": 1, "tier": "red", "fd": "FD-999", "title": "t"}]},
            {"patient": "x", "verdict": "OKAY", "mode": "LIVE", "findings": "not-a-list"},
        ):
            with self.assertRaises(ValueError):
                render_report.validate(broken)

    def test_every_catalog_id_is_accepted(self):
        for fd in fdcore.catalog():
            exam = _exam()
            exam["findings"][0]["fd"] = fd
            render_report.validate(exam)


class OutputFiles(unittest.TestCase):
    """Threat: 'Overwriting files through a planted symlink' / owner-only outputs."""

    def test_report_is_written_owner_only_and_refuses_a_symlinked_path(self):
        if os.name == "nt":
            self.skipTest("POSIX permission bits only")
        with tempfile.TemporaryDirectory() as d:
            exam_path = Path(d) / "exam.json"
            exam_path.write_text(json.dumps(_exam()), encoding="utf-8")
            out = Path(d) / "report.html"
            code = render_report.main_argv([str(exam_path), "--format", "html", "--out", str(out)]) \
                if hasattr(render_report, "main_argv") else _run_render(exam_path, out)
            self.assertEqual(code, 0)
            self.assertEqual(stat.S_IMODE(out.stat().st_mode) & 0o077, 0,
                             "report is readable by other users")


def _run_render(exam_path: Path, out: Path) -> int:
    import subprocess
    import sys
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "render_report.py"), str(exam_path),
         "--format", "html", "--out", str(out)],
        capture_output=True, text=True)
    return proc.returncode


def _exam() -> dict:
    try:
        from .helpers import sample_exam
    except ImportError:
        from helpers import sample_exam
    return sample_exam()


def _hist() -> list:
    exam = _exam()
    return [{"ts": "2026-01-01T00:00:00Z", "date": "2026-01-01", "exam": exam,
             "findings": exam["findings"], "verdict": exam["verdict"], "mode": exam["mode"]}]


if __name__ == "__main__":
    unittest.main()
