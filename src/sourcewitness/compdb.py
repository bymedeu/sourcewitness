"""Strict read-only compile-database support; never executes anything."""

import json
import ntpath
import os
import shlex
from pathlib import Path

TOOLS = {"clang-tidy", "clang-analyzer", "warnings"}


def _normalized(path: str) -> str:
    return os.path.normpath(path).replace(os.sep, "/")


def _resolved_key(directory: str, file: str) -> str:
    joined = file if os.path.isabs(file) else os.path.join(directory, file)
    return _normalized(joined)


def _compile_parts(
    argv: list[str], source: Path | None = None, directory: str | None = None
) -> tuple[list[str], str]:
    if not argv or not all(isinstance(token, str) for token in argv):
        raise ValueError("compile command must be a nonempty list of strings")
    flags, sources, index = [], [], 1
    output_pairs = {"-o", "-MF", "-MT", "-MQ", "-MJ"}
    dependency_flags = {"-c", "-M", "-MM", "-MD", "-MMD", "-MP", "-MG"}
    context_pairs = {
        "-I",
        "-isystem",
        "-iquote",
        "-idirafter",
        "-include",
        "-imacros",
        "-D",
        "-U",
        "-x",
        "-isysroot",
        "--sysroot",
        "-target",
        "--target",
        "-Xclang",
    }
    while index < len(argv):
        token = argv[index]
        if token in output_pairs or token in context_pairs:
            if index + 1 >= len(argv) or argv[index + 1].startswith("-"):
                raise ValueError(f"compile command has {token!r} without an operand")
            if token in context_pairs:
                flags.extend(argv[index : index + 2])
            index += 2
            continue
        if token in dependency_flags or any(
            token.startswith(flag) for flag in ("-MF", "-MT", "-MQ", "-MJ")
        ):
            index += 1
            continue
        if token.startswith(("-o", "@")):
            raise ValueError("joined output flags and response files are unsupported")
        candidate = Path(directory or ".") / token
        is_source = not token.startswith("-") and (
            candidate.resolve() == source.resolve()
            if source is not None
            else Path(token).suffix.lower() in {".c", ".cc", ".cpp", ".cxx", ".c++"}
        )
        if is_source:
            sources.append(token)
        elif token.startswith("-"):
            flags.append(token)
        else:
            raise ValueError(f"unsupported positional compile argument: {token}")
        index += 1
    if len(sources) != 1:
        raise ValueError(
            "compile command must identify exactly one recorded source file"
        )
    return flags, sources[0]


def _split_command(command: str, directory: str) -> list[str]:
    if not command.strip() or "\0" in command:
        raise ValueError(
            "compile command must be nonempty and contain no NUL characters"
        )
    if os.name != "nt":
        drive, _ = ntpath.splitdrive(directory)
        if drive:
            raise ValueError(
                "Windows command strings require Windows; provide an arguments array on this host"
            )
        return shlex.split(command)
    # Use the platform parser rather than interpreting Windows paths as POSIX escapes.
    import ctypes
    from ctypes import wintypes

    quoted, slashes = False, 0
    for character in command:
        if character == '"' and slashes % 2 == 0:
            quoted = not quoted
        slashes = slashes + 1 if character == "\\" else 0
    if quoted:
        raise ValueError("unclosed quoted command")
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    parse = shell.CommandLineToArgvW
    parse.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
    parse.restype = ctypes.POINTER(wintypes.LPWSTR)
    count = ctypes.c_int()
    pointer = parse(command, ctypes.byref(count))
    if not pointer:
        raise ValueError("Windows command parsing failed")
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    try:
        return [pointer[index] for index in range(count.value)]
    finally:
        free(ctypes.cast(pointer, ctypes.c_void_p))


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
        if "arguments" not in entry and "command" not in entry:
            raise ValueError(
                f"compile database entry {index} requires at least one of"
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
                argv = _split_command(command, directory)
            except ValueError as exc:
                raise ValueError(
                    f"compile database entry {index} has an unparseable command: {exc}"
                ) from exc
        if not argv:
            raise ValueError(
                f"compile database entry {index} records no compile arguments"
            )
        # Relative working directories are relative to the database, not cwd.
        if not os.path.isabs(directory) and not ntpath.isabs(directory):
            directory = os.path.normpath(
                os.path.join(str(path.absolute().parent), directory)
            )
        record = dict(entry)
        record["directory"] = directory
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
    entry = database["entries"][_normalized(str(source))]
    flags, _recorded_source = _compile_parts(argv, source, entry["directory"])
    if tool == "clang-tidy":
        return ["clang-tidy", str(source), "--", *flags]
    if tool == "clang-analyzer":
        return [
            "clang" if source.suffix.lower() == ".c" else "clang++",
            "--analyze",
            "-Xanalyzer",
            "-analyzer-output=text",
            "-o",
            os.devnull,
            *flags,
            str(source),
        ]
    return [argv[0], "-fsyntax-only", *flags, str(source)]
