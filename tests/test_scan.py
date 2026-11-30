"""The scanner must point the agent at every check the fixtures were built to exercise.

Recall is measured against `evals/evals.json`, so the scenarios, these tests and the
published scorecard in `evals/RESULTS.md` can never drift apart. The scanner raises
*candidates*, not findings: a candidate it cannot clear on its own is still a pass,
because clearing it is the exam's job.
"""
from __future__ import annotations

import collections
import json
import re
import tempfile
import unittest
from pathlib import Path

try:  # works as `unittest discover -s tests` and as `unittest tests.test_x`
    from .helpers import FIXTURES, ROOT, load
except ImportError:  # pragma: no cover - import style depends on the runner
    from helpers import FIXTURES, ROOT, load

scan = load("scan")
fdcore = load("fdcore")
fd = load("fd")


def expectations() -> dict[str, dict[str, set]]:
    data = json.loads((ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))
    out: dict[str, dict[str, set]] = collections.defaultdict(lambda: {"expect": set(), "never": set()})
    for case in data["evals"]:
        name = case["fixture"].split("/", 1)[1]
        out[name]["expect"] |= set(case.get("expected_fd", []))
        out[name]["never"] |= set(case.get("must_not_flag", []))
    return dict(out)


def pointed_at(fixture: str) -> tuple[set, set]:
    """(candidates, everything the scanner put in front of the agent)."""
    result = scan.scan(FIXTURES / fixture, 12)
    candidates = {r["id"] for r in result["risks"]}
    return candidates, candidates | set(result["missing_safeguards"])


class Recall(unittest.TestCase):
    def test_every_expected_check_is_surfaced(self):
        for fixture, want in sorted(expectations().items()):
            if not want["expect"]:
                continue
            with self.subTest(fixture=fixture):
                _, pointed = pointed_at(fixture)
                missed = sorted(want["expect"] - pointed)
                self.assertEqual(missed, [], f"{fixture}: scanner never mentions {missed}")

    def test_fixtures_scan_completely(self):
        for fixture in sorted(expectations()):
            with self.subTest(fixture=fixture):
                result = scan.scan(FIXTURES / fixture, 12)
                self.assertTrue(result["coverage"]["complete"],
                                f"{fixture}: {result['coverage']['skipped']}")
                self.assertGreater(result["coverage"]["scanned_files"], 0)

    def test_clean_fixture_raises_few_candidates(self):
        """The negative control. A scanner that flags everything is useless, so hold
        the clean fixture to a hard ceiling rather than to zero."""
        candidates, _ = pointed_at("clean-wallet")
        self.assertLessEqual(len(candidates), 4,
                             f"clean fixture raised {sorted(candidates)}")


class CatalogIntegrity(unittest.TestCase):
    def test_every_catalog_id_has_a_reference_entry(self):
        missing = sorted(set(fdcore.catalog()) - set(fd.entries()))
        self.assertEqual(missing, [], f"no reference entry for {missing}")

    def test_every_reference_entry_is_in_the_catalog(self):
        extra = sorted(set(fd.entries()) - set(fdcore.catalog()))
        self.assertEqual(extra, [], f"reference entry not listed in the catalog: {extra}")

    def test_every_catalog_id_is_in_the_framework_map(self):
        missing = sorted(set(fdcore.catalog()) - set(fdcore.frameworks()))
        self.assertEqual(missing, [], f"no framework-map row for {missing}")

    def test_ids_are_never_renumbered(self):
        """IDs are cited by past reports and customer backlogs, so the catalog may
        only ever grow. This pins the numbers that have shipped."""
        catalog = fdcore.catalog()
        for fid, check in {
            "FD-01": "No double-entry ledger",
            "FD-09": "Unlicensed money transmission",
            "FD-35": "Hardcoded or exposed secrets",
            "FD-68": "Bank-data access with no consent record or way to revoke it",
            "FD-H1": "No BAA with vendors that touch PHI",
            "FD-E1": "Payments or account access without strong customer authentication (PSD2 SCA)",
        }.items():
            self.assertIn(fid, catalog)
            self.assertEqual(catalog[fid]["check"], check, f"{fid} was renumbered or retitled")

    def test_every_scanner_id_exists_in_the_catalog(self):
        known = set(fdcore.catalog())
        ids = {r[0] for r in scan.RISKS} | {m[0] for m in scan.MITIGATIONS} | {c[0] for c in scan.COMBOS}
        ids |= {fid for group in scan.EXPECT.values() for fid in group}
        unknown = sorted(ids - known)
        self.assertEqual(unknown, [], f"scanner references unknown ids: {unknown}")

    def test_version_is_single_sourced(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertEqual(scan.VERSION, version)
        self.assertEqual(load("render_report").VERSION, version)
        self.assertEqual(load("dashboard").RENDERER, version)
        evals = json.loads((ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertEqual(evals["version"], version)


class ScannerBehaviour(unittest.TestCase):
    def test_exit_code_2_when_coverage_is_incomplete(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"
            root.mkdir()
            (root / "app.ts").write_text("const x = 1;\n", encoding="utf-8")
            (root / "blob.ts").write_bytes(b"\xff\xfe\x00invalid utf8")
            proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "scan.py"), str(root)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stdout)
            self.assertIn("INCOMPLETE", proc.stdout)

    def test_oversized_files_are_reported_not_silently_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "huge.ts").write_text("x" * (scan.MAX_BYTES + 10), encoding="utf-8")
            result = scan.scan(root, 12)
            self.assertTrue(any(s["reason"] == "oversized" for s in result["coverage"]["skipped"]))

    def test_digest_stays_small_enough_for_an_agent(self):
        """The whole point of the digest is that tokens scale with findings, not repo size."""
        import contextlib
        import io as _io

        buffer = _io.StringIO()
        result = scan.scan(FIXTURES / "risky-wallet", 12)
        with contextlib.redirect_stdout(buffer):
            scan.print_brief(result)
        self.assertLess(len(buffer.getvalue()), 4000, "brief digest has grown past a sane budget")

    def test_fd_lookup_prints_only_what_was_asked_for(self):
        entries = fd.entries()
        self.assertIn("FD-09", entries)
        body = entries["FD-09"]
        self.assertIn("Detect:", body)
        self.assertNotIn("### FD-10", body)


class Fixtures(unittest.TestCase):
    def test_no_fixture_contains_a_live_looking_secret(self):
        """Fixtures are fictional by policy; a real key must never land in the repo."""
        real = re.compile(r"sk_live_[0-9A-Za-z]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}")
        for path in FIXTURES.rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(real.search(text), f"{path} looks like a real credential")

    def test_every_fixture_is_covered_by_a_scenario(self):
        on_disk = {p.name for p in FIXTURES.iterdir() if p.is_dir()}
        self.assertEqual(on_disk - set(expectations()), set(), "fixture with no scenario in evals.json")


if __name__ == "__main__":
    unittest.main()
