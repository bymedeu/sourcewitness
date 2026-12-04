"""Read-only execution plans; inspecting prerequisites never runs target commands."""

from pathlib import Path

from .audit import create
from .config import Config


def plan(root: Path, config: Config, workflow: str, tools: list[str], sanitizers: bool):
    report = create(root, config)
    selected = tools or (["clang-analyzer"] if workflow == "cmake" else [])
    prerequisites = []
    if workflow == "cmake" or selected:
        prerequisites.extend(
            [
                "Tool-assisted configuration (source-only cannot execute this plan).",
                "Explicit target trust or a supported external execution sandbox.",
                "Verified shared resource boundary before any command execution.",
            ]
        )
    if workflow == "cmake":
        prerequisites.extend(
            [
                "Root CMakeLists.txt, Clang, Make and CMake/CTest 3.21+.",
                "New output directory outside the target; dependencies already available.",
            ]
        )
        stages = [
            "source-snapshot",
            "baseline-configure",
            "baseline-build-map",
            "baseline-build",
            "baseline-tests",
            "compilation-context-analysis",
        ]
        if sanitizers:
            stages.extend(
                [
                    "instrumented-configure",
                    "instrumented-build",
                    "instrumented-tests",
                    "repeat-failures",
                ]
            )
        stages.append("source-integrity-check")
    else:
        stages = ["selected-source-analysis"] if selected else []
    blockers = []
    if stages and config.execution == "source-only":
        blockers.append("Execution disabled by source-only configuration.")
    if workflow == "cmake" and not (root / "CMakeLists.txt").is_file():
        blockers.append("No root CMakeLists.txt; the CMake workflow cannot execute.")
    previous = None
    steps = []
    for stage in stages:
        steps.append(
            {
                "id": stage,
                "depends_on": [previous] if previous else [],
                "state": "not-investigated",
            }
        )
        previous = stage
    report["execution_plan"] = {
        "workflow": workflow,
        "tools": selected,
        "sanitizers": sanitizers,
        "steps": steps,
        "prerequisites": prerequisites,
        "blockers": blockers,
        "executed": False,
    }
    report["limitations"].append(
        "Plan only: no build, test, analyzer, workspace copy or execution boundary was started."
    )
    return report
