"""Exercise both languages with fictional content, including a pre-bilingual layout."""
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "study-abroad"
CJK = re.compile(r"[\u3400-\u9fff]")


class BilingualTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def cli(self, tool, *args, expected=0):
        command = [sys.executable, "-B", str(SKILL / "scripts" / (tool + ".py")), *map(str, args)]
        run = subprocess.run(command, text=True, capture_output=True, cwd=self.root)
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def tracker(self, *args, **kwargs):
        return self.cli("casebook", *args, **kwargs)

    def test_english_workspace_and_auto_resume(self):
        case = self.root / "records"
        self.tracker("--lang", "en", "init", case, "--tz", "UTC")
        self.tracker("add", case, "prg", "--name", "Example PhD", "--track", "research")
        self.tracker("steps", case, "prg")
        report = self.tracker("board", case)
        self.assertIn("board.md", report)
        self.assertTrue((case / "applicant-profile.md").exists())
        self.assertTrue((case / "shared-tasks.csv").exists())
        self.assertEqual(json.loads((case / "settings.json").read_text())["timezone"], "UTC")
        card = (case / "programs/prg/program-card.md").read_text()
        self.assertIn("Example PhD", card)
        self.assertNotIn("{{", card)
        board = (case / "board.md").read_text()
        self.assertIn("programs/prg/program-card.md", board)
        for f in case.rglob("*"):
            if f.is_file():
                self.assertNotRegex(f.name + f.read_text(encoding="utf-8-sig"), CJK, f.name)
        self.assertNotRegex(report, CJK)

    def test_steps_have_all_eight_fields_in_both_languages(self):
        for lang, track, pathname, columns, state, warning in [
            ("zh", "研究型", "项目/prg/环节.csv",
             ["环节", "本地版", "门户草稿", "已提交版", "状态", "证据", "核对日", "下一步"],
             "已提交", "门户有不同草稿"),
            ("en", "research", "programs/prg/steps.csv",
             ["Step", "Local version", "Portal draft", "Submitted version", "Status",
              "Evidence", "Checked", "Next action"], "submitted", "The portal draft differs"),
        ]:
            case = self.root / lang
            self.tracker("init", case, "--tz", "UTC", "--lang", lang)
            self.tracker("add", case, "prg", "--name", "University A", "--track", track)
            self.tracker("steps", case, "prg")
            path = case / pathname
            with path.open(encoding="utf-8-sig", newline="") as stream:
                self.assertEqual(next(csv.reader(stream)), columns)
            with path.open("a", encoding="utf-8", newline="") as stream:
                csv.writer(stream).writerow(["Main", "v3", "v2", "v1", state, "Receipt", "2028-01-01", "Review"])
            original = path.read_bytes()
            self.tracker("board", case)
            board = (case / ("board.md" if lang == "en" else "进度总览.md")).read_text()
            self.assertIn(warning, board)
            self.assertIn("v3 | v2 | v1", board)
            self.assertEqual(path.read_bytes(), original)

    def test_verified_and_unverified_closures(self):
        case = self.root / "en"
        self.tracker("init", case, "--lang=en", "--tz", "UTC")
        path = case / "shared-tasks.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            fields = next(csv.reader(stream))
        with path.open("a", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writerow({"Task": "Already done", "Status": "Done", "Completion evidence": "Receipt"})
            writer.writerow({"Task": "Still open", "Status": "done", "Completion evidence": "Unverified"})
            writer.writerow({"Task": "Check local time", "Status": "Waiting", "Time zone": "UTC",
                             "Official deadline": "2098-04-12 11:03"})
        self.tracker("board", case)
        report = (case / "board.md").read_text()
        self.assertNotIn("Already done", report)
        self.assertIn("Still open", report)
        self.assertIn("Missing completion evidence", report)
        self.assertIn("2098-04-12 11:03 +0000", report)
        self.assertNotRegex(report, CJK)

    def test_legacy_zh_files_and_mismatched_flag(self):
        case = self.root / "old"
        (case / "项目").mkdir(parents=True)
        (case / "设置.json").write_text('{"本地时区":"UTC"}', encoding="utf-8")
        (case / "申请档案.md").write_text("旧档案", encoding="utf-8")
        (case / "共用任务.csv").write_text(
            "事项,负责人,状态,官方截止,截止时区,行动日,依据,核对日,完成凭据,下一步\n"
            "等待推荐信,,等待,,,,,,,核实\n", encoding="utf-8-sig")
        self.tracker("board", case)
        self.assertIn("等待推荐信", (case / "进度总览.md").read_text())
        before = {f: f.read_bytes() for f in case.rglob("*") if f.is_file()}
        message = self.tracker("add", case, "extra", "--name", "Example", "--track", "research",
                               "--lang", "en", expected=2)
        self.assertIn("Workspace language differs", message)
        self.assertEqual(before, {f: f.read_bytes() for f in case.rglob("*") if f.is_file()})

    def test_language_is_independent_of_text(self):
        text = self.root / "essay.txt"
        text.write_text("Dear [导师],\nOld School", encoding="utf-8")
        en = self.cli("check_text", "--lang", "en", text, "--avoid", "Old School", "--words", 2, expected=1)
        zh = self.cli("check_text", text, "--avoid", "Old School", "--lang", "zh", "--words", 2, expected=1)
        self.assertNotRegex(en, CJK)
        self.assertIn("placeholder on line 1", en)
        self.assertIn("占位符", zh)
        for value in [zh, en]:
            self.assertIn("Old School", value)
            self.assertIn("4 / 2", value)

    def test_paired_review_and_metadata(self):
        rp, cv = self.root / "rp.md", self.root / "cv.md"
        rp.write_text("Sample A reached 12% [2].\n参考文献\n[1] Example\nGPA 3.1/4", encoding="utf-8")
        cv.write_text("Sample A reached 12%.\nGPA 3.2/4", encoding="utf-8")
        pair = self.cli("check_pair", "--rp", rp, "--cv", cv, "--numeric-refs",
                        "--same-sentence", "Sample A|12%", "--lang", "en", expected=1)
        self.assertIn("without bibliography entries [2]", pair)
        self.assertIn("group 1 appears", pair)
        audit = self.cli("review_materials", "--lang", "en", rp, cv, "--keep", "Methods", expected=1)
        self.assertIn("missing required phrase", audit)
        self.assertIn("GPA formats or values differ", audit)
        self.assertNotRegex(pair + audit, CJK)

    def test_language_specific_help(self):
        for name in ("casebook", "check_text", "check_pair", "review_materials", "offer_budget", "flow"):
            out = self.cli(name, "--lang", "en", "--help")
            self.assertNotRegex(out, CJK)
            self.assertIn("--lang", out)
            self.assertIn("显示帮助", self.cli(name, "--lang", "zh", "--help"))

    def test_paired_guides_and_templates(self):
        root = SKILL / "references"
        zh = {p.name for p in root.glob("*.md")}
        en = {p.name for p in (root / "en").glob("*.md")}
        self.assertEqual(zh, en)
        self.assertTrue({"paired-case.md", "masters-case.md", "outreach-case.md", "offer-lab.md"} <= zh)
        self.assertIn("automation.md", zh)
        self.assertEqual(len(zh), 18)
        index = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## English", index)
        self.assertIn("## 中文", index)
        for name in zh:
            self.assertIn("references/en/" + name, index)
            self.assertIn("references/" + name, index)
            self.assertIn("(en/" + name + ")", (root / name).read_text())
            guide = (root / "en" / name).read_text()
            self.assertIn("(../" + name + ")", guide)
            self.assertNotRegex(guide.split("[中文指南]")[0], CJK)
        for name in ("applicant-profile.md", "program-card.md", "rp-cv-workbook.md"):
            self.assertNotRegex((SKILL / "assets" / name).read_text(), CJK)


if __name__ == "__main__":
    unittest.main()
