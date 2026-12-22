"""Check ZIP or JAR build artifacts before upload, without extracting files."""

import argparse
import json
import re
import stat
import sys
import unicodedata
import zipfile
import zlib
from pathlib import Path


DEVICES = re.compile(r"(?:con|nul|prn|aux|com[1-9¹²³]|lpt[1-9¹²³])$", re.I)
MAX_FILES = 20000
MAX_BYTES = 512 * 1024 * 1024
JUNK = {".git", ".idea", ".vscode", "__pycache__", "thumbs.db", ".ds_store", "__macosx"}


def normalize(name):
    return unicodedata.normalize("NFC", name).casefold()


def path_problem(name):
    """Apply a small, deliberately conservative portability policy."""
    parts = name.split("/")
    for part in parts:
        if part in {"", ".", ".."} or part.endswith((" ", ".")):
            return "invalid-segment"
        if any(c in '<>:"\\|?*' or ord(c) < 32 for c in part):
            return "invalid-character"
        if DEVICES.fullmatch(part.split(".")[0].rstrip()):
            return "reserved-device"
    lowered = list(map(normalize, parts))
    if any(part in JUNK for part in lowered) or lowered[-1].endswith(".pyc"):
        return "development-file"
    if any(p == ".env" or p.startswith(".env.") and p != ".env.example"
           or p.endswith((".key", ".pfx", ".pem")) for p in lowered):
        return "review-private-file"
    return None


def inspect(archive, required):
    """Inspect an open ZipFile and return an ordered, serializable report."""
    infos = archive.infolist()
    result = {"entries": len(infos), "bytes": sum(i.file_size for i in infos),
              "crc_checked": False, "issues": []}

    def flag(reason, name=None):
        result["issues"].append({"reason": reason, "path": name})

    if (len(infos) > MAX_FILES or result["bytes"] > MAX_BYTES
            or any(len(i.orig_filename) > 1024 for i in infos)):
        flag("size-limit")
        return result

    seen = {}
    files = set()
    for info in infos:
        original = info.orig_filename
        name = original.removesuffix("/")
        problem = path_problem(name)
        if problem:
            flag(problem, original)
        mode = stat.S_IFMT(info.external_attr >> 16)
        if mode not in {0, stat.S_IFREG, stat.S_IFDIR} or (mode == stat.S_IFDIR and not info.is_dir()):
            flag("special-entry", original)
        if info.is_dir() and info.file_size:
            flag("nonempty-directory", original)
        if info.flag_bits & 1:
            flag("encrypted", original)
        if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
            flag("unsupported-compression", original)
        key = normalize(name)
        if key in seen:
            flag("duplicate-or-collision", original)
        seen[key] = info.is_dir()
        if not info.is_dir():
            files.add(name)

    for name in sorted(i.orig_filename.removesuffix("/") for i in infos):
        segments = normalize(name).split("/")
        for end in range(1, len(segments)):
            if seen.get("/".join(segments[:end])) is False:
                flag("file-as-directory", name)
                break

    if not files:
        flag("empty-archive")
    for item in sorted(set(required) - files):
        flag("missing-file", item)
    if not result["issues"]:
        broken = archive.testzip()
        if broken is None:
            result["crc_checked"] = True
        else:
            flag("crc-or-header-error", broken)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--require", action="append", default=[], metavar="PATH",
                        help="require an exact file path, repeat for more paths")
    parser.add_argument("--json", action="store_true", help="emit a JSON report")
    args = parser.parse_args(argv)
    try:
        with zipfile.ZipFile(args.archive) as z:
            report = inspect(z, args.require)
    except (OSError, ValueError, EOFError, RuntimeError, zipfile.BadZipFile, zlib.error):
        report = {"entries": None, "bytes": None, "crc_checked": False,
                  "issues": [{"path": None, "reason": "unreadable-archive"}]}
        code = 2
    else:
        code = int(bool(report["issues"]))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        status = "FAIL" if code else "PASS"
        crc = "passed" if report["crc_checked"] else "not verified"
        print(f"{status} | {report['entries']} entries | {report['bytes']} bytes | CRC {crc}")
        for issue in report["issues"]:
            print("-", issue["reason"], json.dumps(issue["path"]) if issue["path"] else "")
    return code


if __name__ == "__main__":
    sys.exit(main())
