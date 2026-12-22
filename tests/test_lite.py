"""The Lite edition must stay text only, or the Claude plugin directory refuses it."""
import re
import unittest
from pathlib import Path

LITE = Path(__file__).resolve().parent.parent / "lite"


class LiteEditionTests(unittest.TestCase):
    def test_only_text_and_images(self):
        for path in LITE.rglob("*"):
            if path.is_file() and path.name != "LICENSE":
                self.assertIn(path.suffix, {".md", ".json", ".png"}, path)

    def test_no_script_references(self):
        for path in LITE.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            self.assertFalse(text.startswith("#!"), path)
            self.assertNotRegex(text, r"\b\w+\.py --|scripts/|install\.sh|\bnpx\b|git clone", str(path))

    def test_catalog_matches_full_edition(self):
        rows = lambda p: re.findall(r"^\| FD-.*$", p.read_text(encoding="utf-8"), re.M)
        self.assertEqual(rows(LITE / "skills/fintech-doctor-lite/references/catalog.md"),
                         rows(LITE.parent / "references/catalog.md"))


if __name__ == "__main__":
    unittest.main()
