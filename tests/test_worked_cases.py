"""Keep the worked English deliverables, counts and teaching examples aligned."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/study-abroad"
GUIDES = SKILL / "references"


def versions(name):
    return [(p / name).read_text(encoding="utf-8") for p in (GUIDES, GUIDES / "en")]


class WorkedCases(unittest.TestCase):
    def test_proposal_and_revised_text(self):
        drafts = []
        for doc in versions("paired-case.md"):
            first = doc.split("### Does calibrating", 1)[1].split("## 4", 1)[0]
            sections = first.strip().split("\n\n")[1:]
            self.assertEqual(len(sections), 6)
            ending = doc.split("## 7", 1)[1].strip().split("\n\n")[2:4]
            self.assertTrue(ending[0].startswith("My proposed measure"))
            self.assertEqual(len(" ".join(sections).split()), 464)
            self.assertEqual(len(" ".join(sections[:4] + ending).split()), 442)
            cv = doc.split("**Applicant K**", 1)[1].split("## 5", 1)[0]
            self.assertIn("Submitted September 2026", cv)
            self.assertIn("16 test clips", first)
            self.assertIn("60 of 80", first)
            drafts.append((sections, ending, cv))
        self.assertEqual(*drafts)

    def test_check_overlap_and_denominators(self):
        # A clip ID is the fan, speed and clip number. Fans 1–8 stand for the held-out eight.
        all_clips = {(fan, s, c) for fan in range(1, 41) for s in (0, 1) for c in range(1, 6)}
        first = {item for item in all_clips if item[2] == 5}
        second = {item for item in all_clips if item[0] <= 8}
        self.assertEqual([len(first), len(second), len(first & second)], [80, 80, 16])
        recordings = lambda items: {item[:2] for item in items}
        shared = [len(recordings(test) & recordings(all_clips - test)) for test in (first, second)]
        self.assertEqual(shared, [80, 0])

    def test_masters_samples(self):
        blocks = [re.findall(r"\x60{3}text\n(.*?)\n\x60{3}", doc, re.S)
                  for doc in versions("masters-case.md")]
        self.assertEqual(*blocks)
        self.assertEqual(len(blocks[0]), 5)
        sop, answer = blocks[0][1:3]
        self.assertEqual([len(p.split()) for p in sop.split("\n\n")], [44, 74, 55, 60, 54])
        self.assertEqual(len(sop.split()), 287)
        self.assertEqual(len(answer.split()), 69)

    def test_quoted_examples_in_both_languages(self):
        for name in ("offer-lab.md", "outreach-case.md"):
            copies = [[line for line in doc.splitlines() if line.startswith(">")] for doc in versions(name)]
            self.assertGreater(len(copies[0]), 4)
            self.assertEqual(*copies)
        sheet = (SKILL / "assets/rp-cv-workbook.md").read_text()
        other = (SKILL / "assets/研究计划与简历工作表.md").read_text()
        for example in ("Derived a finite-step", "I will first check", "Checked the bound"):
            self.assertEqual(sheet.split(example)[1].split("*")[0], other.split(example)[1].split("*")[0])

    def test_practice_and_answer_keys(self):
        doc = (ROOT / "examples/practice.md").read_text()
        self.assertEqual(doc.count("<details>"), 3)
        self.assertEqual(doc.count("</details>"), 3)
        for label, limit in (("CV", 35), ("RP", 95)):
            copy = doc.split(f"**{label}**\n\n> ")[1].split("\n\n")[0]
            self.assertLessEqual(len(copy.split()), limit)
        self.assertIn("No assistance of any kind", doc)
        self.assertIn("20 minutes", doc)
        self.assertIn("1,500", doc)
