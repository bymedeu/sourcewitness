import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import sourcewitness
from sourcewitness.cli import main
from sourcewitness.reporting import scan_markdown
from sourcewitness.scan import create


def write_database(root: Path, files):
    records = [
        {
            "directory": str(root),
            "file": str(root / name),
            "command": f"clang++ -c {name}",
        }
        for name in files
    ]
    (root / "compile_commands.json").write_text(json.dumps(records), encoding="utf-8")


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve() / "target"
        self.output = Path(self.temporary.name).resolve() / "scan-out"
        self.root.mkdir()
        (self.root / "a.cc").write_text("int a() { return 0; }\n")
        (self.root / "b.hpp").write_text("int b();\n")

    def scan(self, *extra):
        argv = ["scan", str(self.root), "--output", str(self.output), *extra]
        with contextlib.redirect_stdout(io.StringIO()) as captured:
            code = main(argv)
        return code, captured.getvalue()

    def read_report(self):
        return json.loads((self.output / "scan.json").read_text())

    def test_complete_scan_with_detected_database(self):
        write_database(self.root, ["a.cc"])
        code, stdout = self.scan()
        self.assertEqual(code, 0)
        report = self.read_report()
        self.assertEqual(report["status"], "complete")
        self.assertEqual(
            report["compile_databases"]["detected"], ["compile_commands.json"]
        )
        self.assertEqual(
            report["compile_databases"]["rated"], ["compile_commands.json"]
        )
        self.assertEqual(report["rating"]["rating"], 100)
        self.assertEqual(report["rating"]["matched_files"], ["a.cc"])
        self.assertEqual(
            json.loads(stdout),
            {"status": "complete", "scan": str(self.output / "scan.json")},
        )
        text = (self.output / "scan.md").read_text()
        self.assertIn("Rating: 100/100", text)
        self.assertIn("compile_commands.json", text)

    def test_scan_without_database_is_unrated(self):
        code, _ = self.scan()
        self.assertEqual(code, 0)
        report = self.read_report()
        self.assertIsNone(report["rating"])
        self.assertTrue(
            any("No compile database" in item for item in report["limitations"])
        )
        self.assertIn(
            "Unrated: no compile-database files were rated (see limitations).",
            (self.output / "scan.md").read_text(),
        )

    def test_empty_database_renders_unrated(self):
        (self.root / "compile_commands.json").write_text("[]", encoding="utf-8")
        code, _ = self.scan()
        self.assertEqual(code, 0)
        report = self.read_report()
        self.assertIsNotNone(report["rating"])
        self.assertIsNone(report["rating"]["rating"])
        text = (self.output / "scan.md").read_text()
        self.assertIn(
            "Unrated: no compile-database files were rated (see limitations).", text
        )
        self.assertNotIn("None/100", text)

    def test_explicit_database_overrides_detection(self):
        other = Path(self.temporary.name).resolve() / "elsewhere"
        other.mkdir()
        write_database(other, [str(self.root / "a.cc")])
        (self.root / "compile_commands.json").write_text("[]", encoding="utf-8")
        code, _ = self.scan("--compile-db", str(other / "compile_commands.json"))
        self.assertEqual(code, 0)
        report = self.read_report()
        self.assertEqual(
            report["compile_databases"]["detected"], ["compile_commands.json"]
        )
        self.assertEqual(
            report["compile_databases"]["rated"],
            [(other / "compile_commands.json").as_posix()],
        )
        self.assertEqual(report["rating"]["rating"], 100)

    def test_truncated_scan_is_partial(self):
        (self.root / "c.cc").write_text("int c() { return 0; }\n")
        code, _ = self.scan("--limit", "2")
        self.assertEqual(code, 3)
        report = self.read_report()
        self.assertEqual(report["status"], "partial")
        self.assertTrue(report["repository"]["truncated"])

    def test_regular_file_target_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(
                main(["scan", str(self.root / "a.cc"), "--output", str(self.output)]), 2
            )

    def test_traversal_failure_produces_partial_report(self):
        import os
        from unittest.mock import patch

        original = os.walk

        def failed_walk(root, **kwargs):
            kwargs["onerror"](
                PermissionError(13, "Access denied", str(self.root / "blocked"))
            )
            yield from original(root, **kwargs)

        with patch("sourcewitness.discovery.os.walk", side_effect=failed_walk):
            code, _ = self.scan()
        self.assertEqual(code, 3)
        report = self.read_report()
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["repository"]["errors"][0]["path"], "blocked")
        self.assertTrue(any("failures" in item for item in report["limitations"]))

    def test_nonpositive_limit_rejected(self):
        for limit in ("0", "-3"):
            with (
                contextlib.redirect_stderr(io.StringIO()),
                self.subTest(limit=limit),
            ):
                self.assertEqual(
                    main(
                        [
                            "scan",
                            str(self.root),
                            "--output",
                            str(self.output),
                            "--limit",
                            limit,
                        ]
                    ),
                    2,
                )
        with self.assertRaises(ValueError):
            create(self.root, limit=0)

    def test_missing_explicit_database_fails_closed(self):
        with contextlib.redirect_stderr(io.StringIO()):
            code = main(
                [
                    "scan",
                    str(self.root),
                    "--output",
                    str(self.output),
                    "--compile-db",
                    str(self.root / "absent.json"),
                ]
            )
        self.assertEqual(code, 2)

    def test_output_inside_target_rejected(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(
                main(["scan", temp, "--output", str(Path(temp) / "output")]), 2
            )

    def test_scan_is_deterministic_and_read_only(self):
        write_database(self.root, ["a.cc"])
        first = create(self.root)
        snapshot = first["target"]["snapshot"]
        second = create(self.root)
        self.assertEqual(first["target"]["snapshot"], second["target"]["snapshot"])
        self.assertEqual(first["rating"], second["rating"])
        text = scan_markdown(first)
        self.assertIn(snapshot, text)
        self.assertIn("Limitations", text)

    def test_toolkit_version_tracks_package_version(self):
        write_database(self.root, ["a.cc"])
        self.assertEqual(
            create(self.root)["toolkit_version"], sourcewitness.__version__
        )

    def test_non_cp1252_paths_render_in_markdown(self):
        (self.root / "组件.cpp").write_text("int w() { return 0; }\n")
        write_database(self.root, ["a.cc"])
        code, _ = self.scan()
        self.assertEqual(code, 0)
        text = (self.output / "scan.md").read_text(encoding="utf-8")
        self.assertIn("组件.cpp", text)


if __name__ == "__main__":
    unittest.main()
