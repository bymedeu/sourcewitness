import json
import os
import tempfile
import unittest
from pathlib import Path

from sourcewitness.compdb import _compile_parts, command_for, load, merge, tool_argv


def write(root, entries):
    path = root / "compile_commands.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return load(path)


class CompDbTests(unittest.TestCase):
    def test_arguments_form(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int main() {}")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": str(source),
                        "arguments": ["clang++", "-c", str(source)],
                    }
                ],
            )
            ((key, entry),) = database["entries"].items()
            self.assertEqual(key, str(source).replace(os.sep, "/"))
            self.assertEqual(entry["file"], str(source))
            self.assertEqual(entry["arguments"], ["clang++", "-c", str(source)])
            self.assertEqual(
                command_for(database, source), ["clang++", "-c", str(source)]
            )
            self.assertEqual(database["duplicates"], [])

    def test_arguments_take_precedence_over_command(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int a();")
            args = ["clang++", "-DFROM_ARRAY=1", "-c", "a.cpp"]
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "arguments": args,
                        "command": "clang++ -DDIFFERENT=1 -c a.cpp",
                    }
                ],
            )
            self.assertEqual(command_for(database, source), args)

    def test_command_string_form(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int main() {}")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "command": 'clang++ -DNAME="a b" -I"include dir" -c a.cpp -o a.o',
                    }
                ],
            )
            self.assertEqual(
                command_for(database, source),
                ["clang++", "-DNAME=a b", "-Iinclude dir", "-c", "a.cpp", "-o", "a.o"],
            )
            self.assertEqual(
                tool_argv(database, "warnings", source),
                [
                    "clang++",
                    "-fsyntax-only",
                    "-DNAME=a b",
                    "-Iinclude dir",
                    str(source),
                ],
            )

    def test_relative_file_resolved_against_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "src").mkdir()
            source = root / "src" / "a.cpp"
            source.write_text("int main() {}")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "src/a.cpp",
                        "command": "clang++ -c src/a.cpp",
                    }
                ],
            )
            ((key, entry),) = database["entries"].items()
            self.assertTrue(key.endswith("src/a.cpp"))
            self.assertEqual(entry["file"], "src/a.cpp")
            self.assertEqual(
                command_for(database, source), ["clang++", "-c", "src/a.cpp"]
            )
            database = write(
                root,
                [
                    {
                        "directory": str(root / "build"),
                        "file": "../src/a.cpp",
                        "command": "clang++ -c ../src/a.cpp",
                    }
                ],
            )
            self.assertEqual(
                command_for(database, source), ["clang++", "-c", "../src/a.cpp"]
            )

    def test_relative_working_directory_uses_database_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "source").mkdir()
            source = root / "source/a.cpp"
            source.write_text("int a();")
            database = write(
                root,
                [
                    {
                        "directory": "source",
                        "file": "a.cpp",
                        "arguments": ["clang++", "-c", "a.cpp"],
                    }
                ],
            )
            self.assertEqual(command_for(database, source), ["clang++", "-c", "a.cpp"])
            self.assertEqual(
                next(iter(database["entries"].values()))["directory"],
                str(root / "source"),
            )

    def test_duplicate_entries_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int main() {}")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "command": "clang++ -c a.cpp",
                    },
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "command": "g++ -c a.cpp",
                    },
                ],
            )
            ((key, entry),) = database["entries"].items()
            self.assertEqual(entry["arguments"], ["clang++", "-c", "a.cpp"])
            self.assertEqual(database["duplicates"], [key])
            self.assertEqual(command_for(database, source), ["clang++", "-c", "a.cpp"])

    def test_malformed_databases(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            good = {"directory": ".", "file": "a.cpp", "command": "clang++ -c a.cpp"}
            for entries in [
                [dict(good, command="")],
                [dict(good, command="   ")],
                ["not-an-object"],
                [{"directory": ".", "file": "a.cpp"}],
                [dict(good, arguments=[], command="clang++ -c a.cpp")],
                [{"file": "a.cpp", "command": "clang++ -c a.cpp"}],
                [{"directory": ".", "command": "clang++ -c a.cpp"}],
                [{"directory": 1, "file": "a.cpp", "command": "clang++ -c a.cpp"}],
                [{"directory": ".", "file": 1, "command": "clang++ -c a.cpp"}],
                [{"directory": ".", "file": "a.cpp", "arguments": "clang++ -c a.cpp"}],
                [{"directory": ".", "file": "a.cpp", "arguments": ["clang++", 1]}],
                [{"directory": ".", "file": "a.cpp", "arguments": []}],
                [{"directory": ".", "file": "a.cpp", "command": 'clang++ "unclosed'}],
            ]:
                with self.subTest(entries=entries), self.assertRaises(ValueError):
                    write(root, entries)
            path = root / "compile_commands.json"
            for text in ["{}", '"nope"', "{not json"]:
                path.write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    load(path)

    def test_command_for_lookup_hit_and_miss(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int main() {}")
            (root / "b.cpp").write_text("int main() {}")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "command": "clang++ -c a.cpp",
                    }
                ],
            )
            self.assertEqual(command_for(database, source), ["clang++", "-c", "a.cpp"])
            with self.assertRaisesRegex(ValueError, "no compile command recorded"):
                command_for(database, root / "b.cpp")
            with self.assertRaises(FileNotFoundError):
                command_for(database, root / "absent.cpp")
            with self.assertRaises(ValueError):
                command_for({"entries": None}, source)

    def test_tool_argv_reuses_recorded_flags(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int main() {}")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "arguments": [
                            "clang++",
                            "-I",
                            "include",
                            "-DNDEBUG",
                            "-std=c++17",
                            "-c",
                            "-o",
                            "build/a.o",
                            "a.cpp",
                        ],
                    }
                ],
            )
            resolved = str(source)
            self.assertEqual(
                tool_argv(database, "clang-tidy", source),
                [
                    "clang-tidy",
                    resolved,
                    "--",
                    "-I",
                    "include",
                    "-DNDEBUG",
                    "-std=c++17",
                ],
            )
            self.assertEqual(
                tool_argv(database, "clang-analyzer", source),
                [
                    "clang++",
                    "--analyze",
                    "-Xanalyzer",
                    "-analyzer-output=text",
                    "-o",
                    os.devnull,
                    "-I",
                    "include",
                    "-DNDEBUG",
                    "-std=c++17",
                    resolved,
                ],
            )
            self.assertEqual(
                tool_argv(database, "warnings", source),
                [
                    "clang++",
                    "-fsyntax-only",
                    "-I",
                    "include",
                    "-DNDEBUG",
                    "-std=c++17",
                    resolved,
                ],
            )
            with self.assertRaises(ValueError):
                tool_argv(database, "cppcheck", source)

    def test_compile_parts_helper(self):
        self.assertEqual(
            _compile_parts(
                [
                    "clang++",
                    "-I",
                    "inc",
                    "-DNDEBUG",
                    "-std=c++17",
                    "-o",
                    "a.o",
                    "-c",
                    "src/a.cpp",
                ]
            ),
            (["-I", "inc", "-DNDEBUG", "-std=c++17"], "src/a.cpp"),
        )
        self.assertEqual(_compile_parts(["gcc", "-c", "x.c"]), ([], "x.c"))
        self.assertEqual(
            _compile_parts(["clang++", "-c", "-o", "x.o", "-o", "y.o", "-c", "a.cpp"]),
            ([], "a.cpp"),
        )
        for argv in [
            [],
            ["clang++"],
            ["clang++", 3],
            ["clang++", "-o"],
            ["clang++", "-Wall"],
        ]:
            with self.subTest(argv=argv), self.assertRaises(ValueError):
                _compile_parts(argv)

    def test_source_before_dependency_flags(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "a.cpp"
            source.write_text("int a();")
            database = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "arguments": [
                            "g++",
                            "-c",
                            "a.cpp",
                            "-MD",
                            "-MF",
                            "a.d",
                            "-MTa.o",
                            "-I",
                            "include",
                        ],
                    }
                ],
            )
            argv = tool_argv(database, "clang-analyzer", source)
            self.assertEqual(argv[0], "clang++")
            self.assertNotIn("-MF", argv)
            self.assertNotIn("-MD", argv)
            self.assertNotIn("-MTa.o", argv)
            self.assertNotIn("a.cpp", argv)
            self.assertEqual(argv[-1], str(source))
            self.assertIn("include", argv)

    def test_dependency_operand_required(self):
        for flag in ["-MF", "-MT", "-MQ", "-MJ"]:
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                _compile_parts(["clang++", "a.cpp", flag])

    def test_windows_string_contract(self):
        entry = {
            "directory": r"C:\repo",
            "file": r"C:\repo\a.cpp",
            "command": r"clang++ -IC:\repo\include -c C:\repo\a.cpp",
        }
        with tempfile.TemporaryDirectory() as temp:
            if os.name == "nt":
                result = write(Path(temp), [entry])
                self.assertIn(
                    r"-IC:\repo\include",
                    next(iter(result["entries"].values()))["arguments"],
                )
            else:
                with self.assertRaisesRegex(ValueError, "arguments array"):
                    write(Path(temp), [entry])

    @unittest.skipUnless(os.name == "nt", "native Windows parsing")
    def test_native_windows_quoting_round_trip(self):
        import subprocess

        from sourcewitness.compdb import _split_command

        values = [
            "clang++",
            r"-IC:\path with spaces\include",
            '-DNAME=a "quoted" value',
            r"C:\repo\a.cpp",
        ]
        self.assertEqual(
            _split_command(subprocess.list2cmdline(values), r"C:\repo"), values
        )

    def test_merge_databases(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "other").mkdir()
            first = write(
                root,
                [
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "command": "clang++ -c a.cpp",
                    }
                ],
            )
            second = write(
                root / "other",
                [
                    {
                        "directory": str(root),
                        "file": "b.cpp",
                        "command": "clang++ -c b.cpp",
                    },
                    {
                        "directory": str(root),
                        "file": "a.cpp",
                        "command": "g++ -c a.cpp",
                    },
                ],
            )
            merged = merge([first, second])
            self.assertEqual(
                sorted(merged["entries"]),
                sorted({*first["entries"], *second["entries"]}),
            )
            key = str(root / "a.cpp").replace(os.sep, "/")
            self.assertEqual(merged["entries"][key]["arguments"][0], "clang++")
            self.assertEqual(merged["conflicts"], 1)
            self.assertEqual(merged["duplicates"], [])
            for broken in [[], [first, "not-a-database"], ["not-a-database"], None]:
                with self.subTest(broken=broken), self.assertRaises(ValueError):
                    merge(broken)


if __name__ == "__main__":
    unittest.main()
