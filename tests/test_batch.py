"""Offline material preflight using disposable, fictional files."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "study-abroad" / "scripts"
sys.path.insert(0, str(SCRIPTS))
try:
    import _batch as batch
    import _language
finally:
    sys.path.pop(0)


def selected(role, path, **options):
    return {"role": role, "allow": True, "path": path, **options}


def notes(row):
    return "\n".join(row["notes"])


class BatchMaterials(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "case"
        (self.root / "files").mkdir(parents=True)
        lang = patch.object(_language, "_language", "en")
        lang.start()
        self.addCleanup(lang.stop)

    def check(self, *specs, avoid=None):
        rows = batch.check_files(self.root, list(specs), avoid if avoid is not None else [])
        self.assertEqual([r["role"] for r in rows], [s["role"] for s in specs])
        for row in rows:
            self.assertEqual(set(row), {"role", "path", "status", "notes"})
            self.assertTrue(row["notes"])
            self.assertNotIn("Confidential", notes(row))
            self.assertNotIn(str(self.root), notes(row))
        return rows

    def test_skipped_files_are_not_even_probed(self):
        with patch.object(batch, "local_entry", side_effect=AssertionError("unexpected access")):
            self.assertEqual(self.check(), [])
            rows = self.check({"role": "cv", "path": "private.md"}, {"role": "ps", "allow": False})
            self.assertEqual([row["status"] for row in rows], ["skip", "skip"])
            self.assertEqual(rows[1]["path"], "")
            batch.validate_specs([selected("rp", "files/rp.md")], [])

    def test_bad_config_rejected_before_reading_first_selected_file(self):
        valid = selected("cv", "files/cv.md")
        invalid = [None, {}, {"role": " "}, {"role": "CV"}, {"role": 1}, {"role": "bad\nrow"}]
        invalid.extend({"role": "rp", **option} for option in [
            {"allow": 1}, {"allow": "true"}, {"path": None}, {"word": 42}, {"words": False},
            {"words": -1}, {"chars": 2.5}, {"avoid": "Old"}, {"keep": [""]},
            {"keep": ["x" * (batch.MAX_TERM_LENGTH + 1)]}, {"avoid": ["x"] * (batch.MAX_TERMS + 1)},
            {"same_sentence": ["one"]}, {"same_sentence": ["x | "]},
        ])
        invalid.append({"role": "ps", "same_sentence": ["one|two"]})
        with patch.object(batch, "local_entry", side_effect=AssertionError("unexpected access")):
            for spec in invalid:
                with self.subTest(spec=spec), self.assertRaises(ValueError):
                    self.check(valid, spec)
            for specs, avoid in [({}, []), ([valid], "Old"), ([valid], [False]),
                                 ([{"role": str(i)} for i in range(batch.MAX_FILES + 1)], [])]:
                with self.assertRaises(ValueError):
                    batch.validate_specs(specs, avoid)

    def test_paths_are_relative_on_posix_and_windows(self):
        for path in ["/outside.txt", "../a", "a/../../b", "a/.. /b", "C:/a", "D:relative",
                     r"\\server\share\file", r"dir\..\escape", "//server/share", "a\x00b", "a:b", "."]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                batch.validate_specs([selected("rp", path)], [])

    def test_links_and_directories_cannot_redirect_a_read(self):
        outside = self.root.parent / "outside.txt"
        outside.write_text("Confidential", encoding="utf-8")
        try:
            (self.root / "alias.txt").symlink_to(outside)
            (self.root / "outside").symlink_to(self.root.parent, target_is_directory=True)
            (self.root / "dangling.txt").symlink_to(self.root / "not-here")
            os.link(outside, self.root / "hard.txt")
        except (NotImplementedError, OSError) as exc:
            self.skipTest(str(exc))
        with patch.object(batch, "local_open", side_effect=AssertionError("unexpected open")):
            for path in ("files", "alias.txt", "outside/outside.txt", "dangling.txt", "hard.txt"):
                with self.subTest(path=path):
                    self.assertEqual(self.check(selected("rp", path))[0]["status"], "error")

    def test_missing_unreadable_and_empty_do_not_stop_a_batch(self):
        (self.root / "bad.txt").write_bytes(b"Confidential\xff")
        (self.root / "bad.docx").write_bytes(b"Confidential")
        (self.root / "image.pdf").touch()
        (self.root / "blank.md").write_text("  \n", encoding="utf-8")
        (self.root / "ok.txt").write_text("Ready", encoding="utf-8")
        rows = self.check({"role": "rp", "allow": True}, selected("cv", "missing/file.md"),
                          selected("essay", "bad.txt"), selected("extra", "bad.docx"),
                          selected("scan", "image.pdf"), selected("ps", "blank.md"), selected("letter", "ok.txt"))
        self.assertEqual([r["status"] for r in rows], ["missing", "missing", "error", "error", "error", "flag", "ok"])
        self.assertIn("File not found", notes(rows[1]))
        self.assertIn("No readable", notes(rows[-2]))

    def test_raw_text_counts_and_anonymous_term_matches(self):
        original = "Submit  🎓\r\n"
        file = self.root / "files/draft.MD"
        file.write_bytes(original.encode("utf-8-sig"))
        spec = selected("ps", "files/draft.MD", words=2, chars=10, keep=["ＳＵＢＭＩＴ"], avoid=["MIT"])
        row, = self.check(spec)
        self.assertEqual(row["status"], "ok")
        self.assertIn("Characters 10 / 10", notes(row))
        self.assertIn("Words 2 / 2", notes(row))
        spec.update(words=1, chars=9)
        self.assertEqual(notes(self.check(spec)[0]).count("over the limit by 1"), 2)
        self.assertEqual(file.read_bytes(), original.encode("utf-8-sig"))
        file.write_text("Confidential [Professor]\nOld   University\nＴＢＤ", encoding="utf-8")
        spec.update(avoid=["Confidential"], keep=["Confidential", "MissingSubject"])
        row, = self.check(spec, avoid=["OLD UNIVERSITY"])
        self.assertEqual(row["status"], "flag")
        self.assertIn("placeholder", notes(row))
        self.assertIn("2 matched avoid", notes(row))
        self.assertIn("keep 2", notes(row))
        self.assertNotIn("MissingSubject", notes(row))
        self.assertNotIn("University", notes(row))
        with patch.object(_language, "_language", "zh"):
            self.assertIn("占位符", notes(self.check(spec)[0]))

    def test_rp_citations_and_same_sentence_groups_in_either_order(self):
        rp = selected("rp", "study.txt", same_sentence=["Confidential|12%"])
        cv = selected("cv", "cv.md")
        proposal, resume = self.root / "study.txt", self.root / "cv.md"
        proposal.write_text("Confidential reached 12% [1].\nReferences\n[1] Study", encoding="utf-8")
        resume.write_text("Confidential reached 12%.", encoding="utf-8")
        rows = self.check(cv, rp)
        self.assertEqual([r["status"] for r in rows], ["ok", "ok"])
        self.assertIn("Numbered citations checked", notes(rows[1]))
        proposal.write_text("Confidential reached 12% [2].\nReferences\n[1] Study", encoding="utf-8")
        for text in ["Confidential reached 112%.", "Confidential. Results were 12%.",
                     "Projects\nReferences\n[1] Confidential reached 12%."]:
            resume.write_text(text, encoding="utf-8")
            a, b = self.check(rp, cv)
            self.assertEqual([a["status"], b["status"]], ["flag", "flag"])
            self.assertIn("bibliography", notes(a))
            self.assertIn("single sentence", notes(b))
            self.assertNotIn("12%", notes(b))

    def test_gpa_review_only_marks_affected_authorized_roles(self):
        for name, text in [("rp", "GPA 3.84 / 4"), ("cv", "CGPA 3.81/4"), ("letter", "Support")]:
            (self.root / name).with_suffix(".md").write_text(text, encoding="utf-8")
        specs = [selected(role, role + ".md") for role in ("rp", "cv", "letter")]
        a, b, c = self.check(*specs)
        self.assertEqual([a["status"], b["status"], c["status"]], ["flag", "flag", "ok"])
        self.assertIn("GPA", notes(a))
        self.assertNotIn("3.8", notes(a) + notes(b))
        specs[1]["allow"] = False
        self.assertEqual([r["status"] for r in self.check(*specs)], ["ok", "skip", "ok"])

    def test_office_preserves_review_flags_and_checks_text(self):
        with ZipFile(self.root / "cv.docx", "w", ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", '<doc xmlns="w"><p><ins><t>Confidential TODO</t></ins></p></doc>')
            z.writestr("word/comments.xml", '<comments xmlns="w"><comment/></comments>')
        with ZipFile(self.root / "deck.pptx", "w", ZIP_DEFLATED) as z:
            z.writestr("ppt/_rels/presentation.xml.rels", '<R><r Id="a" Type="r/slide" Target="slides/a.xml"/></R>')
            z.writestr("ppt/presentation.xml", '<p xmlns:r="r"><sldIdLst><sldId r:id="a"/></sldIdLst></p>')
            z.writestr("ppt/slides/a.xml", '<s xmlns="s" show="0"><p><t>Confidential</t></p></s>')
        cv, deck = selected("cv", "cv.docx"), selected("deck", "deck.pptx")
        a, b = self.check(cv, deck, avoid=["Confidential"])
        self.assertEqual([a["status"], b["status"]], ["flag", "flag"])
        for word in ["tracked changes", "comments", "placeholder", "Words 2"]:
            self.assertIn(word, notes(a))
        self.assertIn("hidden", notes(b))
        self.assertIn("matched avoid", notes(b))
        for name in ["MAX_BODY_CHARS", "MAX_OFFICE_BYTES"]:
            with self.subTest(name=name), patch.object(batch, name, 1):
                self.assertEqual([r["status"] for r in self.check(cv, deck)], ["error", "error"])
        with patch.object(batch.review, "MAX_XML_TOTAL", 1):
            self.assertEqual(self.check(cv)[0]["status"], "error")

    def test_plain_text_has_a_byte_limit(self):
        (self.root / "notes.txt").write_bytes("你好".encode())
        spec = selected("other", "notes.txt")
        with patch.object(batch, "MAX_TEXT_BYTES", 6):
            self.assertEqual(self.check(spec)[0]["status"], "ok")
        with patch.object(batch, "MAX_TEXT_BYTES", 5):
            self.assertEqual(self.check(spec)[0]["status"], "error")
        (self.root / "notes.txt").write_bytes(b"X\x00Y\x00")
        self.assertEqual(self.check(spec)[0]["status"], "error")


if __name__ == "__main__":
    unittest.main()
