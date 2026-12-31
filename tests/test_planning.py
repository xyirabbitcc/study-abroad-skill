"""Exercise workback dates with synthetic milestones and a fixed clock."""
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
import unittest
from zoneinfo import ZoneInfo

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "study-abroad" / "scripts"
sys.path.insert(0, str(SCRIPTS))
try:
    import casebook as cb
    from _planning import MILESTONES, plan_tasks
finally:
    sys.path.pop(0)


LOCAL = ZoneInfo("Asia/Shanghai")
NOW = datetime.fromisoformat("2027-12-01T18:00+00:00")  # December 2 for the applicant.
PROGRAM = {"id": "a", "name": "University A", "track": "research"}


def plan(**deadlines):
    rows = plan_tasks(dict(PROGRAM, deadlines=deadlines), LOCAL, NOW)
    return {row[cb.TASK]: row for row in rows}


class Planning(unittest.TestCase):
    def test_provenance_stays_on_one_row_and_prep_uses_earliest_milestone(self):
        application = {"at": "2028-05-01 17:00", "zone": "America/New_York",
                       "source": "Bulletin, p. 2", "checked": "2027-12-01"}
        for key in ("funding", "nomination"):
            with self.subTest(key=key):
                rows = plan(application=application, **{
                    key: {"at": "2028-02-29 18:00", "zone": "UTC"},  # March 1 locally.
                    "reference": {"at": "2028-01-30 12:00", "zone": "UTC"},
                    "interview": {"at": "2028-01-20 13:00", "zone": "UTC"},
                    "deposit": {"at": "2028-06-04 12:00", "zone": "UTC"},
                })
                self.assertEqual(sum(bool(r[cb.DUE]) for r in rows.values()), 5)
                self.assertEqual(sum(bool(r[cb.SOURCE]) for r in rows.values()), 1)
                self.assertEqual(sum(bool(r[cb.CHECKED]) for r in rows.values()), 1)
                submission = rows[MILESTONES["application"]]
                self.assertEqual([submission[k] for k in (cb.DUE, cb.ZONE, cb.SOURCE, cb.CHECKED)],
                                 [application[k] for k in ("at", "zone", "source", "checked")])
                self.assertEqual(submission[cb.ACTION], "2028-04-30")
                self.assertEqual(rows["核对申请回执与收件"][cb.ACTION], "2028-05-01")
                self.assertEqual(rows["推荐人同意与邀请"][cb.ACTION], "2028-01-02")
                self.assertEqual(rows["研究计划与学术简历联审"][cb.ACTION], "2028-02-09")
                self.assertEqual(rows["递交前复核"][cb.ACTION], "2028-02-27")
                self.assertEqual(rows[MILESTONES[key]][cb.ACTION], "2028-02-28")
                self.assertEqual(rows[MILESTONES["interview"]][cb.ACTION], "2028-01-13")
                self.assertEqual(rows[MILESTONES["deposit"]][cb.ACTION], "2028-05-30")

    def test_urgent_application_and_just_passed_instant(self):
        rows = plan(application={"at": "2027-12-01 18:01", "zone": "UTC"})
        self.assertEqual({r[cb.ACTION] for r in rows.values()}, {"2027-12-02"})
        self.assertNotIn("已过", rows[MILESTONES["application"]][cb.NEXT])
        passed = plan(application={"at": "2027-12-01 18:00", "zone": "UTC"})
        self.assertIn("已过", passed[MILESTONES["application"]][cb.NEXT])
        self.assertEqual(passed[MILESTONES["application"]][cb.ACTION], "2027-12-02")
        self.assertFalse(passed["递交前复核"][cb.ACTION])

    def test_preserve_partial_dates_and_verify_without_guessing(self):
        for event in ({}, {"at": "2028-05-30"}, {"at": "2028-05-30", "zone": "UTC"},
                      {"at": "2028-05-30 15:00"}, {"at": "2028-05-30 15:00", "zone": "unknown"},
                      {"at": "2028-03-12 02:30", "zone": "America/New_York"},
                      {"at": "2028-11-05 01:30", "zone": "America/New_York"}):
            with self.subTest(event=event):
                rows = plan(application=event)
                row = rows[MILESTONES["application"]]
                self.assertEqual(row[cb.DUE], event.get("at", ""))
                self.assertEqual(row[cb.ACTION], "2027-12-02")
                self.assertIn("先查", row[cb.NEXT])
                self.assertFalse(rows["递交前复核"][cb.ACTION])
        unknown = plan(funding={"at": "TBD", "zone": "未知", "source": None})
        self.assertFalse(any(r[cb.DUE] or r[cb.ZONE] or r[cb.SOURCE] for r in unknown.values()))
        self.assertEqual(set(unknown) & set(MILESTONES.values()),
                         {MILESTONES["application"], MILESTONES["funding"]})

    def test_invalid_objects_and_unsafe_cells(self):
        for bad in [None, [], {"track": []}, {"track": "Research"}, dict(PROGRAM, deadlines=[]),
                    dict(PROGRAM, deadlines={"other": {}})]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                plan_tasks(bad, LOCAL, NOW)
        for record in [None, 1, "2028-05-30", {"when": "soon"}, {"zone": "CST"}, {"source": 3},
                       {"checked": "2027-02-29"}, {"at": "2028-04-31"}, {"at": "2028-05-30 24:00"},
                       {"source": "=1+2"}, {"source": "  @x"}, {"source": "＋x"}, {"source": "a\nb"},
                       {"source": "https://user:secret@example.invalid"},
                       {"source": "https://example.invalid/?token=secret"}]:
            with self.subTest(record=record), self.assertRaises(ValueError):
                plan(application=record)
        with self.assertRaises(ValueError):
            plan_tasks(PROGRAM, LOCAL, NOW.replace(tzinfo=None))

    def test_both_locales_all_tracks_and_distinct_task_names(self):
        # Casebook chooses its output schema once at import. Keep the test runner's locale intact.
        script = """
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from _language import configure
configure()
from _planning import MILESTONES, plan_tasks
import casebook as cb
tz = ZoneInfo('UTC')
now = datetime(2027, 12, 1, tzinfo=tz)
print(json.dumps({t: plan_tasks(dict(id='a', name='A', track=t, deadlines=dict.fromkeys(MILESTONES, {})),
                                 tz, now) for t in cb.TRACKS}))
"""
        result = subprocess.run([sys.executable, "-B", "-c", script, "--lang", "en"],
                                cwd=SCRIPTS, capture_output=True, text=True, check=True)
        en = json.loads(result.stdout)
        self.assertEqual(len(en), 9)
        self.assertNotRegex(str(en), r"[\u3400-\u9fff]")
        self.assertIn("RP", str(en["research"]))
        self.assertIn("CV", str(en["research"]))
        self.assertIn("SOP", str(en["taught"]))
        self.assertNotIn("proposal", str(en["taught"]))
        zh = {t: plan_tasks(dict(PROGRAM, track=t, deadlines=dict.fromkeys(MILESTONES, {})),
                            LOCAL, NOW) for t in en}
        self.assertIn("申请陈述", str(zh["taught"]))
        for plans, title, state in ((zh, cb.TASK, cb.UNVERIFIED), (en, "Task", "Unverified")):
            distinct = set()
            for track, rows in plans.items():
                names = {row[title] for row in rows}
                self.assertEqual(len(names), len(rows))
                distinct.add(frozenset(names))
                for row in rows:
                    self.assertTrue(all(isinstance(v, str) for v in row.values()))
                    if plans is zh:
                        self.assertEqual(list(row), cb.FIELDS)
                        self.assertTrue(row[cb.NEXT] and row[cb.OWNER])
                        self.assertFalse(row[cb.PROOF])
                    self.assertEqual(row[cb.STATUS if plans is zh else "Status"], state)
            self.assertEqual(len(distinct), len(plans))


if __name__ == "__main__":
    unittest.main()
