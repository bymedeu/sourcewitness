import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sourcewitness.compdb import load
from sourcewitness.rating import rate


def make_tree(root: Path, names):
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("// fixture\n")


def inventory(paths):
    files, translation_units = [], 0
    for rel, role in paths:
        suffix = Path(rel).suffix
        files.append(
            {
                "path": rel,
                "size": 12,
                "cpp": suffix in {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx"},
                "language": suffix.lstrip(".").lower(),
                "role": role,
            }
        )
        translation_units += role == "translation-unit"
    return {
        "files": files,
        "translation_units": translation_units,
        "excluded_directories": [],
    }


def database(root: Path, entries):
    records = []
    for entry in entries:
        if isinstance(entry, str):
            file, directory = entry, None
        else:
            file, directory = entry
        record = {"command": "clang++ -c placeholder"}
        record["file"] = file
        record["directory"] = str(root) if directory is None else directory
        records.append(record)
    path = root / "compile_commands.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return load(path)


SOURCE_TREE = [
    ("a.cc", "translation-unit"),
    ("b.cpp", "translation-unit"),
    ("c.hpp", "header"),
]


class RatingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        make_tree(self.root, [name for name, _ in SOURCE_TREE])
        self.inventory = inventory(SOURCE_TREE)

    def test_absolute_entries_all_matched(self):
        with tempfile.TemporaryDirectory() as other:
            database_file = Path(other) / "compile_commands.json"
            database_file.write_text(
                json.dumps(
                    [
                        {
                            "directory": str(self.root),
                            "file": str(self.root / "a.cc"),
                            "command": "clang++ -c a.cc",
                        },
                        {
                            "directory": str(self.root),
                            "file": str(self.root / "b.cpp"),
                            "command": "clang++ -c b.cpp",
                        },
                    ]
                )
            )
            result = rate(self.inventory, load(database_file), self.root)
        self.assertEqual(result["matched_files"], ["a.cc", "b.cpp"])
        self.assertEqual(result["missing_from_scan"], [])
        self.assertEqual(result["rating"], 100)
        self.assertEqual(result["coverage"]["fraction"], 1.0)
        self.assertEqual(
            result["inventory_translation_units"],
            {"total": 2, "with_compile_command": 2},
        )
        self.assertEqual(result["compile_database"]["unique_files"], 2)
        self.assertEqual(result["uncompiled_translation_units"], [])

    def test_relative_entry_joined_with_directory(self):
        result = rate(
            self.inventory,
            database(self.root, ["a.cc", "sub/../b.cpp"]),
            self.root,
        )
        self.assertEqual(result["matched_files"], ["a.cc", "b.cpp"])
        self.assertEqual(result["rating"], 100)

    def test_external_entries_reported_not_rated(self):
        with tempfile.TemporaryDirectory() as other:
            other_root = Path(other).resolve()
            make_tree(other_root, ["x.cc"])
            data = database(
                self.root,
                [
                    "a.cc",
                    (str(other_root / "x.cc"), str(other_root)),
                ],
            )
            result = rate(self.inventory, data, self.root)
        self.assertEqual(result["matched_files"], ["a.cc"])
        self.assertEqual(
            result["external_files"], [str(other_root / "x.cc").replace(os.sep, "/")]
        )
        self.assertEqual(result["compile_database"]["external_files"], 1)
        self.assertEqual(result["rating"], 100)
        self.assertTrue(
            any("outside the scan root" in item for item in result["limitations"])
        )

    def test_missing_file_lowers_rating(self):
        result = rate(
            self.inventory,
            database(self.root, ["a.cc", str(self.root / "d.cc")]),
            self.root,
        )
        self.assertEqual(result["matched_files"], ["a.cc"])
        self.assertEqual(result["missing_from_scan"], ["d.cc"])
        self.assertEqual(result["missing_in_excluded_trees"], [])
        self.assertEqual(result["coverage"]["fraction"], 0.5)
        self.assertEqual(result["rating"], 50)

    def test_missing_under_excluded_tree_does_not_lower_rating(self):
        data = database(self.root, ["a.cc", str(self.root / "gen" / "qrc_icons.cpp")])
        inventory = dict(self.inventory)
        inventory["excluded_directories"] = [
            {"path": "gen", "reason": "build-tree", "marker": "CMakeCache.txt"}
        ]
        result = rate(inventory, data, self.root)
        self.assertEqual(result["matched_files"], ["a.cc"])
        self.assertEqual(result["missing_from_scan"], [])
        self.assertEqual(result["missing_in_excluded_trees"], ["gen/qrc_icons.cpp"])
        self.assertEqual(result["coverage"]["compile_database_files"], 1)
        self.assertEqual(result["rating"], 100)
        self.assertTrue(
            any("excluded directories" in item for item in result["limitations"])
        )

    def test_alias_spellings_resolved_to_one_file(self):
        alias = str(self.root / "alias-a.cc")
        target = str(self.root / "a.cc")
        data = database(self.root, [target, alias])
        with mock.patch(
            "sourcewitness.rating._realpath",
            side_effect=lambda path: target if path == alias else path,
        ):
            result = rate(self.inventory, data, self.root)
        self.assertEqual(result["matched_files"], ["a.cc"])
        self.assertEqual(result["compile_database"]["unique_files"], 1)
        self.assertEqual(result["compile_database"]["alias_spells"], 1)
        self.assertEqual(result["rating"], 100)

    def test_uncompiled_translation_units_listed(self):
        result = rate(self.inventory, database(self.root, ["a.cc"]), self.root)
        self.assertEqual(result["uncompiled_translation_units"], ["b.cpp"])
        self.assertEqual(
            result["inventory_translation_units"]["with_compile_command"], 1
        )
        self.assertEqual(result["uncompiled_translation_units_by_directory"], {"": 1})
        self.assertEqual(result["database_top_level_directories"], [""])

    def test_unrated_when_no_files_under_root(self):
        with tempfile.TemporaryDirectory() as other:
            other_root = Path(other).resolve()
            make_tree(other_root, ["x.cc"])
            data = database(self.root, [(str(other_root / "x.cc"), str(other_root))])
            result = rate(self.inventory, data, self.root)
        self.assertIsNone(result["rating"])
        self.assertEqual(result["coverage"]["fraction"], 0.0)
        self.assertTrue(
            any("No compile database files" in item for item in result["limitations"])
        )

    def test_empty_database_is_unrated(self):
        result = rate(self.inventory, database(self.root, []), self.root)
        self.assertIsNone(result["rating"])
        self.assertEqual(result["compile_database"]["unique_files"], 0)

    def test_deterministic_output(self):
        data = database(self.root, ["a.cc", "sub/../b.cpp"])
        first = rate(self.inventory, data, self.root)
        second = rate(self.inventory, data, self.root)
        self.assertEqual(first, second)

    def test_inventory_validation(self):
        data = database(self.root, ["a.cc"])
        broken = [
            None,
            {},
            {"files": "no"},
            {"translation_units": 0},
            {"files": [], "translation_units": True},
            {"files": [{}], "translation_units": 0},
            {"files": [{"path": "", "role": "other"}], "translation_units": 0},
            {
                "files": [{"path": "a.cc", "role": "source"}],
                "translation_units": 1,
            },
            {
                "files": [
                    {"path": "a.cc", "role": "other"},
                    {"path": "a.cc", "role": "other"},
                ],
                "translation_units": 0,
            },
        ]
        for candidate in broken:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                rate(candidate, data, self.root)

    def test_database_validation(self):
        empty = {"files": [], "translation_units": 0}
        broken = [
            None,
            {},
            {"entries": []},
            {"entries": {}, "duplicates": "x"},
            {"entries": {"k": {}}, "duplicates": []},
            {"entries": {"k": {"directory": "d"}}, "duplicates": []},
            {"entries": {"k": {"file": "f"}}, "duplicates": []},
        ]
        for candidate in broken:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                rate(empty, candidate, self.root)


if __name__ == "__main__":
    unittest.main()
