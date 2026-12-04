"""Read compilation context without replaying database shell commands."""

import os
from dataclasses import dataclass
from pathlib import Path

from .compdb import load


@dataclass(frozen=True)
class TranslationUnit:
    source: Path
    directory: Path
    arguments: tuple[str, ...]


def load_database(path: Path, workspace: Path):
    database = load(path)
    if len(database["entries"]) + len(database["duplicates"]) > 10000:
        raise ValueError("oversized compilation database")
    if database["duplicates"]:
        raise ValueError(
            "multiple compile commands for one source require explicit configuration selection"
        )
    workspace = workspace.resolve(strict=True)
    units = []
    for entry in database["entries"].values():
        directory = Path(entry["directory"]).resolve(strict=True)
        source = (directory / entry["file"]).resolve(strict=True)
        if not directory.is_relative_to(workspace) or not source.is_relative_to(
            workspace
        ):
            raise ValueError("compilation entry escapes the audit workspace")
        args = entry["arguments"]
        if any("\0" in argument for argument in args):
            raise ValueError("compilation arguments must contain no NUL characters")
        units.append(TranslationUnit(source, directory, tuple(args)))
    return units


PAIR_FLAGS = {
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
}
DROP_PAIR = {"-o", "-MF", "-MT", "-MQ"}
DROP = {"-c", "-MD", "-MMD", "-MP"}
EXACT = {
    "-pthread",
    "-fPIC",
    "-fPIE",
    "-fpic",
    "-fpie",
    "-fno-exceptions",
    "-fexceptions",
    "-fno-rtti",
    "-frtti",
    "-fno-omit-frame-pointer",
    "-fwrapv",
    "-fno-strict-aliasing",
}
PREFIX = (
    "-I",
    "-D",
    "-U",
    "-std=",
    "--std=",
    "--sysroot=",
    "--target=",
    "-O",
    "-g",
    "-W",
    "-march=",
    "-mcpu=",
    "-mtune=",
)


def context_flags(unit: TranslationUnit):
    flags = []
    args = iter(unit.arguments[1:])
    for token in args:
        if token in DROP_PAIR:
            if next(args, None) is None:
                raise ValueError("missing compile output argument")
        elif token in DROP:
            continue
        elif token in PAIR_FLAGS:
            value = next(args, None)
            if value is None or value.startswith("@"):
                raise ValueError("missing or unsupported compile context argument")
            flags.extend([token, value])
        elif token in EXACT or token.startswith(PREFIX):
            flags.append(token)
        elif (
            not token.startswith("-")
            and (unit.directory / token).resolve() == unit.source.resolve()
        ):
            continue
        else:
            raise ValueError(
                f"unsupported compilation flag: {token}; context cannot be safely approximated"
            )
    return flags


def analysis_command(unit: TranslationUnit, tool="clang-analyzer"):
    flags = context_flags(unit)
    compiler = "clang" if unit.source.suffix == ".c" else "clang++"
    if tool == "clang-analyzer":
        return [
            compiler,
            *flags,
            "--analyze",
            "-Xanalyzer",
            "-analyzer-output=text",
            "-o",
            os.devnull,
            str(unit.source),
        ]
    if tool == "warnings":
        return [compiler, *flags, "-fsyntax-only", "-Wall", "-Wextra", str(unit.source)]
    if tool == "clang-tidy":
        return ["clang-tidy", "--config={}", str(unit.source), "--", *flags]
    raise ValueError("unsupported compilation-context analysis")
