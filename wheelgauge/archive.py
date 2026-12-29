"""Static wheel inspection. Never extract, import or execute a package."""

import configparser
import re
import stat
import zipfile
import zlib
from dataclasses import dataclass
from email import policy
from email.parser import Parser
from pathlib import Path

from .io import Invalid

MAX_ARCHIVE = 128 * 1024 * 1024
MAX_ENTRIES = 25000
NATIVE = re.compile(
    r"^(.+?)(?:\.(?:abi3|abi3t|cpython-[\w-]+|cp[0-9]+[\w-]*|pypy[\w-]*|graalpy[\w-]*))?\.(?:so|pyd)$"
)
TAG = re.compile(r"[a-zA-Z0-9_]+-[a-zA-Z0-9_]+-[a-zA-Z0-9_]+")
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Surface:
    """Observed capabilities of one artifact."""

    name: str
    version: str
    filename: str
    tags: frozenset[str]
    items: frozenset[str]


def _text(z: zipfile.ZipFile, path: str) -> str:
    try:
        info = z.getinfo(path)
    except KeyError as exc:
        raise Invalid("missing required metadata file") from exc
    if (
        info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
        or info.file_size > 1024 * 1024
    ):
        raise Invalid("metadata must use store or deflate and fit in 1 MiB")
    with z.open(info) as f:
        raw = f.read(1024 * 1024 + 1)
    if len(raw) != info.file_size:
        raise Invalid("metadata size mismatch")
    return raw.decode("utf-8")


class _Commands(configparser.ConfigParser):
    def optionxform(self, optionstr: str) -> str:
        return optionstr


def _commands(text: str) -> set[str]:
    config = _Commands(interpolation=None, delimiters=("=",), strict=True)
    config.read_string(text)
    if config.defaults():
        raise Invalid("unsupported entry point defaults")
    commands = set()
    for group in ("console_scripts", "gui_scripts"):
        if not config.has_section(group):
            continue
        for key, value in config.items(group):
            if not key or not re.fullmatch(
                r"[\w.]+\s*:\s*[\w.]+(?:\s*\[[\w., -]+\])?", value
            ):
                raise Invalid("invalid command entry point")
            commands.add(f"{group}:{key}={''.join(value.split())}")
    return commands


def _item(path: str) -> str:
    parts = path.split("/")
    filename = parts.pop()
    match = NATIVE.fullmatch(filename)
    if match:
        stem = match[1]
    elif filename.endswith((".py", ".pyi")):
        stem = filename.rsplit(".", 1)[0]
    else:
        return "resource:" + path
    if not all(k.isidentifier() for k in [*parts, stem]):
        return "resource:" + path
    package = stem == "__init__" and bool(parts)
    if not package:
        parts.append(stem)
    if filename.endswith(".pyi"):
        category = "stubpackage:" if package else "stub:"
    else:
        category = "package:" if package else "module:"
    return category + ".".join(parts)


def _inventory(z: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    if len(z.filelist) > MAX_ENTRIES:
        raise Invalid("wheel exceeds 25000 members")
    paths = {}
    for info in z.infolist():
        name = info.orig_filename
        if (
            len(name) > 1024
            or name != info.filename
            or "\\" in name
            or ":" in name
            or any(ord(c) < 32 for c in name)
            or any(x in ("", ".", "..") for x in name.removesuffix("/").split("/"))
            or stat.S_ISLNK(info.external_attr >> 16)
            or info.flag_bits & 1
        ):
            raise Invalid("unsupported or ambiguous archive path")
        if not info.is_dir():
            if name in paths:
                raise Invalid("duplicate member name")
            paths[name] = info
    return paths


def _inspect(z: zipfile.ZipFile, filename: str) -> Surface:
    paths = _inventory(z)
    roots = {p.split("/")[0] for p in paths if p.split("/")[0].endswith(".dist-info")}
    if len(roots) != 1:
        raise Invalid("expected exactly one .dist-info directory")
    root = roots.pop()
    parser = Parser(policy=policy.compat32)
    meta = parser.parsestr(_text(z, root + "/METADATA"), headersonly=True)
    wheel = parser.parsestr(_text(z, root + "/WHEEL"), headersonly=True)
    if (
        meta.defects
        or wheel.defects
        or any(len(meta.get_all(k, [])) != 1 for k in ("Name", "Version"))
    ):
        raise Invalid("invalid or ambiguous package metadata")
    name = re.sub("[-_.]+", "-", str(meta["Name"])).lower()
    version = str(meta["Version"])
    tags = frozenset(str(tag) for tag in wheel.get_all("Tag", []))
    if not NAME.fullmatch(name) or not re.fullmatch(r"[A-Za-z0-9_.!+]+", version):
        raise Invalid("invalid name or version")
    stem = root.removesuffix(".dist-info")
    dist, _, ver = stem.rpartition("-")
    if name != re.sub("[-_.]+", "-", dist).lower() or ver != version:
        raise Invalid("metadata directory disagrees with project name or version")
    if (
        not tags
        or any(not TAG.fullmatch(tag) for tag in tags)
        or wheel.get_all("Wheel-Version", []) != ["1.0"]
    ):
        raise Invalid("expected wheel 1.0 and expanded Tag headers")
    items: set[str] = set()
    entry = root + "/entry_points.txt"
    if entry in paths:
        items.update(_commands(_text(z, entry)))
    installed = set()
    for member in paths:
        top, _, tail = member.partition("/")
        if top == root:
            continue
        if top.endswith(".data"):
            scheme, _, path = tail.partition("/")
            if (
                top != stem + ".data"
                or not path
                or scheme not in ("purelib", "platlib", "scripts", "headers", "data")
            ):
                raise Invalid("invalid wheel relocation")
            if scheme not in ("purelib", "platlib"):
                items.add(scheme + ":" + path)
                continue
        else:
            path = member
        if path in installed:
            raise Invalid("two files map to the same installed path")
        installed.add(path)
        items.add(_item(path))
    if not items:
        raise Invalid("no package files or commands found")
    if any(
        item.startswith("package:") and "module:" + item[8:] in items for item in items
    ):
        raise Invalid("ambiguous module and package with the same import name")
    if any(len(item) > 4096 or not item.isprintable() for item in items):
        raise Invalid("unsupported inventory entry")
    return Surface(name, version, filename, tags, frozenset(items))


def inspect_wheel(path: Path) -> Surface:
    """Read one local wheel. Inspect filenames and selected metadata only."""
    try:
        with path.open("rb") as stream:
            if stream.seek(0, 2) > MAX_ARCHIVE:
                raise Invalid("wheel exceeds 128 MiB")
            with zipfile.ZipFile(stream) as z:
                return _inspect(z, path.name)
    except Invalid:
        raise
    except (
        zipfile.BadZipFile,
        zipfile.LargeZipFile,
        RuntimeError,
        ValueError,
        EOFError,
        configparser.Error,
        zlib.error,
        OverflowError,
        LookupError,
    ) as exc:
        raise Invalid("invalid wheel archive or metadata encoding") from exc
