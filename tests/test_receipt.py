"""Record fictional evidence through the CLI and inspect the regenerated workspace."""
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


FLOW = Path(__file__).resolve().parents[1] / "skills" / "study-abroad" / "scripts" / "flow.py"
MAIN = "Application submission"
AWARD = "Funding application"
LETTERS = "Reference receipt"


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        key = "Step" if "Step" in rows.fieldnames else "Task"
        return {row[key]: row for row in rows}


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "case"
        self.cli("--demo", "--lang", "en", "--tz", "UTC")
        self.lab = self.root / "programs/lab-a"
        self.steps = self.lab / "steps.csv"
        self.tasks = self.lab / "tasks.csv"
        self.today = datetime.now(timezone.utc).date()
        self.submission = dict(program="lab-a", milestone="application", event="submitted",
                               checked=(self.today - timedelta(days=1)).isoformat(),
                               evidence="Submission slip, redacted", version="v1")

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, "-B", str(FLOW), str(self.root), *map(str, args)],
                                cwd=self.base, capture_output=True, text=True, timeout=15)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def record(self, data, *, reject=False):
        source = self.base / "record.json"
        source.write_text(json.dumps(data), encoding="utf-8")
        if reject:
            before = snapshot(self.root)
            self.cli("--record", source, expected=2)
            self.assertEqual(snapshot(self.root), before)
        else:
            self.cli("--record", source)

    def events(self):
        text = (self.root / "deadlines.ics").read_text(encoding="utf-8").replace("\n ", "")
        blocks = [block.split("END:VEVENT")[0] for block in text.split("BEGIN:VEVENT")[1:]]
        return {next(s[8:] for s in block.splitlines() if s.startswith("SUMMARY:")): block
                for block in blocks}

    def test_submission_preserves_drafts_other_steps_and_exact_backups(self):
        # An applicant can continue editing a local copy and an unsent portal draft.
        rows = table(self.steps)
        rows[MAIN].update({"Local version": "v3", "Portal draft": "v2"})
        with self.steps.open("w", encoding="utf-8", newline="") as stream:
            out = csv.DictWriter(stream, fieldnames=list(reversed(rows[MAIN])), lineterminator="\n")
            out.writeheader()
            out.writerows(rows.values())
        before = {p.name: p.read_bytes() for p in (self.tasks, self.steps)}
        other = snapshot(self.lab.parent / "policy-b")
        original_tasks = table(self.tasks)
        due = "Due · lab-a · " + MAIN
        self.assertIn(due, self.events())
        self.record(self.submission)
        history, = (self.lab / "receipts").iterdir()
        self.assertEqual({p.name: p.read_bytes() for p in history.iterdir()}, before)
        self.assertEqual(snapshot(self.lab.parent / "policy-b"), other)
        steps, tasks = table(self.steps), table(self.tasks)
        for name in (AWARD, LETTERS):
            self.assertEqual(steps[name], rows[name])
            self.assertEqual(tasks[name], original_tasks[name])
        self.assertEqual([steps[MAIN][key] for key in ("Local version", "Portal draft",
                                                     "Submitted version", "Status")],
                         ["v3", "v2", "v1", "Submitted"])
        self.assertIn("portal draft differs", (self.root / "board.md").read_text(encoding="utf-8"))
        self.assertEqual(tasks[MAIN]["Status"], "Done")
        self.assertEqual(tasks[MAIN]["Completion evidence"], self.submission["evidence"])
        self.assertEqual(tasks[MAIN]["Checked"], original_tasks[MAIN]["Checked"])
        self.assertEqual(steps[MAIN]["Checked"], self.submission["checked"])
        self.assertNotIn(due, self.events())
        self.assertNotIn("Action · lab-a · " + MAIN, self.events())
        self.assertIn("Due · lab-a · " + AWARD, self.events())
        self.assertIn("Due · policy-b · " + MAIN, self.events())
        self.assertIn("Action · lab-a · Match the application receipt and incoming records", self.events())
        saved = snapshot(self.lab)
        self.record(self.submission)
        self.assertEqual(snapshot(self.lab), saved)

    def test_receipt_must_match_submitted_version_and_cannot_regress(self):
        self.record(self.submission)
        received = dict(self.submission, event="received", checked=self.today.isoformat(),
                        evidence="Portal confirms receipt")
        self.record(dict(received, version="v2"), reject=True)
        self.record(dict(self.submission, evidence="Conflicting slip"), reject=True)
        self.record(received)
        step = table(self.steps)[MAIN]
        self.assertEqual((step["Status"], step["Submitted version"]), ("Received", "v1"))
        self.assertEqual(table(self.tasks)[MAIN]["Completion evidence"], received["evidence"])
        self.assertEqual(len(list((self.lab / "receipts").iterdir())), 2)
        changes = (self.root / "brief.md").read_text(encoding="utf-8").split("## Since last run")[1]
        self.assertIn("lab-a · Form 1 · " + MAIN, changes)
        self.assertNotIn(AWARD, changes)
        self.record(received)
        changes = (self.root / "brief.md").read_text(encoding="utf-8").split("## Since last run")[1]
        self.assertNotIn(MAIN, changes)
        self.record(dict(self.submission, checked=self.today.isoformat()), reject=True)
        self.record(dict(self.submission, milestone="funding", version="fund-v3"))
        self.assertEqual(table(self.steps)[AWARD]["Status"], "Submitted")
        self.assertEqual(table(self.steps)[MAIN], step)
        self.assertNotIn("Due · lab-a · " + AWARD, self.events())

    def test_existing_final_step_without_version_is_not_identical(self):
        self.record(self.submission)
        rows = table(self.steps)
        rows[MAIN]["Submitted version"] = ""
        with self.steps.open("w", encoding="utf-8-sig", newline="") as stream:
            out = csv.DictWriter(stream, fieldnames=rows[MAIN].keys())
            out.writeheader()
            out.writerows(rows.values())
        self.record(self.submission, reject=True)
        self.assertEqual(table(self.steps)[MAIN]["Submitted version"], "")

    def test_record_reuses_chinese_layout_and_keeps_evidence_out_of_calendar(self):
        self.root = self.base / "zh"
        self.cli("--demo", "--lang", "zh", "--tz", "UTC")
        self.record(dict(self.submission, evidence="已脱敏的递交确认"))
        folder = self.root / "项目/lab-a"
        with (folder / "环节.csv").open(encoding="utf-8-sig", newline="") as stream:
            steps = {row["环节"]: row for row in csv.DictReader(stream)}
        self.assertEqual(steps["申请递交"]["状态"], "已提交")
        self.assertEqual(steps["申请递交"]["证据"], "已脱敏的递交确认")
        self.assertEqual(steps["推荐信收件"]["状态"], "待核")
        self.assertFalse((self.root / "programs").exists())
        self.assertNotIn("已脱敏的递交确认", (self.root / "deadlines.ics").read_text(encoding="utf-8"))
        self.assertNotIn("截止 · lab-a · 申请递交", self.events())
        self.assertIn("截止 · lab-a · 资助申请", self.events())

    def test_reference_dispatch_partial_and_complete(self):
        sent = dict(program="lab-a", milestone="reference", event="sent", checked=self.today.isoformat(),
                    evidence="Invitation history", received=0, required=2)
        action = "Action · lab-a · " + LETTERS
        self.record(sent)
        self.assertEqual(table(self.steps)[LETTERS]["Status"], "Waiting")
        self.assertNotIn("Due · lab-a · " + LETTERS, self.events())
        self.assertIn("DTSTART;VALUE=DATE:", self.events()[action])
        self.assertNotIn("VALARM", self.events()[action])
        partial = dict(sent, event="received", received=1, evidence="Portal count")
        self.record(partial)
        self.assertIn("Waiting 1/2", (self.root / "brief.md").read_text(encoding="utf-8"))
        self.assertEqual(table(self.steps)[LETTERS]["Evidence"], "[1/2] Portal count")
        task = table(self.tasks)[LETTERS]
        self.assertEqual((task["Status"], task["Completion evidence"]), ("Waiting", ""))
        self.assertIn(action, self.events())
        saved = snapshot(self.lab)
        self.record(partial)
        self.assertEqual(snapshot(self.lab), saved)
        for conflict in [sent, dict(partial, required=3), dict(partial, checked=self.submission["checked"]),
                         dict(sent, received=2), dict(partial, received=0), dict(partial, received=True),
                         dict(partial, received=3)]:
            with self.subTest(conflict=conflict):
                self.record(conflict, reject=True)
        self.record(dict(partial, received=2))
        self.assertEqual(table(self.steps)[LETTERS]["Status"], "Received")
        self.assertEqual(table(self.tasks)[LETTERS]["Completion evidence"], "[2/2] Portal count")
        self.assertNotIn(action, self.events())
        self.assertEqual(table(self.steps)[MAIN]["Status"], "Unverified")

    def test_nomination_follow_up_capped_at_exact_deadline(self):
        day = self.today + timedelta(days=1)
        milestone = dict(at=day.isoformat() + " 14:30", zone="UTC",
                         source="Example nomination notice", checked=self.today.isoformat())
        plan = self.base / "next.json"
        program = dict(id="ex", name="Fictional exchange", track="exchange", deadlines={"nomination": milestone})
        plan.write_text(json.dumps({"programs": [program]}), encoding="utf-8")
        self.cli("--plan", plan)
        item = "ex · Home institution nomination"
        due, action = "Due · " + item, "Action · " + item
        original = self.events()[due]
        sent = dict(program="ex", milestone="nomination", event="sent", checked=self.today.isoformat(),
                    evidence="Home institution dispatch log")
        self.record(sent)
        events = self.events()
        self.assertIn(f"DTSTART:{day:%Y%m%d}T143000Z", events[due])
        self.assertIn(f"DTSTART;VALUE=DATE:{day:%Y%m%d}", events[action])
        self.assertIn(next(s for s in original.splitlines() if s.startswith("UID:")), events[due])
        self.assertNotIn(sent["evidence"], events[action])
        self.record(dict(sent, event="received", evidence="Host confirmation"))
        self.assertNotIn(action, self.events())
        self.assertNotIn(due, self.events())

    def test_bad_inputs_leave_workspace_unchanged(self):
        for change in [{"program": "other"}, {"program": "policy-b", "milestone": "funding"},
                       {"milestone": "interview"}, {"event": "sent"}, {"extra": 1},
                       {"version": ""}, {"evidence": "Unverified"}, {"evidence": "user@example.invalid"},
                       {"evidence": "https://example.invalid/private"}, {"evidence": "  =1+2"},
                       {"checked": (self.today + timedelta(days=2)).isoformat()}]:
            with self.subTest(change=change):
                self.record(dict(self.submission, **change), reject=True)
        self.record({key: value for key, value in self.submission.items() if key != "version"}, reject=True)
        with self.tasks.open("a", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerow(table(self.tasks)[MAIN].values())
        self.record(self.submission, reject=True)
        self.assertFalse((self.lab / "receipts").exists())


if __name__ == "__main__":
    unittest.main()
