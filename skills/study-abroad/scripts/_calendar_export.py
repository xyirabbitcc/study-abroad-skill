"""Render a local iCalendar snapshot from preselected application events."""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import re


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Calendar timestamps require an explicit time zone.")
    return value.astimezone(timezone.utc).replace(microsecond=0)


def _day(value: date) -> str:
    return value.isoformat().replace("-", "")


def _stamp(instant: datetime) -> str:
    return f"{_day(instant.date())}T{instant:%H%M%S}Z"


def _text(value: str) -> str:
    """Escape one TEXT value before folding, including user-entered line breaks."""
    value = re.sub(r"\r\n?|\x85|\u2028|\u2029", "\n", value)
    value = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", value)
    return (value.replace("\\", "\\\\").replace("\n", "\\n")
            .replace(";", "\\;").replace(",", "\\,"))


def _fold(line: str) -> str:
    """Limit each physical line to 75 UTF-8 bytes, counting continuation spaces."""
    pieces = []
    start = size = 0
    for index, char in enumerate(line):
        width = len(char.encode("utf-8"))
        if size + width > 75:
            pieces.append(line[start:index])
            start, size = index, 1
        size += width
    pieces.append(line[start:])
    return "\r\n ".join(pieces)


def render(events: list[dict], now: datetime, namespace: str) -> str:
    """Serialize code/key/title/when only. Keep the namespace and task IDs opaque."""
    now = _utc(now)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//Study Abroad Skill//Application Calendar//EN"]
    seen = {}
    for event in events:
        when = event["when"]
        timed = isinstance(when, datetime)
        if timed:
            when = _utc(when)
        elif not isinstance(when, date) or when == date.max:
            raise ValueError("An action date must have a valid next calendar day.")

        # Rescheduling or translating an event must not change its identity.
        identity = [namespace, event["code"], event["key"], "deadline" if timed else "action"]
        uid = sha256(json.dumps(identity, separators=(",", ":")).encode("utf-8")).hexdigest()
        title = _text(event["title"])
        if uid in seen:
            if seen[uid] != (when, title):
                raise ValueError("Conflicting calendar events share one task ID.")
            continue
        seen[uid] = (when, title)
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{_stamp(now)}",
                      f"SUMMARY:{title}", "CLASS:PRIVATE", "TRANSP:TRANSPARENT"])
        if timed:
            # An official deadline is an instant. Compare elapsed hours in UTC
            # even if the local day includes a daylight saving transition.
            lines.append(f"DTSTART:{_stamp(when)}")
            for hours in (24, 2):
                if when - now > timedelta(hours=hours):
                    lines.extend(["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-PT{hours}H",
                                  f"DESCRIPTION:{title}", "END:VALARM"])
        else:
            lines.extend([f"DTSTART;VALUE=DATE:{_day(when)}",
                          f"DTEND;VALUE=DATE:{_day(when + timedelta(days=1))}"])
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "".join(_fold(line) + "\r\n" for line in lines)
