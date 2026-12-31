"""Exercise local file boundaries with tiny synthetic fixtures and reduced byte limits."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "study-abroad" / "scripts"
sys.path.insert(0, str(SCRIPTS))
try:
    import review_materials as review
finally:
    sys.path.pop(0)


class LocalIO(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name)
        self.root = self.base / "records"
        self.deck = self.base / "sample.pptx"

    def cli(self, *args, status=2, tool="casebook"):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / (tool + ".py")), *map(str, args)],
            cwd=self.base, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def link(self, name, target):
        try:
            name.symlink_to(target, target_is_directory=target.is_dir())
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Cannot create a test symlink on this system: {exc}")

    def workspace(self):
        self.cli("init", self.root, "--lang", "en", "--tz", "UTC", status=0)
        self.cli("add", self.root, "demo", "--track", "research", "--name", "Demo", status=0)

    def test_init_rejects_root_and_ancestor_links_before_creating_anything(self):
        target = self.base / "empty"
        target.mkdir()
        self.link(self.root, target)
        for path in (self.root, self.root / "new"):
            self.assertIn("符号链接", self.cli("init", path, "--tz", "UTC"))
        self.assertEqual(list(target.iterdir()), [])

    def test_resume_add_and_steps_reject_redirected_folders(self):
        self.workspace()
        for folder in (self.root / "programs", self.root / "programs/demo", self.root):
            with self.subTest(folder=folder):
                saved = self.base / "outside"
                folder.rename(saved)
                self.link(folder, saved)
                for action in [("board", self.root), ("steps", self.root, "demo"),
                               ("add", self.root, "extra", "--track", "taught", "--name", "Other")]:
                    self.assertIn("symbolic link", self.cli("--lang", "en", *action))
                self.assertFalse(list(saved.rglob("steps.csv")))
                self.assertFalse(list(saved.rglob("extra")))
                folder.unlink()
                saved.rename(folder)

    def test_each_managed_file_rejects_links_without_overwriting_board(self):
        self.workspace()
        self.cli("steps", self.root, "demo", status=0)
        files = [p for p in self.root.rglob("*") if p.is_file()]
        for path in files:
            with self.subTest(file=path):
                outside = self.base / "saved"
                path.rename(outside)
                before = outside.read_bytes()
                self.link(path, outside)
                self.assertIn("symbolic link", self.cli("board", self.root, "--lang", "en"))
                self.assertTrue(path.is_symlink())
                self.assertEqual(before, outside.read_bytes())
                path.unlink()
                outside.rename(path)
        self.cli("board", self.root, status=0)

    def test_dangling_steps_link_blocks_new_records(self):
        self.workspace()
        outside = self.base / "missing"
        self.link(self.root / "programs/demo/steps.csv", outside)
        self.assertIn("symbolic link", self.cli("add", self.root, "extra", "--track", "research",
                                                "--name", "Extra"))
        self.assertFalse((self.root / "programs/extra").exists())
        self.assertFalse(outside.exists())

    def test_material_inputs_reject_links(self):
        source = self.base / "source.md"
        source.write_text("Synthetic paragraph", encoding="utf-8")
        alias = self.base / "alias.md"
        self.link(alias, source)
        for tool, args in [("check_text", [alias]), ("check_pair", ["--rp", alias]),
                           ("review_materials", [alias])]:
            self.assertIn("符号链接", self.cli(*args, tool=tool))

    def build(self, rels=(("a", "slides/a.xml"), ("b", "slides/b.xml")),
              order=(("7", "b"), ("8", "a")), extra=None):
        relationships = "".join(f'<R Id="{key}" Type="r/slide" Target="{target}"/>' for key, target in rels)
        pages = "".join(f'<sldId id="{number}" r:id="{ref}"/>' for number, ref in order)
        parts = {
            "ppt/_rels/presentation.xml.rels": f"<Rels>{relationships}</Rels>",
            "ppt/presentation.xml": f'<p xmlns:r="r"><sldIdLst>{pages}</sldIdLst></p>',
            "ppt/slides/a.xml": '<s xmlns="s"><p><t>One</t></p></s>',
            "ppt/slides/b.xml": '<s xmlns="s" show="0"><p><t>Two</t></p></s>',
        }
        with ZipFile(self.deck, "w", ZIP_DEFLATED) as archive:
            for name, body in {**parts, **(extra or {})}.items():
                archive.writestr(name, body)
        return [len(body.encode()) for body in parts.values()]

    def test_valid_order_hidden_slide_and_exact_limits(self):
        sizes = self.build(extra={"ppt/media/unread.bin": b"x" * 512})
        with patch.multiple(review, MAX_MEMBERS=5, MAX_SLIDES=2,
                            MAX_XML_PART=max(sizes), MAX_XML_TOTAL=sum(sizes)):
            lines, flags = review.read(self.deck)
        self.assertEqual(lines, ["Two", "One"])
        self.assertEqual(len(flags), 1)
        self.assertIn("1", flags[0])

    def test_docx_body_and_comments_share_budget(self):
        doc = self.base / "sample.docx"
        body = '<doc xmlns="w"><p><t>Text</t></p></doc>'
        comments = '<list xmlns="w"><comment/></list>'
        with ZipFile(doc, "w") as archive:
            archive.writestr("word/document.xml", body)
            archive.writestr("word/comments.xml", comments)
        self.assertEqual(review.read(doc)[0], ["Text"])
        with patch.object(review, "MAX_XML_TOTAL", len(body + comments) - 1):
            with self.assertRaisesRegex(ValueError, "累计"):
                review.read(doc)

    def test_limits_reject_before_parsing_slides(self):
        sizes = self.build()
        for limit, maximum, reason in [("MAX_MEMBERS", 3, "条目"), ("MAX_SLIDES", 1, "幻灯片"),
                                       ("MAX_XML_PART", max(sizes) - 1, "单个"),
                                       ("MAX_XML_TOTAL", sum(sizes) - 1, "累计")]:
            with self.subTest(limit=limit), patch.object(review, limit, maximum):
                with self.assertRaisesRegex(ValueError, reason):
                    review.read(self.deck)
        self.build(order=(("1", "a"), ("2", "b"), ("3", "a")))
        with patch.object(review, "MAX_SLIDES", 2):
            with self.assertRaisesRegex(ValueError, "超过"):
                review.read(self.deck)

    def test_duplicate_or_missing_targets_are_rejected(self):
        for options, reason in [
            (dict(extra={"ppt/slides/./a.xml": "<unused/>"}), "Duplicate ZIP"),
            (dict(rels=(("a", "slides/a.xml"), ("a", "slides/b.xml"))), "duplicate relationship"),
            (dict(rels=(("a", "slides/a.xml"), ("b", "/ppt/slides/./a.xml"))), "Duplicate slide target"),
            (dict(order=(("1", "a"), ("2", "a"))), "Duplicate slide ID"),
            (dict(order=(("1", "a"), ("1", "b"))), "Duplicate slide ID"),
            (dict(order=(("1", "missing"),)), "Missing internal slide"),
        ]:
            with self.subTest(reason=reason):
                self.build(**options)
                self.assertIn(reason, self.cli("--lang", "en", self.deck, tool="review_materials"))
        self.build(order=(("1", "a"), ("2", "a")))
        self.assertIn("重复", self.cli(self.deck, tool="review_materials"))


if __name__ == "__main__":
    unittest.main()
