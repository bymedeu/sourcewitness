"""Persist investigation plans and coverage without inventing agent work."""

import json
import time
from pathlib import Path

from . import __version__
from .config import Config
from .discovery import discover
from .findings import deduplicate
from .resources import capacity


def investigate_tools(report, root, boundary, tools, timeout=120):
    """Run selected trusted-source analyses; diagnostics remain candidates."""
    from .adapters import command, parse_diagnostics
    from .execution import run_trusted

    start = time.monotonic()
    report["resources"] = boundary.establish()
    report["limitations"] = [
        x for x in report["limitations"] if x != "No target code executed."
    ]
    report["limitations"].append(
        "Trusted-source analysis executed; resource controls are not a security sandbox."
    )
    for file in report["repository"]["files"]:
        if Path(file["path"]).suffix not in {".c", ".cc", ".cpp", ".cxx"}:
            continue
        for tool in tools:
            remaining = report["config"]["wall_seconds"] - (time.monotonic() - start)
            if remaining <= 0:
                report["limitations"].append(
                    "Wall budget exhausted; tool tasks remain unfinished."
                )
                return report
            result = run_trusted(
                command(tool, root / file["path"]),
                boundary,
                timeout=min(timeout, remaining),
            )
            report["executions"].append(result)
            report = ingest(report, parse_diagnostics(result["output"], root))
    after = discover(root)
    if after["snapshot"] != report["target"]["snapshot"]:
        report["limitations"].append(
            "Target snapshot changed during analysis; results require revision reconciliation."
        )
    report["wall_seconds"] += time.monotonic() - start
    return report


DEPTH = {
    "quick": ["context", "targeted-review"],
    "standard": ["context", "baseline", "domain-review", "verify"],
    "deep": [
        "context",
        "baseline",
        "contracts",
        "cross-module-review",
        "error-paths",
        "experiments",
        "adversarial-verification",
        "variant-analysis",
    ],
    "exhaustive": [
        "context",
        "baseline",
        "contracts",
        "cross-module-review",
        "error-paths",
        "experiments",
        "extended-fuzzing",
        "mutation",
        "differential-or-bounded-analysis",
        "adversarial-verification",
        "variant-analysis",
        "second-verification-pass",
    ],
}


def create(root: Path, config: Config) -> dict:
    started = time.monotonic()
    context = discover(root)
    previous = None
    tasks = []
    for phase in DEPTH[config.depth]:
        tasks.append(
            {
                "id": phase,
                "depends_on": [previous] if previous else [],
                "state": "investigated" if phase == "context" else "not-investigated",
                "note": "Inventory only; semantic understanding requires agent review."
                if phase == "context"
                else "Requires agent investigation or authorized tools.",
            }
        )
        previous = phase
    return {
        "schema_version": "1.0",
        "toolkit_version": __version__,
        "status": "partial",
        "config": config.to_dict(),
        "target": {"revision": context["revision"], "snapshot": context["snapshot"]},
        "repository": context,
        "resources": capacity(),
        "tasks": tasks,
        "findings": [],
        "executions": [],
        "wall_seconds": time.monotonic() - started,
        "limitations": [
            "Deterministic inventory does not perform semantic source review.",
            "No target code executed.",
            "No findings is not evidence of correctness.",
            "Source-only is the safe bootstrap execution default; tool-assisted execution requires a verified boundary.",
        ],
    }


def save(report: dict, directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "audit.json"
    temporary = directory / ".audit.tmp"
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def ingest(report: dict, candidates: list[dict]):
    report["findings"] = deduplicate(report["findings"] + candidates)
    return report
