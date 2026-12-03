import hashlib
import tempfile
import unittest
from pathlib import Path

from sourcewitness.discovery import CPP, HEADER_SUFFIXES, TU_SUFFIXES, discover


class DiscoveryTests(unittest.TestCase):
    def test_suffix_constants(self):
        self.assertEqual(TU_SUFFIXES, {".c", ".cc", ".cpp", ".cxx"})
        self.assertEqual(
            HEADER_SUFFIXES, {".h", ".hh", ".hpp", ".hxx", ".ipp", ".tpp", ".inl"}
        )
        self.assertEqual(CPP, TU_SUFFIXES | HEADER_SUFFIXES)

    def test_build_tree_marker_exclusion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tree = root / "build-release"
            (tree / "obj").mkdir(parents=True)
            (tree / "CMakeCache.txt").write_text("cache\n")
            (tree / "obj" / "generated.cpp").write_text(
                "int generated() { return 1; }\n"
            )
            (root / "src").mkdir()
            (root / "src" / "main.cpp").write_text("int main() { return 0; }\n")
            result = discover(root)
            self.assertEqual(
                result["excluded_directories"],
                [
                    {
                        "path": "build-release",
                        "reason": "build-tree",
                        "marker": "CMakeCache.txt",
                    }
                ],
            )
            self.assertEqual([f["path"] for f in result["files"]], ["src/main.cpp"])
            self.assertEqual(result["skipped"], [])
            before = result["snapshot"]
            (tree / "obj" / "generated.cpp").write_text("int changed() { return 2; }\n")
            self.assertEqual(discover(root)["snapshot"], before)

    def test_build_tree_markers(self):
        for marker, kind in [
            ("build.ninja", "file"),
            (".ninja_deps", "file"),
            (".ninja_log", "file"),
            ("meson-private", "directory"),
        ]:
            with self.subTest(marker=marker), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                tree = root / "out"
                tree.mkdir()
                if kind == "directory":
                    (tree / marker).mkdir()
                else:
                    (tree / marker).write_text("marker\n")
                (tree / "artifact.cpp").write_text("int artifact() { return 0; }\n")
                (root / "main.c").write_text("int main() { return 0; }\n")
                result = discover(root)
                self.assertEqual(
                    result["excluded_directories"],
                    [{"path": "out", "reason": "build-tree", "marker": marker}],
                )
                self.assertEqual([f["path"] for f in result["files"]], ["main.c"])

    def test_name_exclusions_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in [".conan2", ".cache", "venv", "__pycache__"]:
                directory = root / name
                directory.mkdir()
                (directory / "artifact.txt").write_text("cached\n")
            (root / "main.cpp").write_text("int main() { return 0; }\n")
            result = discover(root)
            self.assertEqual(
                sorted(result["excluded_directories"], key=lambda entry: entry["path"]),
                [
                    {"path": ".cache", "reason": "name", "marker": None},
                    {"path": ".conan2", "reason": "name", "marker": None},
                    {"path": "__pycache__", "reason": "name", "marker": None},
                    {"path": "venv", "reason": "name", "marker": None},
                ],
            )
            self.assertEqual([f["path"] for f in result["files"]], ["main.cpp"])

    def test_classification(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "tool.cc").write_text("int tool() { return 0; }\n")
            (root / "lib.hpp").write_text("int lib();\n")
            (root / "core.hh").write_text("int core();\n")
            (root / "script.py").write_text("print('value')\n")
            (root / "helper.py").write_text("print('other')\n")
            (root / "schema.yml").write_text("key: value\n")
            (root / "Makefile").write_text("all:\n")
            result = discover(root)
            entries = {f["path"]: f for f in result["files"]}
            self.assertEqual(entries["tool.cc"]["language"], "cc")
            self.assertEqual(entries["tool.cc"]["role"], "translation-unit")
            self.assertTrue(entries["tool.cc"]["cpp"])
            self.assertEqual(entries["lib.hpp"]["language"], "hpp")
            self.assertEqual(entries["lib.hpp"]["role"], "header")
            self.assertTrue(entries["lib.hpp"]["cpp"])
            self.assertEqual(entries["core.hh"]["language"], "hh")
            self.assertEqual(entries["core.hh"]["role"], "header")
            self.assertTrue(entries["core.hh"]["cpp"])
            self.assertEqual(entries["script.py"]["language"], "py")
            self.assertEqual(entries["script.py"]["role"], "other")
            self.assertFalse(entries["script.py"]["cpp"])
            self.assertEqual(entries["schema.yml"]["language"], "yml")
            self.assertEqual(entries["schema.yml"]["role"], "other")
            self.assertEqual(entries["Makefile"]["language"], "")
            self.assertEqual(entries["Makefile"]["role"], "other")
            self.assertEqual(result["translation_units"], 1)
            self.assertEqual(result["headers"], 2)
            self.assertEqual(result["cpp_files"], 3)
            self.assertEqual(
                list(result["languages"].items()),
                [("py", 2), ("", 1), ("cc", 1), ("hh", 1), ("hpp", 1), ("yml", 1)],
            )

    def test_compile_databases(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "compile_commands.json").write_text("[]")
            (root / "component").mkdir()
            (root / "component" / "compile_commands.json").write_text("[]")
            tree = root / "out"
            tree.mkdir()
            (tree / "CMakeCache.txt").write_text("cache\n")
            (tree / "compile_commands.json").write_text("[]")
            result = discover(root)
            self.assertEqual(
                result["compile_databases"],
                ["compile_commands.json", "component/compile_commands.json"],
            )

    def test_backward_compatible_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "CMakeLists.txt").write_text("project(example)\n")
            (root / "a.cpp").write_text("int main() { return 0; }\n")
            (root / "large.bin").write_bytes(b"\0" * (2 * 1024**2 + 1))
            result = discover(root)
            self.assertEqual(
                [f["path"] for f in result["files"]], ["CMakeLists.txt", "a.cpp"]
            )
            self.assertEqual(result["build_systems"], ["cmake"])
            self.assertRegex(result["snapshot"], r"^[0-9a-f]{64}$")
            self.assertIsNone(result["revision"])
            self.assertFalse(result["truncated"])
            self.assertEqual(result["skipped"], ["large.bin"])
            self.assertEqual(result["cpp_files"], 1)
            self.assertEqual(result["compile_databases"], [])
            self.assertEqual(result["excluded_directories"], [])
            self.assertEqual(
                {key for file in result["files"] for key in file},
                {"path", "size", "cpp", "language", "role"},
            )
            self.assertEqual(result["snapshot"], discover(root)["snapshot"])

    def test_snapshot_digest_construction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.c").write_bytes(b"int a() { return 0; }\n")
            (root / "sub").mkdir()
            (root / "sub" / "b.h").write_bytes(b"int b();\n")
            expected = hashlib.sha256()
            for rel, content in [
                ("a.c", b"int a() { return 0; }\n"),
                ("sub/b.h", b"int b();\n"),
            ]:
                expected.update(rel.encode() + b"\0" + hashlib.sha256(content).digest())
            self.assertEqual(discover(root)["snapshot"], expected.hexdigest())

    def test_symlinked_directory_exclusion_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "tgt"
            root.mkdir()
            outside = base / "outside"
            outside.mkdir()
            (outside / "linked.cc").write_text("int linked() { return 0; }\n")
            (root / "main.cpp").write_text("int main() { return 0; }\n")
            try:
                (root / "alias").symlink_to(outside)
            except OSError as exc:
                # Some hosts (notably Windows without Developer Mode) refuse
                # symlink creation; record the untested path instead of failing.
                self.skipTest(f"symlink creation unavailable: {exc}")
            result = discover(root)
            self.assertEqual(
                result["excluded_directories"],
                [{"path": "alias", "reason": "symlink", "marker": None}],
            )
            self.assertEqual([f["path"] for f in result["files"]], ["main.cpp"])

    def test_limit_truncates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for index in range(3):
                (root / f"unit{index}.cpp").write_text("int unit() { return 0; }\n")
            result = discover(root, limit=2)
            self.assertTrue(result["truncated"])
            self.assertEqual(
                [f["path"] for f in result["files"]], ["unit0.cpp", "unit1.cpp"]
            )
            self.assertFalse(discover(root, limit=3)["truncated"])
            self.assertEqual(len(discover(root, limit=3)["files"]), 3)


if __name__ == "__main__":
    unittest.main()
