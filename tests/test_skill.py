"""Portable smoke tests using fictional text and disposable workspaces."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "study-abroad"


class LocalTools(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.rp = self.work / "proposal.md"
        self.cv = self.work / "cv.md"

    def cli(self, name, *args, expected=0):
        cmd = [sys.executable, "-B", str(SKILL / "scripts" / (name + ".py")), *map(str, args)]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=self.work)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_tracker(self):
        path = self.work / "applications"
        self.cli("casebook", "init", path, "--tz", "UTC")
        self.cli("casebook", "add", path, "uni", "--name", "Example School", "--track", "研究型")
        self.cli("casebook", "steps", path, "uni")
        self.cli("casebook", "board", path)
        self.assertTrue((path / "项目/uni/环节.csv").exists())
        self.assertIn("uni", (path / "进度总览.md").read_text(encoding="utf-8"))

    def test_tracker_refuses_overwrite(self):
        self.cv.write_text("Do not erase", encoding="utf-8")
        self.cli("casebook", "init", self.work, "--tz", "UTC", expected=2)
        self.assertEqual(self.cv.read_text(encoding="utf-8"), "Do not erase")

    def test_wrong_school_and_placeholders(self):
        self.cv.write_text("Dear [Professor],\nOld University", encoding="utf-8")
        out = self.cli("check_text", self.cv, "--avoid", "OLD UNIVERSITY", expected=1)
        self.assertIn("占位符", out)
        self.assertIn("名称", out)

    def test_word_limit_and_boundaries(self):
        self.rp.write_text("Submit to Example", encoding="utf-8")
        self.cli("check_text", self.rp, "--words", 3, "--avoid", "MIT")
        self.cli("check_text", self.rp, "--words", 2, expected=1)

    def test_unicode_counts(self):
        self.rp.write_text("你好🎓", encoding="utf-8")
        self.cli("check_text", self.rp, "--chars", 3, "--utf16", 4)
        self.cli("check_text", self.rp, "--utf16", 3, expected=1)

    def test_gpa_conflict(self):
        self.cv.write_text("GPA 3.1/4", encoding="utf-8")
        self.rp.write_text("GPA 3.2/4", encoding="utf-8")
        out = self.cli("review_materials", self.cv, self.rp, expected=1)
        self.assertIn("GPA", out)

    def test_preserve_section(self):
        self.cv.write_text("Education", encoding="utf-8")
        self.cli("review_materials", self.cv, "--keep", "Publications", expected=1)

    def test_pair_numbers_and_references(self):
        self.rp.write_text("Sample A reached 12% [1].\nReferences\n[1] Fictional study", encoding="utf-8")
        self.cv.write_text("Sample A reached 12%.", encoding="utf-8")
        args = ["--rp", self.rp, "--cv", self.cv, "--numeric-refs", "--same-sentence", "Sample A|12%"]
        self.cli("check_pair", *args)
        self.cv.write_text("Sample A reached 112%.", encoding="utf-8")
        self.cli("check_pair", *args, expected=1)

    def test_dangling_reference(self):
        self.rp.write_text("A claim [2].\nReferences\n[1] Fictional study", encoding="utf-8")
        out = self.cli("check_pair", "--rp", self.rp, "--numeric-refs", expected=1)
        self.assertIn("缺少书目", out)


class Distribution(unittest.TestCase):
    def test_relative_links(self):
        for f in ROOT.rglob("*.md"):
            for href in re.findall(r"\]\(([^)\s]+)\)", f.read_text(encoding="utf-8")):
                if href.startswith(("https://", "http://", "#")):
                    continue
                target = (f.parent / href.split("#")[0]).resolve()
                self.assertTrue(target.exists() and ROOT in target.parents, (f, href))

    def test_entry_and_artwork(self):
        self.assertTrue((SKILL / "SKILL.md").read_text(encoding="utf-8").startswith("---\nname: study-abroad\n"))
        ElementTree.parse(ROOT / "assets/review.svg")

    def test_bilingual_prompts_and_links(self):
        js = (ROOT / "docs/prompts.js").read_text(encoding="utf-8")
        prompts = json.loads(js.split("const prompts = ")[1].strip().rstrip(";"))
        ids = {row[0] for row in prompts}
        self.assertEqual(len(ids), 14)
        text = (ROOT / "examples/prompts.md").read_text(encoding="utf-8")
        for row in prompts:
            self.assertEqual(len(row), 5)
            for item in row[1:]:
                self.assertIn(item, text)
        for f in [ROOT / "README.md", ROOT / "README.en.md", ROOT / "examples/prompts.md"]:
            fragments = re.findall(r"study-abroad-skill/(?:\?(?:lang=en(?:&parallel=1)?|parallel=1))?#([\w-]+)", f.read_text(encoding="utf-8"))
            self.assertTrue(set(fragments) <= ids | {"check", "library"})

    def test_local_checker(self):
        html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertIn("connect-src 'none'", html)
        for script in re.findall(r'<script[^>]+src="([^"]+)"', html):
            self.assertTrue((ROOT / "docs" / script).is_file())
        code = (ROOT / "docs/app.js").read_text(encoding="utf-8")
        for api in ("localStorage", "sessionStorage", "innerHTML", "fetch(", "XMLHttpRequest", "sendBeacon"):
            self.assertNotIn(api, code)


if __name__ == "__main__":
    unittest.main()
