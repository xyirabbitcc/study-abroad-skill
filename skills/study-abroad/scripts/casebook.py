#!/usr/bin/env python3
"""Local, editable study-abroad task lists. Python 3.9+, standard library."""
import argparse
import csv
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path
import re
import sys
import tempfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FIELDS = ["事项", "负责人", "状态", "官方截止", "截止时区", "行动日", "依据", "核对日", "完成凭据", "下一步"]
STEPS = ["环节", "本地版", "门户草稿", "已提交版", "状态", "证据", "核对日", "下一步"]
ACTIVE = {"待核", "待办", "进行中", "等待", "受阻"}
CLOSED = {"完成", "不适用", "取消"}
TRACKS = {
    "研究型": "核对导师预同意、招生与研究计划要求",
    "岗位制": "核对岗位招募、聘用条件和学籍申请的关系",
    "授课型": "核对先修学分、课程开放和职业目标",
    "本科": "核对课程组合、校方报告、活动及补充题",
    "交换": "核对校内提名、接收校和学分转换",
    "暑研": "核对接收方、经费、项目时间和成果要求",
    "短期项目": "核对活动档期、届时资格、差旅垫付、食宿及报销条件",
    "研究资助": "核对主表、专项和导师分表的开放顺序与资助条件",
    "其他": "明确特定申请渠道与评估方式",
}
BOARD = "进度总览.md"
MARKER = "<!-- study-abroad:generated-board-v1 -->"
UTC = timezone.utc


def zone(name):
    if not isinstance(name, str) or ("/" not in name and name not in {"UTC", "GMT"}):
        raise ValueError("请核实地区时区名，例如 America/New_York，避免缩写歧义")
    try:
        return ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError):
        raise ValueError(f"无法识别时区 {name}，请核实 IANA 时区名和系统时区库") from None


def parse_day(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("请写为 YYYY-MM-DD")
    return date.fromisoformat(value)


def write_tasks(path, tasks):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, fieldnames=FIELDS)
        out.writeheader()
        for item in tasks:
            out.writerow({"事项": item, "状态": "待核"})


