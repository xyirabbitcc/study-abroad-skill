#!/usr/bin/env python3
"""Build or resume one private application workspace. Local files only."""
import argparse
from datetime import date, datetime, timedelta, timezone
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sys
from types import SimpleNamespace

from _language import Parser, configure, directory, local_open, regular_file, tr


if __name__ == "__main__":
    # Localized casebook column names bind at import. Detect existing records first.
    probe = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    for flag in ("--lang", "--plan", "--tz", "--record"):
        probe.add_argument(flag)
    probe.add_argument("root", type=Path, nargs="?")
    known, _ = probe.parse_known_args()
    configure(workspace=known.root)


import casebook as book
from _batch import check_files, validate_specs
from _calendar_export import render
from _planning import MILESTONES, plan_tasks


TRACKS = dict(zip(("research", "position", "taught", "undergraduate", "exchange",
                   "summer", "short", "fellowship", "other"), book.TRACKS))
REPORT, CALENDAR, STATE = "brief.md", "deadlines.ics", "flow-state.json"
MARK = "<!-- study-abroad:flow-v1 -->"
ICAL_MARK = "X-STUDY-ABROAD-FLOW:1"
FORMAT = "study-abroad-flow-v1"
CODE = re.compile("[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def require(condition, zh, en):
    if not condition:
        raise ValueError(tr(zh, en))


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), "JSON 中有重复键", "Duplicate key in JSON")
    return obj


