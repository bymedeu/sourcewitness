"""Pure command construction and diagnostic parsing; never launches tools."""

import os
import re
import shutil
from pathlib import Path

TOOLS = {
    "clang-tidy": "clang-tidy",
    "clang-analyzer": "clang++",
    "warnings": "clang++",
    "cppcheck": "cppcheck",
    "cmake": "cmake",
    "ctest": "ctest",
    "libfuzzer": "clang++",
    "mull": "mull-runner",
    "gcov": "gcov",
    "valgrind": "valgrind",
    "perf": "perf",
}
DIAGNOSTIC = re.compile(r"^(.*?):(\d+):(\d+):\s*(warning|error|note):\s*(.*)$")


def capabilities():
    return [
        {
            "name": name,
            "executable": shutil.which(executable),
            "status": "command-builder"
            if name in {"clang-tidy", "clang-analyzer", "warnings", "cppcheck"}
            else "documented-only",
            "execution_tested": False,
        }
        for name, executable in TOOLS.items()
    ]


def command(tool: str, source: Path, standard="c++17") -> list[str]:
    if standard not in {"c++11", "c++14", "c++17", "c++20", "c++23"}:
        raise ValueError("unsupported explicit C++ standard")
    source = source.resolve(strict=True)
    if tool == "clang-tidy":
        return ["clang-tidy", "--config={}", str(source), "--", f"-std={standard}"]
    if tool == "clang-analyzer":
        return [
            "clang++",
            "--analyze",
            "-Xanalyzer",
            "-analyzer-output=text",
            "-o",
            os.devnull,
            f"-std={standard}",
            str(source),
        ]
    if tool == "warnings":
        return [
            "clang++",
            "-fsyntax-only",
            "-Wall",
            "-Wextra",
            "-Wconversion",
            f"-std={standard}",
            str(source),
        ]
    if tool == "cppcheck":
        return [
            "cppcheck",
            "--enable=warning,performance,portability",
            "--template=gcc",
            "--max-ctu-depth=2",
            "-j1",
            str(source),
        ]
    raise ValueError(f"no executable adapter for {tool}")


def parse_diagnostics(output: str, root: Path) -> list[dict]:
    findings = []
    for line in output.splitlines():
        match = DIAGNOSTIC.match(line)
        if not match or match[4] == "note":
            continue
        path = Path(match[1])
        path = path if path.is_absolute() else root / path
        try:
            relative = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
        findings.append(
            {
                "title": match[5],
                "category": "tool-diagnostic",
                "root_cause": match[5],
                "description": "Unverified compiler/static-analysis diagnostic; inspect its assumptions.",
                "path": relative,
                "line": int(match[2]),
                "column": int(match[3]),
                "evidence": [line],
                "detection_method": "imported-diagnostic",
                "verification_status": "requires-investigation",
                "severity": "informational",
            }
        )
    return findings