def setup(args):
    root = args.root
    zone(args.tz)
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise ValueError("目标非空，未覆盖。已有档案请使用 board，新档案请指定空目录")
    profile = (ASSETS / "申请档案.md").read_text(encoding="utf-8")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    (root / "项目").mkdir(mode=0o700)
    (root / "申请档案.md").write_text(profile, encoding="utf-8")
    (root / "设置.json").write_text(json.dumps({"本地时区": args.tz}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_tasks(root / "共用任务.csv", [
        "确认申请目标和资金底线", "核实成绩、语言和送分准备",
        "整理经历证据与可复用材料", "核实推荐人意向和可用时间",
    ])


def add_project(args):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.code):
        raise ValueError("代号用英文字母或数字开头，可含短横线和下划线，至多 64 位")
    if not args.name.strip() or len(args.name.splitlines()) != 1:
        raise ValueError("项目名称须为一行非空文字")
    parent = args.root / "项目"
    if any(p.name.casefold() == args.code.casefold() for p in parent.iterdir()):
        raise ValueError("代号已存在，未覆盖")
    card = (ASSETS / "项目卡.md").read_text(encoding="utf-8")
    card = card.replace("{{ID}}", args.code).replace("{{TRACK}}", args.track).replace("{{NAME}}", args.name.strip())
    folder = parent / args.code
    folder.mkdir(mode=0o700)
    (folder / "项目卡.md").write_text(card, encoding="utf-8")
    write_tasks(folder / "任务.csv", [
        "核实当季资格、轮次与申请入口", TRACKS[args.track],
        "核实提名和资助截止", "核实各材料题目、限制和协助规则",
        "核实推荐、认证及送达要求", "申请递交", "核实回执与收件",
    ])


def deadline(raw, name, local, now):
    """Return local instant, display text, passed-instant flag and warnings."""
    if not raw:
        return None, "—", False, []
    stamp = (raw + " " + name).strip()
    try:
        parse_day(raw[:10])
        if len(raw) == 10:
            if name:
                zone(name)
            return None, stamp, False, ["只有日期，核实具体时间" + ("" if name else "和时区")]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", raw):
            raise ValueError("使用 YYYY-MM-DD 或 YYYY-MM-DD HH:MM")
        wall = datetime.fromisoformat(raw)
        if not name:
            return None, stamp, False, ["官方截止缺时区"]
        source = zone(name)
        # Never silently pick one side of a daylight-saving gap or overlap.
        options = {wall.replace(tzinfo=source, fold=i).astimezone(UTC) for i in (0, 1)}
        valid = [x for x in options if x.astimezone(source).replace(tzinfo=None) == wall]
        if len(valid) != 1:
            return None, stamp, False, ["夏令时切换导致该时刻不存在或重复，请核实原文"]
        instant = valid[0]
        here = instant.astimezone(local)
        return here, f"{stamp} → {here:%Y-%m-%d %H:%M %z}", instant <= now.astimezone(UTC), []
    except (ValueError, OverflowError) as exc:
        return None, stamp, False, [f"官方截止待核（{exc}）"]


def cell(value):
    return " ".join(str(value).split()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", r"\|")


def start_steps(root, code):
    folder = root / "项目" / code
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", code)
            or folder.is_symlink() or not (folder / "项目卡.md").is_file()):
        raise ValueError("请先确认已有项目和代号")
    with (folder / "环节.csv").open("x", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerow(STEPS)


def read_steps(folder):
    """Only report what each individual form says. Separate draft and live versions."""
    path = folder / "环节.csv"
    if not path.exists():
        return
    with path.open(encoding="utf-8-sig", newline="") as f:
        source = csv.DictReader(f)
        if sorted(source.fieldnames or []) != sorted(STEPS):
            raise ValueError(f"{path} 环节表头需修复")
        for row in source:
            if None in row or None in row.values():
                raise ValueError(f"{path} 第 {source.line_num} 行列数不符")
            step, local, draft, live, state, proof, checked, todo = (row[k].strip() for k in STEPS)
            if not any([step, local, draft, live, state, proof, checked, todo]):
                continue
            warnings = []
            if checked:
                try:
                    parse_day(checked)
                except ValueError:
                    warnings.append("核对日格式错误")
                    checked = ""
            if state in {"已提交", "已收齐", "已撤回"} or live:
                if not checked or proof.casefold() in {"", "无", "—", "-", "待核", "待确认", "tbd"}:
                    warnings.append("补实际回执或核对日")
                    state = "待核"
            if live and draft and draft != live:
                warnings.append("门户有不同草稿，核是否需重提")
            if local and local not in (draft, live):
                warnings.append("本地稿未与门户对应")
            if not live and state in {"未开放", "未开始", "已解锁", "草稿", "草稿已保存"}:
                warnings.append("此环节无提交记录")
            if state == "已撤回" and live:
                warnings.append("已提交版仅作历史留档")
            summary = [folder.name, step or "环节待核", local, draft, live,
                       state or "待核", checked, todo, " · ".join(warnings)]
            yield "| " + " | ".join(cell(x) or "—" for x in summary) + " |"


def read_tasks(path, code, local, now):
    today = now.date()
    with path.open(encoding="utf-8-sig", newline="") as f:
        source = csv.DictReader(f)
        if not source.fieldnames or sorted(source.fieldnames) != sorted(FIELDS):
            raise ValueError(f"{path} 表头与模板不一致，请修复后再生成总览")
        for row in source:
            if None in row or None in row.values():
                raise ValueError(f"{path} 第 {source.line_num} 行列数不符，请检查逗号与引号")
            r = {k: v.strip() for k, v in row.items()}
            if not any(r.values()):
                continue
            label = r["事项"] or f"第 {source.line_num} 行缺事项"
            warnings = []
            state = r["状态"]
            if state in CLOSED:
                if r["完成凭据"].casefold() not in {"", "-", "—", "无", "暂无", "待核", "待补", "待确认", "n/a", "tbd"}:
                    yield None
                    continue
                warnings.append("缺完成凭据或关闭理由，保留在待核清单")
                state = "待核"
            elif state not in ACTIVE:
                warnings.append("状态待核")
            here, display, passed, issues = deadline(r["官方截止"], r["截止时区"], local, now)
            due = here.date() if here else None
            warnings.extend(issues)
            if r["官方截止"] and (not r["依据"] or not r["核对日"]):
                warnings.append("补截止依据及核对日")
            for key in ["核对日", "行动日"]:
                if r[key]:
                    try:
                        parse_day(r[key])
                    except ValueError:
                        warnings.append(f"{key}格式错误")
                        r[key] = ""
            act = parse_day(r["行动日"]) if r["行动日"] else None
            if passed:
                warnings.append("所列截止已过，先查实际状态")
            elif due == today:
                warnings.append("本地今天截止")
            if act and due and act > due:
                warnings.append("行动日晚于截止")
            if act and act < today:
                warnings.append("行动日已过")
            if not act and not due:
                warnings.append("待排行动日")
            if state == "受阻":
                warnings.append("受阻")
            first = min((x for x in [act, due] if x), default=date.max)
            key = (first, not passed, here.timestamp() if here else float("inf"), code, source.line_num)
            columns = [code, label, state or "待核", r["负责人"] or "待定", r["行动日"] or "—",
                       display, r["下一步"] or "—", " · ".join(warnings) or "—"]
            upcoming = here if not passed else None
            yield key, "| " + " | ".join(cell(v) for v in columns) + " |", warnings, label, upcoming


def make_board(root, local, now):
    target = root / BOARD
    if target.is_symlink() or (target.exists() and not target.read_text(encoding="utf-8").startswith(MARKER)):
        raise ValueError("总览文件名被占用，未覆盖自有文件")
    rows, issues, links, dates = [], [], [], []
    steps = []
    closed = 0
    tables = [("共用", root / "共用任务.csv")]
    for p in sorted((root / "项目").iterdir()):
        if not p.is_dir() or p.name.startswith("."):
            continue
        if p.is_symlink() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", p.name):
            raise ValueError(f"请检查项目目录 {p.name}")
        title = (p / "项目卡.md").read_text(encoding="utf-8").partition("\n")[0].lstrip("# ")
        links.append(f"- [{cell(title)}](项目/{p.name}/项目卡.md) · [任务](项目/{p.name}/任务.csv)")
        tables.append((p.name, p / "任务.csv"))
        steps.extend(read_steps(p))
    for code, path in tables:
        for item in read_tasks(path, code, local, now):
            if item is None:
                closed += 1
                continue
            key, line, warnings, label, upcoming = item
            rows.append((key, line))
            if upcoming:
                dates.append((upcoming.astimezone(UTC),
                              f"- **{upcoming:%Y-%m-%d %H:%M %z}**　{cell(code)} · {cell(label)}"))
            important = [x for x in warnings if x != "待排行动日"]
            if important:
                issues.append(f"- **{cell(code)}** {cell(label)} — {cell(' · '.join(important))}")
    header = [
        MARKER, "# 申请进度总览", "",
        f"生成于 {now:%Y-%m-%d %H:%M %z}（{local.key}）。{len(rows)} 项待跟进，{closed} 项已关闭。",
        "此页由本地任务表生成。更新原表后重新生成。未核实的日期、时区或凭据请对照项目卡确认。", "",
        "[申请档案](申请档案.md) · [共用任务](共用任务.csv)", "", *links, "",
    ]
    if dates:
        header += ["## 最近的截止时间", "", "仅列时间和时区明确的未结事项，以下均为本地时间。", "",
                   *[line for _, line in sorted(dates)[:5]], ""]
    if issues:
        header += ["## 先核对", "", *issues, ""]
    if steps:
        header += ["## 各入口最后核实的状态", "", "按环节独立记录。核对日、回执和是否需要重新提交以相应入口为准。", "",
                   "| 项目 | 环节 | 本地版 | 门户草稿 | 已提交版 | 状态 | 核对日 | 下一步 | 提示 |",
                   "|---|---|---|---|---|---|---|---|---|", *steps, ""]
    header += ["## 行动顺序", "", "按行动日和可换算的截止日中较早者排列。箭头后为本地时间。仅给日期或时区不明时不推定截止时刻。", "",
               "| 项目 | 事项 | 状态 | 负责人 | 行动日 | 官方截止 → 本地 | 下一步 | 提示 |",
               "|---|---|---|---|---|---|---|---|"]
    result = "\n".join(header + [x[1] for x in sorted(rows)]) + "\n"
    with tempfile.NamedTemporaryFile("w", dir=root, encoding="utf-8", delete=False) as out:
        out.write(result)
    os.replace(out.name, target)
    print(f"{target}  待跟进 {len(rows)} 项，重点提示 {len(issues)} 项，已关闭 {closed} 项")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    init = subs.add_parser("init", help="在空目录建立申请档案")
    init.add_argument("root", type=Path)
    init.add_argument("--tz", required=True, help="申请人本地 IANA 时区名")
    add = subs.add_parser("add", help="为项目新建独立档案和任务表")
    add.add_argument("root", type=Path)
    add.add_argument("code", help="项目代号")
    add.add_argument("--name", required=True, help="学校、项目和入学季")
    add.add_argument("--track", choices=TRACKS, required=True)
    steps = subs.add_parser("steps", help="为已有项目创建独立的主表与分表记录，不覆盖原表")
    steps.add_argument("root", type=Path)
    steps.add_argument("code", help="已有项目代号")
    board = subs.add_parser("board", help="仅从本地记录重建进度总览")
    board.add_argument("root", type=Path)
    args = parser.parse_args()
    if args.cmd == "init":
        setup(args)
    cfg = json.loads((args.root / "设置.json").read_text(encoding="utf-8"))
    local = zone(cfg["本地时区"])
    if args.cmd == "add":
        add_project(args)
    if args.cmd == "steps":
        start_steps(args.root, args.code)
    make_board(args.root, local, datetime.now(local))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as exc:
        print(f"未完成，请检查档案或参数。{exc}", file=sys.stderr)
        sys.exit(2)
