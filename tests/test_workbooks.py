"""Exercise the real CLI dispatch and inspect both private and public artifacts."""
import contextlib
import csv
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from .helpers import load, sample_exam
except ImportError:
    from helpers import load, sample_exam

cli, progress = load("fdcli"), load("progress")


class Workbooks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.root = self.tmp / "wallet"
        self.root.mkdir()
        self.source = self.root / "private.py"
        self.source.write_text("import stripe\nimport boto3\nvelocity_limit = 1000\n# ops@example.com\n")
        self.output = self.tmp / "out.csv"
        self.input = self.tmp / "input.csv"
        env = patch.dict(os.environ, FINTECH_DOCTOR_HOME=str(self.tmp / "history"))
        env.start()
        self.addCleanup(env.stop)

    def invoke(self, name, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err, \
                patch("socket.socket", side_effect=AssertionError("unexpected socket")):
            code = cli.main([name, str(self.root), *map(str, args)])
        return code, out.getvalue() + err.getvalue()

    def rows(self, path):
        with path.open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    def test_ach_locations_and_no_unverified_pass(self):
        code, _ = self.invoke("ach", "--out", self.output)
        self.assertEqual(code, 0)
        rows = self.rows(self.output)
        self.assertEqual(len(rows), 7)
        limits = next(r for r in rows if r["FD-66 review area"] == "Velocity and limits")
        self.assertEqual(limits["Location"], "private.py:3")
        self.assertEqual(limits["Scanner lead"], "Possible evidence")
        self.assertTrue(all(r["Decision"] == "" for r in rows))
        self.assertNotIn("velocity_limit", self.output.read_text())
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)

    def test_register_deduplication_and_scope(self):
        (self.root / "test_mock.py").write_text("import twilio")
        (self.root / ".env").write_text("SENTRY=sentry.io")
        (self.root / "notes.md").write_text("Stripe")
        code, _ = self.invoke("dora", "--out", self.output)
        self.assertEqual(code, 0)
        rows = self.rows(self.output)
        self.assertEqual([r["Possible provider"] for r in rows], ["Stripe", "AWS", ""])
        self.assertEqual(rows[0]["Location"], "private.py:1")
        self.assertTrue(all(r["Critical or important"] == r["Exit plan"] == "" for r in rows))
        self.assertTrue(all(None not in r and None not in r.values() for r in rows))

    def test_partial_coverage_and_symlinks(self):
        other = self.tmp / "secret.py"
        other.write_text("import twilio")
        (self.root / "link.py").symlink_to(other)
        for name in ("ach", "dora"):
            out = self.tmp / f"{name}.csv"
            code, message = self.invoke(name, "--out", out)
            self.assertEqual(code, 2)
            self.assertIn("Incomplete scan", message)
            self.assertIn("Incomplete scan", out.read_text())
            self.assertNotIn("Twilio", out.read_text())

    def test_output_containment_and_existing_files(self):
        self.output.write_text("original")
        link = self.tmp / "link.csv"
        link.symlink_to(self.output)
        folder = self.tmp / "folder"
        folder.symlink_to(self.root, target_is_directory=True)
        for path in (self.root / "new" / "in.csv", folder / "out.csv", self.output, link):
            code, _ = self.invoke("ach", "--out", path)
            self.assertEqual(code, 1)
        self.assertEqual(self.output.read_text(), "original")
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_questionnaire_review_and_release(self):
        self.input.write_text('\ufeffQuestion,Notes\n"Do you reconcile, daily?",private\n'
                              '"What does FD-09 cover?",extra\n"Where are your offices?",extra\n',
                              encoding="utf-8")
        snap = progress.snapshot(self.root, sample_exam(), None, "")
        progress.append_jsonl(progress.store_for(self.root), snap)
        code, _ = self.invoke("questionnaire", "--input", self.input, "--out", self.output)
        self.assertEqual(code, 0)
        rows = self.rows(self.output)
        self.assertEqual(rows[0]["Controls"], "FD-02")
        self.assertIn("gap", rows[1]["Suggested response for review"])
        self.assertIn("FD-09", rows[1]["Internal evidence"])
        self.assertEqual(rows[2]["Match confidence"], "Unmapped")
        self.assertTrue(all(r["Approved"] == "No" and not r["Reviewed answer"] for r in rows))
        final = self.tmp / "final.csv"
        args = ("questionnaire", "--input", self.output, "--finalize", "--out", final)
        for approved, answer in [("Yes", ""), ("No", "No"), ("Yes", "Reviewed by ops")]:
            for row in rows:
                row.update({"Approved": "Yes", "Reviewed answer": "Confirmed"})
            rows[-1].update({"Approved": approved, "Reviewed answer": answer})
            with self.output.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
            code, _ = self.invoke(*args)
            if not answer or approved == "No":
                self.assertEqual(code, 1)
                self.assertFalse(final.exists())
            else:
                self.assertEqual(code, 0)
        self.assertEqual(self.rows(final)[-1], {"Question": "Where are your offices?", "Answer": "Reviewed by ops"})
        self.assertNotIn("Internal evidence", final.read_text())
        self.assertNotIn("src/", final.read_text())

    def test_csv_safety(self):
        self.input.write_text("Question\n  =2+2\n@person@example.com\n+SUM(A2)\n-token=hello\n")
        self.assertEqual(self.invoke("questionnaire", "--input", self.input, "--out", self.output)[0], 0)
        self.assertTrue(all(r["Question"].startswith("'") for r in self.rows(self.output)))
        self.assertNotIn("person@example.com", self.output.read_text())
        self.assertNotIn("hello", self.output.read_text())

    def test_questionnaire_cannot_confirm_from_keyword_or_missing_evidence(self):
        self.input.write_text("Question\nDo you enforce MFA?\nFD-02 daily reconciliation?\n")
        (self.root / "huge.py").write_bytes(b"x" * 800001)
        code, message = self.invoke("questionnaire", "--input", self.input, "--out", self.output)
        self.assertEqual(code, 2)
        self.assertIn("Incomplete scan", message)
        first, second = self.rows(self.output)
        self.assertIn("Incomplete scan", first["Coverage"])
        self.assertIn("cannot confirm", first["Suggested response for review"])
        self.assertEqual(first["Controls"], "FD-38")
        self.assertIn("explicit ID", second["Match confidence"])
        self.assertEqual(second["Approved"], "No")

    def test_bad_input_no_output(self):
        for data in (b"Question\n", b"Question,Question\nx,x", b"Incorrect\nabc", b"Question\nabc,xyz",
                     b"Question\n\xff", b'Question\n"unterminated', b"x"*800001):
            self.input.write_bytes(data)
            self.assertEqual(self.invoke("questionnaire", "--input", self.input, "--out", self.output)[0], 1)
            self.assertFalse(self.output.exists())
        link = self.tmp / "link.csv"
        self.input.write_text("Question\nHello")
        link.symlink_to(self.input)
        self.assertEqual(self.invoke("questionnaire", "--input", link, "--out", self.output)[0], 1)

    def test_trust_explicit_approval_and_closed_vocabulary(self):
        out = self.tmp / "trust.html"
        args = ("trust", "--company", "A & B", "--policy", "security", "--practice", "access", "--framework", "soc2")
        code, preview = self.invoke(*args)
        self.assertEqual(code, 0)
        self.assertIn("review access", preview)
        self.assertNotEqual(self.invoke(*args, "--out", out)[0], 0)
        self.assertFalse(out.exists())
        self.assertNotEqual(self.invoke(*args, "--assessment", "--approve", "--out", out)[0], 0)
        snap = progress.snapshot(self.root, sample_exam(), None, "private notes")
        progress.append_jsonl(progress.store_for(self.root), snap)
        self.assertEqual(self.invoke(*args, "--assessment", "--approve", "--out", out)[0], 0)
        page = out.read_text(encoding="utf-8")
        for public in ("A &amp; B", "Information security", "SOC 2", "review access", snap["ts"][:10], "default-src 'none'"):
            self.assertIn(public, page)
        for private in ("FD-", "private.py", "private notes", "src/", "Acme", "Stripe", "ops@example", "<script", "href="):
            self.assertNotIn(private, page)
        for value in ("<svg>", "/path", "ops@example.com", "SOC 2 certified", "sk_live_0123456789"):
            self.assertEqual(self.invoke("trust", "--company", value, "--practice", "access")[0], 1)
