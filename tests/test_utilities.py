import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from .helpers import ROOT, load
except ImportError:
    from helpers import ROOT, load

cli = load("fdcli")
score = load("../evals/scorecard")


class Utilities(unittest.TestCase):
    def test_version_and_doctor(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(cli.main(["--version"]), 0)
            self.assertEqual(output.getvalue().strip(), "fintech-doctor " + (ROOT / "VERSION").read_text().strip())
            self.assertEqual(cli.main(["doctor"]), 0)
        self.assertIn("Dashboard: sample rendered", output.getvalue())

    def test_missing_catalog(self):
        with patch.object(cli, "_load") as loader, contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            loader.return_value.entries.return_value = {}
            self.assertEqual(cli.main(["doctor"]), 1)
            self.assertIn("missing checks", err.getvalue())

    def test_demo_is_isolated(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli.webbrowser, "open") as browser, \
                patch.dict(os.environ, FINTECH_DOCTOR_HOME=str(Path(tmp) / "history")), \
                patch.object(cli.tempfile, "mkdtemp", return_value=tmp), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["demo", "--no-open"]), 0)
            browser.assert_not_called()
            page = Path(tmp) / "demo.html"
            html = page.read_text(encoding="utf-8")
            self.assertIn("Acme Pay (fictional demo)", html)
            self.assertIn("default-src 'none'", html)
            self.assertEqual(cli.main(["demo"]), 0)
            browser.assert_called_once_with(page.as_uri())
            self.assertFalse((Path(tmp) / "history").exists())

    def test_scorecard_failures(self):
        for complete, candidates, warning in [(True, [{"id": "FD-01"}], "NEW NOISE"),
                                               (False, [], "INCOMPLETE COVERAGE")]:
            with self.subTest(warning=warning), patch.object(score, "_load") as loader:
                loader.return_value.scan.return_value = {
                    "coverage": {"complete": complete, "scanned_files": 1},
                    "risks": candidates, "missing_safeguards": []}
                row = next(r for r in score.measure() if r["fixture"] == "clean-wallet")
                self.assertIn(warning, score.report([row]))
                self.assertIn(warning, score.markdown([row]))
                with patch.object(score, "measure", return_value=[row]), patch.object(sys, "argv", ["scorecard", "--check"]), \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(score.main(), 1)
