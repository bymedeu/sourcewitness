import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sourcewitness.cli import main


class PlanningTests(unittest.TestCase):
    def invoke_plan(self, workflow, extra=(), source_only=False, cmake=True):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            target = work / "target"
            target.mkdir()
            (target / "main.cpp").write_text("int main() { return 0; }\n")
            if cmake:
                (target / "CMakeLists.txt").write_text("project(test)\n")
            config = work / "config.toml"
            config.write_text(
                'execution="source-only"\n'
                if source_only
                else 'execution="tool-assisted"\n'
            )
            with (
                contextlib.redirect_stdout(io.StringIO()),
                patch("sourcewitness.cli.investigate_tools") as tools,
                patch("sourcewitness.cmake_audit.CMakeAudit.run") as cmake_run,
                patch("sourcewitness.execution.Boundary.establish") as boundary,
                patch("sourcewitness.execution.run_trusted") as runner,
            ):
                code = main(
                    [
                        "plan",
                        str(target),
                        "--output",
                        str(work / "out"),
                        "--config",
                        str(config),
                        "--workflow",
                        workflow,
                        *extra,
                    ]
                )
            self.assertEqual(code, 3)
            for operation in (tools, cmake_run, boundary, runner):
                operation.assert_not_called()
            self.assertFalse((work / "out/workspace").exists())
            self.assertIn(
                "Proposed execution (not started)", (work / "out/audit.md").read_text()
            )
            report = json.loads((work / "out/audit.json").read_text())
            self.assertFalse(report["executions"])
            self.assertEqual(report["config"]["depth"], "deep")
            self.assertFalse(report["execution_plan"]["executed"])
            return report["execution_plan"]

    def test_inventory_tools_are_planned_without_execution(self):
        plan = self.invoke_plan(
            "inventory",
            ["--tool", "cppcheck", "--trust-target", "--cgroup-parent", "/nonexistent"],
        )
        self.assertEqual(plan["tools"], ["cppcheck"])
        self.assertEqual(plan["steps"][0]["id"], "selected-source-analysis")

    def test_instrumented_cmake_is_planned_without_execution_or_trust(self):
        plan = self.invoke_plan("cmake", ["--sanitizers", "--tool", "warnings"])
        self.assertTrue(plan["sanitizers"])
        self.assertEqual(plan["tools"], ["warnings"])
        self.assertIn("instrumented-build", [step["id"] for step in plan["steps"]])
        self.assertTrue(
            all(step["state"] == "not-investigated" for step in plan["steps"])
        )

    def test_source_only_and_missing_cmake_are_explicit_blockers(self):
        plan = self.invoke_plan("cmake", source_only=True, cmake=False)
        self.assertEqual(plan["tools"], ["clang-analyzer"])
        self.assertEqual(len(plan["blockers"]), 2)

    def test_invalid_workflow_instrumentation_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(
                main(["plan", ".", "--output", "/tmp/sw-unused-plan", "--sanitizers"]),
                2,
            )
