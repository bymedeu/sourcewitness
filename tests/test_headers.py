import json
import os
import tempfile
import unittest
from pathlib import Path

from sourcewitness.compdb import load
from sourcewitness.headers import _include_arguments, approximate
from sourcewitness.rating import rate


def make_tree(root: Path, names):
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("// fixture\n", encoding="utf-8")


class IncludeArgumentTests(unittest.TestCase):
    def test_joined_and_separated_forms(self):
        argv = [
            "clang++",
            "-Iinclude",
            "-I",
            "other",
            "-isystem/usr/include",
            "-isystem",
            "sys2",
            "-iquotequote",
            "/Imsvc",
            "/I",
            "msvc2",
            "-c",
            "src/a.cc",
        ]
        self.assertEqual(
            _include_arguments(argv),
            [
                "include",
                "other",
                "/usr/include",
                "sys2",
                "quote",
                "msvc",
                "msvc2",
            ],
        )

    def test_trailing_flag_without_value_is_ignored(self):
        self.assertEqual(_include_arguments(["clang++", "-I"]), [])


class HeaderApproximationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        make_tree(self.root, ["src/a.cc", "include/util.hpp", "orphan/lost.hpp"])
        self.inventory = {
            "files": [
                {
                    "path": "src/a.cc",
                    "size": 12,
                    "cpp": True,
                    "language": "cc",
                    "role": "translation-unit",
                },
                {
                    "path": "include/util.hpp",
                    "size": 12,
                    "cpp": True,
                    "language": "hpp",
                    "role": "header",
                },
                {
                    "path": "orphan/lost.hpp",
                    "size": 12,
                    "cpp": True,
                    "language": "hpp",
                    "role": "header",
                },
            ],
            "translation_units": 1,
            "excluded_directories": [],
        }

    def database(self, records):
        path = self.root / "compile_commands.json"
        path.write_text(json.dumps(records), encoding="utf-8")
        return load(path)

    def entry(self, arguments):
        return {"directory": str(self.root), "file": "src/a.cc", "arguments": arguments}

    def test_reachable_via_recorded_include_path(self):
        database = self.database(
            [self.entry(["clang++", "-Iinclude", "-c", "src/a.cc"])]
        )
        result = approximate(self.inventory, database, self.root)
        self.assertTrue(result["approximation"])
        self.assertEqual(result["headers_total"], 2)
        self.assertEqual(result["headers_reachable"], 1)
        self.assertEqual(result["headers_unreachable"], ["orphan/lost.hpp"])
        self.assertEqual(result["fraction"], 0.5)
        self.assertIn("include", result["include_directories"]["under_root"])
        self.assertEqual(result["include_directories"]["external"], [])

    def test_includer_directory_counts_as_include_path(self):
        make_tree(self.root, ["src/peer.hpp"])
        self.inventory["files"].append(
            {
                "path": "src/peer.hpp",
                "size": 12,
                "cpp": True,
                "language": "hpp",
                "role": "header",
            }
        )
        database = self.database([self.entry(["clang++", "-c", "src/a.cc"])])
        result = approximate(self.inventory, database, self.root)
        self.assertEqual(result["headers_reachable"], 1)
        self.assertEqual(
            result["headers_unreachable"],
            ["include/util.hpp", "orphan/lost.hpp"],
        )
        self.assertIn("src", result["include_directories"]["under_root"])

    def test_external_include_directories_reported_not_applied(self):
        with tempfile.TemporaryDirectory() as other:
            other_root = Path(other).resolve()
            make_tree(other_root, ["ext/e.hpp"])
            database = self.database(
                [self.entry(["clang++", "-I", str(other_root), "-c", "src/a.cc"])]
            )
            result = approximate(self.inventory, database, self.root)
        external = str(other_root).replace(os.sep, "/")
        self.assertIn(external, result["include_directories"]["external"])
        self.assertEqual(result["headers_reachable"], 0)
        self.assertEqual(result["headers_total"], 2)

    def test_no_headers_reports_null_fraction(self):
        self.inventory["files"] = [self.inventory["files"][0]]
        database = self.database(
            [self.entry(["clang++", "-Iinclude", "-c", "src/a.cc"])]
        )
        result = approximate(self.inventory, database, self.root)
        self.assertEqual(result["headers_total"], 0)
        self.assertIsNone(result["fraction"])
        self.assertEqual(len(result["limitations"]), 3)

    def test_rate_includes_header_coverage(self):
        database = self.database(
            [self.entry(["clang++", "-Iinclude", "-c", "src/a.cc"])]
        )
        result = rate(self.inventory, database, self.root)
        self.assertEqual(result["header_coverage"]["headers_reachable"], 1)
        self.assertEqual(result["rating"], 100)
        self.assertTrue(
            any("approximated separately" in item for item in result["limitations"])
        )


if __name__ == "__main__":
    unittest.main()
