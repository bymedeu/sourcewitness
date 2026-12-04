import contextlib
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from sourcewitness.build_map import load_map, request_codemodel
from sourcewitness.cli import main


class BuildMapTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.build = self.root / "build"
        self.source = self.root / "source"
        self.reply = self.build / ".cmake/api/v1/reply"
        self.reply.mkdir(parents=True)
        self.model = {
            "kind": "codemodel",
            "version": {"major": 2, "minor": 9},
            "paths": {"source": str(self.source), "build": str(self.build)},
            "configurations": [
                {
                    "name": "Debug",
                    "targets": [
                        {"id": "app-id", "name": "app", "jsonFile": "app.json"}
                    ],
                    "abstractTargets": [
                        {"id": "api-id", "name": "api", "jsonFile": "api.json"}
                    ],
                }
            ],
        }
        self.app = {
            "id": "app-id",
            "name": "app",
            "type": "EXECUTABLE",
            "sources": [
                {"path": "src/main.cpp"},
                {"path": str(self.build / "generated.cpp"), "isGenerated": True},
                {"path": str(self.root / "external.cpp")},
            ],
            "dependencies": [{"id": "api-id"}],
        }
        self.write(
            "index-1.json",
            {
                "reply": {
                    "client-sourcewitness": {"codemodel-v2": {"jsonFile": "model.json"}}
                }
            },
        )
        self.write("model.json", self.model)
        self.write("app.json", self.app)
        self.write(
            "api.json",
            {
                "id": "api-id",
                "name": "api",
                "type": "INTERFACE_LIBRARY",
                "abstract": True,
                "imported": True,
            },
        )

    def write(self, name, data):
        (self.reply / name).write_text(json.dumps(data), encoding="utf-8")

    def test_multiple_configurations_sources_and_abstract_targets(self):
        release = copy.deepcopy(self.model["configurations"][0])
        release["name"] = "Release"
        self.model["configurations"].append(release)
        self.write("model.json", self.model)
        result = load_map(self.build)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(
            [config["name"] for config in result["configurations"]],
            ["Debug", "Release"],
        )
        api, app = result["configurations"][0]["targets"]
        self.assertTrue(api["abstract"] and api["imported"])
        self.assertEqual(app["build_dependencies"], ["api-id"])
        self.assertEqual(
            [source["location"] for source in app["sources"]],
            ["source", "build", "external"],
        )
        self.assertTrue(app["sources"][1]["generated"])
        self.assertEqual(app["sources"][1]["path"], "generated.cpp")

    def test_unresolved_dependencies_remain_explicit_and_partial(self):
        self.app["dependencies"].append({"id": "unavailable"})
        self.write("app.json", self.app)
        result = load_map(self.build)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(
            result["configurations"][0]["unresolved_dependencies"], ["unavailable"]
        )

    def test_latest_index_is_authoritative_without_stale_fallback(self):
        self.write(
            "index-2.json", {"reply": {"codemodel-v2": {"jsonFile": "missing.json"}}}
        )
        with self.assertRaises(FileNotFoundError):
            load_map(self.build)

    def test_invalid_reply_and_wrong_version_are_rejected(self):
        (self.reply / "model.json").write_text("[]")
        with self.assertRaisesRegex(ValueError, "Invalid CMake JSON"):
            load_map(self.build)
        self.model["version"]["major"] = 3
        self.write("model.json", self.model)
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            load_map(self.build)

    def test_missing_index_and_query_are_actionable(self):
        with self.assertRaisesRegex(ValueError, "request codemodel"):
            load_map(self.root / "missing")
        request_codemodel(self.build)
        self.assertEqual(
            (
                self.build / ".cmake/api/v1/query/client-sourcewitness/codemodel-v2"
            ).read_bytes(),
            b"",
        )

    def test_duplicate_target_ids_and_mismatched_metadata_are_rejected(self):
        config = self.model["configurations"][0]
        config["targets"] *= 2
        self.write("model.json", self.model)
        with self.assertRaisesRegex(ValueError, "Duplicate CMake target ID"):
            load_map(self.build)
        config["targets"] = config["targets"][:1]
        self.write("model.json", self.model)
        self.app["id"] = "different-id"
        self.write("app.json", self.app)
        with self.assertRaisesRegex(ValueError, "does not match"):
            load_map(self.build)

    def test_references_stay_inside_reply_directory(self):
        self.model["configurations"][0]["targets"][0]["jsonFile"] = "../app.json"
        self.write("model.json", self.model)
        with self.assertRaisesRegex(ValueError, "JSON filename"):
            load_map(self.build)

    def test_bounded_metadata_reads_and_expansion(self):
        for arguments, message in [
            ({"byte_limit": 10}, "byte budget"),
            ({"object_limit": 2}, "object budget"),
            ({"item_limit": 1}, "item budget"),
        ]:
            with (
                self.subTest(arguments=arguments),
                self.assertRaisesRegex(ValueError, message),
            ):
                load_map(self.build, **arguments)

    @unittest.skipIf(os.name == "nt", "foreign Windows paths are native on Windows")
    def test_foreign_windows_metadata_is_not_reinterpreted_as_relative(self):
        self.model["paths"]["source"] = "C:/project"
        self.write("model.json", self.model)
        with self.assertRaisesRegex(ValueError, "native paths"):
            load_map(self.build)

    def test_cli_reads_existing_metadata_without_modification(self):
        before = {str(path): path.read_bytes() for path in self.reply.iterdir()}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["build-map", str(self.build)]), 0)
        self.assertEqual(json.loads(output.getvalue())["status"], "complete")
        self.assertEqual(
            before, {str(path): path.read_bytes() for path in self.reply.iterdir()}
        )
