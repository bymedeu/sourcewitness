"""Approximate header reachability from recorded include paths; no execution."""

import os
import re
from pathlib import Path

_WINDOWS_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\\\/]")
FLAGS = ("-I", "-isystem", "-iquote", "/I")


def _absolute(path: str) -> bool:
    return os.path.isabs(path) or bool(_WINDOWS_ABSOLUTE.match(path))


def _absolute_posix(path: str) -> str:
    return path.replace(os.sep, "/").replace("\\", "/")


def _relative_if_under(path: str, root: str) -> str | None:
    """Return the root-relative posix path when path lies under root, else None."""
    norm_path, norm_root = os.path.normcase(path), os.path.normcase(root)
    prefix = norm_root if norm_root.endswith(os.sep) else norm_root + os.sep
    if norm_path == norm_root:
        return ""
    if norm_path.startswith(prefix):
        return path[len(prefix) :].replace(os.sep, "/").replace("\\", "/")
    return None


def _include_arguments(argv: list) -> list:
    """Extract include directories from one recorded compile command."""
    found, index = [], 0
    while index < len(argv):
        token = argv[index]
        if token in FLAGS:
            if index + 1 >= len(argv):
                break
            found.append(argv[index + 1])
            index += 2
            continue
        for flag in FLAGS:
            if token.startswith(flag) and len(token) > len(flag):
                found.append(token[len(flag) :])
                break
        index += 1
    return found


def _entry_directories(entry: dict) -> list:
    """Include directories in effect for one entry: -I paths plus the includer's."""
    candidate = (
        entry["file"]
        if _absolute(entry["file"])
        else os.path.join(entry["directory"], entry["file"])
    )
    directories = _include_arguments(entry["arguments"])
    # Quoted includes search the directory of the including file first.
    directories.append(os.path.dirname(candidate))
    resolved = []
    for directory in directories:
        if not _absolute(directory):
            directory = os.path.join(entry["directory"], directory)
        resolved.append(os.path.realpath(directory))
    return resolved


def _under(path: str, directory: str) -> bool:
    if directory == "":
        return True
    return path == directory or path.startswith(directory + "/")


def approximate(inventory: dict, database: dict, root: Path) -> dict:
    """Classify inventoried headers by recorded include paths; a prefix
    approximation, never preprocessor truth, and never an execution."""
    root = Path(root).resolve(strict=True)
    root_string = os.path.realpath(str(root))
    under, external, seen = [], [], set()
    for entry in database["entries"].values():
        for directory in _entry_directories(entry):
            if directory in seen:
                continue
            seen.add(directory)
            rel = _relative_if_under(directory, root_string)
            if rel is None:
                external.append(_absolute_posix(directory))
            else:
                under.append(rel)
    headers = [item for item in inventory["files"] if item.get("role") == "header"]
    reachable, unreachable = [], []
    for item in headers:
        if any(_under(item["path"], directory) for directory in set(under)):
            reachable.append(item["path"])
        else:
            unreachable.append(item["path"])
    total = len(headers)
    return {
        "approximation": True,
        "include_directories": {
            "under_root": sorted(set(under)),
            "external": sorted(set(external)),
        },
        "headers_total": total,
        "headers_reachable": len(reachable),
        "headers_unreachable": sorted(unreachable),
        "fraction": len(reachable) / total if total else None,
        "limitations": [
            (
                "Reachability is decided by include-path prefixes recorded in"
                " the compile database, not by running the preprocessor."
            ),
            (
                "Conditional includes, macro-driven paths and framework maps"
                " are invisible to this approximation."
            ),
            (
                "A reachable header is on some recorded include path; it is"
                " not verified to be included or even syntactically valid."
            ),
        ],
    }