def load(path, limit=1_000_000):
    with local_open(path, "rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, "请拆分过大的 JSON 文件", "Split oversized JSON input")
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(obj, dict), "需要 JSON 对象", "Expected a JSON object")
    return obj


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def signature(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def protected(root):
    """Check generated-file ownership before creating or updating any project."""
    state = {}
    if regular_file(root / STATE):
        state = load(root / STATE, 8_000_000)
        require(state.get("format") == FORMAT and isinstance(state.get("previous"), dict)
                and isinstance(state.get("namespace"), str),
                "进度快照不兼容，已保留", "Incompatible snapshot preserved")
    for filename, marker in ((REPORT, MARK), (CALENDAR, ICAL_MARK), (book.BOARD, book.MARKER)):
        path = root / filename
        if regular_file(path):
            with local_open(path, encoding="utf-8") as stream:
                first = stream.read(512)
            own = (first.startswith("BEGIN:VCALENDAR\n" + marker + "\n")
                   if filename == CALENDAR else first.startswith(marker + "\n"))
            require(own, f"保留已有文件 {filename}", f"Preserving unrelated file {filename}")
    return state


def refresh(path, content):
    # Only refresh generated reports here. Receipt updates use separate checks and backups.
    temp = path.with_name(".flow-" + secrets.token_hex(12))
    with directory(path.parent) as fd:
        with local_open(temp, "x", encoding="utf-8", newline="") as stream:
            stream.write(content)
        if fd is None:
            os.replace(temp, path)
        else:
            os.replace(temp.name, path.name, src_dir_fd=fd, dst_dir_fd=fd)


def demo(now):
    data = load(book.ASSETS / "flow-plan.json")
    offsets = {"application": 28, "reference": 6, "funding": 2}
    for i, program in enumerate(data["programs"]):
        for key, row in program["deadlines"].items():
            future = now + timedelta(days=offsets[key] - 10 * i)
            row["checked"] = now.date().isoformat()
            row["at"] = (future.astimezone(book.zone(row["zone"])).strftime("%Y-%m-%d %H:%M")
                         if row.get("zone") else future.date().isoformat())
    return data


def demo_files(root, data):
    book.create_folder(root / "files")
    book.write_new(root / "demo-plan.json", dump(data))
    book.write_new(root / "files/research.txt",
                   "I plan to study adult learning at Old College. I will compare attendance by invitation group.\n")
    book.write_new(root / "files/cv.txt",
                   "Research\nAudited 120 bookings and compared attendance by referral route.\n")


def checks_for(folder):
    path = folder / "checks.json"
    if not regular_file(path):
        return {}
    cfg = load(path)
    require(set(cfg) <= {"materials", "avoid", "import_id"}, "检查配置有未知字段", "Unknown checks.json key")
    validate_specs(cfg.get("materials", []), cfg.get("avoid", []))
    return cfg


def prepare(data, existing, local, now):
    """Validate the complete batch before starting a workspace or appending projects."""
    require(set(data) == {"programs"} and isinstance(data["programs"], list)
            and 1 <= len(data["programs"]) <= 100,
            "计划须含 1 至 100 个项目", "Expected 1 to 100 programs in the plan")
    seen, additions = set(), []
    codes = {code.casefold(): code for code in existing}
    for p in data["programs"]:
        require(isinstance(p, dict) and {"id", "name", "track"} <= set(p)
                and set(p) <= {"id", "name", "track", "deadlines", "materials", "avoid"},
                "请核对项目字段", "Check program keys")
        code, name, track = p["id"], p["name"], p["track"]
        require(isinstance(code, str) and CODE.fullmatch(code) and code.casefold() not in seen
                and code.casefold() != "shared", "项目代号无效或重复", "Invalid or duplicate program ID")
        seen.add(code.casefold())
        require(isinstance(name, str) and 0 < len(name.strip()) <= 240
                and len(name.splitlines()) == 1 and not any(ord(c) < 32 for c in name)
                and isinstance(track, str) and track in TRACKS, "核对名称与类别", "Check name and track")
        cfg = {"import_id": signature(p), "materials": p.get("materials", []), "avoid": p.get("avoid", [])}
        validate_specs(cfg["materials"], cfg["avoid"])
        if code.casefold() in codes:
            require(existing.get(code, {}).get("import_id") == cfg["import_id"],
                    f"{code} 已建档，直接更新档案内表格与 checks.json 后不带计划重跑",
                    f"{code} already exists. Update its tables and checks.json, then rerun without a plan")
            continue
        rows = plan_tasks(p, local, now)
        steps = [[MILESTONES[k], "", "", "", book.UNVERIFIED, "", "",
                  tr("核对该环节的独立状态", "Check this step separately")]
                 for k in ("application", "funding", "reference", "nomination")
                 if k == "application" or k in p.get("deadlines", {})]
        additions.append((code, name, TRACKS[track], rows, steps, cfg))
    return additions


def start(args):
    root = args.root
    try:
        occupied = {p.name for p in book.entries(root)}
    except FileNotFoundError:
        occupied = set()
    new = book.SETTINGS not in occupied
    if args.demo:
        require(not occupied, "演示需要空目录", "The demo needs an empty directory")
        args.tz = args.tz or "UTC"
    records, state = {}, {}
    if new:
        require(occupied <= {"files"} and args.tz and (args.demo or args.plan),
                "新档案需空目录或只含 files，并提供 --tz、--plan 或使用 --demo",
                "For new records use an empty folder or only files/, with --tz and --plan, or use --demo")
        local = book.zone(args.tz)
    else:
        book.preflight(root)
        local = book.zone(load(root / book.SETTINGS)[book.LOCAL_ZONE])
        require(not args.tz or args.tz == local.key, "沿用原档案时区", "Use the original workspace time zone")
        state = protected(root)
        for folder in book.program_dirs(root):
            records[folder.name] = checks_for(folder)
    now = datetime.now(local)
    if not new:
        # A broken existing table must not leave a newly imported half-batch.
        for folder in book.program_dirs(root):
            book.read_text(folder / book.CARD)
            list(book.read_steps(folder))
            list(book.read_tasks(folder / book.TASKS, folder.name, local, now))
        list(book.read_tasks(root / book.SHARED_TASKS, "shared", local, now))
    data = demo(now) if args.demo else load(args.plan) if args.plan else None
    additions = prepare(data, records, local, now) if data is not None else []
    if new:
        book.setup(args, allow_files=True)
        if args.demo:
            demo_files(root, data)
    for code, name, track, rows, steps, cfg in additions:
        book.add_project(SimpleNamespace(root=root, code=code, name=name, track=track), planned=rows)
        book.start_steps(root, code, rows=steps)
        book.write_new(root / book.PROGRAMS / code / "checks.json", dump(cfg))
        records[code] = cfg
    if args.record:
        from _receipt import record
        backup = record(root, records, load(args.record), now)
        if backup:
            print(tr(f"已登记。原表备份 {backup}", f"Recorded. Original tables saved in {backup}"))
        else:
            print(tr("同一回执已登记，保留原表", "Receipt already recorded. Tables unchanged."))
    return local, now, records, state


def generate(root, local, now, records, state):
    rows = []
    book.make_board(root, local, now, collect=rows)
    today = now.date()
    events, actions, verify, reports, upcoming = [], [], [], [], []
    current = {}
    for code, label, status, fields, here, passed, act, warnings, index in rows:
        key = label + "#" + str(index)
        item = f"{code} · {label}" + (f" ({index})" if index > 1 else "")
        current["T " + item] = signature(fields)
        source = fields[book.SOURCE].casefold()
        dated = bool(fields[book.CHECKED] and book.parse_day(fields[book.CHECKED]) <= today)
        verified = here and dated and source not in book.EMPTY_EVIDENCE
        if verified and not passed:
            events.append(dict(code=code, key=key, when=here, title=tr("截止 · ", "Due · ") + item))
            upcoming.append((here.astimezone(timezone.utc), item))
        issues = [w for w in warnings if w != book.UNSCHEDULED]
        if fields[book.DUE] and not verified:
            issues.append(tr("截止待核，未导出为定时事件", "Verify deadline. No timed event exported."))
        if issues:
            verify.append(item + " — " + " · ".join(issues))
        # A date-only source can trigger a check today, never a guessed timed deadline.
        if act and today <= act < date.max and not passed and (not here or act <= here.date()):
            events.append(dict(code=code, key=key, when=act, title=tr("行动 · ", "Action · ") + item))
        urgent = here and not passed and here.timestamp() - now.timestamp() <= 48 * 3600
        when = min(act or date.max, here.date() if here else date.max)
        if urgent or passed or when <= today or issues:
            priority = 0 if urgent else 1 if passed else 2 if issues else 3
            hint = fields[book.NEXT] or tr("核对下一步", "Check the next step")
            if passed:
                hint = tr("已过所列时间，先查回执和补救规则", "Time passed. Check receipts and remedies first")
            elif fields[book.DUE] and not verified:
                hint = tr("先核实当季来源、核对日和时区", "Verify source, check date and time zone")
            timing = (f" · {here:%Y-%m-%d %H:%M %z}" if here else "")
            actions.append((priority, here.timestamp() if here else float("inf"), when,
                            item + timing + " — " + hint))

    progress = []
    counts = {"ok": 0, "flag": 0, "missing": 0, "error": 0, "skip": 0}
    for code, cfg in sorted(records.items()):
        # Track steps independently, including receipt confirmation after submission.
        steps = root / book.PROGRAMS / code / book.STEP_FILE
        if regular_file(steps):
            with local_open(steps, encoding="utf-8-sig", newline="") as stream:
                for i, row in enumerate(csv.DictReader(stream), 1):
                    if not any(row.values()):
                        continue
                    label = row[book.STEPS[0]]
                    status = row[book.STEPS[4]].strip()
                    tally = re.match(r"^\[(\d+)/(\d+)\] ", row[book.STEPS[5]]) if label == MILESTONES["reference"] else None
                    if status and status != book.UNVERIFIED:
                        if row[book.STEPS[5]].strip().casefold() in book.EMPTY_EVIDENCE or not row[book.STEPS[6]].strip():
                            status = tr("核对凭据及日期", "Check evidence and date")
                        count = f" {tally[1]}/{tally[2]}" if tally else ""
                        progress.append(f"{code} · {label} — {status}{count}")
                    prefix = tr("表单", "Form")
                    current[f"S {code} · {prefix} {i} · {label}"] = signature(row)
        fingerprints = {}
        for report in check_files(root, cfg.get("materials", []), cfg.get("avoid", []), fingerprints=fingerprints):
            item = f"{code} · {report['role']}"
            current["F " + item] = signature((report, fingerprints.get(report["role"])))
            counts[report["status"]] += 1
            reports.append((item, report))
    if state:
        prev = state["previous"]
        changes = []
        for key in sorted(current.keys() | prev.keys()):
            if current.get(key) == prev.get(key):
                continue
            if key not in current:
                status = tr("已关闭或移出，请核对记录", "Closed or removed. Check the record")
            elif key not in prev:
                status = tr("新增", "New")
            else:
                status = tr("记录、正文或检查结果变化", "Record, text or check result changed")
            changes.append(key[2:] + " — " + status)
    else:
        changes = [tr("第一次运行，已记录基线。", "First run. Baseline recorded.")]
    namespace = state.get("namespace") or secrets.token_hex(16)
    ics = render(events, now, namespace).replace(
        "BEGIN:VCALENDAR\r\n", "BEGIN:VCALENDAR\r\n" + ICAL_MARK + "\r\n", 1)
    status_names = {
        "ok": tr("未触发规则", "No rule triggered"), "missing": tr("缺件", "Missing"),
        "skip": tr("未读", "Skipped"), "flag": tr("待查", "Review"), "error": tr("读取失败", "Read error"),
    }
    findings = counts["flag"] + counts["missing"] + counts["error"]
    overview = tr(f"{len(records)} 个项目 · 待办 {len(rows)} · 材料需处理 {findings} · 未读 {counts['skip']}",
                  f"{len(records)} programs · {len(rows)} open · {findings} material issues · {counts['skip']} skipped")
    lines = [MARK, tr("# 今日申请简报", "# Application brief"), "",
             f"{now:%Y-%m-%d %H:%M %z} ({local.key}) · {overview}", "",
             tr("行动日是内部建议。需导入日历才可能收到提醒，未联网或发送消息。",
                "Action dates are suggestions. Reminders require calendar import. No network or messages."), ""]

    def section(heading, entries, empty):
        lines.extend(["## " + heading, ""])
        lines.extend(["- " + book.cell(v) for v in entries] or [empty])
        lines.append("")

    ordered = [a[-1] for a in sorted(actions)]
    section(tr("先做这几件", "Start here"), ordered[:3],
            tr("没有已排到今天的行动。检查材料和未排期事项。", "Check materials and unscheduled tasks."))
    section(tr("最近截止，按本地时间", "Upcoming deadlines in local time"),
            [f"{stamp.astimezone(local):%Y-%m-%d %H:%M %z} · {item}"
             for stamp, item in sorted(upcoming)[:8]],
            tr("暂无来源和时间齐备的未来截止。", "No sourced, timed future deadline."))
    section(tr("文书与缺件", "Materials and missing items"),
            [item + " — " + status_names[row["status"]] + " · " + " · ".join(row["notes"])
             for item, row in sorted(reports, key=lambda r: r[1]["status"] in ("ok", "skip"))],
            tr("未配置文书检查。", "No material checks configured."))
    if progress:
        section(tr("表单记录", "Form records"), progress, "")
    section(tr("需要核实", "Verify"), verify, tr("无额外提醒。", "No additional flags."))
    section(tr("与上次相比", "Since last run"), changes, tr("待办、表单和文书检查结果未变。", "No changes to open tasks, steps or material checks."))
    lines.append(tr(f"[查看全部任务和表单版本]({book.BOARD}) · [日历文件]({CALENDAR})",
                    f"[All tasks and form versions]({book.BOARD}) · [Calendar file]({CALENDAR})"))
    snapshot = dump(dict(format=FORMAT, namespace=namespace, previous=current, counts=counts,
                         open_tasks=len(rows), actions=len(actions), events=len(events)))
    require(len(snapshot.encode()) <= 8_000_000, "快照过大，请分档", "Snapshot too large. Split workspaces")
    refresh(root / REPORT, "\n".join(lines) + "\n")
    refresh(root / CALENDAR, ics)
    refresh(root / STATE, snapshot)
    print(overview)
    print(root / REPORT)
    print(tr(f"{root / CALENDAR}  {len(events)} 个事件，未导入日历",
             f"{root / CALENDAR}  {len(events)} events. Calendar not imported."))


def main():
    parser = Parser(description=tr("批量倒排、检查材料并生成简报和日历", "Plan, check materials and export a brief and calendar"))
    parser.add_argument("root", type=Path, help=tr("私人档案目录", "Private workspace directory"))
    parser.add_argument("--tz", help=tr("新档案的 IANA 时区", "IANA time zone for new records"))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--plan", type=Path, help=tr("新项目 JSON 清单", "JSON plan for new programs"))
    modes.add_argument("--record", type=Path, help=tr("登记一份已核实的回执 JSON", "Record one verified receipt from JSON"))
    modes.add_argument("--demo", action="store_true", help=tr("在空目录试跑虚构案例", "Try a fictional example in an empty directory"))
    args = parser.parse_args()
    generate(args.root, *start(args))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError, KeyError, csv.Error, OverflowError, RecursionError) as exc:
        print(tr(f"未完成，请检查输入。{exc}", f"Check the input. {exc}"), file=sys.stderr)
        sys.exit(2)
