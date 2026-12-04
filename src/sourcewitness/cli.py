"""SourceWitness CLI. No implicit model calls, target execution or publication."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .adapters import capabilities, command, parse_diagnostics
from .audit import create, ingest, investigate_tools, save
from .compare import scan_diff
from .config import load
from .evaluation import score
from .execution import Boundary, EnforcementUnavailable, run_trusted
from .reporting import issue_preview, markdown, sarif, scan_markdown
from .resources import capacity
from .scan import create as create_scan
from .scan import save as save_scan

DATA = Path(__file__).parent / "data"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Evidence-driven C++ investigation; agent reasoning is supplied by your host."
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in (
        "doctor",
        "resources",
        "capabilities",
        "list-tools",
        "list-skills",
        "list-profiles",
    ):
        sub.add_parser(action)
    for action in ("plan", "audit"):
        p = sub.add_parser(action)
        p.add_argument("target", type=Path)
        p.add_argument("--config", type=Path)
        p.add_argument("--output", type=Path, required=True)
        p.add_argument(
            "--tool",
            action="append",
            choices=["clang-analyzer", "clang-tidy", "warnings", "cppcheck"],
            default=[],
        )
        p.add_argument("--cgroup-parent", type=Path)
        p.add_argument("--trust-target", action="store_true")
        p.add_argument(
            "--workflow", choices=["inventory", "cmake"], default="inventory"
        )
        p.add_argument("--sanitizers", action="store_true")
    p = sub.add_parser("scan")
    p.add_argument("target", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--compile-db", type=Path, action="append", default=[])
    p.add_argument("--limit", type=int, default=10000)
    p = sub.add_parser("scan-diff")
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p = sub.add_parser(
        "build-map", help="read existing CMake File API codemodel replies"
    )
    p.add_argument("build", type=Path)
    p = sub.add_parser("report")
    p.add_argument("state", type=Path)
    p.add_argument(
        "--format", choices=["markdown", "json", "sarif"], default="markdown"
    )
    p = sub.add_parser("ingest")
    p.add_argument("state", type=Path)
    p.add_argument("candidates", type=Path)
    p = sub.add_parser("parse-diagnostics")
    p.add_argument("target", type=Path)
    p.add_argument("log", type=Path)
    p = sub.add_parser("tool-command")
    p.add_argument("tool")
    p.add_argument("source", type=Path)
    p = sub.add_parser("issue-preview")
    p.add_argument("state", type=Path)
    p.add_argument("--repository", required=True)
    p = sub.add_parser("evaluate")
    p.add_argument(
        "experiment", type=Path, help="JSON with known, predicted and matches"
    )
    p = sub.add_parser("run-trusted")
    p.add_argument("--cgroup-parent", type=Path, required=True)
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument(
        "--trust-target",
        action="store_true",
        required=True,
        help="explicitly acknowledge this runner is resource control, not a sandbox",
    )
    p.add_argument("command", nargs=argparse.REMAINDER)
    p = sub.add_parser("install-skills")
    p.add_argument("destination", type=Path)
    args = parser.parse_args(argv)
    try:
        action = args.action
        if action in {"doctor", "resources"}:
            result = capacity()
        elif action in {"list-tools", "capabilities"}:
            result = capabilities()
        elif action == "list-profiles":
            result = [p.stem for p in (DATA / "profiles").glob("*.toml")]
        elif action == "list-skills":
            result = sorted(p.parent.name for p in (DATA / "skills").glob("*/SKILL.md"))
        elif action in {"plan", "audit"}:
            config = load(args.config)
            target = args.target.resolve(strict=True)
            if args.output.resolve().is_relative_to(target):
                raise ValueError("audit output must be outside the target repository")
            if args.sanitizers and args.workflow != "cmake":
                raise ValueError("--sanitizers requires --workflow cmake")
            if args.workflow == "cmake" and "cppcheck" in args.tool:
                raise ValueError(
                    "CMake compilation-context workflow does not support Cppcheck yet"
                )
            if action == "plan":
                from .planning import plan

                result = plan(target, config, args.workflow, args.tool, args.sanitizers)
            elif args.workflow == "cmake":
                from .cmake_audit import CMakeAudit

                if not args.trust_target or args.cgroup_parent is None:
                    raise EnforcementUnavailable(
                        "CMake workflow requires --trust-target and --cgroup-parent"
                    )
                result = CMakeAudit(
                    target,
                    args.output,
                    config,
                    Boundary(
                        args.cgroup_parent,
                        config.cpu_max_percent,
                        config.memory_max_percent,
                    ),
                    args.tool or ["clang-analyzer"],
                    args.sanitizers,
                ).run()
            else:
                result = create(target, config)
            if action == "audit" and args.tool and args.workflow == "inventory":
                if not args.trust_target or args.cgroup_parent is None:
                    raise EnforcementUnavailable(
                        "tools require --trust-target and a shared --cgroup-parent; unfamiliar targets need external isolation"
                    )
                if config.execution == "source-only":
                    raise ValueError(
                        "tools conflict with source-only configuration; select tool-assisted explicitly"
                    )
                result = investigate_tools(
                    result,
                    target,
                    Boundary(
                        args.cgroup_parent,
                        config.cpu_max_percent,
                        config.memory_max_percent,
                    ),
                    args.tool,
                    config.tool_seconds,
                )
            elif (
                action == "audit"
                and config.execution != "source-only"
                and args.workflow == "inventory"
            ):
                result["limitations"].append(
                    "Tool-assisted execution requested but no tools selected; no tools executed."
                )
            save(result, args.output)
            (args.output / "audit.md").write_text(markdown(result), encoding="utf-8")
            (args.output / "audit.sarif").write_text(
                json.dumps(sarif(result), indent=2) + "\n", encoding="utf-8"
            )
            print(
                json.dumps(
                    {"status": "partial", "state": str(args.output / "audit.json")}
                )
            )
            return 3
        elif action == "scan":
            target = args.target.resolve(strict=True)
            if args.output.resolve().is_relative_to(target):
                raise ValueError("scan output must be outside the target repository")
            result = create_scan(target, args.compile_db, args.limit)
            save_scan(result, args.output)
            (args.output / "scan.md").write_text(
                scan_markdown(result), encoding="utf-8"
            )
            print(
                json.dumps(
                    {"status": result["status"], "scan": str(args.output / "scan.json")}
                )
            )
            return 0 if result["status"] == "complete" else 3
        elif action == "scan-diff":
            result = scan_diff(
                json.loads(args.before.read_text(encoding="utf-8")),
                json.loads(args.after.read_text(encoding="utf-8")),
            )
            print(json.dumps(result, indent=2))
            return 0 if not result["changed"] else 3
        elif action == "build-map":
            from .build_map import load_map

            result = load_map(args.build)
            print(json.dumps(result, indent=2))
            return 0 if result["status"] == "complete" else 3
        elif action == "report":
            report = json.loads(args.state.read_text(encoding="utf-8"))
            if args.format == "markdown":
                print(markdown(report))
                return 0
            result = report if args.format == "json" else sarif(report)
        elif action == "ingest":
            report = ingest(
                json.loads(args.state.read_text(encoding="utf-8")),
                json.loads(args.candidates.read_text(encoding="utf-8")),
            )
            save(report, args.state.parent)
            result = {"findings": len(report["findings"])}
        elif action == "parse-diagnostics":
            result = parse_diagnostics(
                args.log.read_text(encoding="utf-8"), args.target
            )
        elif action == "tool-command":
            result = command(args.tool, args.source)
        elif action == "issue-preview":
            result = issue_preview(
                json.loads(args.state.read_text(encoding="utf-8")), args.repository
            )
        elif action == "evaluate":
            result = score(**json.loads(args.experiment.read_text(encoding="utf-8")))
        elif action == "run-trusted":
            command_args = (
                args.command[1:] if args.command[:1] == ["--"] else args.command
            )
            result = run_trusted(
                command_args, Boundary(args.cgroup_parent), timeout=args.timeout
            )
            print(json.dumps(result, indent=2))
            return 0 if result["status"] == "completed" else 4
        elif action == "install-skills":
            import shutil

            if args.destination.exists():
                raise ValueError(
                    "destination must not exist; refusing to overwrite skills"
                )
            shutil.copytree(DATA / "skills", args.destination)
            result = {"installed": str(args.destination)}
        print(json.dumps(result, indent=2))
        return 0
    except EnforcementUnavailable as exc:
        print(json.dumps({"error": str(exc), "status": "blocked"}), file=sys.stderr)
        return 3
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
