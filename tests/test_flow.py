"""Exercise the public workflow commands against disposable local records."""
import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "study-abroad" / "scripts"
PROGRAM = {"id": "sample", "name": "Fictional program", "track": "research"}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() if p.is_file() else None
            for p in folder.rglob("*")}


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save_table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


class FlowCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / "records"

    def cli(self, *args, tool="flow", expected=0):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(SCRIPTS / (tool + ".py")), *map(str, args)],
            cwd=self.home, capture_output=True, encoding="utf-8", timeout=15)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def plan(self, *programs):
        path = self.home / "plan.json"
        path.write_text(json.dumps({"programs": programs}, ensure_ascii=False), encoding="utf-8")
        return path

    def events(self, root):
        data = (root / "deadlines.ics").read_bytes()
        self.assertTrue(data.startswith(b"BEGIN:VCALENDAR\r\n"))
        self.assertTrue(data.endswith(b"END:VCALENDAR\r\n"))
        self.assertNotRegex(data.replace(b"\r\n", b""), rb"[\r\n]")
        text = data.decode("utf-8").replace("\r\n ", "")
        result = {}
        for chunk in text.split("BEGIN:VEVENT\r\n")[1:]:
            body, end, _ = chunk.partition("END:VEVENT\r\n")
            self.assertTrue(end)
            uid, = [line[4:] for line in body.splitlines() if line.startswith("UID:")]
            self.assertNotIn(uid, result)
            result[uid] = body
        state = json.loads(read(root / "flow-state.json"))
        self.assertEqual(state["events"], len(result))
        return result

    def test_same_length_rewrite_and_declared_gap(self):
        files = self.root / "files"
        files.mkdir(parents=True)
        cv = files / "cv.txt"
        cv.write_text("I read four surveys", encoding="utf-8")
        plan = self.plan(dict(PROGRAM, materials=[
            dict(role="cv", path="files/cv.txt", allow=True),
            dict(role="sop", allow=False, missing=True),
            dict(role="private", allow=False)]))
        self.cli(self.root, "--plan", plan, "--lang", "en", "--tz", "UTC")
        brief = read(self.root / "brief.md")
        self.assertIn("Reported missing", brief)
        self.assertIn("private — Skipped", brief)
        cv.write_text("I read five surveys", encoding="utf-8")
        self.cli(self.root)
        delta = read(self.root / "brief.md").split("## Since last run")[1]
        self.assertIn("sample · cv", delta)
        self.assertNotIn("surveys", read(self.root / "flow-state.json") + delta)

    def test_demo_auto_resumes_in_each_language_with_stable_event_ids(self):
        for lang, board, title, unchanged, due in [
            ("zh", "进度总览.md", "今日申请简报", "未变", "截止"),
            ("en", "board.md", "Application brief", "No changes", "Due"),
        ]:
            with self.subTest(lang=lang):
                root = self.home / lang
                self.cli("--lang", lang, root, "--demo")
                self.assertIn(title, read(root / "brief.md"))
                self.assertIn("lab-a", read(root / board))
                self.assertIn("policy-b", read(root / board))
                before = self.events(root)
                self.assertTrue(any(f"SUMMARY:{due} · " in body and "BEGIN:VALARM" in body
                                    for body in before.values()))
                self.assertTrue(any("DTSTART;VALUE=DATE:" in body for body in before.values()))
                self.cli(root)
                self.assertIn(unchanged, read(root / "brief.md"))
                self.assertEqual(set(before), set(self.events(root)))
                saved = snapshot(root)
                self.cli(root, "--demo", expected=2)
                self.assertEqual(saved, snapshot(root))

    def test_material_fix_and_evidence_backed_closure_survive_plan_replay(self):
        root = self.root
        self.cli(root, "--demo", "--lang", "en")
        brief = read(root / "brief.md")
        for issue in ("rp — Review", "sop — Missing", "reflection — Skipped"):
            self.assertIn(issue, brief)
        self.assertNotIn("Old College", brief)
        original = self.events(root)
        target = "lab-a · Funding application"
        ids = {uid for uid, body in original.items() if target in body}
        self.assertTrue(any("BEGIN:VALARM" in original[uid] for uid in ids))
        self.assertTrue(any("DTSTART;VALUE=DATE:" in original[uid] for uid in ids))
        tasks = root / "programs/lab-a/tasks.csv"
        rows = read_table(tasks)
        funding = next(r for r in rows if r["Task"] == "Funding application")
        funding.update({"Owner": "private-owner", "Status": "Done", "Completion evidence": "TBD"})
        save_table(tasks, rows)
        proposal = root / "files/research.txt"
        proposal.write_text("Study access to adult education.\n", encoding="utf-8")
        self.cli(root)
        brief = read(root / "brief.md")
        self.assertIn("rp — No rule triggered", brief)
        changes = brief.split("## Since last run", 1)[1]
        self.assertIn("lab-a · rp", changes)
        self.assertIn(target, changes)
        self.assertIn("Missing completion evidence", brief)
        self.assertEqual(set(self.events(root)), set(original))
        self.assertNotIn("private-owner", read(root / "deadlines.ics"))
        funding["Completion evidence"] = "private-receipt"
        save_table(tasks, rows)
        saved = snapshot(root / "programs")
        self.cli(root, "--plan", root / "demo-plan.json")
        self.assertEqual(saved, snapshot(root / "programs"))
        self.assertEqual(set(self.events(root)), set(original) - ids)
        brief = read(root / "brief.md")
        overview, changes = brief.split("## Since last run", 1)
        self.assertNotIn(target, overview)
        self.assertIn(target, changes)
        self.assertNotIn("private-receipt", read(root / "deadlines.ics"))
        self.cli(root)
        self.assertEqual(set(self.events(root)), set(original) - ids)
        self.assertIn("No changes", read(root / "brief.md"))

    def test_closing_first_of_two_same_named_tasks_preserves_second_uid(self):
        root = self.root
        self.cli(root, "--lang", "en", "--tz", "UTC", "--plan", self.plan(PROGRAM))
        tasks = root / "programs/sample/tasks.csv"
        rows = read_table(tasks)
        today = datetime.now(timezone.utc).date()
        dates = [today + timedelta(days=n) for n in (20, 25)]
        for day in dates:
            rows.append({"Task": "Review offer", "Status": "To do", "Source": "Sample letter",
                         "Checked": today.isoformat(), "Time zone": "UTC",
                         "Official deadline": f"{day} 15:30"})
        save_table(tasks, rows)
        self.cli(root)
        before = self.events(root)
        first, second = [next(uid for uid, body in before.items()
                              if f"DTSTART:{day:%Y%m%d}T153000Z" in body) for day in dates]
        self.assertNotEqual(first, second)
        rows[-2].update({"Status": "Done", "Completion evidence": "Letter confirmed"})
        save_table(tasks, rows)
        self.cli(root)
        after = self.events(root)
        self.assertNotIn(first, after)
        self.assertIn(second, after)
        self.assertIn(f"DTSTART:{dates[1]:%Y%m%d}T153000Z", after[second])

    def test_new_records_accept_only_files_and_preserve_originals(self):
        files = self.root / "files"
        files.mkdir(parents=True)
        (files / "陈述.txt").write_text("First draft for an example.\n", encoding="utf-8")
        plan = self.plan(dict(PROGRAM, materials=[
            {"role": "sop", "path": "files/陈述.txt", "allow": True, "words": 2}]))
        note = self.root / "personal.md"
        note.write_text("Keep this file.", encoding="utf-8")
        saved = snapshot(self.root)
        args = (self.root, "--lang", "en", "--tz", "UTC", "--plan", plan)
        self.cli(*args, expected=2)
        self.assertEqual(snapshot(self.root), saved)
        note.rename(self.home / note.name)
        originals = snapshot(files)
        self.cli(*args)
        self.assertEqual(snapshot(files), originals)
        self.assertIn("Words over the limit", read(self.root / "brief.md"))
        self.assertTrue((self.root / "programs/sample/steps.csv").is_file())

    def test_append_to_existing_casebook_and_reject_changed_import(self):
        root = self.root
        self.cli("init", root, "--lang", "en", "--tz", "Asia/Shanghai", tool="casebook")
        self.cli("add", root, "existing", "--track", "taught", "--name", "Demo", tool="casebook")
        saved = snapshot(root / "programs/existing")
        self.cli("--plan", self.plan(PROGRAM), root)
        self.assertEqual(saved, snapshot(root / "programs/existing"))
        self.assertIn("Asia/Shanghai", read(root / "brief.md"))
        self.assertIn("existing", read(root / "board.md"))
        self.assertIn("sample", read(root / "board.md"))
        saved = snapshot(root)
        for program in (dict(PROGRAM, name="Replacement"), dict(PROGRAM, id="existing")):
            with self.subTest(program=program):
                self.cli(root, "--plan", self.plan(dict(PROGRAM, id="extra"), program), expected=2)
                self.assertEqual(snapshot(root), saved)

    def test_unverified_times_and_dst_gaps_or_overlaps_never_get_timed_events(self):
        today = datetime.now(timezone.utc).date()
        year = today.year + 2

        def sunday(month, first):
            day = date(year, month, first)
            return day + timedelta(days=(6 - day.weekday()) % 7)

        def milestone(at, **changes):
            return dict({"at": at, "zone": "America/New_York", "source": "Fictional notice",
                         "checked": today.isoformat()}, **changes)

        deadlines = {
            "application": milestone(f"{year}-01-31 12:00"),
            "funding": milestone(f"{sunday(3, 8)} 02:30"),
            "reference": milestone(f"{sunday(11, 1)} 01:30"),
            "nomination": milestone(f"{year}-03-15"),
            "interview": milestone(f"{year}-03-15 17:30", zone=""),
            "deposit": milestone(f"{year}-04-01 12:00", source="TBD"),
        }
        plan = self.plan(dict(PROGRAM, deadlines=deadlines))
        self.cli(self.root, "--lang", "en", "--tz", "UTC", "--plan", plan)
        events = self.events(self.root)
        timed = [body for body in events.values() if "DTSTART:" in body]
        self.assertEqual(len(timed), 1)
        self.assertIn("Application submission", timed[0])
        self.assertIn(f"DTSTART:{year}0131T170000Z", timed[0])
        brief = read(self.root / "brief.md")
        for issue in ("Ambiguous or nonexistent", "Date only", "no time zone", "No timed event"):
            self.assertIn(issue, brief)

    def test_verified_source_and_check_date_are_required_after_csv_edits(self):
        root = self.root
        self.cli("init", root, "--tz", "UTC", "--lang", "en", tool="casebook")
        path = root / "shared-tasks.csv"
        rows = read_table(path)
        today = datetime.now(timezone.utc).date()
        due = today + timedelta(days=30)
        valid = {"Status": "To do", "Checked": today.isoformat(), "Source": "Fictional notice",
                 "Time zone": "UTC", "Official deadline": f"{due} 11:00"}
        rows.extend([
            dict(valid, Task="Missing source", Source="未知"),
            dict(valid, Task="Unchecked", Checked=""),
            dict(valid, Task="Future check", Checked=due.isoformat()),
            dict(valid, Task="Invalid check", Checked="invalid"),
            dict(valid, Task="Still open", Status="Done", **{"Completion evidence": "未知"}),
        ])
        save_table(path, rows)
        self.cli(root)
        timed = [body for body in self.events(root).values() if "DTSTART:" in body]
        self.assertEqual(len(timed), 1)
        self.assertIn("Still open", timed[0])
        brief = read(root / "brief.md")
        for label in ("Missing source", "Unchecked", "Future check", "Invalid check", "Still open"):
            self.assertIn(label, brief)

    def test_entire_plan_validated_before_new_or_existing_workspace_writes(self):
        existing = self.home / "existing"
        self.cli("init", existing, "--tz", "UTC", "--lang", "en", tool="casebook")
        saved = snapshot(existing)
        for invalid in (dict(PROGRAM, id="SAMPLE"),
                        dict(PROGRAM, id="bad", deadlines={"application": {"at": "2028-02-30"}}),
                        dict(PROGRAM, id="bad", materials=[{"role": "cv", "path": "../outside.txt"}])):
            with self.subTest(invalid=invalid):
                plan = self.plan(PROGRAM, invalid)
                self.cli(self.root, "--plan", plan, "--tz", "UTC", "--lang", "en", expected=2)
                self.assertEqual(snapshot(self.root), {})
                self.cli(existing, "--plan", plan, expected=2)
                self.assertEqual(snapshot(existing), saved)

    def test_personal_files_in_output_locations_block_the_batch(self):
        plan = self.plan(PROGRAM)
        for name in ("brief.md", "deadlines.ics", "flow-state.json", "board.md"):
            with self.subTest(filename=name):
                root = self.home / ("case-" + name)
                self.cli("init", root, "--tz", "UTC", "--lang", "en", tool="casebook")
                (root / name).write_text("My own notes.\n", encoding="utf-8")
                saved = snapshot(root)
                self.cli(root, "--plan", plan, expected=2)
                self.assertEqual(snapshot(root), saved)


if __name__ == "__main__":
    unittest.main()
