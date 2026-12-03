import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from sourcewitness.adapters import command, parse_diagnostics
from sourcewitness.audit import create, ingest, save
from sourcewitness.cli import main
from sourcewitness.config import Config, load
from sourcewitness.discovery import discover
from sourcewitness.evaluation import score
from sourcewitness.execution import Boundary, EnforcementUnavailable
from sourcewitness.findings import deduplicate, normalize
from sourcewitness.reporting import issue_preview, markdown, sarif


def candidate(**changes):
    return {
        "title": "Invalid transition",
        "category": "correctness",
        "root_cause": "state committed before validation",
        "description": "A rejected input leaves the object changed.",
        "path": "src/state.cpp",
        **changes,
    }


class CoreTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(Config().depth, "deep")
        self.assertEqual(Config().modification_policy, "audit-only")

    def test_invalid_config(self):
        for kwargs in [
            {"cpu_max_percent": 81},
            {"cpu_max_percent": float("nan")},
            {"compile_jobs": True},
            {"cpu_max_percent": 50},
            {"objectives": "all"},
            {"depth": "fast"},
            {"wall_seconds": 0},
        ]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Config(**kwargs)

    def test_unknown_field(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.toml"
            path.write_text('depht = "quick"')
            with self.assertRaisesRegex(ValueError, "unknown"):
                load(path)

    def test_inventory_and_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "CMakeLists.txt").write_text("project(example)")
            (root / "a.cpp").write_text("int main() {}")
            try:
                (root / "secret").symlink_to("/etc/passwd")
            except OSError as exc:
                # Some hosts (notably Windows without Developer Mode) refuse
                # symlink creation; record the untested path instead of failing.
                self.skipTest(f"symlink creation unavailable: {exc}")
            result = discover(root)
            self.assertEqual(result["cpp_files"], 1)
            self.assertEqual(result["build_systems"], ["cmake"])
            self.assertIn("secret", result["skipped"])
            self.assertEqual(result["snapshot"], discover(root)["snapshot"])
            self.assertTrue(discover(root, limit=1)["truncated"])

    def test_fingerprint_ignores_line_motion(self):
        self.assertEqual(
            normalize(candidate(line=2))["fingerprint"],
            normalize(candidate(line=7))["fingerprint"],
        )

    def test_verified_needs_evidence(self):
        with self.assertRaises(ValueError):
            normalize(candidate(verification_status="reproduced"))

    def test_paths_and_lines(self):
        for path in ["../secret", "/etc/passwd", "C:/secret", "src\\bad.cpp"]:
            with self.assertRaises(ValueError):
                normalize(candidate(path=path))
        with self.assertRaises(ValueError):
            normalize(candidate(line=0))

    def test_deduplication(self):
        result = deduplicate(
            [
                candidate(line=2),
                candidate(line=5),
                candidate(root_cause="different repair"),
            ]
        )
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["related_locations"][0]["line"], 5)

    def test_verification_can_promote_existing_candidate(self):
        result = deduplicate(
            [
                candidate(),
                candidate(
                    verification_status="reproduced", evidence=["actual failure"]
                ),
            ]
        )
        self.assertEqual(result[0]["verification_status"], "reproduced")
        self.assertEqual(
            result[0]["verification_history"][0]["verification_status"],
            "requires-investigation",
        )

    def test_evidence_has_schema_type(self):
        with self.assertRaises(ValueError):
            normalize(candidate(evidence="not-an-array"))

    def test_diagnostics_not_auto_verified(self):
        result = parse_diagnostics(
            "/tmp/project/a.cpp:8:2: warning: invalid access\n/tmp/project/a.cpp:9:3: note: caller\n/etc/other.cpp:1:1: warning: outside",
            Path("/tmp/project"),
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["verification_status"], "requires-investigation")
        self.assertEqual(result[0]["path"], "a.cpp")

    def test_commands_not_shell_strings(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "a;echo.cpp"
            source.write_text("int main() {}")
            for tool in ["warnings", "clang-analyzer", "clang-tidy", "cppcheck"]:
                self.assertIn(str(source.resolve()), command(tool, source))
            with self.assertRaises(ValueError):
                command("mull", source)

    def test_plan_depths_differ(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            reports = [
                create(root, Config(depth=d))
                for d in ["quick", "standard", "deep", "exhaustive"]
            ]
            self.assertEqual(len({len(r["tasks"]) for r in reports}), 4)
            self.assertTrue(all(r["status"] == "partial" for r in reports))

    def test_audit_no_target_writes(self):
        with tempfile.TemporaryDirectory() as temp:
            root, output = Path(temp) / "target", Path(temp) / "report"
            root.mkdir()
            (root / "a.cpp").write_text("int main() {}")
            before = discover(root)["snapshot"]
            with contextlib.redirect_stdout(io.StringIO()):
                code = main(["audit", str(root), "--output", str(output)])
            self.assertEqual(code, 3)
            self.assertEqual(discover(root)["snapshot"], before)
            self.assertTrue((output / "audit.sarif").is_file())
            self.assertEqual(
                json.loads((output / "audit.json").read_text())["status"], "partial"
            )

    def test_output_inside_target_rejected(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(
                main(["audit", temp, "--output", str(Path(temp) / "output")]), 2
            )

    def test_reports_keep_candidates_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            report = ingest(create(Path(temp), Config()), [candidate()])
            text = markdown(report)
            self.assertIn("## Verified findings\n\nNone recorded.", text)
            self.assertEqual(sarif(report)["runs"][0]["results"][0]["level"], "note")
            self.assertEqual(issue_preview(report, "example/repo"), [])
            with self.assertRaises(ValueError):
                issue_preview(report, "--bad")

    def test_issue_preview_fingerprint(self):
        with tempfile.TemporaryDirectory() as temp:
            report = ingest(
                create(Path(temp), Config()),
                [
                    candidate(
                        severity="high",
                        verification_status="reproduced",
                        evidence=["reproducer fails"],
                    )
                ],
            )
            self.assertIn(
                "<!-- sourcewitness:", issue_preview(report, "example/repo")[0]["body"]
            )
            save(report, Path(temp) / "output")

    def test_evaluation_duplicates_not_extra_true_positives(self):
        result = score(["a", "b"], ["one", "two", "three"], {"one": "a", "two": "a"})
        self.assertEqual(result["true_positives"], 1)
        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["false_negatives"], 1)
        self.assertEqual(result["precision"], 0.5)

    def test_evaluation_rejects_bad_adjudication(self):
        with self.assertRaises(ValueError):
            score(["a"], ["one"], {"one": "not-known"})
        self.assertIsNone(score([], [], {})["recall"])

    def test_fake_cgroup_cannot_authorize_execution(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            self.assertRaises(EnforcementUnavailable),
        ):
            Boundary(Path(temp))


if __name__ == "__main__":
    unittest.main()
