"""Unit tests for the offline iCalendar renderer, using fictional tasks."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from zoneinfo import ZoneInfo

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "study-abroad" / "scripts"
sys.path.insert(0, str(SCRIPTS))
try:
    from _calendar_export import render
finally:
    sys.path.pop(0)


NOW = datetime(2028, 2, 28, 1, 0, 5, tzinfo=timezone(timedelta(hours=8)))
DEADLINE = dict(code="school-id", key="task-id", title="Submit",
                when=datetime(2028, 3, 1, 0, 15, tzinfo=timezone(timedelta(hours=5, minutes=30))))
ACTION = dict(DEADLINE, title="Review", when=date(2028, 2, 29))


def unfold(text):
    return text.replace("\r\n ", "").split("\r\n")


def uids(text):
    return [line for line in unfold(text) if line.startswith("UID:")]


class CalendarExport(unittest.TestCase):
    def test_utc_deadline_and_independent_all_day_action(self):
        text = render([DEADLINE, ACTION], NOW, "example")
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"))
        self.assertTrue(text.endswith("END:VCALENDAR\r\n"))
        self.assertNotRegex(text.replace("\r\n", ""), r"[\r\n]")
        self.assertEqual(text.count("DTSTAMP:20280227T170005Z\r\n"), 2)
        self.assertEqual(text.count("END:VEVENT\r\n"), 2)
        _, deadline, action = text.split("BEGIN:VEVENT\r\n")
        self.assertIn("DTSTART:20280229T184500Z\r\n", deadline)
        self.assertNotIn("DTEND", deadline)
        self.assertEqual(deadline.count("BEGIN:VALARM\r\n"), 2)
        self.assertEqual(deadline.count("END:VALARM\r\n"), 2)
        self.assertEqual(deadline.count("ACTION:DISPLAY\r\n"), 2)
        self.assertEqual(deadline.count("DESCRIPTION:Submit\r\n"), 2)
        self.assertIn("DTSTART;VALUE=DATE:20280229\r\n", action)
        self.assertIn("DTEND;VALUE=DATE:20280301\r\n", action)
        self.assertNotIn("VALARM", action)

    def test_reminder_instant_must_be_strictly_in_the_future(self):
        for seconds, hours in [(86401, [24, 2]), (86400, [2]), (7201, [2]),
                               (7200, []), (0, []), (-1, [])]:
            with self.subTest(seconds=seconds):
                now = DEADLINE["when"] - timedelta(seconds=seconds)
                lines = unfold(render([DEADLINE], now, "example"))
                triggers = [line for line in lines if line.startswith("TRIGGER:")]
                self.assertEqual(triggers, [f"TRIGGER:-PT{hour}H" for hour in hours])

    def test_dst_change_uses_elapsed_time(self):
        eastern = ZoneInfo("America/New_York")
        now = datetime(2028, 3, 11, 12, tzinfo=eastern)
        # The clock jumps forward. Only 23.5 hours remain.
        due = datetime(2028, 3, 12, 12, 30, tzinfo=eastern)
        text = render([dict(DEADLINE, when=due)], now, "example")
        self.assertIn("DTSTART:20280312T163000Z", text)
        self.assertNotIn("TRIGGER:-PT24H", text)
        self.assertIn("TRIGGER:-PT2H", text)

    def test_multibyte_folding_round_trips_title_and_alarm(self):
        title = "x" * 66 + "🎓 申请核对 📝" * 23
        text = render([dict(DEADLINE, title=title)], NOW, "example")
        self.assertIn("\r\n ", text)
        for part in text.split("\r\n"):
            self.assertLessEqual(len(part.encode("utf-8")), 75)
        lines = unfold(text)
        self.assertIn("SUMMARY:" + title, lines)
        self.assertEqual(lines.count("DESCRIPTION:" + title), 2)

    def test_title_cannot_inject_properties_or_components(self):
        title = "A\\B, C;\r\nEND:VEVENT\rBEGIN:VEVENT\nATTENDEE:bad\x00\x7f\u2028URL:bad"
        event = dict(DEADLINE, title=title, owner="private-owner", proof="private-proof",
                     source="private-source", next="private-note")
        text = render([event], NOW, "private-folder")
        lines = unfold(text)
        expected = r"A\\B\, C\;\nEND:VEVENT\nBEGIN:VEVENT\nATTENDEE:bad\nURL:bad"
        self.assertIn("SUMMARY:" + expected, lines)
        self.assertEqual(lines.count("DESCRIPTION:" + expected), 2)
        self.assertEqual(lines.count("BEGIN:VEVENT"), 1)
        self.assertEqual(lines.count("END:VEVENT"), 1)
        self.assertFalse(any(line.startswith(("ATTENDEE:", "URL:", "METHOD:")) for line in lines))
        for value in ("private-", event["code"], event["key"]):
            self.assertNotIn(value, text)

    def test_identity_survives_reschedule_but_separates_projects_tasks_and_kinds(self):
        items = [DEADLINE, ACTION, dict(DEADLINE, code="other"), dict(DEADLINE, key="other")]
        ids = uids(render(items, NOW, "alpha"))
        self.assertEqual(len(set(ids)), 4)
        self.assertTrue(set(ids).isdisjoint(uids(render(items, NOW, "beta"))))
        updated = dict(DEADLINE, title="更新", when=DEADLINE["when"] + timedelta(days=12))
        self.assertEqual(uids(render([ACTION, updated], NOW + timedelta(days=1), "alpha")),
                         [ids[1], ids[0]])
        self.assertEqual(uids(render([ACTION, ACTION], NOW, "alpha")), [ids[1]])
        with self.assertRaises(ValueError):
            render([DEADLINE, updated], NOW, "alpha")

    def test_bad_dates_do_not_silently_use_local_time_or_overflow(self):
        with self.assertRaises(ValueError):
            render([ACTION], NOW.replace(tzinfo=None), "example")
        for when in (datetime(2028, 3, 1), date.max, "2028-03-01", None):
            with self.subTest(when=when), self.assertRaises(ValueError):
                render([dict(DEADLINE, when=when)], NOW, "example")


if __name__ == "__main__":
    unittest.main()
