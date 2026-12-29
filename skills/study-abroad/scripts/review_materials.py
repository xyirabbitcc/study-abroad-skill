#!/usr/bin/env python3
"""Read-only comparison of application documents. Do not print paragraph contents."""
import argparse
import difflib
import posixpath
import re
from pathlib import Path
import unicodedata
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

PATENT = re.compile(r"(?<![A-Z0-9])CN\s*([0-9]{8,12})\s*[ABCUY]\d?", re.I)
GPA = re.compile(r"\b(?:C?GPA)\s*(?:为|是|of|[:：=])?\s*([0-9]{1,3}(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?)", re.I)
LABEL = re.compile(r"^(?:slide\s*#?\s*|第\s*)?(\d{1,3})(?:\s*页|\s|[.、:：])", re.I)


def clean(s):
    return ' '.join(unicodedata.normalize('NFKC', s).split())


def paragraphs(root):
    result = []
    for p in root.findall(".//{*}p"):
        line = "".join((node.text or "") if node.tag.endswith("}t") else " "
                       for node in p.iter() if node.tag.endswith(("}t", "}tab", "}br")))
        if clean(line):
            result.append(clean(line))
    return result


def read(path):
    kind = path.suffix.lower()
    if kind in (".txt", ".md"):
        return [clean(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()], []
    if kind not in (".pptx", ".docx"):
        raise ValueError("请用 DOCX、PPTX 或 UTF-8 纯文本")
    flags = []
    with ZipFile(path) as z:
        def xml(name):
            if z.getinfo(name).file_size > 32_000_000:
                raise ValueError("XML 过大，请分段核对")
            return ET.fromstring(z.read(name))
        if kind == ".docx":
            doc = xml("word/document.xml")
            if any(e.tag.endswith(("}del", "}ins", "}moveFrom", "}moveTo")) for e in doc.iter()):
                flags.append("正文有未决修订")
            if "word/comments.xml" in z.namelist() and xml("word/comments.xml").find(".//{*}comment") is not None:
                flags.append("含批注")
            parts = paragraphs(doc)
        else:
            rels = {n.get("Id"):n.get("Target") for n in xml("ppt/_rels/presentation.xml.rels")
                    if n.get("Type", "").endswith("/slide") and n.get("TargetMode") != "External"}
            parts = []
            for slide in xml("ppt/presentation.xml").findall("./{*}sldIdLst/{*}sldId"):
                key = next((value for attr, value in slide.attrib.items() if attr.endswith("}id")), "")
                name = posixpath.normpath(posixpath.join("ppt", rels[key])).lstrip("/")
                root = xml(name)
                if root.get("show") in ("0", "false"):
                    flags.append(f"第 {len(parts)+1} 页为隐藏页")
                lines = paragraphs(root)
                if not lines:
                    flags.append(f"第 {len(parts)+1} 页无可读文字，需目视核对")
                parts.append("\n".join(lines))
    return parts, flags


def ids(lines):
    return set(PATENT.findall("\n".join(lines)))


def tag(path, lines):
    print(f"{path.name}  共 {len(lines)} " + ("页" if path.suffix.lower()==".pptx" else "段或行")
          + f"，识别到 {len(ids(lines))} 个不同的 CN 文献数字编号")


def compare(old, new, slides, allowed, issues):
    lost = ids(old) - ids(new)
    if lost:
        issues.append(f"缺少旧版中的 {len(lost)} 个 CN 文献编号，请区分删项与编号格式改变")
    if slides:
        if len(old) != len(new):
            issues.append(f"幻灯片页数变化 {len(old)} → {len(new)}")
        changed = {i for i,(a,b) in enumerate(zip(old,new),1) if a != b}
        print("文字发生变化的对应页", sorted(changed))
        if allowed is not None:
            if any(i<1 or i>len(old) for i in allowed):
                raise ValueError("指定的允许修改页超出原页码")
            if changed - allowed:
                issues.append(f"超出允许范围的文字改动 {sorted(changed - allowed)}")
    else:
        deltas=[(a+1, b, c+1, d) for kind,a,b,c,d in
                difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes() if kind != "equal"]
        def span(a,b):
            return ("∅" if a>b else str(a) if a==b else f"{a}–{b}")
        print("旧 → 新的非空段落或行（含移动）", "、".join(
            f"{span(a,b)} → {span(c,d)}" for a,b,c,d in deltas[:20]) or "未检出文字差异")
        if len(deltas)>20:
            print(f"共 {len(deltas)} 处，仅列前 20 处")


def run(args):
    primary = args.files[0]
    slides = primary.suffix.lower()==".pptx"
    if args.allow_slides is not None and not (slides and args.base):
        raise ValueError("--allow-slides 需要 PPTX 与 --base")
    if args.script and not slides:
        raise ValueError("--script 用于对照 PPTX 的讲稿")
    issues, values = [], {}
    files = args.files + ([args.script] if args.script else [])
    content = {}
    for path in files:
        parts, flags = read(path)
        content[path] = parts
        tag(path, parts)
        issues.extend(f"{path.name}  {f}" for f in flags)
        full = clean(" ".join(parts)).casefold()
        if not full:
            issues.append(f"{path.name} 未读到正文")
        for value in GPA.findall(full):
            values.setdefault(value.replace(" ",""), set()).add(path.name)
        for needle in args.keep:
            if clean(needle).casefold() not in full:
                issues.append(f"{path.name} 未找到要求保留的词 {needle!r}")
        for needle in args.avoid:
            if clean(needle).casefold() in full:
                issues.append(f"{path.name} 出现需复查的词 {needle!r}")
    if len(values)>1:
        issues.append("GPA 写法或数值不一致，需对照原件和量表。涉及 " +
                      "、".join(sorted(set().union(*values.values()))))
    if args.base:
        if args.base.suffix.lower()!=primary.suffix.lower():
            raise ValueError("底稿须与第一个文件类型相同")
        old, _ = read(args.base)
        print("对照底稿",end="  ")
        tag(args.base,old)
        allowed = set(map(int,args.allow_slides.split(","))) if args.allow_slides is not None else None
        compare(old,content[primary],slides,allowed,issues)
    if args.script:
        found=[int(m.group(1)) for line in content[args.script] if (m:=LABEL.match(line.lstrip("# ")))]
        if found != list(range(1,len(content[primary])+1)):
            issues.append(f"讲稿页码需核实，读到 {found[:100]}")
        else:
            print(f"讲稿页码与 {len(found)} 张幻灯片顺序一致，仍需核对逐页内容")
    for issue in issues:
        print("注意  "+issue)
    print("仅读取正文文字。编号不能证明授权或数量，版式、图、备注、页眉页脚和实际含义需人工核对。")
    return int(bool(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="首个文件为当前稿，其余为需同步核实的文件")
    parser.add_argument("--base", type=Path, help="比较第一份材料与原底稿")
    parser.add_argument("--keep", action="append",default=[],help="各当前材料均须有的短语，可重复")
    parser.add_argument("--avoid", action="append",default=[],help="各当前材料需复查的短语，可重复")
    parser.add_argument("--allow-slides",help="获准修改文字的页码，逗号分隔")
    parser.add_argument("--script",type=Path,help="检查逐页讲稿页号顺序")
    try:
        raise SystemExit(run(parser.parse_args()))
    except (ET.ParseError, BadZipFile, ValueError, OSError, KeyError, RuntimeError) as err:
        parser.error(str(err))
