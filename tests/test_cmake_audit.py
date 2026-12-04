import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sourcewitness.cmake_audit import CMakeAudit
from sourcewitness.config import Config


class DummyBoundary:
    def establish(self):
        return {"backend": "unit-test-double", "hard_limit_verified": False}


class CMakeAuditTests(unittest.TestCase):
    def test_requires_execution_opt_in(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            with self.assertRaisesRegex(ValueError, "execution requires"):
                CMakeAudit(target, root / "out", Config(), DummyBoundary(), [])

    def test_does_not_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, "must be new"):
                CMakeAudit(
                    root, root, Config(execution="tool-assisted"), DummyBoundary(), []
                )

    def test_snapshot_failure_leaves_partial_checkpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            (target / "CMakeLists.txt").write_text("project(large)")
            audit = CMakeAudit(
                target,
                root / "out",
                Config(execution="tool-assisted", disk_bytes=1),
                DummyBoundary(),
                [],
            )
            result = audit.run()
            self.assertEqual(result["pipeline"]["status"], "blocked")
            state = json.loads((root / "out/audit.json").read_text())
            self.assertEqual(state["status"], "partial")
            self.assertIn("budget", state["limitations"][-1])
            self.assertTrue((root / "out/audit.md").is_file())

    def test_unavailable_boundary_leaves_a_blocked_report(self):
        from sourcewitness.execution import EnforcementUnavailable

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            (target / "CMakeLists.txt").write_text("project(test)")
            boundary = DummyBoundary()
            with patch.object(
                boundary,
                "establish",
                side_effect=EnforcementUnavailable("no delegation"),
            ):
                report = CMakeAudit(
                    target,
                    root / "out",
                    Config(execution="tool-assisted"),
                    boundary,
                    [],
                ).run()
            self.assertEqual(report["pipeline"]["status"], "blocked")
            self.assertTrue((root / "out/audit.json").is_file())
            self.assertFalse((root / "out/workspace/source").exists())

    def test_no_root_cmake_is_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, "CMakeLists"):
                CMakeAudit(
                    root,
                    root.parent / "unused-audit",
                    Config(execution="tool-assisted"),
                    DummyBoundary(),
                    [],
                )

    def test_memory_limit_failure_has_a_reported_stage_reason(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            (target / "CMakeLists.txt").write_text("project(test)")
            audit = CMakeAudit(
                target,
                root / "out",
                Config(execution="tool-assisted"),
                DummyBoundary(),
                [],
            )
            outcome = {
                "status": "failed",
                "returncode": 0,
                "termination_reason": "cgroup-oom-kill",
                "output_truncated": False,
                "enforcement": DummyBoundary().establish(),
            }
            with patch("sourcewitness.cmake_audit.run_trusted", return_value=outcome):
                audit.execute("baseline:build", ["cmake", "--build", "."])
            self.assertIn(
                "memory limit", audit.report["pipeline"]["stages"][-1]["reason"]
            )
            self.assertIn("memory limit", (root / "out/audit.md").read_text())

    def test_failed_configuration_is_checkpointed_without_test_claims(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "target"
            target.mkdir()
            (target / "CMakeLists.txt").write_text("invalid cmake content")
            audit = CMakeAudit(
                target,
                root / "out",
                Config(execution="tool-assisted"),
                DummyBoundary(),
                [],
            )

            def simulated_command(argv, boundary, **kwargs):
                failed = "-S" in argv
                return {
                    "argv": argv,
                    "returncode": 1 if failed else 0,
                    "status": "failed" if failed else "completed",
                    "output": "configuration failed" if failed else "test tool version",
                    "output_truncated": False,
                    "enforcement": boundary.establish(),
                }

            with (
                patch(
                    "sourcewitness.cmake_audit.shutil.which", return_value="test-tool"
                ),
                patch(
                    "sourcewitness.cmake_audit.run_trusted",
                    side_effect=simulated_command,
                ),
            ):
                result = audit.run()
            self.assertEqual(result["pipeline"]["status"], "baseline-configure-failed")
            self.assertNotIn("test_suites", result)
            self.assertTrue(result["target_unchanged"])
            self.assertEqual(
                json.loads((root / "out/audit.json").read_text())["pipeline"]["status"],
                "baseline-configure-failed",
            )


class StageOutcomeTests(unittest.TestCase):
    def run_scenario(
        self, xml, test_status="completed", instrumented_configure_fails=False
    ):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        target = root / "target"
        target.mkdir()
        (target / "CMakeLists.txt").write_text("project(test)")
        (target / "a.cpp").write_text("int a();")
        audit = CMakeAudit(
            target,
            root / "out",
            Config(execution="tool-assisted"),
            DummyBoundary(),
            ["clang-analyzer"],
            instrumented_configure_fails,
        )

        def command_result(argv, boundary, **kwargs):
            status = "completed"
            if "-B" in argv:
                build = Path(argv[argv.index("-B") + 1])
                build.mkdir(parents=True, exist_ok=True)
                reply = build / ".cmake/api/v1/reply"
                reply.mkdir(parents=True)
                (reply / "index-test.json").write_text(
                    json.dumps(
                        {
                            "reply": {
                                "client-sourcewitness": {
                                    "codemodel-v2": {"jsonFile": "model.json"}
                                }
                            }
                        }
                    )
                )
                (reply / "model.json").write_text(
                    json.dumps(
                        {
                            "kind": "codemodel",
                            "version": {"major": 2, "minor": 0},
                            "paths": {"source": str(audit.source), "build": str(build)},
                            "configurations": [{"name": "Debug", "targets": []}],
                        }
                    )
                )
                if build.name == "sanitizers" and instrumented_configure_fails:
                    status = "failed"
                else:
                    (build / "compile_commands.json").write_text(
                        json.dumps(
                            [
                                {
                                    "directory": str(build),
                                    "file": str(audit.source / "a.cpp"),
                                    "arguments": [
                                        "clang++",
                                        "-c",
                                        str(audit.source / "a.cpp"),
                                    ],
                                }
                            ]
                        )
                    )
            if "--output-junit" in argv:
                Path(argv[argv.index("--output-junit") + 1]).write_text(xml)
                status = test_status
            return {
                "argv": argv,
                "returncode": 0 if status == "completed" else 1,
                "status": status,
                "output": "fixture tool",
                "output_truncated": False,
                "enforcement": boundary.establish(),
            }

        with (
            patch(
                "sourcewitness.cmake_audit.shutil.which", return_value="fixture-tool"
            ),
            patch("sourcewitness.cmake_audit.run_trusted", side_effect=command_result),
        ):
            return audit.run()

    def test_empty_suite_stays_partial_and_blocked(self):
        report = self.run_scenario("<testsuite/>", "failed")
        self.assertEqual(report["pipeline"]["status"], "partial")
        baseline = next(task for task in report["tasks"] if task["id"] == "baseline")
        self.assertEqual(baseline["state"], "blocked")
        self.assertTrue(report["test_suites"]["baseline"]["no_tests"])

    def test_missing_map_is_blocked_without_hiding_executed_tests(self):
        with patch(
            "sourcewitness.cmake_audit.load_map",
            side_effect=ValueError("missing map fixture"),
        ):
            report = self.run_scenario(
                '<testsuite><testcase name="normal"/></testsuite>'
            )
        self.assertEqual(report["pipeline"]["status"], "partial")
        self.assertEqual(report["test_suites"]["baseline"]["counts"]["passed"], 1)
        self.assertTrue(
            any(
                stage["name"] == "baseline:build-map" and stage["status"] == "blocked"
                for stage in report["pipeline"]["stages"]
            )
        )

    def test_all_skipped_suite_does_not_establish_coverage(self):
        report = self.run_scenario(
            '<testsuite><testcase name="optional"><skipped/></testcase></testsuite>'
        )
        self.assertEqual(report["pipeline"]["status"], "partial")
        self.assertEqual(
            report["test_suites"]["baseline"]["coverage_status"], "blocked"
        )

    def test_failed_optional_configuration_is_partial(self):
        report = self.run_scenario(
            '<testsuite><testcase name="normal"/></testsuite>',
            instrumented_configure_fails=True,
        )
        self.assertEqual(report["pipeline"]["status"], "partial")
        self.assertTrue(
            any(
                stage["name"] == "sanitizers:configure" and stage["status"] == "failed"
                for stage in report["pipeline"]["stages"]
            )
        )

    def test_observed_failure_is_distinguished_from_blocked_work(self):
        report = self.run_scenario(
            '<testsuite><testcase name="regression"><failure/></testcase></testsuite>',
            "failed",
        )
        self.assertEqual(report["pipeline"]["status"], "completed-with-test-failures")
        self.assertEqual(report["test_suites"]["baseline"]["counts"]["failed"], 1)

    def test_timeout_remains_partial_with_a_partial_artifact(self):
        report = self.run_scenario(
            '<testsuite><testcase name="first"/></testsuite>', "timeout"
        )
        self.assertEqual(report["pipeline"]["status"], "partial")
        self.assertEqual(
            report["test_suites"]["baseline"]["coverage_status"], "partial"
        )
