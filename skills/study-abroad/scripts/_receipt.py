"""Record one evidenced milestone locally. No web actions or email."""
import csv
from datetime import timedelta
import io
import os
import re
import secrets
import unicodedata

import casebook as book
from _language import directory, local_open, tr
from _planning import MILESTONES


def need(condition, zh, en):
    if not condition:
        raise ValueError(tr(zh, en))


def clean(value):
    need(isinstance(value, str) and value.isprintable() and len(value) <= 220
         and value.strip().casefold() not in book.EMPTY_EVIDENCE
         and not unicodedata.normalize("NFKC", value.strip()).startswith(("=", "+", "-", "@"))
         and not re.search(r"https?://|@|password|token=|密码|验证码", value, re.I),
         "请使用脱敏、非空、单行的回执说明或版本号", "Use a short redacted receipt description or version ID")
    return value.strip()


def table(path, fields, title):
    with local_open(path, "rb") as f:
        original = f.read(4_000_001)
    need(len(original) <= 4_000_000, "表格过大", "Table too large for automatic updates")
    rows = list(csv.reader(io.StringIO(original.decode("utf-8-sig"), newline=""), strict=True))
    need(rows and sorted(rows[0]) == sorted(fields) and all(not r or len(r) == len(fields) for r in rows[1:]),
         "请核对表头和行宽", "Check table headers and widths")
    columns = [rows[0].index(k) for k in fields]
    matches = [r for r in rows[1:] if r and r[columns[0]].strip() == title]
    need(len(matches) == 1, "自动更新需要唯一匹配的环节和任务", "Need exactly one matching step and task")
    return original, rows, columns, matches[0]


def serialize(rows, original):
    text = io.StringIO(newline="")
    writer = csv.writer(text, lineterminator="\r\n" if b"\r\n" in original else "\n")
    writer.writerows(rows)
    return ("\ufeff" if original.startswith(b"\xef\xbb\xbf") else "") + text.getvalue()


def save_pair(folder, changes):
    """Pre-write both tables, retain exact originals and detect concurrent edits."""
    history = folder / "receipts"
    with directory(history, create=True):
        pass
    batch = history / secrets.token_hex(10)
    book.create_folder(batch)
    with directory(folder) as fd:
        for path, original, content in changes:
            with local_open(batch / path.name, "x", encoding="utf-8", newline="") as previous:
                previous.write(original.decode("utf-8"))
            with local_open(folder / ("." + batch.name + "-" + path.name), "x",
                            encoding="utf-8", newline="") as temp:
                temp.write(content)
        for path, original, _ in changes:
            with local_open(path, "rb") as stream:
                need(stream.read(len(original) + 1) == original, "档案已变，请重新读取", "Record changed. Read it again")
        for path, _, _ in changes:
            temp = folder / ("." + batch.name + "-" + path.name)
            if fd is None:
                os.replace(temp, path)
            else:
                os.replace(temp.name, path.name, src_dir_fd=fd, dst_dir_fd=fd)
    return batch


def record(root, programs, data, now):
    """Close an exact submission or receipt task only with the corresponding evidence."""
    code, key, event = (data.get(k) for k in ("program", "milestone", "event"))
    fields = {"program", "milestone", "event", "checked", "evidence"}
    sending = key in ("application", "funding")
    letters = key == "reference"
    need(isinstance(code, str) and code in programs and (sending or letters or key == "nomination"),
         "项目或环节不存在", "Unknown program or milestone")
    need(event in (("submitted", "received") if sending else ("sent", "received")),
         "请核对该环节允许的事件", "Check the allowed events for this milestone")
    expected = fields | ({"version"} if sending else {"required", "received"} if letters else set())
    need(data.keys() == expected, "请核对回执的必需字段", "Check the fields for the receipt")
    checked = clean(data["checked"])
    need(book.parse_day(checked) <= now.date(), "不能记录未来的核对日", "Check date cannot be in the future")
    evidence = clean(data["evidence"])
    version = clean(data["version"]) if sending else ""
    complete = sending or event == "received"
    if letters:
        count, total = data["received"], data["required"]
        need(type(count) is int and type(total) is int and 0 <= count <= total <= 100 and total > 0
             and ((event == "received" and count > 0) or (event == "sent" and count < total)),
             "填写已收件数和要求总数，发信未收件不能算收齐", "Check received and required counts. Dispatch is not receipt")
        complete = count == total
        evidence = f"[{count}/{total}] " + evidence
    title = MILESTONES[key]
    folder = root / book.PROGRAMS / code
    task, step = folder / book.TASKS, folder / book.STEP_FILE
    t0, tasks, tc, t = table(task, book.FIELDS, title)
    s0, steps, sc, s = table(step, book.STEPS, title)
    waiting, done = tr("等待", "Waiting"), tr("完成", "Done")
    stage = (tr("已提交", "Submitted") if event == "submitted" else
             tr("已收齐", "Received") if complete else waiting)
    if s[sc[6]]:
        need(book.parse_day(s[sc[6]]) <= book.parse_day(checked),
             "已有更新的核对记录", "A newer check is on file")
    if letters and s[sc[5]]:
        old = re.match(r"^\[(\d+)/(\d+)\] ", s[sc[5]])
        if old:
            need(int(old[1]) <= count and int(old[2]) == total,
                 "推荐信总数变更或收件数回退，请核对原件", "Check changed reference totals or a decrease in receipts")
    old_task = book.canonical_status(t[tc[2]].strip(), book.ACTIVE | book.CLOSED)
    old_step = book.canonical_status(s[sc[4]].strip(), book.OPEN_STEPS | book.FINAL_STEPS)
    same = (s[sc[5]] == evidence and s[sc[6]] == checked and old_step == stage
            and t[tc[2]] == (done if complete else waiting) and (not complete or t[tc[8]] == evidence))
    need((s[sc[3]] == version if old_step in book.FINAL_STEPS else not s[sc[3]] or s[sc[3]] == version),
         "已提交版本不同，先核准真实回执", "Submitted version differs. Reconcile receipts first")
    if same:
        return None
    upgrade = (sending and old_step == tr("已提交", "Submitted") and event == "received"
               and s[sc[3]] == version and old_task == done and t[tc[8]] == s[sc[5]])
    need(upgrade or (old_task in book.ACTIVE and not t[tc[8]] and old_step not in book.FINAL_STEPS),
         "请先核对已有终态或完成凭据", "Reconcile existing final status or completion evidence first")
    if complete:
        t[tc[2]], t[tc[8]] = done, evidence
        follow = (tr("单独核对收件状态", "Check receipt separately") if event == "submitted"
                  else tr("留存收件记录", "Retain receipt"))
    else:
        cutoff, _, passed, _ = book.deadline(t[tc[3]], t[tc[4]], now.tzinfo, now)
        recheck = min(cutoff.date(), now.date() + timedelta(days=2)) if cutoff and not passed else now.date()
        t[tc[2]], t[tc[5]] = waiting, recheck.isoformat()
        follow = (tr("核对门户收件，避免重复邀请", "Check portal receipt before another invitation") if letters else
                  tr("核对接收方是否确认提名", "Verify the host has acknowledged the nomination"))
    t[tc[9]] = follow
    s[sc[3]], s[sc[4]], s[sc[5]], s[sc[6]], s[sc[7]] = version, stage, evidence, checked, follow
    return save_pair(folder, [(step, s0, serialize(steps, s0)), (task, t0, serialize(tasks, t0))])
