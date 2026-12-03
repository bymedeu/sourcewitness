"""Strict read-only compile-database support; never executes anything."""

import json
import os
import shlex
from pathlib import Path

TOOLS = {"clang-tidy", "clang-analyzer", "warnings"}


def _normalized(path: str) -> str:
    return os.path.normpath(path).replace(os.sep, "/")


def _resolved_key(directory: str, file: str) -> str:
    joined = file if os.path.isabs(file) else os.path.join(directory, file)
    return _normalized(joined)


def _compile_parts(argv: list[str]) -> tuple[list[str], str]:
    if not argv or not all(isinstance(token, str) for token in argv):
        raise ValueError("compile command must be a nonempty list of strings")
    kept, index = [], 0
    while index < len(argv):
        token = argv[index]
        if token == "-c":
            index += 1
        elif token == "-o":
            if index + 1 >= len(argv):
                raise ValueError("compile command has '-o' without a path")
            index += 2
        else:
            kept.append(token)
            index += 1
    if len(kept) < 2 or kept[-1].startswith("-"):
        raise ValueError("compile command must name a compiler and a source file")
    return kept[1:-1], kept[-1]


def load(path: Path) -> dict:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"compile database {path} is not valid JSON: {exc}") from exc
    if not isinstance(data, list):
        raise ValueError(f"compile database {path} must be a JSON array")
    entries, duplicates = {}, []
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise ValueError(f"compile database entry {index} must be an object")
        directory, file = entry.get("directory"), entry.get("file")
        if not isinstance(directory, str) or not directory:
            raise ValueError(
                f"compile database entry {index} requires a string 'directory'"
            )
        if not isinstance(file, str) or not file:
            raise ValueError(f"compile database entry {index} requires a string 'file'")
        if ("arguments" in entry) == ("command" in entry):
            raise ValueError(
                f"compile database entry {index} requires exactly one of"
                " 'arguments' or 'command'"
            )
        if "arguments" in entry:
            argv = entry["arguments"]
            if not isinstance(argv, list) or not all(
                isinstance(token, str) for token in argv
            ):
                raise ValueError(
                    f"compile database entry {index} 'arguments' must be a"
                    " list of strings"
                )
        else:
            command = entry["command"]
            if not isinstance(command, str):
                raise ValueError(
                    f"compile database entry {index} 'command' must be a string"
                )
            try:
                argv = shlex.split(command)
            except ValueError as exc:
                raise ValueError(
                    f"compile database entry {index} has an unparseable command: {exc}"
                ) from exc
        if not argv:
            raise ValueError(
                f"compile database entry {index} records no compile arguments"
            )
        record = dict(entry)
        record["arguments"] = list(argv)
        key = _resolved_key(directory, file)
        if key in entries:
            duplicates.append(key)
        else:
            entries[key] = record
    return {"entries": entries, "duplicates": duplicates}


def merge(databases: list[dict]) -> dict:
    """Merge loaded databases; the first recorded spelling of a key wins."""
    if not isinstance(databases, list) or not databases:
        raise ValueError("merge expects a nonempty list of compile databases")
    entries, duplicates, conflicts = {}, [], 0
    for database in databases:
        if (
            not isinstance(database, dict)
            or not isinstance(database.get("entries"), dict)
            or not isinstance(database.get("duplicates"), list)
        ):
            raise ValueError("merge expects databases from load()")
        for key, entry in database["entries"].items():
            if key in entries:
                conflicts += 1
            else:
                entries[key] = entry
        duplicates.extend(database["duplicates"])
    return {"entries": entries, "duplicates": duplicates, "conflicts": conflicts}


def command_for(database: dict, source: Path) -> list[str]:
    if not isinstance(database, dict) or not isinstance(database.get("entries"), dict):
        raise ValueError("expected a compile database from load()")
    source = Path(source).resolve(strict=True)
    entry = database["entries"].get(_normalized(str(source)))
    if entry is None:
        raise ValueError(f"no compile command recorded for {source}")
    return list(entry["arguments"])


def tool_argv(database: dict, tool: str, source: Path) -> list[str]:
    if tool not in TOOLS:
        raise ValueError(f"unsupported compile-database tool: {tool}")
    source = Path(source).resolve(strict=True)
    argv = command_for(database, source)
    flags, _recorded_source = _compile_parts(argv)
    if tool == "clang-tidy":
        return ["clang-tidy", str(source), "--", *flags]
    if tool == "clang-analyzer":
        return [
            argv[0],
            "--analyze",
            "-Xanalyzer",
            "-analyzer-output=text",
            "-o",
            os.devnull,
            *flags,
            str(source),
        ]
    return [argv[0], "-fsyntax-only", *flags, str(source)]
