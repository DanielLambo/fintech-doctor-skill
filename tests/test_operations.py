"""Regression tests for decisions, dashboard output, and the opt-in release check."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

try:
    from .helpers import load, sample_exam
except ImportError:
    from helpers import load, sample_exam

core, progress, dashboard, cli, update = map(load, ("fdcore", "progress", "dashboard", "fdcli", "update"))


class Operations(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.root = self.tmp / "client-a" / "wallet"
        self.root.mkdir(parents=True)
        (self.root / "pay.py").write_text("amount = 42")
        env = patch.dict(os.environ, FINTECH_DOCTOR_HOME=str(self.tmp / "home"),
                         FINTECH_DOCTOR_REPORTS=str(self.tmp / "reports"))
        env.start()
        self.addCleanup(env.stop)

    def run_progress(self, *args):
        with patch.object(sys, "argv", ["progress.py", *map(str, args)]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return progress.main()

    def test_store_canonical_dates_and_reject_invalid(self):
        args = ("decide", self.root, "FD-02", "--status", "accepted", "--reason", "Test", "--until")
        self.assertEqual(self.run_progress(*args, "20250229"), 2)
        self.assertEqual(self.run_progress(*args, "20240229"), 0)
        saved = progress.read_jsonl(progress.store_for(self.root).with_suffix(".decisions.jsonl"))
        self.assertEqual([d["until"] for d in saved], ["2024-02-29"])

    def test_existing_dates_inclusive_expiry_and_reopen(self):
        row = {"fd": "FD-02", "status": "accepted", "until": "20250101"}
        self.assertFalse(core.active_decisions([row], date(2025, 1, 1))["FD-02"]["expired"])
        for until in ("20250101", "2025-01-01", "2025-W01-3", "broken"):
            decisions = core.active_decisions([dict(row, until=until)], date(2025, 2, 1))
            self.assertTrue(decisions["FD-02"]["expired"])
            self.assertEqual(core.control_status("FD-02", {}, decisions)[0], "expired")
        self.assertEqual(row["until"], "20250101")
        self.assertEqual(core.active_decisions([row, dict(row, status="reopen")]), {})

    def test_incomplete_scan_warns_and_cannot_claim_closure(self):
        good = progress.snapshot(self.root, sample_exam(), None, "")
        (self.root / "big.py").write_bytes(b"x" * 800001)
        partial = progress.snapshot(self.root, None, None, "")
        self.assertFalse(partial["coverage_complete"])
        self.assertEqual(partial["skipped_count"], 1)
        history = [good, partial]
        for report in (dashboard.render("Test", history, []), progress.text_summary("Test", history, {})):
            self.assertIn("Incomplete scan", report)
            self.assertIn("skipped entries: 1", report)
            self.assertIn("--verbose", report)
        self.assertIsNone(progress.changes(history))
        self.assertIsNone(dashboard.build("Test", history, [])["changes"])
        del partial["skipped_count"]
        self.assertIn("skipped entries: unknown", dashboard.render("Test", [partial], []))
        self.assertIn("Coverage unknown", core.coverage_warning({}))

    def test_same_name_and_brand_separate_reports_and_legacy_refresh(self):
        other = self.tmp / "client-b" / "wallet"
        other.mkdir(parents=True)
        self.assertNotEqual(cli.dashboard_path(self.root), cli.dashboard_path(other))
        self.assertNotEqual(progress.dashboard_path(self.root, "Bank"), progress.dashboard_path(other, "Bank"))
        report = self.tmp / "reports" / "wallet-compliance.html"
        report.parent.mkdir()
        report.write_text("other client")
        config = progress.store_for(self.root).with_suffix(".theme.json")
        config.parent.mkdir()
        config.write_text(json.dumps({"dashboard": str(report)}))
        self.assertEqual(self.run_progress("record", self.root), 0)
        self.assertEqual(report.read_text(), "other client")
        path = cli.dashboard_path(self.root)
        self.assertTrue(path.is_file())
        self.assertEqual(json.loads(config.read_text())["dashboard"], str(path))
        self.assertEqual(self.run_progress("decide", self.root, "FD-02", "--status", "closed"), 0)
        self.assertIn("FD-02", path.read_text(encoding="utf-8"))
        self.assertEqual(report.read_text(), "other client")

    def test_queue_counts_only_open_findings_and_dated_acceptances(self):
        today = date.today()
        snap = progress.snapshot(self.root, sample_exam(), None, "")
        decisions = [{"fd": fd, "ts": snap["ts"], "status": status, "until": (today+timedelta(days=n)).isoformat()}
                     for fd, status, n in [("FD-09", "accepted", 7), ("FD-72", "accepted", 14),
                                           ("FD-70", "closed", 2), ("FD-03", "accepted", -1)]]
        d = dashboard.build("Test", [snap], decisions)
        self.assertEqual(d["head"]["legal"], 0)
        self.assertEqual(d["head"]["expired"], 1)
        self.assertEqual(sorted(r["days"] for r in d["decisions"] if "days" in r), [7, 14])
        page = dashboard.render("Test", [snap], decisions)
        self.assertIn('data-priority="due" class="due"><span class="k">Acceptances due</span><b>2', page)
        self.assertIn('id="count" role="status"', page)
        self.assertIn('data-decision="FD-72"', page)
        self.assertNotIn("Incomplete scan", page)


class ReleaseCheck(unittest.TestCase):
    def test_no_implicit_request(self):
        with patch("urllib.request.build_opener") as opener, contextlib.redirect_stderr(io.StringIO()):
            for args in ([], ["--ch"], ["--install"]):
                with self.assertRaises(SystemExit):
                    cli.main(["update", *args])
            opener.assert_not_called()

    def test_stable_numeric_and_single_public_request(self):
        self.assertGreater(update.version("v3.10.0"), update.version("v3.9.99"))
        with patch("urllib.request.build_opener") as build:
            client = build.return_value
            client.open.return_value.__enter__.return_value.read.return_value = json.dumps({
                "tag_name": "v99.0.0", "body": "- New export\n- \x1b[31mred\n- https://example.org"
            }).encode()
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cli.main(["update", "--check"]), 0)
            self.assertIn("Update available", out.getvalue())
            self.assertIn("New export", out.getvalue())
            self.assertNotIn("example.org", out.getvalue())
            self.assertNotIn("\x1b", out.getvalue())
            client.open.assert_called_once()
            req = client.open.call_args.args[0]
            self.assertEqual(req.full_url, update.ENDPOINT)
            self.assertIsNone(req.data)
            self.assertFalse(req.has_header("Authorization"))

    def test_bad_release_and_offline(self):
        with patch("urllib.request.build_opener") as build, contextlib.redirect_stderr(io.StringIO()):
            client = build.return_value
            for data in (b'{"tag_name":"v1.2.3","draft":true}', b'{"tag_name":"v1.2.3-beta"}',
                         b"bad json", b"x"*(update.LIMIT+1)):
                client.open.return_value.__enter__.return_value.read.return_value = data
                self.assertEqual(update.main(["--check"]), 1)
            client.open.side_effect = TimeoutError()
            self.assertEqual(update.main(["--check"]), 1)
            with self.assertRaises(ValueError):
                update.NoRedirect().redirect_request(None)
