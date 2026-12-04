import json
import os
import tempfile
import unittest
from pathlib import Path

from sourcewitness.compilation import (
    TranslationUnit,
    analysis_command,
    context_flags,
    load_database,
)
from sourcewitness.test_results import parse_junit, sanitizer_findings
from sourcewitness.workspace import snapshot, unchanged


class CompilationTests(unittest.TestCase):
    def test_preserves_context_removes_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "unit with spaces.cpp"
            source.touch()
            unit = TranslationUnit(
                source,
                root,
                (
                    "c++",
                    "-I",
                    "include path",
                    "-DLEVEL=7",
                    "-std=gnu++20",
                    "-g",
                    "-MD",
                    "-MF",
                    "unit.d",
                    "-o",
                    "unit.o",
                    "-c",
                    str(source),
                ),
            )
            self.assertEqual(
                context_flags(unit),
                ["-I", "include path", "-DLEVEL=7", "-std=gnu++20", "-g"],
            )
            argv = analysis_command(unit)
            self.assertIn("include path", argv)
            self.assertNotIn("unit.o", argv)
            self.assertEqual(argv[-1], str(source))

    def test_rejects_context_it_cannot_preserve(self):
        unit = TranslationUnit(
            Path("/tmp/a.cpp"), Path("/tmp"), ("clang++", "@compiler.rsp")
        )
        with self.assertRaisesRegex(ValueError, "unsupported"):
            context_flags(unit)

    def test_database_arguments_preferred(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.c"
            source.touch()
            database = root / "commands.json"
            database.write_text(
                json.dumps(
                    [
                        {
                            "directory": str(root),
                            "file": "a.c",
                            "arguments": ["cc", "-DTEST=1", "-c", "a.c"],
                            "command": "never execute me",
                        }
                    ]
                )
            )
            units = load_database(database, root)
            self.assertEqual(analysis_command(units[0])[0], "clang")
            self.assertEqual(context_flags(units[0]), ["-DTEST=1"])

    def test_shared_loader_resolves_relative_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "source").mkdir()
            (root / "source/a.cpp").write_text("int a();")
            path = root / "compile_commands.json"
            path.write_text(
                json.dumps(
                    [
                        {
                            "directory": "source",
                            "file": "a.cpp",
                            "arguments": ["clang++", "-c", "a.cpp"],
                            "command": "unused representation",
                        }
                    ]
                )
            )
            unit = load_database(path, root)[0]
            self.assertEqual(unit.directory, root / "source")
            self.assertEqual(unit.source, root / "source/a.cpp")

    def test_execution_refuses_ambiguous_configurations(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "a.cpp").write_text("int a();")
            entry = {
                "directory": str(root),
                "file": "a.cpp",
                "arguments": ["clang++", "-c", "a.cpp"],
            }
            path = root / "compile_commands.json"
            path.write_text(
                json.dumps(
                    [
                        entry,
                        dict(entry, arguments=["clang++", "-DOTHER=1", "-c", "a.cpp"]),
                    ]
                )
            )
            with self.assertRaisesRegex(ValueError, "configuration selection"):
                load_database(path, root)

    def test_database_rejects_external_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            workspace = root / "workspace"
            workspace.mkdir()
            (root / "a.cpp").touch()
            database = root / "commands.json"
            database.write_text(
                json.dumps(
                    [
                        {
                            "directory": str(root),
                            "file": "a.cpp",
                            "arguments": ["c++", "a.cpp"],
                        }
                    ]
                )
            )
            with self.assertRaises(ValueError):
                load_database(database, workspace)


