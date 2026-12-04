"""Checkpointed, trusted CMake baseline and instrumented investigation."""

import json
import shutil
import time

from .adapters import parse_diagnostics
from .audit import create, ingest, save
from .build_map import load_map, request_codemodel
from .compilation import analysis_command, load_database
from .execution import EnforcementUnavailable, run_trusted
from .findings import normalize
from .reporting import markdown, sarif
from .test_results import parse_junit, sanitizer_findings
from .workspace import disk_usage, snapshot, unchanged


class CMakeAudit:
    def __init__(self, target, output, config, boundary, tools, sanitizers=False):
        self.target, self.output = target.resolve(strict=True), output.resolve()
        if self.output.exists() or self.output.is_relative_to(self.target):
            raise ValueError("CMake audit output must be new and outside the target")
        if config.execution == "source-only":
            raise ValueError(
                "CMake execution requires tool-assisted or experimental mode"
            )
        if not (self.target / "CMakeLists.txt").is_file():
            raise ValueError("root CMakeLists.txt is required for this workflow")
        self.config, self.boundary, self.tools = config, boundary, tools
        self.sanitizers = sanitizers
        self.started = time.monotonic()
        self.report = create(self.target, config)
        self.report["pipeline"] = {
            "kind": "trusted-cmake",
            "status": "running",
            "stages": [],
        }
        self.source = self.output / "workspace" / "source"
        self.manifest = None

    def checkpoint(self):
        self.report["wall_seconds"] = time.monotonic() - self.started
        save(self.report, self.output)
        (self.output / "audit.md").write_text(markdown(self.report), encoding="utf-8")
        (self.output / "audit.sarif").write_text(
            json.dumps(sarif(self.report), indent=2) + "\n", encoding="utf-8"
        )

    def execute(self, name, argv, cwd=None, env=None):
        remaining = self.config.wall_seconds - (time.monotonic() - self.started)
        if remaining <= 0 or disk_usage(self.output) > self.config.disk_bytes:
            raise EnforcementUnavailable("audit wall/storage budget exhausted")
        result = run_trusted(
            argv,
            self.boundary,
            timeout=min(remaining, self.config.tool_seconds),
            cwd=cwd,
            env_overrides=env,
            file_limit=min(self.config.disk_bytes, 128 * 1024**2),
        )
        result["stage"] = name
        self.report["executions"].append(result)
        self.report["resources"] = result["enforcement"]
        self.report["pipeline"]["stages"].append(
            {
                "name": name,
                "status": result["status"],
                "kind": "test" if "--output-junit" in argv else "command",
            }
        )
        if result.get("termination_reason") == "cgroup-oom-kill":
            self.report["pipeline"]["stages"][-1]["reason"] = (
                "Cgroup memory limit killed a workload process; command completion does not establish success."
            )
            self.report["limitations"].append(
                name + ": workload process killed by the cgroup memory limit."
            )
        self.checkpoint()
        if result["output_truncated"]:
            self.report["limitations"].append(
                f"{name}: output truncated; evidence may be incomplete."
            )
        return result

    def configure(self, directory, instrumented=False):
        request_codemodel(directory)
        args = [
            "cmake",
            "-S",
            str(self.source),
            "-B",
            str(directory),
            "-G",
            "Unix Makefiles",
            "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
            "-DCMAKE_BUILD_TYPE=Debug",
            "-DFETCHCONTENT_FULLY_DISCONNECTED=ON",
            "-DCMAKE_C_COMPILER=clang",
            "-DCMAKE_CXX_COMPILER=clang++",
        ]
        if instrumented:
            flags = "-fsanitize=address,undefined -fno-omit-frame-pointer -g"
            args += [
                f"-DCMAKE_C_FLAGS={flags}",
                f"-DCMAKE_CXX_FLAGS={flags}",
                "-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined",
                "-DCMAKE_SHARED_LINKER_FLAGS=-fsanitize=address,undefined",
            ]
        completed = (
            self.execute(directory.name + ":configure", args)["status"] == "completed"
        )
        if completed:
            try:
                self.report.setdefault("build_maps", {})[directory.name] = load_map(
                    directory
                )
                if self.report["build_maps"][directory.name]["status"] == "partial":
                    self.block(
                        directory.name + ":build-map",
                        "Unresolved CMake target dependencies; see build map",
                    )
                else:
                    self.report["pipeline"]["stages"].append(
                        {
                            "name": directory.name + ":build-map",
                            "status": "completed",
                            "kind": "metadata",
                        }
                    )
            except (OSError, ValueError) as exc:
                self.block(directory.name + ":build-map", str(exc))
            self.checkpoint()
        return completed

    def build_and_test(self, directory, instrumented=False):
        built = self.execute(
            directory.name + ":build",
            [
                "cmake",
                "--build",
                str(directory),
                "--parallel",
                str(self.config.compile_jobs),
            ],
        )
        if built["status"] != "completed":
            return None
        junit = directory / "ctest.xml"
        env = (
            {
                "ASAN_OPTIONS": "halt_on_error=1:symbolize=1:allow_addr2line=1",
                "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1:allow_addr2line=1",
            }
            if instrumented
            else None
        )
        executed = self.execute(
            directory.name + ":tests",
            [
                "ctest",
                "--test-dir",
                str(directory),
                "--parallel",
                "1",
                "--output-on-failure",
                "--no-tests=error",
                "--output-junit",
                str(junit),
            ],
            env=env,
        )
        if not junit.exists():
            self.block(directory.name + ":test-results", "Missing CTest JUnit artifact")
            self.report["limitations"].append(
                f"{directory.name}: no test-result artifact; test execution did not establish coverage."
            )
            return None
        results = parse_junit(junit, self.source)
        results["execution_status"] = executed["status"]
        executed_count = results["counts"]["passed"] + results["counts"]["failed"]
        results["coverage_status"] = "investigated"
        if not executed_count:
            results["coverage_status"] = "blocked"
            self.block(
                directory.name + ":test-coverage",
                "No test cases executed (missing or all skipped)",
            )
        elif executed["status"] == "timeout" or (
            executed["status"] != "completed" and not results["counts"]["failed"]
        ):
            results["coverage_status"] = "partial"
            self.block(
                directory.name + ":test-coverage",
                "CTest execution did not complete with explained test outcomes",
            )
        self.report.setdefault("test_suites", {})[directory.name] = results
        if instrumented:
            ingest(self.report, sanitizer_findings(results, self.source))
            if results["counts"]["failed"]:
                self.repeat_failed(directory, env)
        return results

    def repeat_failed(self, directory, env):
        artifact = directory / "repeated.xml"
        result = self.execute(
            directory.name + ":repeat-failed",
            [
                "ctest",
                "--test-dir",
                str(directory),
                "--parallel",
                "1",
                "--rerun-failed",
                "--output-on-failure",
                "--output-junit",
                str(artifact),
            ],
            env=env,
        )
        if not artifact.exists():
            self.report["limitations"].append(
                "Repeat execution produced no JUnit artifact."
            )
            return
        repeated = parse_junit(artifact, self.source)
        repeated["execution_status"] = result["status"]
        self.report["test_suites"]["repeated-failures"] = repeated
        candidates = sanitizer_findings(repeated, self.source)
        fingerprints = {normalize(f)["fingerprint"] for f in candidates}
        for finding in self.report["findings"]:
            if finding["fingerprint"] in fingerprints:
                finding.setdefault("verification_history", []).append(
                    {
                        "method": "repeat-existing-test",
                        "independent_agent": False,
                        "outcome": "same diagnostic reproduced",
                    }
                )
        self.checkpoint()

    def static_analysis(self, baseline):
        database = baseline / "compile_commands.json"
        if not database.exists():
            self.block(
                "static-analysis", "No compilation database; static analysis blocked."
            )
            return
        try:
            units = load_database(database, self.output / "workspace")
        except (ValueError, OSError) as exc:
            self.block("static-analysis", str(exc))
            return
        if not units:
            self.block(
                "static-analysis",
                "Compilation database contains no analyzable translation units",
            )
        for unit in units:
            for tool in self.tools:
                try:
                    argv = analysis_command(unit, tool)
                except ValueError as exc:
                    self.report["pipeline"]["stages"].append(
                        {
                            "name": tool,
                            "source": str(unit.source),
                            "status": "blocked",
                            "reason": str(exc),
                        }
                    )
                    continue
                result = self.execute(tool, argv, cwd=unit.directory)
                ingest(self.report, parse_diagnostics(result["output"], self.source))
                self.checkpoint()

    def run(self):
        self.output.mkdir(parents=True)
        self.report["limitations"] = [
            "Agent semantic review remains unfinished; this is a deterministic CMake investigation.",
            "Trusted code executes from a copy, with no credential/network sandbox guarantee.",
            "Storage is checked between stages; there is no aggregate hard disk quota.",
            "Clean tests and analysis do not prove correctness.",
        ]
        try:
            self.report["resources"] = self.boundary.establish()
            self.manifest = snapshot(self.target, self.source, self.config.disk_bytes)
            self.report["source_snapshot"] = self.manifest
            self.checkpoint()
            self.workflow()
        except (OSError, ValueError, EnforcementUnavailable) as exc:
            self.report["pipeline"]["status"] = "blocked"
            self.report["limitations"].append(str(exc))
        finally:
            if self.manifest:
                self.report["target_unchanged"] = unchanged(self.target, self.manifest)
            self.sync_coverage()
            self.checkpoint()
        return self.report

    def workflow(self):
        for executable in [
            "cmake",
            "ctest",
            "clang",
            "clang++",
            *(["clang-tidy"] if "clang-tidy" in self.tools else []),
        ]:
            if not shutil.which(executable):
                raise EnforcementUnavailable(f"missing required tool: {executable}")
        self.report["tool_versions"] = {}
        for tool in ["cmake", "ctest", "clang++"]:
            version = self.execute(tool + ":version", [tool, "--version"])
            self.report["tool_versions"][tool] = version["output"].splitlines()[:1]
        baseline = self.output / "workspace" / "baseline"
        if not self.configure(baseline):
            self.report["pipeline"]["status"] = "baseline-configure-failed"
            return
        tests = self.build_and_test(baseline)
        if tests is None:
            self.report["pipeline"]["status"] = "baseline-build-or-test-blocked"
            return
        self.static_analysis(baseline)
        if self.sanitizers:
            instrumented = self.output / "workspace" / "sanitizers"
            if self.configure(instrumented, True):
                self.build_and_test(instrumented, True)
        stages = self.report["pipeline"]["stages"]
        incomplete = any(
            stage["status"] in {"blocked", "timeout"}
            or (stage["status"] == "failed" and stage.get("kind") != "test")
            for stage in stages
        )
        failures = any(
            suite["counts"]["failed"]
            for suite in self.report.get("test_suites", {}).values()
        )
        self.report["pipeline"]["status"] = (
            "partial"
            if incomplete
            else ("completed-with-test-failures" if failures else "completed")
        )

    def block(self, name, reason):
        self.report["pipeline"]["stages"].append(
            {"name": name, "status": "blocked", "reason": reason}
        )
        self.report["limitations"].append(f"{name}: {reason}")

    def sync_coverage(self):
        suite = self.report.get("test_suites", {}).get("baseline")
        for task in self.report["tasks"]:
            if task["id"] == "baseline":
                task["state"] = (
                    suite.get("coverage_status", "blocked") if suite else "blocked"
                )
                task["note"] = (
                    f"Recorded existing-test outcomes: {suite['counts']}; semantic review remains separate."
                    if suite
                    else "Baseline prerequisites or result collection were blocked; see pipeline stages."
                )
        if self.manifest and not self.report.get("target_unchanged", True):
            self.report["pipeline"]["status"] = "partial"
            self.report["limitations"].append(
                "Target changed during investigation; revision reconciliation is required."
            )
