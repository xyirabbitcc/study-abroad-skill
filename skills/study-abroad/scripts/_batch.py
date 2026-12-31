"""Read-only, opt-in material checks for one application at a time."""
import argparse
from hashlib import sha256
from lzma import LZMAError
from pathlib import Path
import stat
from struct import error as StructError
import unicodedata
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile
import zlib

from _language import local_entry, local_open, tr
import check_pair
import check_text
import review_materials as review


MAX_FILES = 64
MAX_TERMS = 64
MAX_TERM_LENGTH = 256
MAX_TEXT_BYTES = 2_000_000
MAX_OFFICE_BYTES = 64_000_000
MAX_BODY_CHARS = 2_000_000
FIELDS = {"role", "path", "allow", "missing", "words", "chars", "keep", "avoid", "same_sentence"}


def _terms(field, values):
    if (not isinstance(values, list) or len(values) > MAX_TERMS
            or any(not isinstance(t, str) or not t.strip() or len(t) > MAX_TERM_LENGTH
                   for t in values)):
        raise ValueError(tr(
            f"{field} 最多 {MAX_TERMS} 项，每项为不超过 {MAX_TERM_LENGTH} 个字符的非空文本",
            f"{field} needs a list of up to {MAX_TERMS} nonempty strings of at most {MAX_TERM_LENGTH} characters",
        ))


def _valid_path(path):
    """Use portable case-relative paths, including when a manifest changes OS."""
    if not isinstance(path, str):
        return False
    if not path:
        return True
    if not path.isprintable() or "\\" in path or ":" in path:
        return False
    parts = path.split("/")
    # A leading slash creates an empty part. Windows may strip trailing spaces or dots.
    return parts[-1] != "." and all(
        part not in ("", "..") and (part == "." or not part.endswith((" ", ".")))
        for part in parts
    )


def validate_specs(specs: list, avoid: list):
    """Validate every role before any filesystem access. Return parsed RP fact groups."""
    _terms("avoid", avoid)
    if not isinstance(specs, list) or len(specs) > MAX_FILES:
        raise ValueError(tr(f"材料清单最多 {MAX_FILES} 项", f"Expected a list of at most {MAX_FILES} files"))
    seen, groups = set(), []
    for index, spec in enumerate(specs, 1):
        where = tr(f"第 {index} 份材料 ", f"Material {index} — ")
        if not isinstance(spec, dict) or spec.keys() - FIELDS:
            raise ValueError(where + tr("材料格式或字段无效", "Invalid material object or unknown field"))
        role = spec.get("role")
        if not isinstance(role, str) or not role.strip() or not role.isprintable():
            raise ValueError(where + tr("role 须为非空文本", "role must be a nonempty string"))
        key = review.clean(role).casefold()
        if key in seen:
            raise ValueError(where + tr("role 重复", "Duplicate role"))
        seen.add(key)
        if not isinstance(spec.get("allow", False), bool):
            raise ValueError(where + tr("allow 须为布尔值", "allow must be a boolean"))
        if not isinstance(spec.get("missing", False), bool):
            raise ValueError(where + tr("missing 须为布尔值", "missing must be a boolean"))
        if not _valid_path(spec.get("path", "")):
            raise ValueError(where + tr("请用档案内的相对文件路径，以 / 分隔，不得含 ..",
                                       "Use a case-relative file path with / separators and no .."))
        for field in ("words", "chars"):
            if field in spec and (type(spec[field]) is not int or spec[field] < 0):
                raise ValueError(where + tr(f"{field} 上限须为非负整数",
                                           f"{field} must be a nonnegative integer"))
        for field in ("keep", "avoid", "same_sentence"):
            _terms(where + field, spec.get(field, []))
        if "same_sentence" in spec:
            if key != "rp":
                raise ValueError(where + tr("same_sentence 仅用于 rp", "same_sentence belongs on rp"))
            try:
                groups = [check_pair.fragments(value) for value in spec["same_sentence"]]
            except argparse.ArgumentTypeError as exc:
                raise ValueError(where + str(exc)) from None
    return groups


class _ReadError(Exception):
    """A safe, localized explanation that contains no source data."""


def _read(path):
    info = local_entry(path)
    if info is None:
        raise FileNotFoundError
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise _ReadError(tr("只接受无链接的普通文件", "Use a regular file without links"))
    kind = path.suffix.lower()
    if kind in (".txt", ".md"):
        with local_open(path, "rb") as stream:
            data = stream.read(MAX_TEXT_BYTES + 1)
        if len(data) > MAX_TEXT_BYTES:
            raise _ReadError(tr(f"文本文件超过 {MAX_TEXT_BYTES} 字节",
                                f"Text file exceeds {MAX_TEXT_BYTES} bytes"))
        # Match check_text, retaining whitespace and the final newline.
        text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        if "\x00" in text:
            raise _ReadError(tr("请使用 UTF-8 纯文本", "Use UTF-8 plain text"))
        return text, []
    if kind not in (".docx", ".pptx"):
        raise _ReadError(tr("支持 TXT、MD、DOCX 和 PPTX", "Supported formats are TXT, MD, DOCX and PPTX"))
    if info.st_size > MAX_OFFICE_BYTES:
        raise _ReadError(tr(f"Office 文件超过 {MAX_OFFICE_BYTES} 字节",
                            f"Office file exceeds {MAX_OFFICE_BYTES} bytes"))
    parts, flags = review.read(path)
    if sum(map(len, parts)) + max(len(parts) - 1, 0) > MAX_BODY_CHARS:
        raise _ReadError(tr(f"正文超过 {MAX_BODY_CHARS} 个字符",
                            f"Extracted body exceeds {MAX_BODY_CHARS} characters"))
    return "\n".join(parts), flags