class WorkspaceTests(unittest.TestCase):
    def test_file_additions_and_removals_invalidate_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            (source / "a.cpp").write_text("int a();")
            manifest = snapshot(source, root / "copy", 1024)
            (source / "b.cpp").write_text("int b();")
            self.assertFalse(unchanged(source, manifest))
            (source / "b.cpp").unlink()
            self.assertTrue(unchanged(source, manifest))
            (source / "a.cpp").unlink()
            self.assertFalse(unchanged(source, manifest))

    def test_same_content_link_retargeting_invalidates_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            for name in ("a.cpp", "b.cpp"):
                (source / name).write_text("identical")
            link = source / "selected.cpp"
            try:
                link.symlink_to("a.cpp")
            except OSError as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")
            manifest = snapshot(source, root / "copy", 1024)
            self.assertTrue(unchanged(source, manifest))
            link.unlink()
            link.symlink_to("b.cpp")
            self.assertFalse(unchanged(source, manifest))

    def test_size_change_is_detected_before_rehashing(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            (source / "a.cpp").write_text("old")
            manifest = snapshot(source, root / "copy", 1024)
            (source / "a.cpp").write_text("larger replacement")
            with patch("sourcewitness.workspace.digest") as digest:
                self.assertFalse(unchanged(source, manifest))
            digest.assert_not_called()

    def test_new_directory_link_is_not_treated_as_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            (source / "subdir").mkdir(parents=True)
            manifest = snapshot(source, root / "copy", 1024)
            try:
                (source / "alias").symlink_to("subdir", target_is_directory=True)
            except OSError as exc:
                self.skipTest(f"symlink creation unavailable: {exc}")
            self.assertFalse(unchanged(source, manifest))

    def test_integrity_scope_excludes_documented_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            (source / "a.cpp").write_text("original")
            manifest = snapshot(source, root / "copy", 1024)
            (source / "build").mkdir()
            (source / "build/generated.cpp").write_text("excluded")
            self.assertTrue(unchanged(source, manifest))

    def test_integrity_traversal_failure_is_not_unchanged(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            manifest = snapshot(source, root / "copy", 1024)
            with patch(
                "sourcewitness.workspace.os.walk",
                side_effect=PermissionError("unreadable"),
            ):
                self.assertFalse(unchanged(source, manifest))

    def test_copy_and_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            (source / "a.cpp").write_text("hello")
            manifest = snapshot(source, root / "copy", 100)
            self.assertEqual((root / "copy/a.cpp").read_text(), "hello")
            self.assertTrue(unchanged(source, manifest))
            (source / "a.cpp").write_text("changed")
            self.assertFalse(unchanged(source, manifest))

    @unittest.skipUnless(os.name == "posix", "POSIX executable permissions")
    def test_snapshot_preserves_executable_mode_and_detects_mode_change(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            source.mkdir()
            script = source / "check.sh"
            script.write_text("#!/bin/sh\nexit 0\n")
            script.chmod(0o755)
            manifest = snapshot(source, root / "copy", 1024)
            self.assertEqual((root / "copy/check.sh").stat().st_mode & 0o777, 0o755)
            script.chmod(0o644)
            self.assertFalse(unchanged(source, manifest))

    def test_snapshot_stops_on_traversal_failure(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            source.mkdir()

            def failed_walk(directory, **kwargs):
                kwargs["onerror"](
                    PermissionError(13, "denied", str(source / "blocked"))
                )
                return iter(())

            with (
                patch("sourcewitness.workspace.os.walk", side_effect=failed_walk),
                self.assertRaises(PermissionError),
            ):
                snapshot(source, root / "copy", 1024)

    def test_snapshot_budget_and_external_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "target"
            source.mkdir()
            (source / "a").write_text("too large")
            with self.assertRaisesRegex(ValueError, "budget"):
                snapshot(source, root / "copy", 1)
            (source / "a").unlink()
            (root / "outside").write_text("private")
            (source / "link").symlink_to(root / "outside")
            with self.assertRaisesRegex(ValueError, "external"):
                snapshot(source, root / "copy2", 100)


class TestArtifactTests(unittest.TestCase):
    def test_no_tests_not_success(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "results.xml"
            path.write_text('<testsuite tests="0"/>')
            self.assertTrue(parse_junit(path, Path(temp))["no_tests"])

    def test_failures_and_sanitizer_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp).resolve()
            path = source / "results.xml"
            path.write_text(
                f'<testsuite><testcase name="packet"><failure/><system-out>ERROR: AddressSanitizer: heap-buffer-overflow on address 0x123\n at {source}/parse.cpp:12:3</system-out></testcase><testcase name="skip"><skipped/></testcase></testsuite>'
            )
            results = parse_junit(path, source)
            self.assertEqual(
                results["counts"], {"passed": 0, "failed": 1, "skipped": 1}
            )
            finding = sanitizer_findings(results, source)[0]
            self.assertEqual(finding["path"], "parse.cpp")
            self.assertEqual(finding["verification_status"], "reproduced")

    def test_entity_input_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.xml"
            path.write_text('<!DOCTYPE x [<!ENTITY x "test">]><testsuite/>')
            with self.assertRaises(ValueError):
                parse_junit(path, Path(temp))
