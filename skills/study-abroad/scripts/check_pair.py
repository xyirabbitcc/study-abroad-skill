#!/usr/bin/env python3
"""Local checks for applicant-selected facts and bracketed bibliography entries."""
import argparse
from pathlib import Path
import re
import sys
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from review_materials import clean, read

BREAK = re.compile(r"(?<=[。！？!?])|(?<=\.)\s+(?=[A-Z\u4e00-\u9fff])")
CITES = re.compile(r"\[(\d{1,3}(?:\s*[,，–-]\s*\d{1,3})*)\]")
ENTRY = re.compile(r"^\s*\[(\d{1,3})\]\s*")
HEADER = re.compile(r"^(?:\d+\.?\s*)?(?:references|bibliography|参考文献)\s*[:：]?$", re.I)


def citations(lines):
    issues, keys, used = [], [], set()
    in_list = False
    for index, line in enumerate(lines, 1):
        if HEADER.fullmatch(line.lstrip("# ")):
            in_list = True
            continue
        entry = ENTRY.match(line)
        if in_list:
            if entry:
                keys.append(int(entry[1]))
            continue
        for raw in CITES.findall(line):
            for group in re.split("[,，]", raw):
                span = list(map(int, re.split("[-–]", group)))
                if span[-1] < span[0] or span[0] == 0:
                    issues.append(f"第 {index} 段引文编号范围待核")
                else:
                    used.update(range(span[0], span[-1]+1))
    if not keys:
        return issues + ["未识别编号书目。请核对参考文献标题、编号和引用格式"]
    if keys != list(range(1, len(keys)+1)):
        issues.append("书目编号不从 1 依次递增或有重复")
    if used-set(keys):
        issues.append(f"正文引用缺少书目 {sorted(used-set(keys))}")
    if set(keys)-used:
        issues.append(f"未检出正文引用 {sorted(set(keys)-used)}")
    return issues


def fragments(value):
    terms = [clean(x).casefold() for x in value.split("|")]
    if len(terms)<2 or not all(terms):
        raise argparse.ArgumentTypeError("至少两个非空片段，以 | 分隔")
    return terms


def contains(line, term):
    if re.fullmatch(r"[+−-]?\d+(?:\.\d+)?[%‰]?", term):
        prefix = r"(?<![\d.+−-])"
        suffix = r"(?!\d|\.\d|\s*[%‰])"
        return re.search(prefix + re.escape(term) + suffix, line) is not None
    return term in line


def matches(lines, terms):
    places = []
    for i, line in enumerate(lines,1):
        if HEADER.fullmatch(line.lstrip("# ")):
            break
        for part in BREAK.split(line):
            if all(contains(part.casefold(), s) for s in terms):
                places.append(i)
                break
    return places


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rp", type=Path)
    ap.add_argument("--cv", type=Path)
    ap.add_argument("--numeric-refs", action="store_true")
    ap.add_argument("--same-sentence", action="append", type=fragments, default=[])
    args=ap.parse_args()
    if not args.rp and not args.cv:
        ap.error("至少提供一份材料")
    if args.numeric_refs and not args.rp:
        ap.error("编号核查需要 --rp")
    issues=[]
    for label,path in (("RP",args.rp),("CV",args.cv)):
        if not path:
            continue
        if path.suffix.lower() not in (".docx",".md",".txt"):
            ap.error("支持 DOCX、TXT 或 Markdown")
        try:
            data,flags=read(path)
        except (ParseError, BadZipFile, ValueError, OSError, KeyError, RuntimeError) as exc:
            ap.error(str(exc))
        print(label,path.name,len(data),"个非空段落或行")
        if not data:
            issues.append(label+" 未读到正文")
        issues.extend(label+" "+f for f in flags)
        if label=="RP" and args.numeric_refs:
            issues.extend("RP "+f for f in citations(data))
        for n,terms in enumerate(args.same_sentence,1):
            found=matches(data,terms)
            if found:
                print(f"{label} 第 {n} 组在 {found} 同句出现")
            else:
                issues.append(f"{label} 第 {n} 组未在同句找到，复查指标口径、数字或拆句")
    for message in issues:
        print("待核",message)
    print("仅核对字面线索。应对照原文和表注核实每项事实。")
    return int(bool(issues))


if __name__=="__main__":
    sys.exit(main())
