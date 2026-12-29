#!/usr/bin/env python3
"""Estimate application text counts and flag likely editing residue, locally."""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

MARKS = re.compile(
    r"\b(?:TODO|FIXME|TBD|XXX+|INSERT HERE)\b|待(?:核实|补充|填写|替换|确认|填入)|"
    r"\{\{[^{}\n]{1,100}\}\}|\[\[[^\]\n]{1,100}\]\]|"
    r"(?:\[|【|<)(?:待|请填|学校|校名|导师|专业|姓名|项目名|日期|机构|院校|"
    r"insert|your\b|program(?:me)?\b|lab\b|university\b|school\b|college\b|"
    r"prof(?:essor)?\b|name\b|department\b|faculty\b|date\b|city\b|X+\b)[^\]】>\n]{0,90}(?:\]|】|>)",
    re.I,
)
UNITS = {"words": "空白分词", "chars": "字符（含空白）", "compact": "字符（不含空白）",
         "utf16": "UTF-16 代码单元", "bytes": "UTF-8 bytes"}


def measure(text):
    return {"words": len(text.split()), "chars": len(text),
            "compact": sum(not c.isspace() for c in text),
            "utf16": len(text.encode("utf-16-le")) // 2, "bytes": len(text.encode("utf-8"))}


def findings(text, avoid):
    for i, line in enumerate(text.splitlines(), 1):
        if MARKS.search(line):
            yield f"第 {i} 行可能有占位符"
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    for name in avoid:
        key = " ".join(unicodedata.normalize("NFKC", name).casefold().split())
        if not key:
            continue
        left = r"(?<![a-z0-9])" if key[0] in "abcdefghijklmnopqrstuvwxyz0123456789" else ""
        right = r"(?![a-z0-9])" if key[-1] in "abcdefghijklmnopqrstuvwxyz0123456789" else ""
        if re.search(left + re.escape(key) + right, normalized):
            yield f"出现需复查的名称 {name!r}，请判断是否误用"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="拟粘贴的 UTF-8 纯文本")
    for unit, label in UNITS.items():
        parser.add_argument("--" + unit, type=int, help=label + "上限")
    parser.add_argument("--min-words", type=int, default=0, help="最低词数")
    parser.add_argument("--item-words", type=int, help="每条最多词数，一条一行")
    parser.add_argument("--max-items", type=int, help="最多条目数，一条一行")
    parser.add_argument("--avoid", action="append", default=[], help="需复查的名称，可重复传入")
    args = parser.parse_args()
    try:
        text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    issues = list(findings(text, args.avoid))
    if not text.strip():
        issues.append("正文为空")
    if args.min_words < 0 or (args.words is not None and args.min_words > args.words):
        parser.error("词数上下限无效")
    counts = measure(text)
    if args.item_words is not None or args.max_items is not None:
        if any(n is not None and n < 1 for n in (args.item_words, args.max_items)):
            parser.error("每条上限和条目上限必须为正数")
        items = [re.sub(r"^(?:[-*•–]|\d+[.)、])\s+", "", s.strip())
                 for s in text.splitlines() if s.strip()]
        numbers = [len(item.split()) for item in items]
        counts["words"] = sum(numbers)
        print("每行一条，词数不含列表标记  " + str(numbers))
        if args.max_items and len(numbers) > args.max_items:
            issues.append(f"共 {len(numbers)} 条，最多 {args.max_items} 条")
        if args.item_words:
            for pos, n in enumerate(numbers, 1):
                if n > args.item_words:
                    issues.append(f"第 {pos} 条超出 {n - args.item_words} 词")
    if counts["words"] < args.min_words:
        issues.append(f"低于最低要求 {args.min_words - counts['words']} 词")
    for unit, value in counts.items():
        cap = getattr(args, unit)
        if cap is not None and cap < 0:
            parser.error("上限须为非负整数")
        print(f"{UNITS[unit]}  {value}" + (f" / {cap}" if cap is not None else ""))
        if cap is not None and value > cap:
            issues.append(f"{UNITS[unit]}超出 {value - cap}")
    for issue in issues:
        print("注意  " + issue)
    print("换行统一为 LF，保留末尾换行。以上为本地估算，正式计数以目标系统为准。")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