def _inspect(row, spec, text, flags, avoid, groups):
    counts = check_text.measure(text)
    notes = row["notes"]
    for field, label in (("words", tr("词数", "Words")), ("chars", tr("字符数", "Characters"))):
        value, cap = counts[field], spec.get(field)
        notes.append(f"{label} {value}" + (f" / {cap}" if cap is not None else ""))
        if cap is not None and value > cap:
            flags.append(tr(f"{label}超出 {value - cap}", f"{label} over the limit by {value - cap}"))

    full = review.clean(text).casefold()
    if not full:
        flags.append(tr("未读到正文", "No readable body text"))
    missing = [str(i) for i, term in enumerate(spec.get("keep", []), 1)
               if review.clean(term).casefold() not in full]
    if missing:
        flags.append(tr("未找到指定保留词，序号 ", "Missing required phrase numbers in keep ") + ", ".join(missing))
    # check_text includes the user's terms in its CLI messages. Only retain totals here.
    normalized = unicodedata.normalize("NFKC", text)
    markers = sum(1 for line in normalized.splitlines() if check_text.MARKS.search(line))
    if markers:
        flags.append(tr(f"{markers} 行可能含占位符", f"Lines with possible placeholders {markers}"))
    names = avoid + spec.get("avoid", [])
    if names:
        hits = sum(1 for _ in check_text.findings(normalized, names)) - markers
        if hits:
            flags.append(tr(f"命中 {hits} 项 avoid 词条，请复核", f"Review {hits} matched avoid " +
                            ("terms" if hits > 1 else "term")))

    key = review.clean(spec["role"]).casefold()
    if key == "rp" or (key == "cv" and groups):
        lines = [review.clean(line) for line in text.splitlines() if line.strip()]
        if key == "rp" and any(check_pair.CITES.search(line) for line in lines):
            issues = check_pair.citations(lines)
            if issues:
                flags.append(tr(f"编号引文或书目有 {len(issues)} 项待核",
                                f"Numbered citation or bibliography issues {len(issues)}"))
            else:
                notes.append(tr("已核对编号引文", "Numbered citations checked"))
        if groups:
            absent = [str(i) for i, group in enumerate(groups, 1) if not check_pair.matches(lines, group)]
            notes.append(tr(f"同句核对 {len(groups)} 组", f"Same-sentence groups checked {len(groups)}"))
            if absent:
                flags.append(tr("未在同句找到的组号 ", "Groups missing from a single sentence ") + ", ".join(absent))
    notes.extend(flags)
    row["status"] = "flag" if flags else "ok"
    # Two distinct formats suffice to trigger review. Never include the values in the report.
    values = set()
    for match in review.GPA.finditer(full):
        values.add(match[1].replace(" ", ""))
        if len(values) == 2:
            break
    return values


def check_files(root: Path, specs: list, avoid: list, *, fingerprints=None) -> list:
    """Return one report per role in manifest order. Never include document text."""
    groups = validate_specs(specs, avoid)
    reports, grades, graded = [], set(), []
    for spec in specs:
        path = spec.get("path", "")
        row = {"role": spec["role"], "path": path, "status": "skip", "notes": []}
        reports.append(row)
        if spec.get("missing", False):
            row.update(status="missing", notes=[tr("已明确缺件，未读文件", "Reported missing. File left unread.")])
            continue
        if not spec.get("allow", False):
            row["notes"].append(tr("未获明确许可，未读取", "No explicit permission. File left unread."))
            continue
        if not path:
            row.update(status="missing", notes=[tr("未指定文件路径", "No file path supplied")])
            continue
        try:
            text, flags = _read(root / path)
        except FileNotFoundError:
            row.update(status="missing", notes=[tr("未找到文件", "File not found")])
        except _ReadError as exc:
            row.update(status="error", notes=[str(exc)])
        except UnicodeDecodeError:
            row.update(status="error", notes=[tr("请检查文件编码", "Check file encoding")])
        except (OSError, ValueError, RuntimeError, LookupError, ParseError, BadZipFile,
                EOFError, LZMAError, StructError, zlib.error):
            row.update(status="error", notes=[tr(
                "无法读取，请检查链接、访问权限、文件格式和大小限制",
                "Could not read file. Check links, permissions, format and size limits.",
            )])
        else:
            if fingerprints is not None:
                fingerprints[spec["role"]] = sha256(text.encode("utf-8")).hexdigest()
            values = _inspect(row, spec, text, flags, avoid, groups)
            if values:
                grades.update(values)
                graded.append(row)
    if len(grades) > 1:
        for row in graded:
            row["status"] = "flag"
            row["notes"].append(tr("GPA 写法或数值不一致，需核对原件和量表",
                                   "GPA formats or values differ. Check originals and scales."))
    return reports
