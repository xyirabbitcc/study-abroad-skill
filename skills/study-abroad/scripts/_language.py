"""Shared language selection and local file access for the CLI tools."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import sys

_language = "zh"


def tr(zh, en):
    """Choose a UI string or a schema label. Never translate user input."""
    return en if _language == "en" else zh


def _check_link(info, name):
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(tr(f"请使用真实目录或文件，拒绝符号链接或重解析点 {name}",
                            f"Use a direct path. Refusing a symbolic link or reparse point at {name}"))


@contextmanager
def directory(path, *, create=False):
    """Walk from the root or cwd. Pin each directory before opening its child."""
    # macOS itself uses these aliases, including for tempfile.gettempdir().
    if sys.platform == "darwin" and path.parts[:2] in (("/", "tmp"), ("/", "var"), ("/", "etc")):
        path = Path("/private").joinpath(*path.parts[1:])
    start = Path(path.anchor or ".")
    parts = path.parts[bool(path.anchor):]
    if os.open not in os.supports_dir_fd or not hasattr(os, "O_NOFOLLOW"):
        # Platforms without openat (including Windows) can only precheck paths.
        for part in parts:
            start /= part
            if create:
                try:
                    start.mkdir(mode=0o700)
                except FileExistsError:
                    pass
            info = start.lstat()
            _check_link(info, start)
            if not stat.S_ISDIR(info.st_mode):
                raise NotADirectoryError(str(start))
        yield None
        return

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(start, flags)
    try:
        for part in parts:
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            try:
                child = os.open(part, flags, dir_fd=fd)
            except OSError:
                _check_link(os.stat(part, dir_fd=fd, follow_symlinks=False), part)
                raise
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def local_entry(path):
    """Return the entry's own metadata, including for dangling links."""
    with directory(path.parent) as fd:
        try:
            info = path.lstat() if fd is None else os.stat(path.name, dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            return None
        _check_link(info, path)
        return info


def regular_file(path):
    info = local_entry(path)
    if info is None:
        return False
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(tr(f"请使用普通文件 {path}", f"Expected a regular file at {path}"))
    return True


def local_open(path, mode="r", **kwargs):
    """Read regular files or create new ones exclusively. Never truncate a record."""
    if mode not in ("r", "rb", "x"):
        raise ValueError(mode)
    regular_file(path)

    def opener(_, flags):
        with directory(path.parent) as fd:
            if fd is None:
                return os.open(path, flags, 0o600)
            handle = os.open(path.name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=fd)
            if not stat.S_ISREG(os.fstat(handle).st_mode):
                os.close(handle)
                raise ValueError(tr(f"请使用普通文件 {path}", f"Expected a regular file at {path}"))
            return handle

    return open(path, mode, opener=opener, **kwargs)


def configure(*, tracker=False, workspace=None):
    """Choose the language before building localized help or reading tables."""
    global _language
    probe = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    probe.add_argument("--lang", choices=("zh", "en"), action="append")
    if tracker:
        for flag in ("--name", "--track", "--tz"):
            probe.add_argument(flag)
        probe.add_argument("command", nargs="?")
        probe.add_argument("root", nargs="?", type=Path)
    options, _ = probe.parse_known_args()
    requested = set(options.lang or [])
    if len(requested) > 1:
        probe.error("只能选一种语言 / Choose one language")
    _language = next(iter(requested), "zh")
    if workspace is not None:
        options.root = workspace
    elif not tracker or options.command not in {"add", "steps", "board"} or not options.root:
        return

    # Existing workspaces have one durable schema, including pre-bilingual ones.
    layouts = {"zh": "设置.json", "en": "settings.json"}
    try:
        present = [key for key, name in layouts.items() if regular_file(options.root / name)]
    except FileNotFoundError:
        return  # The main parser handles missing workspaces and help.
    except (OSError, ValueError) as exc:
        probe.error(str(exc))
    if len(present) > 1:
        probe.error(tr("同一目录存在两种语言的配置，请分开管理",
                       "Two language layouts found in one folder. Keep them separate."))
    if present:
        if requested and _language != present[0]:
            probe.error(tr("语言与现有档案不一致。去掉 --lang 以沿用原档案。",
                           "Workspace language differs. Omit --lang to reuse its layout."))
        _language = present[0]


class Parser(argparse.ArgumentParser):
    """Show --lang on the top-level command and on each subcommand."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        kwargs.setdefault("add_help", False)
        super().__init__(*args, **kwargs)
        self.add_argument("-h", "--help", action="help",
                          help=tr("显示帮助并退出", "Show help and exit"))
        self.add_argument("--lang", choices=("zh", "en"),
                          help=tr("输出语言", "Output language"))
